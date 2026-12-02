"""Bake the monochrome life-state icons shared by the Godot and browser HUDs."""

from pathlib import Path
import sys

import numpy as np

from build_fx_atlas import rgba_png


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hero_remote.status_effects import LIFE_EFFECTS  # noqa: E402


def icon(kind, scale=64):
    y, x = np.mgrid[:scale, :scale] / (scale / 2) - 1
    radius = np.hypot(x, y)
    match kind:
        case "spark":
            shape = np.abs(x) ** .63 + np.abs(y) ** .63 - .88
        case "potion":
            shape = np.minimum(np.hypot(x * 1.25, (y - .18) * .96) - .47,
                               np.maximum(np.abs(x) - .16, np.abs(y + .31) - .34))
        case "heal":
            shape = np.minimum(np.maximum(np.abs(x) - .17, np.abs(y) - .61),
                               np.maximum(np.abs(x) - .61, np.abs(y) - .17))
        case "frailty":
            rear = np.maximum(np.abs(x) * .86 + np.abs(y) - .71, -y - .52)
            crack = np.abs(x - .17 * np.sin(9 * y)) - .058
            shape = np.maximum(rear, -crack)
        case "wind":
            shape = np.minimum.reduce([np.maximum(np.abs(x) - .64 + abs(row) * .26,
                                      np.abs(y - row - .12 * np.sin(x * 4)) - .09) for row in [-.39, 0, .39]])
        case "party":
            heads = np.minimum(np.hypot(x - .29, y + .24), np.hypot(x + .29, y + .24)) - .23
            shape = np.minimum(heads, np.maximum(np.hypot(x * .78, y - .38) - .43, -y + .06))
        case "coin":
            ring = np.abs(radius - .49) - .10
            line = np.maximum(np.abs(x) - .085, np.abs(y) - .29)
            shape = np.minimum(ring, line)
        case "sword" | "hammer":
            u, v = (x + y) / np.sqrt(2), (x - y) / np.sqrt(2)
            shaft = np.maximum(np.abs(u) - .12, np.abs(v) - .70)
            width = .31 if kind == "sword" else .39
            cross = np.maximum(np.abs(u) - width, np.abs(v + .29) - .10)
            shape = np.minimum(shaft, cross)
        case "book":
            shape = np.maximum(np.maximum(np.abs(x) - .63, np.abs(y - .22 * np.abs(x)) - .47),
                               .055 - np.abs(x))
        case "armor":
            shape = np.maximum(np.abs(x) + .52 * np.abs(y) - .64, np.abs(y) - .60)
            shape = np.maximum(shape, -(np.hypot(x, y + .57) - .25))
        case _:
            shape = radius - .58
    return (np.clip(.5 - shape * (scale / 2), 0, 1) * 255).astype(np.uint8)


def main():
    atlas = np.zeros((256, 512, 4), dtype=np.uint8)
    atlas[:, :, :3] = (59, 42, 28)
    for index, effect in enumerate(LIFE_EFFECTS.values()):
        row, column = divmod(index, 8)
        atlas[row * 64:(row + 1) * 64, column * 64:(column + 1) * 64, 3] = icon(effect.icon)
    png = rgba_png(atlas)
    for path in ("godot/assets/status-icons.png", "hero_remote/static/art/status-icons.png"):
        (ROOT / path).write_bytes(png)


if __name__ == "__main__":
    main()
