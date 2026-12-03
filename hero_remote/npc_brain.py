"""Deterministic schedules and local needs for people on the shared surface."""

from dataclasses import asdict, dataclass
from functools import lru_cache
from math import ceil, dist
from random import Random

from .actor_appearance import street_looks
from .campaign_map import ARRIVALS, GUILD_PLACES, VISITS, travel_path
from .world import DAWN_HOUR, DAY_CYCLE_TICKS, DUSK_HOUR, TICK_SECONDS


HOUR_TICKS = DAY_CYCLE_TICKS // 24
SHIFT_START = 7
BREAK_TICKS = HOUR_TICKS * 20 // 60
RESIDENT_STOP_TICKS = 2 * HOUR_TICKS
SHELTER_WEATHER = frozenset(("rain", "fog", "storm"))
TAVERN_STAFF = frozenset(("innkeeper", "tavern_server", "guild_server"))
ON_CALL = frozenset(("caretaker", "physician"))
PATROL_ROUTES = {
    "guard": ("town_hall", "square", "market", "alley"),
    "west_ranger": ("west_post", "watch_oak"),
    "east_lookout": ("east_post", "signal_tower"),
}
OUTDOOR_BREAKS = {
    "guild_reception": "guild_gate", "guild_training": "guild_gate",
    "guild_office": "guild_gate", "guild_kennel": "guild_gate",
    "trade_port": "sea_pier", "sea_pier": "trade_port",
    "west_post": "watch_oak", "east_post": "signal_tower",
    "charcoal_camp": "cold_kiln", "forest_camp": "forest_cairn",
    "quarry_office": "quarry", "ferry": "ford",
}
RESIDENT_STOPS = ("square", "market", "sea_pier", "alley")

# Half-open hour ranges. Role-specific overrides apply before this schedule.
SCHEDULE = (
    (0, 7, "sleep"),
    (7, 8, "meal"),
    (8, 18, "work"),
    (18, 23, "home"),
    (23, 24, "sleep"),
)


@dataclass(frozen=True)
class Npc:
    id: str
    work: str
    home: str
    sociability: int = 50
    role: str | None = None
    confidence_gap: int = 0


@dataclass(frozen=True)
class Needs:
    fatigue: int = 0
    sociability: int = 50


@dataclass(frozen=True)
class RoutineContext:
    seed: int
    tick: int
    weather: str = "clear"
    visitor: bool = False
    duty_event: bool = False
    needs: Needs = Needs()
    quest_visit: bool = False
    festival: str | None = None

    @property
    def clock(self):
        return (self.tick + DAWN_HOUR * HOUR_TICKS) % DAY_CYCLE_TICKS

    @property
    def day(self):
        # The patrol from yesterday evening finishes at seven this morning.
        return (self.tick + (DAWN_HOUR - SHIFT_START) * HOUR_TICKS) // DAY_CYCLE_TICKS


VILLAGERS = tuple(Npc(f"villager_{number}", "", f"house_{(number - 1) % 4 + 1}", role="villager")
                  for number in range(1, 11))
_VILLAGER_IDS = tuple(npc.id for npc in VILLAGERS)


def _role(npc):
    if npc.role:
        return npc.role
    if npc.id in TAVERN_STAFF:
        return "service"
    if npc.id in PATROL_ROUTES:
        return "guard"
    if npc.id in ON_CALL:
        return "on_call"
    return "worker"


@lru_cache(maxsize=4096)
def _break_start(seed, actor, day):
    rng = Random(f"npc-break:{seed}:{actor}:{day}")
    return rng.randrange(12 * HOUR_TICKS, 16 * HOUR_TICKS - BREAK_TICKS + 1)


@lru_cache(maxsize=4096)
def _tavern_days(seed, actor, week):
    days = range(week * 7, (week + 1) * 7)
    rng_keys = ((Random(f"npc-brain:{seed}:{actor}:{day}").random(), day) for day in days)
    return frozenset(day for _, day in sorted(rng_keys)[:3])


