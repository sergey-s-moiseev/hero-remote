"""Build the Godot environment kit with Blender's background renderer."""

from itertools import pairwise
from math import cos, pi, sin, tau
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Vector
from mathutils.noise import noise

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]

from build_village_props import MATERIALS, PALETTE, box, cylinder, export, material, mesh, name_and_finish, timber, tree

OUTPUT = ROOT / "godot/assets/environment"
PALETTE.update({
    "lichen": ((.37, .40, .24), (1, 1, 1)),
    "shale": ((.34, .32, .28), (1, 1, 1)),
    "slate_blue": ((.22, .27, .26), (1, 1, 1)),
    "grout": ((.20, .18, .14), (1, 1, 1)),
    "soil": ((.43, .32, .19), (1, 1, 1)),
    "grass_yellow": ((.51, .52, .22), (1, 1, 1)),
    "petal": ((.83, .70, .36), (1, 1, 1)),
    "berry": ((.52, .18, .12), (1, 1, 1)),
    "brass": ((.52, .34, .16), (1, 1, 1)),
    "iron": ((.20, .21, .21), (1, 1, 1)),
    "plaster": ((.66, .53, .34), (1, 1, 1)),
    "wine": ((.37, .11, .07), (1, 1, 1)),
    "canvas_plain": ((.57, .43, .31), (1.4, .67, 1)),
    "canvas_trim": ((.43, .28, .16), (1.4, .67, 1)),
    "canvas_teal": ((.17, .29, .26), (1.4, .67, 1)),
    "canvas_green": ((.28, .39, .31), (1.4, .67, 1)),
})
MATERIALS.update({name: color for name, (color, _) in PALETTE.items()})


def shaped_stone(name, center, size, shade, seed, *, subdivisions=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdivisions, radius=1, location=center)
    obj = name_and_finish(bpy.context.object, name, shade, None)
    for vertex in obj.data.vertices:
        point = vertex.co
        point *= 1.0 + .19 * noise(point * 2.7 + Vector((seed, 0, 0)))
        point.z = max(-.62, point.z)
        vertex.co = (point.x * size[0], point.y * size[1], point.z * size[2])
    for face in obj.data.polygons:
        face.use_smooth = False
    return obj


def rock():
    main = shaped_stone("Split limestone boulder", (-.15, .05, .30), (.80, .70, .55), "shale", 2)
    main.rotation_euler.z = -.41
    shaped_stone("Broken side slab", (.51, -.15, .19), (.48, .53, .31), "stone", 7)
    shaped_stone("Lichen seam", (-.28, .16, .67), (.39, .32, .20), "lichen", 5)
    shaped_stone("Loose chip", (.23, .58, .095), (.23, .21, .16), "slate_blue", 4)


def cliff():
    for index, (x, y, z, rx, ry, rz) in enumerate((
        (-.32, .06, .30, .58, .77, .73), (.24, .17, .32, .64, .74, .62),
        (-.11, .08, .62, .48, .51, .36), (.35, -.24, .21, .53, .65, .49),
        (-.54, -.42, .14, .40, .45, .28), (.0, -.42, .34, .40, .45, .36),
        (.16, -.53, .045, .54, .36, .09),
    )):
        stone = shaped_stone("Weathered crag", (x, y, z), (rx, ry, rz),
                             ("shale", "slate_blue", "stone", "lichen")[index % 4], index)
        stone.rotation_euler.z = index * .73


def pine():
    cylinder("Pine trunk", (0, 0, 0), (.12, .01, 2.6), .22, .068, "dark_wood")
    for index in range(5):
        z = 1.30 + .48 * index
        radius = .97 - .158 * index
        center = (.076 * sin(index * 1.8), .09 * cos(index * 1.8), z)
        for side in range(5):
            angle = side * tau/5 + index * .68
            spray = shaped_stone("Raked evergreen bough",
                                 (center[0] + radius*.36*cos(angle), center[1] + radius*.36*sin(angle), z),
                                 (radius*.70, radius*.39, radius*.62),
                                 ("deep_green", "moss", "leaf")[side % 3], index + side)
            spray.rotation_euler = (0, -.42, angle)
    shaped_stone("Pine tip", (.05, 0, 3.40), (.24, .23, .43), "leaf", 41)


