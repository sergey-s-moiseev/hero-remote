"""Build small village and tavern props used with the Meshy buildings."""

from math import cos, pi, sin, tau
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Matrix, Vector
from mathutils.noise import noise, turbulence

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_avatar_assets import MATERIALS, material, name_and_finish
from build_guild_assets import box, cylinder, mesh
from hero_pair_preview.fit_gear_props import bounds

OUTPUT = Path(__file__).resolve().parents[1] / "godot/assets/village"
# Limestone from the Meshy well and quarry office, oak from the auction stall
# and the teal shutters from the cottage guided these linear paint colors.
PALETTE = {
    "stone": ((.58, .53, .44), (1, 1, 1)),
    "oak": ((.54, .32, .17), (2, .3, 1)),
    "dark_wood": ((.35, .20, .11), (2, .3, 1)),
    "maple": ((.66, .44, .24), (2, .3, 1)),
    "iron": ((.28, .28, .24), (1, 1, 1)),
    "roof_teal": ((.17, .29, .26), (1, 1, 1)),
    "roof_light": ((.25, .38, .32), (1, 1, 1)),
    "moss": ((.38, .45, .20), (1, 1, 1)),
    "leaf": ((.49, .54, .24), (1, 1, 1)),
    "deep_green": ((.30, .40, .20), (1, 1, 1)),
    "hearth_stone": ((.41, .33, .25), (1, 1, 1)),
    "ashlar": ((.55, .45, .35), (1, 1, 1)),
    "soot": ((.072, .049, .035), (1, 1, 1)),
    "ember": ((.96, .24, .032), (1, 1, 1)),
}
MATERIALS.update({name: color for name, (color, _) in PALETTE.items()})


def paint(material):
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = .87
    rgb, grain = PALETTE[material.name]
    size = 128
    pixels = []
    for y in range(size):
        for x in range(size):
            point = Vector((6 * grain[0] * x / size, 6 * grain[1] * y / size, .78))
            wash = .89 + .19 * noise(point) + .10 * turbulence(point * 2.8, 3, False)
            pixels.extend((*[min(1, channel * wash) for channel in rgb], 1))
    image = bpy.data.images.new(material.name, width=size, height=size, alpha=False)
    image.pixels.foreach_set(pixels)
    image.pack()
    texture = material.node_tree.nodes.new("ShaderNodeTexImage")
    texture.image = image
    material.node_tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    if material.name == "ember":
        shader.inputs["Emission Color"].default_value = (.72, .13, .016, 1)
        shader.inputs["Emission Strength"].default_value = 1.15


def timber(name, a, b, thickness, shade="oak"):
    start, end = Vector(a), Vector(b)
    axis = end - start
    piece = box(name, (start + end) / 2, (*thickness, axis.length), shade, bevel=.016)
    piece.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
    return piece


def barrel():
    rings = [(0, .38), (.13, .43), (.49, .49), (.82, .43), (.94, .38)]
    count = 14
    vertices = [(radius * cos(i * tau/count), radius * sin(i * tau/count), z)
                for z, radius in rings for i in range(count)]
    faces = []
    for level in range(len(rings) - 1):
        for i in range(count):
            a, b = level * count+i, level * count+(i+1) % count
            faces.append((a, b, b+count, a+count))
    body = mesh("Curved oak staves", vertices, faces, "oak", flat=True)
    body.data.materials.append(material("dark_wood"))
    uv = body.data.uv_layers.new()
    for face in body.data.polygons:
        face.material_index = int(face.index % count % 4 == 0)
        for corner, index in enumerate(face.loop_indices):
            vertex = body.data.vertices[body.data.loops[index].vertex_index].co
            uv.data[index].uv = (float(corner in (1, 2)), vertex.z)
    for z, radius in ((.13, .446), (.76, .454)):
        cylinder("Iron barrel hoop", (0, 0, z), (0, 0, z+.06), radius, radius, "iron")
    cylinder("Barrel lid", (0, 0, .90), (0, 0, .936), .37, .37, "maple")
    for x in (-.22, -.08, .08, .22):
        box("Lid stave seam", (x, 0, .937), (.012, 2 * (.35**2-x*x)**.5, .006), "dark_wood",
            bevel=0)


