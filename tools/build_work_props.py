"""Bake textured work and service props for the Godot animation sockets."""

from math import cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_village_props import MATERIALS, PALETTE, box, export, mesh as create_mesh, name_and_finish, timber

OUTPUT = Path(__file__).resolve().parents[1] / "godot/assets/work"
SHADES = {
    "leather_work": ((.39, .21, .13), (2, 1, 1)),
    "steel_work": ((.33, .40, .41), (2.8, .65, 1)),
    "steel_edge": ((.66, .69, .67), (2.8, .65, 1)),
    "fiber_work": ((.64, .47, .27), (3, .4, 1)),
    "linen_work": ((.68, .66, .53), (4, 4, 1)),
    "cloth_work": ((.40, .52, .49), (4, 4, 1)),
    "page_work": ((.73, .65, .49), (1.1, 1.6, 1)),
    "tea_work": ((.37, .22, .094), (1, 1, 1)),
    "brass_work": ((.63, .44, .23), (1.9, .7, 1)),
    "hair_work": ((.76, .69, .61), (2.7, .29, 1)),
}
PALETTE.update(SHADES)
MATERIALS.update({name: tint for name, (tint, _) in SHADES.items()})


def cylinder(name, start, end, bottom, top, shade, *, sides=12):
    first, last = Vector(start), Vector(end)
    axis = last - first
    bpy.ops.mesh.primitive_cone_add(vertices=sides, radius1=bottom, radius2=top, depth=axis.length,
                                  location=(first + last) / 2)
    model = bpy.context.object
    model.rotation_mode = "QUATERNION"
    model.rotation_quaternion = axis.to_track_quat("Z", "Y")
    return name_and_finish(model, name, shade, None)


def mesh(name, vertices, faces, shade):
    model = create_mesh(name, vertices, faces, shade)
    uv = model.data.uv_layers.active or model.data.uv_layers.new()
    limits = [(min(point[axis] for point in vertices), max(point[axis] for point in vertices))
              for axis in range(3)]
    for polygon in model.data.polygons:
        depth = max(range(3), key=lambda axis: abs(polygon.normal[axis]))
        axes = [axis for axis in range(3) if axis != depth]
        for loop in polygon.loop_indices:
            point = vertices[model.data.loops[loop].vertex_index]
            uv.data[loop].uv = [(point[axis] - limits[axis][0]) / max(.0001, limits[axis][1] - limits[axis][0])
                                for axis in axes]
    return model


def shovel():
    cylinder("Worn ash shaft", (0, 0, -.15), (0, 0, .73), .026, .022, "oak")
    cylinder("Riveted ferrule", (0, 0, .56), (0, 0, .74), .036, .030, "iron")
    outline = [(-.068, .64), (.068, .64), (.12, .73), (.102, .86),
               (.060, .91), (0, .925), (-.060, .91), (-.102, .86), (-.12, .73)]
    vertices = [(x, -.016 - .20 * abs(x), z) for x, z in outline]
    vertices.append((0, -.012, .80))
    mesh("Forged concave spade", vertices, [(i, (i + 1) % len(outline), len(outline))
                                          for i in range(len(outline))], "steel_work")
    outline_back = [(x, .008 - .20 * abs(x), z) for x, z in outline]
    mesh("Spade edge and back", [*vertices[:-1], *outline_back],
         [tuple(range(len(outline), 2 * len(outline))), *[(i, i + len(outline),
            (i + 1) % len(outline) + len(outline), (i + 1) % len(outline)) for i in range(len(outline))]],
         "steel_edge")


