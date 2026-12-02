"""Generate the regional encounter models and their Godot pose registry."""

import sys
from math import cos, pi, sin, tau
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]

import bpy

from hero_remote.monster_roster import MONSTERS
from build_encounter_assets import (MATERIALS, bat, biped, box, clear, cylinder, ellipsoid,
                                    export, eye, fungus, part, pivot, quadruped, ring)

REGIONAL_VARIANTS = {
    "lantern_beetle": ("flint_beetle", "lantern", (.16,.23,.21), (.23,.36,.28), (.82,.76,.29), (.89,.91,.84)),
    "sedge_crab": ("shale_crab", "pincer", (.34,.41,.22), (.27,.32,.16), (.73,.63,.28), (1.12,.92,.86)),
    "pebble_frog": ("reed_toad", "pebbles", (.35,.38,.33), (.49,.53,.46), (.67,.63,.47), (.97,.94,.86)),
    "resin_slug": ("mud_slug", "crystals", (.39,.225,.11), (.66,.37,.14), (.90,.62,.28), (1.04,.99,1.09)),
    "ore_scarab": ("flint_beetle", "ore", (.31,.32,.37), (.18,.22,.27), (.76,.49,.24), (1.03,.93,.98)),
    "cellar_tick": ("silt_crawler", "tick", (.24,.13,.18), (.38,.19,.24), (.50,.25,.27), (.94,1.13,1.02)),
    "salt_jelly": ("pollen_slug", "crystals", (.48,.57,.62), (.60,.70,.70), (.84,.83,.71), (.89,1.13,1.18)),
    "folio_guard": ("ossuary_sentry", "folio", (.28,.23,.16), (.39,.31,.19), (.68,.55,.28), (1.08,.98,.99)),
}


def shades(body, accent, pale):
    MATERIALS.update({"region_skin": body, "region_accent": accent, "region_pale": pale})


QUADRUPEDS = {
    "burrow_marten": ("rat", (.35, .18, .10), (.18, .083, .054), (.80, .67, .41), (.85, 1.19, .91)),
    "thorn_hare": ("rat", (.60, .48, .37), (.25, .21, .19), (.88, .79, .60), (.90, .84, 1.12)),
    "moss_boar": ("boar", (.25, .32, .18), (.15, .19, .13), (.44, .39, .22), (1.15, .99, 1.04)),
    "bramble_boar": ("boar", (.46, .205, .17), (.22, .095, .085), (.59, .40, .25), (.90, 1.21, .91)),
}

# Each family changes anatomy, not just the material on the animation rig.
MAMMALS = {
    "bark_stag": ((.42,.255,.12), (.19,.12,.07), (.75,.62,.37), .24,.61,.93,.50,.25,.24),
    "night_wolf": ((.26,.30,.35), (.095,.13,.19), (.57,.61,.63), .24,.53,.66,.27,.28,.41),
    "orchard_fox": ((.69,.28,.092), (.17,.101,.065), (.91,.75,.53), .155,.44,.48,.22,.25,.56),
    "slag_hound": ((.16,.18,.22), (.104,.089,.08), (.72,.30,.11), .30,.54,.68,.30,.27,.38),
    "iron_jackal": ((.20,.28,.32), (.104,.132,.15), (.62,.43,.23), .187,.56,.68,.24,.32,.48),
    "root_badger": ((.29,.28,.26), (.089,.079,.074), (.77,.72,.63), .28,.49,.32,.15,.24,.25),
    "river_otter": ((.36,.258,.185), (.16,.108,.075), (.70,.56,.37), .21,.54,.31,.15,.20,.65),
    "hedge_porcupine": ((.38,.27,.15), (.17,.121,.086), (.73,.58,.32), .27,.43,.32,.14,.21,.24),
}


