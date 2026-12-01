"""Build the original Hero Remote encounter and animal GLBs in Blender."""
from math import cos, pi, sin, tau
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_avatar_assets import OUTPUT, material, name_and_finish
from build_world_characters import MATERIALS, box, clear, cylinder, ellipsoid, pivot, ring
from paint_game_assets import painted_material

OUTPUT = OUTPUT / "encounters"
MATERIALS.update({
    "cream": (.91, .74, .47), "bone_white": (.75, .69, .46), "ink_black": (.045, .029, .048),
    "berry_red": (.55, .085, .055), "violet": (.28, .115, .36), "lilac": (.53, .25, .53),
    "copper_red": (.54, .19, .09), "brown": (.27, .119, .063), "pink": (.62, .22, .18),
    "mint": (.24, .61, .39), "ember": (.93, .36, .06), "navy": (.10, .18, .24),
    "ochre": (.61, .32, .09), "stone": (.34, .39, .36), "plank": (.51, .24, .10),
    "fur_gray": (.27, .20, .25), "membrane": (.35, .105, .20), "ivory": (.88, .81, .62),
    "tabby": (.68, .27, .07), "biscuit": (.66, .40, .19), "hen": (.83, .72, .52),
})


def part(name, parent, location):
    node = pivot(name, location)
    node.parent = parent
    return node


def eye(parent, x, y, z, size, iris="ink_black", sclera="cream"):
    ellipsoid("Ink eye rim", (x, y+.006, z), (size*1.21, size*.49, size*1.08), "ink_black", parent)
    ellipsoid("Eye white", (x, y-size*.15, z), (size*1.03, size*.44, size*.92), sclera, parent)
    ellipsoid("Pupil", (x + size*.19, y-size*.48, z), (size*.43, size*.20, size*.58), iris, parent)
    ellipsoid("Glint", (x-size*.06, y-size*.53, z+size*.27), (size*.15, size*.10, size*.15), "ivory", parent)


def brow(parent, x, y, z, width, tilt, shade="ink_black"):
    shape = ellipsoid("Brow", (x, y, z), (width, width*.38, width*.28), shade, parent)
    shape.rotation_euler.y = tilt


def plate(parent, x, y, z, width, height, shade, trim="brass"):
    box("Plate trim", (x, y, z), (width, .11, height), trim, parent, .043)
    box("Plate face", (x, y-.06, z), (width*.82, .055, height*.79), shade, parent, .025)
    ridge = box("Raised plate ridge", (x-width*.13, y-.10, z), (width*.49, .024, height*.11), trim, parent, .01)
    ridge.rotation_euler.y = -.37
    for side in (-1, 1):
        ellipsoid("Rivet", (x+side*width*.38, y-.095, z+height*.29), (.019, .012, .019), trim, parent)


def export(kind):
    # Consolidate meshes by joint without collapsing the animation pivots.
    joints = [obj for obj in bpy.context.scene.objects if obj.type == "EMPTY"]
    for joint in joints:
        pieces = [child for child in joint.children if child.type == "MESH"]
        if len(pieces) < 2:
            continue
        bpy.ops.object.select_all(action="DESELECT")
        for mesh in pieces:
            mesh.select_set(True)
        bpy.context.view_layer.objects.active = pieces[0]
        bpy.ops.object.join()
        pieces[0].name = f"{joint.name}Geometry"
    OUTPUT.mkdir(exist_ok=True)
    surfaces = {
        "wood": {"plank", "maple", "brown", "dark_wood"},
        "metal": {"steel", "iron", "brass", "copper_red", "ochre"},
        "cloth": {"navy", "deep_teal", "berry_red", "fur_gray", "hen"},
    }
    used_materials = {mat.name for obj in bpy.context.scene.objects if obj.type == "MESH"
                      for mat in obj.data.materials if mat}
    for name in sorted(used_materials - {"ink_black", "ivory"}):
        surface = next((surface for surface, names in surfaces.items() if name in names), "hide")
        painted_material(name, MATERIALS[name], surface)
    bpy.ops.export_scene.gltf(filepath=str(OUTPUT / f"{kind}.glb"), export_format="GLB",
                             export_animations=False)


