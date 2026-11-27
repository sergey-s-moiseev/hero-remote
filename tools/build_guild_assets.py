"""blender --background --python-exit-code 2 --python tools/build_guild_assets.py"""
from math import cos, pi, sin, tau
from pathlib import Path
import sys
from random import Random

import bpy
from collections import defaultdict

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_world_characters import MATERIALS, box, clear, cylinder, ellipsoid, finish, name_and_finish

MATERIALS.update({
    "mortar": (.29, .25, .21), "stone": (.40, .35, .29), "sandstone": (.52, .43, .32),
    "roof_teal": (.09, .26, .27), "roof_light": (.12, .34, .34), "roof_dark": (.06, .20, .22),
    "guild_rug": (.32, .092, .075), "guild_gold": (.71, .42, .14), "paper": (.81, .70, .47),
    "shale": (.28, .29, .263), "granite": (.42, .403, .356), "snow": (.75, .74, .64),
})


def finish_model(name):
    groups = defaultdict(list)
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            groups[obj.data.materials[0].name].append(obj)
    for group in groups.values():
        if len(group) < 2:
            continue
        bpy.ops.object.select_all(action="DESELECT")
        for obj in group:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = group[0]
        bpy.ops.object.join()
    finish(name)


def mesh(name, vertices, faces, shade, *, flat=False):
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    name_and_finish(obj, name, shade, None)
    if flat:
        for face in data.polygons:
            face.use_smooth = False
    return obj


def masonry(name, start, end, inner, outer, bottom, top, shade):
    vertices = [(r*cos(a), r*sin(a), z) for z in (bottom, top) for r in (inner, outer) for a in (start, end)]
    mesh(name, vertices, [(1,3,2,0), (4,6,7,5), (0,2,6,4), (3,1,5,7), (2,3,7,6), (1,0,4,5)], shade, flat=True)


def gate():
    for side in (-1, 1):
        box("Gate post", (-9.98, side*1.25, 1.32), (.65, .49, 2.64), "sandstone")
        for step in range(5):
            angle = (step + .5) * pi / 10
            wedge = box("Voussoir", (-9.98, side*1.25*cos(angle), 2.48 + 1.15*sin(angle)),
                        (.67, .36, .34), "stone" if step % 2 else "sandstone", bevel=.043)
            wedge.rotation_euler.x = side * angle
    for side in (-1, 1):
        box("Sign mounting beam", (-10.65, side*.875, 3.67), (1.06, .13, .12), "dark_wood")
    box("Guild nameplate", (-11.06, 0, 3.77), (.16, 2.18, .37), "dark_wood", bevel=.06)
    cylinder("Guild medallion", (-11.19, 0, 3.77), (-11.13, 0, 3.77), .22, .22, "guild_gold")
    cylinder("Entrance step", (-10.15, 0, -.031), (-10.15, 0, .015), 1.23, 1.23, "stone")


def hull():
    clear()
    cylinder("Round flagged floor", (0, 0, -.12), (0, 0, -.018), 10.42, 10.42, "mortar")
    for row in range(3):
        for index in range(40):
            angle = (index + .5 * (row % 2)) * tau / 40
            if abs(angle - pi) < .18 or (row > 0 and 3.2 < angle < 6.20):
                continue
            masonry("Stone wall voussoir", angle-.076, angle+.076, 9.97, 10.57,
                    row*.69, (row+1)*.69-.026, ("stone", "sandstone", "stone", "mortar")[(index+row)%4])
    for index in range(48):
        angle = index * tau / 48
        masonry("Inlaid floor border", angle-.061, angle+.061, 9.46, 9.80, -.022, -.003, "sandstone")
        masonry("Circle around the guild seal", angle-.066, angle+.066, 2.14, 2.23, -.022, -.010, "guild_gold")
    for index in range(8):
        angle = index * tau / 8
        size = 1.84 if index % 2 == 0 else 1.34
        radial = [(size*cos(angle), size*sin(angle), -.009)]
        radial += [(.64*cos(angle+a), .64*sin(angle+a), -.009) for a in (.33, pi, -.33)]
        mesh("Inlaid compass rose", radial, [(0,1,2), (0,2,3)], "guild_gold" if index % 2 == 0 else "sandstone")
    for x, y in ((-5, 4.7), (0, 7.0), (5, 4.7), (0, -5.8)):
        cylinder("Pillar base", (x, y, 0), (x, y, .17), .39, .34, "sandstone")
        cylinder("Guild pillar", (x, y, .15), (x, y, 2.59), .26, .22, "dark_wood")
        cylinder("Pillar capital", (x, y, 2.56), (x, y, 2.76), .27, .33, "guild_gold")
    gate()
    finish_model("guild_shell")