def mammal(root, kind):
    skin, dark, pale, width, length, height, neck, muzzle, tail_length = MAMMALS[kind]
    shades(skin, dark, pale)
    deer = kind == "bark_stag"
    canid = kind in {"night_wolf", "orchard_fox", "slag_hound", "iron_jackal"}
    pointed = deer or canid
    body = part("Body", root, (0, 0, 0))
    ellipsoid("Rib cage", (0, -.02, height), (width,length,.82*width), "region_skin", body)
    ellipsoid("Shoulders", (0, -.32*length, height+.035), (width*.91,.38*length,width*.98), "region_skin", body)
    ellipsoid("Haunch", (0, .58*length, height-.038), (width*.91,.44*length,width*.71), "region_skin", body)
    head_pos = (0, -.58*length-.10, height+neck)
    cylinder("Raised neck", (0,-.33*length,height+.035), head_pos, .70*width,.47*width, "region_skin", body)
    head = part("Head", body, head_pos)
    head_width = max(.104, .57*width)
    ellipsoid("Skull", (0,-.035,0), (head_width,.132,.75*head_width), "region_skin", head)
    cylinder("Tapered muzzle", (0,-.086,-.022), (0,-muzzle,-.080), .70*head_width,.43*head_width, "region_pale", head)
    ellipsoid("Nose", (0,-muzzle-.015,-.072), (.48*head_width,.052,.042), "region_accent", head)
    ear_height = .24 if kind in {"orchard_fox", "iron_jackal"} else .18 if pointed else .075
    for side, label in ((-1, "R"), (1, "L")):
        x = side * head_width * .74
        eye(head, x, -.135, .026, head_width*.27)
        ear = ellipsoid("Ear", (x+side*.04, .031, ear_height*.67),
                        (.35*head_width,.026,ear_height*.62), "region_accent", head)
        ear.rotation_euler.y = side*(.65 if deer else .29)
        if deer:
            branch = (side*.30,.035,.43)
            main = [(x,.022,.061), (side*.19,.074,.25), branch, (side*.45,.14,.61)]
            for index, (start, end) in enumerate(zip(main, main[1:])):
                cylinder("Antler beam", start, end, .052-.012*index, .031-.011*index, "region_pale", head)
            for start, tip in ((main[1], (side*.19,-.116,.41)), (branch, (side*.33,-.12,.57)),
                               (branch, (side*.29,.14,.66))):
                cylinder("Antler tine", start, tip, .024,.005, "region_pale", head)
        elif kind == "root_badger":
            cylinder("Dark facial stripe", (side*.10,.033,.086), (side*.047,-.23,-.021),
                     .056,.027, "region_accent", head)
            ellipsoid("Cream crown", (side*.053,-.06,.07), (.052,.123,.064), "region_pale", head)
        if kind in {"iron_jackal", "slag_hound"}:
            for i in range(3):
                box("Forged shoulder plate", (side*.83*width,-.22+i*.16,height+.16),
                    (.09,.146,.21), "region_accent", body, .025)
                ellipsoid("Hot rivet", (side*width,-.269+i*.16,height+.19), (.021,.026,.024), "region_pale", body)
        for position, sign in (("Front", -1), ("Rear", 1)):
            leg_height = height - .13
            leg = part(position+label, body, (side*width*.72, sign*length*.63, leg_height))
            knee = (side*.035, sign*.10, -leg_height*.47)
            foot = (side*.022, -sign*.018, .064-leg_height)
            thickness = .067 if deer else width*.29
            cylinder("Upper leg", (0,0,0), knee, thickness, .54*thickness, "region_skin", leg)
            cylinder("Lower leg", knee, foot, .62*thickness, .43*thickness, "region_accent", leg)
            box("Cloven hoof" if deer else "Paw", (foot[0],foot[1]-.024,foot[2]-.018),
                (.093,.126,.077) if deer else (.132,.158,.082), "region_accent", leg, .023)
    tail = part("Tail", body, (0, length*.90, height+.04))
    tail_width = .104 if kind == "orchard_fox" else min(.089, width*.34)
    cylinder("Tail", (0,0,0), (.059,tail_length,-.086 if not deer else .18),
             tail_width,.018, "region_skin", tail)
    if kind in {"orchard_fox", "bark_stag"}:
        ellipsoid("Tail flash", (.049,.82*tail_length,.076 if deer else -.057),
                  (.062,.28*tail_length,.059), "region_pale", tail)
    if kind == "hedge_porcupine":
        for row in range(5):
            for spine in range(-3, 4):
                x, y = spine*.054, -.12+.103*row
                cylinder("Fanned quill", (x,y,height+.16), (x*1.98,y+.27,height+.39-.045*abs(spine)),
                         .024,.004,"region_pale" if row % 2 else "region_accent", body)


