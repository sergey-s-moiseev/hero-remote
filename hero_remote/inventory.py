"""Рюкзак, торговые цены и экипировка автономного героя."""
from dataclasses import dataclass
from math import ceil
from random import Random

from .equipment import (CATALOG, FAMILIES, GEAR_SCARS, GEAR_SCAR_INDEX, RECIPE_CATALOG, RECIPE_ORIGINS, RECIPE_PAIRS,
                        STARTER_EQUIPMENT, TWO_HANDED_SHAPES, item_full_name, set_details)
from .gear_affixes import AFFIXES, COMMON_AFFIXES, RARE_AFFIXES
from .gear_rules import RULE_VALUES, RuleContext, rule_bonus
from .potions import TONICS
from .progression import CLASSES


SLOTS = 8
STACK_LIMIT = 5
MAX_SCARS = 3
SELL_PRICE = {"junk": 2, "potion": 3, "fine_rolling_pin": 7, "fine_outfit": 7,
              "ironbound_rolling_pin": 9, "guard_outfit": 9,
              "rolling_pin": 2, "starter_outfit": 2, "pot_lid": 2}
BUY_PRICE = {"potion": 10, "fine_rolling_pin": 30, "fine_outfit": 30}
BUY_PRICE.update({item: tonic.price for item, tonic in TONICS.items()})
SELL_PRICE.update({item: tonic.price // 3 for item, tonic in TONICS.items()})
GEAR = {"rolling_pin": "main_hand", "fine_rolling_pin": "main_hand",
        "ironbound_rolling_pin": "main_hand", "pot_lid": "off_hand",
        "starter_outfit": "outfit", "fine_outfit": "outfit", "guard_outfit": "outfit"}
WEAPON_DAMAGE = {"rolling_pin": 8, "fine_rolling_pin": 10, "ironbound_rolling_pin": 11}
OUTFIT_ARMOR = {"starter_outfit": 0, "fine_outfit": 1, "guard_outfit": 2}
MAX_DURABILITY = {"main_hand": 32, "off_hand": 40, "outfit": 40, "accessory": 48, "head": 36, "back": 44}
ITEM_NAMES = {"junk": "Вещественные доказательства", "potion": "Зелье «Ещё поживём»", "rolling_pin": "Скалка семейного убеждения",
              "starter_outfit": "Выходная одежда на каждый день", "pot_lid": "Крышка от котла полевой обороны",
              "fine_rolling_pin": "Улучшенная скалка", "ironbound_rolling_pin": "Окованная скалка",
              "fine_outfit": "Улучшенная одежда", "guard_outfit": "Доспех дозорного"}
_EQUIPMENT = CATALOG | RECIPE_CATALOG
FIXED_GEAR_THUMBNAILS = {
    "rolling_pin": "rolling-pin", "fine_rolling_pin": "fine-rolling-pin",
    "ironbound_rolling_pin": "ironbound-rolling-pin", "pot_lid": "pot-lid",
    "starter_outfit": "starter-outfit", "fine_outfit": "fine-outfit", "guard_outfit": "guard-outfit",
}


def gear_thumbnail(item):
    if recipe := RECIPE_CATALOG.get(item):
        return f"recipes/{recipe.base}-{recipe.conversion}"
    if item in CATALOG:
        return f'legacy/{item.split(".", 1)[0].replace("_", "-")}'
    return FIXED_GEAR_THUMBNAILS.get(item)


GEAR.update({item: entry.slot for item, entry in _EQUIPMENT.items()})
SELL_PRICE.update({item: entry.sell_price for item, entry in _EQUIPMENT.items()})
ITEM_NAMES.update({item: entry.name for item, entry in _EQUIPMENT.items()})
ITEM_NAMES.update({item: tonic.name for item, tonic in TONICS.items()})
SPOKEN_ITEM_NAMES = {
    "junk": "добыча", "potion": "зелье", "rolling_pin": "скалка",
    "starter_outfit": "одежда", "pot_lid": "крышка", "fine_rolling_pin": "скалка",
    "ironbound_rolling_pin": "скалка", "fine_outfit": "одежда", "guard_outfit": "доспех",
    **{item: tonic.name.lower() for item, tonic in TONICS.items()},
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

PROPERTY_VARIANTS = tuple(tuple(origin for origin, entry in RECIPE_ORIGINS.items() if entry["rule"] == rule)
                          for rule in RULE_VALUES)
PROPERTY_DEFINITIONS = RECIPE_ORIGINS | AFFIXES
COMMON_PROPERTY_VARIANTS = (*PROPERTY_VARIANTS, *((affix,) for affix in COMMON_AFFIXES))
AFFIX_RATING = {"attack": .5, "strike": .5, "magic": .5, "guard": .4, "heal_low": .4,
                "incoming": 1, "regen": .6, "flee": .04, "find": .04}


@dataclass
class Stack:
    item: str
    quantity: int = 1
    durability: int | None = None
    rarity: str | None = None
    scars: tuple[str, ...] = ()
    uid: int | None = None
    property_ids: tuple[str, ...] = ()

    def __post_init__(self):
        self.scars = tuple(dict.fromkeys(self.scars))[:MAX_SCARS]
        self.property_ids = tuple(self.property_ids)


def item_rarity(item, rarity=None):
    if (recipe := RECIPE_CATALOG.get(item)) and recipe.set_id:
        return "gold"
    return rarity or DEFAULT_RARITY.get(item, "white")


def roll_properties(item, rarity=None, *, seed=None, keep=(), legacy=False):
    rank = RARITY_RANK[item_rarity(item, rarity)]
    count = max(0, rank - RARITY_RANK["white"])
    if item not in GEAR or not count:
        return ()
    rng = Random(f"gear-properties:{seed if seed is not None else item}")
    chosen = {}
    epic = rank >= RARITY_RANK["purple"]
    for prop_id in keep:
        prop = PROPERTY_DEFINITIONS.get(prop_id)
        if prop and (epic or not prop.get("rare")):
            chosen.setdefault(prop_id if prop["rule"] == "affix" else prop["rule"], prop_id)
    if len(chosen) >= count:
        return tuple(chosen.values())[:count]
    if epic and not legacy and not any(prop_id in RARE_AFFIXES for prop_id in chosen.values()):
        rare = rng.choice(tuple(RARE_AFFIXES))
        chosen[rare] = rare
    variants = PROPERTY_VARIANTS if legacy else COMMON_PROPERTY_VARIANTS
    pool = [group for group in variants
            if (group[0] if group[0] in AFFIXES else RECIPE_ORIGINS[group[0]]["rule"]) not in chosen]
    return (*chosen.values(), *(rng.choice(group) for group in rng.sample(pool, count - len(chosen))))


def gear_properties(item, rarity=None, property_ids=()):
    rank = RARITY_RANK[item_rarity(item, rarity)]
    if item not in GEAR or rank < RARITY_RANK["green"]:
        return ()
    return tuple({**prop, "slot": GEAR[item]}
                 for prop_id in (property_ids or roll_properties(item, rarity))
                 if (prop := PROPERTY_DEFINITIONS.get(prop_id))
                 and (rank >= RARITY_RANK["purple"] or not prop.get("rare")))


def equipment_stats(item, rarity=None):
    rarity = item_rarity(item, rarity)
    adjustment = -1 if rarity == "gray" else RARITY_BONUS[rarity]
    damage = max(1, WEAPON_DAMAGE[item] + adjustment) if WEAPON_DAMAGE.get(item) else 0
    slot = GEAR.get(item)
    armor = 0
    if slot in ("outfit", "off_hand"):
        armor = max(0, OUTFIT_ARMOR.get(item, SHIELD_ARMOR.get(item, 0)) + adjustment)
    elif slot in ("head", "back"):
        armor = max(0, RECIPE_CATALOG[item].armor - int(rarity == "gray"))
    return damage, armor


def roll_rarity(value, level):
    return next((rarity for threshold, rarity in RARITY_THRESHOLDS if value < threshold * level // 5), "gray")


def item_bonuses(item, rarity):
    entry = _EQUIPMENT.get(item)
    quality = RARITY_BONUS[rarity]
    if entry:
        bonus = entry.bonus + quality
        return {entry.skill: bonus} if bonus else {}
    return dict.fromkeys(SKILLS_BY_SLOT[GEAR[item]], quality) if quality and item in GEAR else {}


def property_skills(item):
    if entry := _EQUIPMENT.get(item):
        return (entry.skill,)
    return SKILLS_BY_SLOT.get(GEAR[item], ())


def gear_allowed(item, specialization):
    recipe = RECIPE_CATALOG.get(item)
    if recipe and recipe.set_id:
        return specialization in recipe.classes
    if not specialization or GEAR[item] == "accessory":
        return True
    if item == "guard_outfit":
        return specialization == "class_knight"
    if recipe:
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
    base = sum(equipment_stats(item, rarity))
    if entry:
        usable = (not specialization or entry.skill in ("attack", "defend", "healing", CLASSES[specialization].ability))
        base += (entry.bonus + RARITY_BONUS[rarity]) / 2 * usable
    return base, RARITY_RANK[rarity]


def contextual_rating(item, rarity=None, specialization=None, *, context: RuleContext | None = None, property_ids=()):
    score, quality = equipment_rating(item, item_rarity(item, rarity), specialization)
    if context is not None:
        for prop in gear_properties(item, rarity, property_ids):
            modifiers = rule_bonus(prop, context)
            score += modifiers["damage"] + modifiers["armor"] + modifiers["bonus"] / 2
            if prop["rule"] == "affix":
                score += sum(modifiers.get(effect, 0) * weight for effect, weight in AFFIX_RATING.items())
    return score, quality


def acceptable(scores):
    if not scores:
        return ()
    best = max(scores.values())
    minimum = best - max(1, round(0.08 * best))
    return tuple(sorted((uid for uid, score in scores.items() if score >= minimum), key=lambda uid: (-scores[uid], uid)))


def describe_item(item, rarity=None, *, visual=False, context: RuleContext | None = None, scars=(), property_ids=()):
    entry = _EQUIPMENT.get(item)
    slot = GEAR.get(item)
    rarity = item_rarity(item, rarity)
    row = {"name": ITEM_NAMES[item], "slot": slot,
           "bonuses": item_bonuses(item, rarity)}
    if item == "potion" or item in TONICS:
        row["cooldown"] = "healing"
        row["description"] = TONICS[item].description if item in TONICS else "Восстанавливает здоровье."
    if slot:
        damage, armor = equipment_stats(item, rarity)
        row.update(level=entry.level if entry else 1, damage=damage, armor=armor,
                   max_durability=max_durability(item, rarity, property_ids), thumbnail=gear_thumbnail(item))
        properties = gear_properties(item, rarity, property_ids)
        row["special_properties"] = [
            {"id": prop["id"], "text": prop["text"], "text_en": prop["text_en"], "rare": prop["rare"],
             "active": any(rule_bonus(prop, context).values()) if context is not None else None}
            if prop["rule"] == "affix" else
            {"id": prop["rule"], "text": prop["text"], "active": prop["rule"] == "sturdy"
             or (context is not None and any(rule_bonus(prop, context).values()))}
            for prop in properties
        ]
        if visual:
            row["rarity"] = rarity
    if entry:
        row["shape"] = entry.shape
        if visual:
            row["visual"] = entry.visual()
    if recipe := RECIPE_CATALOG.get(item):
        origin = RECIPE_ORIGINS[recipe.origin]
        row.update(origin=recipe.origin, origin_name=origin["name"], domain=recipe.domain,
                   caption=recipe.caption)
        if recipe.slot in ("head", "back"):
            row["model"] = recipe.model
        if recipe.set_id:
            row["set"] = set_details(recipe.set_id)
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


def repair_price(missing, factor=1):
    return ceil(missing * factor / 2)


def max_durability(item, rarity=None, property_ids=()):
    capacity = MAX_DURABILITY[GEAR[item]]
    if any(prop["rule"] == "sturdy" for prop in gear_properties(item, rarity, property_ids)):
        return int(capacity * RULE_VALUES["sturdy"]["durability_multiplier"])
    return capacity


def gear_price(stack):
    capacity = max_durability(stack.item, stack.rarity, stack.property_ids)
    durability = capacity if stack.durability is None else min(capacity, stack.durability)
    price = SELL_PRICE[stack.item] + RARITY_BONUS[item_rarity(stack.item, stack.rarity)]
    return max(1, (price * durability + capacity - 1) // capacity)


def can_add(backpack, item):
    return len(backpack) < SLOTS or (
        item not in GEAR and any(s.item == item and s.quantity < STACK_LIMIT for s in backpack)
    )


def add(backpack, item, durability=None, rarity=None, *, scars=(), uid=None, property_ids=()):
    if item not in GEAR:
        for stack in backpack:
            if stack.item == item and stack.quantity < STACK_LIMIT:
                stack.quantity += 1
                return True
    if len(backpack) >= SLOTS:
        return False
    backpack.append(Stack(item, durability=durability, rarity=rarity, scars=scars, uid=uid, property_ids=property_ids))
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
