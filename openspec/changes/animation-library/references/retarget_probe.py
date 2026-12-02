"""Probe: retarget Mixamo clips onto the catalog body's 15-bone rig and render contact sheets.

Throwaway feasibility check, not a production tool.

blender -b --python-exit-code 2 --python .bench/mixamo-probe/retarget_probe.py -- \
    --body <body.glb> --clips <dir> --out <dir> --clip Name [--clip Name ...]
    [--frames 8] [--spine-blend 0.5] [--view three|front|side]
"""
import argparse
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

# target bone <- source bones (several = slerp of their world deltas)
SOURCE = {
    "hips": ("mixamorig:Hips",),
    "spine": ("mixamorig:Spine1", "mixamorig:Spine2"),
    "head": ("mixamorig:Head",),
    "upper_arm.L": ("mixamorig:LeftArm",), "forearm.L": ("mixamorig:LeftForeArm",), "hand.L": ("mixamorig:LeftHand",),
    "upper_arm.R": ("mixamorig:RightArm",), "forearm.R": ("mixamorig:RightForeArm",), "hand.R": ("mixamorig:RightHand",),
    "thigh.L": ("mixamorig:LeftUpLeg",), "shin.L": ("mixamorig:LeftLeg",), "foot.L": ("mixamorig:LeftFoot",),
    "thigh.R": ("mixamorig:RightUpLeg",), "shin.R": ("mixamorig:RightLeg",), "foot.R": ("mixamorig:RightFoot",),
}
# Arms rest in A-pose on the target and in T-pose on the source: align before applying deltas.
ALIGN = {"upper_arm.L", "forearm.L", "hand.L", "upper_arm.R", "forearm.R", "hand.R"}
ORDER = ["hips", "spine", "head", "upper_arm.L", "forearm.L", "hand.L", "upper_arm.R", "forearm.R", "hand.R",
         "thigh.L", "shin.L", "foot.L", "thigh.R", "shin.R", "foot.R"]
VIEWS = {"three": ((0.80, -1.25, 0.85), (0.0, 0.0, 0.52)), "front": ((0.0, -1.5, 0.62), (0.0, 0.0, 0.52)),
         "side": ((1.5, 0.0, 0.62), (0.0, 0.0, 0.52))}


def rotation(matrix):
    return matrix.to_3x3().normalized()


def rest_world(rig, bone):
    return rig.matrix_world @ bone.matrix_local


def pose_world(rig, bone):
    return rig.matrix_world @ bone.matrix


