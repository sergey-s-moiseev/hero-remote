"""Рюкзак, торговые цены и экипировка автономного героя."""
from dataclasses import dataclass


SLOTS = 8
STACK_LIMIT = 5
SELL_PRICE = {"junk": 2, "potion": 3, "fine_rolling_pin": 7, "fine_outfit": 7,
              "ironbound_rolling_pin": 9, "guard_outfit": 9,
              "rolling_pin": 2, "starter_outfit": 2, "pot_lid": 2}
BUY_PRICE = {"potion": 10, "fine_rolling_pin": 30, "fine_outfit": 30}
GEAR = {"rolling_pin": "main_hand", "fine_rolling_pin": "main_hand",
        "ironbound_rolling_pin": "main_hand", "pot_lid": "off_hand",
        "starter_outfit": "outfit", "fine_outfit": "outfit", "guard_outfit": "outfit"}
WEAPON_DAMAGE = {"rolling_pin": 8, "fine_rolling_pin": 10, "ironbound_rolling_pin": 11}
OUTFIT_ARMOR = {"starter_outfit": 0, "fine_outfit": 1, "guard_outfit": 2}
MAX_DURABILITY = {"main_hand": 32, "off_hand": 40, "outfit": 40}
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


def item_rarity(item, rarity=None):
    return rarity or DEFAULT_RARITY.get(item, "white")


def roll_rarity(value, level):
    return next((rarity for threshold, rarity in RARITY_THRESHOLDS if value < threshold * level // 5), "gray")


def equipment_rating(item, rarity):
    base = WEAPON_DAMAGE.get(item, OUTFIT_ARMOR.get(item, 1))
    return base + RARITY_BONUS[rarity], RARITY_RANK[rarity]


def gear_price(stack):
    capacity = MAX_DURABILITY[GEAR[stack.item]]
    durability = capacity if stack.durability is None else stack.durability
    price = SELL_PRICE[stack.item] + RARITY_BONUS[item_rarity(stack.item, stack.rarity)]
    return max(1, (price * durability + capacity - 1) // capacity)


def can_add(backpack, item):
    return len(backpack) < SLOTS or (
        item not in GEAR and any(s.item == item and s.quantity < STACK_LIMIT for s in backpack)
    )


def add(backpack, item, durability=None, rarity=None):
    if item not in GEAR:
        for stack in backpack:
            if stack.item == item and stack.quantity < STACK_LIMIT:
                stack.quantity += 1
                return True
    if len(backpack) >= SLOTS:
        return False
    backpack.append(Stack(item, durability=durability, rarity=rarity))
    return True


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
