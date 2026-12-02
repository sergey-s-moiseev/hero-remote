"""Build grip-centred models for the household equipment found on early adventures."""
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

OUTPUT = Path(__file__).resolve().parents[1] / "godot/assets/gear"


def finish(name, paint, bevel=0):
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(paint)
    for face in obj.data.polygons:
        face.use_smooth = True
    if bevel:
        rounded = obj.modifiers.new("Rounded edges", "BEVEL")
        rounded.width, rounded.segments = bevel, 2
        obj.modifiers.new("Corner normals", "WEIGHTED_NORMAL")
    return obj


def bar(name, a, b, r1, r2, paint, sides=12):
    start, end = Vector(a), Vector(b)
    axis = end - start
    bpy.ops.mesh.primitive_cone_add(vertices=sides, radius1=r1, radius2=r2,
                                    depth=axis.length, location=(start + end) / 2)
    obj = finish(name, paint, min(r1, r2) * .17)
    obj.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
    return obj


def box(name, at, size, paint, bevel):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at)
    bpy.context.object.dimensions = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(name, paint, bevel)


def turn(name, at, radii, paint, forward=False, sides=32):
    verts = [(radius * cos(i * tau / sides), radius * sin(i * tau / sides), height)
             for height, radius in radii for i in range(sides)]
    faces = [
        (row * sides + i, row * sides + (i + 1) % sides,
         (row + 1) * sides + (i + 1) % sides, (row + 1) * sides + i)
        for row in range(len(radii) - 1) for i in range(sides)
    ]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    part = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(part)
    bpy.context.view_layer.objects.active = part
    finish(name, paint)
    part.location = at
    if forward:
        part.rotation_euler.x = pi / 2
    return part


def loop(name, points, width, paint):
    for a, b in zip(points, points[1:]):
        bar(name, a, b, width, width * .98, paint, sides=10)


def frying_pan(p):
    bar("Oak grip", (0, 0, -.12), (0, 0, .13), .032, .023, p["oak"])
    bar("Handle ferrule", (0, -.011, .09), (0, -.024, .19), .026, .023, p["iron"])
    turn("Cast iron bowl", (0, -.036, .36), [(0, .001), (0, .13), (.034, .163),
         (.061, .174), (.064, .168), (.052, .155), (.016, .122), (.016, .001)], p["iron"], True)
    turn("Hammered rim", (0, -.036, .36), [(.057, .169), (.065, .174), (.070, .169),
         (.069, .161), (.06, .161), (.057, .169)], p["rim"], True)


def ladle(p):
    bar("Ash handle", (0, 0, -.088), (0, 0, .21), .021, .014, p["oak"])
    bar("Bent shank", (0, 0, .18), (0, -.04, .283), .014, .010, p["rim"])
    turn("Ladle cup", (0, -.043, .345), [(0, .001), (.002, .022), (.019, .045),
         (.040, .063), (.045, .061), (.040, .054), (.023, .037), (.013, .001)], p["iron"], True)
    turn("Cup rim", (0, -.043, .345), [(.038, .059), (.044, .064),
         (.048, .061), (.046, .056), (.04, .054)], p["rim"], True)


def kettle(p):
    turn("Hammered kettle", (0, -.058, 0), [(-.08, .001), (-.08, .087), (-.064, .102),
         (.023, .112), (.070, .099), (.105, .065), (.109, .001)], p["iron"])
    turn("Rolled copper lip", (0, -.058, 0), [(.079, .096), (.085, .097), (.089, .09)], p["copper"])
    turn("Kettle cap", (0, -.058, 0), [(.094, .068), (.118, .064), (.13, .035), (.133, .001)], p["rim"])
    bar("Lid knob", (0, -.058, .126), (0, -.058, .152), .021, .019, p["oak"])
    spout = turn("Pouring spout", (-.074, -.058, .001), [(0, .032), (.09, .024), (.122, .017),
                 (.123, .012), (.104, .012), (.062, .017)], p["iron"])
    spout.rotation_euler = Vector((-.69, -.12, .72)).to_track_quat("Z", "Y").to_euler()
    loop("Swing handle", [(.101 * cos(i * pi / 20), -.046, .04 + .168 * sin(i * pi / 20))
                         for i in range(21)], .012, p["rim"])


