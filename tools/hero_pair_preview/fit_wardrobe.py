"""Fit textured Meshy torso garments to the six game avatar bodies."""

import argparse
from math import copysign
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import PROFILES, bind, body_shape, make_rig, smoothstep
from fit_gear_props import bounds, import_piece, shrink_textures

BUILDS = {
    "male": (("male", 0, 0), ("male-slim", -1, 0), ("male-fuller", 1, 0)),
    "female": (("female", 0, .011), ("female-slim", -.94, 0), ("female-fuller", .97, .041)),
}
STYLES = ("workwear", "scout", "scholar", "healer", "guard", "plate")
# Lower edge, waist, chest and shoulders of the layer over the catalog shirt.
FITS = {
    "male": ((.536, .164, .150, .117), (.584, .167, .148, .121),
             (.651, .183, .134, .123), (.706, .177, .110, .110), (.758, .124, .085, .090)),
    "female": ((.551, .109, .094, .088), (.593, .102, .094, .088),
               (.653, .119, .106, .089), (.707, .125, .102, .089), (.754, .094, .081, .083)),
}


def section(profile, fraction):
    rows = FITS[profile]
    bottom, top = rows[0][0], rows[-1][0]
    height = bottom + (top - bottom) * fraction
    for lower, upper in zip(rows, rows[1:]):
        if height <= upper[0]:
            blend = (height - lower[0]) / (upper[0] - lower[0])
            width, front, back = [a + (b - a) * blend for a, b in zip(lower[1:], upper[1:])]
            return height, width, front, back
    return rows[-1]


def fit(source, name, profile, transform, rig):
    garment = import_piece(source)
    garment.name = name
    garment.parent = rig
    points = [vertex.co.copy() for vertex in garment.data.vertices]
    low, high = bounds(points)
    center = (low + high) / 2
    # Normalize the cross-section in the source GLB. The front faces Blender -Y.
    points = [Vector(((p.x - center.x) * 2 / (high.x - low.x),
                      (p.y - center.y) * 2 / (high.y - low.y),
                      (p.z - low.z) / (high.z - low.z))) for p in points]
    shell = BVHTree.FromPolygons(points, [list(face.vertices) for face in garment.data.polygons])
    modifier = garment.modifiers.new("Deform", "ARMATURE")
    modifier.object = rig
    hips = garment.vertex_groups.new(name="hips")
    spine = garment.vertex_groups.new(name="spine")
    belt = PROFILES[profile]["belt"]
    for vertex, point in zip(garment.data.vertices, points):
        horizontal = Vector((point.x, point.y, 0))
        radius = horizontal.length
        angle = horizontal.normalized()
        height, width, front, back = section(profile, point.z)
        # Preserve the openings and relief, while fitting the outside of the garment over the shirt.
        hit, _, _, _ = shell.ray_cast(angle * 2 + Vector((0, 0, point.z)), -angle, 1.97)
        if hit is not None:
            outer = Vector((hit.x, hit.y)).length
            radius *= 1.10 / max(.67, min(1.12, outer))
        x = copysign(abs(angle.x) ** .84, angle.x) * width * radius
        y = angle.y * (front if angle.y < 0 else back) * radius
        vertex.co = transform((x, y, height))
        weight = smoothstep(belt - .034, belt + .09, height)
        if weight < 1:
            hips.add([vertex.index], 1 - weight, "REPLACE")
        if weight > 0:
            spine.add([vertex.index], weight, "REPLACE")
    shrink_textures(garment, 768)
    garment.data.update()


def fit_lower_layers(source, profile, transform, rig):
    c = PROFILES[profile]
    male = profile == "male"
    trousers = import_piece(source / "trousers.glb")
    trousers.name = "Trousers"
    points = [vertex.co.copy() for vertex in trousers.data.vertices]
    low, high = bounds(points)
    size = high - low
    center = (low + high) / 2
    bottom = c["boot"] - .021
    top = c["belt"] + .001
    for vertex, point in zip(trousers.data.vertices, points):
        fraction = (point.z - low.z) / size.z
        width = (.172 if male else .127) + .006 * smoothstep(.22, .68, 1 - fraction)
        depth = .215 if male else .164
        vertex.co = ((point.x - center.x) / size.x * 2 * width,
                     (point.y - center.y) / size.y * depth + .014,
                     bottom + fraction * (top - bottom))
    bind(trousers, rig, c)
    for vertex in trousers.data.vertices:
        vertex.co = transform(vertex.co)
    trousers.name = "trousers"
    shrink_textures(trousers)

    left = import_piece(source / "boots.glb")
    right = left.copy()
    right.data = left.data.copy()
    bpy.context.collection.objects.link(right)
    points = [Vector((-v.co.y, v.co.x, v.co.z)) for v in left.data.vertices]
    low, high = bounds(points)
    size = high - low
    center = (low + high) / 2
    for boot, side in ((left, 1), (right, -1)):
        boot.name = "Boot L" if side > 0 else "Boot R"
        for vertex, point in zip(boot.data.vertices, points):
            fraction = (point.z - low.z) / size.z
            ankle = c["ankle"][0] - (.023 if male else .012) * smoothstep(.40, .92, fraction)
            width = .141 if male else .111
            depth = .195 if male else .157
            vertex.co = (side * (ankle + (point.x - center.x) / size.x * width),
                         (point.y - center.y) / size.y * depth + c["ankle"][1] - .035,
                         .003 + fraction * (c["boot"] + .009))
        if side < 0:
            boot.data.flip_normals()
        bind(boot, rig, c)
        for vertex in boot.data.vertices:
            vertex.co = transform(vertex.co)
        boot.name = "boot_l" if side > 0 else "boot_r"
        boot.data.update()
    shrink_textures(left)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sources", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--styles", nargs="+", choices=STYLES, default=STYLES)
    parser.add_argument("--extra", type=Path)
    parser.add_argument("--starter", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.output.mkdir(parents=True, exist_ok=True)
    for profile, builds in BUILDS.items():
        for name, strength, chest in builds:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            transform = body_shape(profile, strength, chest)
            rig = make_rig(PROFILES[profile], transform)
            for style in args.styles:
                fit(args.sources / f"{style}.glb", style, profile, transform, rig)
            if args.extra:
                for style in ("scales", "mail", "lamellar"):
                    source = args.extra / f"{style}.glb"
                    if source.exists():
                        fit(source, style, profile, transform, rig)
            if args.starter:
                fit_lower_layers(args.starter, profile, transform, rig)
            bpy.ops.export_scene.gltf(filepath=str(args.output / f"{name}.glb"), export_format="GLB",
                                     export_animations=False, export_image_format="JPEG",
                                     export_jpeg_quality=83)


if __name__ == "__main__":
    main()
