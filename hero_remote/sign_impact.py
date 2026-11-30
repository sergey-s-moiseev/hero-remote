"""Смысл знака и его временное влияние на решения героя."""
from random import Random


CAUSES = {
    "ignored_threat": "Герой не берёг здоровье.",
    "wasted_supply": "Герой зря тратил припасы.",
    "wrong_route": "Герой сбился с пути.",
    "overstayed": "Герой задержался дольше нужного.",
    "missed_quest": "Герой забыл о поручении.",
    "reckless": "Герой слишком рисковал.",
    "lazy": "Герой откладывал дело.",
    "unkind": "Герой был груб.",
    "praise": "Герой поступил верно.",
    "no_fault": "Герой не видит за собой вины.",
}
LESSONS = {
    "ignored_threat": ("danger", "protect_health", "Здоровье стоит беречь до того, как станет поздно."),
    "wasted_supply": ("supplies", "save_gold", "Припасы лучше беречь, а покупать — только нужное."),
    "wrong_route": ("route", "familiar_route", "В сомнении лучше держаться известной дороги."),
    "overstayed": ("duties", "pursue_quest", "Чужое дело не стоит откладывать ради посиделок."),
    "missed_quest": ("duties", "pursue_quest", "Сперва стоит закончить порученное."),
    "reckless": ("danger", "protect_health", "Лишнего риска лучше избегать, даже если хватает сил."),
    "lazy": ("duties", "pursue_quest", "Пора взяться за дело, пока ещё есть время."),
    "unkind": ("companions", "show_regard", "С товарищами стоит быть терпеливее."),
    "praise": ("progress", "continue_work", "Раз дело идёт на лад, стоит довести его до конца."),
    "no_fault": (None, None, "Причина знака пока неясна. Стоит судить по тому, что видно."),
}
BIAS = {
    "protect_health": {"combat": {"defend": 17, "flee": 20}, "boss_encounter": {"flee": 18, "return_town": 18},
                       "route": {"familiar_route": 12, "return_town": 14}},
    "save_gold": {"trade": {"keep_gold": 18}, "smith": {"keep_gold": 12}, "guild_trade": {"decline_trade": 14}},
    "familiar_route": {"route": {"familiar_route": 17}, "surface_route": {"familiar_route": 17}},
    "pursue_quest": {"pastime": {"pursue_quest": 16}, "outing": {"pursue_quest": 15}, "quest": {"accept_quest": 14}},
    "show_regard": {"guild_chat": {"accept_chat": 16}, "join_party": {"join_party": 10}},
    "continue_work": {"pastime": {"pursue_quest": 10}, "outing": {"pursue_quest": 9}, "quest": {"accept_quest": 9}},
}
EFFECT_CAUSES = {
    "heal": "ignored_threat", "ward": "ignored_threat", "frailty": "reckless", "foe_barrier": "reckless",
    "lightning": "reckless", "gold_loss": "wasted_supply", "lost_potion": "wasted_supply",
    "wear_gear": "reckless", "headwind": "wrong_route",
}
EFFECT_LINES = {
    "heal": ("Вот теперь можно снова дышать.", "Здоровье вернулось. Спасибо."),
    "lightning": ("{Понял|Поняла}. {Делал|Делала} неправильно.", "Намёк ясен. Даже волосы поняли."),
    "gold_gain": ("Премия с небес. Кошелёк благодарит.", "Спасибо. Теперь будет чем заплатить за припасы."),
    "gold_loss": ("Похоже, пора бережнее обращаться с золотом.", "Кошелёк стал легче. Намёк ясен."),
    "mend_gear": ("Снаряжение снова держится. Спасибо.", "Швы целы. Теперь и идти спокойнее."),
    "wear_gear": ("За что?.. Ладно, пора к Семёну.", "Трещина появилась сама. И всё же за ней надо следить."),
    "supply_potion": ("Зелье в самый раз. Уберу до нужного часа.", "Спасибо. Пригодится, когда станет худо."),
    "lost_potion": ("Жалко зелья. Надо было поберечь.", "Обидно, когда помощь лопается в рюкзаке."),
    "gift_gear": ("Подарок свыше. По описи пройдёт?", "Спасибо. Подарок даром лежать не будет."),
    "boon_xp": ("Будто наконец дошло, как это делать.", "Вот оно что. В следующий раз запомню."),
    "ward": ("Под таким прикрытием можно устоять.", "Спасибо за защиту. Всё равно буду осторожнее."),
    "frailty": ("Ноги подкашиваются. Пора быть осторожнее.", "Вот уж теперь каждый удар будет чувствоваться."),
    "foe_exposed": ("Вот теперь видно, куда бить.", "Противник открылся. Этим стоит воспользоваться."),
    "foe_barrier": ("Ещё и щит противнику. Придётся думать.", "Теперь в лоб не пробиться. Нужен другой ход."),
    "headwind": ("Ладно, придержу шаг и оглянусь.", "Ветер упёрся. Посмотрю, куда вообще иду."),
    "resolve_gear": ("Решение принято. Теперь можно идти дальше.", "Намёк понят. С выбором больше тянуть не буду."),
}
ACTIVITY = {
    "combat": "сражал{ся|ась}", "sleep": "спал{ |а}", "walk": "{шёл|шла}", "run": "бежал{ |а}",
    "hunt": "охотил{ся|ась}", "pray": "молил{ся|ась}", "talk": "разговаривал{ |а}",
    "listen": "{слушал|слушала} собеседника", "sit": "{отдыхал|отдыхала}",
    "cards": "{играл|играла} в карты", "eat": "{ел|ела}", "chest": "{осматривал|осматривала} сундук",
    "recover": "{приходил|приходила} в себя",
}


def lesson_for(cause, *, fair=True, rule=True):
    situation, lean, _ = LESSONS[cause]
    return {"cause": cause, "fair": fair,
            "rule": {"situation": situation, "lean": lean, "hours": 24} if fair and rule and situation else None}


def authored_lesson(facts):
    effect = facts["effect"]
    if facts["kind"] == "negative" and facts["hp_before"] * 2 <= facts["max_hp"]:
        cause = "ignored_threat"
    elif facts["kind"] == "negative" and facts.get("interpretation") == "unclear":
        cause = "no_fault"
    else:
        cause = EFFECT_CAUSES.get(effect, "praise" if facts["kind"] == "positive" else "no_fault")
    return lesson_for(cause, fair=cause != "no_fault")


def authored_text(facts, lesson, *, seed):
    effect = facts["effect"]
    lines = EFFECT_LINES[effect]
    traits = facts["traits"]
    rng = Random(f"sign-voice:{seed}:{facts['seq']}:{facts['interpretation']}")
    index = int(traits["vanity"] + rng.randrange(-30, 31) >= 50)
    line = lines[index]
    if effect == "heal" and facts["hp_before"] * 4 < facts["max_hp"]:
        line = "Спасибо. Уже {прощался|прощалась} с дневником."
    elif not lesson["fair"]:
        line = "За что?.. По мне, так это вышло несправедливо."
    conclusion = LESSONS[lesson["cause"]][2] if lesson["fair"] else LESSONS["no_fault"][2]
    return line, conclusion


def decision_bias(situation, facts):
    if situation == "combat" and facts.get("hp", 1) * 3 > 2 * facts.get("max_hp", 1):
        return {}
    result = {}
    for lesson in facts.get("sign_lessons", ()):
        for action, delta in BIAS.get(lesson["lean"], {}).get(situation, {}).items():
            result[action] = max(delta, result.get(action, 0))
    return result
