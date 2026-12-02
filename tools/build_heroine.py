"""Fit the heroine's textured Meshy sculpt to Hero Remote's rig and creator options."""
import argparse
from math import cos, exp, pi, sin, tau
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_meshy_hero import ART, ASSETS, attach_to_head, material, render_cards, smoothstep

HEIGHT = 1.82
HEAD_CENTER = Vector((0, .017, 1.707))
HAIR_STYLES = (0, 2, 8)
CONTOUR = {
    "hips": (0, .015, .96),
    "spine": (0, .019, 1.17),
    "neck": (0, .010, 1.551),
    "head": (0, .010, 1.77),
    "shoulder": (.193, .040, 1.474),
    "elbow": (.300, .024, 1.242),
    "wrist": (.388, -.022, 1.049),
    "fingers": (.434, -.044, .928),
    "hip": (.100, .027, .973),
    "knee": (.142, .018, .609),
    "ankle": (.195, .059, .133),
    "toe": (.205, -.081, .038),
}


def import_sculpt(source):
    bpy.ops.import_scene.gltf(filepath=str(source))
    parts = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    if not parts:
        raise ValueError("The GLB contains no mesh")
    bpy.ops.object.select_all(action="DESELECT")
    for part in parts:
        placement = part.matrix_world.copy()
        part.parent = None
        part.matrix_world = placement
        part.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    if len(parts) > 1:
        bpy.ops.object.join()
    body = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    body.name = body.data.name = "MeshyBody"
    vertices = body.data.vertices
    ground = min(v.co.z for v in vertices)
    scalp = max(v.co.z for v in vertices)
    scale = HEIGHT / (scalp - ground)
    center = (min(v.co.x for v in vertices) + max(v.co.x for v in vertices)) * .5
    for vertex in vertices:
        vertex.co.x = (vertex.co.x - center) * scale
        vertex.co.y *= scale
        vertex.co.z = (vertex.co.z - ground) * scale
    # The source splits UV seams into separate vertices. Keep the loop UVs but
    # weld the geometry so neighboring triangles share the same vertex normals.
    topology = bmesh.new()
    topology.from_mesh(body.data)
    bmesh.ops.remove_doubles(topology, verts=list(topology.verts), dist=.00006)
    head_faces = [edge for edge in topology.edges if all(v.co.z > 1.58 for v in edge.verts)]
    bmesh.ops.subdivide_edges(topology, edges=head_faces, cuts=1, use_grid_fill=True)
    bmesh.ops.dissolve_degenerate(topology, dist=.000025, edges=list(topology.edges))
    head = [vertex for vertex in topology.verts if vertex.co.z > 1.587]
    for _ in range(2):
        bmesh.ops.smooth_vert(topology, verts=head, factor=.28, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bmesh.ops.triangulate(topology, faces=list(topology.faces))
    flat = [face for face in topology.faces if face.calc_area() < 1e-11]
    if flat:
        bmesh.ops.delete(topology, geom=flat, context="FACES_ONLY")
    bmesh.ops.recalc_face_normals(topology, faces=list(topology.faces))
    topology.to_mesh(body.data)
    topology.free()
    if body.data.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    vertices = body.data.vertices
    masks = body.data.uv_layers.new(name="Rest position")
    for loop in body.data.loops:
        vertex = vertices[loop.vertex_index].co
        masks.data[loop.index].uv = (vertex.z * .5, vertex.x + .5)
    face_materials = {}
    for face in body.data.polygons:
        face.use_smooth = True
        if face.center.y >= -.036 or not 1.604 < face.center.z < 1.750:
            continue
        material_id = face.material_index
        if material_id not in face_materials:
            projected = body.data.materials[material_id].copy()
            projected.name = "heroine_face_projection"
            face_materials[material_id] = len(body.data.materials)
            body.data.materials.append(projected)
        face.material_index = face_materials[material_id]
    for image in bpy.data.images:
        if image.type == "IMAGE" and max(image.size) > 1536:
            factor = 1536 / max(image.size)
            image.scale(*(max(1, round(length * factor)) for length in image.size))
            image.pack()
    return body


def make_rig():
    data = bpy.data.armatures.new("HeroineSkeleton")
    rig = bpy.data.objects.new("HeroineRig", data)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")

    def bone(name, a, b, parent=None, side=1):
        result = data.edit_bones.new(name)
        result.head = (a[0] * side, a[1], a[2])
        result.tail = (b[0] * side, b[1], b[2])
        if parent:
            result.parent = data.edit_bones[parent]

    c = CONTOUR
    bone("hips", c["hips"], c["spine"])
    bone("spine", c["spine"], c["neck"], "hips")
    bone("head", c["neck"], c["head"], "spine")
    for letter, side in (("R", -1), ("L", 1)):
        for name, base, tip, parent in (
            ("upper_arm", "shoulder", "elbow", "spine"),
            ("forearm", "elbow", "wrist", f"upper_arm.{letter}"),
            ("hand", "wrist", "fingers", f"forearm.{letter}"),
            ("thigh", "hip", "knee", "hips"),
            ("shin", "knee", "ankle", f"thigh.{letter}"),
            ("foot", "ankle", "toe", f"shin.{letter}"),
        ):
            bone(f"{name}.{letter}", c[base], c[tip], parent, side)
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


def bind(body, rig):
    body.parent = rig
    modifier = body.modifiers.new("Skin", "ARMATURE")
    modifier.object = rig
    groups = {bone.name: body.vertex_groups.new(name=bone.name) for bone in rig.data.bones}
    for vertex in body.data.vertices:
        x, _, z = vertex.co
        side = "R" if x < 0 else "L"
        inside_arm = .174 + (.35 * max(0, 1.38 - z))
        arm = smoothstep(inside_arm - .021, inside_arm + .029, abs(x))
        arm *= smoothstep(.775, .85, z) * (1 - smoothstep(1.474, 1.545, z))
        forearm = 1 - smoothstep(1.190, 1.283, z)
        hand = 1 - smoothstep(1.008, 1.067, z)
        legs = (1 - smoothstep(.965, 1.106, z)) * (1 - arm)
        shin = 1 - smoothstep(.565, .655, z)
        foot = 1 - smoothstep(.094, .181, z)
        upper = 1 - arm - legs
        head = smoothstep(1.545, 1.608, z)
        torso = smoothstep(1.029, 1.269, z)
        weights = {
            f"upper_arm.{side}": arm * (1 - forearm), f"forearm.{side}": arm * forearm * (1 - hand),
            f"hand.{side}": arm * forearm * hand,
            f"thigh.{side}": legs * (1 - shin), f"shin.{side}": legs * shin * (1 - foot),
            f"foot.{side}": legs * shin * foot, "hips": upper * (1 - head) * (1 - torso),
            "spine": upper * (1 - head) * torso, "head": upper * head,
        }
        for name, weight in weights.items():
            if weight > .0001:
                groups[name].add([vertex.index], weight, "REPLACE")


def add_shapes(body):
    chest_weights = []
    for vertex in body.data.vertices:
        x, y, z = vertex.co
        profile = exp(-((abs(x) - .069) / .062) ** 2 - ((z - 1.302) / .089) ** 2)
        front = smoothstep(.040, .096, -y)
        chest_weights.append(profile * front)
        vertex.co.y -= .026 * chest_weights[-1]
    body.shape_key_add(name="Basis")
    shapes = {name: body.shape_key_add(name=name) for name in (
        "TorsoSlim", "TorsoBroad", "ArmsSlim", "ArmsBroad", "LegsSlim", "LegsBroad",
        "HeadWide", "FaceStern", "FaceKind",
    )}
    for vertex in body.data.vertices:
        x, y, z = vertex.co
        side = abs(x)
        chest = chest_weights[vertex.index]
        torso = smoothstep(1.00, 1.15, z) * (1 - smoothstep(1.38, 1.52, z))
        torso *= 1 - smoothstep(.15, .215, side)
        arms = smoothstep(.18, .235, side) * smoothstep(.99, 1.08, z) * (1 - smoothstep(1.40, 1.50, z))
        legs = smoothstep(.16, .29, z) * (1 - smoothstep(.91, 1.01, z)) * (1 - smoothstep(.21, .27, side))
        head = smoothstep(1.554, 1.629, z)
        face = smoothstep(.015, .069, -y) * (1 - smoothstep(.048, .071, side))
        brow = face * smoothstep(1.687, 1.724, z) * (1 - smoothstep(1.744, 1.772, z))
        mouth = face * smoothstep(1.595, 1.642, z) * (1 - smoothstep(1.646, 1.675, z))
        corner = smoothstep(.009, .039, side)
        points = {
            "TorsoSlim": (x * (1 - .23 * torso), y * (1 - .18 * torso) + .026 * chest, z),
            "TorsoBroad": (x * (1 + .24 * torso), y * (1 + .20 * torso) - .043 * chest, z),
            "ArmsSlim": (x * (1 - .065 * arms), y * (1 - .22 * arms), z),
            "ArmsBroad": (x * (1 + .070 * arms), y * (1 + .27 * arms), z),
            "LegsSlim": (x * (1 - .11 * legs), y * (1 - .21 * legs), z),
            "LegsBroad": (x * (1 + .17 * legs), y * (1 + .23 * legs), z),
            "HeadWide": (x * (1 + .10 * head), y, z),
            "FaceStern": (x, y - .006 * brow, z - .010 * brow - .004 * mouth * corner),
            "FaceKind": (x * (1 - .07 * mouth), y + .003 * brow, z + .007 * brow + .009 * mouth * corner),
        }
        for name, point in points.items():
            shapes[name].data[vertex.index].co = point
    return shapes


def hair_surface(body, style, rig):
    surface = BVHTree.FromPolygons([v.co for v in body.data.vertices], [f.vertices for f in body.data.polygons])
    vertices, faces = [], []
    steps, rings = 80, 26
    for row in range(rings + 1):
        t = max(.012, row / rings)
        for step in range(steps):
            theta = tau * step / steps
            front = cos(theta)
            edge = 1.42 - .51 * front + .089 * sin(3 * theta)
            if style == 0:
                edge -= .074 * (1 - max(front, 0))
            flow = smoothstep(.50, 1.20, 1 - front) if style == 2 else 0
            end_of_crown = 1 - .24 * flow
            crown = min(t / end_of_crown, 1)
            angle = crown * edge
            direction = Vector((sin(theta) * sin(angle), -front * sin(angle), cos(angle)))
            _, _, _, depth = surface.ray_cast(HEAD_CENTER, direction, .20)
            if depth is None:
                depth = .082
            swirl = 12 * theta - 5 * crown + 1.7 * sin(theta)
            ridge = (sin(swirl) * .5 + .5) ** 2 * .0035 * sin(pi * crown * .83)
            thickness = (.008 if style == 0 else .013) + ridge + .005 * sin(pi * crown)
            point = HEAD_CENTER + direction * (depth + thickness)
            if style == 2:
                length = smoothstep(end_of_crown, 1, t) * flow if flow else 0
                point.z -= length * (.146 + .032 * sin(3 * theta + 1.7) + .012 * cos(7 * theta))
                point.y += length * (.027 + .027 * sin(theta * 2) ** 2)
                point.x *= 1 + length * (.13 + .14 * sin(theta * 3))
                point.y += .010 * length * sin(9 * theta + 1.9 * length)
            vertices.append(point)
            if row:
                a = (row - 1) * steps + step
                b = (row - 1) * steps + (step + 1) % steps
                faces.append((a, b, b + steps, a + steps))
    faces.append(tuple(range(steps - 1, -1, -1)))
    if style == 2:
        for side, length in ((1.0, 1.0), (-1.0, .87)):
            for strand in range(3):
                x = .056 + .010 * strand
                flow_lock(vertices, faces, [
                    (side * (.014 + strand * .010), -.042, 1.813, .001),
                    (side * (x - .005), -.064 + strand * .005, 1.784, .015),
                    (side * (x + .014), -.042 + strand * .013, 1.721, .019),
                    (side * (x + .029), -.015 + strand * .011, 1.653, .019),
                    (side * (x + .047), -.030 + strand * .022, 1.594, .016),
                    (side * (x + .065), -.048 + strand * .025, 1.579 - .060 * length - .018 * strand, .002),
                ])
    elif style == 8:
        bottom = len(vertices)
        vertices.append(HEAD_CENTER + Vector((0, 0, -.03)))
        for i in range(steps):
            j = rings * steps + i
            k = rings * steps + (i + 1) % steps
            faces.append((k, j, bottom))
        curl_locks(vertices, faces, steps)
    mesh = bpy.data.meshes.new(f"Hair{style}")
    mesh.from_pydata(vertices, [], faces)
    obj = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if style == 8:
        bpy.context.view_layer.objects.active = obj
        obj.data.remesh_voxel_size = .002
        bpy.ops.object.voxel_remesh()
        soften = obj.modifiers.new("Polish merged curl contours", "SMOOTH")
        soften.factor, soften.iterations = .72, 2
        bpy.ops.object.modifier_apply(modifier=soften.name)
        triangles = sum(len(face.vertices) - 2 for face in obj.data.polygons)
        compact = obj.modifiers.new("Web hair budget", "DECIMATE")
        compact.ratio = min(1, 18_000 / triangles)
        bpy.ops.object.modifier_apply(modifier=compact.name)
        mesh = obj.data
    hair = material(f"hair_{style}", (.067, .025, .011))
    shade = hair.node_tree.nodes.get("Principled BSDF")
    shade.inputs["Roughness"].default_value = .73
    shade.inputs["Specular IOR Level"].default_value = .27
    obj.data.materials.append(hair)
    mesh.validate(clean_customdata=False)
    for face in mesh.polygons:
        face.use_smooth = True
    attach_to_head(obj, rig)
    return obj


def flow_lock(vertices, faces, path):
    path = [Vector(point) for point in path]
    count, steps = 8, 12
    start = len(vertices)
    for ring in range((len(path) - 1) * count + 1):
        idx = min(ring // count, len(path) - 2)
        t = (ring - idx * count) / count
        a, b = path[max(0, idx - 1)], path[idx]
        c, d = path[idx + 1], path[min(len(path) - 1, idx + 2)]
        velocity = c - a
        curve = 2*a - 5*b + 4*c - d
        cubic = 3*b - 3*c + d - a
        sample = b + .5 * (velocity + (curve + cubic*t)*t)*t
        tangent = (velocity.xyz + 2*curve.xyz*t + 3*cubic.xyz*t*t).normalized()
        across = Vector((0, -1, 0)).cross(tangent).normalized()
        depth = tangent.cross(across)
        for i in range(steps):
            angle = tau * i / steps
            off = cos(angle) * across + .64 * sin(angle) * depth
            vertices.append(sample.xyz + sample.w * off)
            if ring:
                left = start + (ring - 1) * steps + i
                right = start + (ring - 1) * steps + (i + 1) % steps
                faces.append((left, right, right + steps, left + steps))
    faces.append(tuple(reversed(range(start, start + steps))))
    faces.append(tuple(range(len(vertices) - steps, len(vertices))))


def curl_locks(vertices, faces, steps):
    vertical = Vector((0, 0, 1))
    sides = 10
    for row, count, radius in ((6, 6, .019), (11, 9, .018), (17, 12, .020), (23, 15, .019)):
        for lock in range(count):
            index = round((lock + .41 * (row % 2)) * steps / count) % steps
            point = vertices[row * steps + index]
            normal = (point - HEAD_CENTER).normalized()
            right = vertical.cross(normal).normalized()
            up = normal.cross(right)
            base = len(vertices)
            for ring in range(22):
                t = ring / 21
                theta = t * tau * (1 + .11 * sin(lock * 2)) + lock * 1.08 + row
                radial = cos(theta) * right + sin(theta) * up
                center = point + (radius * (1 - .73 * t)) * radial
                center += normal * (.001 + .004 * sin(pi * t))
                width = (.006 + .003 * sin(pi * t)) * (1 - .55 * t)
                for i in range(sides):
                    angle = tau * i / sides
                    vertices.append(center + width * (cos(angle) * radial + sin(angle) * normal))
                if ring:
                    for i in range(sides):
                        a = base + (ring - 1) * sides + i
                        b = base + (ring - 1) * sides + (i + 1) % sides
                        faces.append((a, a + sides, b + sides, b))
            faces.append(tuple(base + i for i in reversed(range(sides))))
            faces.append(tuple(len(vertices) - sides + i for i in range(sides)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, default=ASSETS / "avatar_meshy_female.glb")
    parser.add_argument("--cards", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    body = import_sculpt(args.source)
    rig = make_rig()
    bind(body, rig)
    shapes = add_shapes(body)
    hair = {style: hair_surface(body, style, rig) for style in HAIR_STYLES}
    bpy.ops.export_scene.gltf(filepath=str(args.output), export_format="GLB",
                             export_animations=False, export_morph=True)
    if args.cards:
        render_cards(hair, shapes, ART / "female", camera_position=(1.68, -3.79, 1.82))


if __name__ == "__main__":
    main()