def birch():
    PALETTE["birch_bark"] = ((.66, .63, .51), (1.5, .4, 1))
    MATERIALS["birch_bark"] = PALETTE["birch_bark"][0]
    for side, height in ((-1, 3.66), (1, 3.06)):
        base = (side*.13, .06*side, 0)
        fork = (side*.24, .04, height*.56)
        tip = (side*.36, .14, height)
        cylinder("Silver birch trunk", base, fork, .105, .071, "birch_bark")
        cylinder("Silver birch trunk", fork, tip, .071, .039, "birch_bark")
        for i in range(5):
            z = .32+i*.30
            x = side * (.13 + .11*z/fork[2])
            scar = box("Birch bark slash", (x, -.045, z), (.105, .07, .043), "dark_wood",
                       bevel=.015)
            scar.rotation_euler.y = .36*side
        for index in range(6):
            angle = index * tau/6
            center = (tip[0]+.40*cos(angle), tip[1]+.42*sin(angle), height-.40+.22*sin(angle*2))
            cylinder("Birch bough", fork, center, .034, .014, "birch_bark")
            shaped_stone("Tipped birch foliage", center, (.48, .46, .54),
                         ("leaf", "moss", "grass_yellow")[index % 3], index)


def hawthorn():
    for index, (x, y, z) in enumerate(((-.32, -.08, .35), (.32, .02, .37), (.06, .24, .56), (-.02, -.22, .57))):
        shaped_stone("Hawthorn foliage", (x, y, z), (.45, .37, .38), ("deep_green", "moss", "leaf")[index % 3], index)
        cylinder("Twig stem", (0, 0, 0), (x, y, z), .038, .016, "oak")
        for dx, dz in ((-.12, .04), (.13, .11), (.01, -.035)):
            shaped_stone("Hawthorn berry", (x + dx, y - .32, z + dz), (.055, .059, .056), "berry", index)


def branch():
    joints = [(-.61, -.20, .05), (-.34, .04, .067), (.09, .09, .08), (.58, -.21, .095)]
    for index, (a, b) in enumerate(pairwise(joints)):
        cylinder("Crooked bark", a, b, .067 - index * .014, .055 - index * .014, "dark_wood")
    for start, tip in ((joints[1], (-.39, .48, .12)), (joints[2], (.44, .41, .17)),
                       (joints[2], (.29, -.31, .06))):
        cylinder("Snapped twig", start, tip, .043, .016, "oak")
        cylinder("Exposed pale wood", tip, Vector(tip) + Vector((.012, .012, .013)), .017, .011, "maple")


def idol():
    stone = shaped_stone("Ancient waystone", (0, 0, .59), (.37, .28, .93), "shale", 15)
    stone.rotation_euler.y = -.08
    shaped_stone("Weathered limestone footing", (.02, 0, .12), (.48, .34, .22), "stone", 2)
    shaped_stone("Moss at footing", (.25, -.12, .16), (.23, .23, .15), "lichen", 8)
    diamond = box("Inset wayfinding rune", (-.04, -.246, .86), (.25, .072, .25), "roof_light", bevel=.024)
    diamond.rotation_euler.y = pi / 4
    box("Rune centre", (-.04, -.29, .86), (.078, .027, .078), "brass", bevel=.013)


