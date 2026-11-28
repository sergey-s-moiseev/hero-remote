"""Generate packed, hand-painted surface textures for Blender exports."""
from math import pi

import bpy
import numpy as np


def _strokes(size):
    y, x = np.mgrid[:size, :size] / size * (2 * pi)
    grain = np.sin(9 * x + 12 * y + 1.7 * np.sin(3 * y - 2 * x))
    wash = np.sin(2 * x + 3 * y) + .6 * np.cos(5 * y - x)
    return x, y, grain, wash


def painted_material(name, color, surface):
    material = bpy.data.materials.get(name)
    if material is None:
        material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1)
    material.use_nodes = True
    tree = material.node_tree
    shader = tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Roughness"].default_value = .69 if surface == "metal" else .88
    shader.inputs["Metallic"].default_value = .23 if surface == "metal" else 0
    if any(node.type == "TEX_IMAGE" for node in tree.nodes):
        return material

    size = 96
    x, y, grain, wash = _strokes(size)
    if surface == "wood":
        detail = .14 * np.sin(9 * x + 1.1 * np.cos(3 * y)) + .09 * grain
    elif surface == "cloth":
        weave = np.sin(23 * x) * np.sin(24 * y)
        detail = .043 * weave + .026 * grain
    elif surface == "metal":
        scratches = np.maximum(0, np.cos(17 * x - 5 * y + grain)) ** 14
        detail = .12 * np.sin(y - x) + .09 * scratches
    else:
        detail = .072 * grain
    shade = .91 + .051 * wash + detail
    pixels = np.ones((size, size, 4), dtype=np.float32)
    pixels[:, :, :3] = np.clip(shade[:, :, None] * color, 0, 1)
    image = bpy.data.images.new(name + " paint", width=size, height=size, alpha=False)
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    node = tree.nodes.new("ShaderNodeTexImage")
    node.image = image
    tree.links.new(node.outputs["Color"], shader.inputs["Base Color"])
    return material


def repaint_base_colors(obj):
    """Keep the imported artwork and UVs, then strengthen broad shadows and brush marks."""
    images = set()
    for material in obj.data.materials:
        if not material or not material.use_nodes:
            continue
        shader = next((node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED"), None)
        if shader is None:
            continue
        for link in shader.inputs["Base Color"].links:
            source = link.from_node
            if source.type == "TEX_IMAGE" and source.image:
                images.add(source.image)
        shader.inputs["Roughness"].default_value = .82
    for image in images:
        if image.get("hero_remote_painted", False):
            continue
        width, height = image.size
        channels = image.channels
        if channels < 3 or not width or not height:
            continue
        values = np.empty(len(image.pixels), dtype=np.float32)
        image.pixels.foreach_get(values)
        pixels = values.reshape(height, width, channels)
        rgb = pixels[:, :, :3]
        original = rgb @ np.array([.26, .58, .16], dtype=np.float32)
        broad = np.round(original * 15) / 15
        y, x = np.ogrid[:height, :width]
        stroke = np.sin(x * .093 + y * .059 + 1.7 * np.sin(y * .018))
        stroke *= .018 + .012 * np.cos(x * .032 - y * .049)
        rgb[:] = np.clip(rgb + .16 * (rgb - original[:, :, None])
                         + (.38 * (broad - original) + stroke)[:, :, None], 0, 1)
        image.pixels.foreach_set(values)
        image.update()
        image.pack()
        image["hero_remote_painted"] = True
