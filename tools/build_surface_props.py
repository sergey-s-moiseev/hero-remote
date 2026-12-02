"""Author the textured outdoor fixtures used by the town, trails and festival scenes.

blender --background --python-exit-code 2 --python tools/build_surface_props.py
"""

from math import cos, pi, sin, tau
from pathlib import Path
from random import Random
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_market_port_assets import CLOTH, bake_palette, canopy, pixels_texture
from build_village_props import MATERIALS, PALETTE, box, cylinder, mesh, timber
from build_avatar_assets import ellipsoid


OUTPUT = Path(__file__).resolve().parents[1] / "godot/assets/surface_props"
CLOTH["natural"] = (.86, .82, .72)
MATERIALS.update({
    "road_lime": (.58, .51, .38), "road_dark": (.36, .32, .27),
    "road_olive": (.32, .37, .20), "road_iron": (.16, .18, .17),
    "road_verdigris": (.18, .39, .33), "road_bronze": (.52, .32, .13),
    "road_gold": (.80, .51, .17), "road_rust": (.38, .22, .12),
    "road_tallow": (.89, .63, .32), "road_teal": (.14, .36, .37),
    "road_ivory": (.91, .81, .57), "road_madder": (.52, .13, .10),
    "road_ash": (.35, .39, .38), "road_pumpkin": (.88, .30, .05),
    "road_crust": (.74, .39, .11),
})
PALETTE.update({
    "road_bronze": (MATERIALS["road_bronze"], (2, 1, 1)),
    "road_iron": (MATERIALS["road_iron"], (2, 1, 1)),
    "road_teal": (MATERIALS["road_teal"], (2, .5, 1)),
    "road_madder": (MATERIALS["road_madder"], (2, .5, 1)),
})


def panel(name, profile, depth, shade):
    front, back = depth
    vertices = [(x, y, z) for y in (front, back) for x, z in profile]
    count = len(profile)
    faces = [tuple(range(count)), tuple(reversed(range(count, count * 2)))]
    faces.extend((i, i + count, (i + 1) % count + count, (i + 1) % count)
                 for i in range(count))
    obj = mesh(name, vertices, faces, shade, flat=True)
    # profiles are wound counterclockwise in X/Z, facing outward towards -Y.
    return obj


def medallion(x, y, z, radius):
    cylinder("Hammered brass rim", (x, y+.018, z), (x, y, z), radius, radius, "road_gold")
    cylinder("Oxidized enamel inset", (x, y, z), (x, y-.014, z), radius*.77, radius*.77, "road_verdigris")
    for angle in (0, pi*.5):
        mark = box("Engraved compass arm", (x, y-.019, z), (radius*1.30, .010, radius*.15), "road_ivory", bevel=.004)
        mark.rotation_euler.y = angle


def rock_band(name, center, rings, seed):
    x, y = center
    rng = Random(seed)
    count = 10
    jitter = [rng.uniform(.89, 1.08) for _ in range(count)]
    points = [(x + rx * jitter[i] * cos(i*tau/count), y + ry * jitter[i] * sin(i*tau/count),
               z + rng.uniform(-.016, .016)) for z, rx, ry in rings for i in range(count)]
    faces = [tuple(reversed(range(count)))]
    for row in range(len(rings)-1):
        for i in range(count):
            a, b = row*count + i, row*count + (i+1) % count
            faces.append((a, b, b+count, a+count))
    faces.append(tuple(range(len(points) - count, len(points))))
    return mesh(name, points, faces, "road_lime" if seed % 3 else "road_dark", flat=True)


def milepost():
    rock_band("Weathered base", (0, 0), [(.015, .43, .32), (.10, .48, .36), (.21, .39, .30)], 6)
    rock_band("Carved boundary stone", (.036, .026),
              [(.16, .29, .25), (.33, .34, .28), (.56, .27, .24), (.68, .18, .17)], 23)
    for x, y, radius in ((-.32, -.19, .076), (.35, -.08, .064), (.21, .30, .058), (-.08, -.31, .052)):
        ellipsoid("Lichen along the base", (x, y, .134), (radius, radius*.83, .030), "road_olive")
    medallion(.036, -.244, .49, .111)


