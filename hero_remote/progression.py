"""Общий справочник классов, характеристик и допусков к экипировке."""
from dataclasses import dataclass
from fractions import Fraction
from math import ceil
from random import Random

from .spellbook import ATTACK_EFFECTS, known_spells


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
    "hidden_stash": "Тайник",
}


@dataclass(frozen=True)
class SpellLesson:
    id: str
    action: str
    name: str
    cost: int
    magic_required: int = 0


SPELL_LESSONS = {
    "class_mage": (SpellLesson("household_spell", "magic", ABILITY_NAMES["magic"], 12),),
    "class_knight": (
        SpellLesson("flint_spark", "magic", "Кремнёвая искра", 14, 1),
        SpellLesson("word_of_resolve", "first_aid", "Слово стойкости", 18, 1),
    ),
}
KNIGHT_SPELLS = {lesson.action: lesson.name for lesson in SPELL_LESSONS["class_knight"]}
RESPEC_COST = 25
RESPEC_SECONDS = 24 * 60 * 60
MAX_HERO_LEVEL = 60
HUNTER_AFFINITY = 70
MASTERY_THRESHOLDS = (12, 32, 64)
PREFERRED_SKILLS = {"strike": "melee", "magic": "magic", "distract": "cunning", "first_aid": "medicine"}
PAST_EXPERIENCE = {"party_lada": {"animals": HUNTER_AFFINITY - 2}}

def _level_thresholds():
    threshold = Fraction(40)
    for level in range(1, MAX_HERO_LEVEL):
        yield ceil(threshold)
        if level < 20:
            threshold *= Fraction(3, 2)
        elif level < 30:
            threshold *= Fraction(28, 25)
        elif level < 45:
            threshold *= Fraction(53, 50)
        else:
            threshold *= Fraction(103, 100)


LEVEL_XP = tuple(_level_thresholds())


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
        "Специалист по лазейкам", "agility", "damage", "hidden_stash",
        "Лёгкие клинки, стрелковое оружие, круглые щиты и лёгкая броня",
        LIGHT_ARMOR | {"rapier", "sabre", "dagger", "bow", "crossbow", "sling", "round_shield"}, 2, "#9be5fa"),
    "class_healer": HeroClass(
        "Лекарь по гарантийному талону", "care", "healer", "first_aid",
        "Посохи, булавы, фонари, ткань и мантии",
        frozenset(("staff", "mace", "lantern", "robe", "vest", "quilt")), 3, "#adf3b2"),
    "class_hunter": HeroClass(
        "Охотник со зверем", "agility", "damage", "distract",
        "Луки, арбалеты, пращи, лёгкие клинки, круглые щиты и лёгкая броня",
        LIGHT_ARMOR | {"bow", "crossbow", "sling", "rapier", "sabre", "dagger", "round_shield"}, 4, "#9be1a2"),
}
CLASS_NAMES = {key: profile.name for key, profile in CLASSES.items()}


def class_combat_abilities(actor):
    profile = CLASSES.get(actor.specialization)
    if profile is None:
        return ()
    abilities = () if profile.ability in ("magic", "hidden_stash") else (profile.ability,)
    learned = (lesson.action for lesson in SPELL_LESSONS.get(actor.specialization, ())
               if lesson.id in actor.learned_spells)
    book = ("magic",) if any(spell.effect in ATTACK_EFFECTS for spell in known_spells(actor)) else ()
    return tuple(dict.fromkeys((*abilities, *learned, *book)))


def animal_affinity(personality):
    traits = personality.traits
    natural_affinity = (100 - traits.greed + traits.curiosity + personality.outlook.sociability) // 3
    background = PAST_EXPERIENCE.get(personality.actor_id, {})
    default = background.get("animals", min(HUNTER_AFFINITY - 2, natural_affinity))
    return personality.preferences.get("animals", default)


def starting_vocation(seed):
    return Random(f"guild-vocation:{seed}").choice(tuple(APTITUDES))


def aptitude_affinities(personality, *, vocation=None):
    traits, preferences = personality.traits, personality.preferences
    affinity = {
        "brawn": traits.bravery / 3 + preferences.get("melee", 50),
        "magic": traits.curiosity / 3 + preferences.get("magic", 50),
        "agility": (100 - traits.bravery) / 3 + preferences.get("cunning", 50),
        "care": (100 - traits.greed) / 3 + preferences.get("medicine", 50),
    }
    animals = animal_affinity(personality)
    if animals >= HUNTER_AFFINITY:
        affinity["agility"] += (animals - 50) * .75
    if vocation in affinity:
        strongest = max(preferences.get(skill, 50) for skill in ("melee", "magic", "cunning", "medicine"))
        affinity[vocation] += 28 * min(1, (100 - strongest) / 20)
    return affinity


def class_candidates(aptitudes, *, animals=0):
    highest = max(aptitudes.values(), default=0)
    return tuple(key for key, profile in CLASSES.items()
                 if aptitudes.get(profile.aptitude, 0) == highest
                 and (key != "class_hunter" or animals >= HUNTER_AFFINITY))


def preferred_adventurer_class(personality, background):
    """Начальная профессия учитывает прежнюю подготовку именованного персонажа."""
    affinity = aptitude_affinities(personality)
    affinity[CLASSES[background].aptitude] += 35
    animals = animal_affinity(personality)
    options = class_candidates(affinity, animals=animals)
    if "class_hunter" in options:
        return "class_hunter"
    return background if background in options else options[0]


def skill_rank(experience):
    return sum(experience >= threshold for threshold in MASTERY_THRESHOLDS)


def mastery_progress(actor, action):
    experience = actor.skill_experience.get(action, 0)
    rank = skill_rank(experience)
    return {"rank": rank, "experience": experience,
            "next": MASTERY_THRESHOLDS[rank] if rank < len(MASTERY_THRESHOLDS) else None}


def ability_wait(actor, action):
    return 3 if action == "distract" and skill_rank(actor.skill_experience.get(action, 0)) >= 2 else 4


def allocate_aptitudes(mind, level, current=None, *, focus=None, vocation=None):
    affinity = aptitude_affinities(mind, vocation=vocation)
    if focus:
        affinity[focus] += 20
    points = {key: (current or {}).get(key, 0) for key in APTITUDES}
    for _ in range(level - sum(points.values())):
        key = max(points, key=lambda name: affinity[name] - 8 * points[name])
        points[key] += 1
    return points