def grass(flowers=False):
    rng = Random(139 if flowers else 92)
    for index in range(9 if flowers else 8):
        angle = rng.uniform(0, tau)
        direction = Vector((cos(angle), sin(angle), 0))
        across = Vector((-direction.y, direction.x, 0)) * rng.uniform(.022, .055)
        root = direction * rng.uniform(.014, .12)
        height = rng.uniform(.15, .32)
        middle = root + direction * .06 + Vector((0, 0, height * .62))
        tip = root + direction * .16 + Vector((0, 0, height))
        crest = middle + direction * .026
        vertices = [root - across, root + across, middle - across * .6, middle + across * .6, crest, tip]
        front = [(0, 1, 4), (0, 4, 2), (4, 1, 3), (2, 4, 5), (4, 3, 5)]
        obj = mesh("Folded meadow leaf", vertices, front,
                   ("moss", "leaf", "grass_yellow", "deep_green")[index % 4], flat=True)
        paint_uv(obj)
    if flowers:
        for x, y, z in ((-.09, -.08, .34), (.10, .06, .39), (.13, -.08, .25)):
            cylinder("Field flower stem", (x * .63, y * .65, 0), (x, y, z), .010, .008, "deep_green")
            for i in range(5):
                angle = i * tau / 5
                shaped_stone("Gold petal", (x + .041*cos(angle), y + .041*sin(angle), z),
                             (.043, .043, .020), "petal", i, subdivisions=1)
            shaped_stone("Flower centre", (x, y, z+.011), (.029, .029, .022), "brass", 2, subdivisions=1)


def paint_uv(obj):
    uv = obj.data.uv_layers.new().data
    for loop in obj.data.loops:
        point = obj.data.vertices[loop.vertex_index].co
        uv[loop.index].uv = (point.x + point.y, point.z)


def bridge():
    # The deck is at walking height. All railings are outside the clear span.
    rng = Random(831)
    for index in range(14):
        x = (index - 6.5) * 0.283
        plank = box("Hand hewn deck plank", (x, rng.uniform(-.026, .026), -.047),
                    (.281, 3.27 + rng.uniform(-.07, .07), .112),
                    ("oak", "maple", "oak", "dark_wood")[index % 4], bevel=.022)
        plank.rotation_euler.z = rng.uniform(-.012, .012)
        for y in (-1.44, 1.44):
            cylinder("Iron nail", (x, y, .002), (x, y, .020), .021, .019, "iron")
    for side in (-1, 1):
        y = side * 1.70
        timber("Oak deck stringer", (-2.04, y, -.112), (2.04, y, -.112), (.15, .23), "dark_wood")
        for x in (-1.73, 0, 1.73):
            box("Cut stone footing", (x, y, -.12), (.37, .41, .32), "shale", bevel=.055)
            timber("Rail post", (x, y, -.09), (x + .035, y, .74), (.15, .15), "dark_wood")
            box("Rail cap", (x + .035, y, .74), (.23, .23, .09), "maple", bevel=.03)
        for x in (-.86, .86):
            timber("Gently raked handrail", (x-.87, y, .49), (x+.87, y, .57), (.13, .15), "oak")
            timber("Lower side rail", (x-.87, y, .26), (x+.87, y, .30), (.10, .10))


def cellar_entrance():
    # The map leaves a 2 m square hole. Line it, then step down towards the rear wall.
    box("Dark cellar bottom", (0, 1.72, -1.24), (2.01, 2.03, .14), "soot", bevel=.045)
    box("Shadow beyond the stairs", (0, 2.69, -.56), (2.01, .18, 1.41), "soot", bevel=.08)
    for side in (-1, 1):
        for row in range(4):
            for i in range(4):
                stone = box("Exposed retaining stone",
                            (side * 1.01, .87 + .56 * i, -.94 + .31 * row),
                            (.31, .55, .31), ("stone", "shale", "lichen")[(row + i) % 3], bevel=.055)
                stone.rotation_euler.z = side * .025 * (i - row)
        hinge_x = side * 1.14
        for i in range(6):
            timber("Open oak hatch plank", (hinge_x, .83+.32*i, .13),
                   (hinge_x + side*.14, .84+.32*i, .84), (.09, .31),
                   ("oak", "maple", "dark_wood")[i % 3])
        for y in (1.10, 2.18):
            timber("Forged hatch strap", (hinge_x - side*.065, y, .15),
                   (hinge_x + side*.079, y, .79), (.052, .095), "iron")
        cylinder("Hatch hinge pin", (hinge_x, 1.04, .15), (hinge_x, 2.45, .15), .049, .049, "iron")
    for i in range(6):
        height = -.045 - i * .185
        step = box("Worn descending step", (0, .73 + i * .288, height - .095),
                   (1.77, .333, .19), ("ashlar", "shale", "stone")[i % 3], bevel=.045)
        step.rotation_euler.z = (.024, -.016, .006)[i % 3]
    for i in range(5):
        x = (i - 2) * .435
        box("Dressed rim cap", (x, 2.70, .035), (.44, .33, .16),
            ("stone", "shale", "lichen")[i % 3], bevel=.048)