def signpost():
    timber("Twisted oak stake", (-.057, .027, .005), (.025, -.01, 1.35), (.105, .098), "dark_wood")
    collar = box("Iron binding strap", (-.045, .022, .33), (.127, .116, .073), "road_iron", bevel=.01)
    collar.rotation_euler.y = -.06
    panel("Hand cut arrowboard", [(-.43, 1.01), (.19, 1.035), (.43, 1.20), (.23, 1.36),
                (-.40, 1.325)], (-.088, -.010), "maple")
    panel("Painted inset arrow", [(-.355, 1.075), (.17, 1.085), (.34, 1.201), (.2, 1.294),
                (-.355, 1.267)], (-.092, -.084), "road_teal")
    for x, z in [(-.24, 1.177), (.20, 1.182)]:
        ellipsoid("Forged nail head", (x, -.099, z), (.020, .009, .019), "road_iron")


def lamp_head(height, accent):
    for x in (-.093, .093):
        for y in (-.091, .091):
            timber("Glazing bar", (x, y, height-.158), (x*.88, y*.88, height+.127), (.022, .021), "road_iron")
    rock_band("Lamp foot", (0, 0), [(height-.189, .13, .13), (height-.141, .144, .144)], 6)
    cylinder("Forged peaked cap", (0, 0, height+.119), (0, 0, height+.252), .173, .065, "road_iron")
    ellipsoid("Cap finial", (0, 0, height+.274), (.040, .039, .044), "road_bronze")
    glass = box("Glass", (0, 0, height-.012), (.160, .165, .265), accent, bevel=.026)
    return glass


def road_lamp():
    rock_band("Lantern post socket", (0, 0), [(.004, .13, .11), (.145, .10, .09)], 21)
    timber("Oak lantern post", (0, 0, .12), (.013, .015, 1.28), (.108, .101), "dark_wood")
    for z in (.18, .88, 1.16):
        cylinder("Weathered binding collar", (0, 0, z), (0, 0, z+.043), .077, .076, "road_iron")
    return [lamp_head(1.32, "road_tallow")]


def wall_lamp():
    box("Forged wall bracket", (0, .099, .049), (.12, .056, .34), "road_iron", bevel=.025)
    for z in (-.087, .19):
        timber("Lantern bracket brace", (0, .11, z), (0, -.005, z-.04), (.025, .022), "road_bronze")
    return [lamp_head(0, "road_tallow")]


def split_rail():
    for x in (-.46, .46):
        rock_band("Footing socket", (x, 0), [(.008, .075, .084), (.141, .068, .074)], 11)
        timber("Mortised end post", (x, 0, .068), (x*.98, .013, .96), (.067, .085), "dark_wood")
        cylinder("Weathered post cap", (x*.98, .013, .925), (x*.98, .013, 1.02), .055, .027, "oak")
    for z, slope in ((.40, -.025), (.72, .032)):
        timber("Split rail", (-.46, -.019, z+slope), (.46, -.027, z-slope), (.045, .087), "maple")
        for x in (-.428, .428):
            ellipsoid("Rail peg", (x, -.058, z + slope * (-1 if x > 0 else 1)), (.016, .016, .027), "road_iron")


def weighing_scale():
    for x in (-.26, .26):
        box("Splayed scale foot", (x, 0, .067), (.13, .58, .132), "dark_wood", bevel=.019)
    for y in (-.18, .03, .17):
        box("Countertop board", (0, y, .23), (.69, .19, .087), "maple", bevel=.016)
    cylinder("Turned bronze stem", (0, 0, .27), (0, 0, .91), .081, .037, "road_bronze")
    timber("Scale cross beam", (-.43, 0, .95), (.43, 0, .93), (.049, .047), "road_gold")
    ellipsoid("Beam pivot", (0, -.033, .94), (.066, .038, .068), "road_verdigris")
    for x, z in ((-.365, .56), (.365, .52)):
        for i in range(7):
            angle = i*tau/7
            bottom = (x + .11*cos(angle), .11*sin(angle), z + .018)
            cylinder("Pan suspension", (x, 0, .933), bottom, .004, .004, "road_bronze")
        cylinder("Hammered dish", (x, 0, z-.024), (x, 0, z+.015), .093, .127, "road_bronze")
        cylinder("Bright dish interior", (x, 0, z+.014), (x, 0, z+.019), .100, .127, "road_gold")


