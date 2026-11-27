"""blender --background --python-exit-code 2 --python tools/build_world_characters.py"""
from math import pi, sin, cos, tau
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_avatar_assets import MATERIALS, clear, cylinder, ellipsoid, finish, fit_nodes, name_and_finish, pivot

MATERIALS.update({
    "ink": (.06, .16, .23), "ink_trim": (.16, .36, .44), "linen": (.72, .62, .41),
    "plum": (.38, .11, .12), "copper": (.62, .26, .10), "berry": (.44, .13, .07),
    "caramel": (.62, .30, .16), "rosy": (.82, .34, .23), "silver_hair": (.45, .40, .33),
    "sage": (.23, .35, .18), "sage_trim": (.46, .49, .21), "deep_teal": (.07, .23, .22),
    "purple": (.26, .13, .27), "purple_trim": (.46, .24, .40), "bone": (.70, .61, .43),
    "teeth": (.91, .78, .56), "straw": (.67, .42, .13), "sack": (.46, .28, .12),
    "moss": (.26, .42, .11), "leaf": (.44, .57, .18), "deep_green": (.13, .23, .08),
})


def box(name, location, size, shade, parent=None, bevel=.025):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        modifier = obj.modifiers.new("Rounded edges", "BEVEL")
        modifier.width, modifier.segments = bevel, 2
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    name_and_finish(obj, name, shade, parent)
    for polygon in obj.data.polygons:
        polygon.use_smooth = False
    return obj


def ring(name, location, radius, thickness, shade, parent, front=False):
    bpy.ops.mesh.primitive_torus_add(location=location, major_segments=16, minor_segments=6,
                                   major_radius=radius, minor_radius=thickness)
    obj = bpy.context.object
    if front:
        obj.rotation_euler.x = pi / 2
    return name_and_finish(obj, name, shade, parent)


def eyes(head, y, z, hair, size=.044):
    for side in (-1, 1):
        x = .091 * side
        ellipsoid("Eye", (x, y, z), (size, .023, size * .78), "eye", head)
        ellipsoid("Pupil", (x + .008, y - .021, z + .001), (.015, .010, .018), "pupil", head)
        brow = ellipsoid("Brow", (x, y + .009, z + .051), (.063, .022, .018), hair, head)
        brow.rotation_euler.y = side * .21


def ledger(parent, center, cover, scale=1.0):
    x, y, z = center
    box("Page block", center, (.30*scale, .095*scale, .36*scale), "linen", parent)
    for offset in (-.058, .058):
        box("Leather cover", (x, y + offset*scale, z), (.325*scale, .034*scale, .39*scale), cover, parent)
    box("Book spine", (x - .16*scale, y, z), (.067*scale, .135*scale, .39*scale), cover, parent)
    ellipsoid("Wax seal", (x + .025*scale, y - .079*scale, z), (.044, .017, .045), "plum", parent)


