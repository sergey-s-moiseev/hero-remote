"""Player influence while watching through the hero's eyes."""

from collections import deque
from dataclasses import dataclass
from random import Random

from .campaign_map import PLACES, SAFE_ZONES, SURFACE_PLACES
from .world import TICK_SECONDS


MIN_PRANA = 20
MIN_TRUST = 15
TRUST_PENALTY = 5
IMPULSE_TICKS = int(12 / TICK_SECONDS)
IMPULSES = ("caution", "hurry", "look", "rest")
IMPULSE_TRUST_COST = (5, 15)
ROUTE_IMPULSES = ("caution", "hurry")
HIDDEN_CACHES = {"field": 8, "forest": 12, "creek": 9, "quarry": 10, "cellar_store": 12, "cistern": 15}


@dataclass
class Possession:
    control_id: str
    tab_id: str
    pending: str | None = None
    expires_tick: int = 0
    request_id: str | None = None
    trust_cost: int = 0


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
        self.eject_if_low_trust()

    def eject_if_low_trust(self):
        if self.active and self.campaign.minds["hero"].trust < MIN_TRUST:
            self.world.prana = 0
            self.stop("low_trust")

    def stop(self, reason):
        if not self.active:
            return
        if self.active.pending:
            self._finish("expired")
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
            self._finish("expired")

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

    def _can_apply(self, impulse):
        campaign, world = self.campaign, self.world
        if world.combat or self.sleeping():
            return False
        if impulse in ROUTE_IMPULSES and (campaign.location not in SURFACE_PLACES or campaign.retreating):
            return False
        if impulse == "hurry":
            hero = world.hero
            return hero.hp * 4 >= hero.max_hp * 3
        if impulse == "look":
            site = self._search_site()
            return bool(site and PLACES[site].zone in ("outdoors", "dungeon"))
        if impulse == "rest":
            hero = world.hero
            return PLACES[campaign.location].zone in SAFE_ZONES and hero.hp * 10 < hero.max_hp * 9
        return True

    def _receipt(self, control, result, **details):
        if control.request_id is not None:
            key = (control.tab_id, control.control_id, control.request_id)
            self.receipts[key] = {"impulse": control.pending, "result": result, "trust_cost": control.trust_cost, **details}
            if len(self.receipts) > 64:
                del self.receipts[next(iter(self.receipts))]

    def suggest(self, impulse, request_id=None):
        control = self.active
        if not control or self.world.paused:
            raise ValueError("Импульс недоступен")
        if control.pending:
            self._finish("superseded")
        mind = self.campaign.minds["hero"]
        control.trust_cost = min(mind.trust, self.world.rng.randint(*IMPULSE_TRUST_COST))
        mind.trust -= control.trust_cost
        control.pending = impulse
        control.request_id = request_id
        control.expires_tick = self.world.tick + IMPULSE_TICKS
        if mind.trust < MIN_TRUST:
            self._finish("ejected")
            self.eject_if_low_trust()
        elif not self._can_apply(impulse):
            self._finish("missed")
        elif impulse == "look":
            self._look()
        else:
            self._receipt(control, "pending")

    def _finish(self, result, **details):
        control = self.active
        self._receipt(control, result, **details)
        self.world.record("possession_impulse", "hero", impulse=control.pending, result=result,
                          trust_cost=control.trust_cost, **details)
        control.pending = None
        control.request_id = None

    def _can_consider(self):
        if self.world.tick >= self.active.expires_tick or not self._can_apply(self.active.pending):
            self._finish("expired")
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
        if not self.active or self.active.pending != "rest" or not self._can_consider():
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
                "impulse_trust_cost": IMPULSE_TRUST_COST}
