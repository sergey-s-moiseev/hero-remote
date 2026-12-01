"""Build textured scenery for the Sypuchiy Ring in Blender."""

from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_village_props import MATERIALS, PALETTE, box, cylinder, mesh, name_and_finish, paint, timber


OUTPUT = Path(__file__).resolve().parents[1] / "godot/assets/arena"
COLORS = {
    "teal": (.19, .39, .38),
    "russet": (.40, .22, .13),
    "blue": (.15, .27, .39),
    "ochre": (.47, .32, .13),
}
PALETTE.update({
    "brass": ((.53, .34, .15), (1, 1, 1)),
    "parchment": ((.70, .57, .35), (1, 1, 1)),
    "sand": ((.61, .41, .23), (1, 1, 1)),
})
MATERIALS.update({name: PALETTE[name][0] for name in ("brass", "parchment", "sand")})


def cloth_texture(color):
    size = 128
    image = bpy.data.images.new("Stitched guild linen", size, size, alpha=False)
    pixels = []
    for row in range(size):
        v = row / (size - 1)
        for column in range(size):
            u = column / (size - 1)
            weave = .92 + .06 * ((column + row) % 2) + .045 * sin(22 * pi * u) * cos(12 * pi * v)
            diamond = abs(u - .5) + 1.18 * abs(v - .55)
            binding = min(u, 1 - u, v, 1 - v) < .042
            ring = .17 < diamond < .21
            sun = (u - .5) ** 2 + (1.2 * (v - .55)) ** 2 < .063 ** 2
            thread = (.77, .59, .30) if ring or sun else (.64, .46, .24) if binding else color
            pixels.extend((*[min(1, channel * weave) for channel in thread], 1))
    image.pixels.foreach_set(pixels)
    image.pack()
    return image


def pennant(color):
    cylinder("Oak mast", (0, 0, 0), (0, 0, 2.61), .087, .054, "dark_wood")
    cylinder("Brass collar", (0, 0, 2.54), (0, 0, 2.67), .073, .059, "brass")
    cylinder("Crossbar", (-.08, 0, 2.47), (.72, 0, 2.47), .039, .032, "oak")
    for x in (.12, .35, .59):
        box("Linen loop", (x, 0, 2.44), (.043, .075, .14), "dark_wood", bevel=.012)

    columns, rows = 12, 12
    vertices = []
    faces = []
    for row in range(rows + 1):
        v = row / rows
        for column in range(columns + 1):
            u = column / columns
            notch = .18 * (1 - abs(2 * u - 1))
            vertices.append((.10 + .54 * u, .047 * v * sin(2 * pi * u - 2.2 * v),
                             2.43 - v * (.89 - notch)))
    for row in range(rows):
        for column in range(columns):
            start = row * (columns + 1) + column
            faces.append((start, start + columns + 1, start + columns + 2, start + 1))
    cloth = mesh("Pennant", vertices, faces, "oak")
    cloth.data.materials.clear()
    material = bpy.data.materials.new("Embroidered linen")
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = .94
    texture = material.node_tree.nodes.new("ShaderNodeTexImage")
    texture.image = cloth_texture(color)
    material.node_tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    cloth.data.materials.append(material)
    uv = cloth.data.uv_layers.new().data
    for loop in cloth.data.loops:
        row, column = divmod(loop.vertex_index, columns + 1)
        uv[loop.index].uv = (column / columns, 1 - row / rows)


def ring():
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=3.55, radius2=3.50,
                                   depth=.09, location=(0, 0, -.012))
    name_and_finish(bpy.context.object, "Sand", "sand", None)
    for index in range(40):
        angle = tau * index / 40
        corners = (angle - .074, angle + .074)
        top = .075 + .009 * sin(index * 2.4)
        vertices = [(radius * cos(a), radius * sin(a), height)
                    for height, inner, outer in ((-.035, 3.44, 3.62), (top, 3.46, 3.60))
                    for radius in (inner, outer) for a in corners]
        faces = [(1, 3, 2, 0), (4, 6, 7, 5), (0, 2, 6, 4),
                 (3, 1, 5, 7), (0, 4, 5, 1), (2, 3, 7, 6)]
        mesh("Kerbstone", vertices, faces, "stone" if index % 3 else "ashlar", flat=True)