def civil(name, fit, fabric, trim, skin, hair, bulk=1.0):
    clear()
    rig = fit_nodes(fit)
    torso = rig["torso"]
    ellipsoid("Coat", (0, .005, .99), (.259*bulk, .179*bulk, .32), fabric, torso)
    ellipsoid("Coat tails", (0, .032, .68), (.229*bulk, .15, .16), fabric, torso)
    ellipsoid("Collar", (0, -.075, 1.255), (.149, .121, .079), trim, torso)
    ellipsoid("Belt", (0, 0, .80), (.243*bulk, .185*bulk, .051), "leather", torso)
    box("Buckle", (0, -.183*bulk, .80), (.11, .037, .083), "brass", torso, .012)
    ellipsoid("Neck", (0, .012, 1.325), (.105, .092, .099), skin, torso)
    ellipsoid("Head", (0, -.019, 1.55), (.217*bulk, .181, .224), skin, torso)
    ellipsoid("Hair cap", (0, .048, 1.657), (.216*bulk, .153, .134), hair, torso)
    ellipsoid("Nose", (0, -.195, 1.51), (.076*bulk, .10, .059), skin, torso)
    ellipsoid("Smile", (0, -.187, 1.446), (.056, .016, .014), "leather", torso)
    eyes(torso, -.172, 1.577, hair)
    for side, key in ((-1, "r"), (1, "l")):
        ellipsoid("Ear", (.215*side*bulk, -.002, 1.537), (.042, .049, .062), skin, torso)
        arm, leg = rig[f"arm_{key}"], rig[f"leg_{key}"]
        ellipsoid("Shoulder", (.011*side, 0, -.071), (.113*bulk, .113, .134), fabric, arm)
        cylinder("Sleeve", (0, 0, -.05), (.05*side, 0, -.325), .096*bulk, .078, fabric, arm)
        ellipsoid("Cuff", (.046*side, 0, -.303), (.087, .09, .041), trim, arm)
        ellipsoid("Hand", (.051*side, -.012, -.372), (.073, .068, .087), skin, arm)
        cylinder("Trousers", (0, 0, .01), (0, 0, -.48), .119, .088, "pants", leg)
        ellipsoid("Boot shaft", (0, .009, -.449), (.104, .106, .125), "leather", leg)
        ellipsoid("Boot", (0, -.071, -.546), (.118, .182, .079), "leather", leg)
        box("Sole", (0, -.077, -.613), (.212, .274, .036), "dark_wood", leg, .014)
    left = rig["arm_l"]
    right = rig["arm_r"]
    if name in ("clerk", "guild_registrar"):
        for side in (-1, 1):
            ring("Spectacles", (side*.091, -.213, 1.577), .057, .011, "brass", torso, True)
        box("Bridge of spectacles", (0, -.207, 1.583), (.079, .024, .016), "brass", torso, .004)
        ellipsoid("Swept hair", (.092, -.043, 1.719), (.128, .091, .085), hair, torso)
        ledger(left, (.068, -.100, -.403), "plum")
        for z in (.93, 1.03, 1.13):
            ellipsoid("Coat button", (.061, -.168, z), (.023, .012, .023), "brass", torso)
        left.rotation_euler.x = -.31
    elif name == "innkeeper":
        ellipsoid("Hair bun", (0, .133, 1.749), (.116, .113, .119), hair, torso)
        ellipsoid("Headband", (0, .011, 1.693), (.216*bulk, .168, .030), "linen", torso)
        box("Apron bib", (0, -.185, 1.021), (.29, .048, .284), "linen", torso)
        box("Apron skirt", (0, -.177, .713), (.40, .058, .40), "linen", torso, .05)
        box("Apron pocket", (.071, -.217, .729), (.133, .019, .106), "copper", torso, .016)
        cylinder("Tankard", (.059, -.117, -.499), (.059, -.117, -.300), .078, .096, "maple", left)
        ring("Tankard handle", (.160, -.115, -.389), .054, .014, "dark_wood", left, True)
        for x, y, z in ((.04, -.117, -.294), (.103, -.114, -.285), (.064, -.157, -.312)):
            ellipsoid("Foam", (x, y, z), (.060, .061, .041), "teeth", left)
        left.rotation_euler.x = -.55
    elif name == "caretaker":
        ellipsoid("Beard", (0, -.126, 1.393), (.155, .110, .108), hair, torso)
        for side in (-1, 1):
            ellipsoid("Mustache", (.056*side, -.205, 1.467), (.075, .035, .027), hair, torso)
        ellipsoid("Mantle", (0, .055, 1.168), (.294, .198, .127), trim, torso)
        ring("Mantle clasp", (0, -.173, 1.159), .043, .014, "brass", torso, True)
        cylinder("Broom shaft", (-.062, -.048, -.96), (-.062, -.048, .41), .025, .026, "dark_wood", right)
        cylinder("Broom straw", (-.062, -.039, -1.11), (-.062, -.042, -.80), .104, .046, "straw", right)
        right.rotation_euler.x = -.12
    elif name in ("guard", "guild_instructor"):
        ellipsoid("Helmet crown", (0, .017, 1.715), (.234, .195, .130), "steel", torso)
        ellipsoid("Helmet band", (0, -.002, 1.667), (.239, .197, .045), "iron", torso)
        ellipsoid("Helmet crest", (0, .008, 1.825), (.037, .125, .089), "berry", torso)
        for side in (-1, 1):
            box("Cheek guard", (.193*side, -.047, 1.572), (.053, .144, .122), "iron", torso)
            arm = rig["arm_l" if side > 0 else "arm_r"]
            ellipsoid("Shoulder plate", (.056*side, -.001, -.054), (.115, .120, .105), "steel", arm)
        ellipsoid("Tabard", (0, -.151, 1.015), (.174, .050, .223), trim, torso)
        box("Badge", (0, -.208, 1.083), (.108, .024, .12), "brass", torso, .018)
        cylinder("Spear shaft", (.072, -.046, -.97), (.072, -.046, .66), .027, .029, "dark_wood", left)
        cylinder("Spear tip", (.072, -.046, .61), (.072, -.046, .84), .077, 0, "iron", left)
        left.rotation_euler.x = -.09
    elif name in ("boss", "guild_ranker"):
        ellipsoid("Officer helmet", (0, .030, 1.738), (.240*bulk, .205, .153), "iron", torso)
        ellipsoid("Officer brim", (0, -.070, 1.665), (.241*bulk, .193, .040), "steel", torso)
        box("Helmet plate", (0, -.200, 1.739), (.125, .026, .115), "brass", torso, .025)
        for side in (-1, 1):
            ellipsoid("Officer mustache", (.073*side, -.203, 1.468), (.091, .041, .035), hair, torso)
            arm = rig["arm_l" if side > 0 else "arm_r"]
            ellipsoid("Epaulette", (.055*side, 0, -.027), (.123, .133, .080), "brass", arm)
        ledger(left, (.079, -.110, -.377), "purple", 1.30)
        cylinder("Stamp handle", (-.073, -.102, -.388), (-.073, -.102, -.564), .041, .039, "maple", right)
        cylinder("Stamp block", (-.073, -.102, -.600), (-.073, -.102, -.542), .09, .085, "brass", right)
        left.rotation_euler.x = -.47
        right.rotation_euler.x = -.37
    elif name == "villager_basket":
        ellipsoid("Felt cap", (0, .016, 1.72), (.229, .188, .112), "sage", torso)
        ellipsoid("Felt brim", (.008, -.064, 1.68), (.252, .217, .038), "deep_teal", torso)
        cylinder("Wicker basket", (.055, -.072, -.54), (.055, -.072, -.31), .124, .172, "straw", left)
        ring("Basket handle", (.055, -.072, -.30), .137, .014, "maple", left, True)
        for x, y, z in ((.071, -.11, -.275), (-.017, -.02, -.252), (.102, -.029, -.265)):
            ellipsoid("Cabbage", (x, y, z), (.070, .061, .061), "leaf", left)
        left.rotation_euler.x = -.17
    else:
        ellipsoid("Kerchief", (0, .047, 1.666), (.234, .18, .121), "purple", torso)
        ellipsoid("Kerchief knot", (-.154, .126, 1.557), (.074, .057, .047), "purple_trim", torso)
        ellipsoid("Cross-body satchel", (.141, -.139, .76), (.134, .071, .17), "dark_wood", torso)
        strap = box("Satchel strap", (-.021, -.166, 1.031), (.054, .033, .53), "leather", torso)
        strap.rotation_euler.y = -.44
        for index in range(3):
            stem = .035 + index*.03
            cylinder("Herb stalk", (stem, -.14, -.46), (stem, -.15, -.20), .009, .009, "sage", left)
            ellipsoid("Herb leaves", (stem, -.15, -.22), (.037, .022, .055), "leaf", left)
        left.rotation_euler.x = -.28
    finish(name)