def chest(root, mimic):
    trunk = part("Trunk", root, (0, 0, .24 if mimic else 0))
    lid = part("Lid", trunk, (0, .33, .48))
    box("Chest base", (0, 0, .10), (1.12, .73, .20), "brown", trunk, .06)
    for index in range(3):
        box("Plank", (0, -.29, .164+index*.126), (1.08, .25, .129), "plank", trunk, .025)
    for side in (-1, 1):
        box("End grain", (side*.48, .02, .285), (.14, .70, .37), "brown", trunk, .042)
        box("Corner strap", (side*.423, -.406, .264), (.103, .059, .43), "navy", trunk, .019)
        for z in (.13, .27, .40):
            ellipsoid("Brass nail", (side*.424, -.442, z), (.031, .020, .031), "brass", trunk)
        ring("Handle", (side*.555, -.015, .29), .083, .014, "brass", trunk).rotation_euler.y = pi/2
    box("Lid lip", (0, -.34, .023), (1.19, .81, .113), "brown", lid, .048)
    ellipsoid("Domed wood", (0, -.34, .074), (.58, .403, .19), "plank", lid)
    for x in (-.43, .43):
        for index in range(9):
            angle = pi*index/8
            y, z = -.34 + .407*cos(angle), .075 + .18*sin(angle)
            strap = box("Lid strap", (x, y, z), (.091, .157, .047), "navy", lid, .013)
            strap.rotation_euler.x = -.53*cos(angle) / max(.34, sin(angle))
    plate(lid, 0, -.75, .021, .22, .17, "ochre")
    ellipsoid("Keyhole", (0, -.85, .032), (.027, .015, .052), "ink_black", lid)
    if not mimic:
        return
    lid.rotation_euler.x = -.91
    ellipsoid("Open mouth", (0, 0, .46), (.51, .355, .073), "ink_black", trunk)
    ellipsoid("Tongue", (.13, -.37, .50), (.17, .29, .050), "pink", trunk)
    for index in range(6):
        x = (index-2.5)*.162
        cylinder("Ivory tooth", (x, -.68, -.015), (x+.022, -.70, -.16-.02*(index%2)),
                 .061, .007, "ivory", lid)
        cylinder("Ivory tooth", (x, -.34, .44), (x-.016, -.36, .56+.03*(index%2)),
                 .049, .006, "ivory", trunk)
    for side, label in [(-1, "R"), (1, "L")]:
        eye(lid, side*.27, -.68, .137, .091)
        arm = part("Arm"+label, trunk, (side*.51, -.01, .24))
        cylinder("Bent arm", (0, 0, 0), (side*.24, -.31, -.11), .105, .055, "violet", arm)
        ellipsoid("Paw", (side*.24, -.33, -.10), (.116, .129, .073), "lilac", arm)
        for y in (-.24, .20):
            cylinder("Claw leg", (side*.41, y, .34), (side*.58, y-.09, .085), .095, .063, "violet", root)
            ellipsoid("Claw foot", (side*.58, y-.15, .069), (.13, .15, .07), "lilac", root)


def training(root):
    torso = part("Torso", root, (0, 0, 0))
    for angle in (.16, pi/2+.10):
        runner = box("Chamfered cross stand", (0, 0, .055), (.82, .17, .11), "plank", torso, .036)
        runner.rotation_euler.z = angle
        for side in (-1, 1):
            x, y = side*.343*cos(angle), side*.343*sin(angle)
            ellipsoid("Stand nail", (x, y, .107), (.025, .023, .014), "brass", torso)
    cylinder("Post", (0, 0, .07), (0, 0, 1.60), .083, .063, "plank", torso)
    cylinder("Post socket", (0, 0, .095), (0, 0, .208), .129, .102, "brown", torso)
    ellipsoid("Patched sack", (0, -.016, 1.05), (.34, .235, .34), "ochre", torso)
    for index, shade in enumerate(("cream", "berry_red", "cream", "berry_red")):
        ellipsoid("Target", (.055, -.215-index*.015, 1.072), (.173-index*.035, .039, .176-index*.035), shade, torso)
    rng = Random(23)
    for side in (-1, 1):
        cuff = (side*.35, .015, 1.16)
        cylinder("Cuff binding", (side*.28, .013, 1.16), cuff, .082, .077, "brown", torso)
        for index in range(9):
            tip = (side*rng.uniform(.43, .61), rng.uniform(-.08, .11), rng.uniform(1.02, 1.31))
            cylinder("Frayed straw", cuff, tip, .014, .003, "cream" if index % 3 else "ochre", torso)
    for index in range(5):
        stitch = box("Sack stitch", (-.22+index*.024, -.190, .90-index*.019),
                     (.032, .025, .009), "brown", torso, .004)
        stitch.rotation_euler.y = -.57
    arm = part("ArmR", torso, (-.22, 0, 1.18))
    cylinder("Stick arm", (0, 0, 0), (-.46, 0, -.04), .056, .031, "plank", arm)
    cylinder("Bound practice grip", (-.45, -.024, -.18), (-.45, -.024, -.051), .040, .038, "brown", arm)
    ellipsoid("Practice pommel", (-.45, -.024, -.183), (.057, .042, .037), "brass", arm)
    guard = box("Carved practice crosspiece", (-.45, -.026, -.049), (.251, .073, .064), "plank", arm, .033)
    guard.rotation_euler.y = .09
    blade = box("Pale oak practice blade", (-.425, -.020, .101), (.097, .057, .302), "maple", arm, .026)
    blade.rotation_euler.y = .115
    ellipsoid("Rounded practice tip", (-.404, -.020, .246), (.045, .028, .065), "maple", arm)
    ellipsoid("Stitched head", (0, -.015, 1.58), (.24, .20, .24), "ochre", torso)
    for x, size in ((-.09, .058), (.095, .037)):
        eye(torso, x, -.185, 1.60, size)
    for index in range(5):
        ellipsoid("Stitch", (-.07+index*.034, -.185, 1.512), (.008, .014, .028), "brown", torso)
    hat = ellipsoid("Dented helmet", (.035, .008, 1.745), (.272, .226, .11), "navy", torso)
    hat.rotation_euler.y = .19
    ring("Pot rim", (.04, .006, 1.718), .224, .023, "steel", torso)
    box("Punched repair patch", (.19, -.168, 1.24), (.129, .035, .093), "berry_red", torso, .01)
    for x in (.151, .222):
        box("Patch stitches", (x, -.19, 1.244), (.014, .013, .067), "ivory", torso, .006)


