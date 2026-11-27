"""Подготавливает Blender-сцену профиля и проверяет привязку экипировки.

blender --background --python-exit-code 2 --python tools/prepare_avatar_rig.py -- \
    --profile female --output /tmp/hero-female.blend
"""
import argparse
from math import pi
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Matrix, Vector


ASSETS = Path(__file__).resolve().parents[1] / "godot" / "assets"
HEIGHT = 1.82
FACING_TO_FRONT = {"-Y": 0, "+Y": pi, "+X": -pi / 2, "-X": pi / 2}
SEGMENTS = {"ArmR": "upper_arm.R", "ArmL": "upper_arm.L",
            "LegR": "thigh.R", "LegL": "thigh.L"}


def load(path, group):
    previous = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    objects = set(bpy.data.objects) - previous
    collection = bpy.data.collections.new(group)
    bpy.context.scene.collection.children.link(collection)
    for obj in objects:
        for old in list(obj.users_collection):
            old.objects.unlink(obj)
        collection.objects.link(obj)
    return objects


def bounds(objects):
    points = [obj.matrix_world @ Vector(corner) for obj in objects if obj.type == "MESH"
              for corner in obj.bound_box]
    if not points:
        raise ValueError("GLB does not contain a mesh")
    return (Vector(tuple(min(p[i] for p in points) for i in range(3))),
            Vector(tuple(max(p[i] for p in points) for i in range(3))))


def normalize(objects, facing):
    roots = [obj for obj in objects if obj.parent is None]
    rotation = Euler((0, 0, FACING_TO_FRONT[facing])).to_matrix().to_4x4()
    for root in roots:
        root.matrix_world = rotation @ root.matrix_world
    bpy.context.view_layer.update()
    low, high = bounds(objects)
    if high.z - low.z < 0.001:
        raise ValueError("Source body has no usable height")
    center = Vector(((low.x + high.x) / 2, (low.y + high.y) / 2, low.z))
    transform = Matrix.Scale(HEIGHT / (high.z - low.z), 4) @ Matrix.Translation(-center)
    for root in roots:
        root.matrix_world = transform @ root.matrix_world
    bpy.context.view_layer.update()
    return bounds(objects)


def make_rig(profile):
    skeleton = bpy.data.armatures.new("HeroSkeleton")
    rig = bpy.data.objects.new("HeroRig", skeleton)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.show_in_front = True
    bpy.ops.object.mode_set(mode="EDIT")

    def bone(name, base, tip, parent=None):
        item = skeleton.edit_bones.new(name)
        item.head, item.tail = base, tip
        if parent:
            item.parent = skeleton.edit_bones[parent]

    bone("hips", (0, 0, 0.66), (0, 0, 0.80))
    bone("spine", (0, 0, 0.80), (0, 0, 1.26), "hips")
    bone("head", (0, 0, 1.34), (0, 0, 1.76), "spine")
    for side, sign in (("R", -1), ("L", 1)):
        shoulder = (0.31 if profile == "male" else 0.275) * sign
        elbow = shoulder + 0.027 * sign
        wrist = shoulder + 0.05 * sign
        hip = 0.135 * sign
        bone(f"upper_arm.{side}", (shoulder, 0, 1.22), (elbow, 0, 1.04), "spine")
        bone(f"forearm.{side}", (elbow, 0, 1.04), (wrist, 0, 0.88), f"upper_arm.{side}")
        bone(f"hand.{side}", (wrist, 0, 0.88), (wrist, -0.012, 0.78), f"forearm.{side}")
        bone(f"thigh.{side}", (hip, 0, 0.64), (hip, 0, 0.39), "hips")
        bone(f"shin.{side}", (hip, 0, 0.39), (hip, 0, 0.16), f"thigh.{side}")
        bone(f"foot.{side}", (hip, 0, 0.16), (hip, -0.12, 0.08), f"shin.{side}")
    bpy.ops.object.mode_set(mode="OBJECT")
    rig["fit_profile"] = profile
    return rig