def lizard(root, kind):
    salamander = kind == "furnace_salamander"
    shades((.21,.17,.145) if salamander else (.43,.43,.26),
           (.86,.28,.075) if salamander else (.21,.34,.23), (.79,.58,.24))
    body = part("Body", root, (0,0,0))
    ellipsoid("Long trunk", (0,.10,.205), (.235,.55,.17), "region_skin", body)
    ellipsoid("Flattened reptile head", (0,-.42,.22), (.182,.237,.108), "region_skin", body)
    tail = part("Tail", body, (0,.48,.20))
    cylinder("Muscular tail", (0,0,0), (.12,.45,-.07), .136,.072,"region_skin",tail)
    cylinder("Tapered tail tip", (.12,.45,-.07), (.35,.79,-.12), .073,.008,"region_accent",tail)
    for side,label in ((-1,"R"),(1,"L")):
        eye(body, side*.112,-.535,.266,.044)
        for i in range(5):
            ellipsoid("Dorsal spot", (side*.115,-.28+.15*i,.35),(.042,.067,.028),"region_accent",body)
        for name,y in (("Front",-.27),("Rear",.38)):
            leg = part(name+label,body,(side*.17,y,.19))
            elbow = (side*.18,.105,-.075)
            foot = (side*.27,-.03,-.151)
            cylinder("Stretched leg",(0,0,0),elbow,.068,.038,"region_skin",leg)
            cylinder("Shin",elbow,foot,.045,.024,"region_skin",leg)
            for i in range(4):
                cylinder("Splayed toe",foot,(foot[0]+side*.025*i,foot[1]-.135+i*.011,-.174),
                         .015,.009,"region_pale",leg)


def invertebrate(root, kind):
    body = part("Body", root, (0,0,.88 if kind.endswith("moth") else 0))
    if kind.endswith("moth"):
        ink = kind == "ink_moth"
        shades((.21,.19,.29) if ink else (.44,.39,.31), (.10,.10,.15), (.63,.63,.77) if ink else (.82,.79,.64))
        ellipsoid("Furry moth body",(0,0,0),(.108,.28,.106),"region_skin",body)
        for side,label in ((-1,"R"),(1,"L")):
            wing = part("Wing"+label,body,(side*.075,.035,.035))
            for sweep, y, breadth in ((.32,-.11,.39),(.25,.19,.28)):
                ellipsoid("Outer wing",(side*sweep,y,0),(breadth,.218,.035),"region_pale",wing)
                ellipsoid("Wing band",(side*(sweep+.08),y,.027),(breadth*.57,.137,.017),"region_skin",wing)
                ellipsoid("Wing eye",(side*(sweep+.15),y,.044),(.093,.077,.012),"region_accent",wing)
            cylinder("Feathered antenna",(side*.063,-.17,.042),(side*.18,-.35,.24),.022,.006,"region_pale",body)
    elif kind == "windfall_grub":
        shades((.83,.66,.40),(.38,.24,.12),(.94,.78,.49))
        for i in range(7):
            x, y, z = .13*sin(i*.50), .52-i*.17, .155+.014*i
            ellipsoid("Cream larva segment",(x,y,z),(.17,.18,.159),"region_skin" if i % 2 else "region_pale",body)
            for side in (-1,1):
                ellipsoid("Stubby proleg",(x+side*.14,y,.046),(.058,.065,.045),"region_skin",body)
        ellipsoid("Brown head capsule",(0,-.64,.22),(.146,.159,.139),"region_accent",body)
    else:
        shades((.26,.33,.29),(.15,.21,.21),(.92,.85,.65))
        for side in (-1,1):
            valve = ellipsoid("Mussel valve",(side*.21,.10,.34),(.24,.57,.26),"region_skin",body)
            valve.rotation_euler.y = side*.54
            for i in range(4):
                ellipsoid("Valve growth ridge",(side*(.285+.014*i),-.17+.12*i,.42+.013*i),
                          (.135,.053,.068),"region_accent",body)
        ellipsoid("Hinge",(0,.37,.18),(.28,.22,.12),"region_accent",body)
        ellipsoid("Exposed pearl",(0,-.12,.32),(.115,.115,.112),"region_pale",body)