def arch(y, *, base, radius, spring):
    for side in (-1, 1):
        for row in range(2):
            box("Masonry arch pier", (side * radius, y, base + (row+.5)*spring/2),
                (.31, .43, spring/2 + .025), ("shale", "stone")[row], bevel=.054)
    for index in range(9):
        angle = (index+.5) * pi/9
        stone = box("Dressed arch voussoir", (radius*cos(angle), y, base+spring+radius*sin(angle)),
                    (radius*.40, .44, .34), ("stone", "shale", "ashlar")[index % 3], bevel=.055)
        stone.rotation_euler.y = pi/2 - angle
    box("Lintel key", (0, y-.025, base+spring+radius+.06), (.31, .47, .36), "ashlar", bevel=.047)


def archive_lodge():
    for row in range(7):
        for side in (-1, 1):
            for index in range(6):
                y = 1.39 + index*.71 + .045*(row % 2)
                box("Mortared lodge wall", (side*2.46, y, .23+row*.39),
                    (.43, .72, .385), ("shale", "stone", "slate_blue")[(row + index) % 3], bevel=.049)
            box("Entrance shoulder", (side*1.79, 1.38, .23+row*.39),
                (1.19, .49, .39), ("stone", "shale")[(row + side) % 2], bevel=.054)
        for index in range(8):
            box("Lodge rear wall", ((index-3.5)*.65, 5.42, .23+row*.39),
                (.66, .41, .39), "shale", bevel=.047)
    arch(1.28, base=.15, radius=.92, spring=1.25)
    box("Dark vestibule backing", (0, 3.78, 1.17), (2.08, .24, 2.40), "soot", bevel=.10)
    for i in range(3):
        height = .10 + .086 * i
        box("Dressed entry step", (0, .52+.30*i, height*.50), (2.22, .34, height), "ashlar", bevel=.034)
    for side in (-1, 1):
        for row in range(6):
            x = (row+.5)*.44
            for i in range(14):
                tile = box("Thick slate shingle", (side*x, 1.19+i*.343, 3.86-.38*x),
                           (.51, .381, .13), ("roof_teal", "roof_light", "slate_blue")[(row+i) % 3],
                           bevel=.036)
                tile.rotation_euler.y = side*.36
        timber("Sloped front eave", (0, .98, 3.83), (side*2.69, .98, 2.81), (.14, .18), "dark_wood")
    timber("Oak roof ridge", (0, 1.0, 3.89), (0, 5.88, 3.89), (.19, .20), "oak")
    for index in range(4):
        box("Chimney masonry", (-1.71, 4.52, 3.50+index*.23), (.51, .58, .24), "stone", bevel=.047)
    box("Chimney cap", (-1.71, 4.52, 4.37), (.66, .71, .16), "shale", bevel=.052)


def timber_door():
    for index in range(5):
        x = .10 + index * .20
        box("Oak door plank", (x, 0, 1.06), (.196, .115, 2.08),
            ("oak", "oak", "dark_wood", "oak", "oak")[index], bevel=.013)
    for face in (-1, 1):
        for z in (.32, 1.74):
            box("Iron hinge strap", (.35, face * .069, z), (.65, .032, .095), "iron", bevel=.012)
            for x in (.11, .35, .61):
                cylinder("Forged rivet", (x, face * .085, z), (x, face * .105, z), .025, .019, "brass")
        box("Handle plate", (.86, face * .072, 1.05), (.115, .035, .205), "iron", bevel=.020)
        for index in range(12):
            a = index * tau / 12
            b = (index + 1) * tau / 12
            cylinder("Hammered ring pull", (.86 + .060 * cos(a), face * .118, 1.056 + .062 * sin(a)),
                     (.86 + .060 * cos(b), face * .118, 1.056 + .062 * sin(b)), .012, .012, "iron")


