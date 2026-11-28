"""Build the western port kit with Blender and embed its painted materials in GLB."""

from itertools import pairwise
from math import cos, radians, sin, tau
from pathlib import Path
from random import Random
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_village_props import MATERIALS, PALETTE, box, cylinder, export, material, mesh, timber


OUTPUT = Path(__file__).resolve().parents[1] / "godot/assets/environment"
PAINT = {
    "salt_canvas": ((.77, .70, .51), (1.8, 1.25, 1)),
    "salt_sail_red": ((.48, .15, .10), (.70, 2.4, 1)),
    "salt_blue": ((.11, .31, .35), (2.8, .68, 1)),
    "salt_rope": ((.49, .34, .17), (2, 4, 1)),
    "salt_glass": ((.72, .46, .16), (1, 1, 1)),
}
PALETTE.update(PAINT)
MATERIALS.update({name: color for name, (color, _) in PAINT.items()})


def pier():
    rng = Random(118)
    for index in range(35):
        x = -6.12 + index * .36
        width = rng.uniform(3.36, 3.42)
        board = box("Weathered deck board", (x, 0, -.044), (.351, width, .11),
                    ("maple", "oak", "oak", "dark_wood")[rng.randrange(4)], bevel=.018)
        board.rotation_euler.z = rng.uniform(-.008, .008)
    for side in (-1, 1):
        y = side * 1.52
        box("Continuous edge stringer", (0, y, -.22), (12.6, .20, .28), "dark_wood", bevel=.03)
        for x in (-5.7, -3.5, -1.25, 1, 3.25, 5.6):
            cylinder("Mooring post", (x, y, -.76), (x, y, .50), .16, .12, "oak")
            cylinder("Black iron band", (x, y, .32), (x, y, .42), .129, .129, "iron")
        for x in (-4.83, -.17, 4.45):
            timber("Diagonal brace", (x - .75, y, -.72), (x + .70, y, -.15), (.15, .18), "oak")
        for start, end in ((-5.7, -3.5), (-3.5, -1.25), (1, 3.25)):
            timber("Sagging hemp rail", (start, y, .40), ((start + end) / 2, y, .23), (.055, .055), "salt_rope")
            timber("Sagging hemp rail", ((start + end) / 2, y, .23), (end, y, .40), (.055, .055), "salt_rope")


def roof(width, depth, eave, ridge, *, shade="roof_teal"):
    slope = ((depth / 2) ** 2 + (ridge - eave) ** 2) ** .5
    for side in (-1, 1):
        for index in range(round(width / .36)):
            x = -.5 * width + .20 + index * .36
            panel = box("Hand-split roof shingle", (x, side * depth / 4, (eave + ridge) / 2),
                        (.385, slope, .11), "roof_light" if index % 5 == 1 else shade, bevel=.022)
            panel.rotation_euler.x = -side * radians(28)
    box("Ridge beam", (0, 0, ridge), (width + .12, .22, .24), "dark_wood", bevel=.049)
    for side in (-1, 1):
        x = side * (width / 2 - .16)
        obj = mesh("Timber gable", [(x, -depth / 2 + .14, eave), (x, depth / 2 - .14, eave),
                                  (x, 0, ridge)], [(0, 1, 2) if side > 0 else (2, 1, 0)], "oak", flat=True)
        uv = obj.data.uv_layers.new()
        for loop, point in zip(uv.data, ((0, 0), (1, 0), (.5, 1))):
            loop.uv = point


def warehouse():
    box("Salt stone plinth", (0, 0, .24), (5.22, 3.67, .48), "ashlar", bevel=.085)
    box("Limewashed warehouse", (0, 0, 1.42), (4.98, 3.48, 2.40), "salt_canvas", bevel=.070)
    for x in (-2.45, -.88, .88, 2.45):
        for y in (-1.72, 1.72):
            timber("Exposed oak frame", (x, y, .48), (x, y, 2.57), (.18, .20), "dark_wood")
    for height in (.59, 2.55):
        box("Long timber rail", (0, 1.76, height), (5.12, .20, .17), "dark_wood", bevel=.023)
    for x in (-.46, .46):
        box("Loading door", (x, 1.79, 1.3), (.85, .15, 1.81), "salt_blue", bevel=.036)
        timber("Door brace", (x - .39, 1.88, .57), (x + .39, 1.88, 2.04), (.12, .14), "oak")
    for x in (-1.77, 1.77):
        box("Iron window frame", (x, 1.79, 1.66), (.77, .13, .64), "dark_wood", bevel=.028)
        box("Painted shutter", (x, 1.87, 1.66), (.61, .07, .50), "salt_blue", bevel=.022)
    roof(5.68, 4.04, 2.63, 3.70)
    for x, y in ((-1.90, 2.26), (-1.07, 2.47), (1.92, 2.41)):
        box("Cargo crate", (x, y, .29), (.69, .60, .58), "oak", bevel=.041)
        box("Crate iron strap", (x, y + .305, .29), (.09, .028, .52), "iron", bevel=.008)


def harbor_office():
    box("Office foundation", (0, 0, .15), (3.31, 2.39, .30), "stone", bevel=.065)
    for index in range(11):
        height = .34 + index * .165
        box("Horizontal weatherboard", (0, 0, height), (3.16, 2.21, .185),
            "salt_blue" if index % 3 else "roof_light", bevel=.019)
    for x in (-1.49, 1.49):
        box("Corner trim", (x, -1.11, 1.16), (.17, .14, 1.92), "salt_canvas", bevel=.016)
    box("Office door", (0, -1.13, .98), (.82, .14, 1.51), "dark_wood", bevel=.031)
    box("Dock board", (.94, -1.17, 1.36), (.99, .055, .53), "maple", bevel=.025)
    box("Paper tide chart", (.93, -1.206, 1.38), (.69, .012, .32), "salt_canvas", bevel=.006)
    roof(3.64, 2.6, 2.15, 2.84, shade="salt_sail_red")


