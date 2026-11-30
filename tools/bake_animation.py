"""Retarget the animation clip table to 24 fps world deltas for the Godot packer."""

import argparse
from dataclasses import replace
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import bpy
from mathutils import Matrix, Quaternion, Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from animation_clip_set import read_clips


SOURCE_FPS = 30
FPS = 24
SOURCE = {
    "hips": ("mixamorig:Hips",),
    "spine": ("mixamorig:Spine1", "mixamorig:Spine2"),
    "head": ("mixamorig:Head",),
    "upper_arm.L": ("mixamorig:LeftArm",),
    "forearm.L": ("mixamorig:LeftForeArm",),
    "hand.L": ("mixamorig:LeftHand",),
    "upper_arm.R": ("mixamorig:RightArm",),
    "forearm.R": ("mixamorig:RightForeArm",),
    "hand.R": ("mixamorig:RightHand",),
    "thigh.L": ("mixamorig:LeftUpLeg",),
    "shin.L": ("mixamorig:LeftLeg",),
    "foot.L": ("mixamorig:LeftFoot",),
    "thigh.R": ("mixamorig:RightUpLeg",),
    "shin.R": ("mixamorig:RightLeg",),
    "foot.R": ("mixamorig:RightFoot",),
}
ALIGN = ("upper_arm.L", "forearm.L", "hand.L", "upper_arm.R", "forearm.R", "hand.R")
ORDER = tuple(SOURCE)
UP = Vector((0, 0, 1))


def rotation(matrix):
    return matrix.to_3x3().normalized()


def godot_vector(vector):
    return [round(value, 6) for value in (vector.x, vector.z, -vector.y)]


def angle(a, b):
    # Quaternions q and -q describe the same orientation.
    return math.degrees(2 * math.acos(min(1.0, abs(a.dot(b)))))


def set_frame(scene, frame):
    whole = math.floor(frame)
    scene.frame_set(whole, subframe=frame - whole)


def smooth_weight(fraction):
    return fraction * fraction * (3 - 2 * fraction)


class Retarget:
    def __init__(self, target, source):
        self.target = target
        self.source = source
        self.rest = {name: target.matrix_world @ target.data.bones[name].matrix_local for name in ORDER}
        source_rest = {
            name: source.matrix_world @ source.data.bones[name].matrix_local
            for names in SOURCE.values() for name in names
        }
        self.source_rest = source_rest
        target_leg = self.rest["foot.L"].translation - self.rest["thigh.L"].translation
        source_leg = source_rest["mixamorig:LeftFoot"].translation - source_rest["mixamorig:LeftUpLeg"].translation
        self.scale = target_leg.length / source_leg.length
        self.align = {}
        for name in ALIGN:
            source_direction = (rotation(source_rest[SOURCE[name][0]]) @ Vector((0, 1, 0))).normalized()
            bone = target.data.bones[name]
            target_direction = (target.matrix_world.to_3x3() @ (bone.tail_local - bone.head_local)).normalized()
            self.align[name] = target_direction.rotation_difference(source_direction).to_matrix()

    def pose(self, name):
        return self.source.matrix_world @ self.source.pose.bones[name].matrix

    def root(self):
        name = SOURCE["hips"][0]
        rest = self.source_rest[name]
        pose = self.pose(name)
        shift = (pose.translation - rest.translation) * self.scale
        delta = (rotation(pose) @ rotation(rest).inverted()).to_quaternion()
        upright = delta @ (rotation(rest) @ Vector((0, 1, 0)))
        tilt = math.degrees(upright.angle(UP))
        yaw = None
        if tilt < 35:
            # Ease out the correction as a character bends toward a ground pose.
            # At 35 degrees yaw is untouched, without a one-frame jump.
            weight = 1 - smooth_weight(max(0.0, tilt - 25) / 10)
            twist = Quaternion((delta.w, 0, 0, delta.z)).normalized()
            yaw = Quaternion().slerp(twist, weight)
        return shift, yaw

    def sample(self, progress, drift, origin):
        shift, yaw = self.root()
        shift -= origin + drift * progress
        correction = yaw.inverted() if yaw is not None else Quaternion()
        result = {}
        for name in ORDER:
            deltas = [
                (rotation(self.pose(source)) @ rotation(self.source_rest[source]).inverted()).to_quaternion()
                for source in SOURCE[name]
            ]
            delta = deltas[0].slerp(deltas[1], 0.5) if len(deltas) == 2 else deltas[0]
            alignment = self.align.get(name, Matrix.Identity(3))
            quaternion = correction @ (delta.to_matrix() @ alignment).to_quaternion()
            if not math.isfinite(quaternion.magnitude) or abs(quaternion.magnitude - 1) > 1e-4:
                raise ValueError(f"{name}: invalid quaternion norm")
            result[name] = quaternion.normalized()
        return result, correction @ shift, yaw

    def apply(self, deltas, shift):
        world = {}
        for name in ORDER:
            bone = self.target.data.bones[name]
            rest = self.rest[name]
            desired = deltas[name].to_matrix() @ rotation(rest)
            if bone.parent is None:
                pose = Matrix.Translation(rest.translation + shift) @ desired.to_4x4()
                basis = rest.inverted() @ pose
            else:
                parent = bone.parent.name
                motion = world[parent] @ self.rest[parent].inverted()
                pose = Matrix.Translation(motion @ rest.translation) @ desired.to_4x4()
                basis = (motion @ rest).inverted() @ pose
            world[name] = pose
            self.target.pose.bones[name].matrix_basis = basis