def shop_plaque():
    board = [(-.49, -.27), (-.44, -.46), (.40, -.46), (.49, -.27),
             (.49, .35), (.40, .49), (-.40, .49), (-.49, .35)]
    panel("Carved hanging plaque", board, (-.055, .093), "dark_wood")
    trim = [(x*.95, z*.90) for x, z in board]
    panel("Rolled bronze frame", trim, (-.084, -.054), "road_bronze")
    face = [(x*.90, z*.77) for x, z in board]
    surface = panel("SignFace", face, (-.105, -.084), "road_teal")
    for x in (-.423, .423):
        for z in (-.27, .29):
            ellipsoid("Hammered rosette", (x, -.093, z), (.021, .024, .061), "road_gold")
    return [surface]


def notice_board():
    box("Oak notice board", (0, .018, 0), (.67, .14, .76), "dark_wood", bevel=.029)
    for x in (-.20, 0, .20):
        box("Plank", (x, -.055, 0), (.198, .025, .68), "maple", bevel=.015)
    for x, z, yaw in ((-.12, .133, .19), (.135, .074, -.16), (-.048, -.151, .30)):
        note = box("Paper pinned at the corners", (x, -.073, z), (.164, .018, .224), "road_ivory", bevel=.007)
        note.rotation_euler.y = yaw
        for line in range(4):
            mark = box("Ink on parchment", (x, -.086, z+.039-.025*line), (.089-.011*(line%2), .007, .007),
                       "road_rust", bevel=.001)
            mark.rotation_euler.y = yaw
        ellipsoid("Iron tack", (x, -.094, z+.077), (.015, .015, .014), "road_iron")


def record_board():
    for x in (-.40, .40):
        timber("Board leg", (x, .005, 0), (x, .02, 1.59), (.101, .148), "dark_wood")
        rock_band("Ground socket", (x, 0), [(.003, .12, .11), (.104, .098, .103)], 8)
    plank = [(-.58, 1.18), (.54, 1.18), (.58, 1.25), (.58, 1.66), (.49, 1.74),
             (-.52, 1.74), (-.58, 1.66)]
    panel("Milestone notice", plank, (-.083, .061), "maple")
    panel("Stained field", [(x*.92, 1.46 + .86*(z-1.46)) for x, z in plank], (-.094, -.084), "road_teal")
    for x in (-.51, .51):
        ellipsoid("Iron clinch", (x, -.107, 1.47), (.021, .011, .028), "road_gold")


def stacked_beacon():
    for i in range(7):
        z = i * .188
        width = .596 - i*.044
        rock_band("Carved beacon stone", (sin(i*2.1)*.038, cos(i*2.2)*.026),
                  [(z, width*.83, width*.77), (z+.07, width, width*.91), (z+.174, width*.93, width*.87)], i+20)
    for angle in [i*tau/5 for i in range(5)]:
        x, y = cos(angle)*.295, sin(angle)*.295
        cylinder("Forged brazier upright", (x*.85, y*.85, 1.28), (x, y, 1.89),
                 .029, .023, "road_iron")
        ellipsoid("Copper brazier rivet", (x, y, 1.87), (.043, .042, .048), "road_bronze")
    cylinder("Blackened copper fire bowl", (0, 0, 1.47), (0, 0, 1.76), .16, .37, "road_bronze")
    cylinder("Charred brazier interior", (0, 0, 1.74), (0, 0, 1.78), .34, .34, "soot")
    for angle in [i*tau/4 for i in range(4)]:
        timber("Split fuel log", (-.13*cos(angle), -.13*sin(angle), 1.783),
               (.19*cos(angle), .19*sin(angle), 1.86), (.10, .07), "dark_wood")


def beacon_flame():
    for x, y, height, bend in [(-.10, -.023, .60, -.12), (.08, .027, .69, .12), (0, -.058, .78, .07)]:
        vertices, faces = [], []
        for row in range(8):
            t = row/7
            radius = max(.008, .108*(1-t)**.82)
            sx = x + t*t*bend
            for i in range(8):
                angle = i*tau/8
                vertices.append((sx+radius*cos(angle), y+radius*sin(angle), .03+height*t))
        for row in range(7):
            for i in range(8):
                a, b = row*8+i, row*8+(i+1)%8
                faces.append((a, b, b+8, a+8))
        flame = mesh("Curved flame", vertices, faces, "road_pumpkin" if x else "road_gold")
        for face in flame.data.polygons:
            face.use_smooth = True