def broom(p):
    bar("Crooked ash shaft", (0, 0, -.37), (0, 0, .50), .021, .018, p["oak"])
    for strand in range(27):
        t = strand * tau / 27
        width = .112 + (strand % 5) * .013
        bar("Broom straw", (.026 * cos(t), .029 * sin(t), .42),
            (width * cos(t), .058 * sin(t), .69 + (strand % 7) * .024),
            .014, .008, p[["straw", "oak", "copper"][strand % 3]], sides=7)
    turn("Twine wraps", (0, 0, 0), [(.49, .057), (.497, .060), (.512, .059),
         (.517, .053), (.522, .057), (.531, .061), (.546, .059)], p["straw"], sides=16)


def barrel_lid(p):
    for plank in range(7):
        x = (plank - 3) * .071
        half = (.258 ** 2 - (abs(x) + .035) ** 2) ** .5
        box("Split oak plank", (x, -.074, 0), (.069, .040, half * 2),
            p["oak" if plank % 3 else "dark_oak"], .009)
    turn("Hoop edge", (0, -.071, 0), [(-.028, .230), (-.024, .254), (.016, .265),
         (.030, .255), (.032, .235), (.019, .231), (-.028, .230)], p["iron"], True)
    for angle in range(8):
        t = angle * tau / 8
        x, z = .236 * cos(t), .236 * sin(t)
        bar("Hand-forged rivet", (x, -.096, z), (x, -.111, z), .010, .008, p["copper"], sides=8)
    for z in (-.09, .09):
        box("Rim brace", (0, -.099, z), (.432, .021, .034), p["rim"], .007)
    loop("Leather grip", [(-.082, -.056, 0), (-.062, 0, 0), (.062, 0, 0), (.082, -.056, 0)], .011, p["dark_oak"])


def mug(p):
    turn("Open oak tankard", (0, -.046, .015), [(-.079, .001), (-.079, .068), (-.065, .076),
         (.066, .062), (.077, .063), (.078, .054), (.068, .049),
         (-.063, .058), (-.064, .001)], p["oak"], sides=16)
    for height, radius in ((-.064, .077), (.056, .066)):
        turn("Iron cooper band", (0, -.046, .015), [(height, radius),
             (height + .015, radius), (height + .019, radius - .002)], p["iron"], sides=16)
    loop("Bent wooden handle", [(.056 + .05 * sin(i * pi / 16), -.043, .016 + .069 * cos(i * pi / 16))
                               for i in range(17)], .013, p["dark_oak"])


def fang(p):
    rings = [(0, .08, .053, .038), (0, .035, .057, .041), (.01, -.025, .051, .035),
             (.028, -.085, .041, .027), (.052, -.138, .027, .019),
             (.083, -.183, .012, .009), (.113, -.205, .001, .001)]
    sides = 16
    vertices = [(x + rx * cos(i * tau / sides), ry * sin(i * tau / sides), z)
                for x, z, rx, ry in rings for i in range(sides)]
    faces = [(row * sides + i, (row + 1) * sides + i,
              (row + 1) * sides + (i + 1) % sides, row * sides + (i + 1) % sides)
             for row in range(len(rings) - 1) for i in range(sides)]
    faces += [tuple(range(sides)), tuple(reversed(range(len(vertices) - sides, len(vertices))))]
    mesh = bpy.data.meshes.new("Curved fang")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    tooth = bpy.data.objects.new("Curved fang", mesh)
    bpy.context.collection.objects.link(tooth)
    bpy.context.view_layer.objects.active = tooth
    finish("Curved fang", p["bone"])
    turn("Copper binding", (0, 0, 0), [(.041, .057), (.052, .061), (.074, .059), (.082, .054)],
         p["copper"], sides=16).scale.y = .76
    bpy.ops.mesh.primitive_torus_add(major_segments=20, minor_segments=8, major_radius=.026, minor_radius=.006,
                                     location=(0, 0, .104), rotation=(pi / 2, 0, 0))
    finish("Copper eyelet", p["copper"])


