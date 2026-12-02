"""Build the market, Salt Harbor and tavern furniture directly in Blender."""

from math import pi, sin
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.noise import noise

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_avatar_assets import ellipsoid
from build_guild_assets import masonry
from build_village_props import MATERIALS, PALETTE, box, cylinder, mesh, timber

ROOT = Path(__file__).resolve().parents[1] / "godot/assets"
SHADES = {
    "copper": (.53, .25, .085), "golden": (.59, .40, .14), "ivory": (.78, .68, .46),
    "bottle": (.14, .37, .30), "terracotta": (.61, .25, .14), "cobalt": (.13, .33, .46),
    "sardine": (.43, .58, .59), "leaf_green": (.35, .52, .17), "radish": (.61, .19, .13),
    "saltwood": (.33, .32, .26), "slate": (.15, .22, .24), "rope": (.54, .41, .24),
}
MATERIALS.update(SHADES)
CLOTH = {
    "herbs": (.18, .45, .35), "arrows": (.27, .37, .53), "fish": (.14, .40, .54),
    "pots": (.60, .23, .13), "produce": (.64, .42, .13), "auction": (.44, .19, .20),
}


def pixels_texture(name, width, height, values):
    image = bpy.data.images.new(name, width, height, alpha=False)
    image.pixels.foreach_set(values)
    image.pack()
    target = bpy.data.materials.new(name)
    target.use_nodes = True
    shader = target.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = .88
    texture = target.node_tree.nodes.new("ShaderNodeTexImage")
    texture.image = image
    target.node_tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    return target