def guild_approach():
    # Walk-through opening at the centre. The two side walls and beam match the old gate span.
    for side in (-1, 1):
        for row in range(4):
            for col in range(3):
                block = box("Cut limestone wall block", (.018*(row%2), side*(1.78+.30*col), .24+row*.43),
                            (.42, .31, .43), ("road_lime", "road_dark", "ashlar")[(row+col)%3], bevel=.027)
                block.rotation_euler.z = side * .022 * (col - 1)
        rock_band("Threshold post socket", (0, side*1.11), [(.015, .34, .26), (.165, .30, .25)], 9)
        timber("Hewn gate upright", (.04, side*1.11, .10), (-.011, side*1.11, 2.77), (.39, .39), "dark_wood")
        timber("Diagonal gate brace", (0, side*1.05, 1.81), (0, side*.59, 2.58), (.18, .18), "oak")
    timber("Carved lintel", (0, -1.34, 2.67), (0, 1.34, 2.67), (.48, .32), "dark_wood")
    for y in (-1.18, 1.18):
        ellipsoid("Gate nail", (-.251, y, 2.67), (.027, .049, .049), "road_bronze")
    emblem = cylinder("Gate seal", (-.262, 0, 2.69), (-.295, 0, 2.69), .20, .20, "road_bronze")
    emblem.rotation_euler.z += .03


def guild_bell():
    rock_band("Bell footing", (0, 0), [(.007, .42, .38), (.135, .37, .33), (.21, .27, .23)], 12)
    for x in (-.25, .25):
        for y in (-.18, .18):
            timber("Bell tower column", (x, y, .13), (x*.94, y*.92, 3.10), (.104, .108), "dark_wood")
        timber("Bell tower brace", (x, -.17, 2.12), (x, .16, 2.68), (.074, .071), "oak")
    for y in (-.19, .19):
        timber("Bell crossbeam", (-.31, y, 3.02), (.31, y, 3.02), (.098, .117), "oak")
    cylinder("Cast pewter bell", (0, 0, 2.60), (0, 0, 2.91), .212, .093, "road_bronze")
    cylinder("Rolled bell rim", (0, 0, 2.566), (0, 0, 2.621), .219, .224, "road_gold")
    ellipsoid("Bell clapper", (0, 0, 2.534), (.048, .045, .055), "road_iron")
    for side in (-1, 1):
        for index in range(5):
            plate = box("Bell shelter shakes", ((index - 2)*.230, side*.29, 3.21), (.24, .53, .056),
                        "roof_teal" if index % 2 else "roof_light", bevel=.014)
            plate.rotation_euler.x = -side * .40


def timber_canopy():
    for x in (-.94, .94):
        for y in (-.52, .52):
            timber("Canopy post", (x, y, 0), (x, y, 1.93), (.106, .10), "oak")
            timber("Corner bracket", (x, y, 1.52), (x*.69, y, 1.91), (.062, .058), "dark_wood")
        timber("Ridge support", (x, -.52, 1.94), (x, 0, 2.34), (.059, .059), "dark_wood")
        timber("Ridge support", (x, .52, 1.94), (x, 0, 2.34), (.059, .059), "dark_wood")
    timber("Ridge", (-1.08, 0, 2.31), (1.08, 0, 2.31), (.077, .078), "dark_wood")
    canopy("natural", 1.08, .64, 0, 2.36, .42)
    return [bpy.data.objects["Canvas"]]


def harbor_pallet():
    for x in (-.55, 0, .55):
        box("Oak stringer", (x, 0, .063), (.108, 1.93, .13), "dark_wood", bevel=.014)
    for row in range(10):
        y = (row - 4.5) * .193
        box("Salt-weathered deck board", (0, y, .145), (1.45, .174, .061),
            ("maple", "oak", "dark_wood", "maple")[row%4], bevel=.010)
        for x in (-.54, .54):
            ellipsoid("Blackened deck nail", (x, y, .179), (.024, .026, .012), "road_iron")