def slime(root):
    body = part("Torso", root, (0, 0, 0))
    ellipsoid("Jelly", (0, 0, .44), (.65, .52, .45), "violet", body)
    for i in range(8):
        angle = tau*i/8
        ellipsoid("Drip", (.50*cos(angle), .44*sin(angle), .13), (.19, .16, .137), "lilac", body)
    ellipsoid("Grin", (.026, -.48, .37), (.21, .075, .062), "ink_black", body)
    for x, z, size in ((-.20, .59, .127), (.22, .543, .104)):
        ellipsoid("Eye mound", (x, -.38, z), (size*1.28, .16, size*1.16), "lilac", body)
        eye(body, x, -.51, z, size)
    for x in (-.073, .005, .077):
        box("Crooked tooth", (x, -.546, .405), (.039, .027, .044), "ivory", body, .007)
    ellipsoid("Jelly cheek", (.33, -.444, .421), (.12, .044, .055), "pink", body)
    ellipsoid("Jelly cheek", (-.35, -.409, .385), (.10, .049, .046), "pink", body)
    kettle = part("Kettle", body, (-.19, .04, .78))
    kettle.rotation_euler.y = -.33
    cylinder("Copper kettle", (0, 0, 0), (0, 0, .24), .29, .22, "copper_red", kettle)
    ring("Pot rim", (0, 0, .016), .284, .032, "ochre", kettle)
    ring("Pot handle", (.28, 0, .12), .089, .025, "navy", kettle).rotation_euler.y = pi/2
    ellipsoid("Pot dent", (.07, -.247, .09), (.087, .014, .034), "brown", kettle)


def fungus(root, small):
    stem = "stone" if small else "ochre"
    cap = "deep_teal" if small else "berry_red"
    ellipsoid("Stalk", (0, 0, .54), (.34, .28, .49), stem, root)
    ellipsoid("Gills", (0, -.005, .98), (.63, .49, .155), "cream", root)
    crown = ellipsoid("Cap", (.038, .025, 1.14), (.76, .54, .33), cap, root)
    crown.rotation_euler.y = -.14
    for i, (x, y, z) in enumerate([(-.44,-.24,1.24),(-.18,-.40,1.26),(.27,-.34,1.35),
                                  (.46,-.20,1.33),(-.33,.16,1.36),(.08,.08,1.45),(.40,.23,1.33)]):
        ellipsoid("Freckle", (x, y, z), (.078+(i%3)*.022, .061, .027), "mint" if small else "cream", root)
    ellipsoid("Frown", (0, -.278, .55), (.13, .037, .054), "ink_black", root)
    for side, label in [(-1, "R"), (1, "L")]:
        eye(root, side*.119, -.257, .739, .096)
        brow(root, side*.121, -.260, .847, .107, -side*.32)
        ellipsoid("Stumpy boot", (side*.19, -.074, .118), (.157, .23, .118), "brown", root)
        arm = part("Arm"+label, root, (side*.28, -.015, .65))
        cylinder("Arm", (0, 0, 0), (side*.21, -.055, -.26), .105, .066, stem, arm)
        ellipsoid("Knuckle", (side*.22, -.082, -.27), (.127, .11, .102), "cream", arm)
    if small:
        root.scale = (.87, .81, .81)
        for x, y, z in [(-.31,.15,.25),(.32,.13,.31),(.24,.23,.48)]:
            cylinder("Side shoot", (x*.72, y, z-.17), (x, y, z), .053, .042, "stone", root)
            ellipsoid("Side cap", (x, y, z), (.136, .109, .074), "mint", root)