def bench():
    for y in (-.27, -.12, .035):
        box("Seat plank", (0, y, .46), (1.63, .142, .095), "maple", bevel=.024)
    for z in (.69, .86):
        board = box("Curved-edge back plank", (0, .17, z), (1.61, .083, .133), "oak", bevel=.025)
        board.rotation_euler.x = -.14
    for x in (-.60, .60):
        timber("Rear upright", (x, .15, 0), (x, .22, .93), (.11, .13), "dark_wood")
        timber("Splayed front leg", (x, -.28, 0), (x, -.21, .47), (.12, .12), "dark_wood")
        timber("Bench support", (x, -.27, .39), (x, .20, .39), (.10, .08), "dark_wood")
        for z in (.69, .86):
            cylinder("Iron fastener", (x, .104, z), (x, .12, z), .022, .022, "iron")


def tree(subdivisions=3):
    rng = Random(305)
    trunk = [(0, 0, 0), (.04, -.015, .61), (-.10, .05, 1.24), (.10, .12, 1.94)]
    radii = [.235, .177, .137, .084]
    for a, b, low, high in zip(trunk, trunk[1:], radii, radii[1:]):
        cylinder("Curved old trunk", a, b, low, high, "dark_wood")
    clusters = [(-.56, .10, 1.98, .72), (.58, .16, 2.16, .75),
                (-.08, -.61, 2.24, .72), (-.26, .55, 2.32, .65),
                (.13, .02, 2.71, .79)]
    for x, y, z, radius in clusters:
        cylinder("Forked branch", trunk[2], (x, y, z), .102, .041, "oak")
        for index in range(5):
            offset = Vector((rng.uniform(-.37, .37), rng.uniform(-.38, .38), rng.uniform(-.27, .29)))
            center = Vector((x, y, z)) + offset
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdivisions, radius=radius*.65, location=center)
            crown = bpy.context.object
            name_and_finish(crown, "Sculpted leaf cluster", ("moss", "leaf", "deep_green")[index % 3], None)
            for vertex in crown.data.vertices:
                vertex.co *= 1 + .16 * noise(vertex.co * 4.0 + center)
                vertex.co.z *= .85
    for angle in (.5, 2.6, 4.5):
        cylinder("Root flare", (0, 0, .25), (.32*cos(angle), .32*sin(angle), .024),
                 .12, .023, "dark_wood")


def ferry_shelter():
    for x in (-.79, .79):
        for y in (-.36, .36):
            timber("Oak roof post", (x, y, 0), (x, y, 1.57), (.13, .13), "dark_wood")
            timber("Roof brace", (x, y, 1.16), (x*.62, y, 1.57), (.09, .08))
    for side in (-1, 1):
        for row in range(4):
            y = side * (.11 + row*.127)
            for index in range(9):
                x = (index-4)*.222 + .033*(row % 2)
                tile = box("Overlapping slate shingle", (x, y, 1.9-abs(y)*.57),
                           (.226, .19, .064), ("roof_teal", "roof_light")[(row+index) % 2])
                tile.rotation_euler.x = -side*.51
    timber("Canopy ridge", (-1.05, 0, 1.90), (1.05, 0, 1.90), (.105, .13), "dark_wood")
    for y in (.14, .30):
        box("Shelter seat", (0, y, .40), (1.45, .16, .08), "maple")
    for x in (-.61, .61):
        box("Seat leg", (x, .22, .19), (.12, .26, .38), "dark_wood")


