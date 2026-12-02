"""blender --background --python-exit-code 2 --python tools/build_street_life.py"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_world_characters import civil, MATERIALS, clear, cylinder, ellipsoid, finish, pivot

MATERIALS.update({
    "tabby": (.74, .30, .08), "tabby_dark": (.43, .15, .048), "muzzle": (.89, .69, .43),
    "dog_coat": (.53, .29, .129), "dog_ear": (.31, .141, .055), "tongue": (.69, .20, .11),
})


def quadruped(kind):
    clear()
    cat = kind == "cat"
    hide = "tabby" if cat else "dog_coat"
    dark = "tabby_dark" if cat else "dog_ear"
    bulk = .83 if cat else 1.14
    root = pivot("Torso", (0, 0, 0))
    ellipsoid("Body", (0, .026, .34*bulk), (.158*bulk, .286*bulk, .151*bulk), hide, root)
    ellipsoid("Chest", (0, -.182*bulk, .353*bulk), (.13*bulk, .143*bulk, .167*bulk), "muzzle", root)
    head = pivot("Head", (0, -.238*bulk, .458*bulk))
    head.parent = root
    ellipsoid("Head", (0, -.034, .071), (.138*bulk, .134*bulk, .127*bulk), hide, head)
    for side in (-1, 1):
        if cat:
            cone = cylinder("Pointed ear", (.081*side, -.022, .119), (.115*side, -.012, .255),
                            .063, .006, dark, head)
            cone.scale.y = .77
            ellipsoid("Inner ear", (.095*side, -.053, .172), (.033, .018, .045), "muzzle", head)
        else:
            ear = ellipsoid("Floppy ear", (.129*side, .004, .093), (.074, .071, .126), dark, head)
            ear.rotation_euler.y = side * .36
        ellipsoid("Eye", (.060*side, -.139*bulk, .087), (.028, .017, .035), "eye", head)
        ellipsoid("Pupil", (.062*side, -.153*bulk, .089), (.015, .010, .025), "pupil", head)
        ellipsoid("Cheek", (.038*side, -.148*bulk, .033), (.059, .042, .049), "muzzle", head)
        if cat:
            for offset in (0, .024):
                cylinder("Whisker", (.066*side, -.177, .034 + offset), (.155*side, -.185, .024 + offset),
                         .004, .0015, "linen", head)
    ellipsoid("Nose", (0, -.187*bulk, .056), (.033, .017, .021), "pupil", head)
    if not cat:
        ellipsoid("Tongue", (0, -.166*bulk, -.008), (.037, .032, .032), "tongue", head)
        cylinder("Collar", (0, -.191, .41), (0, -.218, .45), .128, .119, "deep_teal", root)
        ellipsoid("Collar tag", (0, -.277, .335), (.042, .019, .044), "brass", root)
    for part, y in (("Front", -.153), ("Rear", .171)):
        for side, letter in ((-1, "L"), (1, "R")):
            leg = pivot(part + letter, (side*.089*bulk, y*bulk, .284*bulk))
            leg.parent = root
            cylinder("Leg", (0, 0, 0), (0, .028, -.241*bulk), .056*bulk, .033*bulk, hide, leg)
            ellipsoid("Paw", (0, -.020, -.241*bulk), (.053*bulk, .076*bulk, .042*bulk), "muzzle", leg)
    tail = pivot("Tail", (0, .251*bulk, .326*bulk))
    tail.parent = root
    curve = ((0, 0, 0), (0, .12, .08), (0, .19, .23 if cat else .16), (.045, .14, .33 if cat else .19))
    for i, (a, b) in enumerate(zip(curve, curve[1:])):
        cylinder("Tail", a, b, .044-i*.008, .036-i*.008, dark, tail)
        ellipsoid("Tail curve", b, (.037-i*.008, .037-i*.008, .037-i*.008), dark, tail)
    finish(kind)


def chicken():
    clear()
    torso = pivot("Torso", (0, 0, 0))
    ellipsoid("Hen body", (0, .027, .32), (.19, .242, .164), "linen", torso)
    for side in (-1, 1):
        ellipsoid("Folded wing", (.143*side, .018, .331), (.073, .160, .111), "muzzle", torso)
    head = pivot("Head", (0, -.157, .426))
    head.parent = torso
    ellipsoid("Hen head", (0, -.018, .109), (.10, .09, .121), "linen", head)
    for i in range(3):
        ellipsoid("Comb", (0, -.042+i*.038, .225-i*.011), (.029, .028, .05), "berry", head)
    for side in (-1, 1):
        ellipsoid("Eye", (.066*side, -.068, .132), (.024, .018, .026), "pupil", head)
        ellipsoid("Wattle", (.024*side, -.073, .051), (.024, .029, .041), "berry", head)
    cylinder("Beak", (0, -.088, .108), (0, -.162, .099), .043, 0, "brass", head)
    for side, name in ((-1, "LegL"), (1, "LegR")):
        leg = pivot(name, (.068*side, .027, .254))
        leg.parent = torso
        cylinder("Shank", (0, 0, 0), (0, 0, -.22), .028, .023, "brass", leg)
        for offset in (-.022, .022):
            cylinder("Toe", (0, 0, -.22), (offset, -.061, -.237), .015, .008, "brass", leg)
        cylinder("Tail feather", (.052*side, .183, .395), (.076*side, .329, .507), .054, .014, "muzzle", torso)
    finish("chicken")


if __name__ == "__main__":
    civil("villager_basket", "male", "sage", "sage_trim", "caramel", "hair", 1.03)
    civil("villager_herbs", "female", "purple", "purple_trim", "skin", "silver_hair", .96)
    quadruped("cat")
    quadruped("dog")
    chicken()