def fortress():
    for side in (-1, 1):
        for row in range(9):
            for index in range(4):
                box("Split fortress ashlar", (side*(2.20 + index*.92), 1.63, .24+row*.49),
                    (.93, .79, .49), ("stone", "shale", "slate_blue")[(row + index) % 3], bevel=.063)
            for i in range(4):
                box("Buttress return", (side*5.10, 2.25 + i*.90, .24+row*.49),
                    (.61, .93, .49), ("shale", "slate_blue")[(row+i) % 2], bevel=.064)
        box("Corbelled battlement ledge", (side*3.55, 1.57, 4.39), (3.91, .98, .34), "ashlar", bevel=.068)
        for i in range(3):
            box("Crenel", (side*(2.34+1.28*i), 1.60, 4.74), (.70, .71, .61), "shale", bevel=.077)
    for index in range(11):
        angle = (index+.5) * pi/11
        stone = box("Monumental gate arch", (1.87*cos(angle), 1.60, 2.03+1.60*sin(angle)),
                    (.64, .89, .66), ("ashlar", "shale", "stone")[index % 3], bevel=.065)
        stone.rotation_euler.y = pi/2 - angle
    box("High lintel", (0, 1.62, 4.03), (4.08, .79, .56), "stone", bevel=.076)
    box("Gate vault shadow", (0, 5.41, 1.75), (4.16, .57, 3.56), "soot", bevel=.15)
    box("Stone bridge apron", (0, 1.55, .062), (3.91, 2.06, .128), "shale", bevel=.044)


def portcullis():
    for index in range(-4, 5):
        x = index*.397
        box("Forged gate bar", (x, 0, 1.56), (.13, .16, 2.97), "iron", bevel=.023)
        cylinder("Gate spear tip", (x, 0, .115), (x, 0, .012), .087, .008, "iron")
    for z in (.78, 1.45, 2.77):
        box("Cross brace", (0, -.06, z), (3.39, .15, .13), "iron", bevel=.025)
    box("Bronze lock plate", (0, -.14, 1.45), (.34, .084, .38), "brass", bevel=.045)


def cellar_wall():
    box("Deep mortar", (0, 0, .48), (1.04, .29, .96), "grout", bevel=.04)
    for row in range(3):
        split = (.33, .62, .46)[row]
        for x, length in (((split - 1) * .5, split), (split * .5, 1 - split)):
            stone = box("Worn ashlar face", (x, 0, .15+.31*row), (length-.014, .37, .301),
                        ("shale", "stone", "slate_blue")[(row + int(x > 0)) % 3], bevel=.042)
            stone.rotation_euler.z = .038 if row % 2 else -.021
    box("Chipped coping", (0, 0, .995), (1.04, .43, .18), "ashlar", bevel=.057)


def cellar_tile():
    box("Mortar bed", (0, 0, -.093), (1.004, 1.004, .16), "grout", bevel=.025)
    for x, y, w, d, shade in (
        (-.25, -.29, .48, .38, "shale"), (.25, -.29, .48, .38, "stone"),
        (-.32, .21, .34, .58, "slate_blue"), (.17, .21, .63, .58, "shale"),
    ):
        stone = box("Rounded flagstone", (x, y, -.066), (w, d, .127), shade, bevel=.035)
        stone.rotation_euler.z = 0.032 if x < 0 else -.016


def cellar_steps():
    arch(.34, base=.02, radius=.81, spring=.82)
    box("Shadow behind steps", (0, .54, .76), (1.79, .12, 1.57), "soot", bevel=.10)
    for i in range(5):
        height = .12 + i * .15
        box("Worn stair", (0, -.94 + i*.26, height*.5), (1.42, .30, height),
            ("shale", "stone")[i % 2], bevel=.034)


