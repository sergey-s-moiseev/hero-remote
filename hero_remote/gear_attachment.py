"""Оценки привязанности и грани вкуса персонажей."""

from .equipment import GEAR_SCARS, RECIPE_BASES, RECIPE_CATALOG, item_full_name


TRAIT_TASTES = {
    "greed": ("port", "guild"), "vanity": ("brass", "cloth", "slash"),
    "curiosity": ("kitchen", "household", "cast"), "bravery": ("two_handed", "polearm", "war"),
    "stubbornness": ("smith", "iron"),
}
PRIORITY_TASTES = {
    "duty": ("guild", "archive"), "craft": ("smith", "quarry", "temple"),
    "preparation": ("hospital", "smith"), "hospitality": ("tavern", "kitchen"),
    "independence": ("forest", "port"), "solidarity": ("hospital", "tavern"),
    "discovery": ("forest", "household", "office"),
}
AMBIGUOUS_FACETS = {"port", "quarry"}
IMPORTANT_ITEM_EVENTS = {"item_rule_helped", "item_scarred", "item_omen", "item_keepsake", "item_broke"}
ITEM_LINES = {
    "item_found": ("{item}. Проверим в деле.", "Не по описи, зато в руку."),
    "item_rule_helped": ("{item}. Вот что выручило.",),
    "item_scarred": ("Отметка осталась. Значит, было дело.",),
    "item_repaired": ("Семён залатал. Ещё послужит.",),
    "item_broke": ("Сломалась. Жалко, но по описи положено.",),
    "item_keepsake": ("Продать можно. Рука не поднимается.",),
    "item_replaced": ("Жаль снимать. Но обновка куда надёжнее.",),
    "keepsake_sold": ("Пришлось. В рюкзаке место не резиновое.",),
    "item_omen": ("С этой вещью в этот раз повезло. Совпадение записано.",),
    "item_sold": ("Ушла по описи. Без претензий.",),
    "familiar": ("Обе годятся. Эта — привычнее.",),
    "class_fit": ("По классу положено другое. Нужно переодеться.",),
}


def item_voice_line(line, scene, short_name):
    """Refresh item names in the two authored templates retained by older saves."""
    if not scene or not line:
        return line
    name = scene["name"]
    for kind, old in (("item_found", f"{name}. Сначала проверим, как оно в деле."),
                      ("item_rule_helped", f"{name} сегодня отработала свою строку в карточке.")):
        if line == old:
            return ITEM_LINES[kind][0].format(item=short_name.capitalize())
    return line


def gear_facets(item):
    if recipe := RECIPE_CATALOG.get(item):
        return {"domain": recipe.domain, "material": RECIPE_BASES[recipe.base]["material"],
                "origin": recipe.origin, "moveset": recipe.moveset}
    return {}


def _taste_keys(facet):
    return (f"domain:{facet}", f"origin:{facet}") if facet in AMBIGUOUS_FACETS else (facet,)


def initial_taste(mind):
    taste = {}
    for trait, facets in TRAIT_TASTES.items():
        delta = 0.3 * (getattr(mind.traits, trait) - 50) / 50
        for facet in facets:
            for key in _taste_keys(facet):
                taste[key] = round(taste.get(key, 0) + delta, 2)
    for facet in PRIORITY_TASTES[mind.outlook.priority]:
        for key in _taste_keys(facet):
            taste[key] = round(taste.get(key, 0) + 0.2, 2)
    return taste


def taste_keys(item):
    return tuple(f"{kind}:{value}" if value in AMBIGUOUS_FACETS else value
                 for kind, value in gear_facets(item).items())


def taste_score(taste, item):
    return sum(taste.get(key, 0) for key in taste_keys(item))


def item_scene(item, scars, properties=()):
    recipe = RECIPE_CATALOG.get(item)
    if recipe is None:
        return {}
    return {"name": item_full_name(item, scars), "name_gen": item_full_name(item, scars, "gen"),
            "properties": [prop["text"] for prop in properties],
            "scar_notes": [GEAR_SCARS[scar]["note"] for scar in scars if scar in GEAR_SCARS]}
