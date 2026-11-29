"""Player influence while watching through the hero's eyes."""

from collections import deque
from dataclasses import dataclass
from random import Random

from .campaign_map import PLACES, SAFE_ZONES, SURFACE_PLACES
from .world import TICK_SECONDS


MIN_PRANA = 20
TRUST_PENALTY = 5
IMPULSE_TICKS = int(12 / TICK_SECONDS)
IMPULSE_COSTS = {"caution": 4, "hurry": 4, "look": 5, "rest": 5}
ROUTE_IMPULSES = ("caution", "hurry")
HIDDEN_CACHES = {"field": 8, "forest": 12, "creek": 9, "quarry": 10, "cellar_store": 12, "cistern": 15}


@dataclass
class Possession:
    control_id: str
    tab_id: str
    pending: str | None = None
    expires_tick: int = 0
    used: bool = False
    request_id: str | None = None


class HeroInfluence:
    def __init__(self, campaign):
        self.campaign = campaign
        self.active = None
        self.searched = set()
        self.started = deque(maxlen=32)
        self.receipts = {}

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
        self.active = Possession(control_id, tab_id)

    def stop(self, reason):
        if not self.active:
            return
        if self.active.pending:
            self._receipt(self.active, "expired", 0)
        self.active = None
        mind = self.campaign.minds["hero"]
        loss = min(TRUST_PENALTY, mind.trust) if reason == "depleted" else 0
        mind.trust -= loss
        self.world.record("possession_ended", "hero", reason=reason, trust_loss=loss)

    def sleeping(self):
        return self.campaign.location == "tavern_upper" and self.world.tick < self.campaign.rest_until

    def rate(self):
        if self.world.combat:
            return 5
        if self.sleeping():
            return 1
        return 3 if self.campaign.travel else 2

    def advance(self):
        if not self.active:
            return
        if self.world.recovery_end_tick or getattr(self.campaign, "arena_duel", None):
            self.stop("unavailable")
            return
        self.world.prana = max(0, self.world.prana - self.rate() * TICK_SECONDS)
        if not self.world.prana:
            self.stop("depleted")
        elif self.active.pending and (self.world.combat or self.sleeping()
                                      or self.world.tick >= self.active.expires_tick):
            self._finish("expired", spent=False)

    def _search_site(self):
        campaign = self.campaign
        trip = campaign.travel
        if not trip:
            return campaign.location
        if trip.end_tick - self.world.tick <= 6:
            return trip.destination
        if self.world.tick - trip.start_tick <= 6:
            return trip.origin
        return None

    def _block(self, impulse):
        campaign, world = self.campaign, self.world
        if not self.active or world.paused or self.active.used or self.active.pending:
            return "Импульс уже отправлен" if self.active and (self.active.used or self.active.pending) else "Импульс недоступен"
        if world.prana <= IMPULSE_COSTS[impulse]:
            return f"Нужно больше {IMPULSE_COSTS[impulse]} праны"
        if world.combat or self.sleeping() or world.recovery_end_tick or world.tick < campaign.prayer_until:
            return "Герой сейчас занят"
        if impulse in ROUTE_IMPULSES and (campaign.location not in SURFACE_PLACES or campaign.retreating):
            return "Здесь нет выбора наземного маршрута"
        if impulse == "hurry" and not self._can_hurry():
            return "Поторопиться можно при здоровье от 75%"
        if impulse == "look":
            site = self._search_site()
            if not site or PLACES[site].zone not in ("outdoors", "dungeon"):
                return "Осмотреться можно на вылазке рядом с местом или комнатой"
        if impulse == "rest" and not self._can_rest():
            return "Для передышки нужны укрытие и неполное здоровье"
        return None

    def _can_rest(self):
        hero = self.world.hero
        return PLACES[self.campaign.location].zone in SAFE_ZONES and hero.hp * 10 < hero.max_hp * 9

    def _can_hurry(self):
        hero = self.world.hero
        return hero.hp * 4 >= hero.max_hp * 3

    def _receipt(self, control, result, cost, **details):
        if control.request_id is not None:
            key = (control.tab_id, control.control_id, control.request_id)
            self.receipts[key] = {"impulse": control.pending, "result": result, "cost": cost, **details}
            if len(self.receipts) > 64:
                del self.receipts[next(iter(self.receipts))]

    def suggest(self, impulse, request_id=None):
        if reason := self._block(impulse):
            raise ValueError(reason)
        self.active.pending = impulse
        self.active.request_id = request_id
        self.active.expires_tick = self.world.tick + IMPULSE_TICKS
        self._receipt(self.active, "pending", 0)
        if impulse == "look":
            self._look()

    def _finish(self, result, *, spent=True, **details):
        control = self.active
        impulse = control.pending
        cost = IMPULSE_COSTS[impulse] if spent else 0
        self.world.prana -= cost
        control.used = spent
        self._receipt(control, result, cost, **details)
        control.pending = None
        control.request_id = None
        self.world.record("possession_impulse", "hero", impulse=impulse, result=result, cost=cost, **details)

    def _can_consider(self):
        impulse = self.active.pending
        if (self.world.prana <= IMPULSE_COSTS[impulse]
                or self.world.tick >= self.active.expires_tick
                or impulse == "hurry" and not self._can_hurry()):
            self._finish("expired", spent=False)
            return False
        return True

    def _agrees(self, inclination):
        mind = self.campaign.minds["hero"]
        weight = (mind.trust + inclination) // 2
        return self.world.rng.randrange(100) < max(15, min(90, weight))

    def route_pending(self):
        return bool(self.active and self.active.pending in ROUTE_IMPULSES)

    def choose_route(self, shortcut, road):
        if not self.route_pending() or not self._can_consider():
            return None
        prudence = self.campaign.minds["hero"].outlook.prudence
        caution = self.active.pending == "caution"
        if self._agrees(prudence if caution else 100 - prudence):
            self._finish("accepted")
            return road if caution else shortcut
        self._finish("refused")
        return None

    def consider_rest(self):
        if not self.active or self.active.pending != "rest":
            return False
        if not self._can_rest():
            self._finish("expired", spent=False)
            return False
        if not self._can_consider():
            return False
        rests = self._agrees(self.campaign.minds["hero"].outlook.prudence) and self.campaign._rest()
        self._finish("accepted" if rests else "refused")
        return rests

    def _look(self):
        site = self._search_site()
        if site in HIDDEN_CACHES and site not in self.searched:
            self.searched.add(site)
            if Random(f"possession-cache:{self.campaign.seed}:{site}").randrange(100) < 40:
                gold = HIDDEN_CACHES[site]
                self.world.hero.gold += gold
                self._finish("found", gold=gold, location=site)
                return
        self._finish("empty")

    def snapshot(self, tab_id):
        control = self.active
        if not control:
            return {"active": False, "entry_block": self.entry_block()}
        if control.tab_id != tab_id:
            return {"active": True, "yours": False}
        rate = self.rate()
        return {"active": True, "yours": True, "id": control.control_id, "rate": rate,
                "seconds": self.world.prana / rate, "sleeping": self.sleeping(), "pending": control.pending,
                "impulses": {key: {"cost": cost, "blocked": self._block(key)} for key, cost in IMPULSE_COSTS.items()}}