def quadruped_variant(root, kind):
    base, body, accent, pale, scale = QUADRUPEDS[kind]
    shades(body, accent, pale)
    # Keep the active leg/socket names and replace the fur, contour and ornaments.
    material_slots = ("fur_gray", "navy", "pink") if base == "rat" else (
        ("brown", "copper_red", "ivory") if base == "boar" else ("tabby", "brown", "cream"))
    MATERIALS.update(zip(material_slots, (body, accent, pale)))
    quadruped(root, base)
    root.scale = scale
    torso = bpy.data.objects["Body"]
    head = bpy.data.objects["Head"]
    tail = bpy.data.objects["Tail"]
    if kind == "thorn_hare":
        for piece in tuple(head.children):
            if piece.name.startswith(("Round ear", "Ear lining", "Bent whisker")):
                bpy.data.objects.remove(piece, do_unlink=True)
        for side in (-1, 1):
            ear = ellipsoid("Long upright ear", (side * .115, .017, .28), (.064, .043, .24), "region_skin", head)
            ear.rotation_euler.y = side * .23
            inset = ellipsoid("Ear velvet", (side * .147, -.021, .29), (.035, .010, .177), "region_pale", head)
            inset.rotation_euler.y = side * .23
        tail.scale = (.65, .21, .25)
        ellipsoid("Cotton tail", (0, .11, .048), (.105, .14, .099), "region_pale", tail)
    elif kind in {"orchard_fox", "night_wolf", "river_otter", "burrow_marten"}:
        head.scale.y *= 1.23
        for piece in tuple(tail.children):
            bpy.data.objects.remove(piece, do_unlink=True)
        width = .122 if kind == "orchard_fox" else .092
        length = .64 if kind == "river_otter" else .48
        cylinder("Tapered bushy tail", (0, 0, 0), (.08, length * .70, .11), .055, width, "region_skin", tail)
        cylinder("Tail tip", (.08, length * .70, .11), (.13, length, .19), width, .013, "region_pale", tail)
        for side in (-1, 1):
            ellipsoid("Bright cheek", (side*.107, -.146, -.048), (.089, .09, .09), "region_pale", head)
    else:
        for index in range(5):
            y = -.27 + index * .15
            for side in (-1, 1):
                cylinder("Back ridge", (side * .142, y, .78 if base == "boar" else .49),
                         (side * .22, y + .035, .97 if base == "boar" else .67), .072, .013,
                         "region_accent", torso)
        if kind == "slag_hound":
            for side in (-1, 1):
                box("Hot ear guard", (side * .12, -.042, .13), (.055, .11, .20), "ember", head, .028)
            box("Reinforced jaw", (0, -.14, -.061), (.28, .18, .092), "navy", head, .035)


