"""Рюкзак, торговые цены и экипировка автономного героя."""
from dataclasses import dataclass

from .equipment import (CATALOG, FAMILIES, GEAR_SCARS, GEAR_SCAR_INDEX, RECIPE_CATALOG, RECIPE_ORIGINS, RECIPE_PAIRS,
                        STARTER_EQUIPMENT, TWO_HANDED_SHAPES, item_full_name)
from .gear_rules import RULE_VALUES, RuleContext, rule_bonus
from .progression import CLASSES


SLOTS = 8
STACK_LIMIT = 5
MAX_SCARS = 3
SELL_PRICE = {"junk": 2, "potion": 3, "fine_rolling_pin": 7, "fine_outfit": 7,
              "ironbound_rolling_pin": 9, "guard_outfit": 9,
              "rolling_pin": 2, "starter_outfit": 2, "pot_lid": 2}
BUY_PRICE = {"potion": 10, "fine_rolling_pin": 30, "fine_outfit": 30}
GEAR = {"rolling_pin": "main_hand", "fine_rolling_pin": "main_hand",
        "ironbound_rolling_pin": "main_hand", "pot_lid": "off_hand",
        "starter_outfit": "outfit", "fine_outfit": "outfit", "guard_outfit": "outfit"}
WEAPON_DAMAGE = {"rolling_pin": 8, "fine_rolling_pin": 10, "ironbound_rolling_pin": 11}
OUTFIT_ARMOR = {"starter_outfit": 0, "fine_outfit": 1, "guard_outfit": 2}
MAX_DURABILITY = {"main_hand": 32, "off_hand": 40, "outfit": 40, "accessory": 48}
ITEM_NAMES = {"junk": "Вещественные доказательства", "potion": "Зелье «Ещё поживём»", "rolling_pin": "Скалка семейного убеждения",
              "starter_outfit": "Выходная одежда на каждый день", "pot_lid": "Крышка от котла полевой обороны",
              "fine_rolling_pin": "Улучшенная скалка", "ironbound_rolling_pin": "Окованная скалка",
              "fine_outfit": "Улучшенная одежда", "guard_outfit": "Доспех дозорного"}
_EQUIPMENT = CATALOG | RECIPE_CATALOG
GEAR.update({item: entry.slot for item, entry in _EQUIPMENT.items()})
SELL_PRICE.update({item: entry.sell_price for item, entry in _EQUIPMENT.items()})
ITEM_NAMES.update({item: entry.name for item, entry in _EQUIPMENT.items()})
SPOKEN_ITEM_NAMES = {
    "junk": "добыча", "potion": "зелье", "rolling_pin": "скалка",
    "starter_outfit": "одежда", "pot_lid": "крышка", "fine_rolling_pin": "скалка",
    "ironbound_rolling_pin": "скалка", "fine_outfit": "одежда", "guard_outfit": "доспех",
    **{item: FAMILIES[item.split(".", 1)[0]].name.lower() for item in CATALOG},
    **{item: "дверь" if recipe.base == "door" else RECIPE_PAIRS[f"{recipe.base}.{recipe.conversion}"]["noun"]["nom"]
       for item, recipe in RECIPE_CATALOG.items()},
}
WEAPON_DAMAGE.update({item: entry.damage for item, entry in _EQUIPMENT.items() if entry.slot == "main_hand"})
OUTFIT_ARMOR.update({item: entry.armor for item, entry in _EQUIPMENT.items() if entry.slot == "outfit"})
SHIELD_ARMOR = {"pot_lid": 1, **{item: entry.armor for item, entry in _EQUIPMENT.items()
                                 if entry.slot == "off_hand"}}
UNARMED_DAMAGE = 4
REPLACEMENTS = {
    "main_hand": ("rolling_pin", 6),
    "off_hand": ("pot_lid", 5),
    "outfit": ("starter_outfit", 5),
}
RARITY_BONUS = {"gray": 0, "white": 0, "green": 1, "blue": 2, "purple": 3, "gold": 5}
RARITY_RANK = {rarity: rank for rank, rarity in enumerate(RARITY_BONUS)}
RARITY_THRESHOLDS = ((10, "gold"), (100, "purple"), (500, "blue"), (2000, "green"), (5000, "white"))
RARITY_ROLLS = 10_000
DEFAULT_RARITY = {"junk": "gray", "fine_rolling_pin": "green", "fine_outfit": "green",
                  "ironbound_rolling_pin": "blue", "guard_outfit": "blue"}
SKILLS_BY_SLOT = {
    "main_hand": ("attack", "strike", "magic"),
    "off_hand": ("defend",),
    "outfit": ("healing",),
}


@dataclass
class Stack:
    item: str
    quantity: int = 1
    durability: int | None = None
    rarity: str | None = None
    scars: tuple[str, ...] = ()
    uid: int | None = None

    def __post_init__(self):
        self.scars = tuple(dict.fromkeys(self.scars))[:MAX_SCARS]


def item_rarity(item, rarity=None):
    return rarity or DEFAULT_RARITY.get(item, "white")


