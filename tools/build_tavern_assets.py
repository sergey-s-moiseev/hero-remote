"""Prepare the textured Meshy taproom exports for Godot."""

import sys
from math import pi
from pathlib import Path

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))

from hero_pair_preview.fit_gear_props import bounds, import_piece, shrink_textures

ASSETS = ("bar-counter", "floor-deck", "round-table", "stool", "tankard", "taproom-module", "tavern-exterior")


def build_asset(source: Path, output: Path) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mesh = import_piece(source).data
    if source.stem == "floor-deck":
        mesh.transform(Matrix.Rotation(-pi / 2, 4, "X"))
    elif source.stem == "tavern-exterior":
        mesh.transform(Matrix.Rotation(pi / 2, 4, "Z"))

    low, high = bounds([vertex.co for vertex in mesh.vertices])
    size = high - low
    origin = (low + high) / 2
    origin.z = low.z
    for vertex in mesh.vertices:
        vertex.co = [(vertex.co[axis] - origin[axis]) / size[axis] for axis in range(3)]
    mesh.update()
    shrink_textures(bpy.context.object, limit=1024 if source.stem == "tavern-exterior" else 512)
    bpy.ops.export_scene.gltf(filepath=str(output), export_format="GLB", export_animations=False)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    source_dir = root / ".bench/meshy-tavern"
    output_dir = root / "godot/assets/tavern"
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ASSETS
    output_dir.mkdir(parents=True, exist_ok=True)
    for name in names:
        if name not in ASSETS:
            raise ValueError(f"Unknown tavern asset: {name}")
        build_asset(source_dir / f"{name}.glb", output_dir / f"{name}.glb")
