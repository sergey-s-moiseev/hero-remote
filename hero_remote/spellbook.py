"""Training catalogue and combat profiles for the two caster classes."""
from dataclasses import dataclass
from math import exp
from random import Random


@dataclass(frozen=True)
class Spell:
    id: str
    school: str
    icon: int
    name: str
    name_en: str
    level: int
    cost: int
    mana_cost: int
    effect: str
    power: int
    rounds: int


# Each school has ten progressively harder lessons. Entries in matching positions are
# taught at adjacent levels so the next tier never locks a caster into one tactic.
SCHOOLS = {
    "mage": (
        ("damage", "Угольная искра|Coal Spark;Летучий жар|Flying Ember;Огненный след|Trail of Fire;Жар очага|Hearthfire;Плеск расплава|Splash of Slag;Печь кузнеца|Smith's Furnace;Красный шквал|Red Squall;Пепельное солнце|Ashen Sun;Огненный прибой|Firebreak;Последний костёр|Last Bonfire"),
        ("pierce", "Ледяная игла|Ice Needle;Укол инея|Frost Prick;Стеклянное шило|Glass Awl;Зимняя спица|Winter Spindle;Холодный клин|Cold Wedge;Скол ледника|Glacier Chip;Полярное копьё|Polar Lance;Звёздный осколок|Star Shard;Стужа в швах|Frost in the Seams;Спица белой луны|White Moon Lance"),
        ("swift", "Щелчок грома|Thunder Snap;Искристая нить|Spark Thread;Синий разряд|Blue Discharge;Бегущий свет|Running Light;Короткая гроза|Brief Storm;Искра на ветру|Windborne Spark;Рваный разряд|Jagged Bolt;Вторая молния|Second Lightning;Небесная плеть|Sky Lash;Бегущий гром|Running Thunder"),
        ("interrupt", "Сбой руны|Rune Stutter;Звон стекла|Ringing Glass;Глухая волна|Dull Wave;Сбитый ритм|Broken Rhythm;Искажённая печать|Warped Seal;Рывок вихря|Vortex Jolt;Разлом плетения|Weave Break;Немой гром|Silent Thunder;Разрыв созвучия|Broken Harmony;Жест тишины|Gesture of Silence"),
        ("ward", "Праховой заслон|Ash Screen;Дымная вязь|Smoke Weave;Стеклянный круг|Glass Circle;Полог искр|Curtain of Sparks;Медное зеркало|Copper Mirror;Купол углей|Dome of Coals;Хрустальная ограда|Crystal Fence;Кольцо полюса|Polar Ring;Кокон зари|Dawn Cocoon;Печать равноденствия|Equinox Seal"),
    ),
    "healer": (
        ("heal", "Тёплая ладонь|Warm Palm;Глоток росы|Sip of Dew;Тихая перевязь|Quiet Binding;Липовый настой|Linden Brew;Ровный пульс|Steady Pulse;Роса рассвета|Dawn Dew;Серебряный родник|Silver Spring;Песня для раненого|Song for the Wounded;Глоток живой воды|Draught of Living Water;Возвращённое дыхание|Breath Restored"),
        ("ward", "Мел на пороге|Chalk on the Threshold;Тёплый круг|Warm Circle;Стежок опеки|Stitch of Care;Обережная свеча|Ward Candle;Покров от грозы|Storm Shelter;Медовый купол|Honey Dome;Тихие крылья|Quiet Wings;Предутренний полог|Predawn Veil;Печать убежища|Sanctuary Seal;Врата приюта|Shelter Gate"),
        ("renew", "Мягкая лента|Soft Ribbon;Свет фитиля|Wick Light;Моховая повязка|Moss Dressing;Зелёная искра|Green Spark;Песнь родника|Spring Song;Медленный рассвет|Slow Dawn;Тепло янтаря|Amber Warmth;Сад под снегом|Garden Beneath Snow;Сердце рощи|Heart of the Grove;Цветение после бури|Bloom After the Storm"),
        ("aegis", "Узел стойкости|Knot of Resolve;Восковая печать|Wax Seal;Тонкая броня|Thin Armor;Щит караула|Watcher's Shield;Круг дозора|Circle of Vigil;Щит над переправой|Ferry Ward;Свод светильников|Vault of Lanterns;Ограда солнца|Sun Fence;Крыло хранителя|Guardian's Wing;Последний заслон|Last Sanctuary"),
        ("radiance", "Ламповая искра|Lamp Spark;Светляк|Firefly;Вспышка свечи|Candle Flash;Луч через щель|Ray through the Door;Искра маяка|Beacon Spark;Белая заноза|White Splinter;Знак полудня|Mark of Noon;Лезвие света|Blade of Light;Ответ солнца|The Sun's Reply;Рассветный удар|Dawn Strike"),
    ),
}