def slug(root, mud=False):
    shades((.30, .22, .16) if mud else (.70, .43, .12),
           (.37, .53, .36) if mud else (.92, .67, .22), (.76, .69, .45))
    body = part("Torso", root, (0, 0, 0))
    ellipsoid("Creeping mantle", (.018, .02, .26), (.43, .72, .26), "region_skin", body)
    ellipsoid("Broad wet foot", (0, -.03, .095), (.48, .74, .098), "region_accent", body)
    ellipsoid("Raised face", (0, -.46, .34), (.30, .29, .245), "region_skin", body)
    for side in (-1, 1):
        for i in range(4):
            y = -.16 + i * .15
            ellipsoid("Fleck in mantle", (side * (.25 - .017 * i), y, .43), (.074, .10, .038), "region_pale", body)
        cylinder("Eye stalk", (side * .115, -.53, .44), (side * .226, -.61, .69),
                 .075, .039, "region_accent", body)
        eye(body, side * .226, -.642, .70, .066)
    if not mud:
        for i in range(5):
            cylinder("Pollen stalk", (0, -.05 + i*.12, .39), (.035, -.05 + i*.12, .59), .031, .012, "region_accent", body)
            ellipsoid("Pollen head", (.035, -.05 + i*.12, .59), (.068, .064, .058), "region_pale", body)


def worm(root, leech=False):
    shades((.25, .13, .24) if leech else (.28, .37, .15),
           (.49, .21, .27) if leech else (.64, .58, .25), (.73, .62, .34))
    body = part("Body", root, (0, 0, 0))
    centers = [(sin(i * .63) * .25, .66 - i * .17, .10 + max(0, i - 5) * (.029 if leech else .12))
               for i in range(9)]
    for i, (x, y, z) in enumerate(centers):
        width = .095 + .067 * sin(pi * (i + 1) / 11)
        if leech:
            ellipsoid("Segment of the curved body", (x, y, z), (width, .16, width),
                      "region_skin" if i % 2 else "region_accent", body)
        elif i:
            cylinder("Tapering neck and coils", centers[i - 1], (x, y, z), .028 + .015 * (i - 1),
                     .028 + .015 * i, "region_skin", body)
            ellipsoid("Dorsal diamond", (x, y, z + .024 + .009*i), (.046, .085, .022), "region_accent", body)
    x, y, z = centers[-1]
    ellipsoid("Wide jaw", (x, y - .085, z + .012), (.202, .183, .105 if leech else .071), "region_skin", body)
    for side in (-1, 1):
        eye(body, x + .10 * side, y - .196, z + .039, .048)
    if leech:
        lip = ring("Suction mouth", (x, y - .245, z - .009), .092, .026, "region_accent", body)
        lip.rotation_euler.x = pi / 2
    else:
        for side in (-1, 1):
            cylinder("Long fang", (x + side*.095, y - .231, z), (x + side*.081, y - .250, z - .082),
                     .027, .006, "ivory", body)


def toad(root, gecko=False):
    shades((.50, .42, .29) if gecko else (.27, .41, .21),
           (.73, .51, .24) if gecko else (.56, .53, .24), (.77, .75, .48))
    body = part("Body", root, (0, 0, 0))
    ellipsoid("Low belly", (0, .10, .21), (.33, .57, .20), "region_skin", body)
    ellipsoid("Broad head", (0, -.29, .25), (.359, .29, .144), "region_accent", body)
    for side in (-1, 1):
        big = .116 if not gecko else .062
        ellipsoid("Eye socket", (side*.22, -.33, .34), (big, .096, big), "region_skin", body)
        eye(body, side*.222, -.408, .36, big*.66)
        for y in (-.14, .32):
            hip = (side*.24, y, .20)
            knee = (side*.45, y+.11, .144)
            foot = (side*.54, y-.014, .045)
            cylinder("Bent leg", hip, knee, .113, .069, "region_skin", body)
            cylinder("Slender shin", knee, foot, .071, .036, "region_accent", body)
            for i in range(3):
                tip = (side * (.60 + i*.037), y - .092, .021)
                cylinder("Wide toe", foot, tip, .028, .018, "region_pale", body)
    if gecko:
        cylinder("Gecko tail", (0, .53, .15), (.10, .89, .06), .132, .081, "region_skin", body)
        cylinder("Gecko tail tip", (.10, .89, .06), (.36, 1.08, .03), .081, .012, "region_accent", body)
    else:
        ellipsoid("Vocal throat", (0, -.39, .12), (.249, .228, .147), "region_pale", body)