def beacon():
    for layer in range(10):
        lower = .99 - layer * .033
        z = layer * .31
        cylinder("Weathered lighthouse masonry", (0, 0, z), (0, 0, z + .306),
                 lower, lower - .026, "ashlar" if layer % 3 else "stone")
    cylinder("Iron lantern gallery", (0, 0, 3.10), (0, 0, 3.28), .86, .86, "dark_wood")
    cylinder("Amber lens", (0, 0, 3.26), (0, 0, 3.99), .51, .52, "salt_glass")
    for index in range(8):
        angle = index * tau / 8
        x, y = .59 * cos(angle), .59 * sin(angle)
        timber("Lantern ribs", (x, y, 3.20), (x, y, 4.02), (.09, .09), "iron")
    cylinder("Copper roof", (0, 0, 3.98), (0, 0, 4.81), .77, .055, "salt_blue")
    cylinder("Roof finial", (0, 0, 4.80), (0, 0, 5.13), .070, .022, "iron")


def hull(length, beam, freeboard):
    stations = ((-.50, .08), (-.43, .51), (-.28, .86), (-.06, 1),
                (.18, .93), (.37, .60), (.50, .06))
    sections = []
    for fore, width in stations:
        side = beam * width / 2
        raised = abs(fore) ** 2 * freeboard
        sections.append([(-side, fore * length, freeboard + raised),
                         (-side * .83, fore * length, .02 + raised),
                         (0, fore * length, -.37 * beam * width + raised),
                         (side * .83, fore * length, .02 + raised),
                         (side, fore * length, freeboard + raised)])
    vertices = [point for segment in sections for point in segment]
    panels = [(i, i + 1, i + 6, i + 5) for i in range(len(vertices) - 5) if i % 5 != 4]
    panels += [(index, index + 5, index + 9, index + 4) for index in range(0, len(vertices) - 5, 5)]
    body = mesh("Clinker hull and deck", vertices, panels, "dark_wood", flat=True)
    for shade in ("salt_blue", "maple"):
        body.data.materials.append(material(shade))
    uv = body.data.uv_layers.new()
    for poly in body.data.polygons:
        poly.material_index = 2 if poly.index >= (len(sections) - 1) * 4 else int(poly.index % 4 in (0, 3))
        for loop_index in poly.loop_indices:
            x, y, z = vertices[body.data.loops[loop_index].vertex_index]
            uv.data[loop_index].uv = (y / length + .5, (x / beam + .5) if poly.material_index == 2 else z / freeboard)
    for a, b in pairwise(sections):
        for rail in (0, 4):
            timber("Sheer rail", a[rail], b[rail], (.12, .12), "oak")


def cog():
    hull(6.5, 2.7, .53)
    for x, y in ((-.42, -.72), (.55, -.50), (.13, -1.90)):
        box("Sealed deck cargo", (x, y, .82), (.55, .55, .54), "oak", bevel=.04)
    timber("Main mast", (0, .05, .51), (0, .05, 5.35), (.18, .18), "dark_wood")
    timber("Yard", (-1.64, -.24, 4.92), (1.64, -.24, 4.92), (.12, .12), "oak")
    for side in (-1, 1):
        timber("Stays", (0, .05, 5.26), (side * 1.03, -.93, .58), (.045, .045), "salt_rope")
    vertices = [(x, -.24 - .49 * sin(tau / 2 * row / 6) * cos(x * .66), 4.87 - row * .42)
                for row in range(7) for x in (-1.48, -.99, -.49, 0, .49, .99, 1.48)]
    panels = [(i, i + 1, i + 8, i + 7) for i in range(42) if i % 7 != 6]
    sail = mesh("Wind-filled painted sail", vertices, panels, "salt_canvas")
    sail.data.materials.append(material("salt_sail_red"))
    uv = sail.data.uv_layers.new()
    for poly in sail.data.polygons:
        poly.material_index = int(poly.index % 6 in (2, 3))
        for loop_index in poly.loop_indices:
            vertex = sail.data.loops[loop_index].vertex_index
            uv.data[loop_index].uv = (vertex % 7 / 6, vertex // 7 / 6)
    thickness = sail.modifiers.new("Canvas thickness", "SOLIDIFY")
    thickness.thickness = .018
    bpy.context.view_layer.objects.active = sail
    bpy.ops.object.modifier_apply(modifier=thickness.name)


def skiff():
    hull(3.8, 1.32, .29)
    for y in (-.69, .29, .96):
        box("Rowing bench", (0, y, .35), (.96, .23, .105), "oak", bevel=.026)
    timber("Spare oar", (-.33, -1.19, .39), (-.26, 1.20, .40), (.052, .057), "maple")
    box("Flat paddle", (-.26, 1.24, .40), (.14, .32, .048), "maple", bevel=.015)


if __name__ == "__main__":
    for name, build in (("pier", pier), ("harbor-office", harbor_office), ("warehouse", warehouse),
                        ("beacon", beacon), ("cog", cog), ("skiff", skiff)):
        export(f"salt-{name}", build, OUTPUT, normalize=False)
