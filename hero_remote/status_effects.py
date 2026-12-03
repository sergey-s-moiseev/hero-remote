"""Timed effects on the hero, grouped by the slot they occupy."""

from dataclasses import dataclass


MAX_XP_BONUS = 10
MAX_LEARNING_BONUS = 25
STATUS_BONUS_LIMITS = {
    "xp": MAX_XP_BONUS, "learning": MAX_LEARNING_BONUS, "regeneration": 5,
    "damage": 4, "healing": 30, "courage": 25, "social": 25,
}
MAX_INCOMING_REDUCTION = 3


@dataclass(frozen=True)
class Effect:
    name: str
    description: str
    icon: str
    stat: str
    modifier: int
    seconds: int | None = 300
    tone: str = "neutral"
    slot: str | None = None
    level: int | None = None
    extra: tuple[tuple[str, int], ...] = ()

    def bonus(self, stat):
        return self.modifier if self.stat == stat else next((bonus for name, bonus in self.extra if name == stat), 0)


TEMPLE_BLESSINGS = {
    "wisdom": Effect("Благословение мудрости", "+10% к получаемому опыту.", "book", "xp", MAX_XP_BONUS),
    "bounty": Effect("Благословение щедрости", "+2 золота за каждого побеждённого монстра.", "coin", "monster_gold", 2),
    "renewal": Effect("Обновление", "Восстанавливает 3% максимального здоровья каждую минуту.", "heal", "regeneration", 3),
    "valor": Effect("Доблесть", "+1 к урону всех атак героя.", "sword", "damage", 1),
    "might": Effect("Сила десницы", "+2 к урону обычных атак и сильных ударов героя.", "hammer", "physical", 2),
    "insight": Effect("Ясность", "+3 к урону боевых заклинаний героя.", "staff", "magic", 3),
    "sanctuary": Effect("Храмовый покров", "На 1 меньше урона от атак противника.", "shield", "incoming", -1),
    "bulwark": Effect("Стойкость", "В стойке защиты герой получает на 2 меньше урона от ударов.", "armor", "guard", -2),
    "mercy": Effect("Милосердие", "+30% к получаемому лечению.", "potion", "healing", 30),
    "elusion": Effect("Лёгкий отход", "+15 п. п. к шансу сбежать из боя.", "dash", "escape", 15),
    "accord": Effect("Согласие", "+2 к общему урону атакующих спутников за раунд.", "party", "party_damage", 2),
    "tailwind": Effect("Попутный ветер", "Переходы между локациями на 20% короче.", "wind", "travel_time", -20),
    "zeal": Effect("Рвение", "Боевые умения героя перезаряжаются на 1 раунд быстрее.", "spark", "ability_wait", -1),
}

BOSS_CURSES = {
    "dread": Effect("Трепет", "−1 к урону всех атак героя.", "frailty", "damage", -1, 60),
    "lead_hands": Effect("Свинцовые руки", "−2 к урону обычных атак и сильных ударов героя.", "hammer", "physical", -2, 120),
    "spell_fog": Effect("Туман разума", "−3 к урону боевых заклинаний героя.", "staff", "magic", -3, 120),
    "open_wound": Effect("Рваная рана", "+1 к получаемому от противника урону.", "sword", "incoming", 1, 60),
    "split_guard": Effect("Расколотая защита", "В стойке защиты герой получает на 2 больше урона от ударов.", "shield", "guard", 2, 90),
    "wither": Effect("Увядание", "−30% к получаемому лечению.", "heal", "healing", -30, 120),
    "binding": Effect("Путы", "−15 п. п. к шансу сбежать из боя.", "dash", "escape", -15, 60),
    "discord": Effect("Разлад", "−2 к общему урону атакующих спутников за раунд.", "party", "party_damage", -2, 120),
    "heavy_steps": Effect("Тяжёлый шаг", "Переходы между локациями на 20% дольше.", "wind", "travel_time", 20, 180),
    "exhaustion": Effect("Изнеможение", "Боевые умения героя перезаряжаются на 1 раунд дольше.", "spark", "ability_wait", 1, 90),
    "bitter_brew": Effect("Горькое зелье", "Зелья восстанавливают на 40% меньше здоровья.", "potion", "potion", -40, 120),
    "ember_mark": Effect("Тлеющее клеймо", "Отнимает 2% максимального здоровья каждые 15 секунд, оставляя хотя бы 1 HP.",
                        "lantern", "burn", 2, 60),
}

