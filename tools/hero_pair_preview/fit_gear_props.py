"""Prepare textured Meshy equipment GLBs for the shared in-game grip sockets."""

import argparse
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_avatar_assets import MATERIALS, cylinder, ellipsoid, pivot
from build_world_characters import box
from paint_game_assets import painted_material, repaint_base_colors

# In the hand, the grip is the origin, +Z is the front in Godot and +Y is the long axis.
# The latter becomes Blender +Z. Fractions measure from the bottom of an upright piece.
LONG_ITEMS = {
    "rolling_pin": (.66, .10),
    "fine_rolling_pin": (.66, .10),
    "ironbound_rolling_pin": (.68, .12),
    "sword": (.98, .145), "sabre": (.92, .185), "rapier": (.99, .34), "dagger": (.56, .43),
    "axe": (.98, .20), "double_axe": (1.07, .19), "hammer": (.88, .20), "mace": (.86, .18),
    "spear": (1.40, .34), "halberd": (1.42, .33), "staff": (1.36, .35), "wand": (.55, .18),
    "bow": (1.08, .50), "sling": (.48, .88),
}
SHIELDS = {"pot_lid": .47, "round_shield": .51, "kite_shield": .57, "tower_shield": .73, "bone_shield": .51}
CARRIED = {"lantern": (.43, .92), "basket": (.49, .90), "tome": (.38, .48),
           "herbs": (.37, .23), "focus": (.33, .22)}
ACCESSORIES = {"badge": .14, "amulet": .17, "chain": .25, "clasp": .14, "brooch": .14, "relic": .18}
SOURCE_ALIASES = {"pot_lid": "pot-lid-shield", "rolling_pin": "rolling-pin"}
AMMUNITION = ("arrow", "bolt", "sling_stone")
DETAIL_PAINT = {
    "Leather binding": ((.16, .072, .032), "hide"),
    "Battered iron": ((.38, .41, .42), "metal"),
    "Polished brass": ((.69, .40, .092), "metal"),
    "Amber oak": ((.53, .29, .106), "wood"),
    "Dyed fletching": ((.49, .105, .08), "cloth"),
    "River stone": ((.36, .41, .40), "hide"),
}
MATERIALS.update({name: color for name, (color, _) in DETAIL_PAINT.items()})


