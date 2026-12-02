"""blender --background --python tools/build_avatar_assets.py"""
from pathlib import Path
import math

import bpy
from mathutils import Vector


OUTPUT = Path(__file__).resolve().parents[1] / "godot" / "assets"
MATERIALS = {
    "skin": (0.78, 0.44, 0.25),
    "nose": (0.79, 0.38, 0.22),
    "hair": (0.17, 0.058, 0.024),
    "ginger": (0.40, 0.104, 0.032),
    "auburn": (0.265, 0.061, 0.022),
    "eye": (0.94, 0.84, 0.61),
    "pupil": (0.032, 0.019, 0.01),
    "cloth": (0.082, 0.32, 0.29),
    "hem": (0.19, 0.48, 0.41),
    "pants": (0.25, 0.135, 0.069),
    "leather": (0.11, 0.051, 0.024),
    "brass": (0.68, 0.39, 0.118),
    "maple": (0.70, 0.39, 0.16),
    "dark_wood": (0.35, 0.16, 0.057),
    "iron": (0.34, 0.39, 0.40),
    "steel": (0.54, 0.58, 0.55),
}


def clear():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)


def material(name):
    existing = bpy.data.materials.get(name)
    if existing:
        return existing
    result = bpy.data.materials.new(name)
    color = (*MATERIALS[name], 1.0)
    result.diffuse_color = color
    result.use_nodes = True
    shader = result.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = color
    shader.inputs["Roughness"].default_value = 0.8
    return result


def name_and_finish(obj, name, shade, parent):
    obj.name = name
    obj.data.materials.append(material(shade))
    for face in obj.data.polygons:
        face.use_smooth = True
    obj.parent = parent
    return obj


def ellipsoid(name, location, scale, shade, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, location=location)
    mesh = bpy.context.object
    mesh.scale = scale
    return name_and_finish(mesh, name, shade, parent)


def cylinder(name, start, end, bottom, top, shade, parent=None):
    a, b = Vector(start), Vector(end)
    delta = b - a
    bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=bottom, radius2=top,
                                  depth=delta.length, location=(a + b) * 0.5)
    mesh = bpy.context.object
    mesh.rotation_mode = "QUATERNION"
    mesh.rotation_quaternion = delta.to_track_quat("Z", "Y")
    return name_and_finish(mesh, name, shade, parent)


def pivot(name, location):
    obj = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    return obj


def fit_nodes(fit):
    width = 0.31 if fit == "male" else 0.275
    return {
        "torso": pivot("Torso", (0, 0, 0)),
        "arm_r": pivot("ArmR", (-width, 0, 1.22)),
        "arm_l": pivot("ArmL", (width, 0, 1.22)),
        "leg_r": pivot("LegR", (-0.135, 0, 0.64)),
        "leg_l": pivot("LegL", (0.135, 0, 0.64)),
    }


def finish(name):
    bpy.ops.export_scene.gltf(filepath=str(OUTPUT / f"{name}.glb"), export_format="GLB",
                             export_texcoords=False, export_normals=True,
                             export_cameras=False, export_lights=False)


def body(fit):
    clear()
    nodes = fit_nodes(fit)
    torso = nodes["torso"]
    female = fit == "female"
    width = 0.198 if female else 0.238
    palette = "hair" if fit == "male" else "ginger"
    ellipsoid("Chest", (0, 0, 1.0), (width, 0.144, 0.31), "skin", torso)
    ellipsoid("Pelvis", (0, 0.008, 0.705), (0.225 if female else 0.21, 0.14, 0.18), "skin", torso)
    if female:
        for side in (-1, 1):
            ellipsoid("Bust", (side * 0.082, -0.081, 1.086), (0.113, 0.120, 0.138), "skin", torso)
    ellipsoid("Neck", (0, 0, 1.35), (0.104, 0.105, 0.12), "skin", torso)
    head = pivot("HeadRig", (0, 0, 0))
    head.parent = torso
    shape = pivot("HeadShape", (0, 0, 0))
    shape.parent = head
    hair = pivot("HairStyle", (0, 0, 0))
    hair.parent = head
    face = pivot("FaceFeatures", (0, 0, 0))
    face.parent = head
    ellipsoid("Head", (0, -0.01, 1.57), (0.226, 0.182, 0.238), "skin", shape)
    ellipsoid("Hair", (0, 0.049, 1.682), (0.230, 0.167, 0.137), palette, hair)
    nose_size = (0.065, 0.092, 0.054) if female else (0.073, 0.105, 0.061)
    ellipsoid("Nose", (0, -0.185, 1.535), nose_size, "nose", face)
    ellipsoid("Mouth", (0, -0.170, 1.475), (0.058, 0.011, 0.009), "hair", face)
    for sign, side in ((-1, "r"), (1, "l")):
        x = 0.087 * sign
        ellipsoid("Eye", (x, -0.167, 1.591), (0.047, 0.014, 0.036), "eye", face)
        ellipsoid("Pupil", (x - 0.005, -0.180, 1.591), (0.018, 0.009, 0.022), "pupil", face)
        brow = ellipsoid("Brow", (x, -0.161, 1.638), (0.065, 0.022, 0.016), palette, face)
        brow.rotation_euler[1] = 0.20 * sign
        ellipsoid("Ear", (0.220 * sign, 0, 1.555), (0.038, 0.048, 0.058), "skin", shape)
        arm, leg = nodes[f"arm_{side}"], nodes[f"leg_{side}"]
        cylinder("BareArm", (0, 0, -0.015), (sign * 0.048, 0, -0.344), 0.088, 0.074, "skin", arm)
        ellipsoid("Palm", (sign * 0.058, -0.013, -0.394), (0.078, 0.070, 0.096), "skin", arm)
        cylinder("BareLeg", (0, 0, -0.025), (0, 0, -0.47), 0.097, 0.071, "skin", leg)
        ellipsoid("BareFoot", (0, -0.048, -0.55), (0.092, 0.139, 0.079), "skin", leg)
    if fit == "male":
        ellipsoid("Stubble", (0, -0.02, 1.421), (0.157, 0.147, 0.081), "hair", face)
    else:
        fringe = ellipsoid("Swept fringe", (-0.082, -0.133, 1.709), (0.169, 0.093, 0.076), palette, hair)
        fringe.rotation_euler.y = -0.39
        ellipsoid("Temple lock", (0.180, -0.083, 1.653), (0.068, 0.093, 0.123), "auburn", hair)
        for index in range(6):
            shift = 0.012 if index % 2 else -0.012
            x = 0.211 + shift
            y = -0.065 - 0.028 * index
            z = 1.602 - 0.060 * index
            ellipsoid("Braid", (x, y, z), (0.075 - index * 0.005, 0.065 - index * 0.004, 0.071),
                      palette if index % 2 else "auburn", hair)
        ellipsoid("BraidTie", (0.215, -0.214, 1.275), (0.041, 0.050, 0.032), "brass", hair)
    finish(f"avatar_{fit}")


