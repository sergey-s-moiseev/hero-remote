"""Build draped game capes at the base of the neck in avatar metres.

blender --background --python-exit-code 2 --python tools/build_cape_gear.py
"""

from math import cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector


OUTPUT = Path(__file__).resolve().parents[1] / "godot/assets/gear"
ROWS, COLUMNS = 36, 44
# Section rows are (progress, half-width, centre depth, side depth, centre height, side height).
# Positive depth is behind the avatar. The shared shoulder yoke curls towards the chest.
YOKE = (
    (0.00, .133, .202, .030, .005, -.037),
    (.07, .201, .252, .084, -.062, -.076),
    (.17, .271, .273, .168, -.125, -.113),
    (.27, .328, .294, .218, -.203, -.206),
)
CUTS = {
    "cloth": ((.52, .298, .243, .146, -.454, -.392), (1., .330, .280, .202, -.910, -.798)),
    "carpet": ((.52, .312, .258, .163, -.462, -.420), (1., .353, .307, .232, -.934, -.881)),
    "banner": ((.52, .298, .262, .165, -.459, -.417), (1., .304, .302, .227, -.918, -.907)),
    "pack": ((.52, .268, .260, .158, -.405, -.337), (1., .213, .282, .198, -.654, -.577)),
    "wing": ((.52, .325, .269, .164, -.396, -.372), (1., .315, .327, .232, -.756, -.681)),
    "hide": ((.52, .322, .262, .181, -.393, -.353), (1., .294, .310, .223, -.759, -.693)),
    "patched": ((.52, .303, .260, .154, -.442, -.392), (1., .342, .291, .197, -.894, -.803)),
}
ASSETS = {
    "cloth_cloak": "cloth",
    "banner_cloak": "banner",
    "pack_cloak": "pack",
    "wing_cloak": "wing",
    "kover_cloak": "carpet",
    "fur_mantle": "hide",
    "patchwork_cape": "patched",
}


def finish(name, roughness, texture=None, metallic=0.0):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    shader = material.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    if texture:
        image_node = material.node_tree.nodes.new("ShaderNodeTexImage")
        image_node.image = texture
        material.node_tree.links.new(image_node.outputs["Color"], shader.inputs["Base Color"])
    return material