def import_piece(path):
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    imported = set(bpy.context.scene.objects) - before
    meshes = sorted((obj for obj in imported if obj.type == "MESH"), key=lambda obj: obj.name)
    if not meshes:
        raise ValueError(f"{path} has no mesh")
    other = [obj for obj in imported if obj.type != "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in meshes:
        transform = obj.matrix_world.copy()
        obj.parent = None
        obj.matrix_basis.identity()
        obj.data.transform(transform)
        obj.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    for obj in other:
        bpy.data.objects.remove(obj, do_unlink=True)
    obj = bpy.context.object
    if obj.data.has_custom_normals:
        obj.data.normals_split_custom_set([(0, 0, 0)] * len(obj.data.loops))
    return obj


def shrink_textures(obj, limit=512):
    textures = {node.image for material in obj.data.materials if material and material.use_nodes
                for node in material.node_tree.nodes if node.type == "TEX_IMAGE" and node.image}
    for image in textures:
        width, height = image.size
        if max(width, height) > limit:
            ratio = limit / max(width, height)
            image.scale(max(1, round(width * ratio)), max(1, round(height * ratio)))
            image.pack()


def bounds(points):
    return (Vector(tuple(min(point[i] for point in points) for i in range(3))),
            Vector(tuple(max(point[i] for point in points) for i in range(3))))


def upright(points, shape):
    low, high = bounds(points)
    if shape == "rolling_pin":
        return [Vector((p.z, p.y, -p.x)) for p in points]
    if high.x - low.x > (high.z - low.z) * 1.2:
        points = [Vector((-p.z, p.y, p.x)) for p in points]
    low, high = bounds(points)
    height = high.z - low.z
    if shape in {"bow", "sling", "ironbound_rolling_pin"}:
        return points

    def width_between(start, finish):
        sample = [p.x for p in points if start < (p.z - low.z) / height < finish]
        return max(sample) - min(sample) if sample else 0.0

    if shape in {"sword", "sabre", "rapier", "dagger"}:
        # The sword scan has the pommel at the top. The other blade scans have the tip at the top.
        reverse = shape == "sword"
    else:
        reverse = width_between(.03, .27) > width_between(.73, .97)
    if reverse:
        return [Vector((-p.x, p.y, -p.z)) for p in points]
    return points


def grip_at(points, fraction):
    low, high = bounds(points)
    height = high.z - low.z
    z = low.z + height * fraction
    band = [p for p in points if abs(p.z - z) < height * .027]
    a, b = bounds(band or points)
    center = (a + b) / 2
    return Vector((center.x, center.y, z))


def fit_prop(source, shape):
    obj = import_piece(source)
    obj.name = shape
    coords = [v.co.copy() for v in obj.data.vertices]
    if shape in LONG_ITEMS:
        coords = upright(coords, shape)
    low, high = bounds(coords)
    size = high - low
    center = (low + high) / 2
    if shape in LONG_ITEMS:
        span, fraction = LONG_ITEMS[shape]
        origin = grip_at(coords, fraction)
        if shape == "bow":
            middle = [p for p in coords if abs(p.z - center.z) < size.z * .09]
            a, b = bounds(middle or coords)
            # The string is nearly invariant laterally through the middle.
            # Use the thicker side for the stave and orient it out toward the target.
            left = [(p.y, p.x) for p in middle if p.x < (a.x + b.x) / 2]
            right = [(p.y, p.x) for p in middle if p.x >= (a.x + b.x) / 2]
            spread = lambda data: max(v[0] for v in data) - min(v[0] for v in data) if data else 0.0
            if spread(left) > spread(right):
                coords = [Vector((-p.x, -p.y, p.z)) for p in coords]
                low, high = bounds(coords)
                middle = [p for p in coords if abs(p.z - center.z) < size.z * .09]
                a, b = bounds(middle or coords)
            origin.x = b.x - (b.x - a.x) * .08
            origin.y = (low.y + high.y) / 2
        scale = span / size.z
    elif shape in SHIELDS:
        origin = Vector((center.x, high.y - size.y * .14, center.z))
        scale = SHIELDS[shape] / max(size.x, size.z)
    elif shape == "crossbow":
        origin = Vector((center.x, center.y + size.y * .22, low.z + size.z * .35))
        scale = .73 / max(size.x, size.y)
    elif shape in CARRIED:
        span, fraction = CARRIED[shape]
        origin = grip_at(coords, fraction)
        scale = span / max(size.x, size.z)
    else:
        origin = Vector((center.x, high.y, center.z))
        scale = ACCESSORIES[shape] / max(size.x, size.z)

    for vertex, point in zip(obj.data.vertices, coords):
        vertex.co = (point - origin) * scale
        if shape in ("sword", "sabre", "rapier", "dagger", "axe", "double_axe", "hammer", "mace", "halberd"):
            # Emphasize the business end while preserving the wrist and second grip.
            vertex.co.x *= 1 + .15 * min(1, max(0, (vertex.co.z - .13) / .35))
    obj.data.update()
    shrink_textures(obj)
    repaint_base_colors(obj)
    return obj


def pin_bands(pin, shape):
    iron = shape == "ironbound_rolling_pin"
    heights = (.14, .285, .455) if iron else (.13, .48)
    half_width = .019 if iron else .010
    for height in heights:
        section = [vertex.co for vertex in pin.data.vertices if abs(vertex.co.z - height) < .02]
        low, high = bounds(section)
        x, y = (low.x + high.x) / 2, (low.y + high.y) / 2
        radius = max((co.xy - Vector((x, y))).length for co in section) + .006
        cylinder("Metal band", (x, y, height - half_width), (x, y, height + half_width),
                 radius, radius, "Battered iron" if iron else "Polished brass")
        if iron:
            for side in (-1, 1):
                ellipsoid("Band nail", (x + side * radius, y, height), (.007, .010, .010), "Leather binding")


def build_ammunition(shape):
    origin = pivot(shape, (0, 0, 0))
    if shape == "sling_stone":
        pebble = ellipsoid("River pebble", (0, 0, 0), (.061, .053, .044), "River stone", origin)
        pebble.rotation_euler.z = .29
        return
    length = .54 if shape == "arrow" else .36
    rear, front = length / 2, -length / 2
    cylinder("Shaft", (0, rear, 0), (0, front + .069, 0), .014, .009, "Amber oak", origin)
    cylinder("Hammered point", (0, front + .086, 0), (0, front, 0), .031, .003, "Battered iron", origin)
    for side in (-1, 1):
        feather = box("Fletching", (side*.024, rear - .074, .006), (.040, .093, .014),
                      "Dyed fletching", origin, .007)
        feather.rotation_euler.z = side * -.26


def export_prop(target):
    for name, (color, grain) in DETAIL_PAINT.items():
        if bpy.data.materials.get(name):
            painted_material(name, color, grain)
    bpy.ops.export_scene.gltf(filepath=str(target), export_format="GLB", export_animations=False,
                             export_image_format="JPEG", export_jpeg_quality=86)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("source_dirs", nargs="+", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.output.mkdir(parents=True, exist_ok=True)
    for shape in (*LONG_ITEMS, *SHIELDS, "crossbow", *CARRIED, *ACCESSORIES):
        base = SOURCE_ALIASES.get(shape, shape)
        source = next((folder / f"{base}.glb" for folder in args.source_dirs if (folder / f"{base}.glb").is_file()), None)
        needs_bands = shape in ("fine_rolling_pin", "ironbound_rolling_pin") and source is None
        if needs_bands:
            source = next((folder / "rolling-pin.glb" for folder in args.source_dirs if (folder / "rolling-pin.glb").is_file()), None)
        if not source:
            continue
        target = args.output / f"{shape}.glb"
        if target.exists() and target.stat().st_mtime >= max(
                source.stat().st_mtime, Path(__file__).stat().st_mtime,
                Path(__file__).resolve().parents[1].joinpath("paint_game_assets.py").stat().st_mtime):
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        prop = fit_prop(source, "rolling_pin" if needs_bands else shape)
        if needs_bands:
            pin_bands(prop, shape)
        export_prop(target)
    for shape in AMMUNITION:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        build_ammunition(shape)
        export_prop(args.output / f"{shape}.glb")


if __name__ == "__main__":
    main()
