"""Fit the Meshy village exports to the scale and doorway anchors used by Godot."""

import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))

from hero_pair_preview.fit_gear_props import bounds, import_piece, shrink_textures


# Doorway X and facade Z, measured in the normalized Meshy bounds with Godot +Z forward.
BUILDINGS = {
    "town-hall": (0.0, .29),
    "temple": (.18, .29),
    "hospital": (0.0, .24),
    "cottage-red": (-.185, .39),
    "cottage-teal": (.225, .41),
    "smithy": (0.0, .39),
    "quarry-office": (.16, .35),
}
PROPS = ("well", "stall")


def build_asset(source: Path, output: Path) -> None:
    name = source.stem
    bpy.ops.wm.read_factory_settings(use_empty=True)
    obj = import_piece(source)
    mesh = obj.data
    door, front = BUILDINGS.get(name, (0.0, 0.0))

    low, high = bounds([vertex.co for vertex in mesh.vertices])
    size = high - low
    origin = (low + high) / 2
    origin.z = low.z
    for vertex in mesh.vertices:
        vertex.co = (
            (vertex.co.x - origin.x) / size.x - door,
            (vertex.co.y - origin.y) / size.y + front,
            (vertex.co.z - origin.z) / size.z,
        )
    mesh.update()
    texture_limit = 1024 if name in BUILDINGS else 512
    shrink_textures(obj, limit=texture_limit)
    bpy.ops.export_scene.gltf(filepath=str(output), export_format="GLB", export_animations=False,
                             export_image_format="JPEG", export_jpeg_quality=87)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else (*BUILDINGS, *PROPS)
    output_dir = root / "godot/assets/village"
    output_dir.mkdir(parents=True, exist_ok=True)
    for name in names:
        if name not in BUILDINGS and name not in PROPS:
            raise ValueError(f"Unknown village asset: {name}")
        build_asset(root / ".bench/meshy-village" / f"{name}.glb", output_dir / f"{name}.glb")
