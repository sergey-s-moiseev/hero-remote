"""Render the recipe catalog and starter gear at miniature size using the game scene."""
import argparse
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from hero_remote.equipment import RECIPE_CATALOG, RECIPE_PAIRS, recipe_id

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
            "file": "recipes/" + silhouette.replace(".", "-"),
            "slot": recipe.slot,
            "visual": {**recipe.visual(), "rarity": "gold" if is_set else "green"},
        }
    for thumbnail, (slot, asset, color, accent) in FIXED_ITEMS.items():
        yield {"file": thumbnail, "slot": slot,
               "visual": {"shape": "rolling_pin" if asset.endswith("rolling_pin") else asset,
                          "asset": asset, "level": 1, "color": color, "accent": accent}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "hero_remote/static/art/items")
    parser.add_argument("--only", action="append", help="Render only the selected thumbnail path, without extension.")
    args = parser.parse_args()
    jobs = [job for job in render_jobs() if not args.only or job["file"] in args.only]
    if not jobs:
        parser.error("no matching item thumbnails")
    output = args.output.resolve()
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
