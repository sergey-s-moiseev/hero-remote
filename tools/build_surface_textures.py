"""Bake the procedural surface tiles used by the first-pass web scene."""

from pathlib import Path

import numpy as np

from build_fx_atlas import rgba_png


OUT = Path(__file__).resolve().parents[1] / "godot/assets/environment"
TILE = 256
GUTTER = 2
BODY = TILE - 2 * GUTTER

ARCHITECTURE = (
    "plaster_ochre", "plaster_cream", "plaster_sage", "timber",
    "shingle_terracotta", "shingle_slate", "guild_stone", "guild_wood",
    "floorboards", "interior_plaster",
)
LAND = ("meadow", "forest_floor", "cobble", "dirt", "sand", "mud", "quarry_stone")
CELLAR = ("wet_brick", "cellar_floor")


def pattern(key, index):
    y, x = np.mgrid[:BODY, :BODY] / BODY
    phase = index * 0.293
    layers = np.sin(2 * np.pi * (x * 5 + y * 3 + phase))
    strokes = np.cos(2 * np.pi * (x * 19 - y * 7 + layers * 0.22))
    speckle = np.sin(2 * np.pi * (x * 59 + y * 37)) * np.sin(2 * np.pi * (x * 41 - y * 54))
    if key in {"timber", "guild_wood", "floorboards"}:
        grain = np.cos(2 * np.pi * (x * 20 + 0.18 * np.sin(2 * np.pi * y * 3) + 0.14 * layers))
        seam = np.minimum(np.mod(x * 4, 1), 1 - np.mod(x * 4, 1))
        return 0.98 + 0.051 * grain + 0.037 * strokes - (0.18 * (seam < .034) if key == "floorboards" else 0)
    if key.startswith("shingle") or key in {"guild_stone", "wet_brick", "cellar_floor", "cobble"}:
        courses = 5 if key.startswith("shingle") else 4
        row = np.floor(y * courses)
        px = np.mod(x * (6 if key.startswith("shingle") else 3) + (row % 2) * 0.5, 1)
        py = np.mod(y * courses, 1)
        joint = np.minimum(np.minimum(px, 1 - px), np.minimum(py, 1 - py))
        brick = np.cos(row * 2.1 + np.floor(x * 6 + row % 2 * .5) * 4.3)
        return 0.94 + 0.10 * brick + 0.036 * strokes + .038 * layers - 0.24 * np.exp(-joint * 34)
    if key == "sand":
        return 0.97 + 0.11 * np.sin(2 * np.pi * (y * 13 + x * 3 + layers * 0.23)) + .035 * speckle
    if key in {"forest_floor", "quarry_stone"}:
        grains = np.maximum(0, strokes * np.cos(2 * np.pi * (y * 21 + x * 6))) ** 3
        return 0.91 + 0.04 * layers + 0.23 * grains + .035 * speckle
    if key in {"meadow", "dirt", "mud"}:
        return 0.95 + 0.06 * layers + 0.065 * strokes + .065 * speckle
    return 0.97 + 0.038 * layers + 0.044 * strokes + .019 * speckle


def bake(name, keys):
    rows = (len(keys) + 3) // 4
    atlas = np.full((rows * TILE, 4 * TILE, 4), 255, dtype=np.uint8)
    for index, key in enumerate(keys):
        values = np.clip(np.rint(pattern(key, index) * 228), 0, 255).astype(np.uint8)
        values = np.pad(values, GUTTER, mode="wrap")
        row, column = divmod(index, 4)
        atlas[row * TILE:(row + 1) * TILE, column * TILE:(column + 1) * TILE, :3] = values[:, :, None]
    (OUT / f"surfaces-{name}.png").write_bytes(rgba_png(atlas))


if __name__ == "__main__":
    for atlas, keys in (("architecture", ARCHITECTURE), ("land", LAND), ("cellar", CELLAR)):
        bake(atlas, keys)
