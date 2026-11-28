"""Render the guild's card textures and export its animated Blender scene.

blender -b --python-exit-code 1 -P tools/build_guild_cards.py -- \
    godot/assets/interiors/guild_cards .bench/guild-cards
"""
from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector


ASSETS, PREVIEW = (Path(path).resolve() for path in sys.argv[sys.argv.index("--") + 1:])
ASSETS.mkdir(parents=True, exist_ok=True)
PREVIEW.mkdir(parents=True, exist_ok=True)


def material(name, rgb, ink=False):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    m.roughness = .78
    m.use_nodes = True
    if ink:
        m.node_tree.nodes.clear()
        paint = m.node_tree.nodes.new("ShaderNodeEmission")
        paint.inputs["Color"].default_value = (*rgb, 1)
        output = m.node_tree.nodes.new("ShaderNodeOutputMaterial")
        m.node_tree.links.new(paint.outputs[0], output.inputs["Surface"])
    else:
        surface = m.node_tree.nodes.get("Principled BSDF")
        surface.inputs["Base Color"].default_value = (*rgb, 1)
        surface.inputs["Roughness"].default_value = .78
    return m


def polygon(name, vertices, paint, face_down=False):
    mesh = bpy.data.meshes.new(name)
    face = list(range(len(vertices)))
    mesh.from_pydata(vertices, [], [face[::-1] if face_down else face])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(paint)
    return obj


def rect(name, x, y, width, height, z, paint, face_down=False):
    corners = [(-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5)]
    return polygon(name, [(x + u * width, y + v * height, z) for u, v in corners], paint, face_down)


def circle(x, y, radius, z, paint):
    polygon("Pip", [(x + radius*cos(a*tau/20), y + radius*sin(a*tau/20), z) for a in range(20)], paint)


def text(body, x, y, size, paint):
    font = bpy.data.curves.new("Printed rank", "FONT")
    font.body, font.size, font.align_x, font.align_y = body, size, "CENTER", "CENTER"
    obj = bpy.data.objects.new(body, font)
    bpy.context.collection.objects.link(obj)
    obj.location = (x, y, .03)
    obj.data.materials.append(paint)


def suit(kind, x, y, size, paint):
    def shape(points):
        polygon("Suit", [(x + u*size, y + v*size, .03) for u, v in points], paint)
    def pip(u, v):
        circle(x + u*size, y + v*size, size*.24, .031, paint)
    if kind == 0:  # Spades
        shape([(-.43, -.08), (0, .54), (.43, -.08), (.14, -.15), (.08, -.29),
               (.22, -.48), (-.22, -.48), (-.08, -.29), (-.14, -.15)])
        pip(-.22, -.05)
        pip(.22, -.05)
    elif kind == 1:  # Hearts
        shape([(-.46, .12), (0, -.53), (.46, .12)])
        pip(-.22, .16)
        pip(.22, .16)
    elif kind == 2:  # Diamonds
        shape([(-.44, 0), (0, -.55), (.44, 0), (0, .55)])
    else:  # Clubs
        pip(0, .25)
        pip(-.23, -.02)
        pip(.23, -.02)
        shape([(-.24, -.48), (.24, -.48), (.08, -.28), (.08, .04),
               (-.08, .04), (-.08, -.28)])


