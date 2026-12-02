"""Render the wearable game GLBs into transparent 104 px item artwork with Blender."""
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "godot/assets/gear"
OUTPUT = ROOT / "hero_remote/static/art/items"
PALETTES = {
    "vessel_helm": ((.43, .52, .58), (.65, .34, .13)),
    "bowl_helm": ((.42, .50, .56), (.83, .60, .28)),
    "soft_hood": ((.25, .32, .25), (.71, .57, .34)),
    "tall_hood": ((.34, .22, .53), (.71, .52, .29)),
    "brim_hat": ((.52, .30, .13), (.88, .63, .31)),
    "crown_helm": ((.72, .45, .16), (.40, .24, .56)),
    "cloth_cloak": ((.38, .18, .34), (.83, .59, .36)),
    "banner_cloak": ((.24, .39, .49), (.78, .56, .26)),
    "pack_cloak": ((.50, .29, .15), (.65, .49, .29)),
    "wing_cloak": ((.73, .48, .31), (.47, .29, .24)),
}


def render(asset, palette, path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(ASSETS / f"{asset}.glb"))
    parts = [part for part in bpy.context.scene.objects if part.type == "MESH"]
    for paint in bpy.data.materials:
        paint.diffuse_color = (*palette[paint.name.startswith("Trim")], 1.0)
    points = [part.matrix_world @ Vector(point) for part in parts for point in part.bound_box]
    low = Vector(min(point[axis] for point in points) for axis in range(3))
    high = Vector(max(point[axis] for point in points) for axis in range(3))
    center = (low + high) * .5
    camera_to_subject = Vector((-1.75, 4.0 if asset.endswith("cloak") else -4.0, 2.0))
    bpy.ops.object.camera_add(location=center + camera_to_subject)
    camera = bpy.context.object
    camera.rotation_euler = (-camera_to_subject).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    plane = [camera.rotation_euler.to_matrix().transposed() @ (point - center) for point in points]
    camera.data.ortho_scale = 2.37 * max(max(abs(point.x), abs(point.y)) for point in plane)
    scene = bpy.context.scene
    scene.camera = camera
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.film_transparent = True
    scene.render.resolution_x = scene.render.resolution_y = 208
    scene.render.resolution_percentage = 100
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = str(path)
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    bpy.ops.render.render(write_still=True)


def main():
    with TemporaryDirectory() as directory:
        preview = Path(directory) / "item.png"
        for asset, palette in PALETTES.items():
            render(asset, palette, preview)
            output = OUTPUT / (asset.replace("_", "-") + ".webp")
            run(["cwebp", "-quiet", "-q", "90", "-resize", "104", "104", str(preview), "-o", str(output)], check=True)


if __name__ == "__main__":
    main()
