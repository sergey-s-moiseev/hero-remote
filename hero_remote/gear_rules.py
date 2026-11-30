"""Расчёт эффектов происхождения вещи без состояния кампании."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType

from .enemy_tags import ENEMY_TAGS


RULE_VALUES = {
    "on_quest": 1,
    "in_place": 2,
    "sturdy": {"durability_multiplier": 1.5, "repair_discount": 0.25},
    "wounded_heal": 2,
    "vs_tag": 2,
    "at_night": 1,
    "when_guarding": 2,
}
_COAST_PLACES = frozenset(("coast_road", "sea_pier", "trade_port"))


@dataclass(frozen=True)
class RuleContext:
    on_quest: bool = False
    location: str | None = None
    destination: str | None = None
    at_night: bool = False
    enemy_kind: str | None = None
    hp: int = 0
    max_hp: int = 0
    guarding: bool = False


@dataclass(frozen=True, slots=True)
class GearModifiers:
    vs_kind: Mapping[str, int] = field(default_factory=dict)
    guard: int = 0
    heal_low: int = 0

    def __post_init__(self):
        object.__setattr__(self, "vs_kind", MappingProxyType(dict(self.vs_kind)))

    def __deepcopy__(self, memo):
        return self


def rule_bonus(item, context: RuleContext) -> dict[str, int]:
    """Оценить правило по полям `slot`, `rule` и `tags` описания вещи."""
    rule = item.get("rule")
    damage = armor = bonus = healing = 0
    if (
        (rule == "on_quest" and context.on_quest)
        or (rule == "in_place" and (context.location in _COAST_PLACES or context.destination in _COAST_PLACES))
        or (rule == "at_night" and context.at_night)
    ):
        bonus = RULE_VALUES[rule]
        slot = item["slot"]
        if slot == "main_hand":
            damage = bonus
        elif slot in ("off_hand", "outfit"):
            armor = bonus
    elif rule == "vs_tag":
        enemy_tags = ENEMY_TAGS.get(context.enemy_kind, ())
        if any(tag in enemy_tags for tag in item["tags"]):
            damage = RULE_VALUES[rule]
    elif rule == "when_guarding" and context.guarding:
        armor = RULE_VALUES[rule]
    elif rule == "wounded_heal" and 2 * context.hp < context.max_hp:
        healing = RULE_VALUES[rule]
    # Sturdy changes durability and repair cost instead of combat stats.
    return {"damage": damage, "armor": armor, "bonus": bonus, "healing": healing}
