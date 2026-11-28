"""Stable, procedural equipment catalogue. Saves contain catalogue IDs and item quality."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Family:
    name: str
    slot: str
    shape: str
    power: int
    skill: str
    color: str
    scale: float = 1.0


def weapon(name, shape, power, skill, color, scale=1.0):
    return Family(name, "main_hand", shape, power, skill, color, scale)


FAMILIES = {
    "short_sword": weapon("Короткий меч", "sword", 8, "attack", "#8195a5", .83),
    "long_sword": weapon("Длинный меч", "sword", 9, "strike", "#bcc3ca", 1.13),
    "sabre": weapon("Сабля", "sabre", 8, "strike", "#c1a68b"),
    "rapier": weapon("Рапира", "rapier", 8, "strike", "#9dafba"),
    "dagger": weapon("Кинжал", "dagger", 7, "attack", "#717789"),
    "wood_axe": weapon("Топор", "axe", 9, "strike", "#8a9391"),
    "great_axe": weapon("Секира", "double_axe", 9, "attack", "#627082", 1.12),
    "war_hammer": weapon("Боевой молот", "hammer", 9, "strike", "#9b9280"),
    "mace": weapon("Булава", "mace", 8, "attack", "#847e88"),
    "spear": weapon("Копьё", "spear", 8, "strike", "#9eabb4", 1.09),
    "halberd": weapon("Алебарда", "halberd", 9, "strike", "#7a9095", 1.12),
    "bow": weapon("Лук", "bow", 8, "attack", "#a77546"),
    "crossbow": weapon("Арбалет", "crossbow", 9, "attack", "#775946"),
    "sling": weapon("Праща", "sling", 7, "attack", "#8d5e42"),
    "staff": weapon("Посох", "staff", 8, "magic", "#776591"),
    "wand": weapon("Жезл", "wand", 7, "magic", "#775689"),
    "buckler": Family("Баклер", "off_hand", "round_shield", 1, "defend", "#aaa099", .77),
    "round_shield": Family("Круглый щит", "off_hand", "round_shield", 1, "defend", "#886b52", 1.05),
    "kite_shield": Family("Каплевидный щит", "off_hand", "kite_shield", 1, "defend", "#788e9b"),
    "tower_shield": Family("Башенный щит", "off_hand", "tower_shield", 2, "defend", "#686e7a", 1.11),
    "bone_shield": Family("Костяной щит", "off_hand", "bone_shield", 1, "defend", "#bdab8c"),
    "focus": Family("Магический фокус", "off_hand", "focus", 0, "magic", "#816394"),
    "tome": Family("Гримуар", "off_hand", "tome", 0, "magic", "#765257"),
    "lantern": Family("Защитный фонарь", "off_hand", "lantern", 1, "healing", "#a47a3e"),
    "linen_vest": Family("Льняной жилет", "outfit", "vest", 0, "healing", "#8d9a86"),
    "gambeson": Family("Стёганка", "outfit", "quilt", 1, "defend", "#aa805b"),
    "rogue_leather": Family("Кожаная куртка", "outfit", "leather", 1, "attack", "#835849"),
    "ranger_coat": Family("Плащ следопыта", "outfit", "coat", 1, "healing", "#507563"),
    "scale_armor": Family("Чешуйчатый доспех", "outfit", "scales", 1, "defend", "#836c56"),
    "mail": Family("Кольчуга", "outfit", "mail", 2, "defend", "#687781"),
    "lamellar": Family("Ламеллярный панцирь", "outfit", "lamellar", 2, "defend", "#91796f"),
    "brigandine": Family("Бригантина", "outfit", "brigandine", 2, "healing", "#8c5861"),
    "full_plate": Family("Латы", "outfit", "plate", 2, "defend", "#757687"),
    "spell_robe": Family("Мантия заклинателя", "outfit", "robe", 0, "magic", "#626b98"),
    "badge": Family("Знак гильдии", "accessory", "badge", 0, "defend", "#aa8847"),
    "amulet": Family("Амулет", "accessory", "amulet", 0, "magic", "#765e9b"),
    "chain": Family("Цепочка", "accessory", "chain", 0, "healing", "#95a477"),
    "clasp": Family("Застёжка", "accessory", "clasp", 0, "strike", "#9c8876"),
    "brooch": Family("Брошь", "accessory", "brooch", 0, "healing", "#659195"),
    "relic": Family("Реликварий", "accessory", "relic", 0, "attack", "#ab775b"),
}

MATERIALS = {
    "main_hand": ("Подручный", "Железный", "Закалённый", "Рунный", "Мифрильный"),
    "off_hand": ("Походный", "Окованный", "Усиленный", "Рунный", "Мифрильный"),
    "outfit": ("Полотняный", "Подбитый", "Усиленный", "Рунный", "Мастера"),
    "accessory": ("Медный", "Латунный", "Серебряный", "Рунный", "Мифрильный"),
}
FINISHES = (
    ("#bc975e", "healing"),
    ("#9eb4ba", "defend"),
    ("#84a47b", "attack"),
    ("#9c86c6", "magic"),
    ("#c98570", "strike"),
)
FINISH_NAMES = {
    "main_hand": ("Довод весомый", "Переговоры сорвались", "Мимо не считается", "Клинопись", "Уточняющий удар"),
    "off_hand": ("Претензий не принимаем", "Срок рассмотрения", "Закрыто на обед", "Обращайтесь письменно", "Не продавливать"),
    "outfit": ("Выдали по размеру", "Допуск к синякам", "Рабочая униформа", "Стирка запрещена", "На случай славы"),
    "accessory": ("Счастье в рассрочку", "Знак отличившихся", "На всякий случай", "Чудо по записи", "За выслугу шрамов"),
}
@dataclass(frozen=True)
class Ammunition:
    name: str
    pack_size: int
    price: int


AMMUNITION = {
    "arrow": Ammunition("Стрелы", 12, 4),
    "bolt": Ammunition("Болты", 10, 5),
    "sling_stone": Ammunition("Камни для пращи", 16, 3),
}
AMMUNITION_BY_SHAPE = {"bow": "arrow", "crossbow": "bolt", "sling": "sling_stone"}
RANGED_SHAPES = frozenset(AMMUNITION_BY_SHAPE)
TWO_HANDED_SHAPES = frozenset(("double_axe", "halberd", "bow", "crossbow"))


@dataclass(frozen=True)
class Equipment:
    name: str
    slot: str
    level: int
    damage: int
    armor: int
    skill: str
    bonus: int
    sell_price: int
    shape: str
    color: str
    accent: str
    scale: float
    finish: int

    def visual(self):
        return {"shape": self.shape, "color": self.color, "accent": self.accent, "scale": self.scale,
                "finish": self.finish, "level": self.level, "ranged": self.shape in RANGED_SHAPES,
                "two_handed": self.shape in TWO_HANDED_SHAPES}


def ammunition_for(item):
    entry = CATALOG.get(item)
    return AMMUNITION_BY_SHAPE.get(entry.shape) if entry else None


def item_id(family, level, finish):
    return f"{family}.{level}.{finish}"


def _make_item(family, level, finish):
    accent, style_skill = FINISHES[finish]
    title = FINISH_NAMES[family.slot][finish]
    themed = (family.slot == "accessory" and finish != 0) or (level >= 3 and finish >= 2)
    skill = style_skill if themed else family.skill
    weaponry = family.slot == "main_hand"
    damage = family.power + level - 1 + int(finish == 4) if weaponry else 0
    armor = family.power + int(level >= 4 and family.power > 0 and finish == 1) if not weaponry else 0
    bonus = (1 + int(level >= 4)) if family.slot == "accessory" else int(level >= 2 and finish != 0)
    return Equipment(f"{family.name} «{title}» · {MATERIALS[family.slot][level - 1].lower()}",
                     family.slot, level, damage, armor, skill, bonus, 3 + 2 * level + (finish >= 3),
                     family.shape, family.color, accent, family.scale, finish)


CATALOG = {
    item_id(id, level, finish): _make_item(family, level, finish)
    for id, family in FAMILIES.items() for level in range(1, 6) for finish in range(len(FINISHES))
}
FAMILIES_BY_SLOT = {
    slot: tuple(id for id, family in FAMILIES.items() if family.slot == slot)
    for slot in MATERIALS
}


def random_equipment(rng, level, *, slots=tuple(MATERIALS), minimum=1, families_by_slot=FAMILIES_BY_SLOT):
    slot = rng.choice(slots)
    family = rng.choice(families_by_slot[slot])
    highest_tier = len(MATERIALS[slot])
    level = min(highest_tier, level)
    minimum = min(highest_tier, minimum)
    lower_tier = level > minimum and rng.randrange(4) == 0
    tier = max(minimum, level - int(lower_tier))
    return item_id(family, tier, rng.randrange(len(FINISHES)))