def quadruped(root, kind):
    coat, dark, belly, bulk, length, height = {
        "boar": ("brown", "ink_black", "copper_red", 1.00, .65, .63),
        "rat": ("fur_gray", "navy", "pink", .62, .44, .33),
        "cat": ("tabby", "brown", "cream", .40, .34, .32),
        "dog": ("biscuit", "brown", "cream", .55, .40, .38),
    }[kind]
    body = part("Body", root, (0, 0, 0))
    ellipsoid("Barrel body", (0, .07, height), (.38*bulk, length, height*.54), coat, body)
    ellipsoid("Chest tuft", (0, -.26*length, height*.91), (.33*bulk, .34*length, height*.49), belly, body)
    head = part("Head", body, (0, -.61*length, height*1.16))
    head.scale = (1.12, 1.06, 1.12)
    ellipsoid("Head", (0, -.055, .02), (.34*bulk, .47*length, .31*bulk), coat, head)
    for side in (-1, 1):
        x = side*.15*bulk
        if kind == "rat":
            ellipsoid("Round ear", (side*.29*bulk, .017, .25*bulk), (.136*bulk, .059, .172*bulk), dark, head)
            ellipsoid("Ear lining", (side*.30*bulk, -.029, .26*bulk), (.10*bulk, .028, .124*bulk), "pink", head)
        elif kind == "dog":
            ear = ellipsoid("Floppy ear", (side*.31*bulk, -.020, .037), (.116*bulk,.151*bulk,.27*bulk), dark, head)
            ear.rotation_euler.y = side*.35
        else:
            cylinder("Ear", (side*.22*bulk, .018, .16*bulk), (side*.38*bulk, .038, .47*bulk),
                     .123*bulk, .017, dark, head)
        eye(head, x, -.36*length-.04, .106*bulk, .112*bulk)
        if kind == "boar":
            cylinder("Tusk", (side*.20, -.42, -.13), (side*.33, -.50, .065), .072, .011, "ivory", head)
            brow(head, x, -.37*length-.042, .224*bulk, .117, -side*.27)
        elif kind == "rat":
            box("Incisor", (side*.034, -.52*length, -.118), (.055,.050,.069), "ivory", head, .012)
            for i in range(2):
                cylinder("Bent whisker", (side*.07, -.27, -.044+i*.03),
                         (side*(.16+i*.027), -.30, -.07+i*.063), .007, .002, "ivory", head)
        elif kind == "cat":
            for i in range(2):
                cylinder("Whisker", (x, -.47*length, -.03+i*.018),
                         (side*.23, -.48*length, -.029+i*.025), .006,.002,"ivory", head)
    ellipsoid("Muzzle", (0, -.405*length, -.087*bulk), (.23*bulk, .28*length, .149*bulk), belly, head)
    ellipsoid("Nose", (0, -.67*length, -.069*bulk), (.127*bulk, .079, .073*bulk),
              "pink" if kind in ("boar", "rat") else "ink_black", head)
    if kind == "dog":
        ellipsoid("Tongue", (.023, -.56*length, -.13*bulk), (.035,.057,.043), "pink", head)
        ellipsoid("Collar", (0, -.26*length, height*1.04), (.195,.12,.209), "deep_teal", body)
        ellipsoid("Collar bell", (0, -.34*length, height*.66), (.052,.045,.05), "brass", body)
    if kind == "boar":
        for i in range(5):
            y = -.28 + .17*i
            cylinder("Bristle crest", (0,y,.88), (0,y+.095,1.16-.035*i), .098, .005, dark, body)
    if kind == "cat":
        for i in range(3):
            ellipsoid("Tabby stripe", (0, -.12+.16*i, height*1.43), (.098,.04,.043), dark, body)
    for row, y in (("Front", -.48*length), ("Rear", .62*length)):
        for side, label in [(-1, "R"), (1, "L")]:
            leg = part(row+label, body, (side*.252*bulk, y, height*.78))
            cylinder("Leg", (0, 0, .019), (0, .014, .06-height*.78),
                     .13*bulk, .085*bulk, coat, leg)
            ellipsoid("Paw", (0, -.040, .056-height*.78), (.115*bulk, .117*bulk, .056), dark, leg)
    tail = part("Tail", body, (0, .935*length, height*1.03))
    curve = {"boar": [(0,.17,.10),(.06,.21,.18),(.12,.14,.21)], "rat": [(0,.21,-.16),(.13,.45,-.22),(.30,.55,-.15)],
             "cat": [(0,.15,.15),(0,.19,.31),(.054,.12,.39)], "dog": [(0,.14,.11),(0,.22,.27),(.05,.16,.36)]}[kind]
    for i, (a, b) in enumerate(zip([(0,0,0)]+curve, curve)):
        width = (.061-i*.014)*(.77 if kind in ("cat", "rat") else 1)
        cylinder("Tail segment", a, b, width, width*.69, "pink" if kind=="rat" else dark, tail)
        ellipsoid("Tail joint", b, (width*.70,)*3, "pink" if kind=="rat" else dark, tail)