def lantern():
    cylinder("Floor lantern foot", (0, 0, 0), (0, 0, .084), .22, .19, "iron")
    cylinder("Footed lamp stem", (0, 0, .079), (0, 0, .51), .10, .077, "dark_wood")
    cylinder("Lamp pan", (0, 0, .48), (0, 0, .55), .15, .19, "brass")
    cylinder("Glowing lamp glass", (0, 0, .55), (0, 0, .81), .13, .11, "ember")
    for angle in (.61, 2.70, 4.80):
        base = Vector((.153*cos(angle), .153*sin(angle), .54))
        cylinder("Iron cage", base, (base.x*.82, base.y*.82, .84), .018, .015, "iron")
    cylinder("Vented lamp lid", (0, 0, .82), (0, 0, .92), .18, .056, "iron")


def mushrooms():
    for i, (x, y, h) in enumerate(((-.16, -.12, .27), (.17, .09, .39), (-.15, .18, .18), (.23, -.12, .22))):
        cylinder("Pale stalk", (x*.9, y, 0), (x, y, h), .040, .031, "plaster")
        shaped_stone("Rust mushroom cap", (x, y, h), (h*.53, h*.48, h*.32), ("wine", "berry")[i % 2], i)


def canvas_roof(half_width, depth, height, drop, shades):
    rows, columns = 12, 24
    for side in (-1, 1):
        vertices = []
        for row in range(rows + 1):
            hem = row / rows
            for column in range(columns + 1):
                along = column / columns
                ripple = .027 * hem * hem * sin(along * 12 * pi)
                vertices.append((side * hem * half_width, (along - .5) * depth,
                                 height - drop * hem - .04 * sin(pi * hem) + ripple))
        faces = []
        for row in range(rows):
            for column in range(columns):
                vertex = row * (columns + 1) + column
                face = (vertex, vertex + columns + 1, vertex + columns + 2, vertex + 1)
                faces.append(face if side > 0 else face[::-1])
        sheet = mesh("Sewn canvas", vertices, faces, shades[0])
        sheet.data.materials.append(material(shades[1]))
        uv = sheet.data.uv_layers.new().data
        for face in sheet.data.polygons:
            row, column = divmod(face.index, columns)
            face.material_index = int(row == rows - 1 or column % 8 in (0, 7))
        for loop in sheet.data.loops:
            row, column = divmod(loop.vertex_index, columns + 1)
            uv[loop.index].uv = (column / columns, 1 - row / rows)


def canopy(half_width, depth, *, height, teal=False):
    shades = ("canvas_teal", "canvas_green") if teal else ("canvas_plain", "canvas_trim")
    canvas_roof(half_width, depth, height, half_width * .34, shades)
    timber("Roof ridge", (0, -depth*.52, height+.04), (0, depth*.52, height+.04),
           (.12, .12), "dark_wood")


def watch_post():
    for side in (-1, 1):
        for y in (-.66, .70):
            x = side*.73
            timber("Hand cut watch post", (x, y, .0), (x*.94, y, 1.91), (.16, .16), "dark_wood")
            timber("Wind brace", (x, y, 1.42), (x*.59, y, 1.85), (.10, .10), "oak")
    canopy(.98, 1.66, height=2.19, teal=True)
    for index in range(8):
        x = (index-3.5)*.30
        board = box("Uneven palisade board", (x, .79, .61), (.27, .145, 1.17+index%3*.12),
                    ("dark_wood", "oak", "maple")[index % 3], bevel=.037)
        board.rotation_euler.y = .027 * (index%3-1)
    for z in (.34, .87):
        timber("Palisade rail", (-1.20, .70, z), (1.20, .70, z), (.12, .11))
    box("Ready bench", (.01, .33, .44), (1.21, .42, .10), "maple", bevel=.036)
    for x in (-.49, .52):
        box("Bench foot", (x, .34, .20), (.15, .38, .40), "dark_wood")
    box("Watch insignia tablet", (0, -.78, 1.82), (.63, .115, .29), "wine", bevel=.047)
    shield = box("Carved lozenge", (0, -.84, 1.82), (.15, .033, .15), "brass")
    shield.rotation_euler.y = pi/4