def roof():
    clear()
    for row, (low, high, z0, z1) in enumerate(((10.92, 8.92, 3.15, 4.15), (8.95, 6.54, 4.13, 5.03),
                                             (6.58, 4.29, 5.01, 5.71), (4.33, 1.42, 5.69, 6.31))):
        for index in range(28):
            angle = (index + .5*(row % 2)) * tau / 28
            angles = (angle-.1122, angle+.1122)
            vertices = [(r*cos(a), r*sin(a), z) for r, z in ((low, z0), (high, z1)) for a in angles]
            mesh("Roof shingle", vertices, [(0,1,3,2)], ("roof_teal", "roof_light", "roof_dark")[(index+row)%3], flat=True)
    cylinder("Cupola", (0, 0, 6.22), (0, 0, 7.06), 1.45, 1.1, "dark_wood")
    ellipsoid("Cupola cap", (0, 0, 7.06), (1.40, 1.40, .75), "roof_teal")
    cylinder("Finial", (0, 0, 7.65), (0, 0, 8.22), .074, .025, "guild_gold")
    ellipsoid("Finial knob", (0, 0, 8.08), (.14, .14, .17), "guild_gold")
    for index in range(40):
        angle = index * tau / 40
        if abs(angle - pi) < .19:
            continue
        masonry("Upper facade", angle-.079, angle+.079, 10.01, 10.55, .68 if sin(angle)<-.07 else 2.03,
                3.14, "stone" if index % 3 else "sandstone")
    finish_model("guild_roof")


def rug(fabric, width, depth):
    box("Woven floor rug", (0, 0, .009), (width, depth, .018), fabric, bevel=.008)
    for side in (-1, 1):
        box("Woven gold stripe", (0, side*(depth/2-.14), .019), (width-.11, .058, .012), "guild_gold", bevel=.006)
        box("Woven gold stripe", (side*(width/2-.13), 0, .019), (.055, depth-.11, .012), "guild_gold", bevel=.006)


def table(x, y, width):
    box("Bevelled tabletop", (x, y, .94), (width, .65, .135), "maple", bevel=.052)
    box("Table apron", (x, y, .825), (width-.11, .49, .16), "dark_wood")
    for side in (-1, 1):
        for depth in (-.21, .21):
            box("Table leg", (x + side*(width*.5-.14), y+depth, .399), (.13, .125, .8), "dark_wood")


def papers(x, y):
    for i in range(3):
        note = box("Scattered parchment", (x, y + i*.018, 1.014 + i*.013), (.26, .33, .017), "paper", bevel=.006)
        note.rotation_euler.z = -i*.17
    cylinder("Ink bottle", (x+.25, y+.08, 1.01), (x+.25, y+.08, 1.18), .065, .050, "ink")
    cylinder("Quill", (x+.24, y+.08, 1.14), (x+.31, y+.185, 1.39), .012, .007, "paper")


def shelf(x, y):
    for side in (-1, 1):
        box("Shelf upright", (x+side*.6, y, .84), (.12, .33, 1.68), "dark_wood")
    for index in range(4):
        z = .15 + index*.465
        box("Shelf board", (x, y, z), (1.28, .39, .065), "maple")
        if index < 3:
            for book in range(7):
                box("Ledger spine", (x-.46 + book*.147, y-.015, z+.17), (.113, .24, .28),
                    ("plum", "ink", "sage")[book%3], bevel=.013)


