"""Player influence while watching through the hero's eyes."""

from collections import deque
from concurrent.futures import Future
from dataclasses import dataclass, replace
from hashlib import blake2s
from math import dist
from random import Random

from .campaign_map import ARRIVALS, PLACES, SAFE_ZONES, UNDERGROUND
from .decisions import Observation
from .inventory import add, can_add
from .possession_scenes import OUTDOOR_FIND_SITES, RECREATION_LINES, REFUSALS, VIEWS, WATER_SITES, nearby_scene, select_inspection
from .world import DAY_CYCLE_TICKS, TICK_SECONDS


MIN_PRANA = 20
MIN_TRUST = 15
TRUST_PENALTY = 5
IMPULSE_COST = {"look": 5, "inspect": 4, "unwind": 6, "hunt": 8}
IMPULSES = tuple(IMPULSE_COST)
HIDDEN_CACHES = {"field", "forest", "creek", "quarry", "cellar_store", "cistern"}
LOOK_TICKS = int(8 / TICK_SECONDS)
REFUSAL_WINDOW = int(10 * 60 / TICK_SECONDS)
IMPULSE_RESPONSE_TICKS = int(3 / TICK_SECONDS)
REASONS = {"busy": "Занят", "tired": "Устал", "no_mood": "Нет настроения", "principle": "Воздержался"}


@dataclass
class Possession:
    control_id: str
    tab_id: str
    pending: str | None = None


@dataclass
class PendingImpulse:
    request_id: str
    impulse: str
    observation: Observation
    future: Future
    until_tick: int
    site: str
    target: dict | str | None