def chicken(root):
    body = part("Body", root, (0, 0, 0))
    ellipsoid("Hen body", (0, .017, .312), (.214,.252,.174), "hen", body)
    head = part("Head", body, (0,-.164,.421))
    head.scale = (1.15, 1, 1.08)
    ellipsoid("Head", (0, -.024, .11), (.104,.103,.121), "hen", head)
    for i in range(3):
        ellipsoid("Comb", (0,-.048+.045*i,.215-.011*i), (.037,.035,.062-.009*i), "berry_red", head)
    for side, label in [(-1, "R"), (1, "L")]:
        eye(head, side*.060, -.106, .135, .039)
        ellipsoid("Wattle", (side*.029,-.096,.050), (.031,.029,.043), "berry_red", head)
        ellipsoid("Wing", (side*.164,.016,.324), (.075,.162,.106), "biscuit", body)
        leg = part("Leg"+label, body, (side*.064,.025,.247))
        cylinder("Shank", (0,0,0), (0,0,-.213), .023,.022,"ochre",leg)
        for x in (-.043, 0, .043):
            cylinder("Toe", (0,0,-.211), (x,-.075,-.232), .016,.006,"ochre",leg)
    cylinder("Beak", (0,-.108,.103),(0,-.201,.088), .047,.004,"ember",head)
    tail = part("Tail", body, (0,.175,.368))
    for x in (-.068,0,.068):
        cylinder("Tail feather", (x,0,0),(x*1.25,.175,.15-abs(x)*.50), .058,.013,"biscuit",tail)


def bat(root):
    body = part("Body", root, (0, 0, .93))
    ellipsoid("Body", (0, 0, 0), (.22,.18,.26), "fur_gray", body)
    ellipsoid("Head", (0,-.126,.132), (.231,.155,.174), "violet", body)
    ellipsoid("Nose", (0,-.286,.088), (.075,.035,.041), "pink", body)
    for side, label in [(-1, "R"), (1, "L")]:
        eye(body, side*.093,-.245,.160,.063)
        cylinder("Flared ear", (side*.14,-.086,.22),(side*.22,-.038,.48), .103,.011,"violet",body)
        cylinder("Fang", (side*.068,-.250,.034),(side*.078,-.281,-.059), .032,.005,"ivory",body)
        wing = part("Wing"+label, body, (side*.144,0,.026))
        elbow = (side*.42,-.075,.12)
        web = [(side*.94,.19,.034),(side*.53,.18,-.03),(side*.56,.43,-.114),
               (side*.29,.28,-.077),(side*.18,.43,-.151),(0,.14,-.128)]
        mesh = bpy.data.meshes.new("Scalloped membrane")
        mesh.from_pydata([(0,0,0), elbow]+web, [], [(1,i,i+1) for i in range(2,7)]+[(0,1,7)])
        uv = mesh.uv_layers.new()
        for loop in mesh.loops:
            point = mesh.vertices[loop.vertex_index].co
            uv.data[loop.index].uv = (abs(point.x), .14 + point.y * 1.8)
        sheet = bpy.data.objects.new("Membrane", mesh)
        bpy.context.collection.objects.link(sheet)
        name_and_finish(sheet, "Membrane", "membrane", wing)
        material("membrane").use_backface_culling = False
        cylinder("Wing arm", (0,0,0), elbow, .057,.028,"fur_gray",wing)
        for tip in web[::2]:
            cylinder("Wing finger", elbow, tip, .027,.007,"violet",wing)