def harbor_gull():
    ellipsoid("Ivory breast", (0, 0, 0), (.061, .198, .061), "road_ivory")
    ellipsoid("White head", (0, -.137, .024), (.049, .070, .050), "road_ivory")
    cylinder("Yellow beak", (0, -.171, .024), (0, -.251, .008), .023, .004, "road_gold")
    for side in (-1, 1):
        ellipsoid("Eye", (side*.041, -.163, .042), (.014, .014, .010), "road_iron")
        wing = [(side*x, y, z) for x, y, z in (
            (.036, -.105, .019), (.237, -.114, .09), (.44, -.006, .159),
            (.587, .037, .110), (.474, .116, .083), (.247, .124, .045), (.04, .109, -.027))]
        order = tuple(range(7)) if side == 1 else tuple(reversed(range(7)))
        panel_mesh = mesh("Shaped gull wing", wing, [order], "road_ash")
        modifier = panel_mesh.modifiers.new("Thin flight feathers", "SOLIDIFY")
        modifier.thickness = .014
        for i in range(3):
            x = side*(.418 + i*.038)
            ellipsoid("Dark flight feather", (x, .074 - i*.011, .115 + i*.009),
                      (.103-i*.016, .048, .014), "road_iron")
    for i in range(4):
        ellipsoid("Tail feather", ((i-1.5)*.024, .158 + (i%2)*.012, -.013),
                  (.020,.081,.014), "road_ivory")


def cobble_pad():
    rng = Random(257)
    for row in range(5):
        for col in range(6):
            x = (col - 2.5) * .163 + .02 * ((row % 2) - .5)
            y = (row - 2) * .18
            if abs(x) > .38 and abs(y) > .31:
                continue
            stone = box("Tumbled paving stone", (x, y, -.007+rng.uniform(-.004, .004)),
                        (rng.uniform(.143, .172), rng.uniform(.159, .183), .024),
                        ("road_dark", "road_lime", "ashlar")[(row+col)%3], bevel=.008)
            stone.rotation_euler.z = rng.uniform(-.12,.12)


def garland_post():
    timber("Split garland post", (0, 0, 0), (.017, 0, .975), (.111, .111), "dark_wood")
    for z in (.045, .87, .94):
        cylinder("Copper binding", (.011, 0, z), (.011, 0, z+.03), .074, .071, "road_bronze")
    ellipsoid("Finial", (.015, 0, .993), (.069, .066, .034), "road_gold")


def rope_link():
    cylinder("Braided rope core", (-.5, 0, 0), (.5, 0, 0), .009, .009, "road_rust")
    for i in range(17):
        dx = -.47 + i*.058
        rib = cylinder("Twisted strand", (dx-.014, 0, 0), (dx+.021, 0, 0), .012, .012, "maple")
        rib.rotation_euler.y = pi*.5+.4


def pennant():
    rows, columns = 8, 10
    vertices, faces, uv = [], [], []
    for row in range(rows+1):
        for col in range(columns+1):
            u, t = col / columns, row / rows
            width = .116 * (1 - .30*t)
            vertices.append(((u-.5)*2*width, .026*sin(u*pi*2.2+t*2)*t,
                             .141 - t*.319 + .041*sin(u*pi)*t**5))
            uv.append((u, 1-t))
    for row in range(rows):
        for col in range(columns):
            a = row*(columns+1)+col
            faces.append((a+columns+1, a+columns+2, a+1, a))
    art = mesh("Cloth", vertices, faces, "road_ivory")
    y = art.data.uv_layers.new().data
    for loop in art.data.loops:
        y[loop.index].uv = uv[loop.vertex_index]
    values = []
    rough = Random(55)
    size = 96
    for j in range(size):
        for i in range(size):
            edge = min(i, size-i-1, j, size-j-1)
            shade = .68 if edge < 5 else .89
            if abs(i-size/2) + abs(j-size/2) < 19:
                shade -= .19
            shade += .068*sin(i*1.71) + .048*cos(j*1.39) + rough.random()*.045
            values.extend((shade, shade, shade, 1.0))
    fabric = pixels_texture("woven_pennant", size, size, values)
    fabric.use_backface_culling = False
    art.data.materials.clear()
    art.data.materials.append(fabric)
    return [art]