def training_dummy():
    clear()
    head = pivot("Torso", (0, 0, 0))
    cylinder("Pivot pole", (0, 0, .11), (0, 0, 1.53), .070, .052, "dark_wood", head)
    for angle in (-.65, .65):
        base = box("Support beam", (0, 0, .076), (.71, .151, .15), "maple", head)
        base.rotation_euler.z = angle
    ellipsoid("Stuffed vest", (0, 0, .97), (.305, .184, .329), "sack", head)
    ellipsoid("Sack head", (0, -.015, 1.51), (.212, .181, .216), "straw", head)
    for sign in (-1, 1):
        cylinder("Straw arm", (.12*sign, 0, 1.16), (.54*sign, -.04, 1.03), .103, .075, "straw", head)
        cylinder("Bound cuff", (.45*sign, -.034, 1.059), (.48*sign, -.038, 1.051), .087, .084, "sack", head)
        ellipsoid("Button eye", (.079*sign, -.180, 1.536), (.039, .029, .039), "dark_wood", head)
        for step in range(4):
            cylinder("Loose straw", (.51*sign, -.055 + step*.031, 1.03),
                     ((.584 + step*.012)*sign, -.071 + step*.045, 1.005 + step*.026),
                     .018, .009, "linen", head)
    cylinder("Target", (0, -.147, .968), (0, -.205, .968), .191, .191, "maple", head)
    ring("Painted target rim", (0, -.212, .968), .139, .021, "plum", head, True)
    ellipsoid("Bullseye", (0, -.221, .968), (.056, .018, .056), "plum", head)
    cylinder("Pot helmet", (0, .031, 1.637), (0, .031, 1.784), .231, .198, "iron", head)
    ring("Pot rim", (0, .031, 1.642), .226, .014, "steel", head)
    finish("training")