def chisel():
    cylinder("Faceted hornbeam handle", (0, 0, -.087), (0, 0, .076), .034, .027, "oak")
    cylinder("Compression ring", (0, 0, .046), (0, 0, .080), .033, .030, "iron")
    vertices = [(x, depth, height) for height, half, thickness in ((.078, .014, .012), (.245, .021, .004))
                for x, depth in ((-half, -thickness), (half, -thickness), (half, thickness), (-half, thickness))]
    mesh("Tapered chisel blade", vertices, [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
                                          (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], "steel_work")


def flag_pole():
    cylinder("Worked signal staff", (0, 0, -.125), (0, 0, .606), .016, .013, "oak")
    cylinder("Brass cap", (0, 0, .601), (0, 0, .626), .022, .016, "brass_work")
    for height in (.343, .556):
        cylinder("Cloth tie", (0, 0, height), (0, 0, height + .019), .022, .021, "fiber_work")


def cloth_patch(name, width, length, base, height, shade, amplitude):
    columns, rows = 10, 6
    vertices = [(width * u, height + amplitude * sin(3.8 * u + 1.3 * v) * u, base + length * v)
                for j in range(rows + 1) for i in range(columns + 1)
                for u, v in [(i / columns, j / rows)]]
    faces = [(k, k + 1, k + columns + 2, k + columns + 1)
             for j in range(rows) for i in range(columns) for k in [j * (columns + 1) + i]]
    model = mesh(name, vertices, faces, shade)
    uv = model.data.uv_layers.active or model.data.uv_layers.new()
    for loop in model.data.loops:
        point = vertices[loop.vertex_index]
        uv.data[loop.index].uv = (point[0] / width, (point[2] - base) / length)
    return model


def flag_cloth():
    cloth_patch("Woven pennant", .335, .23, .335, 0, "cloth_work", .050)


def rope():
    for strand in range(3):
        points = [(.0073 * cos(angle), .0073 * sin(angle), -.5 + i / 28)
                  for i in range(29) for angle in [tau * (strand / 3 + 4 * i / 28)]]
        for start, end in zip(points, points[1:]):
            cylinder("Twisted flax", start, end, .009, .009, "fiber_work" if strand != 1 else "oak")


def mooring_pole():
    cylinder("Salt soaked oak bollard", (0, 0, 0), (.016, -.01, .61), .079, .061, "dark_wood")
    cylinder("Rounded end grain", (.014, -.01, .60), (.013, -.01, .635), .072, .055, "maple")
    for height in (.18, .50):
        cylinder("Rope whipping", (0, 0, height), (0, 0, height + .032), .082, .081, "fiber_work")


def ledger():
    for height in (.014, .070):
        box("Stitched leather book cover", (0, 0, height), (.31, .215, .023), "leather_work", bevel=.009)
    for index in range(7):
        box("Uneven rag paper gathering", (.008, -.003, .024 + index * .006),
            (.289 - (index % 3) * .004, .19, .006), "page_work" if index % 3 else "linen_work", bevel=.001)
    cylinder("Rounded binding", (-.141, -.102, .040), (-.141, .102, .040), .030, .030, "leather_work")
    for x in (-.12, .12):
        box("Cover corner plate", (x, -.073, .083), (.031, .025, .007), "brass_work", bevel=.003)


def quill():
    shaft = [(-.009, .0, -.061), (0, 0, .046), (.012, 0, .103), (.046, .003, .201)]
    for left, right in zip(shaft, shaft[1:]):
        cylinder("Cut quill shaft", left, right, .004, .002, "page_work")
    mesh("Curved goose vane", [(0, 0, .064), (-.015, .001, .124), (.009, .001, .181), shaft[-1],
                               (.048, .001, .162), (.039, .001, .100), (.020, 0, .081)],
         [(0, 1, 2, 3, 4, 5, 6)], "linen_work")


def lectern():
    for side in (-1, 1):
        timber("Splayed carved stand", (side * .175, .130, .027), (side * .075, .045, .885),
               (.075, .089), "oak")
    box("Recessed oak footing", (0, .02, .035), (.39, .35, .07), "dark_wood", bevel=.020)
    board = box("Sloped vellum desk", (0, -.012, .93), (.49, .32, .057), "maple", bevel=.017)
    board.rotation_euler.x = .20
    box("Ledger lip", (0, -.168, .915), (.47, .028, .044), "dark_wood", bevel=.009)


def mug():
    count = 18
    rings = [(0, .064), (.029, .072), (.117, .079), (.149, .071), (.145, .061), (.068, .055)]
    vertices = [(r * cos(angle), r * sin(angle), z) for z, r in rings for i in range(count)
                for angle in [i * tau / count]]
    faces = [(a + i, a + (i + 1) % count, a + count + (i + 1) % count, a + count + i)
             for a in range(0, count * (len(rings) - 1), count) for i in range(count)]
    mesh("Hollow oak tankard with turned lip", vertices, faces, "oak")
    for height, radius in ((.026, .073), (.118, .080)):
        cylinder("Dark metal band", (0, 0, height), (0, 0, height + .014), radius, radius, "iron")
    cylinder("Tea surface", (0, 0, .113), (0, 0, .114), .058, .058, "tea_work")
    grip = [(-.062, 0, .125), (-.101, 0, .125), (-.122, -.003, .100), (-.113, -.003, .057),
            (-.087, 0, .043), (-.061, 0, .051)]
    for left, right in zip(grip, grip[1:]):
        cylinder("Hand-shaped tankard handle", left, right, .014, .013, "dark_wood")


def cloth():
    body = cloth_patch("Folded linen cloth", .17, .115, -.057, -.022, "cloth_work", .035)
    body.location.x = -.085
    box("Pale stitched hem", (.074, -.014, -.009), (.020, .028, .113), "linen_work", bevel=.009)


def broom():
    cylinder("Broom handle", (0, 0, -.72), (.014, .01, .390), .021, .018, "oak")
    for i in range(9):
        x = (i - 4) * .025
        cylinder("Fanned reed bundle", (.023 * (i % 3 - 1), .013 * (i % 2), -.644),
                 (x, -.023 + .017 * (i % 3), -.842 + .011 * (i % 4)), .022, .012, "fiber_work")
    box("Wrapped binding", (0, 0, -.678), (.195, .077, .047), "dark_wood", bevel=.015)


def bandage():
    cylinder("Wound linen roll", (-.052, 0, 0), (.052, 0, 0), .053, .052, "linen_work")
    cylinder("Coiled inner edge", (.044, 0, 0), (.055, 0, 0), .024, .022, "page_work")
    fabric = cloth_patch("Loose length of bandage", .091, .13, -.144, -.029, "linen_work", .025)
    fabric.location.x = -.045


def training_weapon():
    cylinder("Wrapped wooden grip", (0, 0, -.09), (0, 0, .096), .026, .023, "leather_work")
    box("Blunted wooden crossguard", (0, 0, .087), (.19, .050, .044), "dark_wood", bevel=.015)
    vertices = [(x, y, z) for z, width, depth in ((.105, .041, .024), (.49, .034, .020), (.565, .014, .012))
                for x, y in ((-width, -depth), (width, -depth), (width, depth), (-width, depth))]
    mesh("Tapered practice blade", vertices, [(i + j, i + (j + 1) % 4, i + 4 + (j + 1) % 4, i + 4 + j)
                                              for i in (0, 4) for j in range(4)] + [(8, 9, 10, 11)], "maple")


def tray():
    cylinder("Turned wooden serving tray", (0, 0, -.020), (0, 0, .022), .226, .238, "oak")
    for index in range(28):
        a, b = index * tau / 28, (index + 1) * tau / 28
        cylinder("Raised maple rim", (.226 * cos(a), .226 * sin(a), .031),
                 (.226 * cos(b), .226 * sin(b), .031), .013, .013, "maple")
    for sign in (-1, 1):
        box("Tray side handle", (sign * .226, 0, .009), (.081, .101, .026), "dark_wood", bevel=.016)


def apron():
    cloth = cloth_patch("Hanging service apron", .273, .34, -.17, 0, "linen_work", .024)
    cloth.location.x = -.1365
    box("Cross seam", (0, -.015, .144), (.259, .019, .022), "page_work", bevel=.003)
    box("Cuffed pocket", (.061, -.029, -.04), (.103, .020, .089), "linen_work", bevel=.010)


def breastplate():
    count = 16
    rings = [(-.48, .20), (-.33, .38), (-.06, .48), (.23, .47), (.42, .30), (.49, .18)]
    vertices = [(radius * cos(angle), radius * sin(angle), height)
                for height, radius in rings for i in range(count) for angle in [i * tau / count]]
    faces = [(start + i, start + (i + 1) % count, start + count + (i + 1) % count, start + count + i)
             for start in range(0, count * (len(rings) - 1), count) for i in range(count)]
    mesh("Formed breastplate shell", vertices, faces + [tuple(range(count - 1, -1, -1)),
         tuple(range(len(vertices) - count, len(vertices)))], "steel_work")
    for z, r in ((-.33, .39), (.42, .30)):
        cylinder("Riveted rolled border", (0, 0, z), (0, 0, z + .04), r, r, "steel_edge")
    for radius, z in ((.29, .31), (.36, -.17)):
        for i in range(5):
            angle = -.35 - i * .55
            tip = (radius * cos(angle), radius * sin(angle), z)
            cylinder("Hammered rivet", (tip[0] * .96, tip[1] * .96, z), tip, .023, .024, "brass_work")


def robe_panel():
    count = 16
    vertices = [((radius + .010 * sin(i * 3 * tau / count)) * cos(angle),
                 (radius + .010 * sin(i * 3 * tau / count)) * sin(angle), height)
                for height, radius in ((-.18, .142), (-.09, .138), (.088, .130), (.18, .126))
                for i in range(count) for angle in [i * tau / count]]
    faces = [(start + i, start + (i + 1) % count, start + count + (i + 1) % count, start + count + i)
             for start in range(0, count * 3, count) for i in range(count)]
    mesh("Folded skirting fabric", vertices, faces, "linen_work")
    for i in range(count):
        a, b = i * tau / count, (i + 1) * tau / count
        cylinder("Hem binding", (.142 * cos(a), .142 * sin(a), -.179), (.142 * cos(b), .142 * sin(b), -.179),
                 .008, .008, "page_work")


def hair_lock():
    count = 12
    segments = ((-.50, .035), (-.39, .27), (-.22, .43), (.06, .49), (.28, .38), (.44, .23), (.50, .025))
    vertices = [(radius * (1.0 + .09 * cos(3 * angle + z * 2.0)) * cos(angle) - .05 * sin(z * 5),
                 radius * (1.0 + .11 * cos(angle + z * 3.0)) * sin(angle), z)
                for z, radius in segments for i in range(count) for angle in [i * tau / count]]
    faces = [(start + i, start + (i + 1) % count, start + count + (i + 1) % count, start + count + i)
             for start in range(0, count * (len(segments) - 1), count) for i in range(count)]
    mesh("Carved and tapered hair lock", vertices, faces + [tuple(range(count - 1, -1, -1)),
         tuple(range(len(vertices) - count, len(vertices)))], "hair_work")


def sample_pedestal():
    cylinder("Bevelled oak display base", (0, 0, -.16), (0, 0, -.034), .83, .876, "dark_wood", sides=36)
    cylinder("Worn brass inset", (0, 0, -.069), (0, 0, -.041), .884, .884, "brass_work", sides=36)
    cylinder("Oak presentation top", (0, 0, -.044), (0, 0, -.006), .857, .825, "oak", sides=36)
    for i in range(12):
        angle = i * tau / 12
        x, y = .781 * cos(angle), .781 * sin(angle)
        cylinder("Peg set into side of plinth", (x, y, -.007), (x, y, -.002), .014, .012, "brass_work", sides=8)


def coin():
    cylinder("Hammered brass blank", (0, 0, -.011), (0, 0, .011), .082, .086, "brass_work", sides=24)
    for sign in (-1, 1):
        cylinder("Indented field", (0, 0, sign * .010), (0, 0, sign * .013), .071, .071, "oak", sides=24)
        vertices = [(0, 0, sign * .016)]
        for i in range(12):
            angle = i * tau / 12
            length = .056 if i % 2 == 0 else .023
            vertices.append((length * cos(angle), length * sin(angle), sign * .015))
        faces = [(0, 1 + i, 1 + (i + 1) % 12) for i in range(12)]
        mesh("Embossed mint flower", vertices, faces if sign > 0 else [face[::-1] for face in faces], "brass_work")


def tossed_stone():
    outline = [(-.082, -.009), (-.065, -.053), (.008, -.062), (.071, -.042), (.080, .018),
               (.031, .061), (-.025, .064), (-.079, .036)]
    vertices = [(x, y, -.032 + i % 4 * .004) for i, (x, y) in enumerate(outline)]
    vertices.extend((x * .85, y * .86, .020 + i % 3 * .006) for i, (x, y) in enumerate(outline))
    vertices.append((-.014, .007, .044))
    sides = [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)]
    faces = [*sides, *(tuple((8 + i, 8 + (i + 1) % 8, 16)) for i in range(8)), tuple(range(7, -1, -1))]
    mesh("River-polished chipped stone", vertices, faces, "stone")


