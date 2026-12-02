"""Build the procedural surface assets shared by equipment."""

from pathlib import Path
from struct import pack
from zlib import compress

import numpy as np

from build_fx_atlas import png_chunk


OUTPUT = Path(__file__).resolve().parents[1] / "godot/assets/gear/wear_mask.png"
SIZE = 128


def wear_mask():
    random = np.random.default_rng(417)
    y, x = np.mgrid[0:SIZE, 0:SIZE] / SIZE
    mask = np.zeros((SIZE, SIZE))

    # Repeated, seamless mottling. Distances wrap across the texture edges.
    for _ in range(19):
        cx, cy = random.uniform(0, 1, 2)
        radius_x, radius_y = random.uniform(.02, .13, 2)
        dx = (x - cx + .5) % 1.0 - .5
        dy = (y - cy + .5) % 1.0 - .5
        mask += random.uniform(.05, .26) * np.exp(-((dx / radius_x) ** 2 + (dy / radius_y) ** 2))

    # Fine scratches with tapered ends.
    for _ in range(24):
        cx, cy = random.uniform(0, 1, 2)
        dx = (x - cx + .5) % 1.0 - .5
        dy = (y - cy + .5) % 1.0 - .5
        direction = random.uniform(.15, .9)
        along = dx * np.cos(direction) + dy * np.sin(direction)
        across = -dx * np.sin(direction) + dy * np.cos(direction)
        length = random.uniform(.02, .12)
        width = random.uniform(.0015, .004)
        mask += .75 * np.exp(-(across / width) ** 2) * np.maximum(0, 1 - (along / length) ** 2)
    return (np.clip(mask, 0, 1) * 255).astype(np.uint8)


def main():
    rows = b"".join(b"\0" + row.tobytes() for row in wear_mask())
    image = (b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", pack(">IIBBBBB", SIZE, SIZE, 8, 0, 0, 0, 0))
             + png_chunk(b"IDAT", compress(rows, 9)) + png_chunk(b"IEND", b""))
    if len(image) > 16 * 1024:
        raise SystemExit(f"Маска износа превысила 16 КиБ ({len(image)} байт)")
    OUTPUT.write_bytes(image)


if __name__ == "__main__":
    main()