def room(kind):
    clear()
    if kind == "guild_archive":
        rug("deep_teal", 2.8, 3.35)
        table(0, 1.53, 2.13)
        papers(.32, 1.57)
        shelf(-2.23, 1.40)
        shelf(-2.24, 2.03)
    elif kind == "guild_guard":
        rug("ink", 3.25, 2.78)
        box("Weapon rack", (0, 1.87, .95), (2.86, .23, 1.38), "dark_wood")
        for x in (-1.06, -.63, -.20, .22, .70, 1.05):
            cylinder("Practice spear", (x, 1.65, .29), (x, 1.68, 1.81), .025, .020, "maple")
            cylinder("Practice spear point", (x, 1.68, 1.76), (x, 1.68, 1.95), .056, 0, "steel")
        for x in (-1.75, 1.72):
            cylinder("Round shield", (x, 1.81, .87), (x, 1.66, .87), .40, .38, "iron")
            ellipsoid("Shield boss", (x, 1.62, .87), (.10, .068, .10), "guild_gold")
        box("Guard bench", (-1.7, .54, .28), (1.03, .39, .54), "maple")
    elif kind == "guild_office":
        rug("guild_rug", 3.35, 3.67)
        table(0, 1.80, 2.66)
        papers(-.61, 1.76)
        box("Tally book", (.49, 1.77, 1.07), (.44, .26, .127), "purple")
        box("High chair back", (0, 2.68, 1.13), (.71, .19, 1.31), "dark_wood")
        box("High chair cushion", (0, 2.45, .59), (.67, .52, .15), "guild_rug")
        cylinder("Trophy stem", (.83, 1.79, 1.01), (.83, 1.79, 1.38), .07, .055, "guild_gold")
        ellipsoid("Trophy cup", (.83, 1.79, 1.42), (.11, .11, .11), "guild_gold")
    else:
        rug("sage", 1.7, 1.5)
        for x, y in ((-1.05, .78), (1.09, .92)):
            box("Lidded supply crate", (x, y, .31), (.63, .56, .62), "dark_wood")
            box("Crate lid", (x, y, .62), (.71, .63, .112), "maple")
    finish_model(kind)


def props():
    clear()
    cylinder("Idol skirt", (0, 0, 0), (0, 0, .23), .44, .36, "mortar")
    box("Carved stone body", (0, .02, .67), (.55, .51, .89), "stone", bevel=.11)
    box("Brow slab", (0, -.21, 1.13), (.71, .24, .19), "sandstone", bevel=.07)
    for x in (-.15, .15):
        ellipsoid("Inset idol eye", (x, -.256, .99), (.061, .035, .067), "mortar")
    box("Nose ridge", (0, -.275, .91), (.11, .19, .26), "sandstone", bevel=.046)
    box("Chin ledge", (0, -.22, .67), (.41, .16, .10), "mortar", bevel=.04)
    for x, y, z in ((-.27, .04, .49), (.25, .05, .31), (.07, .19, 1.18)):
        ellipsoid("Moss cushion", (x, y, z), (.13, .10, .08), "moss")
    finish_model("terrain_idol")

    clear()
    for x, y, z, r in ((0, 0, .33, .37), (-.2, -.05, .23, .28), (.24, -.08, .24, .28), (.09, .18, .34, .31)):
        ellipsoid("Leaf clump", (x, y, z), (r, r*.89, r*.92), "sage" if x < 0 else "moss")
    for x, y, z in ((.17, -.26, .43), (.09, -.28, .46), (-.14, -.25, .35), (.29, -.17, .39)):
        ellipsoid("Wild berry", (x, y, z), (.036, .038, .037), "berry")
    finish_model("terrain_bush")

    clear()
    cylinder("Fallen branch", (-.34, -.075, .10), (.26, .068, .07), .058, .028, "dark_wood")
    cylinder("Fork of branch", (-.08, -.01, .08), (.16, -.28, .17), .038, .017, "maple")
    cylinder("Fork tip", (.07, .02, .077), (.21, .22, .12), .026, .012, "dark_wood")
    for x, y in ((.16, -.23), (.21, -.26), (-.22, -.07)):
        ellipsoid("Leaf", (x, y, .125), (.09, .042, .016), "sage_trim")
    finish_model("terrain_twig")

    clear()
    rng = Random(16)
    sizes = [rng.uniform(.74, 1.0) for _ in range(10)]
    b = [(size*cos(i*tau/10), size*sin(i*tau/10), 0) for i, size in enumerate(sizes)]
    m = [(x*.57+.06, y*.61-.06, rng.uniform(.36, .60)) for x, y, _ in b]
    t = [(x*.34+.12, y*.35+.08, rng.uniform(.68, .76)) for x, y, _ in b]
    summit = (.19, -.03, 1)
    for i in range(10):
        j = (i+1)%10
        mesh("Mountain face", [b[i], b[j], m[j], m[i]], [(0,1,2), (0,2,3)], "shale" if i%2 else "granite", flat=True)
        mesh("Mountain ridge", [m[i], m[j], t[j], t[i]], [(0,1,2), (0,2,3)], "granite", flat=True)
        mesh("Snowcap", [t[i], t[j], summit], [(0,1,2)], "snow", flat=True)
    finish_model("terrain_mountain")


if __name__ == "__main__":
    hull()
    roof()
    for name in ("guild_archive", "guild_guard", "guild_office", "guild_service"):
        room(name)
    props()