def bake_palette(objects, name):
    shades = list(dict.fromkeys(material.name for obj in objects for material in obj.data.materials))
    tile, across = 64, 4
    rows = (len(shades) + across - 1) // across
    values = []
    for y in range(tile * rows):
        for x in range(tile * across):
            index = (y // tile) * across + x // tile
            shade = shades[min(index, len(shades) - 1)]
            tint, grain = PALETTE.get(shade, (MATERIALS[shade], (1, 1, 1)))
            point = Vector((x % tile / tile * 9 * grain[0], y % tile / tile * 9 * grain[1], .58))
            wash = .90 + .17 * noise(point) + .10 * noise(point * 3.6)
            values.extend((*[max(0, min(1, channel * wash)) for channel in tint], 1))
    palette = pixels_texture(name + "-painted-wood-and-goods", tile * across, tile * rows, values)
    index_for = {shade: index for index, shade in enumerate(shades)}
    for obj in objects:
        obj.select_set(True)
        project = obj.data.uv_layers.active is None
        uv = obj.data.uv_layers.active or obj.data.uv_layers.new()
        for face in obj.data.polygons:
            index = index_for[obj.data.materials[face.material_index].name]
            if project:
                axis = max(range(3), key=lambda coordinate: abs(face.normal[coordinate]))
                a, b = (coordinate for coordinate in range(3) if coordinate != axis)
                points = [obj.data.vertices[obj.data.loops[loop].vertex_index].co for loop in face.loop_indices]
                left, bottom = min(point[a] for point in points), min(point[b] for point in points)
                width = max(.01, max(point[a] for point in points) - left)
                height = max(.01, max(point[b] for point in points) - bottom)
                for point, loop in zip(points, face.loop_indices):
                    uv.data[loop].uv = ((point[a] - left) / width, (point[b] - bottom) / height)
            for loop in face.loop_indices:
                u, v = uv.data[loop].uv
                uv.data[loop].uv = ((index % across + (2 + 60 * max(0, min(1, u))) / tile) / across,
                                   (index // across + (2 + 60 * max(0, min(1, v))) / tile) / rows)
        obj.data.materials.clear()
        obj.data.materials.append(palette)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()


def canopy(kind, half_width, half_depth, center, ridge, rise):
    fabric = "canvas_" + kind
    size = 128
    values = []
    for y in range(size):
        for x in range(size):
            border = min(x, size - x - 1) < 4 or y < 8
            stripe = (x // 16) % 2 == 0
            tint = (.67, .54, .28) if border else CLOTH[kind] if stripe else (.77, .66, .44)
            weave = .94 + .075 * sin(x * 1.9) * sin(y * 2.4)
            values.extend((*[channel * weave for channel in tint], 1))
    material = pixels_texture(fabric, size, size, values)
    columns, rows = 24, 12
    vertices, faces = [], []
    for side in (-1, 1):
        offset = len(vertices)
        for row in range(rows + 1):
            t = row / rows
            for col in range(columns + 1):
                u = col / columns
                wave = (.020 * sin(u * pi * 16) - .036) * t ** 3
                vertices.append(((2 * u - 1) * half_width, center + side * t * half_depth,
                                 ridge - rise * t + wave))
        for row in range(rows):
            for col in range(columns):
                a = offset + row * (columns + 1) + col
                face = (a, a + 1, a + columns + 2, a + columns + 1)
                faces.append(face if side == 1 else face[::-1])
    cloth = mesh("Canvas", vertices, faces, "oak")
    cloth.data.materials.clear()
    cloth.data.materials.append(material)
    uv = cloth.data.uv_layers.new().data
    for loop in cloth.data.loops:
        within_panel = loop.vertex_index % ((columns + 1) * (rows + 1))
        row, col = divmod(within_panel, columns + 1)
        uv[loop.index].uv = (col / columns, 1 - row / rows)


def merchant_goods(kind):
    if kind == "herbs":
        for index, x in enumerate((-.52, -.34, -.13, .09, .29)):
            z = 1.10 + .03 * (index % 3)
            cylinder("Potion bottle", (x, -.08, .95), (x, -.08, z), .067, .050, ("bottle", "cobalt")[index % 2])
            cylinder("Cork stopper", (x, -.08, z), (x, -.08, z + .042), .033, .038, "ivory")
        for offset in (0, .075, .15):
            ellipsoid("Bundle of sage", (.50 - offset, .03, 1.01), (.065, .13, .034), "leaf_green")
    elif kind == "arrows":
        for index in range(7):
            x = -.47 + .13 * index
            tip = (x + .03 * (index % 3), -.27, 1.02)
            end = (x - .05, .15, .993)
            cylinder("Arrow shaft", end, tip, .016, .014, "rope")
            cylinder("Arrowhead", tip, (tip[0], -.35, 1.021), .036, 0, "slate")
            box("Fletching", (end[0], .102, 1.008), (.067, .080, .027), "ivory", bevel=.008)
        for x in (.36, .47, .53):
            ellipsoid("Sling stone", (x, -.16, .994), (.048, .045, .035), "stone")
    elif kind == "fish":
        box("Cold stone tray", (0, -.04, .969), (1.09, .44, .058), "cobalt", bevel=.03)
        for index in range(5):
            x = -.40 + index * .19
            y = -.03 + .035 * (index % 2)
            body = ellipsoid("Saltwater fish", (x, y, 1.023), (.064, .17, .035), "sardine")
            body.rotation_euler.z = .16 * (-1) ** index
            a = (x, y + .12, 1.026)
            mesh("Forked fish tail", [a, (x - .052, y + .24, 1.014),
                 (x, y + .21, 1.016), (x + .052, y + .23, 1.014)], [(0, 3, 2, 1)], "cobalt")
            ellipsoid("Fish eye", (x, y - .116, 1.043), (.015, .015, .008), "slate")
    elif kind == "pots":
        for index, x in enumerate((-.46, -.14, .22)):
            z = 1.11 + .052 * index
            y = -.04 + .04 * (index % 2)
            ellipsoid("Earthenware jug", (x, y, z - .018), (.126, .102, z - .97), "terracotta")
            cylinder("Painted lip", (x, y, z + .07), (x, y, z + .10), .066, .078, "copper")
        for z in (.987, 1.019, 1.051):
            cylinder("Stacked bowl", (.48, -.09, z), (.48, -.09, z + .034), .10, .13, "ivory")
    elif kind == "produce":
        for index in range(8):
            x = -.47 + .135 * index
            y = -.10 + .19 * (index % 2)
            shade = ("leaf_green", "radish", "golden")[index % 3]
            ellipsoid("Market vegetable", (x, y, 1.027), (.069, .075, .068), shade)
            if index % 3:
                ellipsoid("Vegetable top", (x, y, 1.097), (.027, .039, .029), "leaf_green")


def stall(kind):
    for x in (-.62, .62):
        for y in (-.26, .26):
            timber("Counter leg", (x, y, 0), (x * .95, y, .93), (.09, .09), "dark_wood")
        timber("Awning upright", (x, .22, .09), (x, .22, 1.98), (.082, .082), "oak")
        timber("Knee brace", (x, .21, 1.58), (x * .53, .21, 1.93), (.054, .055), "oak")
    for index in range(6):
        x = (index - 2.5) * .213
        box("Counter face board", (x, -.244, .56), (.206, .085, .54),
            ("oak", "maple")[index % 2], bevel=.016)
    for y in (-.17, 0, .17):
        box("Counter top board", (0, y, .91), (1.35, .166, .092), "maple", bevel=.021)
    timber("Cloth ridge pole", (-.80, .22, 1.96), (.80, .22, 1.96), (.055, .059), "dark_wood")
    for x in (-.50, .50):
        box("Iron counter strap", (x, -.301, .66), (.036, .024, .44), "slate", bevel=.008)
    merchant_goods(kind)
    canopy(kind, .79, .62, .22, 1.99, .29)


def podium():
    for index in range(8):
        x = (index - 3.5) * .39
        box("Platform deck board", (x, 0, .405), (.38, 1.74, .083),
            ("oak", "maple")[index % 2], bevel=.016)
    for y in (-.74, .74):
        box("Platform sill", (0, y, .22), (3.13, .15, .38), "dark_wood", bevel=.026)
    for x in (-1.45, -.48, .48, 1.45):
        box("Platform pier", (x, 0, .19), (.13, 1.74, .36), "oak", bevel=.022)
    box("Auction step tread", (0, -.99, .122), (1.39, .40, .22), "oak", bevel=.03)
    box("Lot display mantel", (.33, .17, .85), (1.54, .61, .12), "maple", bevel=.028)
    box("Lot display trestle", (.33, .27, .64), (1.35, .16, .36), "dark_wood", bevel=.022)
    cylinder("Bell foot", (.79, .24, .907), (.79, .24, .947), .16, .14, "golden")
    cylinder("Auction bell", (.79, .24, .947), (.79, .24, 1.14), .15, .060, "copper")
    cylinder("Bell knob", (.79, .24, 1.14), (.79, .24, 1.18), .042, .042, "golden")
    for x in (-1.46, 1.46):
        timber("Shelter upright", (x, .68, .45), (x, .68, 2.63), (.13, .13), "dark_wood")
        timber("Wooden braces", (x, .68, 2.16), (x * .68, .68, 2.59), (.07, .07), "oak")
    timber("Shelter ridge", (-1.54, .68, 2.60), (1.54, .68, 2.60), (.07, .07), "dark_wood")
    box("Chalkboard frame", (-.68, .81, 1.67), (1.59, .095, .77), "oak", bevel=.022)
    box("Chalkboard slate", (-.68, .755, 1.67), (1.44, .027, .64), "slate", bevel=.012)
    canopy("auction", 1.56, 1.0, .68, 2.65, .36)


def harbor_crane():
    for x in (-.43, .39):
        timber("Salt-worn base sleeper", (x, -.45, .065), (x, .48, .065), (.18, .13), "saltwood")
        timber("Mast angle brace", (x, .18, .18), (0, .03, 1.15), (.11, .13), "oak")
    timber("Crane mast", (0, 0, .12), (0, 0, 3.23), (.24, .25), "saltwood")
    timber("Tapered boom", (.12, 0, 2.76), (-1.59, 0, 3.10), (.16, .19), "oak")
    timber("Diagonal boom brace", (0, 0, 1.87), (-1.08, 0, 2.99), (.105, .14), "oak")
    for height in (.83, 2.20, 2.73):
        box("Crane iron bands", (0, 0, height), (.27, .28, .095), "slate", bevel=.014)
    for x, z in ((.03, 1.26), (-1.53, 3.10)):
        cylinder("Winch axle", (x, -.233, z), (x, .205, z), .044, .044, "slate")
        cylinder("Grooved winch wheel", (x, -.235, z), (x, -.13, z),
                 .215 if x > 0 else .105, .215 if x > 0 else .105, "copper")
    cylinder("Hanging hemp tackle", (-1.53, -.16, 3.10), (-1.53, -.16, 1.86), .018, .018, "rope")
    for a, b in zip(((0, 0), (-.06, -.13), (.02, -.19), (.12, -.13)),
                    ((-.06, -.13), (.02, -.19), (.12, -.13), (.13, -.04))):
        cylinder("Forged cargo hook", (-1.53 + a[0], -.16, 1.86 + a[1]),
                 (-1.53 + b[0], -.16, 1.86 + b[1]), .029, .027, "slate")


def harbor_net():
    for x in (-.61, .61):
        timber("Net drying upright", (x, .036, 0), (x, 0, 1.55), (.084, .085), "saltwood")
        timber("Net rack splay", (x, .31, 0), (x, .02, .82), (.075, .076), "oak")
    timber("Net drying rail", (-.66, 0, 1.49), (.66, 0, 1.49), (.066, .067), "saltwood")
    for index in range(11):
        x = (index - 5) * .105
        drop = .27 * (1 - abs(x) / .59)
        cylinder("Braided net warp", (x, -.03, 1.47), (x, -.08, .57 - drop), .012, .012, "rope")
    for row in range(7):
        z = 1.4 - row * .13
        sag = row * .028
        for index in range(6):
            x = (index - 3) * .175
            cylinder("Braided net weft", (x, -.035 - row * .006, z - sag * (1 - abs(x) / .55)),
                     (x + .175, -.035 - row * .006, z - sag * (1 - abs(x + .175) / .55)), .011, .011, "rope")
    for x in (-.39, -.14, .16, .42):
        ellipsoid("Net float", (x, -.06, 1.47), (.058, .045, .041), "copper")


def tavern_bar():
    for index in range(16):
        y = (index - 7.5) * .31
        box("Bar front stave", (-.265, y, .51), (.09, .30, .88),
            ("dark_wood", "oak", "oak")[index % 3], bevel=.025)
        if index % 3 == 1:
            box("Recessed copper ornament", (-.321, y, .54), (.026, .107, .38), "copper", bevel=.019)
    for x in (-.20, 0, .20):
        box("Bar top timber", (x, 0, .996), (.194, 5.20, .13), "maple", bevel=.029)
    for z in (.20, .80):
        box("Carved oak rail", (-.322, 0, z), (.067, 5.08, .105), "oak", bevel=.022)
    cylinder("Copper foot rail", (-.37, -2.47, .19), (-.37, 2.47, .19), .033, .033, "copper")
    for y in (-2.2, -.72, .79, 2.19):
        cylinder("Foot rail bracket", (-.37, y, .19), (-.22, y, .19), .029, .029, "copper")
    for y in (-2.32, .74, 2.20):
        cylinder("Tankard body", (.10, y, 1.061), (.10, y, 1.210), .066, .070, "golden")
        cylinder("Tankard rim", (.10, y, 1.208), (.10, y, 1.223), .075, .075, "copper")


def square_well():
    for row, (bottom, top, inner, outer) in enumerate(((0, .13, .52, .76), (.13, .34, .52, .68),
                                                       (.34, .55, .52, .69), (.55, .70, .51, .75))):
        for index in range(12):
            angle = (index + .5 * (row % 2)) * pi / 6
            width = pi / 12 - .009
            shade = ("ashlar", "stone", "sandstone")[(index * 2 + row) % 3]
            masonry("Dressed limestone block", angle - width, angle + width, inner, outer, bottom, top, shade)
    cylinder("Stone basin floor", (0, 0, 0), (0, 0, .13), .59, .59, "stone")
    for x in (-.61, .61):
        timber("Carved well upright", (x, .04, .30), (x, .04, 2.19), (.115, .115), "oak")
        box("Copper post band", (x, .04, 1.32), (.14, .14, .085), "copper", bevel=.014)
        timber("Ridgeline brace", (x, .04, 1.64), (x * .55, .04, 2.17), (.075, .081), "dark_wood")
    cylinder("Oak winding drum", (-.68, .04, 1.38), (.68, .04, 1.38), .072, .072, "dark_wood")
    for x in (-.71, .66):
        cylinder("Crank collar", (x, .04, 1.38), (x + .065, .04, 1.38), .082, .082, "copper")
    timber("Crank handle", (.73, .04, 1.38), (.79, -.15, 1.29), (.056, .051), "oak")
    cylinder("Bucket rope", (-.14, -.01, 1.36), (-.14, -.04, .87), .019, .019, "rope")
    cylinder("Copper bucket", (-.14, -.04, .69), (-.14, -.04, .88), .105, .133, "copper")
    cylinder("Bucket iron lip", (-.14, -.04, .864), (-.14, -.04, .887), .139, .139, "golden")
    for side in (-1, 1):
        for row in range(4):
            y = side * (.10 + row * .17)
            for col in range(8):
                x = (col - 3.5) * .23 + .025 * (row % 2)
                z = 2.55 - .53 * abs(y)
                tile = box("Split teal shingle", (x, y, z), (.224, .224, .063),
                           ("roof_light", "roof_teal", "roof_teal")[(row + col) % 3], bevel=.019)
                tile.rotation_euler.x = -side * .49
    box("Copper ridgeline", (0, 0, 2.587), (1.94, .13, .082), "copper", bevel=.018)
    for x in (-.96, .96):
        ellipsoid("Ridge finial", (x, 0, 2.64), (.065, .066, .092), "golden")


def export(path, build):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build()
    bpy.ops.object.select_all(action="DESELECT")
    solids = [obj for obj in bpy.context.scene.objects if obj.name != "Canvas"]
    bake_palette(solids, path.stem)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", export_animations=False,
                             export_image_format="JPEG", export_jpeg_quality=90)


if __name__ == "__main__":
    assets = {ROOT / "market" / (kind + ".glb"): lambda kind=kind: stall(kind)
              for kind in ("herbs", "arrows", "fish", "pots", "produce")}
    assets.update({ROOT / "market/auction.glb": podium, ROOT / "market/harbor-crane.glb": harbor_crane,
                   ROOT / "market/harbor-net.glb": harbor_net, ROOT / "tavern/long-bar.glb": tavern_bar,
                   ROOT / "village/square-well.glb": square_well})
    for asset, builder in assets.items():
        export(asset, builder)
