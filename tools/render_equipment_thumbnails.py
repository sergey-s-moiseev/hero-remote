"""Render the recipe catalog and starter gear at miniature size using the game scene."""
import argparse
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hero_remote.equipment import CATALOG, FAMILIES, RECIPE_CATALOG, RECIPE_PAIRS, item_id, recipe_id
from hero_remote.inventory import gear_thumbnail

FIXED_ITEMS = {
    "rolling-pin": ("main_hand", "rolling_pin", "#c5914a", "#533624"),
    "fine-rolling-pin": ("main_hand", "fine_rolling_pin", "#b9793f", "#66432d"),
    "ironbound-rolling-pin": ("main_hand", "ironbound_rolling_pin", "#705644", "#a3a5a1"),
    "pot-lid": ("off_hand", "pot_lid", "#9da3a6", "#ad7d50"),
    "axe": ("main_hand", "axe", "#8a9391", "#82735e"),
    "sword": ("main_hand", "sword", "#bcc3ca", "#bd9859"),
}
BATCH_SIZE = 80


def render_jobs():
    for silhouette, pair in sorted(RECIPE_PAIRS.items()):
        is_set = bool(pair.get("set"))
        recipe = RECIPE_CATALOG[recipe_id(pair["base"], pair["conversion"], "guild", 5 if is_set else 1)]
        yield {
            "file": gear_thumbnail(recipe_id(pair["base"], pair["conversion"], "guild", 5 if is_set else 1)),
            "slot": recipe.slot,
            "visual": {**recipe.visual(), "rarity": "gold" if is_set else "green"},
        }
    for thumbnail, (slot, asset, color, accent) in FIXED_ITEMS.items():
        yield {"file": thumbnail, "slot": slot,
               "visual": {"shape": "rolling_pin" if asset.endswith("rolling_pin") else asset,
                          "asset": asset, "level": 1, "color": color, "accent": accent}}
    for family in FAMILIES:
        item = item_id(family, 3, 0)
        entry = CATALOG[item]
        visual = {**entry.visual(), "rarity": "green"}
        if entry.slot == "outfit":
            visual["style"] = entry.shape
        yield {"file": gear_thumbnail(item), "slot": entry.slot, "visual": visual}
    for item, style, color, accent in (
        ("starter_outfit", "workwear", "#b9a581", "#765747"),
        ("fine_outfit", "scholar", "#578785", "#bc975e"),
        ("guard_outfit", "guard", "#8a9391", "#705644"),
    ):
        yield {"file": gear_thumbnail(item), "slot": "outfit",
               "visual": {"shape": "plate" if style == "guard" else "vest", "style": style, "level": 1,
                          "color": color, "accent": accent, "rarity": "green"}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "hero_remote/static/art/items")
    parser.add_argument("--only", action="append", help="Render only the selected thumbnail path, without extension.")
    parser.add_argument("--missing", action="store_true", help="Render only thumbnails missing from the output.")
    args = parser.parse_args()
    output = args.output.resolve()
    jobs = [job for job in render_jobs() if (not args.only or job["file"] in args.only)
            and (not args.missing or not (output / (job["file"] + ".webp")).is_file())]
    if not jobs:
        if args.missing:
            return
        parser.error("no matching item thumbnails")
    for job in jobs:
        (output / job["file"]).parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="hero-items-") as temp:
        fixture = Path(temp) / "items.json"
        for start in range(0, len(jobs), BATCH_SIZE):
            fixture.write_text(json.dumps(jobs[start:start + BATCH_SIZE]), encoding="utf-8")
            subprocess.run(["godot", "--path", str(ROOT / "godot"), "--audio-driver", "Dummy",
                            "--script", str(ROOT / "tools/render_equipment_thumbnails.gd"),
                            "--", str(fixture), str(output)], check=True)


if __name__ == "__main__":
    main()