def lowest_vertex(meshes):
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    lowest = math.inf
    for mesh in meshes:
        evaluated = mesh.evaluated_get(depsgraph)
        vertices = evaluated.data.vertices
        if not vertices:
            continue
        positions = np.empty(len(vertices) * 3, dtype=np.float32)
        vertices.foreach_get("co", positions)
        zx, zy, zz, offset = evaluated.matrix_world[2]
        coordinates = positions.reshape(-1, 3)
        heights = coordinates[:, 0] * zx + coordinates[:, 1] * zy + coordinates[:, 2] * zz
        lowest = min(lowest, float(heights.min()) + offset)
    return lowest


def import_source(path):
    if not path.is_file():
        raise ValueError(f"missing FBX {path}")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=str(path.resolve()), use_anim=True)
    imported = [obj for obj in bpy.data.objects if obj not in before]
    rig = next((obj for obj in imported if obj.type == "ARMATURE"), None)
    if rig is None:
        raise ValueError("missing FBX armature")
    if not rig.animation_data or not rig.animation_data.action:
        raise ValueError("missing FBX animation")
    missing = [name for names in SOURCE.values() for name in names if name not in rig.data.bones]
    if missing:
        raise ValueError(f"missing Mixamo bones: {', '.join(missing)}")
    for obj in imported:
        obj.hide_render = True
    return rig