def shield_grip():
    cylinder("Leather-wrapped handle", (-.065, 0, 0), (.065, 0, 0), .019, .019, "leather_work")
    for x in (-.060, -.040, -.021, 0, .021, .040, .060):
        cylinder("Rib of wound hide", (x - .002, 0, 0), (x + .002, 0, 0), .021, .021, "dark_wood", sides=10)
    for x in (-.066, .066):
        cylinder("Pressed bronze end collar", (x - .004, 0, 0), (x + .004, 0, 0), .022, .022, "brass_work")
        box("Bent leather grip extension", (x, -.045, 0), (.035, .093, .033), "leather_work", bevel=.009)
        box("Grip mounting shoe", (x, -.089, 0), (.050, .027, .067), "dark_wood", bevel=.011)


MODELS = {
    "shovel": shovel, "chisel": chisel, "flag-pole": flag_pole, "flag-cloth": flag_cloth, "rope": rope,
    "mooring-pole": mooring_pole, "ledger": ledger, "quill": quill, "lectern": lectern, "mug": mug,
    "cloth": cloth, "broom": broom, "bandage": bandage, "training-weapon": training_weapon,
    "tray": tray, "apron": apron, "fallback-breastplate": breastplate, "fallback-robe-panel": robe_panel,
    "fallback-hair-lock": hair_lock,
    "creator-pedestal": sample_pedestal, "coin": coin, "tossed-stone": tossed_stone, "shield-grip": shield_grip,
}

if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else MODELS
    for name in names:
        export(name, MODELS[name], OUTPUT, normalize=False)