# Effect, starting power, per-tier gain and number of rounds before another cast.
PROFILES = {
    "damage": (9, 3, 4), "pierce": (7, 2, 4), "swift": (6, 2, 2),
    "interrupt": (7, 2, 4), "ward": (2, 1, 3), "heal": (8, 1, 4),
    "renew": (5, 1, 2), "aegis": (3, 1, 4), "radiance": (8, 2, 4),
}
ATTACK_EFFECTS = {"damage", "pierce", "swift", "interrupt", "radiance"}
HEAL_EFFECTS = {"heal", "renew"}
WARD_EFFECTS = {"ward", "aegis"}


def _catalogue(school, branches):
    for branch, (effect, lessons) in enumerate(branches):
        base, per_tier, cooldown = PROFILES[effect]
        for tier, label in enumerate(lessons.split(";")):
            index = tier * len(branches) + branch
            level = 1 + round(index * 59 / 49)
            name, name_en = label.split("|")
            mana = 7 + tier * 2 + (2 if effect in {"damage", "aegis"} else 0)
            yield Spell(f"{school}_{effect}_{tier + 1}", school, branch * 10 + tier, name, name_en,
                        level, 10 + level * 2 + tier * tier, mana, effect, base + tier * per_tier, cooldown)


BOOKS = {f"class_{school}": tuple(sorted(_catalogue(school, branches), key=lambda spell: spell.level))
         for school, branches in SCHOOLS.items()}
CATALOGUE = {spell.id: spell for spells in BOOKS.values() for spell in spells}


def known_spells(actor):
    return (spell for spell_id in actor.learned_spells
            if (spell := CATALOGUE.get(spell_id)) and f"class_{spell.school}" == actor.specialization
            and spell.level <= actor.level)


def spell_bonus(actor, spell):
    aptitude = "care" if spell.school == "healer" else "magic"
    return actor.aptitudes.get(aptitude, 0) // 2


def study_choice(actor, mind, budget, *, in_party=False):
    learned = set(actor.learned_spells)
    known = {spell.effect for spell in known_spells(actor)}
    eligible = [spell for spell in BOOKS.get(actor.specialization, ())
                if spell.id not in learned and spell.level <= actor.level and spell.cost <= budget]
    if not eligible:
        return None
    lessons = {lesson for opponent_lessons in mind.combat_lessons.values() for lesson in opponent_lessons}
    memories = mind.recollections(("guild_training", "hero", "party", "divine_sign"), limit=16)
    trouble = sum(memory.outcome in ("defeat", "ambushed", "took_hit_for_party") for memory in memories)
    cooperation = in_party or any(memory.outcome.startswith(("joint_", "covered_", "treated_"))
                                  for memory in memories)
    medicine = (mind.preferences.get("medicine", 50) - 50) / 5
    sorcery = (mind.preferences.get("magic", 50) - 50) / 5
    defensive = (mind.outlook.prudence - 50) / 8 + min(9, 3 * trouble) + 5 * cooperation
    bias = {
        "damage": 6 + sorcery, "radiance": 6 + sorcery - 7 * cooperation,
        "pierce": sorcery + 12 * ("guard" in lessons), "swift": 4 + sorcery,
        "interrupt": sorcery + 16 * ("mend" in lessons),
        "heal": 7 + medicine + defensive, "renew": 5 + medicine + defensive,
        "ward": defensive + 7 * ("heavy_hit" in lessons),
        "aegis": defensive + 9 * ("quake" in lessons),
    }
    return max(eligible, key=lambda spell: (
        bias[spell.effect] + spell.level / 5 + 5 * (spell.effect not in known)
        - 5 * spell.cost / max(1, budget), -spell.cost,
    ))


def best_spell(actor, effects, *, guarded=False, interrupt=False, deficit=0, incoming=0, mana=None,
               variety=None, previous=None):
    ready = [spell for spell in known_spells(actor)
             if spell.effect in effects and (mana is None or spell.mana_cost <= mana)]
    if not ready:
        return None

    def value(spell):
        power = spell.power + spell_bonus(actor, spell)
        if spell.effect in HEAL_EFFECTS:
            return min(deficit, power) + (1 if spell.effect == "renew" and deficit > power else 0)
        if spell.effect in WARD_EFFECTS:
            return min(incoming, power) + (2 if spell.effect == "aegis" and incoming > power else 0)
        if guarded and spell.effect != "pierce":
            power *= .57
        return power

    def efficiency(spell):
        return value(spell) / (1 + .11 * (spell.rounds - 2))

    best = max(ready, key=lambda spell: (
        interrupt and spell.effect == "interrupt",
        efficiency(spell),
        -spell.level,
    ))
    if variety is None or interrupt or effects != ATTACK_EFFECTS:
        return best
    seed, bravery, curiosity, prudence = variety
    candidates = [spell for spell in ready if efficiency(spell) >= efficiency(best) - max(2, efficiency(best) / 5)]
    style = {"damage": (bravery - 50) / 30, "radiance": (bravery - 50) / 30,
             "pierce": (prudence - 50) / 30, "swift": (curiosity - 50) / 30}
    weights = [exp((efficiency(spell) - efficiency(best) + style.get(spell.effect, 0)
                    - (1.5 if spell.id == previous else 0)) / (1.5 + curiosity / 100))
               for spell in candidates]
    return Random(f"spell-choice:{seed}").choices(candidates, weights=weights)[0]
