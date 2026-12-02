"""Stable, procedural equipment catalogue. Saves contain catalogue IDs and item quality."""
import json
from dataclasses import dataclass
from pathlib import Path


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
    if recipe := RECIPE_CATALOG.get(item):
        return recipe.ammo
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


# The recipe catalogue is prepared separately until all legacy readers switch together.
GEAR_CONTENT = json.loads(Path(__file__).with_name("gear_content.json").read_text(encoding="utf-8"))
RECIPE_BASES = {row["id"]: row for row in GEAR_CONTENT["bases"]}
RECIPE_CONVERSIONS = {row["id"]: row for row in GEAR_CONTENT["conversions"]}
RECIPE_ORIGINS = {row["id"]: row for row in GEAR_CONTENT["origins"]}
RECIPE_TIERS = {row["tier"]: row for row in GEAR_CONTENT["tiers"]}
RECIPE_PAIRS = {f'{row["base"]}.{row["conversion"]}': row for row in GEAR_CONTENT["recipes"]}
GEAR_SETS = {row["id"]: row for row in GEAR_CONTENT["sets"]}
STARTER_EQUIPMENT = {row["id"]: row for row in GEAR_CONTENT["legacy"]}
GEAR_SCARS = {row["id"]: row for row in GEAR_CONTENT["scars"]}
GEAR_SCAR_INDEX = {mark: index for index, mark in enumerate(GEAR_SCARS)}
PROJECTILE_BASES = tuple(base for base, row in RECIPE_BASES.items() if row.get("projectile"))
_RECIPE_MATERIALS = {row["id"]: row for row in GEAR_CONTENT["materials"]}
_ORIGIN_STAMPS = {origin: index for index, origin in enumerate(RECIPE_ORIGINS)}
_CASES = frozenset(("nom", "gen", "dat", "acc", "ins", "pre"))


def recipe_id(base, conversion, origin, tier):
    return f"{base}.{conversion}.{origin}.{tier}"


def _tinted_color(color, tint):
    channels = (min(255, round(int(color[index:index + 2], 16) * tint)) for index in (1, 3, 5))
    return "#" + "".join(f"{channel:02x}" for channel in channels)


@dataclass(frozen=True, slots=True)
class Recipe:
    base: str
    conversion: str
    origin: str
    tier: int

    @property
    def _conversion(self):
        return RECIPE_CONVERSIONS[self.conversion]

    @property
    def _pair(self):
        return RECIPE_PAIRS[f"{self.base}.{self.conversion}"]

    @property
    def name(self):
        return _name_form(self._pair, "nom")

    @property
    def caption(self):
        return self._pair["caption"]

    @property
    def slot(self):
        return self._conversion["slot"]

    @property
    def domain(self):
        return RECIPE_BASES[self.base]["domain"]

    @property
    def level(self):
        return self.tier

    @property
    def shape(self):
        return self.base

    @property
    def model(self):
        shape = self.base
        while RECIPE_BASES.get(shape, {}).get("model"):
            shape = RECIPE_BASES[shape]["model"]
        return shape

    @property
    def set_id(self):
        return self._pair.get("set")

    @property
    def skill(self):
        return self._conversion["skill"]

    @property
    def moveset(self):
        return self._conversion["moveset"]

    @property
    def classes(self):
        if self.set_id:
            return (GEAR_SETS[self.set_id]["specialization"],)
        return tuple(self._conversion["classes"])

    @property
    def power(self):
        if self.set_id:
            return max(row["power"] for row in RECIPE_CONVERSIONS.values() if row["slot"] == self.slot)
        return self._conversion["power"]

    @property
    def damage(self):
        return self.power + self.tier - 1 if self.slot == "main_hand" else 0

    @property
    def armor(self):
        if self.slot == "head":
            return self.power
        if self.slot == "back":
            return 1
        return self.power + self.tier - 1 if self.slot in ("off_hand", "outfit") else 0

    @property
    def bonus(self):
        return int(self.tier >= 4)

    @property
    def sell_price(self):
        return 3 + 2 * self.tier

    @property
    def rule(self):
        return RECIPE_ORIGINS[self.origin]["rule"]

    @property
    def tags(self):
        return tuple(RECIPE_ORIGINS[self.origin]["tags"])

    @property
    def ammo(self):
        return RECIPE_BASES[self.base].get("ammo")

    @property
    def two_handed(self):
        return self._pair.get("two_handed", RECIPE_BASES[self.base].get("hands") == 2
                              or self.conversion in ("polearm", "two_handed"))

    @property
    def ranged(self):
        return self.ammo is not None

    @property
    def grip(self):
        if self.slot not in ("main_hand", "off_hand"):
            return None
        if self.base == "bow":
            return "bow"
        if self.base == "crossbow" or self.conversion in ("guard", "focus"):
            return "upright"
        return "shaft"

    def visual(self):
        base = RECIPE_BASES[self.base]
        rank = RECIPE_TIERS[self.tier]
        asset = f"{self.base}_{self.conversion}"
        fastener = "iron" if rank["material"] == "rune" else rank["material"]
        surface = _RECIPE_MATERIALS[base["material"]]
        trim = _RECIPE_MATERIALS[fastener]
        set_style = GEAR_SETS.get(self.set_id, {})
        return {
            "shape": self.base, "asset": asset, "level": self.tier, "origin": self.origin,
            "model": self.model,
            "conversion": self.conversion, "length": base["length"],
            "grip": self.grip, "two_handed": self.two_handed, "ranged": self.ranged,
            "guard": self.conversion == "guard", "moveset": self.moveset,
            "color": _tinted_color(base["color"], rank["tint"]),
            "accent": set_style.get("color") or _tinted_color(_RECIPE_MATERIALS[fastener]["color"], rank["tint"]),
            "scale": 1.0, "style": asset if self.slot == "outfit" else None,
            "wear": base.get("wear", "chest") if self.slot == "accessory" else None,
            "stamp": _ORIGIN_STAMPS[self.origin], "material": base["material"], "fastener": fastener,
            "material_roughness": surface["roughness"], "material_metallic": surface["metallic"],
            "fastener_roughness": trim["roughness"], "fastener_metallic": trim["metallic"],
            "rune": rank["material"] == "rune",
        }