def to_godot(quaternion):
    """Blender (Z up, -Y forward) -> Godot (Y up, +Z forward): (x, y, z) -> (x, z, -y)."""
    return [round(quaternion.x, 6), round(quaternion.z, 6), round(-quaternion.y, 6), round(quaternion.w, 6)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--body", required=True)
    parser.add_argument("--clips", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--clip", action="append", required=True)
    parser.add_argument("--frames", type=int, default=8)
    parser.add_argument("--spine-blend", type=float, default=0.5)
    parser.add_argument("--view", choices=VIEWS, default="three")
    parser.add_argument("--in-place", action="store_true", help="strip root travel and yaw")
    parser.add_argument("--rows", type=int, default=4, help="clips per sheet")
    parser.add_argument("--tracks", action="store_true", help="also write every frame as Godot-space delta tracks")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=args.body)
    target = next(obj for obj in scene.objects if obj.type == "ARMATURE")
    target.animation_data_clear()
    for obj in scene.objects:
        obj.animation_data_clear()
    print("BODY", args.body, "rig:", target.name, "bones:", len(target.data.bones),
          "meshes:", sorted(obj.name for obj in scene.objects if obj.type == "MESH"))
    rest = {bone.name: rest_world(target, bone) for bone in target.data.bones}
    for pose in target.pose.bones:
        pose.matrix_basis = Matrix.Identity(4)

    # Blender's forward is -Y; left is +X on both rigs.
    align = {}
    leg_target = (rest["foot.L"].translation - rest["thigh.L"].translation).length
    leg_source = None
    scale = 1.0

    def prepare(source):
        nonlocal align, leg_source, scale
        srest = {bone.name: bone.matrix_local for bone in source.data.bones}
        align = {}
        for name in ALIGN:
            side = name[-1]
            tail = Vector((0, 1, 0))  # Mixamo bones run along local +Y
            frame = source.matrix_world @ srest[SOURCE[name][0]]
            source_dir = (frame.to_3x3() @ tail).normalized()
            bone = target.data.bones[name]
            target_dir = (target.matrix_world @ (bone.tail_local - bone.head_local)).normalized()
            align[name] = target_dir.rotation_difference(source_dir).to_matrix()
        source_leg = (source.matrix_world @ srest["mixamorig:LeftFoot"].translation
                      - source.matrix_world @ srest["mixamorig:LeftUpLeg"].translation).length
        scale = leg_target / source_leg

    def sample(source, blend, in_place=None):
        """World rotation of every target bone for the source's current pose.

        in_place = (progress 0..1, drift per unit progress, yaw quaternion or None) strips root travel.
        """
        result = {}
        for name in ORDER:
            deltas = []
            for bone_name in SOURCE[name]:
                bone = source.pose.bones[bone_name]
                delta = rotation(pose_world(source, bone)) @ rotation(source.matrix_world @ bone.bone.matrix_local).inverted()
                deltas.append(delta.to_quaternion())
            if len(deltas) == 2:
                delta = deltas[0].slerp(deltas[1], blend).to_matrix()
            else:
                delta = deltas[0].to_matrix()
            result[name] = delta @ align.get(name, Matrix.Identity(3)) @ rotation(rest[name])
        hips = source.pose.bones["mixamorig:Hips"]
        shift = (pose_world(source, hips).translation
                 - (source.matrix_world @ hips.bone.matrix_local).translation) * scale
        if in_place is not None:
            progress, drift, yaw = in_place
            shift = shift - drift * progress
            if yaw is not None:
                result = {name: yaw.to_matrix() @ value for name, value in result.items()}
                shift = yaw @ shift
        return result, shift

    def root(source):
        """Horizontal travel and yaw of the source hips for the current frame."""
        hips = source.pose.bones["mixamorig:Hips"]
        rest_matrix = source.matrix_world @ hips.bone.matrix_local
        shift = (pose_world(source, hips).translation - rest_matrix.translation) * scale
        delta = (rotation(pose_world(source, hips)) @ rotation(rest_matrix).inverted()).to_quaternion()
        up = rotation(rest_matrix) @ Vector((0, 1, 0))
        upright = (delta @ up).angle(Vector((0, 0, 1)), 0.0) < math.radians(35)
        axis = Vector((0, 0, 1))
        twist = axis * Vector((delta.x, delta.y, delta.z)).dot(axis)
        # mathutils takes (w, x, y, z).
        yaw = Quaternion((delta.w, twist.x, twist.y, twist.z)).normalized().inverted() if upright else None
        return shift, yaw

    def apply(result, shift):
        world = {}
        for name in ORDER:
            bone = target.data.bones[name]
            parent = bone.parent
            if parent is None:
                matrix = Matrix.Translation(rest[name].translation + shift) @ result[name].to_4x4()
                basis = rest[name].inverted() @ matrix
            else:
                motion = world[parent.name] @ rest[parent.name].inverted()
                matrix = Matrix.Translation(motion @ rest[name].translation) @ result[name].to_4x4()
                basis = (motion @ rest[name]).inverted() @ matrix
            world[name] = matrix
            target.pose.bones[name].matrix_basis = basis

    # Camera, lights and a label; Workbench renders headless without a GPU context.
    position, look = VIEWS[args.view]
    camera_data = bpy.data.cameras.new("ProbeCamera")
    camera_data.lens = 45
    camera = bpy.data.objects.new("ProbeCamera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = position
    camera.rotation_euler = (Vector(look) - Vector(position)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    label_data = bpy.data.curves.new("Label", type="FONT")
    label_data.size = 0.040
    label = bpy.data.objects.new("Label", label_data)
    scene.collection.objects.link(label)
    label.parent = camera
    label.location = (-0.355, -0.455, -1.2)
    label_material = bpy.data.materials.new("LabelInk")
    label_material.diffuse_color = (1, 1, 1, 1)
    label_data.materials.append(label_material)
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "TEXTURE"
    scene.display.shading.background_type = "VIEWPORT"
    scene.display.shading.background_color = (0.16, 0.16, 0.18)
    scene.display.shading.show_shadows = True
    scene.render.resolution_x, scene.render.resolution_y = 300, 400
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    os.makedirs(args.out, exist_ok=True)

    for clip in args.clip:
        before = set(bpy.data.objects)
        bpy.ops.import_scene.fbx(filepath=os.path.join(args.clips, clip + ".fbx"))
        imported = [obj for obj in bpy.data.objects if obj not in before]
        source = next(obj for obj in imported if obj.type == "ARMATURE")
        action = source.animation_data.action
        start, end = action.frame_range
        prepare(source)
        print("CLIP", clip, "bones:", len(source.data.bones), "frames:", round(start), round(end),
              "leg scale:", round(scale, 4), "fps:", scene.render.fps)
        step = (end - start) / args.frames
        frames = [start + index * step for index in range(args.frames)]
        correction = None
        if args.in_place:
            scene.frame_set(int(round(frames[0])))
            first_shift, _ = root(source)
            scene.frame_set(int(round(frames[-1]) + 1))
            last_shift, _ = root(source)
            drift = Vector((last_shift.x - first_shift.x, last_shift.y - first_shift.y, 0.0))
            print("ROOT travel over clip (m):", [round(value, 3) for value in drift])
        rendered, tracks = [], []
        for index in range(args.frames):
            frame = frames[index]
            scene.frame_set(int(round(frame)))
            if args.in_place:
                _, yaw = root(source)
                correction = (index / max(1, args.frames - 1), drift, yaw)
            result, shift = sample(source, args.spine_blend, correction)
            apply(result, shift)
            bpy.context.view_layer.update()
            label_data.body = "%s  f%d" % (clip, int(round(frame)))
            path = os.path.join(args.out, "_%s_%02d.png" % (clip, index))
            scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            rendered.append(path)
            if args.tracks:
                row = {"hips_t": [round(shift.x, 5), round(shift.z, 5), round(-shift.y, 5)]}
                for name in ORDER:
                    row[name] = to_godot((result[name] @ rotation(rest[name]).inverted()).to_quaternion())
                tracks.append({"frame": round(frame, 3), "bones": row})
        if args.tracks:
            document = {"clip": clip, "source_fps": scene.render.fps, "rest": "catalog male", "scale": round(scale, 5),
                        "axes": "world delta vs the bone's own rest, Godot axes", "frames": tracks}
            with open(os.path.join(args.out, "%s.json" % clip), "w", encoding="utf-8") as handle:
                json.dump(document, handle)
        sheets.append((clip, rendered))
        for obj in imported:
            bpy.data.objects.remove(obj, do_unlink=True)
        for pose in target.pose.bones:
            pose.matrix_basis = Matrix.Identity(4)

    for number in range(0, len(sheets), args.rows):
        block = sheets[number:number + args.rows]
        tiles = [np.concatenate([load(path) for path in rendered], axis=1) for _, rendered in block]
        sheet = np.concatenate(tiles, axis=0)
        save(sheet, os.path.join(args.out, "sheet_%02d_%s.png" % (number // args.rows + 1, block[0][0])))
    print("DONE", len(sheets), "clips in", args.out)


sheets = []


def load(path):
    image = bpy.data.images.load(path)
    width, height = image.size
    pixels = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    return pixels.reshape(height, width, 4)[::-1]


def save(sheet, path):
    height, width = sheet.shape[:2]
    image = bpy.data.images.new("sheet", width, height, alpha=True)
    image.pixels.foreach_set(sheet[::-1].reshape(-1))
    image.filepath_raw = path
    image.file_format = "PNG"
    image.save()
    bpy.data.images.remove(image)


if __name__ == "__main__":
    main()