def bind(objects, rig):
    for mesh in (obj for obj in objects if obj.type == "MESH"):
        parent = mesh.parent.name.split(".")[0]
        key = mesh.name.split(".")[0]
        side = parent[-1]
        bone = SEGMENTS.get(parent, "spine")
        if key in ("Eye", "Pupil", "Brow", "Ear", "Head", "Hair", "Mouth", "Nose",
                   "Braid", "BraidTie", "Stubble"):
            bone = "head"
        elif key == "Palm":
            bone = f"hand.{side}"
        elif key in ("BareFoot", "Boot"):
            bone = f"foot.{side}"
        elif key == "BootShaft":
            bone = f"shin.{side}"
        group = mesh.vertex_groups.new(name=bone)
        group.add(list(range(len(mesh.data.vertices))), 1.0, "REPLACE")
        modifier = mesh.modifiers.new("HeroSkin", "ARMATURE")
        modifier.object = rig


def socket(rig, arm, name, item_path, offset, rotation):
    prop_objects = load(item_path, name)
    roots = [obj for obj in prop_objects if obj.parent is None]
    mount = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(mount)
    mount.parent = rig
    mount.parent_type = "BONE"
    mount.parent_bone = f"hand.{arm}"
    bpy.context.view_layer.update()
    mount.matrix_world = Matrix.Translation(offset) @ Euler(rotation).to_matrix().to_4x4()
    for obj in roots:
        obj.parent = mount
    return mount


def verify(parts, rig, hands):
    expected = set(rig.data.bones.keys())
    used_bones = set()
    for mesh in (obj for obj in parts if obj.type == "MESH"):
        used_bones.update(mesh.vertex_groups.keys())
        assert mesh.modifiers["HeroSkin"].object == rig
        assert set(mesh.vertex_groups.keys()) <= expected
        assert all(abs(sum(g.weight for g in v.groups) - 1.0) < 1e-5 for v in mesh.data.vertices)
    assert {"head", "spine", "upper_arm.R", "upper_arm.L", "thigh.R", "thigh.L",
            "hand.R", "hand.L", "foot.R", "foot.L"} <= used_bones
    bpy.context.view_layer.update()
    initial = [mount.matrix_world.translation.copy() for mount in hands]
    for pose in rig.pose.bones:
        pose.rotation_mode = "XYZ"
    rig.pose.bones["upper_arm.R"].rotation_euler.x = 0.65
    rig.pose.bones["upper_arm.L"].rotation_euler.x = -0.55
    bpy.context.view_layer.update()
    assert all((mount.matrix_world.translation - before).length > 0.05
               for mount, before in zip(hands, initial))
    for pose in rig.pose.bones:
        pose.rotation_euler.zero()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("male", "female"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source", type=Path, help="Дополнительный внешний GLB тела")
    parser.add_argument("--facing", choices=FACING_TO_FRONT, default="-Y",
                        help="Направление лицом относительно осей Blender после импорта")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    body = load(ASSETS / f"avatar_{args.profile}.glb", "PrototypeBody")
    outfit = load(ASSETS / f"outfit_{args.profile}.glb", "PrototypeOutfit")
    rig = make_rig(args.profile)
    bind(body | outfit, rig)
    shoulder = 0.31 if args.profile == "male" else 0.275
    hands = (
        socket(rig, "R", "MainHandSocket", ASSETS / "rolling_pin.glb",
               (-shoulder - 0.064, -0.25, 0.88), (0, 1.25, 0)),
        socket(rig, "L", "OffHandSocket", ASSETS / "pot_lid.glb",
               (shoulder + 0.067, -0.084, 0.84), (0, 0, 0)),
    )
    verify(body | outfit, rig, hands)
    if args.source:
        source = load(args.source, "IncomingBody")
        low, high = normalize(source, args.facing)
        assert abs(low.z) < 1e-4 and abs(high.z - HEIGHT) < 1e-4
        for obj in body | outfit:
            obj.hide_set(True)
            obj.hide_render = True
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))


if __name__ == "__main__":
    main()