def crawler(root):
    body = part("Body", root, (0,0,0))
    ellipsoid("Abdomen", (0,.26,.392), (.37,.50,.321), "navy", body)
    ellipsoid("Voice box", (0,-.26,.307), (.29,.26,.221), "violet", body)
    plate(body, 0, .202, .663, .41, .23, "ochre")
    for i in range(3):
        box("Archive folio", (0,.31+i*.061,.624+i*.022), (.46-i*.046,.30,.05),
            ["brown","cream","deep_teal"][i], body, .012)
    for side, label in [(-1, "R"), (1, "L")]:
        for i in range(2):
            eye(body, side*(.107+.105*i),-.463+.047*i,.387+.014*i,.066-i*.016)
        brow(body, side*.110, -.462, .489, .10, -side*.31, "navy")
        cylinder("Mandible", (side*.154,-.397,.24),(side*.11,-.58,.117), .082,.018,"ochre",body)
        for i in range(4):
            y = -.23+i*.178
            leg = part("Spider"+label+str(i), body, (side*.183,y,.31))
            knee = (side*(.42 if i in (1,2) else .34),.085*i-.11,.16)
            foot = (side*(.61 if i in (1,2) else .54),.23*i-.37,-.293)
            cylinder("Thigh", (0,0,0), knee,.067,.046,"violet",leg)
            ellipsoid("Joint",knee,(.063,.059,.060),"ochre",leg)
            cylinder("Shin",knee,foot,.052,.021,"navy",leg)


# Shape and props are authored per encounter so that bosses read at gameplay zoom.
BIPEDS = {
    "dungeon": ("deep_teal", "bone_white", .91, .97),
    "boss": ("violet", "brass", 1.16, 1.02),
    "seal_guard": ("copper_red", "stone", 1.24, .87),
    "warden": ("deep_teal", "mint", .91, 1.06),
    "overseer": ("navy", "lilac", 1.03, 1.04),
    "dwarf_guard": ("brown", "brass", 1.21, .86),
    "forge_sentinel": ("navy", "ember", 1.31, .96),
    "bastion_captain": ("berry_red", "brass", 1.08, 1.03),
    "furnace_keeper": ("copper_red", "ember", 1.13, 1.04),
    "fortress_castellan": ("navy", "ochre", 1.45, 1.12),
}


