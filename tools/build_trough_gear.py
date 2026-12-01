"""Build the carved oak trough in its three equipment forms."""
from math import cos, sin
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_field_equipment import OUTPUT, merge_meshes, texture_material
from build_household_gear import bar, box


def carved_trough(paint):
    # Each cross-section traces the solid lip, hollow basin, and outer keel.
    profile = [
        (.014, -.122), (-.012, -.128), (-.024, -.113), (-.016, -.093),
        (.012, -.071), (.037, -.042), (.046, 0), (.037, .042),
        (.012, .071), (-.016, .093), (-.024, .113), (-.012, .128),
        (.014, .122), (.048, .096), (.063, .058), (.067, 0),
        (.063, -.058), (.048, -.096),
    ]
    sections = [(-.351, .59, .06), (-.333, .78, .10), (-.301, .92, .45),
                (-.260, 1.0, .93), (-.151, 1.02, 1.0), (-.029, 1.00, 1.0),
                (.129, 1.03, 1.0), (.241, .99, .99), (.290, .94, .65),
                (.318, .86, .25), (.341, .73, .09), (.350, .58, .07)]
    width = len(profile)
    vertices = [
        (x, y - (-.009 + y) * (1 - depth) if 2 < i < 10 else y,
         z * spread + .003 * sin((x + .26) * 26))
        for x, spread, depth in sections for i, (y, z) in enumerate(profile)
    ]
    faces = [
        (ring * width + i, (ring + 1) * width + i, (ring + 1) * width + ((i + 1) % width),
         ring * width + (i + 1) % width)
        for ring in range(len(sections) - 1) for i in range(width)
    ]
    faces.extend([tuple(range(width)),
                  tuple((len(sections) - 1) * width + i for i in reversed(range(width)))])
    data = bpy.data.meshes.new("Hollowed oak with rounded lip")
    data.from_pydata(vertices, [], faces)
    data.update()
    for tone in ("wood", "basin", "rim"):
        data.materials.append(paint[tone])
    uv = data.uv_layers.new()
    for face in data.polygons:
        band = face.index % width
        is_cap = face.index >= width * (len(sections) - 1)
        face.material_index = 2 if band in (0, 1, 10, 11) else 1 if 2 <= band <= 9 else 0
        face.use_smooth = not is_cap
        for i in face.loop_indices:
            x, y, z = vertices[data.loops[i].vertex_index]
            uv.data[i].uv = ((z + .13) / .26 if is_cap else (x + .36) / .72,
                             (y + .04) / .13 if is_cap else .5 + z / .27)
    part = bpy.data.objects.new("Hollowed oak with rounded lip", data)
    bpy.context.collection.objects.link(part)
    for x in (-.278, .270):
        for sign in (-1, 1):
            iron = box("Worn lip repair", (x, -.011, sign * .106), (.029, .019, .029), paint["iron"], .004)
            iron.rotation_euler.x = sign * .30
            bar("Copper repair tack", (x, -.021, sign * .107),
                (x, -.028, sign * .108), .0065, .0045, paint["bronze"], sides=8)


def cord(name, points, rope, thickness):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 8
    curve.bevel_resolution = 2
    curve.bevel_depth = thickness
    line = curve.splines.new("BEZIER")
    line.bezier_points.add(len(points) - 1)
    for pivot, position in zip(line.bezier_points, points):
        pivot.co = position
        pivot.handle_left_type = pivot.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, curve)
    curve.materials.append(rope)
    bpy.context.collection.objects.link(obj)


def pendant(paint):
    # The highest point of the cord is the pendant pivot. It hangs below that point.
    rotation = -.36
    for obj in bpy.context.scene.objects:
        _, y, z = obj.location
        obj.location.y = y * cos(rotation) - z * sin(rotation) - .48
        obj.location.z = y * sin(rotation) + z * cos(rotation) - .87
        obj.rotation_euler = (Matrix.Rotation(rotation, 3, "X") @ obj.rotation_euler.to_matrix()).to_euler()
    cord("Waxed cord", [
        (-.275, -.464, -.762), (-.386, -.436, -.624), (-.430, -.350, -.389),
        (-.363, -.270, -.133), (-.182, -.115, -.018), (0, 0, 0),
        (.181, -.115, -.018), (.365, -.270, -.133), (.424, -.350, -.393),
        (.374, -.436, -.625), (.271, -.464, -.765),
    ], paint["rope"], .018)
    for x in (-.274, .270):
        bar("Tied cord end", (x, -.463, -.846), (x + .008, -.463, -.762),
            .026, .021, paint["rope"], sides=10)
    return [(-.118, -.508, -.815), (-.050, -.507, -.816), (.083, -.507, -.816)]


def hand_gear(variant, paint):
    # Open face points outward. The axis of the handle remains the socket origin.
    for obj in bpy.context.scene.objects:
        obj.location.y -= .110
    if variant == "guard":
        cord("Rear leather grip", [(-.112, -.098, -.012), (-.086, -.014, -.012),
             (0, 0, 0), (.086, -.014, .012), (.112, -.098, .012)], paint["rope"], .020)
    else:
        cord("Two-hand cross grip", [(-.267, -.082, 0), (-.230, .009, 0),
             (-.012, .007, 0), (.211, .009, 0), (.254, -.082, 0)], paint["rope"], .027)
    merge_meshes("Carved trough")
    combined = bpy.context.object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for vertex in combined.data.vertices:
        x, y, z = vertex.co
        vertex.co = (-z * (1.42 if variant == "guard" else 1.0), y, x if variant == "guard" else x + .12)
    return [(-.075, -.131, .181), (-.020, -.132, .181), (.055, -.134, .181)]


def markers(positions):
    for name, position in zip(("StampAnchor", "ScarAnchor", "FastenerAnchor"), positions):
        obj = bpy.data.objects.new(name, None)
        obj.location = position
        bpy.context.collection.objects.link(obj)


def main():
    for variant in ("trinket", "guard", "two_handed"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        paint = {
            "wood": texture_material("Weathered oak sides", (.40, .260, .128), "wood"),
            "basin": texture_material("Worn oak basin", (.27, .170, .079), "wood"),
            "rim": texture_material("Polished split lip", (.51, .340, .182), "wood"),
            "rope": texture_material("Waxed cord", (.49, .333, .193), "leather"),
            "iron": texture_material("Patinated repair iron", (.29, .331, .328), "metal"),
            "bronze": texture_material("Copper pin", (.51, .327, .139), "metal"),
        }
        carved_trough(paint)
        if variant == "trinket":
            positions = pendant(paint)
            merge_meshes("Carved trough pendant")
        else:
            positions = hand_gear(variant, paint)
        markers(positions)
        bpy.ops.export_scene.gltf(filepath=str(OUTPUT / f"trough_{variant}.glb"), export_format="GLB",
                                  export_apply=True, export_animations=False,
                                  export_image_format="JPEG", export_jpeg_quality=87)


if __name__ == "__main__":
    main()