def feast_table():
    for x in (-.62, .62):
        for y in (-.28, .28):
            timber("Trestle leg", (x*1.05, y*1.13, .02), (x, y, .755), (.102, .105), "dark_wood")
        timber("Trestle cross brace", (x, -.31, .21), (x, .31, .24), (.08, .085), "oak")
    timber("Long rail", (-.63, 0, .24), (.63, 0, .24), (.075, .11), "oak")
    for row in range(4):
        y = (row-1.5)*.207
        box("Rounded table plank", (0, y, .786), (1.68, .199, .088),
            ("maple", "oak")[row%2], bevel=.016)
    for x in (-.75, .75):
        for y in (-.30, .30):
            ellipsoid("Peg in the oak", (x,y,.829), (.022, .021, .010), "road_iron")
    runner = box("WovenRunner", (0, .052, .835), (1.62, .38, .013), "road_ivory", bevel=.006)
    return [runner]


def pumpkin():
    vertices, faces = [], []
    count = 42
    for row in range(13):
        pitch = -pi*.5 + pi*row/12
        for k in range(count):
            angle = k*tau/count
            width = .121 * max(.08, cos(pitch)) * (1+.12*cos(angle*8))
            vertices.append((width*cos(angle), width*.93*sin(angle), .081+.078*sin(pitch)))
    for row in range(12):
        for k in range(count):
            a,b = row*count+k, row*count+(k+1)%count
            faces.append((a,b,b+count,a+count))
    model = mesh("Ribbed squash", vertices, faces, "road_pumpkin")
    for face in model.data.polygons:
        face.use_smooth = True
    cylinder("Curved stalk", (0,0,.146), (.026,.01,.194), .019,.014,"road_olive")


def feast_pie():
    cylinder("Turned birch tray", (0, 0, 0), (0, 0, .028), .212,.231,"maple")
    cylinder("Pie pan", (0, 0, .027), (0, 0, .079), .158,.174,"road_rust")
    ellipsoid("Baked pastry", (0, 0, .088), (.172,.172,.037),"road_crust")
    for i in range(21):
        angle = i*tau/21
        ellipsoid("Crimped crust", (.154*cos(angle), .154*sin(angle), .104), (.027,.022,.020),"road_gold")
    for x in (-.086,-.029,.029,.086):
        timber("Glazed lattice", (x,-.119,.118), (x,.119,.119), (.021,.009),"road_gold")
        timber("Glazed lattice", (-.119,x,.122), (.119,x,.126), (.021,.009),"road_gold")


def honor_board():
    rounded = [(-.81,-.88), (.81,-.88), (.81,.68), (.73,.84), (.57,.95),
               (-.57,.95), (-.73,.84), (-.81,.68)]
    panel("Oak honor frame", rounded, (-.068, .069), "dark_wood")
    panel("Bronze engraving surround", [(x*.93,z*.95) for x,z in rounded], (-.094,-.067), "road_bronze")
    page = [(-.69,-.78), (.69,-.78), (.69,.60), (.57,.72),(-.57,.72),(-.69,.60)]
    panel("Waxed parchment", page, (-.111,-.094), "road_ivory")
    medallion(0, -.117, .759, .105)


ASSEMBLIES = {
    "milepost": milepost, "road-sign": signpost, "road-lamp": road_lamp,
    "wall-lamp": wall_lamp, "split-rail": split_rail, "market-scale": weighing_scale,
    "shop-plaque": shop_plaque, "notice-board": notice_board, "beacon-board": record_board,
    "mountain-beacon": stacked_beacon, "beacon-flame": beacon_flame,
    "guild-approach": guild_approach, "guild-bell": guild_bell,
    "timber-canopy": timber_canopy, "harbor-pallet": harbor_pallet, "harbor-gull": harbor_gull,
    "outpost-paving": cobble_pad,
    "garland-post": garland_post, "rope-link": rope_link, "pennant": pennant,
    "feast-table": feast_table, "pumpkin": pumpkin, "feast-pie": feast_pie,
    "honor-board": honor_board,
}


def export(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    separated = ASSEMBLIES[name]() or []
    groups = [[obj for obj in bpy.context.scene.objects if obj not in separated], *[[obj] for obj in separated]]
    for group in groups:
        if not group or group[0].name in {"Canvas", "Cloth"}:
            continue
        bpy.ops.object.select_all(action="DESELECT")
        label = group[0].name if group[0] in separated else "Carpentry"
        bake_palette(group, name + "-" + label)
        bpy.context.view_layer.objects.active.name = label
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(OUTPUT / (name + ".glb")), export_format="GLB",
                              export_animations=False, export_image_format="JPEG", export_jpeg_quality=89)


if __name__ == "__main__":
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ASSEMBLIES
    for name in names:
        export(name)
