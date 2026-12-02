"""Bake the procedural surface tiles used by the first-pass web scene."""

from pathlib import Path

import numpy as np

from build_fx_atlas import rgba_png


OUT = Path(__file__).resolve().parents[1] / "godot/assets/environment"
TILE = 256

ARCHITECTURE = (
    "plaster_ochre", "plaster_cream", "plaster_sage", "timber",
    "shingle_terracotta", "shingle_slate", "guild_stone", "guild_wood",
    "floorboards", "interior_plaster",
)
LAND = ("meadow", "forest_floor", "cobble", "dirt", "sand", "mud", "quarry_stone")
CELLAR = ("wet_brick", "cellar_floor", "damp_stone")


def tile_noise(size, bands, seed):
    """Blend periodic random lattices into seamless, non-directional grain."""
    rng = np.random.default_rng(seed)
    result = np.zeros((size, size))
    for frequency, amplitude in bands:
        sample = np.arange(size) * frequency / size
        i = np.floor(sample).astype(int)
        j = (i + 1) % frequency
        t = sample - i
        t = t * t * (3 - 2 * t)
        lattice = rng.uniform(-1, 1, (frequency, frequency))
        upper = lattice[i[:, None], i] * (1 - t) + lattice[i[:, None], j] * t
        lower = lattice[j[:, None], i] * (1 - t) + lattice[j[:, None], j] * t
        result += amplitude * (upper * (1 - t[:, None]) + lower * t[:, None])
    return result


def pattern(key, index):
    y, x = np.mgrid[:TILE, :TILE] / TILE
    grain = tile_noise(TILE, ((5, .055), (13, .032), (31, .025), (73, .018)), 881 + index)
    if key in {"timber", "guild_wood", "floorboards"}:
        board = x * 4
        seam = np.minimum(board % 1, 1 - board % 1)
        # Wood grain follows the boards. Broad weathering has no shared direction.
        along_board = tile_noise(TILE, ((11, .055),), 933 + index).mean(axis=0)
        joints = .16 * np.exp(-seam * 37) if key == "floorboards" else 0
        return .98 + grain + along_board - joints
    if key.startswith("shingle") or key in {"guild_stone", "wet_brick", "cellar_floor", "cobble"}:
        shingle = key.startswith("shingle")
        courses, columns = (6, 6) if shingle else (4, 3)
        row = np.floor(y * courses).astype(int)
        slot = x * columns + (row % 2) * .5
        px, py = slot % 1, (y * courses) % 1
        joint = np.minimum(np.minimum(px, 1 - px), np.minimum(py, 1 - py))
        shades = np.random.default_rng(282 + index).uniform(-.09, .09, (courses, columns))
        stone = shades[row, np.floor(slot).astype(int) % columns]
        return .94 + stone + grain - .24 * np.exp(-joint * 34)
    if key in {"forest_floor", "quarry_stone"}:
        flecks = np.maximum(0, tile_noise(TILE, ((35, 1.0),), 983 + index) - .40)
        return .91 + grain + .22 * flecks
    return .97 + grain


def bake(name, keys):
    rows = (len(keys) + 3) // 4
    atlas = np.full((rows * TILE, 4 * TILE, 4), 255, dtype=np.uint8)
    for index, key in enumerate(keys):
        values = np.clip(np.rint(pattern(key, index) * 228), 0, 255).astype(np.uint8)
        row, column = divmod(index, 4)
        atlas[row * TILE:(row + 1) * TILE, column * TILE:(column + 1) * TILE, :3] = values[:, :, None]
    (OUT / f"surfaces-{name}.png").write_bytes(rgba_png(atlas))


if __name__ == "__main__":
    for atlas, keys in (("architecture", ARCHITECTURE), ("land", LAND), ("cellar", CELLAR)):
        bake(atlas, keys)
