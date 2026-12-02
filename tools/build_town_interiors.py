"""blender --background --python-exit-code 2 --python tools/build_town_interiors.py"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_guild_assets import box, clear, cylinder, ellipsoid, finish_model, papers, table


def bench(x, y, length, across=True):
    dims = (length, .31) if across else (.31, length)
    box("Bench seat", (x, y, .43), (*dims, .12), "maple", bevel=.033)
    for side in (-1, 1):
        dx, dy = (side * length * .35, 0) if across else (0, side * length * .35)
        box("Bench leg", (x + dx, y + dy, .20), (.15, .19, .40), "dark_wood")


def stool(x, y):
    cylinder("Stool seat", (x, y, .41), (x, y, .52), .177, .19, "maple")
    for side in (-1, 1):
        cylinder("Stool leg", (x + side * .085, y, 0), (x + side * .077, y, .43),
                 .041, .034, "dark_wood")


def candle(x, y, z):
    cylinder("Wax candle", (x, y, z), (x, y, z + .24), .055, .047, "paper")
    ellipsoid("Candle flame", (x, y, z + .27), (.032, .030, .059), "guild_gold")


def keg(x, y, z, radius=.21):
    cylinder("Keg", (x, y, z), (x, y, z + .48), radius, radius * .94, "dark_wood")
    for height in (.11, .35):
        cylinder("Keg hoop", (x, y, z + height), (x, y, z + height + .047),
                 radius * 1.04, radius * 1.04, "iron")


def tavern():
    clear()
    for x, y in ((-1.53, 1.87), (1.65, 1.45)):
        cylinder("Round ale table", (x, y, .76), (x, y, .86), .42, .46, "maple")
        cylinder("Table support", (x, y, .03), (x, y, .81), .19, .12, "dark_wood")
        for offset in (-.61, .61):
            stool(x, y + offset)
        candle(x-.13, y+.07, .86)
        cylinder("Mug", (x+.14, y-.11, .865), (x+.14, y-.11, 1.03), .071, .083, "maple")
    box("Inn counter", (1.49, 3.19, .51), (1.79, .52, .99), "dark_wood")
    box("Bevelled bar top", (1.49, 3.19, 1.03), (1.96, .62, .12), "maple", bevel=.06)
    for x in (.89, 1.54, 2.08):
        keg(x, 3.77, .03)
        box("Bar moulding", (x, 2.918, .47), (.082, .037, .76), "maple")
    keg(1.87, 3.19, 1.09, .16)
    cylinder("Beer tap", (1.86, 3.02, 1.35), (1.86, 2.90, 1.33), .036, .035, "brass")
    for x in (-2.14, -1.16):
        box("Fireplace pillar", (x, 3.58, .58), (.27, .62, 1.12), "sandstone")
    box("Hearth lintel", (-1.65, 3.58, 1.19), (1.39, .68, .29), "stone", bevel=.045)
    box("Hearthstone", (-1.65, 3.52, .091), (1.43, .80, .18), "stone")
    box("Black firebox", (-1.65, 3.88, .56), (.91, .21, 1.01), "mortar")
    for dx in (-.24, 0, .24):
        cylinder("Firewood", (-1.89, 3.30+dx*.6, .22), (-1.4, 3.51+dx*.6, .21),
                 .070, .066, "dark_wood")
        ellipsoid("Fire tongue", (-1.64+dx*.76, 3.47, .43), (.123, .09, .24+dx*.21), "copper")
        ellipsoid("Fire core", (-1.64+dx*.76, 3.43, .37), (.069, .055, .147), "guild_gold")
    finish_model("interior_tavern")


def town_hall():
    clear()
    table(1.05, 2.57, 1.55)
    papers(.92, 2.57)
    bench(-1.27, 1.64, 1.26, False)
    box("Notice cabinet", (-1.18, 2.93, .68), (1.05, .42, 1.35), "dark_wood")
    for i in range(3):
        box("Permit drawer", (-1.18, 2.707, .33+i*.35), (.91, .049, .241), "maple")
        cylinder("Drawer handle", (-1.18, 2.685, .33+i*.35), (-1.18, 2.62, .33+i*.35),
                 .05, .048, "brass")
    box("Room runner", (0, 1.48, .01), (1.26, 1.69, .022), "guild_rug")
    finish_model("interior_town_hall")


def temple():
    clear()
    box("Stone altar", (0, 2.897, .48), (1.24, .49, .94), "stone", bevel=.074)
    box("Altar cap", (0, 2.897, .99), (1.44, .57, .16), "sandstone", bevel=.045)
    cylinder("Sacred seal", (0, 2.629, .67), (0, 2.57, .67), .16, .16, "brass")
    for side in (-1, 1):
        bench(1.04*side, 1.715, 1.06, False)
        candle(.49*side, 2.87, 1.075)
        candle(.37*side, 2.94, 1.075)
    box("Temple rug", (0, 1.56, .01), (1.12, 1.57, .021), "deep_teal")
    finish_model("interior_temple")


def home(number):
    clear()
    x, y = -.79, 1.68
    box("Bed frame", (x, y, .30), (.64, 1.48, .42), "dark_wood", bevel=.045)
    box("Mattress", (x, y, .53), (.57, 1.31, .18), "linen", bevel=.065)
    box("Quilt", (x, y-.20, .65), (.58, .91, .087), ("ink", "berry", "sage", "deep_teal")[number-1], bevel=.04)
    box("Pillow", (x, y+.43, .671), (.44, .29, .16), "paper", bevel=.059)
    box("Bed headboard", (x, y+.72, .55), (.65, .12, .86), "maple")
    box("Storage chest", (.77, 2.22, .27), (.53, .68, .54), "maple", bevel=.05)
    box("Chest lid", (.77, 2.22, .59), (.55, .71, .12), "dark_wood", bevel=.046)
    if number == 1:
        for shade, height in (("purple", .67), ("plum", .75), ("ink", .84)):
            box("Household ledger", (.77, 2.22, height), (.31, .40, .10), shade, bevel=.02)
    elif number == 2:
        keg(.77, 2.22, .65, .18)
    elif number == 3:
        cylinder("Broom", (.92, 2.22, .63), (.81, 2.42, 1.30), .026, .025, "maple")
        ellipsoid("Brush", (.80, 2.38, .75), (.102, .091, .17), "straw")
    else:
        cylinder("Spare shield", (.77, 2.34, .92), (.77, 2.23, .92), .28, .27, "iron")
        ellipsoid("Shield boss", (.77, 2.20, .92), (.07, .043, .076), "brass")
    finish_model(f"interior_house_{number}")


def service(kind):
    clear()
    box("Service floor runner", (0, 0, .01), (1.65, 1.48, .021), "sage", bevel=.011)
    for side, y in ((-1, .78), (1, .92)):
        x = 1.07 * side
        if kind == "cistern":
            cylinder("Stone water basin", (x, y, 0), (x, y, .59), .30, .33, "stone")
            cylinder("Still water", (x, y, .59), (x, y, .62), .264, .263, "roof_teal")
        else:
            box("Service cabinet", (x, y, .31), (.63, .55, .62), "dark_wood")
            box("Cabinet cap", (x, y, .61), (.69, .61, .11), "maple", bevel=.045)
            if kind == "pantry":
                ellipsoid("Flour sack", (x, y, .83), (.24, .20, .29), "linen")
                cylinder("Tied knot", (x, y, 1.02), (x, y, 1.12), .057, .054, "straw")
            elif kind == "records_vault":
                for index in range(4):
                    box("Bundled forms", (x, y, .72+index*.099), (.43-index*.037, .41, .095), "paper", bevel=.015)
                box("Bundle tie", (x, y, 1.05), (.073, .43, .13), "plum")
            elif kind == "maintenance":
                cylinder("Wrench handle", (x-.22, y+.08, .71), (x+.20, y-.09, .70), .038, .039, "iron")
                cylinder("Bolt tray", (x, y+.12, .68), (x, y+.12, .74), .113, .13, "steel")
            else:
                candle(x, y, .67)
    finish_model(f"guild_{kind}")


if __name__ == "__main__":
    tavern()
    town_hall()
    temple()
    for number in range(1, 5):
        home(number)
    for kind in ("pantry", "exit_passage", "records_vault", "cistern", "maintenance"):
        service(kind)