def forest_slime():
    clear()
    body = pivot("Torso", (0, 0, 0))
    ellipsoid("Mossy body", (0, 0, .460), (.679, .548, .473), "moss", body)
    ellipsoid("Low mantle", (0, .02, .188), (.698, .55, .158), "deep_green", body)
    for i in range(9):
        angle = i * tau / 9
        ellipsoid("Foot lobe", (.55*cos(angle), .45*sin(angle), .133), (.185, .162, .141),
                  "moss" if i % 2 else "leaf", body)
    for side, height in ((-1, .595), (1, .55)):
        ellipsoid("Eye ridge", (.195*side, -.41, height), (.168, .145, .139), "leaf", body)
        ellipsoid("Eye", (.194*side, -.532, height), (.106, .04, .102), "eye", body)
        ellipsoid("Pupil", (.195*side + .018, -.566, height - .011), (.046, .014, .060), "pupil", body)
    ellipsoid("Grin", (.023, -.524, .366), (.183, .027, .046), "deep_green", body)
    for index in range(3):
        ellipsoid("Tooth", (-.061 + index*.060, -.551, .383), (.021, .011, .026), "teeth", body)
    for x, y, height in ((-.31, .070, 1.095), (.14, .24, 1.163), (.345, .14, .967)):
        cylinder("Mushroom stem", (x, y, height-.26), (x, y, height), .047, .038, "linen", body)
        ellipsoid("Mushroom cap", (x, y, height), (.119, .105, .064), "berry", body)
        for dx, dy in ((-.044, .010), (.039, -.034)):
            ellipsoid("Mushroom fleck", (x+dx, y+dy, height+.052), (.025, .022, .011), "teeth", body)
    finish("forest")


def skeleton():
    clear()
    rig = fit_nodes("male")
    head = rig["torso"]
    ellipsoid("Ragged vest", (0, .035, 1.01), (.222, .145, .274), "deep_teal", head)
    for index in range(3):
        ellipsoid("Rib", (0, -.103, .944 + index*.079), (.200 - index*.014, .072, .028), "bone", head)
    cylinder("Spine", (0, .008, .63), (0, .008, 1.372), .063, .055, "bone", head)
    ellipsoid("Hip plate", (0, .01, .71), (.182, .127, .106), "leather", head)
    ellipsoid("Skull", (0, -.012, 1.539), (.225, .182, .224), "bone", head)
    ellipsoid("Jaw", (0, -.07, 1.406), (.155, .119, .089), "bone", head)
    ellipsoid("Teeth cavity", (0, -.179, 1.419), (.125, .019, .047), "pupil", head)
    for tooth in range(5):
        box("Tooth", ((tooth-2)*.044, -.197, 1.433), (.035, .028, .048), "teeth", head, .008)
    for side in (-1, 1):
        arm, leg = rig["arm_l" if side > 0 else "arm_r"], rig["leg_l" if side > 0 else "leg_r"]
        ellipsoid("Eye socket", (.091*side, -.168, 1.553), (.078, .034, .065), "pupil", head)
        ellipsoid("Candle eye", (.088*side, -.194, 1.537), (.024, .013, .025), "straw", head)
        cylinder("Arm bone", (0, 0, -.057), (.063*side, -.015, -.358), .044, .035, "bone", arm)
        ellipsoid("Knuckles", (.063*side, -.025, -.362), (.075, .066, .081), "bone", arm)
        for shift in (-.022, .023):
            cylinder("Shin bone", (shift, 0, -.036), (shift, 0, -.47), .031, .034, "bone", leg)
        ellipsoid("Boot", (0, -.062, -.553), (.112, .170, .078), "leather", leg)
    helmet = ellipsoid("Oversized helmet", (0, .047, 1.722), (.260, .22, .145), "iron", head)
    helmet.rotation_euler.y = -.17
    brim = ellipsoid("Helmet brim", (0, .023, 1.664), (.272, .215, .047), "steel", head)
    brim.rotation_euler.y = -.17
    left = rig["arm_l"]
    box("Duty board", (.067, -.100, -.411), (.28, .10, .32), "dark_wood", left)
    box("Duty roster", (.067, -.159, -.404), (.227, .035, .253), "linen", left, .009)
    for z in (-.342, -.402, -.462):
        box("Roster line", (.068, -.181, z), (.145, .013, .012), "ink", left, .002)
    left.rotation_euler.x = -.34
    finish("dungeon")


if __name__ == "__main__":
    civil("clerk", "male", "ink", "ink_trim", "skin", "hair", .92)
    civil("innkeeper", "female", "berry", "plum", "rosy", "ginger", 1.16)
    civil("caretaker", "male", "sage", "sage_trim", "caramel", "silver_hair", 1.03)
    civil("guard", "female", "deep_teal", "ink_trim", "skin", "hair", 1.02)
    civil("boss", "male", "purple", "purple_trim", "caramel", "hair", 1.28)
    training_dummy()
    forest_slime()
    skeleton()
