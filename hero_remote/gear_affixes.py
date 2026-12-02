"""Rollable equipment properties and their localized card descriptions."""

_CONDITIONS = {
    "always": ("Пока вещь надета", "While equipped"),
    "day": ("Днём", "By day"),
    "night": ("Ночью", "At night"),
    "outdoors": ("Вне города на поверхности", "In the open country"),
    "dungeon": ("В подземелье", "Underground"),
    "quest": ("При активном поручении", "With an active quest"),
    "free": ("Без активного поручения", "With no active quest"),
    "solo": ("Без отряда", "Without a party"),
    "party": ("В отряде", "In a party"),
    "coast": ("На побережье", "On the coast"),
}

_EFFECTS = {
    "attack": ("+{n} к урону обычной атаки", "+{n} basic attack damage", 1, 2),
    "strike": ("+{n} к урону сильного удара", "+{n} heavy strike damage", 1, 2),
    "magic": ("+{n} к урону заклинаний", "+{n} spell damage", 1, 2),
    "armor": ("+{n} к броне", "+{n} armor", 1, 1),
    "guard": ("+{n} к броне при защите или побеге", "+{n} armor when defending or fleeing", 1, 2),
    "incoming": ("−{n} к получаемому урону в бою", "−{n} incoming combat damage", 1, 1),
    "heal_low": ("+{n} к лечению при здоровье ниже половины", "+{n} healing below half health", 1, 2),
    "regen": ("восстанавливает {n}% здоровья в минуту", "restores {n}% health per minute", 1, 1),
    "flee": ("+{n} п. п. к шансу побега", "+{n} percentage points to escape chance", 4, 8),
    "find": ("+{n} к находчивости при обыске сундуков", "+{n} find when searching chests", 5, 10),
}

_COMMON = {
    "always": ("attack", "strike", "magic", "armor", "heal_low"),
    "day": ("attack", "magic", "guard", "regen", "flee"),
    "night": ("strike", "magic", "incoming", "heal_low", "find"),
    "outdoors": ("attack", "strike", "armor", "incoming", "flee"),
    "dungeon": ("magic", "guard", "heal_low", "regen", "find"),
    "quest": ("attack", "strike", "incoming", "regen", "find"),
    "free": ("magic", "armor", "guard", "heal_low", "flee"),
    "solo": ("attack", "strike", "incoming", "heal_low", "flee"),
    "party": ("strike", "magic", "armor", "guard", "regen"),
    "coast": ("attack", "strike", "armor", "heal_low", "flee"),
}

_RARE = {
    ("day", "outdoors"): (("attack", "flee"), ("strike", "guard"), ("magic", "armor"),
                          ("incoming", "heal_low"), ("armor", "regen")),
    ("night", "outdoors"): (("attack", "incoming"), ("strike", "armor"), ("magic", "flee"),
                            ("guard", "regen"), ("heal_low", "flee")),
    ("dungeon", "quest"): (("attack", "find"), ("strike", "incoming"), ("magic", "heal_low"),
                           ("guard", "find"), ("armor", "regen")),
    ("dungeon", "solo"): (("attack", "armor"), ("strike", "flee"), ("magic", "find"),
                          ("guard", "heal_low"), ("incoming", "regen")),
    ("dungeon", "party"): (("attack", "guard"), ("strike", "find"), ("magic", "incoming"),
                           ("armor", "heal_low"), ("regen", "find")),
    ("outdoors", "quest"): (("attack", "armor"), ("strike", "regen"), ("magic", "guard"),
                            ("guard", "heal_low"), ("incoming", "flee")),
    ("outdoors", "free"): (("attack", "regen"), ("strike", "heal_low"), ("magic", "incoming"),
                           ("armor", "flee"), ("guard", "incoming")),
    ("night", "solo"): (("attack", "heal_low"), ("strike", "incoming"), ("magic", "regen"),
                       ("armor", "guard"), ("incoming", "flee")),
    ("day", "party"): (("attack", "armor"), ("strike", "heal_low"), ("magic", "guard"),
                       ("incoming", "regen"), ("guard", "flee")),
    ("coast", "party"): (("attack", "guard"), ("strike", "armor"), ("magic", "regen"),
                         ("incoming", "heal_low"), ("armor", "flee")),
}


def _affix(conditions, effects, *, rare=False):
    affix_id = ".".join(("rare" if rare else "common", *conditions, *effects))
    return {
        "id": affix_id,
        "rule": "affix",
        "rare": rare,
        "conditions": frozenset(conditions),
        "effects": {effect: _EFFECTS[effect][3 if rare else 2] for effect in effects},
        "text": _description(conditions, effects, rare, 0),
        "text_en": _description(conditions, effects, rare, 1),
    }


def _description(conditions, effects, rare, language):
    when = " · ".join(_CONDITIONS[condition][language].lower() for condition in conditions).capitalize()
    bonuses = ", ".join(_EFFECTS[effect][language].format(n=_EFFECTS[effect][3 if rare else 2])
                        for effect in effects)
    return f"{when} — {bonuses}."


COMMON_AFFIXES = {row["id"]: row for condition, effects in _COMMON.items()
                  for effect in effects for row in (_affix((condition,), (effect,)),)}
RARE_AFFIXES = {row["id"]: row for conditions, pairs in _RARE.items()
                for pair in pairs for row in (_affix(conditions, pair, rare=True),)}
AFFIXES = COMMON_AFFIXES | RARE_AFFIXES