def render_sheet(scene, retarget, clips, path):
    """Render the supplied (label, pose) samples and join them in one row."""
    camera_data = bpy.data.cameras.new("BakeCamera")
    camera_data.lens = 45
    camera = bpy.data.objects.new("BakeCamera", camera_data)
    scene.collection.objects.link(camera)
    camera.location = (0.80, -1.25, 0.85)
    camera.rotation_euler = (Vector((0, 0, 0.52)) - camera.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = camera
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "TEXTURE"
    scene.render.resolution_x, scene.render.resolution_y = 300, 400
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    label_data = bpy.data.curves.new("FrameLabel", type="FONT")
    label_data.size = 0.040
    label = bpy.data.objects.new("FrameLabel", label_data)
    scene.collection.objects.link(label)
    label.parent = camera
    label.location = (-0.355, -0.455, -1.2)
    tiles = []
    with TemporaryDirectory() as temporary:
        for index, (caption, pose) in enumerate(clips):
            retarget.apply(*pose[:2])
            label_data.body = caption
            scene.render.filepath = str(Path(temporary) / f"{index}.png")
            bpy.ops.render.render(write_still=True)
            image = bpy.data.images.load(scene.render.filepath)
            width, height = image.size
            tile = np.empty(width * height * 4, dtype=np.float32)
            image.pixels.foreach_get(tile)
            tiles.append(tile.reshape(height, width, 4))
            bpy.data.images.remove(image)
    sheet = np.concatenate(tiles, axis=1)
    image = bpy.data.images.new("ContactSheet", sheet.shape[1], sheet.shape[0], alpha=True)
    image.pixels.foreach_set(sheet.reshape(-1))
    image.filepath_raw = str(path)
    image.file_format = "PNG"
    image.save()
    bpy.data.images.remove(image)
    bpy.data.objects.remove(label, do_unlink=True)
    bpy.data.objects.remove(camera, do_unlink=True)
    bpy.data.curves.remove(label_data)
    bpy.data.cameras.remove(camera_data)


def blend_poses(first, last, fraction):
    weight = smooth_weight(fraction)
    rotations = {name: first[0][name].slerp(last[0][name], weight) for name in ORDER}
    return rotations, first[1].lerp(last[1], weight), None


def bake(scene, target, meshes, floor, clip, source_path, out, sheet_frames, *, full_range=False):
    objects = set(bpy.data.objects)
    try:
        source = import_source(source_path)
        first, last = source.animation_data.action.frame_range
        if full_range:
            clip = replace(clip, start=0, end=None, contact_frame=None,
                           anchor_from=None, anchor_to=None, bake_rate=1.0, return_frames=0)
        # The FBX importer multiplies timestamps by its selected scene FPS.
        # The clip table uses a 30 Hz timeline regardless of that FPS.
        source_frame_step = scene.render.fps / SOURCE_FPS
        available_end = (last - first) / source_frame_step
        end_frame = available_end if clip.end is None else clip.end
        if end_frame <= clip.start or end_frame > available_end + 1e-4:
            raise ValueError(f"source range {clip.start}–{end_frame:g} is invalid for {available_end:g} frames")
        for marker in (clip.contact_frame, clip.anchor_to):
            if marker is not None and marker > end_frame + 1e-4:
                raise ValueError(f"contact or anchor frame {marker} is outside the actual source range")
        start = first + clip.start * source_frame_step
        end = min(last, first + end_frame * source_frame_step)
        retarget = Retarget(target, source)
        set_frame(scene, start)
        from_shift, _ = retarget.root()
        set_frame(scene, end)
        to_shift, _ = retarget.root()
        origin = Vector((from_shift.x, from_shift.y, 0))
        drift = to_shift - from_shift
        drift.z = 0

        def sample(frame):
            set_frame(scene, frame)
            return retarget.sample((frame - start) / (end - start), drift, origin)

        source_duration = (end - start) / scene.render.fps
        contact = None if clip.contact_frame is None else (clip.contact_frame - clip.start) / SOURCE_FPS
        rate_start = contact or 0.0
        motion_duration = rate_start + (source_duration - rate_start) / clip.bake_rate
        return_duration = clip.return_frames / SOURCE_FPS
        duration = motion_duration + return_duration
        first_pose, last_pose = sample(start), sample(end)

        def sample_time(time):
            if time >= motion_duration:
                if return_duration:
                    fraction = min(1.0, (time - motion_duration) / return_duration)
                    return blend_poses(last_pose, first_pose, fraction)
                return last_pose
            source_time = min(time, rate_start) + max(0.0, time - rate_start) * clip.bake_rate
            return sample(start + source_time * scene.render.fps)

        times = [index / FPS for index in range(math.ceil(duration * FPS - 1e-9))]
        if not clip.loop:
            times.append(duration)
        poses = [sample_time(time) for time in times]
        closing = sample_time(duration) if clip.loop else None
        if sheet_frames:
            intervals = sheet_frames if clip.loop else max(1, sheet_frames - 1)
            previews = []
            for index in range(sheet_frames):
                time = duration * index / intervals
                caption = f"{clip.id} {time:.2f}s"
                previews.append((caption, sample_time(time)))
            if contact is not None:
                previews.append((f"Contact {contact:.2f}s", sample_time(contact)))
            if closing is not None:
                previews.extend((("Loop start", poses[0]), ("Loop end", closing)))
            sheet = out / "sheets" / f"{clip.id}.png"
            sheet.parent.mkdir(exist_ok=True)
            render_sheet(scene, retarget, previews, sheet)

        if closing is not None:
            for name in ORDER:
                seam = angle(poses[0][0][name], closing[0][name])
                if seam > 8:
                    raise ValueError(f"{name}: cycle seam {seam:.1f} degrees exceeds 8")
        if not clip.ground:
            for time, pose in zip(times, poses):
                retarget.apply(*pose[:2])
                depth = floor - lowest_vertex(meshes)
                if depth > 0.02:
                    raise ValueError(f"{time:.3f}s: body {depth * 100:.1f} cm below the reference floor")
        speed_times = [*times, duration] if return_duration else times
        speed_poses = [*poses, closing] if return_duration else poses
        for index, (previous, current) in enumerate(zip(speed_poses, speed_poses[1:]), 1):
            for name in ORDER:
                speed = angle(previous[0][name], current[0][name]) / (speed_times[index] - speed_times[index - 1])
                if speed > 900:
                    raise ValueError(f"{name}: {speed:.0f} degrees/s at {speed_times[index]:.3f}s exceeds 900")

        anchor = None
        if clip.anchor_from is not None:
            frames = range(clip.anchor_from, clip.anchor_to + 1)
            total = sum((sample(first + frame * source_frame_step)[1] for frame in frames), Vector())
            anchor = godot_vector(total / len(frames))
        metadata = {
            "id": clip.id, "source": clip.source, "start": clip.start, "end": round(end_frame, 6), "loop": clip.loop,
            "mask": clip.mask, "distance": round(drift.length, 6) if clip.moving else 0,
            "travel": round(drift.length, 6) if not clip.moving else 0,
            "yaw_removed": any(yaw is not None for _, _, yaw in poses), "scale": round(retarget.scale, 6),
            "contact": contact, "anchor": anchor, "duration": round(duration, 6), "fps": FPS,
        }
        if clip.bake_rate != 1:
            metadata["bake_rate"] = clip.bake_rate
        if clip.return_frames:
            metadata["return_frames"] = clip.return_frames
        frames = []
        for time, (deltas, shift, _) in zip(times, poses):
            row = {"time": round(time, 6), "hips_t": godot_vector(shift)}
            for name, quaternion in deltas.items():
                row[name] = [*godot_vector(quaternion), round(quaternion.w, 6)]
            frames.append(row)
        write_json(out / f"{clip.id}.json", {**metadata, "frames": frames})
        return metadata
    finally:
        for obj in set(bpy.data.objects) - objects:
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.orphans_purge(do_recursive=True)


def write_json(path, data):
    path.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--body", type=Path, required=True)
    parser.add_argument("--clips", type=Path, required=True)
    parser.add_argument("--clip-set", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--ids", help="comma-separated clip ids")
    parser.add_argument("--frames", type=int, default=8, help="contact sheet samples, 0 disables rendering")
    parser.add_argument("--alternates", action="store_true", help="also inspect alternate sources in separate folders")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    try:
        clips = read_clips(args.clip_set)
        ids = tuple(dict.fromkeys(args.ids.split(","))) if args.ids else tuple(clips)
        for clip_id in ids:
            if clip_id not in clips:
                raise ValueError(f"unknown clip id: {clip_id}")
        if args.frames < 0:
            raise ValueError("--frames must be nonnegative")
        if not args.body.is_file():
            raise ValueError(f"missing reference body: {args.body}")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
        scene.render.fps, scene.render.fps_base = SOURCE_FPS, 1.0
        bpy.ops.import_scene.gltf(filepath=str(args.body.resolve()))
        target = next((obj for obj in scene.objects if obj.type == "ARMATURE"), None)
        if target is None or any(name not in target.data.bones for name in ORDER):
            raise ValueError("reference body lacks the required 15-bone armature")
        for obj in scene.objects:
            obj.animation_data_clear()
        for bone in target.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
        meshes = [obj for obj in scene.objects if obj.type == "MESH"]
        floor = lowest_vertex(meshes)
        if not math.isfinite(floor):
            raise ValueError("reference body has no mesh vertices")
        args.out.mkdir(parents=True, exist_ok=True)
        out = args.out.resolve()
        index = []
        report = []
        rejected = []
        for clip_id in ids:
            clip = clips[clip_id]
            sources = (clip.source, *clip.alternates) if args.alternates else (clip.source,)
            for position, source in enumerate(sources):
                alternate = position > 0
                destination = out / "candidates" / clip_id / Path(source).stem if alternate else out
                destination.mkdir(parents=True, exist_ok=True)
                row = {"id": clip_id, "source": source, "alternate": alternate,
                       "directory": destination.relative_to(out).as_posix()}
                report.append(row)
                try:
                    record = bake(scene, target, meshes, floor, replace(clip, source=source), args.clips / source,
                                  destination, args.frames, full_range=alternate)
                except (ValueError, RuntimeError) as error:
                    message = f"{clip_id} ({source}): {error}"
                    row["error"] = str(error)
                    print(message, file=sys.stderr, flush=True)
                    if not alternate:
                        rejected.append(clip_id)
                    continue
                row["duration"] = record["duration"]
                if not alternate:
                    index.append(record)
                print(f"{clip_id} ({source}): baked {record['duration']:.3f}s", flush=True)
        write_json(out / "review.json", report)
        if rejected:
            (out / "index.json").unlink(missing_ok=True)
            raise ValueError(f"{len(rejected)} primary candidates require review: {', '.join(rejected)}")
        write_json(out / "index.json", index)
    except (OSError, ValueError, RuntimeError) as error:
        parser.exit(2, f"{error}\n")


if __name__ == "__main__":
    main()
