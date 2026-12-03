"""Готовит процедурный атлас боя 512×512 из девяти полос по восемь кадров."""

from pathlib import Path
from struct import pack
from zlib import compress, crc32

import numpy as np


SIZE = 512
FRAME_WIDTH = 64
FRAME_HEIGHT = 56
OUTPUT = Path(__file__).resolve().parents[1] / "godot/assets/fx/atlas.png"


def masks():
    y, x = np.ogrid[-1:1:complex(0, FRAME_HEIGHT), -1:1:complex(0, FRAME_WIDTH)]
    angle = np.arctan2(y, x)
    radius = np.hypot(x, y)

    for frame in range(8):
        phase = frame / 7
        grow = 0.35 + phase * 0.58
        ring = np.exp(-((radius - grow) / 0.07) ** 2)
        star = np.exp(-(radius / (0.18 + 0.5 * np.cos(4 * angle) ** 6)) ** 3)
        cloud = np.clip(1 - radius / (grow + .13 * np.cos(5 * angle)), 0, 1) ** .65
        flame = np.clip(1 - np.hypot(x * (2 + y), (y + .25) / .82), 0, 1)
        drop = np.clip(1 - np.hypot(x * (1.6 - y), y / .8), 0, 1)
        stain = np.clip((grow + .1 * np.sin(7 * angle + phase) - radius) * 7, 0, 1)
        arc = ring * np.clip((np.cos(angle - phase * 2) + .32) * 2, 0, 1)
        yield frame, (cloud, star * (1 - .7 * phase), cloud * (1 - .7 * phase),
                      ring * star, arc, ring, flame, drop if frame < 4 else stain, star)


def png_chunk(name, data):
    body = name + data
    return pack(">I", len(data)) + body + pack(">I", crc32(body))


def rgba_png(atlas):
    height, width = atlas.shape[:2]
    raw = b"".join(b"\0" + row.tobytes() for row in atlas)
    return (b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
            + png_chunk(b"IDAT", compress(raw, 9)) + png_chunk(b"IEND", b""))


def main():
    atlas = np.zeros((SIZE, SIZE, 4), dtype=np.uint8)
    atlas[:, :, :3] = 255
    for frame, rows in masks():
        for row, mask in enumerate(rows):
            atlas[row * FRAME_HEIGHT:(row + 1) * FRAME_HEIGHT, frame * FRAME_WIDTH:(frame + 1) * FRAME_WIDTH, 3] = (
                np.clip(mask, 0.0, 1.0) * 255).astype(np.uint8)
    png = rgba_png(atlas)
    if len(png) > 512 * 1024:
        raise SystemExit(f"Атлас превысил 0,5 МиБ: {len(png)} байт")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_bytes(png)


if __name__ == "__main__":
    main()
