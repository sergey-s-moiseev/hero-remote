"""Общий справочник классов, характеристик и допусков к экипировке."""
from dataclasses import dataclass


APTITUDES = {
    "brawn": "Мускулы по накладной",
    "magic": "Чутьё на чудеса",
    "agility": "Ловкость рук",
    "care": "Добросердечие под роспись",
}
ABILITY_NAMES = {
    "strike": "Веский удар",
    "magic": "Бытовое заклинание",
    "distract": "Отвлекающий манёвр",
    "first_aid": "Срочная перевязка",
}
RESPEC_COST = 25
RESPEC_SECONDS = 24 * 60 * 60
MAX_HERO_LEVEL = 100

# Round each term up independently so rounding never changes later thresholds.
LEVEL_XP = tuple(-(-40 * 3 ** step // 2 ** step) for step in range(MAX_HERO_LEVEL - 1))


def next_level_xp(level: int) -> int | None:
    return LEVEL_XP[level - 1] if level < MAX_HERO_LEVEL else None


@dataclass(frozen=True)
class HeroClass:
    name: str
    aptitude: str
    role: str
    ability: str
    equipment_description: str
    gear_types: frozenset[str]
    icon: int
    name_color: str


LIGHT_ARMOR = frozenset(("vest", "quilt", "leather", "coat"))
FIGHTER_ARMOR = LIGHT_ARMOR | {"scales", "mail", "lamellar", "brigandine", "plate"}

CLASSES = {
    "class_knight": HeroClass(
        "Рыцарь по вызову", "brawn", "tank", "strike",
        "Клинки, тяжёлое оружие, щиты и доспехи",
        FIGHTER_ARMOR | {"sword", "sabre", "rapier", "dagger", "axe", "double_axe", "hammer",
                         "mace", "spear", "halberd", "round_shield", "kite_shield", "tower_shield",
                         "bone_shield"}, 0, "#ffd48a"),
    "class_mage": HeroClass(
        "Маг бытового назначения", "magic", "damage", "magic",
        "Посохи, жезлы, фокусы, гримуары и ткань",
        frozenset(("staff", "wand", "focus", "tome", "robe", "vest", "quilt")), 1, "#d9b8ff"),
    "class_trickster": HeroClass(
        "Специалист по лазейкам", "agility", "damage", "distract",
        "Лёгкие клинки, стрелковое оружие, круглые щиты и лёгкая броня",
        LIGHT_ARMOR | {"rapier", "sabre", "dagger", "bow", "crossbow", "sling", "round_shield"}, 2, "#9be5fa"),
    "class_healer": HeroClass(
        "Лекарь по гарантийному талону", "care", "healer", "first_aid",
        "Посохи, булавы, фонари, ткань и мантии",
        frozenset(("staff", "mace", "lantern", "robe", "vest", "quilt")), 3, "#adf3b2"),
}
CLASS_NAMES = {key: profile.name for key, profile in CLASSES.items()}


def class_candidates(aptitudes):
    highest = max(aptitudes.values(), default=0)
    return tuple(key for key, profile in CLASSES.items()
                 if aptitudes.get(profile.aptitude, 0) == highest)


def allocate_aptitudes(mind, level, current=None, *, focus=None):
    traits, preferences = mind.traits, mind.preferences
    affinity = {
        "brawn": traits.bravery / 3 + preferences.get("melee", 50),
        "magic": traits.curiosity / 3 + preferences.get("magic", 50),
        "agility": (100 - traits.bravery) / 3 + preferences.get("cunning", 50),
        "care": (100 - traits.greed) / 3 + preferences.get("medicine", 50),
    }
    if focus:
        affinity[focus] += 20
    points = {key: (current or {}).get(key, 0) for key in APTITUDES}
    for _ in range(level - sum(points.values())):
        key = max(points, key=lambda name: affinity[name] - 8 * points[name])
        points[key] += 1
    return points