def biped(root, kind):
    coat, trim, width, height = BIPEDS[kind]
    root.scale.z = height
    skull = kind == "dungeon"
    living = kind in ("boss", "dwarf_guard", "bastion_captain", "warden")
    armored = not skull and kind != "warden"
    face = ("bone_white" if skull else "mint" if kind == "warden" else
            "nose" if living else "stone" if kind == "seal_guard" else "iron")
    body = part("Torso", root, (0, 0, 0))
    ellipsoid("Coat", (0, .018, .99), (.30*width, .194, .329), coat, body)
    ellipsoid("Hip guard", (0, .020, .73), (.236*width, .164, .144), coat, body)
    ellipsoid("Belt", (0, -.011, .795), (.258*width, .184, .059), "brown", body)
    plate(body, 0, -.171, .792, .135, .101, trim)
    if armored:
        plate(body, 0, -.165, 1.08, .39*width, .296, coat, trim)
        ellipsoid("Breastplate badge", (.037,-.278,1.108), (.061,.019,.080), trim, body)
        if kind == "seal_guard":
            ellipsoid("Broken wax seal", (-.043, -.279, 1.058), (.128, .038, .112), "berry_red", body)
            box("Stamp", (-.043, -.317, 1.062), (.115, .022, .057), "ochre", body, .015)
        elif kind in ("forge_sentinel", "furnace_keeper"):
            for index in range(5):
                vent = box("Firebox vent", ((index-2)*.050, -.277, 1.005),
                           (.024, .03, .092 - abs(index-2)*.012), "ember", body, .005)
                vent.rotation_euler.y = .11 * (index-2)
        elif kind in ("bastion_captain", "fortress_castellan"):
            for side in (-1, 1):
                box("Heavy coat flap", (side*.124,-.133,.672), (.21,.10,.18), trim, body, .027)
    elif skull:
        for i in range(3):
            ellipsoid("Rib", (0, -.155, .94+i*.079), ((.221-i*.014)*width, .069, .029), trim, body)
        band = box("Inventory tag", (.157,-.219,.995), (.097,.031,.151), "cream", body, .013)
        band.rotation_euler.y = -.27
    else:
        for side in (-1, 1):
            lapel = ellipsoid("Lapel", (side*.12,-.167,1.11), (.063,.053,.201), trim, body)
            lapel.rotation_euler.y = side*.27
            tails = box("Weighted robe tail", (side*.172,.043,.679), (.151,.281,.286), coat, body, .039)
            tails.rotation_euler.y = side*.18
    if kind in ("boss", "overseer"):
        for index in range(3):
            ribbon = box("Overdue notice", (.113-index*.064, -.171, .721),
                         (.065, .043, .141+index*.023), "cream", body, .008)
            ribbon.rotation_euler.y = -.22 + index*.18
    head = part("Head", body, (0, -.029, 1.52))
    head.scale = (1.12, 1.05, 1.11)
    ellipsoid("Head", (0,0,.027), (.235*width,.189,.233), face, head)
    ellipsoid("Chin", (0,-.061,-.102), (.161*width,.139,.098), face, head)
    if living:
        ellipsoid("Nose", (.021,-.186,-.012), (.105,.126,.079), face, head)
        ellipsoid("Smirk", (.034,-.179,-.086), (.091,.035,.034), "ink_black", head)
        ellipsoid("Cheek", (-.104,-.165,-.037), (.077,.063,.053), "rosy", head)
        if kind == "dwarf_guard":
            for i in range(5):
                cylinder("Beard braid", ((i-2)*.054,-.115,-.087),
                         ((i-2)*.036,-.142,-.24+.02*abs(i-2)), .061, .018, "auburn", head)
            box("Beard cuff", (0,-.147,-.205), (.074,.08,.039), "brass", head, .009)
    elif skull:
        ellipsoid("Jaw seam", (0,-.183,-.102), (.133,.027,.053), "ink_black", head)
        for i in range(5):
            box("Wonky tooth", ((i-2)*.046,-.210,-.074+(.011 if i%2 else 0)),
                (.038,.027,.058),"ivory",head,.008)
    else:
        box("Grille", (0,-.174,-.083), (.31*width,.093,.137), "navy",head,.027)
        for i in range(5):
            box("Grille slot", ((i-2)*.048,-.226,-.085), (.027,.023,.093), trim,head,.007)
    for side, label in [(-1, "R"), (1, "L")]:
        x = side*.102*width
        if not living:
            ellipsoid("Eye socket", (x,-.173,.063), (.079,.040,.064), "ink_black", head)
        eye(head, x, -.201 if living else -.209, .050+side*.008, .069 if living else .051,
            sclera="cream" if living or skull else trim)
        brow(head, x,-.181,.127,.096,-side*.33, "brown" if living else "navy")
        if living:
            ellipsoid("Ear", (side*.216*width, .005, .015), (.073,.060,.081),face,head)
        arm = part("Arm"+label, body, (side*.34*width, .006, 1.19))
        shoulder = ellipsoid("Shoulder", (side*.025,0,-.035), (.153*width,.16,.131),
                             trim if armored else coat,arm)
        shoulder.rotation_euler.y = side*.24
        cylinder("Sleeve", (0,0,-.049),(side*.057,-.016,-.322),
                 .112 if not skull else .063,.083 if not skull else .041,coat if not skull else trim,arm)
        ellipsoid("Hand", (side*.057,-.025,-.345), (.092,.091,.105),face,arm)
        leg = part("Leg"+label, root, (side*.144*width, .022, .66))
        shin = part("Shin"+label, leg, (0, 0, -.29))
        foot = part("Foot"+label, shin, (0, 0, -.267))
        cylinder("Thigh", (0,0,.033),(0,0,-.294),.110 if not skull else .052,
                 .086 if not skull else .041,coat if not skull else trim,leg)
        cylinder("Shin", (0,0,.013),(0,0,-.278),.095 if not skull else .049,
                 .075 if not skull else .041,coat if not skull else trim,shin)
        ellipsoid("Kneecap", (0,-.032,-.024), (.107,.100,.095), trim, shin)
        ellipsoid("Boot", (0,-.073,-.022), (.117*width,.188,.082), "navy" if armored else "brown", foot)
        box("Toe cap", (0,-.154,-.035), (.189*width,.164,.095), trim,foot,.032)
    headwear(head, kind, coat, trim, width)
    equipment(kind, coat, trim)


