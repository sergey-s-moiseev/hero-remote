"""World weather on the shared surface clock."""

from functools import lru_cache
from hashlib import sha256
from itertools import count
from random import Random

from .world import DAY_CYCLE_TICKS


_SLOTS_PER_DAY = 6
WEATHER_SLOT_TICKS = DAY_CYCLE_TICKS // _SLOTS_PER_DAY
_KINDS = ("clear", "cloudy", "rain", "fog", "storm")
_WEIGHTS = (45, 25, 18, 8, 4)
_SURFACE_SPEED = {"rain": 0.85, "fog": 0.9, "storm": 0.7}


def surface_speed(kind):
    return _SURFACE_SPEED.get(kind, 1)


def weather_placement_seed(seed):
    digest = sha256(f"weather-visual:{seed}".encode()).digest()
    return int.from_bytes(digest[:4], "big") & 0x7fffffff


@lru_cache(maxsize=4096)
def _slot_choice(seed, index):
    """Return a redraw, or None when this slot inherits its predecessor."""
    day, slot = divmod(index, _SLOTS_PER_DAY)
    rng = Random(f"weather:{seed}:{day}:{slot}")
    if index == 0:
        return rng.choices(_KINDS[:2], _WEIGHTS[:2])[0]
    if rng.random() < 0.60:
        return None
    return rng.choices(_KINDS, _WEIGHTS)[0]


@lru_cache(maxsize=4096)
def _weather_slot(seed, index):
    kind = None
    since = index
    # A redraw can repeat the current kind. Only different redraws bound a run.
    for slot in range(index, -1, -1):
        choice = _slot_choice(seed, slot)
        if choice is None:
            continue
        if kind is not None and choice != kind:
            break
        kind, since = choice, slot

    for slot in count(index + 1):
        choice = _slot_choice(seed, slot)
        if choice is not None and choice != kind:
            return kind, since * WEATHER_SLOT_TICKS, slot * WEATHER_SLOT_TICKS


def weather_for(seed, tick):
    """Return the kind and the start and end ticks of its continuous run."""
    return _weather_slot(seed, max(0, tick) // WEATHER_SLOT_TICKS)
