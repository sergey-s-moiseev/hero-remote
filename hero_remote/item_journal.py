"""Силуэты и карточки описи находок."""

from functools import cache

from .equipment import RECIPE_CATALOG, RECIPE_PAIRS, recipe_id
from .inventory import describe_item


def silhouette_for(item):
    recipe = RECIPE_CATALOG.get(item)
    return f"{recipe.base}.{recipe.conversion}" if recipe else None


@cache
def journal_catalog():
    rows = {}
    for silhouette, pair in RECIPE_PAIRS.items():
        item = recipe_id(pair["base"], pair["conversion"], "guild", 5 if pair.get("set") else 1)
        details = describe_item(item)
        rows[silhouette] = {"silhouette": silhouette, "item": item, **{
            field: details[field] for field in ("name", "caption", "domain", "shape", "slot", "thumbnail")
        }}
    return rows