def fabric_texture(variant, trim=False):
    size = 256
    y, x = np.mgrid[:size, :size] / (size - 1)
    noise = np.random.default_rng(970).normal(0, .029, (size, size))
    weave = .058 * np.sin(tau * 56 * x) + .040 * np.sin(tau * 62 * y + .62 * np.sin(tau * 56 * x))
    folds = .06 * np.sin(x * 31 + y * 3) + .048 * np.sin(x * 61 - y * 8)
    shade = .81 + noise + weave + folds + .09 * np.sin(y * 9 + x * 5)
    edge = np.minimum(x, 1 - x)
    stitch = (np.cos(tau * 84 * y) > .18) & (np.abs(edge - .047) < .005)
    stitch |= (np.cos(tau * 55 * x) > .18) & (np.abs(y - .045) < .006)
    shade = np.where(stitch, .97, shade)
    if variant == "carpet":
        # A flat-weave border and a larger medallion read at the game camera distance.
        u = (x - .5) * 2
        v = (y - .40) * 2
        diamond = np.abs(u) + .78 * np.abs(v)
        medallion = ((diamond > .40) & (diamond < .53)) | ((diamond > .22) & (diamond < .28))
        vines = (np.abs(edge - .105 - .019 * np.cos(y * tau * 10)) < .014) & (y < .76)
        keys = (np.abs(y - .138) < .036) & (np.cos(u * tau * 7 + .6 * np.sign(v)) > -.12)
        shade = np.where(medallion | vines | keys, .91 + weave + noise, shade * .66)
    elif variant == "banner":
        diamond = np.abs(x - .5) + .75 * np.abs(y - .44)
        rays = (np.abs(x - .5) < .020) | (np.abs(y - .44) < .013)
        emblem = ((diamond > .127) & (diamond < .151)) | ((diamond < .112) & rays)
        shade = np.where(emblem, .97 + noise, shade * .72)
    elif variant == "patched":
        left = (x < .39 - .08 * y) & (y < .58)
        right = (x > .63 + .09 * y) & (y > .27)
        cross = (x > .35) & (x < .64) & (y < .33 + x * .12)
        shade *= np.select((left, right, cross), (.60, .84, .72), 1.)
        seams = (np.abs(x - .39 + .08 * y) < .009) & (y < .58)
        seams |= (np.abs(x - .63 - .09 * y) < .009) & (y > .27)
        shade = np.where(seams & (np.cos(y * tau * 44) > .1), .98, shade)
    elif variant == "hide":
        grain = .12 * np.sin(tau * (43 * x + 9 * y) + 1.2 * np.sin(x * 37 + y * 21))
        shade = .72 + folds + grain + noise * 1.7
    elif variant == "wing":
        fan = np.cos(tau * (9 * x + (x - .5) * (y - .2) * 10))
        shade = np.where(fan > .85, .94, shade * (.76 + .09 * fan))
    if trim:
        braid = .17 * np.sin(tau * (35 * x + 48 * y)) * np.cos(tau * 45 * y)
        shade = .84 + braid + noise
    image = bpy.data.images.new("woven_binding" if trim else variant + "_textile", size, size, alpha=False)
    rgba = np.repeat(np.clip(shade[:, :, None], .27, 1.0), 4, axis=2).astype(np.float32)
    rgba[:, :, 3] = 1
    image.pixels.foreach_set(rgba.ravel())
    image.pack()
    return image


def section(variant, t):
    stations = YOKE + CUTS[variant]
    for lower, upper in zip(stations, stations[1:]):
        if t <= upper[0]:
            blend = (t - lower[0]) / (upper[0] - lower[0])
            return tuple(a + blend * (b - a) for a, b in zip(lower[1:], upper[1:]))
    return stations[-1][1:]


def drape(variant, u, t):
    width, back, side, top, edge = section(variant, t)
    roundness = abs(u) ** 2.1
    ease = min(1., t * 3.1)
    fold = .023 * cos(u * 3.4 * pi + .35 * t) + .009 * sin(u * 7 * pi - .9 * t)
    depth = back + (side - back) * roundness + ease * fold
    height = top + (edge - top) * roundness + t * t * .017 * sin(u * 3.3 * pi)
    if variant == "banner":
        height += .152 * max(0., 1. - abs(u) * 2.8) * t**11
    elif variant == "wing":
        height += .043 * abs(u) * (.5 + .5 * cos(u * 12 * pi)) * t**7
        height += .068 * max(0., 1. - abs(u) * 6.) * t**14
    elif variant == "hide":
        width *= 1 + .050 * ease * sin(t * 24)
        height += t**6 * (.026 * cos(u * 11) + .035 * cos(u * 21))
    return (width * u, depth, height)


def mesh(name, vertices, faces, uv, materials, thickness):
    geometry = bpy.data.meshes.new(name)
    geometry.from_pydata(vertices, [], faces)
    geometry.update()
    model = bpy.data.objects.new(name, geometry)
    bpy.context.collection.objects.link(model)
    for material in materials:
        geometry.materials.append(material)
    layer = geometry.uv_layers.new().data
    for face in geometry.polygons:
        face.use_smooth = True
        for index in face.loop_indices:
            layer[index].uv = uv[geometry.loops[index].vertex_index]
    solidify = model.modifiers.new("Fabric and reverse lining", "SOLIDIFY")
    solidify.thickness = thickness
    solidify.use_even_offset = True
    solidify.material_offset_rim = 1
    return model


