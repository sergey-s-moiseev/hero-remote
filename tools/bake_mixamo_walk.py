"""Bake the in-place Mixamo Walking FBX into local leg motion for the Meshy pilot."""
import argparse
import json
from pathlib import Path
import sys

import bpy

OUTPUT = Path(__file__).resolve().parents[1] / "godot" / "assets" / "meshy_walk.json"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(args.source))
    rig, = [obj for obj in bpy.context.scene.objects if obj.type == "ARMATURE"]
    scene = bpy.context.scene
    action = rig.animation_data.action
    start, finish = (round(frame) for frame in action.frame_range)
    tracks = {}
    for source_side, target_side in (("Left", "L"), ("Right", "R")):
        for source_part, target_part in (("UpLeg", "thigh"), ("Leg", "shin"), ("Foot", "foot")):
            suffix = ":" + source_side + source_part
            bone = next(bone for bone in rig.pose.bones if bone.name.endswith(suffix))
            basis = (rig.matrix_world @ bone.bone.matrix_local).to_quaternion()
            samples = []
            for frame in range(start, finish + 1):
                scene.frame_set(frame)
                rotation = basis @ bone.matrix_basis.to_quaternion() @ basis.inverted()
                # Blender's forward is -Y. The Godot model faces +Z.
                samples.append([round(value, 6) for value in (rotation.x, rotation.z, -rotation.y, rotation.w)])
            tracks[f"{target_part}.{target_side}"] = samples
    OUTPUT.write_text(json.dumps(tracks, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