def rail():
    timber("Oak post", (.72, 0, 0), (.69, .02, .85), (.135, .14), "dark_wood")
    timber("Lower rail", (-.76, .035, .256), (.75, .038, .29), (.105, .105))
    timber("Upper rail", (-.76, .035, .615), (.75, .038, .63), (.13, .105))
    for height in (.28, .62):
        box("Iron pin", (.70, -.047, height), (.046, .036, .048), "iron", bevel=.010)


def bench():
    for side in (-1, 1):
        for depth in (-.135, .135):
            timber("Splay leg", (1.38 * side, depth * 1.35, 0),
                   (1.32 * side, depth, .41), (.14, .16), "dark_wood")
        timber("Leg brace", (1.34 * side, -.19, .20), (1.34 * side, .19, .20), (.08, .08), "dark_wood")
    timber("Long stretcher", (-1.44, 0, .211), (1.44, 0, .211), (.11, .11), "dark_wood")
    for offset, shade in ((-.12, "oak"), (0, "maple"), (.12, "oak")):
        box("Seat plank", (0, offset, .43), (3.50, .111, .087), shade, bevel=.018)


def judge_table():
    for side in (-1, 1):
        for depth in (-.25, .25):
            timber("Table leg", (.49 * side, depth, 0), (.45 * side, depth * .9, .76), (.091, .091), "dark_wood")
        timber("Leg crossbar", (.45 * side, -.25, .31), (.45 * side, .25, .31), (.08, .08), "dark_wood")
    for offset in (-.24, 0, .24):
        box("Table plank", (0, offset, .78), (1.18, .234, .10), "oak", bevel=.022)
    for start, end, lower, upper in ((.838, .866, .141, .139), (.866, .924, .139, .102),
                                     (.924, 1.005, .102, .069), (1.005, 1.04, .069, .037),
                                     (1.04, 1.090, .025, .022)):
        cylinder("Judge bell", (.30, .08, start), (.30, .08, end), lower, upper, "brass")
    box("Closed ledger", (-.28, -.07, .851), (.37, .265, .043), "dark_wood", bevel=.011)
    box("Ledger leaves", (-.27, -.07, .850), (.37, .239, .025), "parchment", bevel=.008)


def gate():
    for side in (-1, 1):
        timber("Gateway post", (0, side * .79, 0), (.025, side * .79, 1.78), (.185, .175), "dark_wood")
        box("Iron boot", (0, side * .79, .09), (.20, .190, .17), "iron", bevel=.021)
        timber("Knee brace", (0, side * .77, 1.30), (0, side * .44, 1.65), (.102, .108), "dark_wood")
        cylinder("Cap", (.025, side * .79, 1.75), (.025, side * .79, 1.84), .092, .073, "brass")
    box("Lintel", (0, 0, 1.66), (.20, 1.88, .16), "oak", bevel=.039)


def export(name, build, *, separate=()):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build()
    parts = [obj for obj in bpy.context.scene.objects if obj.name not in separate]
    if len(parts) > 1:
        for obj in bpy.context.selected_objects:
            obj.select_set(False)
        for obj in parts:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        bpy.ops.object.join()
        parts[0].name = name
    for material in bpy.data.materials:
        if material.name in PALETTE and material.name != "sand":
            paint(material)
    bpy.ops.export_scene.gltf(filepath=str(OUTPUT / f"{name}.glb"),
                             export_format="GLB", export_animations=False)


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for name, color in COLORS.items():
        export(f"pennant-{name}", lambda: pennant(color), separate=("Pennant",))
    export("ring", ring, separate=("Sand",))
    export("rail", rail)
    export("bench", bench)
    export("judge-table", judge_table)
    export("gate", gate)