SHELLS = {
    "bark_weevil": ((.35,.19,.097), (.60,.41,.22), (.28,.20,.13), .83, .81),
    "shale_crab": ((.27,.31,.36), (.60,.40,.27), (.49,.52,.53), 1.17, .73),
    "silt_crawler": ((.28,.38,.23), (.42,.45,.25), (.38,.45,.31), .89, 1.10),
    "flint_beetle": ((.19,.25,.33), (.34,.38,.41), (.62,.48,.22), 1.00, .94),
    "cellar_millipede": ((.34,.21,.17), (.59,.33,.22), (.68,.45,.25), .76, 1.36),
}


def shell(root, kind):
    body_tint, accent, pale, width, length = SHELLS[kind]
    shades(body_tint, accent, pale)
    body = part("Body", root, (0, 0, 0))
    root.scale = (width, length, 1.0)
    segmented = kind in {"cellar_millipede", "silt_crawler"}
    if segmented:
        for i in range(6):
            ellipsoid("Overlapping shell segment", (0, -.18 + i*.16, .29 - .012*i),
                      (.29-.018*i, .20, .22 - .01*i), "region_skin" if i % 2 else "region_accent", body)
    else:
        for side in (-1, 1):
            ellipsoid("Shell plate", (side*.127, .16, .37), (.26, .48, .291), "region_skin", body)
            for i in range(3):
                ellipsoid("Shell vein", (side*(.09+.086*i), .25 - .094*i, .60-.022*i),
                          (.047, .20, .028), "region_accent", body)
    ellipsoid("Jointed head", (0, -.27, .24), (.248, .26, .175), "region_accent", body)
    for side, label in [(-1, "R"), (1, "L")]:
        eye(body, side*.124, -.435, .309, .057)
        if kind == "shale_crab":
            wrist = (side*.43, -.45, .19)
            cylinder("Claw arm", (side*.16, -.29, .23), wrist, .102, .086, "region_skin", body)
            for offset in (-.083, .075):
                cylinder("Split mineral claw", wrist, (side*.53+offset, -.70, .23), .126, .024, "region_pale", body)
        elif kind == "bark_weevil":
            cylinder("Curved snout", (0, -.43, .23), (0, -.69, .17), .083, .039, "region_skin", body)
            cylinder("Kinked antenna", (side*.08, -.52, .27), (side*.29, -.68, .39), .036, .008, "region_pale", body)
        else:
            cylinder("Mandible", (side*.14, -.36, .22), (side*.14, -.58, .13), .071, .019, "region_pale", body)
        for i in range(4):
            leg = part("Spider"+label+str(i), body, (side*.20, -.25 + i*.18, .24))
            knee = (side*.28, (i - 1.4)*.066, .085)
            tip = (side*.45, (i - 1.4)*.183, -.232)
            cylinder("Insect thigh", (0,0,0), knee, .066, .047, "region_skin", leg)
            cylinder("Insect shin", knee, tip, .057, .022, "region_accent", leg)