RECIPE_CATALOG = {
    recipe_id(pair["base"], pair["conversion"], origin, tier): Recipe(pair["base"], pair["conversion"], origin, tier)
    for pair in RECIPE_PAIRS.values()
    for origin in (("guild",) if pair.get("set") else RECIPE_ORIGINS)
    for tier in ((5,) if pair.get("set") else RECIPE_TIERS)
}


def random_set_item(rng, specialization, *, prefer_class=False):
    own = tuple(row for row in GEAR_SETS.values() if row["specialization"] == specialization)
    eligible = own if own and (prefer_class or rng.random() < .6) else tuple(GEAR_SETS.values())
    pair = rng.choice(rng.choice(eligible)["pairs"])
    return f"{pair}.guild.5"


def set_progress(items):
    counts = {}
    for item in items:
        recipe = RECIPE_CATALOG.get(item)
        if recipe and recipe.set_id:
            counts[recipe.set_id] = counts.get(recipe.set_id, 0) + 1
    return counts


def set_details(set_id, count=0):
    definition = GEAR_SETS[set_id]
    return {"id": set_id, "name": definition["name"], "count": count, "total": len(definition["pairs"]),
            "skill": definition["skill"], "color": definition["color"], **definition["bonus"]}


def legendary_gear(rng, specialization, origin):
    if rng.random() < .10:
        return random_set_item(rng, specialization)
    pair = rng.choice(recipe_pool(origin, specialization=specialization))
    return recipe_id(pair["base"], pair["conversion"], origin, 5)


def recipe_pool(origin, slot=None, specialization=None):
    pairs = (RECIPE_PAIRS[pair] for pair in GEAR_CONTENT["pools"][origin])
    return tuple(
        pair for pair in pairs
        if (slot is None or RECIPE_CONVERSIONS[pair["conversion"]]["slot"] == slot)
        and (specialization is None or specialization in RECIPE_CONVERSIONS[pair["conversion"]]["classes"]
             or slot == "accessory")
    )


def random_recipe(rng, origin, level, *, slot=None, pairs=None):
    if pairs is None:
        pairs = recipe_pool(origin, slot) or recipe_pool(origin)
    pair = rng.choice(pairs)
    tier = min(max(level, 1), max(RECIPE_TIERS))
    if tier > max(1, level - 1) and rng.randrange(4) == 0:
        tier -= 1
    return recipe_id(pair["base"], pair["conversion"], origin, tier)


def _name_form(row, case):
    noun = row["noun"][case]
    if case == "nom":
        noun = noun[:1].upper() + noun[1:]
    return f'{noun} «{row["title"]}»' if row["title"] else noun


def item_name(item, case="nom"):
    """Return the authored noun form and the recipe's quoted title."""
    if case not in _CASES:
        raise ValueError(f"Неизвестный падеж: {case}")
    entry = RECIPE_CATALOG.get(item)
    row = entry._pair if entry else STARTER_EQUIPMENT[item]
    return _name_form(row, case)


def item_full_name(item, scars=(), case="nom"):
    """Append the origin and scars to the item's authored case form."""
    parts = [item_name(item, case)]
    if entry := RECIPE_CATALOG.get(item):
        parts.append(RECIPE_ORIGINS[entry.origin]["phrase"])
    parts.extend(GEAR_SCARS[scar]["phrase"] for scar in scars)
    return " ".join(parts)
