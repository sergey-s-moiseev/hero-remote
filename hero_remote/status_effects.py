"""Timed effects on the hero, grouped by the slot they occupy."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Effect:
    name: str
    description: str
    icon: str
    stat: str
    modifier: int
    seconds: int | None = 300


TEMPLE_BLESSINGS = {
    "wisdom": Effect("Благословение мудрости", "+25% к получаемому опыту.", "book", "xp", 25),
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
EFFECTS = {
    **TEMPLE_BLESSINGS, **BOSS_CURSES, **PARTY_BLESSINGS,
    FORTRESS_KEY_EFFECT: Effect("Ключ в Дворфийскую крепость", "Открывает ворота Горного Затвора.",
                                "key", "fortress_access", 0, None),
}


@dataclass(frozen=True)
class ActiveEffect:
    effect_id: str
    source: str
    expires_tick: int | None