def flying(root, kind):
    if kind == "soot_bat":
        MATERIALS.update({"fur_gray": (.104,.083,.113), "violet": (.25,.16,.19), "membrane": (.43,.20,.17)})
        bat(root)
        root.scale = (1.09,.89,.94)
        head = bpy.data.objects["Body"]
        for side in (-1, 1):
            cylinder("Ragged ear tip", (side*.18,-.07,.31),(side*.30,-.042,.54), .057,.011,"fur_gray",head)
        return
    wisp = kind == "birch_wisp"
    shades((.17,.60,.53) if wisp else (.78,.38,.083),
           (.40,.71,.59) if wisp else (.19,.12,.085), (.74,.89,.75) if wisp else (.79,.73,.45))
    body = part("Body", root, (0, 0, .88))
    if wisp:
        ellipsoid("Floating luminous seed", (0,-.055,.065), (.21,.22,.26), "region_skin", body)
        for i in range(4):
            angle = i * tau / 4
            start = (.12*cos(angle), -.04+.12*sin(angle), .22)
            tip = (.23*cos(angle+.6), -.04+.23*sin(angle+.6), .49+.025*i)
            cylinder("Seed flame", start, tip, .081, .007, "region_accent", body)
        for i in range(3):
            size = .079 - .015 * i
            ellipsoid("Trailing mote", (.07*sin(i*2), .24+.12*i, -.06+.048*i), (size, size, size),
                      "region_pale", body)
    else:
        ellipsoid("Flying body", (0,.14,.022), (.19,.34,.195), "region_skin", body)
        ellipsoid("Flying head", (0,-.19,.09), (.16,.147,.153), "region_accent", body)
        for i in range(3):
            ellipsoid("Body stripe", (0, .069+i*.117,.134), (.181,.064,.115), "region_accent", body)
        cylinder("Pointed tail", (0,.37,.01),(0,.59,-.044), .09,.006,"region_accent",body)
    for side, label in [(-1, "R"), (1, "L")]:
        eye(body, side*.095,-.28 if wisp else -.296,.125,.056)
        if wisp:
            cylinder("Birch seed antenna", (side*.079,-.20,.175),(side*.20,-.29,.285),.039,.010,"region_pale",body)
        wing = part("Wing"+label,body,(side*.13,0,.092))
        for index in range(2):
            pennant = ellipsoid("Leaf wing" if wisp else "Veined insect wing",
                                (side*(.29-.062*index), .062+.16*index, .021),
                                ((.23 if wisp else .35)-.07*index,.095,.025), "region_pale", wing)
            pennant.rotation_euler.z = side*(.55+.37*index)
            cylinder("Wing vein", (0, .07*index, .03), (side*.49, .32+.104*index,.043),
                     .016,.005,"region_accent",wing)


def humanoid(root, kind):
    base = {"chalk_golem":"seal_guard", "ossuary_sentry":"dungeon", "runestone_sentry":"forge_sentinel"}[kind]
    MATERIALS.update({
        "copper_red": (.68,.58,.43), "stone": (.77,.72,.63), "navy": (.27,.38,.42),
        "deep_teal": (.28,.25,.39), "ember": (.52,.71,.36),
    })
    biped(root, base)
    part_name = "Torso" if "Torso" in bpy.data.objects else "Model"
    torso = bpy.data.objects[part_name]
    for side in (-1, 1):
        if kind == "chalk_golem":
            box("Chalk strata", (side*.27,-.21,.123),(.19,.12,.22),"stone",torso,.049)
        elif kind == "ossuary_sentry":
            cylinder("Ossuary shoulder spike", (side*.24,-.025,.16),(side*.31,-.019,.41),
                     .086,.012,"bone_white",torso)
        else:
            for row in range(3):
                box("Glowing rune", (side*.107,-.193,.05+.085*row),(.085,.027,.024),"ember",torso,.007)