def roll_rarity(value, level):
    return next((rarity for threshold, rarity in RARITY_THRESHOLDS if value < threshold * level // 5), "gray")


def item_bonuses(item, rarity):
    entry = _EQUIPMENT.get(item)
    quality = RARITY_BONUS[rarity]
    if entry:
        bonus = entry.bonus + quality
        return {entry.skill: bonus} if bonus else {}
    return dict.fromkeys(SKILLS_BY_SLOT[GEAR[item]], quality) if quality and item in GEAR else {}


def gear_allowed(item, specialization):
    if not specialization or GEAR[item] == "accessory":
        return True
    if item == "guard_outfit":
        return specialization == "class_knight"
    if recipe := RECIPE_CATALOG.get(item):
        return specialization in recipe.classes
    entry = CATALOG.get(item)
    return entry is None or entry.shape in CLASSES[specialization].gear_types


def occupies_both_hands(item):
    if recipe := RECIPE_CATALOG.get(item):
        return recipe.two_handed
    entry = CATALOG.get(item)
    return entry is not None and entry.shape in TWO_HANDED_SHAPES


def equipment_rating(item, rarity, specialization=None):
    entry = _EQUIPMENT.get(item)
    if entry:
        base = entry.damage + entry.armor
        usable = (not specialization or entry.skill in ("attack", "defend", "healing", CLASSES[specialization].ability))
        return base + (entry.bonus + RARITY_BONUS[rarity]) / 2 * usable, RARITY_RANK[rarity]
    base = WEAPON_DAMAGE.get(item, OUTFIT_ARMOR.get(item, SHIELD_ARMOR.get(item, 0)))
    return base + RARITY_BONUS[rarity], RARITY_RANK[rarity]


def contextual_rating(item, rarity=None, specialization=None, *, context: RuleContext | None = None):
    score, quality = equipment_rating(item, item_rarity(item, rarity), specialization)
    recipe = RECIPE_CATALOG.get(item)
    if recipe and context is not None:
        modifiers = rule_bonus({"slot": recipe.slot, "rule": recipe.rule, "tags": recipe.tags}, context)
        score += modifiers["damage"] + modifiers["armor"]
        if not specialization or recipe.skill in ("attack", "defend", "healing", CLASSES[specialization].ability):
            score += modifiers["bonus"] / 2
    return score, quality


def acceptable(scores):
    if not scores:
        return ()
    best = max(scores.values())
    minimum = best - max(1, round(0.08 * best))
    return tuple(sorted((uid for uid, score in scores.items() if score >= minimum), key=lambda uid: (-scores[uid], uid)))


def describe_item(item, rarity=None, *, visual=False, context: RuleContext | None = None, scars=()):
    entry = _EQUIPMENT.get(item)
    slot = GEAR.get(item)
    rarity = item_rarity(item, rarity)
    row = {"name": ITEM_NAMES[item], "slot": slot,
           "bonuses": item_bonuses(item, rarity)}
    if slot:
        row.update(level=entry.level if entry else 1, damage=WEAPON_DAMAGE.get(item, 0),
                   armor=OUTFIT_ARMOR.get(item, SHIELD_ARMOR.get(item, 0)))
        if visual:
            row["rarity"] = rarity
    if entry:
        row["shape"] = entry.shape
        if visual:
            row["visual"] = entry.visual()
    if recipe := RECIPE_CATALOG.get(item):
        origin = RECIPE_ORIGINS[recipe.origin]
        rule = recipe.rule
        descriptor = {"slot": slot, "rule": rule, "tags": recipe.tags}
        active = rule == "sturdy" or (context is not None and any(rule_bonus(descriptor, context).values()))
        row.update(origin=recipe.origin, origin_name=origin["name"], domain=recipe.domain,
                   caption=recipe.caption, rule=rule, rule_text=origin["text"], rule_active=active)
    marks = [mark for mark in scars if mark in GEAR_SCARS]
    if marks:
        row["scars"] = [{"id": mark, "name": GEAR_SCARS[mark]["name"], "note": GEAR_SCARS[mark]["note"]}
                        for mark in marks]
    if marks and (item in RECIPE_CATALOG or item in STARTER_EQUIPMENT):
        row["name"] = item_full_name(item, marks)
    if marks and "visual" in row:
        row["visual"]["scars"] = marks
        row["visual"]["scar_indices"] = [GEAR_SCAR_INDEX[mark] for mark in marks]
    return row


def shop_price(item):
    return BUY_PRICE[item] if item in BUY_PRICE else SELL_PRICE[item] * 3


def max_durability(item):
    capacity = MAX_DURABILITY[GEAR[item]]
    if (recipe := RECIPE_CATALOG.get(item)) and recipe.rule == "sturdy":
        return int(capacity * RULE_VALUES["sturdy"]["durability_multiplier"])
    return capacity


def gear_price(stack):
    capacity = max_durability(stack.item)
    durability = capacity if stack.durability is None else stack.durability
    price = SELL_PRICE[stack.item] + RARITY_BONUS[item_rarity(stack.item, stack.rarity)]
    return max(1, (price * durability + capacity - 1) // capacity)


def can_add(backpack, item):
    return len(backpack) < SLOTS or (
        item not in GEAR and any(s.item == item and s.quantity < STACK_LIMIT for s in backpack)
    )


def add(backpack, item, durability=None, rarity=None, *, scars=(), uid=None):
    if item not in GEAR:
        for stack in backpack:
            if stack.item == item and stack.quantity < STACK_LIMIT:
                stack.quantity += 1
                return True
    if len(backpack) >= SLOTS:
        return False
    backpack.append(Stack(item, durability=durability, rarity=rarity, scars=scars, uid=uid))
    return True


def take_equipment(backpack, stack):
    index = next(index for index, candidate in enumerate(backpack) if candidate is stack)
    backpack.pop(index)


def remove(backpack, item):
    for i, stack in enumerate(backpack):
        if stack.item == item:
            if stack.quantity == 1:
                del backpack[i]
            else:
                stack.quantity -= 1
            return True
    return False


def count(backpack, item):
    return sum(stack.quantity for stack in backpack if stack.item == item)