def tent():
    for y in (-.80, .80):
        timber("A-frame tent strut", (-.91, y, .03), (.012, y, 1.87), (.10, .105), "dark_wood")
        timber("A-frame tent strut", (.91, y, .02), (-.015, y, 1.87), (.10, .105), "dark_wood")
    timber("Tent ridge pole", (0, -.88, 1.86), (0, .94, 1.86), (.09, .10), "oak")
    canvas_roof(.99, 1.91, 1.87, 1.74, ("canvas_plain", "canvas_trim"))
    box("Camp bedroll", (-.12, .33, .12), (.82, .75, .22), "roof_teal", bevel=.07)
    for x in (-.38, .13):
        box("Bed roll tie", (x, .33, .228), (.06, .71, .024), "maple", bevel=.01)
    for x in (-.67, .57):
        box("Field supply crate", (x, .72, .18), (.36, .47, .35), "oak", bevel=.036)


def kiln(*, lit=False):
    for row in range(4):
        radius = .96 - row*.115
        for i in range(12):
            angle = (i+.5*(row%2))*tau/12
            if row <= 1 and sin(angle) < -.83:
                continue
            brick = box("Clay and fieldstone kiln vault", (radius*cos(angle), radius*sin(angle), .18+row*.32),
                        (.337, .51-radius*.07, .318),
                        ("stone", "shale", "ashlar", "grout")[(i+row) % 4], bevel=.056)
            brick.rotation_euler.z = angle
    cylinder("Chimney crown", (0, 0, 1.26), (0, 0, 1.43), .49, .36, "shale")
    box("Kiln opening", (0, -.73, .31), (1.09, .19, .56), "soot", bevel=.088)
    for i in range(5):
        if lit:
            shaped_stone("Coal glow", ((i-2)*.104, -.854, .18 + .04*sin(i)), (.12, .12, .065), "ember", i)
        else:
            shaped_stone("Cold slag", ((i-2)*.152, -.92, .10), (.13, .17, .12), "grout", i)
    for index in range(5):
        x = .78 + index%2*.17
        z = .10 + (index//2)*.16
        cylinder("Stacked billets", (x, -.55, z), (x+.07, .15, z+.021), .091, .080, "dark_wood")
        cylinder("Exposed timber end", (x, -.558, z), (x, -.551, z), .078, .078, "maple")


def signal_tower():
    for side in (-1, 1):
        for end in (-1, 1):
            a = (side*1.0, end*.93, .12)
            b = (side*.70, end*.68, 3.46)
            box("Tower footing", (a[0], a[1], .15), (.37, .39, .30), "stone", bevel=.055)
            timber("Tapering timber trestle", a, b, (.19, .20), "dark_wood")
        timber("Tower crossbrace", (side*.96, -.83, .94), (side*.74, .72, 2.76), (.14, .14))
        timber("Tower crossbrace", (side*.96, .83, .94), (side*.79, -.72, 2.74), (.14, .14))
    for x in (-.33, .33):
        timber("Tower ladder rail", (x, -1.18, .052), (x*.8, -.69, 3.25), (.093, .10))
    for i in range(10):
        height = .18 + i*.31
        timber("Ladder rung", (-.32, -1.18+i*.049, height), (.32, -1.18+i*.049, height),
               (.081, .087), "maple")
    for index in range(8):
        box("Lookout deck plank", ((index-3.5)*.22, 0, 3.32), (.215, 1.70, .13), "oak")
    for side in (-1, 1):
        for x in (-.70, .70):
            timber("Lookout canopy post", (x, side*.70, 3.31), (x, side*.70, 4.56), (.12, .14), "dark_wood")
        box("Tower guard rail", (0, side*.77, 3.83), (1.66, .12, .18), "maple")
        box("Tower side rail", (side*.82, 0, 3.83), (.12, 1.56, .18), "maple")
    canopy(.97, 1.79, height=4.88, teal=True)
    timber("Flag pole", (.74, .39, 4.61), (.74, .39, 5.58), (.064, .064), "iron")
    for i in range(5):
        box("Signal pennant", (.80+i*.105, .40+.018*sin(i), 5.30+i*.023),
            (.12, .056, .31-i*.045), "wine", bevel=.021)


def cairn():
    for index, (x, y, z, radius) in enumerate((
        (-.24, -.10, .13, .39), (.22, .04, .16, .38), (-.03, .14, .32, .33),
        (.03, -.10, .50, .28), (-.04, -.08, .68, .22), (.025, -.07, .80, .14),
    )):
        shaped_stone("Balanced path marker", (x, y, z), (radius, radius*.81, radius*.75),
                     ("shale", "lichen", "stone")[index%3], index)
    shaped_stone("Offering at the cairn", (-.31, -.45, .07), (.12, .085, .092), "berry", 7)


def burrow():
    for side in (-1, 1):
        shaped_stone("Hollow turf mound", (side*.18, .06, .112), (.34, .40, .241), "lichen", side)
    shaped_stone("Burrow dark entrance", (0, -.29, .093), (.227, .099, .147), "soot", 1)
    for i in range(4):
        shaped_stone("Scraped earth at lip", ((i-1.5)*.13, -.33, .039),
                     (.13, .16, .069), "soil", i)


def trail_sign():
    timber("Trail marker post", (0, 0, 0), (.03, .03, 1.24), (.13, .135), "dark_wood")
    for i in range(2):
        side = 1 - i*2
        board = box("Painted trail sign", (side*.08, -.08, 1.02-i*.28), (.72, .088, .20),
                    ("oak", "maple")[i], bevel=.035)
        board.rotation_euler.y = -.13*side
        mesh_obj = mesh("Inlaid arrow", [(side*x, -.127, z-i*.28)
                         for x, z in ((-.16, .99), (.15, .99), (.15, .935), (.29, 1.02),
                                      (.15, 1.105), (.15, 1.051), (-.16, 1.051))],
                        [tuple(range(7))] if side == 1 else [tuple(reversed(range(7)))], "roof_light", flat=True)
        paint_uv(mesh_obj)


def terrain_texture(name):
    size = 256
    image = bpy.data.images.new(name, width=size, height=size, alpha=False)
    pixels = []
    for y in range(size):
        v = tau * y / size
        for x in range(size):
            u = tau * x / size
            point = Vector(((2.7 + cos(v)) * cos(u), (2.7 + cos(v)) * sin(u), sin(v)))
            if name == "water-grain":
                grain = .37 + .35*noise(point*1.2) + .21*noise(point*4.2) + .11*noise(point*9)
                pixels.extend((grain, grain, grain, 1))
            elif name == "paving-grain":
                grain = .85 + .13*noise(point*2.4) + .12*noise(point*14) + .13*noise(point*39)
                pixels.extend((grain, grain*.985, grain*.94, 1))
            else:
                grain = .82 + .15*noise(point*3.2) + .13*noise(point*13) + .08*noise(point*32)
                pixels.extend((grain, grain*.985, grain*.95, 1))
    image.pixels.foreach_set(pixels)
    image.filepath_raw = str(OUTPUT / f"{name}.png")
    image.file_format = "PNG"
    image.save()


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    assets = {
        "rock": rock, "cliff": cliff, "oak": lambda: tree(2), "pine": pine, "hawthorn": hawthorn, "branch": branch, "idol": idol,
        "grass": grass, "wildflowers": lambda: grass(True), "bridge": bridge,
        "cellar-entrance": cellar_entrance, "cellar-wall": cellar_wall, "cellar-tile": cellar_tile,
        "archive-lodge": archive_lodge, "timber-door": timber_door, "fortress": fortress, "portcullis": portcullis,
        "cellar-steps": cellar_steps, "lantern": lantern, "mushrooms": mushrooms,
        "watch-post": watch_post, "camp-tent": tent, "charcoal-kiln": lambda: kiln(lit=True),
        "cold-kiln": kiln, "signal-tower": signal_tower, "cairn": cairn, "burrow": burrow,
        "trail-sign": trail_sign, "birch": birch,
    }
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else (*assets, "meadow", "water-grain", "paving-grain")
    for name in names:
        if name in ("meadow", "water-grain", "paving-grain"):
            terrain_texture(name)
        else:
            export(name, assets[name], OUTPUT, normalize=False)
