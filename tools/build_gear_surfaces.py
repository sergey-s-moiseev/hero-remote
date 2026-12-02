"""Готовит бесшовные фактуры и рисунки для примитивов конструктора."""

from pathlib import Path
import json

import numpy as np

from build_fx_atlas import rgba_png


ROOT = Path(__file__).resolve().parents[1]
MATERIALS = ROOT / "godot/assets/gear/materials"
ATLAS = ROOT / "godot/assets/gear/marks.png"
SIZE = 96
TILE = 32
RUNE_TILE = 31


def texture(name):
    y, x = np.mgrid[:SIZE, :SIZE] * (2 * np.pi / SIZE)
    grain = np.sin(x * 11 + .55 * np.sin(y * 2)) * np.sin(y * 13 + .62 * np.cos(x * 3))
    pattern = {
        "wood": np.sin(x * 14 + .7 * np.cos(y) + .43 * np.sin(y * 3)),
        "iron": np.sin(y * 24 + .24 * np.cos(x * 7)),
        "brass": np.sin(y * 18 + .36 * np.cos(x * 3)) + .32 * np.sin(x * 5 + y * 2),
        "cloth": (np.sin(x * 25) + np.sin(y * 24)) * .65,
        "leather": np.sin(x * 12 + y * 17) * np.cos(x * 18 - y * 11),
        "bone": np.sin(x * 4 + np.cos(y * 2)) * .85,
        "stone": np.sin(x * 9 - y * 8) * np.cos(y * 5 + x * 7),
        "paper": np.sin(y * 4 + np.cos(x * 2)) * .38,
    }[name]
    value = np.uint8(np.clip(236 + 10 * pattern + 5 * grain, 211, 255))
    pixels = np.full((SIZE, SIZE, 4), 255, dtype=np.uint8)
    pixels[:, :, :3] = value[:, :, None]
    return pixels


def marks(origin_count, scar_count):
    if origin_count + scar_count > RUNE_TILE:
        raise ValueError("The gear marks atlas needs more tiles")
    y, x = np.mgrid[:TILE, :TILE] / (TILE - 1) * 2 - 1
    radius = np.hypot(x, y)
    angle = np.arctan2(y, x)
    atlas = np.zeros((TILE * 4, TILE * 8, 4), dtype=np.uint8)
    atlas[:, :, :3] = 255
    for index in (*range(origin_count + scar_count), RUNE_TILE):
        if index < origin_count:
            ring = np.exp(-((radius - .65) / .06) ** 2)
            glyph = np.exp(-((radius - .28 - .11 * np.cos((3 + index % 5) * angle + index)) / .06) ** 2)
            alpha = np.maximum(ring, glyph)
        elif index < origin_count + scar_count:
            skew = -.65 + .21 * ((index - origin_count) % 7)
            scratch = np.exp(-((y - skew * x - .16 * np.sin(x * 5 + index)) / .07) ** 2)
            alpha = scratch * np.clip((.79 - radius) * 6, 0, 1)
        else:
            alpha = np.exp(-((np.abs(x) + .84 * np.abs(y) - .57) / .075) ** 2)
        row, column = divmod(index, 8)
        atlas[row * TILE:(row + 1) * TILE, column * TILE:(column + 1) * TILE, 3] = (alpha * 255).astype(np.uint8)
    return atlas


def main():
    content = json.loads((ROOT / "hero_remote/gear_content.json").read_text(encoding="utf-8"))
    MATERIALS.mkdir(parents=True, exist_ok=True)
    for material in content["materials"]:
        name = material["id"]
        (MATERIALS / f"{name}.png").write_bytes(rgba_png(texture(name)))
    ATLAS.write_bytes(rgba_png(marks(len(content["origins"]), len(content["scars"]))))


if __name__ == "__main__":
    main()