def outfit(fit):
    clear()
    nodes = fit_nodes(fit)
    torso = nodes["torso"]
    female = fit == "female"
    width = 0.223 if female else 0.261
    hip_width = 0.246 if female else 0.229
    ellipsoid("Shirt", (0, 0, 1.005), (width, 0.164, 0.310), "cloth", torso)
    if female:
        ellipsoid("Fitted Shirt Front", (0, -0.107, 1.092), (0.208, 0.134, 0.175), "cloth", torso)
    ellipsoid("Collar", (0, -0.046, 1.276), (0.135, 0.13, 0.037), "hem", torso)
    ellipsoid("TrouserWaist", (0, 0.01, 0.704), (hip_width, 0.159, 0.185), "pants", torso)
    ellipsoid("Belt", (0, 0.001, 0.799), (0.235, 0.171, 0.051), "leather", torso)
    ellipsoid("Buckle", (0, -0.166, 0.799), (0.055, 0.021, 0.039), "brass", torso)
    for sign, side in ((-1, "r"), (1, "l")):
        arm, leg = nodes[f"arm_{side}"], nodes[f"leg_{side}"]
        ellipsoid("Sleeve", (sign * 0.012, 0, -0.086), (0.108, 0.109, 0.152), "cloth", arm)
        ellipsoid("Cuff", (sign * 0.028, 0, -0.206), (0.098, 0.098, 0.027), "hem", arm)
        cylinder("TrouserLeg", (0, 0, 0), (0, 0, -0.422), 0.119, 0.092, "pants", leg)
        cylinder("BootShaft", (0, 0, -0.35), (0, 0, -0.527), 0.115, 0.102, "leather", leg)
        ellipsoid("Boot", (0, -0.058, -0.550), (0.113, 0.181, 0.084), "leather", leg)
    finish(f"outfit_{fit}")


def equipment():
    clear()
    cylinder("MapleBarrel", (0, 0, -0.19), (0, 0, 0.21), 0.066, 0.066, "maple")
    for lower, upper in ((-0.29, -0.18), (0.20, 0.31)):
        cylinder("Handle", (0, 0, lower), (0, 0, upper), 0.029, 0.029, "dark_wood")
    for level in (-0.16, 0.18):
        cylinder("BarrelEdge", (0, 0, level), (0, 0, level + 0.019), 0.069, 0.069, "dark_wood")
    finish("rolling_pin")
    clear()
    cylinder("LidEdge", (0, -0.10, 0), (0, -0.059, 0), 0.245, 0.245, "iron")
    ellipsoid("LidDish", (0, -0.101, 0), (0.221, 0.039, 0.221), "steel")
    ellipsoid("LidKnob", (0, -0.151, 0), (0.035, 0.039, 0.035), "dark_wood")
    for angle in (0, math.tau / 3, 2 * math.tau / 3):
        ellipsoid("Rivet", (0.2 * math.cos(angle), -0.12, 0.2 * math.sin(angle)),
                  (0.018, 0.012, 0.018), "brass")
    finish("pot_lid")


if __name__ == "__main__":
    import sys

    bodies_only = "--bodies-only" in sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else False
    for variant in ("male", "female"):
        body(variant)
        if not bodies_only:
            outfit(variant)
    if not bodies_only:
        equipment()