def camera(at, look, ortho):
    bpy.ops.object.camera_add(location=at)
    cam = bpy.context.object
    cam.rotation_euler = (Vector(look) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.type, cam.data.ortho_scale = "ORTHO", ortho
    bpy.context.scene.camera = cam


def render(path, width, height, samples):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def clear():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.context.scene.view_settings.view_transform = "Standard"


clear()
paper = material("Parchment", (.83, .71, .51), True)
frame = material("Fine printed border", (.40, .26, .12), True)
wash = material("Ink wash", (.71, .56, .35), True)
black = material("Midnight ink", (.024, .046, .054), True)
red = material("Rust ink", (.39, .042, .026), True)
for row, ink in enumerate((black, red, red, black)):
    for column, rank in enumerate([*map(str, range(2, 11)), "J", "Q", "K", "A"]):
        x, y = column - 6, (1.5 - row) * 1.5
        rect("Stock", x, y, 1.001, 1.501, 0, paper)
        rect("Border", x, y, .93, 1.43, .01, frame)
        rect("Inset", x, y, .90, 1.40, .02, paper)
        circle(x, y, .29, .024, wash)
        suit(row, x, y, .44, ink)
        for side in (-1, 1):
            text(rank, x + side*.31, y - side*.56, .23, ink)
            suit(row, x + side*.31, y - side*.37, .135, ink)
camera((0, 0, 10), (0, 0, 0), 13)
render(ASSETS / "faces.png", 1248, 576, 8)

clear()
pine = material("Guild green", (.027, .105, .086), True)
gold = material("Stamped brass", (.69, .39, .105), True)
rect("Stock", 0, 0, 1.02, 1.52, 0, paper)
rect("Outer panel", 0, 0, .94, 1.44, .01, gold)
rect("Inner panel", 0, 0, .89, 1.39, .02, pine)
for row in range(-5, 6):
    for col in range(-3, 4):
        x, y = col*.117, row*.118
        polygon("Printer's diamond", [(x-.044, y, .03), (x, y-.043, .03),
                                     (x+.044, y, .03), (x, y+.043, .03)], gold)
circle(0, 0, .26, .035, pine)
circle(0, 0, .225, .036, gold)
circle(0, 0, .199, .037, pine)
polygon("Guild compass", [
    ((.178 if i % 2 == 0 else .06) * cos(i*pi/4),
     (.178 if i % 2 == 0 else .06) * sin(i*pi/4), .039) for i in range(8)
], gold)
camera((0, 0, 10), (0, 0, 0), 1.5)
render(ASSETS / "back.png", 192, 288, 8)

clear()
stock = material("Card paper", (.55, .33, .16))


def card(name, width=.205):
    height = width * 1.5
    root = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(root)
    bpy.ops.mesh.primitive_cube_add(size=1)
    core = bpy.context.object
    core.name = name + "Paper"
    core.dimensions = (width, height, .006)
    core.data.materials.append(stock)
    core.parent = root
    for suffix, z in [("Face", .0032), ("Back", -.0032)]:
        side = rect(name + suffix, 0, 0, width*.998, height*.998, z, stock, z < 0)
        side.parent = root
        uv = side.data.uv_layers.new()
        for loop in side.data.loops:
            px, py, _ = side.data.vertices[loop.vertex_index].co
            uv.data[loop.index].uv = (.5 + px/width, .5 + py/height * (1 if z > 0 else -1))
    return root


def pose(obj, frame, x, y, z, flip, angle=0):
    obj.location = (x, y, z)
    obj.rotation_euler = (flip, 0, angle)
    obj.keyframe_insert(data_path="location", frame=frame)
    obj.keyframe_insert(data_path="rotation_euler", frame=frame)


for i in range(4):
    deck = card(f"Deck{i}")
    pose(deck, 1, -.32, .02, .007 + i*.0068, pi, .12 + i*.014)
for name, side, delay in (("Near", -1, 0), ("Far", 1, 8)):
    obj = card(name)
    pose(obj, 1, -.32, .02, .035, pi, .13)
    pose(obj, 7 + delay, -.32, .02, .035, pi, .13)
    pose(obj, 17 + delay, -.14, side*.16, .133, pi-.23, side*.11)
    pose(obj, 28 + delay, .025, side*.272, .008, pi, side*.12)
    pose(obj, 47 + delay, .025, side*.272, .008, pi, side*.12)
    pose(obj, 55 + delay, .033, side*.272, .183, pi/2, side*.08)
    pose(obj, 66 + delay, .028, side*.272, .008, 0, side*.10)
    pose(obj, 186 + delay, .028, side*.272, .008, 0, side*.10)
    pose(obj, 204 + delay, -.15, side*.14, .13, pi/2, .12)
    pose(obj, 221 + delay, -.32, .02, .037 + delay*.001, pi, .13)

scene = bpy.context.scene
scene.name, scene.frame_start, scene.frame_end, scene.render.fps = "GuildCards", 1, 240, 24
scene.frame_set(1)
# Export the animation with neutral materials so Godot can reuse one atlas for every rank.
bpy.ops.export_scene.gltf(filepath=str(ASSETS / "table_cards.glb"), export_format="GLB",
                         export_animation_mode="SCENE", export_anim_scene_split_object=False,
                         export_force_sampling=True)


def textured_material(name, path, cell=None):
    paint = material(name, (.6, .4, .19))
    paint.use_nodes = True
    nodes = paint.node_tree.nodes
    links = paint.node_tree.links
    photo = nodes.new("ShaderNodeTexImage")
    photo.image = bpy.data.images.load(str(path), check_existing=True)
    if cell:
        mapping = nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (1/13, 1/4, 1)
        mapping.inputs["Location"].default_value = (cell[0]/13, (3-cell[1])/4, 0)
        uv = nodes.new("ShaderNodeTexCoord")
        links.new(uv.outputs["UV"], mapping.inputs["Vector"])
        links.new(mapping.outputs["Vector"], photo.inputs["Vector"])
    links.new(photo.outputs["Color"], nodes.get("Principled BSDF").inputs["Base Color"])
    return paint


back = textured_material("Guild card back", ASSETS / "back.png")
for obj in bpy.context.scene.objects:
    if obj.name.endswith("Back"):
        obj.data.materials[0] = back
for name, example in (("NearFace", (12, 1)), ("FarFace", (9, 3))):
    bpy.data.objects[name].data.materials[0] = textured_material(name + " sample", ASSETS / "faces.png", example)
walnut = material("Walnut table", (.13, .055, .022))
rect("Tabletop", 0, 0, 1.66, 1.20, 0, walnut)
bpy.ops.object.light_add(type="AREA", location=(-.65, -.65, 2.3))
bpy.context.object.data.energy, bpy.context.object.data.shape, bpy.context.object.data.size = 93, "DISK", 2.0
camera((.83, -1.46, 2.24), (-.13, 0, .01), 1.55)
for name, frame in (("dealing", 23), ("revealing", 62), ("showdown", 120), ("collecting", 208)):
    scene.frame_set(frame)
    render(PREVIEW / (name + ".png"), 720, 480, 16)
