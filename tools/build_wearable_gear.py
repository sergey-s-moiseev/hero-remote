"""Build wearable head and back silhouettes in Blender. Export pivots at the brow and shoulders."""

from math import cos, pi, sin, tau
from pathlib import Path

import bpy


OUTPUT = Path(__file__).resolve().parents[1] / "godot/assets/gear"
SEGMENTS = 32


def material(name, color, metallic=0.0):
    value = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    value.use_nodes = True
    shader = value.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = 0.64
    return value


def mesh(name, points, faces, finish, *, solid=0.0):
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(finish)
    for face in data.polygons:
        face.use_smooth = True
    # Cylindrical and draped pieces both get local UVs for the shared gameside textures.
    uv = data.uv_layers.new().data
    for face in data.polygons:
        for loop in face.loop_indices:
            x, y, z = data.vertices[data.loops[loop].vertex_index].co
            uv[loop].uv = (x * 3 + y, z * 2 + y)
    if solid:
        modifier = obj.modifiers.new("Cloth thickness", "SOLIDIFY")
        modifier.thickness = solid
    return obj


def lathe(name, rings, finish, *, solid=0.0, crown=False):
    vertices = []
    for z, rx, ry in rings:
        for seg in range(SEGMENTS):
            angle = seg * tau / SEGMENTS
            lift = 0.065 * max(0.0, cos(angle * 8)) if crown and z > 0.08 else 0.0
            vertices.append((rx * cos(angle), ry * sin(angle), z + lift))
    quads = [(r * SEGMENTS + s, r * SEGMENTS + (s + 1) % SEGMENTS,
              (r + 1) * SEGMENTS + (s + 1) % SEGMENTS, (r + 1) * SEGMENTS + s)
             for r in range(len(rings) - 1) for s in range(SEGMENTS)]
    return mesh(name, vertices, quads, finish, solid=solid)


def rivet(name, at, radius, finish, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=radius, location=at)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(finish)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


def bar(name, at, scale, finish, angle=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.rotation_euler[1] = angle
    obj.data.materials.append(finish)
    bevel = obj.modifiers.new("Soft edge", "BEVEL")
    bevel.width = .012
    bevel.segments = 2
    return obj


def markers(x, y, z):
    for index, name in enumerate(("StampAnchor", "ScarAnchor", "FastenerAnchor")):
        marker = bpy.data.objects.new(name, None)
        bpy.context.collection.objects.link(marker)
        marker.location = (x + index * .05, y, z)
        if y > 0:
            marker.rotation_euler[2] = pi


def head(kind, base, trim):
    if kind == "vessel_helm":
        lathe("Body", [(0, .181, .152), (.025, .18, .152), (.16, .16, .14),
                      (.177, .148, .129), (.177, .001, .001)], base, solid=.006)
        lathe("Trim", [(.008, .185, .155), (.028, .182, .154)], trim, solid=.006)
        for side in (-1, 1):
            bar("Trim handle", (side * .196, 0, .085), (.072, .047, .035), trim)
        rivet("Trim knob", (0, 0, .192), .028, trim, (1.0, 1.0, .7))
    elif kind in {"bowl_helm", "soft_hood", "tall_hood", "brim_hat"}:
        tall = kind == "tall_hood"
        brim = kind == "brim_hat"
        bands = [(0, .173, .149), (.041, .177, .152), (.11, .153, .132),
                 (.168, .10, .09), (.192 if not tall else .30, .001, .001)]
        if tall:
            bands[2:4] = [(.12, .158, .13), (.23, .093, .078)]
        lathe("Body", bands, base, solid=.006)
        lathe("Trim hat band", [(.019, .179, .155), (.044, .180, .155)], trim, solid=.005)
        if brim:
            lathe("Body brim", [(.025, .17, .147), (.013, .228, .220), (.035, .23, .22)],
                  base, solid=.008)
        elif kind == "bowl_helm":
            for index in range(5):
                a = (-.5 + index * .25) * pi
                rivet("Trim rivet", (.172 * sin(a), -.151 * cos(a), .034), .012, trim)
        elif kind == "tall_hood":
            rivet("Trim tassel", (0, 0, .31), .025, trim)
    elif kind == "crown_helm":
        lathe("Body", [(0, .174, .15), (.050, .177, .153), (.11, .175, .154)],
              base, solid=.012, crown=True)
        lathe("Trim", [(.008, .184, .158), (.035, .184, .158)], trim, solid=.005)
        for index in range(5):
            angle = index * .28 - .56
            rivet("Trim stone", (.177 * sin(angle), -.157 * cos(angle), .071), .016, trim)
    markers(-.05, -.158, .085)


def cape(kind, base, trim):
    if kind == "banner_cloak":
        bar("Trim staff", (.16, .17, -.13), (.026, .026, 1.15), trim, .12)
        bar("Trim crossbar", (.022, .16, .377), (.32, .023, .025), trim)
        rivet("Trim finial", (.22, .17, .456), .042, trim)
    if kind == "pack_cloak":
        rivet("Body sack", (0, .225, -.28), .22, base, (1.03, .56, 1.35))
        bar("Trim seam", (0, .342, -.25), (.028, .009, .315), trim)
    rows, columns = 13, 21
    vertices = []
    for row in range(rows):
        t = row / (rows - 1)
        for col in range(columns):
            u = 2 * col / (columns - 1) - 1
            width = .19 + .12 * t
            height = .68
            if kind == "banner_cloak":
                width = .145
                height = .70
            if kind in {"wing_cloak", "pack_cloak"}:
                width = (.16 + .41 * sin(t * pi * .89)) if kind == "wing_cloak" else (.19 + .04 * t)
                height = .48
            x = width * u
            y = .15 + .06 * t - .065 * u * u + .020 * cos(u * 4 * pi) * t
            top = .36 if kind == "banner_cloak" else 0.0
            z = top - height * t - .040 * abs(u) + .018 * sin((u + 1) * pi * 5) * t
            vertices.append((x, y, z))
    faces = [(r * columns + c, r * columns + c + 1,
              (r + 1) * columns + c + 1, (r + 1) * columns + c)
             for r in range(rows - 1) for c in range(columns - 1)]
    part = mesh("Body cloth", vertices, faces, base, solid=.010)
    part.data.materials.append(trim)
    for face in part.data.polygons:
        row, col = divmod(face.index, columns - 1)
        if row in {0, rows - 2} or col in {0, 1, columns - 3, columns - 2} or (
                kind in {"banner_cloak", "wing_cloak"} and col in {8, 11} and 3 <= row <= 8):
            face.material_index = 1
    if kind != "banner_cloak":
        for side in (-1, 1):
            rivet("Trim clasp", (side * .164, .088, -.024), .023, trim)
    markers(-.05, .232, -.22)


def main():
    OUTPUT.mkdir(exist_ok=True)
    for name in ("vessel_helm", "bowl_helm", "soft_hood", "tall_hood", "brim_hat",
                 "crown_helm", "cloth_cloak", "banner_cloak", "pack_cloak", "wing_cloak"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        metallic = 0.54 if name.endswith("helm") else 0.0
        base = material("Painted body", (.48, .39, .31), metallic)
        trim = material("Trim hardware", (.71, .50, .25), metallic)
        if name.endswith("cloak"):
            cape(name, base, trim)
        else:
            head(name, base, trim)
        bpy.ops.export_scene.gltf(filepath=str(OUTPUT / f"{name}.glb"), export_format="GLB",
                                  export_apply=True, export_animations=False)


if __name__ == "__main__":
    main()