PARTY_BLESSINGS = {
    "assist_bless": Effect("Покров лекаря", "На 2 меньше урона от атак противника.", "shield", "incoming", -2, 180),
    "assist_focus": Effect("Средоточие мага", "+2 к урону всех атак героя.", "spark", "damage", 2, 180),
}
PARTY_ABILITIES = {"class_healer": "assist_bless", "class_mage": "assist_focus"}
FORTRESS_KEY_EFFECT = "fortress_key"

TONIC_EFFECTS = {
    "bark_skin": Effect("Дубовая кора", "На 2 меньше входящего урона.", "armor", "incoming", -2, 60, "buff", "tonic"),
    "ember_tonic": Effect("Угольная искра", "+2 к урону атак.", "sword", "damage", 2, 45, "buff", "tonic"),
    "trail_draught": Effect("Дорожный ветер", "Переходы на 18% короче.", "wind", "travel_time", -18, 100, "buff", "tonic"),
}


def _life(name, description, icon, slot, tone, seconds, *, level=None, **modifiers):
    primary, *extra = modifiers.items()
    return Effect(name, description, icon, *primary, seconds, tone, slot, level, tuple(extra))


LIFE_EFFECTS = {
    "tipsy": _life("Весёлый", "Общительность +20%, отвага +10.", "party", "drink", "buff", 180,
                   level=1, social=20, courage=10),
    "drunk": _life("Опьянение", "Отвага +20, физический урон −1, побег −10, обучаемость −20%, цены +20%.",
                   "potion", "drink", "debuff", 240, level=2, courage=20, physical=-1, escape=-10, learning=-20, price=20),
    "legless": _life("В стельку", "Урон −2, побег −20, обучаемость −40%, переходы дольше на 20%.",
                     "potion", "drink", "debuff", 360, level=3, physical=-2, magic=-2, escape=-20, learning=-40, travel_time=20),
    "hangover": _life("Похмелье", "Лечение и обучаемость −20%, отвага −10.", "frailty", "drink", "debuff", 300,
                      healing=-20, learning=-20, courage=-10),
    "full": _life("Сытость", "Восстанавливает 2% здоровья в минуту. Обучаемость +10%.", "potion", "food", "buff", 300,
                  regeneration=2, learning=10),
    "rested": _life("Отдых", "Обучаемость +25%, отвага +10.", "heal", "sleep", "buff", 150, learning=25, courage=10),
    "broken_sleep": _life("Разбитый сон", "Обучаемость −15%, отвага −10.", "frailty", "sleep", "debuff", 120,
                         learning=-15, courage=-10),
    "sleepless": _life("Бессонница", "Обучаемость −30%, физический и магический урон −1. Проходит после сна.",
                      "frailty", "sleep", "debuff", None, learning=-30, physical=-1, magic=-1),
    "treated": _life("Под присмотром", "Восстанавливает 3% здоровья в минуту. Входящий урон −1.",
                     "heal", "fight", "buff", 180, regeneration=3, incoming=-1),
    "soaked": _life("Промок", "Переходы дольше на 10%, лечение −10%, отвага −10.", "potion", "weather", "debuff", None,
                    travel_time=10, healing=-10, courage=-10),
    "storm_fear": _life("Гроза", "На открытом воздухе отвага −15.", "spark", "weather", "debuff", None, courage=-15),
    "fog_blind": _life("В тумане", "Находчивость −20, побег −10.", "wind", "weather", "debuff", None, find=-20, escape=-10),
    "sunny": _life("Ясный день", "Отвага +5, общительность +5%.", "spark", "weather", "buff", None, courage=5, social=5),
    "good_company": _life("В хорошей компании", "Общительность +20%, отвага +10.", "party", "social", "buff", 180,
                          social=20, courage=10),
    "quarrel": _life("Поссорился", "Общительность −20%, отвага −10.", "frailty", "social", "debuff", 180,
                     social=-20, courage=-10),
    "inspired": _life("Вдохновлён", "Находчивость +10, обучаемость +10%.", "spark", "social", "buff", 120,
                      find=10, learning=10),
    "card_loss": _life("Проигрался", "Отвага −15, общительность −10%.", "coin", "social", "debuff", 240,
                       courage=-15, social=-10),
    "pleased": _life("Развеялся", "Общительность +15%, обучаемость +10%.", "party", "social", "buff", 120,
                     social=15, learning=10),
    "adrenaline": _life("Адреналин", "Урон +1, побег +10.", "sword", "fight", "buff", 60, damage=1, escape=10),
    "wounded": _life("Ранен", "Урон −1, переходы дольше на 15%. Снимается в госпитале.", "frailty", "fight", "debuff", None,
                     physical=-1, magic=-1, travel_time=15),
    "on_a_roll": _life("В азарте", "Урон +1, отвага +15. Проходит при отступлении.", "sword", "fight", "buff", 90,
                       damage=1, courage=15),
    "battle_fatigue": _life("Устал от боя", "Перезарядка +1 раунд, физический урон −1, износ +25% до отдыха.",
                            "hammer", "fight", "debuff", None, ability_wait=1, physical=-1, wear=25),
    "dungeon_chill": _life("Сырость подземелий", "Лечение −10%, отвага −5.", "wind", "journey", "debuff", None,
                           healing=-10, courage=-5),
    "rage": _life("Ярость", "Урон +10, входящий урон +5. Герой только атакует.", "sword", "rage", "neutral", 5,
                  damage=10, incoming=5),
    "prayer_calm": _life("После молитвы", "Отвага +15, обучаемость +10%.", "spark", "faith", "buff", 180,
                         courage=15, learning=10),
    "sign_relief": _life("Облегчение", "Отвага +20.", "heal", "faith", "buff", 120, courage=20),
    "sign_sting": _life("Обида", "Общительность −15%, отвага −10.", "frailty", "faith", "debuff", 120, social=-15, courage=-10),
    "purpose": _life("При деле", "Отвага +5 на минуту после принятия поручения.", "book", "mood", "buff", 60,
                     courage=5),
    "idle": _life("Без дела", "Обучаемость −10%, отвага −5. Проходит с новым поручением.", "book", "mood", "neutral", None,
                  learning=-10, courage=-5),
    "gear_pride": _life("С новой вещью", "Отвага +10, физический и магический урон +1.", "armor", "mood", "buff", 180,
                        courage=10, physical=1, magic=1),
}
LIFE_ICON_INDEX = {effect_id: index for index, effect_id in enumerate(LIFE_EFFECTS)}
PURPOSE_COOLDOWN_SECONDS = 300
EFFECTS = {
    **TEMPLE_BLESSINGS, **BOSS_CURSES, **PARTY_BLESSINGS, **LIFE_EFFECTS, **TONIC_EFFECTS,
    FORTRESS_KEY_EFFECT: Effect("Ключ в Дворфийскую крепость", "Открывает ворота Горного Затвора.",
                                "key", "fortress_access", 0, None),
}


@dataclass(frozen=True)
class ActiveEffect:
    effect_id: str
    source: str
    expires_tick: int | None
    level: int | None = None
    granted_tick: int = 0
    reason: str | None = None