def regional_details(root, variant):
    base, motif, skin, accent, pale, scale = variant
    shades(skin, accent, pale)
    if base in QUADRUPEDS:
        family = QUADRUPEDS[base][0]
        slots = ("fur_gray", "navy", "pink") if family == "rat" else (
            ("brown", "copper_red", "ivory") if family == "boar" else ("tabby", "brown", "cream"))
        MATERIALS.update(zip(slots, (skin, accent, pale)))
    root.scale = tuple(root.scale[i] * scale[i] for i in range(3))
    body = bpy.data.objects.get("Body") or bpy.data.objects.get("Torso") or root
    match motif:
        case "lantern" | "ore" | "pebbles":
            for i, (x, y) in enumerate(((-.18,.16),(.16,.18),(.02,.33),(-.08,-.08),(.15,-.04))):
                z = .44 if motif == "pebbles" else .65
                if motif == "ore":
                    stone = box("Exposed ore crystal", (x,y,z), (.104,.098,.116 - .008*i),
                                "region_pale", body, .027)
                    stone.rotation_euler.y = .31 * i
                else:
                    ellipsoid("Luminous nodules" if motif == "lantern" else "Rounded skin wart",
                              (x,y,z), (.061,.075,.037 + i*.007), "region_pale", body)
        case "pincer":
            for x in (.28,.47):
                cylinder("Raised oversized claw", (.23,-.34,.18), (x,-.70,.38),
                         .13,.04,"region_pale",body)
        case "crystals":
            floor = .42
            for index in range(5):
                y = -.12 + .12*index
                for side in (-1, 1):
                    x = side * (.14 + .022*(index % 2))
                    cylinder("Dorsal spire", (x,y,floor),
                             (x*1.6,y+.09,floor+.13+.042*(index % 3)), .038,.005,"region_pale",body)
        case "tick":
            ellipsoid("Swollen mottled abdomen", (0,.38,.39), (.36,.45,.34), "region_skin",body)
            for i in range(3):
                ellipsoid("Abdomen marking", (.12*(-1)**i,.18 + .13*i,.69),
                          (.085,.073,.016), "region_accent",body)
        case "folio":
            for i in range(4):
                folio = box("Armoured folio spine", ((i-1.5)*.115,-.245,.13),
                            (.097,.09,.44-.036*i),"region_skin",body,.012)
                folio.rotation_euler.y = (i-1.5)*.073
                box("Metal book clasp", ((i-1.5)*.115,-.295,.16),(.091,.024,.044),"region_pale",body,.008)


def build(kind):
    clear()
    for material in bpy.data.materials:
        if material.node_tree:
            for node in tuple(material.node_tree.nodes):
                if node.type == "TEX_IMAGE":
                    image = node.image
                    material.node_tree.nodes.remove(node)
                    if image and not image.users:
                        bpy.data.images.remove(image)
    palette = MATERIALS.copy()
    try:
        root = pivot("Model", (0, 0, 0))
        variant = REGIONAL_VARIANTS.get(kind)
        base = variant[0] if variant else kind
        if base in MAMMALS:
            mammal(root, base)
        elif base in {"quarry_gecko", "furnace_salamander"}:
            lizard(root, base)
        elif base in {"birch_moth", "ink_moth", "windfall_grub", "river_mussel"}:
            invertebrate(root, base)
        elif base in QUADRUPEDS:
            quadruped_variant(root, base)
        elif base in SHELLS:
            shell(root, base)
        elif base in {"mud_slug", "pollen_slug"}:
            slug(root, base == "mud_slug")
        elif base in {"reed_viper", "marsh_leech"}:
            worm(root, base == "marsh_leech")
        elif base == "reed_toad":
            toad(root)
        elif base in {"soot_bat", "orchard_wasp", "birch_wisp"}:
            flying(root, base)
        elif base == "ash_cap":
            MATERIALS.update({"berry_red": (.29,.32,.34), "ochre": (.44,.42,.37), "cream": (.79,.68,.40)})
            fungus(root, False)
            root.scale = (.91,.94,.82)
            for i in range(5):
                offset = (i - 2)*.152
                cylinder("Ash-cap ridge", (offset,.026,1.36), (offset,.121,1.62-.046*abs(i-2)),
                         .052,.011,"lilac",root)
        else:
            humanoid(root, base)
        if variant:
            regional_details(root, variant)
        export(kind)
    finally:
        MATERIALS.clear()
        MATERIALS.update(palette)


def write_registry():
    rows = ["extends RefCounted", "", "# Generated from monster_roster.py by tools/build_monster_roster.py.",
            "const MODELS := {"]
    rows.extend(f'\t"{kind}": preload("res://assets/encounters/{kind}.glb"),' for kind in MONSTERS)
    rows.extend(["}", "const POSES := {"])
    rows.extend(f'\t"{kind}": "{mob.body}",' for kind, mob in MONSTERS.items())
    rows.extend(["}", ""])
    (ROOT / "godot/assets/monster_roster.gd").write_text("\n".join(rows))


if __name__ == "__main__":
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else MONSTERS
    for kind in names:
        build(kind)
    write_registry()