def headwear(head, kind, coat, trim, width):
    if kind == "warden":
        ellipsoid("Hood", (0,.043,.137), (.252,.212,.22), coat,head)
        ring("Hood seam", (0,-.143,.088), .196, .019, trim, head, True)
        return
    if kind == "overseer":
        cylinder("Pointed crown", (0,.015,.156),(.045,.03,.435),.263,.129,coat,head)
        for i in range(5):
            cylinder("Crown point", ((i-2)*.094,-.135,.212),((i-2)*.108,-.154,.378+(i%2)*.061),
                     .054,.009,trim,head)
        return
    helmet = part("Helmet", head, (0, .027, .158))
    helmet.rotation_euler.y = -.21 if kind == "dungeon" else .065
    ellipsoid("Helmet dome", (0,0,.076), (.263*width,.209,.173),"navy" if kind != "seal_guard" else coat,helmet)
    ellipsoid("Helmet brim", (0,-.046,.027), (.276*width,.237,.043),trim,helmet)
    if kind in ("boss", "bastion_captain"):
        for i in range(4):
            cylinder("Quill crest", (0,.066+.041*i,.13),(0,.079+.073*i,.36-.032*i),.057,.011,
                     "berry_red" if kind=="boss" else "cream",helmet)
    elif kind in ("fortress_castellan", "dwarf_guard", "forge_sentinel"):
        for side in (-1, 1):
            x = side*.204*width
            cylinder("Ceremonial horn", (x,.02,.079),(x+side*.112,.034,.18),.084,.050,trim,helmet)
            cylinder("Horn tip", (x+side*.112,.034,.18),(x+side*.15,.079,.31),.050,.008,"ivory",helmet)
    elif kind == "furnace_keeper":
        cylinder("Chimney", (0, .032,.15),(0,.032,.35),.154,.115,"navy",helmet)
        ring("Chimney collar", (0,.032,.339),.118,.027,trim,helmet)


def equipment(kind, coat, trim):
    right = bpy.data.objects["ArmR"]
    left = bpy.data.objects["ArmL"]
    if kind in ("boss", "dungeon", "overseer"):
        plate(left,.052,-.145,-.33,.29,.35,"plank")
        box("Duty papers", (.052,-.223,-.312), (.193,.028,.237),"cream",left,.012)
        for i in range(3):
            box("Roster line", (.049,-.241,-.246-i*.056),(.124,.012,.013),"ink_black",left,.003)
        left.rotation_euler.x = -.34
    if kind in ("dwarf_guard", "bastion_captain", "fortress_castellan"):
        scale = 1.27 if kind=="fortress_castellan" else 1.0
        plate(left,.082,-.12,-.28,.39*scale,.53*scale,coat,trim)
        ellipsoid("Shield boss", (.082,-.227,-.255), (.095,.064,.091),trim,left)
        left.rotation_euler.x = -.24
    if kind in ("boss", "forge_sentinel", "dwarf_guard", "overseer"):
        grip = part("HammerGrip", right, (-.057, -.038, -.345))
        grip.rotation_euler = (pi * .45, 0, -.22)
        reach = .70 if kind == "forge_sentinel" else .57
        cylinder("Handle", (0, 0, -.135), (0, 0, reach-.035), .038, .036, "plank", grip)
        box("Stamp head" if kind == "boss" else "Hammer head", (0, 0, reach),
            (.28,.23,.19), trim, grip, .039)
        box("Hammer iron", (0, 0, reach+.055), (.212,.205,.123), coat, grip, .030)
    elif kind in ("warden", "furnace_keeper"):
        grip = part("StaffGrip", right, (-.057, -.040, -.345))
        grip.rotation_euler = (pi * .15, -.18, 0)
        cylinder("Staff", (0, 0, -.475), (0, 0, 1.035), .041, .037, "brown", grip)
        ring("Lantern cage", (0, 0, 1.005), .148, .023, trim, grip, True)
        ellipsoid("Lantern stone", (0, .004, 1.005), (.097,.084,.139), trim, grip)
    elif kind in ("bastion_captain", "fortress_castellan", "dungeon"):
        grip = part("SwordGrip", right, (-.057, -.038, -.345))
        grip.rotation_euler = (pi / 2, 0, -.22)
        cylinder("Hilt", (0, 0, -.151), (0, 0, .136), .049, .045, "brown", grip)
        box("Cross guard", (0, 0, .147), (.292,.098,.079), trim, grip, .025)
        box("Broad blade", (0, -.001, .434), (.146,.080,.55), "steel", grip, .026)
        cylinder("Blade tip", (0, -.001, .682), (0, -.001, .831), .083,.004, "steel", grip)
    if kind != "seal_guard":
        right.rotation_euler.x = -.11


def build(kind):
    clear()
    root = pivot("Model", (0, 0, 0))
    if kind in BIPEDS:
        biped(root, kind)
    elif kind in ("boar", "rat", "cat", "dog"):
        quadruped(root, kind)
    elif kind in ("fungus", "sporeling"):
        fungus(root, kind == "sporeling")
    elif kind in ("chest", "mimic"):
        chest(root, kind == "mimic")
    else:
        {"chicken": chicken, "training": training, "bat": bat, "crawler": crawler, "forest": slime}[kind](root)
    export(kind)


if __name__ == "__main__":
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else (*BIPEDS, "boar", "rat", "cat", "dog", "chicken", "fungus", "sporeling",
                 "chest", "mimic", "training", "bat", "crawler", "forest")
    for kind in names:
        build(kind)