class HeroInfluence:
    def __init__(self, campaign):
        self.campaign = campaign
        self.active = None
        self.searched = set()
        self.search_day = None
        self.refusals = {impulse: deque(maxlen=3) for impulse in IMPULSES}
        self.last_result = None
        self.hunt_run = None
        self.hunt_fear = set()
        self.day_luck = None
        self.rest_sites = set()
        self.tracks = set()
        self.metrics = {}
        self.started = deque(maxlen=32)
        self.receipts = {}
        self.submit_impulse = None
        self._pending = None

    @property
    def world(self):
        return self.campaign.world

    def entry_block(self):
        campaign, world = self.campaign, self.world
        if world.paused:
            return "Мир на паузе"
        if world.recovery_end_tick:
            return "Герой приходит в себя"
        if world.tick < campaign.prayer_until:
            return "Герой молится"
        if getattr(campaign, "arena_duel", None):
            return "Герой на арене"
        if self.hunt_run or world.rage:
            return "Герой сорвался на охоту"
        if world.prana < MIN_PRANA:
            return f"Нужно {MIN_PRANA} праны"
        return None

    def start(self, control_id, tab_id):
        if self.active and (self.active.control_id, self.active.tab_id) == (control_id, tab_id):
            return
        if self.active:
            raise ValueError("Вселение уже активно")
        if control_id in self.started:
            raise ValueError("Это вселение уже завершилось")
        if reason := self.entry_block():
            raise ValueError(reason)
        self.started.append(control_id)
        self.last_result = None
        self.active = Possession(control_id, tab_id)
        self.eject_if_low_trust()

    def eject_if_low_trust(self):
        if self.active and self.campaign.minds["hero"].trust < MIN_TRUST:
            self.world.prana = 0
            self.stop("low_trust")

    def stop(self, reason):
        if not self.active:
            return
        if pending := self._clear_pending():
            self._finish(self.active, pending.impulse, pending.request_id, "unavailable",
                         reason="Вселение завершилось", label="Вселение завершилось")
        self.active = None
        mind = self.campaign.minds["hero"]
        loss = min(TRUST_PENALTY, mind.trust) if reason == "depleted" else 0
        mind.trust -= loss
        self.world.record("possession_ended", "hero", reason=reason, trust_loss=loss)

    def sleeping(self):
        return self.campaign.location == "tavern_upper" and self.world.tick < self.campaign.rest_until

    def rate(self):
        if self.world.combat:
            return 3
        return 2 if self.campaign.travel else 1

    def advance(self):
        if not self.active:
            return
        if self.world.recovery_end_tick or getattr(self.campaign, "arena_duel", None):
            self.stop("unavailable")
            return
        self.world.prana = max(0, self.world.prana - self.rate() * TICK_SECONDS)
        if not self.world.prana:
            self.stop("depleted")
        else:
            self._poll_pending()

    def _view(self):
        campaign = self.campaign
        trip = campaign.travel
        if trip:
            path = trip.approach or campaign._travel_path(trip.origin, trip.destination)
            if len(path) > 1:
                lengths = [dist(a, b) for a, b in zip(path, path[1:])]
                fraction = max(0, min(1, (self.world.tick - trip.start_tick) / (trip.end_tick - trip.start_tick)))
                left = fraction * sum(lengths)
                for a, b, length in zip(path, path[1:], lengths):
                    if length and left <= length:
                        vector = tuple(y - x for x, y in zip(a, b))
                        point = tuple(x + axis * left / length for x, axis in zip(a, vector))
                        site = trip.origin if fraction < .15 else trip.destination if fraction > .85 else campaign.location
                        return site, point, vector
                    left -= length
        site = campaign.location
        point = ARRIVALS[site]
        arrived = next((event.details["origin"] for event in reversed(self.world.events[-80:])
                        if event.kind == "arrived" and event.details["destination"] == site), None)
        prior = ARRIVALS.get(arrived, (point[0], point[1] + 1))
        forward = tuple(current - before for current, before in zip(point, prior))
        return site, point, forward

    def _scene(self):
        campaign = self.campaign
        site, position, _ = self._view()
        objects = nearby_scene(campaign, site, position)
        objects.extend(campaign._impulse_people(position))
        return objects

    def _inspection(self):
        _, point, face = self._view()
        return select_inspection(self._scene(), point, face)

    def _recreation(self):
        campaign = self.campaign
        site = campaign.location
        if campaign.travel:
            return None
        if campaign._own_pet()[0]:
            return "pet_animal"
        if site in WATER_SITES:
            return "skip_stone"
        if site == "square":
            return "wish" if self.world.hero.gold else "dance"
        if site in {"tavern", "guild_bar"} and self.world.hero.gold >= campaign._impulse_drink_cost():
            return "tavern_song"
        return "take_view" if site in VIEWS else None

    def _availability(self, impulse):
        campaign, world = self.campaign, self.world
        if self.active and self.active.pending:
            return "busy", "Герой занят", None
        if world.paused or world.hero.hp <= 0 or world.recovery_end_tick or self.sleeping():
            return "unavailable", "Не до того", None
        if impulse == "hunt":
            if world.tick < campaign.prayer_until or getattr(campaign, "arena_duel", None):
                return "unavailable", "Не до того", None
            target = campaign._impulse_hunt_target()
            if not target:
                return "unavailable", "Рядом нет добычи", None
        elif world.combat:
            return "unavailable", "Не до того", None
        elif impulse == "inspect":
            target = self._inspection()
            if not target:
                return "unavailable", "Тут и смотреть не на что", None
        elif impulse == "unwind":
            target = self._recreation()
            if not target:
                return "unavailable", "Тут не разгуляешься", None
        else:
            target = None
        if world.prana < IMPULSE_COST[impulse]:
            return "unavailable", f"Нужно {IMPULSE_COST[impulse]} праны", None
        refusals = self.refusals[impulse]
        if len(refusals) == 3 and world.tick - refusals[0] < REFUSAL_WINDOW:
            return "busy", REASONS["busy"], None
        return "ready", None, target

    def _finish(self, control, impulse, request_id, result, **details):
        receipt = {"impulse": impulse, "result": result, "reason": None, "prana_cost": 0, "trust_cost": 0, **details}
        self.last_result = receipt
        if request_id is not None:
            self.receipts[control.tab_id, control.control_id, request_id] = receipt
            if len(self.receipts) > 64:
                del self.receipts[next(iter(self.receipts))]
        counts = self.metrics.setdefault(impulse, {})
        counts[result] = counts.get(result, 0) + 1
        event = self.world.record("possession_impulse", "hero", location=self.campaign.location, **receipt)
        if line := receipt.get("line"):
            self.campaign._set_reaction(event, "hero", line)
        return event

    def restore_receipts(self, rows):
        for tab, control, request, receipt in rows:
            if receipt["result"] == "pending":
                self._finish(Possession(control, tab), receipt["impulse"], request, "unavailable",
                             reason="Вселение завершилось", label="Вселение завершилось")
            else:
                self.receipts[tab, control, request] = receipt
        self.last_result = None

    def _queue_impulse(self, control, impulse, request_id, target):
        observation = self.campaign._impulse_observation(impulse)
        key = (control.tab_id, control.control_id, request_id)
        decision_id = blake2s(repr(key).encode(), digest_size=12).hexdigest()
        facts = {key: value for key, value in observation.facts.items() if key != "local_impulse_action"}
        future = self.submit_impulse(replace(observation, facts=facts), decision_id)
        if future is None:
            self._apply_impulse(control, impulse, request_id, target, self.campaign._resolve_impulse_choice(observation))
            return
        self._pending = PendingImpulse(request_id, impulse, observation, future,
                                       self.world.tick + IMPULSE_RESPONSE_TICKS, self._view()[0], target)
        control.pending = impulse
        self.last_result = self.receipts[key] = {"impulse": impulse, "result": "pending", "reason": None,
                                                 "prana_cost": 0, "trust_cost": 0, "label": "Герой решает"}
        counts = self.metrics.setdefault(impulse, {})
        counts["provider_queued"] = counts.get("provider_queued", 0) + 1
        self._poll_pending()

    def _clear_pending(self):
        pending = self._pending
        if pending:
            self._pending = None
            self.active.pending = None
            if not pending.future.done():
                pending.future.cancel()
        return pending

    def _poll_pending(self):
        pending = self._pending
        if pending is None or not pending.future.done() and self.world.tick < pending.until_tick:
            return
        route = None
        if pending.future.done() and self.world.tick <= pending.until_tick:
            try:
                route = pending.future.result()
            except Exception:
                pass
        self._clear_pending()
        control = self.active
        impulse, request = pending.impulse, pending.request_id
        status, reason, target = self._availability(impulse)
        if status != "ready":
            self._finish(control, impulse, request, status, reason=reason, label=reason)
            return
        changed = target["id"] != pending.target["id"] if impulse == "inspect" else target != pending.target
        if self._view()[0] != pending.site or changed:
            reason = "Герой уже в другом месте"
            self._finish(control, impulse, request, "unavailable", reason=reason, label=reason)
            return
        decision = getattr(route, "decision", None)
        provider = getattr(route, "provider", None)
        result = self.campaign._resolve_impulse_choice(pending.observation, decision, provider)
        self._apply_impulse(control, impulse, request, target, result)

    def suggest(self, impulse, request_id=None):
        control = self.active
        if not control or impulse not in IMPULSES:
            raise ValueError("Импульс недоступен")
        key = (control.tab_id, control.control_id, request_id)
        if request_id is not None and key in self.receipts:
            return self.receipts[key]
        status, reason, target = self._availability(impulse)
        if status != "ready":
            self._finish(control, impulse, request_id, status, reason=reason, label=reason)
            return
        if impulse != "hunt" and request_id is not None and self.submit_impulse:
            self._queue_impulse(control, impulse, request_id, target)
            return
        result = self.campaign._decide_impulse(impulse) if impulse != "hunt" else None
        self._apply_impulse(control, impulse, request_id, target, result)

    def _apply_impulse(self, control, impulse, request_id, target, result):
        if impulse != "hunt":
            if result is None or result.action_id != "impulse_accept":
                reason = result.reason_code if result else "busy"
                self.refusals[impulse].append(self.world.tick)
                self._finish(control, impulse, request_id, "refused", reason=reason,
                             label=f"Отказался · {REASONS[reason]}", line=REFUSALS[reason])
                self.campaign._settle_impulse(0)
                return
        self.world.prana -= IMPULSE_COST[impulse]
        details = {"look": lambda: self._look(), "inspect": lambda: self._inspect(target),
                   "unwind": lambda: self._unwind(target), "hunt": lambda: self._hunt(target)}[impulse]()
        result, trust_delta = details.pop("result", "accepted"), details.pop("trust_change", 0)
        before = self.campaign.minds["hero"].trust
        if trust_delta:
            self.campaign.minds["hero"].trust = max(0, min(100, before + trust_delta))
        self._finish(control, impulse, request_id, result, prana_cost=IMPULSE_COST[impulse],
                     trust_change=self.campaign.minds["hero"].trust - before, **details)
        if details.get("dialogue"):
            self.campaign._impulse_reply(target, details["dialogue"][-1]["line"])
        if impulse == "hunt":
            self.stop("hunt")
        else:
            if impulse == "unwind" and trust_delta > 0:
                self.world.apply_life_status("pleased", "unwind")
            self.campaign._settle_impulse(trust_delta)
            self.eject_if_low_trust()

    def _look(self):
        campaign = self.campaign
        site, point, _ = self._view()
        world = self.world
        day = campaign._surface_tick() // DAY_CYCLE_TICKS
        if day != self.search_day:
            self.search_day, self.searched = day, set()
        details = {"label": "Осмотрелся", "activity": "look", "highlight": self._scene(),
                   "until_tick": world.tick + LOOK_TICKS, "line": "Посмотрю, что здесь осталось незамеченным."}
        if not details["highlight"] and PLACES[site].zone == "outdoors":
            details["highlight"] = [{"kind": "landmark", "id": site, "position": list(point)}]
        if site in self.searched:
            return details
        self.searched.add(site)
        rng = Random(f"possession-look:{campaign._weather_seed()}:{day}:{site}")
        weather = campaign._surface_weather()[0] if PLACES[site].zone == "outdoors" else "none"
        curiosity = campaign.minds["hero"].traits.curiosity
        chance = min(70, look_chance(curiosity, weather) + world.effect_modifier("find") + int(self.day_luck == day))
        result = None
        if site in HIDDEN_CACHES and rng.randrange(100) < 15:
            gold = rng.randint(8, 15)
            world.change_gold(gold, "exploration")
            result = f"тайник, {gold} золота"
        elif rng.randrange(100) < chance:
            if site in OUTDOOR_FIND_SITES:
                result = self._outdoor_find(site, rng)
            elif site in UNDERGROUND:
                if chest := campaign.chests.get(site):
                    result = campaign._impulse_chest_hint(site, chest)
                elif campaign._room_remaining(site) and (skill := campaign._impulse_elite_hint(site)):
                    result = skill
                else:
                    world.change_gold(3, "exploration")
                    result = "монеты у стены"
            elif PLACES[site].zone in SAFE_ZONES:
                result = campaign._impulse_local_rumor(site)
        if result:
            counts = self.metrics.setdefault("find_sites", {})
            counts[site] = counts.get(site, 0) + 1
            details.update(label=f"Осмотрелся · {result}", line="Вот что сразу в глаза не бросилось.",
                           result="found", find=result, trust_change=2)
            if result.startswith(("тайник", "следы")):
                details["highlight"].append({"kind": "cache" if result.startswith("тайник") else "tracks",
                                             "id": f"find:{site}", "position": list(point)})
        return details

    def _outdoor_find(self, site, rng):
        campaign, hero = self.campaign, self.world.hero
        choice = rng.randrange(5)
        if choice == 0 and can_add(campaign.backpack, "potion"):
            add(campaign.backpack, "potion")
            hero.potions += 1
            return "травы для зелья"
        if choice == 1:
            campaign._impulse_mark_tracks(site)
            return "следы зверя"
        if choice == 2:
            self.rest_sites.add(site)
            return "место для привала"
        if choice == 3:
            self.world.change_gold(5, "exploration")
            return "безделушка на пять золотых"
        gold = rng.randint(3, 8)
        self.world.change_gold(gold, "exploration")
        return f"монеты, {gold} золота"

    def _inspect(self, target):
        fact, line = self.campaign._impulse_inspection(target)
        details = {"label": f'Заглянул · {target["name"]}', "activity": "inspect", "object": target,
                   "highlight": [target], "until_tick": self.world.tick + LOOK_TICKS, "fact": fact, "line": line}
        if target["kind"] == "person":
            details["dialogue"] = [{"actor": "hero", "line": line},
                                   {"actor": target["id"], "line": "Добрый день. Пока всё по порядку."}]
        return details

    def _unwind(self, activity):
        campaign, world = self.campaign, self.world
        site, point, forward = self._view()
        rng = Random(f"possession-unwind:{campaign.seed}:{world.tick}:{activity}")
        details = {"activity": activity, "trust_change": 2}
        if activity == "skip_stone":
            details["hops"] = rng.randint(3, 5)
        elif activity == "wish":
            world.change_gold(-1, "leisure")
            if rng.randrange(10) == 0:
                activity = "missed_wish"
                details.update(activity=activity, trust_change=-2)
            else:
                self.day_luck = campaign._surface_tick() // DAY_CYCLE_TICKS
        elif activity == "tavern_song":
            world.change_gold(-campaign._impulse_drink_cost(), "leisure")
        elif activity == "take_view":
            details["postcard"] = {"location": site, "position": list(point), "direction": list(forward)}
        details.update(label=f"Развеялся · {PLACES[site].label}", line=RECREATION_LINES[activity],
                       nearby=campaign._impulse_people(point, radius=5))
        return details

    def _hunt(self, target):
        self.campaign._begin_impulse_hunt(target)
        return {"label": "Сорвался на охоту", "activity": "hunt", "target": target["location"],
                "line": "Теперь держись!"}

    def snapshot(self, tab_id):
        control = self.active
        if not control:
            return {"active": False, "entry_block": self.entry_block()}
        if control.tab_id != tab_id:
            return {"active": True, "yours": False}
        rate = self.rate()
        impulses = {}
        for impulse, cost in IMPULSE_COST.items():
            state, reason, _ = self._availability(impulse)
            impulses[impulse] = {"state": state, "reason": reason, "cost": cost}
        return {"active": True, "yours": True, "id": control.control_id, "rate": rate,
                "seconds": self.world.prana / rate, "sleeping": self.sleeping(), "pending": control.pending,
                "impulses": impulses, "last_result": self.last_result}


def look_chance(curiosity, weather):
    penalty = 15 if weather in ("rain", "fog") else 0
    return max(0, min(70, 35 + curiosity / 10) - penalty)