def quarry_cart():
    for side in (-1, 1):
        for y in (-.40, .40):
            a = (side*.52, y, .24)
            b = (side*.43, y, .24)
            cylinder("Cart wheel", a, b, .235, .235, "dark_wood")
            cylinder("Wheel hub", (side*.55, y, .24), b, .083, .083, "maple")
    for x in (-.28, -.09, .09, .28):
        box("Cart bed plank", (x, 0, .37), (.174, 1.00, .10), "oak")
    for x in (-.37, .37):
        for z in (.44, .55, .66):
            box("Cart side stave", (x, 0, z), (.09, 1.04, .102), "maple")
        timber("Cart handle", (x, -.31, .41), (x, -.87, .46), (.08, .08))
    for y in (-.47, .47):
        box("Cart end gate", (0, y, .53), (.71, .08, .27), "oak")
    for x, y, z in ((-.18, -.15, .48), (.18, .09, .49), (-.10, .23, .57), (.06, -.04, .63)):
        stone = box("Quarried limestone", (x, y, z), (.31, .28, .21), "stone", bevel=.055)
        stone.rotation_euler = (.12, -.22, x*7)


def hearth():
    box("Bevelled hearthstone", (0, -.11, .073), (1.40, .87, .146), "hearth_stone", bevel=.053)
    box("Soot-blackened firebox back", (0, .25, .57), (1.08, .16, .89), "soot", bevel=.036)
    for side in (-1, 1):
        for index in range(3):
            box("Hand-dressed fireplace jamb", (side*(.52-.012*index), .03, .24+.17*index),
                (.252, .54, .175), ("hearth_stone", "ashlar")[(index + side) % 2], bevel=.032)
    for index in range(7):
        angle = (index+.5)*pi/7
        stone = box("Carved arch block", (.49*cos(angle), -.185, .62+.40*sin(angle)),
                    (.23, .34, .245), ("ashlar", "hearth_stone")[index % 2], bevel=.039)
        stone.rotation_euler.y = -angle
    box("Heavy oak mantel", (0, .03, 1.14), (1.31, .64, .13), "oak", bevel=.042)
    for x, z, width in ((-.30, 1.27, .48), (.20, 1.27, .47), (.02, 1.43, .83)):
        box("Chimney stone", (x, .19, z), (width, .37, .16), "hearth_stone", bevel=.024)
    cylinder("Partly burnt oak", (-.35, -.37, .19), (.35, -.23, .205), .081, .075, "dark_wood")
    cylinder("Split firewood", (-.31, -.20, .23), (.27, -.41, .22), .062, .069, "soot")
    for index in range(7):
        x = (index - 3) * .083
        y = -.37 + .072 * (index % 3)
        coal = box("Glowing ember", (x, y, .185 + .027*(index % 3)), (.088, .083, .063), "ember", bevel=.026)
        coal.rotation_euler.z = index*.78


def export(name, build, output_dir, *, normalize=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    build()
    bpy.context.view_layer.update()
    objects = list(bpy.context.scene.objects)
    if normalize:
        normalize_bounds(objects)
    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    joined = bpy.context.object
    joined.name = name
    for material in joined.data.materials:
        paint(material)
    bpy.ops.export_scene.gltf(filepath=str(output_dir / f"{name}.glb"), export_format="GLB",
                             export_animations=False, export_image_format="JPEG", export_jpeg_quality=87)


def normalize_bounds(objects):
    points = [obj.matrix_world @ vertex.co for obj in objects for vertex in obj.data.vertices]
    low, high = bounds(points)
    size = high - low
    origin = (high + low) / 2
    origin.z = low.z
    for obj in objects:
        transform = obj.matrix_world.copy()
        obj.matrix_world = Matrix.Identity(4)
        for vertex in obj.data.vertices:
            point = transform @ vertex.co
            vertex.co = [(point[axis] - origin[axis]) / size[axis] for axis in range(3)]


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    assets = {"barrel": barrel, "bench": bench, "tree": tree,
              "ferry-shelter": ferry_shelter, "quarry-cart": quarry_cart, "hearth": hearth}
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else assets
    for name in names:
        export(name, assets[name], OUTPUT.parent / "tavern" if name == "hearth" else OUTPUT)