def cloth(variant, fabric, trim):
    vertices, uv, faces = [], [], []
    for row in range(ROWS + 1):
        t = row / ROWS
        for column in range(COLUMNS + 1):
            s = column / COLUMNS
            vertices.append(drape(variant, 2 * s - 1, t))
            uv.append((s, 1 - t))
    for row in range(ROWS):
        for column in range(COLUMNS):
            a = row * (COLUMNS + 1) + column
            faces.append((a, a + 1, a + COLUMNS + 2, a + COLUMNS + 1))
    # Fringe is in the drape mesh so it follows the hem in the wind.
    if variant == "carpet":
        for column in range(COLUMNS):
            s = (column + .5) / COLUMNS
            x, y, z = drape(variant, 2 * s - 1, 1.)
            length = .025 + .019 * (.5 + .5 * cos(column * 5.6))
            start = len(vertices)
            vertices.extend(((x - .005, y, z + .005), (x + .005, y, z + .005),
                             (x + .004, y + .008, z - length), (x - .003, y + .012, z - length)))
            uv.extend(((s, .1), (s + .012, .1), (s + .012, 0), (s, 0)))
            faces.append(tuple(range(start, start + 4)))
    draped = mesh("Body cloth", vertices, faces, uv, (fabric, trim), .005 if variant != "hide" else .011)
    for face in draped.data.polygons:
        row, column = divmod(face.index, COLUMNS)
        if row in {0, ROWS - 1} or column in {0, COLUMNS - 1} or row >= ROWS:
            face.material_index = 1


def rivet(name, center, scale, material):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=center)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(material)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


def rod(name, a, b, radius, material):
    start, finish = Vector(a), Vector(b)
    span = finish - start
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=radius, depth=span.length, location=(start + finish) / 2)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler = span.to_track_quat("Z", "Y").to_euler()
    obj.data.materials.append(material)
    return obj


def hardware(variant, fabric, trim, clasp):
    for side in (-1, 1):
        x, y, z = drape(variant, side * .99, .071)
        rivet("Trim collar clasp", (x, y + .010, z), (.027, .011, .028), clasp)
    if variant == "banner":
        a = (.21, .226, -.68)
        b = (.275, .170, .195)
        rod("Trim banner staff", a, b, .012, clasp)
        rivet("Trim staff finial", b, (.029, .029, .034), clasp)
        for z in (-.23, -.36):
            rod("Trim staff loop", (.218, .182, z), (.259, .209, z), .012, trim)
    elif variant == "pack":
        rivet("Body canvas pack", (0, .270, -.403), (.188, .108, .213), fabric)
        rivet("Body folded pack flap", (0, .316, -.267), (.190, .088, .073), fabric)
        for side in (-1, 1):
            x = side * .092
            rod("Trim pack seam", (x, .374, -.51), (x, .383, -.338), .010, trim)
            rivet("Trim pack clasp", (x, .397, -.340), (.025, .013, .026), clasp)
    for name, width, row in (("StampAnchor", -.36, .42), ("ScarAnchor", 0, .47),
                             ("FastenerAnchor", .28, .43)):
        marker = bpy.data.objects.new(name, None)
        bpy.context.collection.objects.link(marker)
        x, y, z = drape(variant, width, row)
        marker.location = (x, y + .010, z)
        marker.rotation_euler.z = pi


def build(name, variant):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fabric = finish("Woven cape fabric", .94 if variant != "hide" else .86, fabric_texture(variant))
    trim = finish("Trim woven binding", .88, fabric_texture(variant, trim=True))
    clasp = finish("Trim hammered clasp", .48, metallic=.53)
    cloth(variant, fabric, trim)
    hardware(variant, fabric, trim, clasp)
    bpy.ops.export_scene.gltf(filepath=str(OUTPUT / (name + ".glb")), export_format="GLB",
                              export_apply=True, export_animations=False)


def main():
    selected = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ASSETS
    for key in selected:
        build(key, ASSETS[key])


if __name__ == "__main__":
    main()