def rabbit_foot(p):
    def rounded_fur(name, at, size, material):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, location=at)
        patch = finish(name, material)
        patch.scale = size
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        return patch

    foot = rounded_fur("Tapered rabbit foot", (0, 0, -.055), (.066, .046, .112), p["fur"])
    foot.rotation_euler.y = -.09
    rounded_fur("Soft pale sole", (0, -.028, -.10), (.052, .023, .072), p["fur_light"])
    for number, x in enumerate((-.047, -.017, .018, .046)):
        z = -.15 - .018 * (number in (1, 2))
        rounded_fur("Small rounded toe", (x, -.014, z), (.023, .031, .044), p["fur_light"])
        rounded_fur("Velvet toe pad", (x, -.039, z-.004), (.013, .009, .019), p["pad"])
    rounded_fur("Velvet heel pad", (0, -.049, -.094), (.033, .009, .039), p["pad"])
    turn("Copper clasp", (0, 0, 0), [(.033,.042), (.04,.048), (.068,.045), (.075,.038)],
         p["copper"], sides=16).scale.y = .85
    bpy.ops.mesh.primitive_torus_add(major_segments=20, minor_segments=8, major_radius=.025, minor_radius=.006,
                                     location=(0, 0, .093), rotation=(pi / 2, 0, 0))
    finish("Copper eyelet", p["copper"])


def accordion(p):
    for x in (0.0, .284):
        box("Lacquered wooden end", (x, -.058, 0), (.093, .111, .236), p["dark_oak"], .012)
        box("Inset copper grille", (x, -.116, 0), (.069, .013, .192), p["copper"], .008)
        for z in (-.096, .096):
            box("Corner cap", (x, -.100, z), (.090, .032, .029), p["rim"], .008)
    box("Bellows core", (.142, -.057, 0), (.200, .097, .182), p["iron"], .008)
    for fold in range(8):
        box("Pleated red cloth", (.055 + .025 * fold, -.057, 0),
            (.012, .112, .199), p["bellows"], .004)
    for x, rows in ((0.0, 6), (.284, 4)):
        for row in range(rows):
            for column in (-1, 1):
                z = (row - (rows - 1) / 2) * .026 + column * .004
                bar("Ivory button", (x + .015 * column, -.122, z),
                    (x + .015 * column, -.134, z), .009, .008, p["bone"], sides=8)
    loop("Leather hand strap", [(0, -.020, -.081), (0, .020, -.057),
                                (0, .020, .057), (0, -.020, .081)], .013, p["dark_oak"])


def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from build_field_equipment import merge_meshes, set_lathe_uv, set_turn_uv, texture_material

    selected = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for build in (frying_pan, ladle, kettle, broom, barrel_lid, mug, fang, rabbit_foot, accordion):
        if selected and build.__name__ not in selected:
            continue
        bpy.ops.wm.read_factory_settings(use_empty=True)
        paints = {
            "iron": texture_material("Hammered skillet", (.24, .287, .301), "metal"),
            "rim": texture_material("Polished skillet edges", (.41, .451, .460), "metal"),
            "oak": texture_material("Oiled kitchen oak", (.49, .288, .121), "wood"),
            "dark_oak": texture_material("Burnt kitchen oak", (.31, .178, .083), "wood"),
            "copper": texture_material("Worn kitchen copper", (.56, .305, .138), "metal"),
            "straw": texture_material("Straw and binding", (.53, .381, .177), "cloth"),
        }
        if build in (fang, accordion):
            paints["bone"] = texture_material("Worn ivory", (.74, .60, .42), "wood")
        elif build is rabbit_foot:
            paints["fur"] = texture_material("Rabbit guard hair", (.52, .37, .21), "cloth")
            paints["fur_light"] = texture_material("Pale undersole fur", (.73, .60, .41), "cloth")
            paints["pad"] = texture_material("Dark velvet paw pads", (.37, .247, .174), "cloth")
        if build is accordion:
            paints["bellows"] = texture_material("Red accordion bellows", (.48, .121, .089), "cloth")
        build(paints)
        for part in bpy.context.scene.objects:
            if part.data.uv_layers:
                continue
            xs = [vertex.co.x for vertex in part.data.vertices]
            heights = [vertex.co.z for vertex in part.data.vertices]
            if abs(part.rotation_euler.x) > 1.3:
                set_turn_uv(part, max(xs) - min(xs), max(heights) - min(heights))
            else:
                set_lathe_uv(part, min(heights), max(heights))
        merge_meshes(build.__name__)
        bpy.ops.export_scene.gltf(filepath=str(OUTPUT / f"{build.__name__}.glb"),
                                 export_format="GLB", export_apply=True, export_animations=False,
                                 export_image_format="JPEG", export_jpeg_quality=86)


if __name__ == "__main__":
    main()