@lru_cache(maxsize=1024)
def _villager_evening(seed, day):
    rng = Random(f"npc-villagers:{seed}:{day}")
    return frozenset(rng.sample(_VILLAGER_IDS, len(VILLAGERS) // 2))


@lru_cache(maxsize=4096)
def _villager_route(seed, actor, day):
    rng = Random(f"npc-villager-route:{seed}:{actor}:{day}")
    stops = tuple(rng.sample(RESIDENT_STOPS, len(RESIDENT_STOPS)))
    return stops, rng.randrange(RESIDENT_STOP_TICKS)


def decide(npc, context):
    """Return the desired routine activity. Campaign handles travel to its destination."""
    clock = context.clock
    hour = clock // HOUR_TICKS
    role = _role(npc)
    if role == "service":
        return "work"
    if role == "on_call" and context.duty_event:
        return "work"
    if role == "auctioneer" and DAWN_HOUR <= hour < DUSK_HOUR:
        return "work"
    if context.needs.fatigue >= 90:
        return "sleep"
    if context.quest_visit and SHIFT_START <= hour < 20:
        return "work"
    if role == "guard":
        if hour < SHIFT_START or hour >= 18:
            on_duty = tuple(PATROL_ROUTES)[context.day % len(PATROL_ROUTES)]
            if npc.id == on_duty:
                return "patrol"
        elif hour == SHIFT_START:
            return "work"
    scheduled = next(activity for start, end, activity in SCHEDULE if start <= hour < end)
    if context.festival == "harvest" and npc.work == "market" and 17 <= hour < 19:
        return "work"
    if role == "villager" and 10 <= hour < 17:
        if context.festival == "fair" and npc.id in {"villager_2", "villager_5"}:
            return "market"
        if context.festival == "ship" and npc.id in {"villager_3", "villager_6", "villager_8"}:
            return "port"
    if role == "villager" and hour >= 19 and context.festival == "cards" and npc.id in {"villager_2", "villager_5"}:
        return "guild"
    if role == "villager":
        if scheduled == "work":
            return "break"
        if scheduled == "home" and npc.id in _villager_evening(context.seed, context.day):
            return "tavern"
        return scheduled
    if scheduled == "meal" and clock % HOUR_TICKS >= HOUR_TICKS // 2:
        return "walk"
    if scheduled == "work" and not context.visitor:
        break_start = _break_start(context.seed, npc.id, context.day)
        if break_start <= clock < break_start + BREAK_TICKS:
            return "break"
    if scheduled == "home" and context.day in _tavern_days(context.seed, npc.id, context.day // 7):
        needs = context.needs
        tavern_interest = (npc.sociability - 50 + (needs.sociability - 50) / 5
                           + npc.confidence_gap / 8 - max(0, needs.fatigue - 45) / 3)
        if needs.sociability > 15 and tavern_interest >= 0:
            return "tavern"
    return scheduled


def destination(npc, context, activity):
    """Return a map place, independent of the character's current location."""
    if activity == "market":
        return "market"
    if activity == "port":
        return "trade_port"
    if activity == "guild":
        return "guild_reception"
    if activity == "tavern":
        return "tavern"
    if activity == "patrol":
        route = PATROL_ROUTES[npc.id]
        return route[(context.tick // HOUR_TICKS) % len(route)]
    if activity in ("work", "walk"):
        return npc.work or npc.home
    if activity == "break" and context.weather not in SHELTER_WEATHER:
        if npc.role == "villager":
            stops, offset = _villager_route(context.seed, npc.id, context.day)
            slot = (context.clock + offset) // RESIDENT_STOP_TICKS
            return stops[slot % len(stops)]
        return OUTDOOR_BREAKS.get(npc.work, "square")
    return npc.home


def advance_needs(needs, activity, hours=1):
    """Update persistent needs from completed in-game hours at the actual activity."""
    if hours <= 0:
        return needs
    if activity == "sleep":
        return Needs(max(0, needs.fatigue - 4 * hours), needs.sociability)
    social = max(0, needs.sociability - 3 * hours) if activity == "tavern" else min(100, needs.sociability + hours)
    return Needs(min(100, needs.fatigue + hours), social)


def villager_look(seed, npc):
    number = _VILLAGER_IDS.index(npc.id)
    template = "villager_basket" if number % 2 == 0 else "villager_herbs"
    look = street_looks(f"{seed}:{npc.id}")[template]
    del look["activity"]
    return look


def current_position(transition, tick):
    path = transition["path"]
    fraction = max(0, min(1, (tick - transition["start_tick"]) / (transition["end_tick"] - transition["start_tick"])))
    remaining = fraction * transition["length"]
    for a, b in zip(path, path[1:]):
        length = dist(a, b)
        if length and remaining < length:
            weight = remaining / length
            return tuple(start + (end - start) * weight for start, end in zip(a, b))
        remaining -= length
    return tuple(path[-1])


def _routine_path(origin, target):
    if (origin in GUILD_PLACES) != (target in GUILD_PLACES) and "guild_gate" not in (origin, target):
        first = travel_path(origin, "guild_gate")
        second = travel_path("guild_gate", target)
        return (*first, *second[1:]) if first and second else ()
    return travel_path(origin, target)


def advance_routine(npc, context, state, *, activity=None):
    """Advance JSON-compatible movement and need state on the surface clock."""
    tick = context.tick
    hour = tick // HOUR_TICKS
    if activity is None:
        activity = decide(npc, context)
    target = destination(npc, context, activity)
    if state is None or (_role(npc) == "service" and activity == "work"
                         and (state["location"] != target or state.get("transition"))):
        return {"activity": activity, "location": target, "transition": None,
                "needs": asdict(context.needs), "hour": hour}
    transition = state.get("transition")
    location = state["location"]
    if transition and tick >= transition["end_tick"]:
        location = transition["to"]
        transition = None
    if not transition and location != target:
        origin = ARRIVALS[location]
        goal = ARRIVALS[target]
        if dist(origin, goal) < 0.01:
            location, transition = target, None
        elif path := _routine_path(location, target):
            speed = 3.5 if location in VISITS or target in VISITS else 4.6
            length = sum(dist(a, b) for a, b in zip(path, path[1:]))
            distance = length if target == npc.home else dist(origin, goal)
            duration = max(8, ceil(distance / (speed * TICK_SECONDS)))
            transition = {"from": location, "to": target, "path": [list(point) for point in path], "start_tick": tick,
                          "end_tick": tick + duration, "length": length}
    if state["hour"] == hour and state["activity"] == activity and state["location"] == location \
            and state["transition"] is transition:
        return state
    return {"activity": activity, "location": location, "transition": transition,
            "needs": asdict(context.needs), "hour": hour}


def routine_snapshot(npc, state, tick):
    transition = state.get("transition")
    if transition and tick < transition["end_tick"]:
        path = transition["path"]
        progress = max(0, (tick - transition["start_tick"]) / (transition["end_tick"] - transition["start_tick"]))
        position = current_position(transition, tick)
        return {"routine": "walk", "location": None, "position": position,
                "transition": {**transition, "origin": path[0], "target": path[-1], "progress": progress}}
    location = transition["to"] if transition else state["location"]
    activity = state["activity"]
    if activity == "sleep" and location != npc.home:
        activity = "idle"
    return {"routine": activity, "location": location, "position": ARRIVALS[location], "transition": None}
