"""Dress and rig the Meshy pilot, and render its creator thumbnails in Blender."""
import argparse
from array import array
from math import cos, exp, pi, sin
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "godot" / "assets"
ART = ROOT / "hero_remote" / "static" / "art" / "creator"
HEIGHT = 1.82
HAIRSTYLES = (0, 1, 2, 8)


def smoothstep(start, end, value):
    t = min(1.0, max(0.0, (value - start) / (end - start)))
    return t * t * (3.0 - 2.0 * t)


def material(name, rgb):
    result = bpy.data.materials.new(name)
    result.diffuse_color = (*rgb, 1)
    result.roughness = 0.88
    shader = result.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = .88
    return result


def body_from_meshy(source):
    bpy.ops.import_scene.gltf(filepath=str(source))
    body, = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    low = min(v.co.z for v in body.data.vertices)
    high = max(v.co.z for v in body.data.vertices)
    scale = HEIGHT / (high - low)
    body.name = body.data.name = "MeshyBody"
    mesh = bmesh.new()
    mesh.from_mesh(body.data)
    bmesh.ops.remove_doubles(mesh, verts=list(mesh.verts), dist=0.00005)
    keep_connected_body(mesh)
    bmesh.ops.holes_fill(mesh, edges=[edge for edge in mesh.edges if edge.is_boundary], sides=0)
    for v in mesh.verts:
        v.co = (v.co.x * scale, v.co.y * scale, (v.co.z - low) * scale)
    rebuild_eye_surface(mesh)
    # The planes share vertices with the rest of the model so the hems stay clean.
    for height in (.044, .25, .272, .715, .755, 1.12, 1.145, 1.352, 1.375):
        bmesh.ops.bisect_plane(mesh, geom=[*mesh.verts, *mesh.edges, *mesh.faces],
                              plane_co=(0, 0, height), plane_no=(0, 0, 1), dist=.00001)
    palette = {
        "skin": (.63, .31, .17), "cloth": (.072, .245, .208),
        "hem": (.35, .23, .105), "pants": (.19, .119, .087),
        "boots": (.112, .061, .036), "sole": (.037, .022, .016),
        "belt": (.10, .044, .020), "gold": (.61, .32, .07),
    }
    body.data.materials.clear()
    for name, rgb in palette.items():
        body.data.materials.append(material(name, rgb))
    indexes = {name: index for index, name in enumerate(palette)}
    for face in mesh.faces:
        x, depth, height = face.calc_center_median()
        side = abs(x)
        finish = "skin"
        if height < .044:
            finish = "sole"
        elif height < .25:
            finish = "boots"
        elif height < .272:
            finish = "hem"
        elif side < .35 and height < .715:
            finish = "pants"
        elif side < .35 and height < .755:
            finish = "gold" if side < .039 and depth < -.11 else "belt"
        elif height < 1.375 and ((side < .31 and height > .75) or height > 1.12):
            finish = "hem" if height > 1.352 or (side > .32 and height < 1.145) else "cloth"
        face.material_index = indexes[finish]
        face.smooth = True
    bmesh.ops.recalc_face_normals(mesh, faces=list(mesh.faces))
    for v in mesh.verts:
        x, y, z = v.co
        tunic = smoothstep(.72, .77, z) * (1 - smoothstep(1.29, 1.33, z))
        tunic *= 1 - smoothstep(.30, .40, abs(x))
        boot = (1 - smoothstep(.245, .28, z)) * smoothstep(0, .04, z)
        v.co.x += (.025 * tunic + .017 * boot) * (1 if x >= 0 else -1) * smoothstep(.025, .16, abs(x))
        v.co.y *= 1 + .11 * tunic + .13 * boot
    mesh.to_mesh(body.data)
    mesh.free()
    body.data.update()
    boots = body.vertex_groups.new(name="BootSmooth")
    for v in body.data.vertices:
        if v.co.z < .19:
            boots.add([v.index], (1 - smoothstep(.07, .19, v.co.z)) * smoothstep(.01, .05, v.co.z), "REPLACE")
    smoothing = body.modifiers.new("Smooth leather toes", "SMOOTH")
    group_name = boots.name
    smoothing.factor, smoothing.iterations, smoothing.vertex_group = .85, 12, group_name
    bpy.ops.object.modifier_apply(modifier=smoothing.name)
    body.vertex_groups.remove(body.vertex_groups[group_name])
    lips = body.vertex_groups.new(name="Lip line")
    group_name = lips.name
    for v in body.data.vertices:
        x, y, z = v.co
        weight = smoothstep(1.476, 1.489, z) * (1 - smoothstep(1.511, 1.532, z))
        weight *= (1 - smoothstep(.080, .119, abs(x))) * smoothstep(.057, .110, -y)
        if weight > 0:
            lips.add([v.index], weight, "REPLACE")
    smoothing = body.modifiers.new("Soften the original lip line", "SMOOTH")
    smoothing.factor, smoothing.iterations, smoothing.vertex_group = .72, 16, group_name
    bpy.ops.object.modifier_apply(modifier=smoothing.name)
    body.vertex_groups.remove(body.vertex_groups[group_name])
    uv = body.data.uv_layers.new(name="Face projection")
    coverage = body.data.uv_layers.new(name="Face coverage")
    for poly in body.data.polygons:
        for slot in poly.loop_indices:
            x, y, z = body.data.vertices[body.data.loops[slot].vertex_index].co
            uv.data[slot].uv = (x / .36 + .5, (z - 1.435) / .34)
            coverage.data[slot].uv = (smoothstep(.027, .075, -y), 0)
    return body


def keep_connected_body(mesh):
    unvisited = set(mesh.verts)
    components = []
    while unvisited:
        first = unvisited.pop()
        component = [first]
        for vertex in component:
            for edge in vertex.link_edges:
                neighbor = edge.other_vert(vertex)
                if neighbor in unvisited:
                    unvisited.remove(neighbor)
                    component.append(neighbor)
        components.append(component)
    body = max(components, key=len)
    assert len(body) > .90 * len(mesh.verts)
    body_vertices = set(body)
    bmesh.ops.delete(mesh, geom=[vertex for vertex in mesh.verts if vertex not in body_vertices],
                     context="VERTS")


def surface_of(body):
    return BVHTree.FromPolygons([v.co for v in body.data.vertices], [p.vertices for p in body.data.polygons])


def rebuild_eye_surface(mesh):
    # Keep a single exterior surface through the brows, eyes, and nose bridge.
    outline = [
        (-.123, 1.559), (-.087, 1.510), (.087, 1.510), (.123, 1.559),
        (.123, 1.701), (.093, 1.755), (-.093, 1.755), (-.123, 1.701),
    ]
    center = Vector((0, 0, 1.631))
    sculpt = BVHTree.FromBMesh(mesh)
    points = [Vector((x, 0, z)) for x, z in outline]
    planes = []
    for a, b in zip(points, points[1:] + points[:1]):
        delta = b - a
        normal = Vector((delta.z, 0, -delta.x)).normalized()
        bmesh.ops.bisect_plane(mesh, geom=[*mesh.verts, *mesh.edges, *mesh.faces],
                              plane_co=a, plane_no=normal, dist=.00001)
        planes.append((a, normal))
    old_faces = set()
    for face in mesh.faces:
        point = face.calc_center_median()
        if point.y < .006 and all(normal.dot(point - edge) < .00001 for edge, normal in planes):
            old_faces.add(face)
    boundary = {}
    for face in old_faces:
        for edge in face.edges:
            if len(edge.link_faces) == 2 and any(neighbor not in old_faces for neighbor in edge.link_faces):
                a, b = edge.verts
                boundary.setdefault(a, []).append(b)
                boundary.setdefault(b, []).append(a)
    assert boundary and all(len(neighbors) == 2 for neighbors in boundary.values())
    loops = []
    pending = set(boundary)
    while pending:
        start = pending.pop()
        loop = [start]
        previous, vertex = start, boundary[start][0]
        while vertex != start:
            pending.remove(vertex)
            loop.append(vertex)
            previous, vertex = vertex, next(item for item in boundary[vertex] if item != previous)
        loops.append(loop)
    rim = max(loops, key=lambda loop: sum((a.co - b.co).length for a, b in zip(loop, loop[1:] + loop[:1])))
    bmesh.ops.delete(mesh, geom=list(old_faces), context="FACES")

    def skin_depth(x, z):
        cheek = -.113 + 3.9 * x * x + 1.8 * (z - 1.665)**2
        nose_radius = (x / .078)**2 + ((z - 1.574) / .074)**2
        nose = .143 * exp(-1.75 * nose_radius) * (1 - smoothstep(.9, 1.55, nose_radius))
        depth = cheek - nose
        likeness = 1 - smoothstep(.17, .58, nose_radius)
        if likeness > 0:
            hit, *_ = sculpt.ray_cast((x, -1, z), (0, 1, 0))
            if hit is not None:
                depth += (hit.y - depth) * likeness
        return depth

    center.y = skin_depth(center.x, center.z)
    core = mesh.verts.new(center)
    prior_ring = []
    for ring in range(1, 17):
        t = ring / 16
        loop = []
        for edge in rim:
            if t == 1:
                loop.append(edge)
                continue
            point = center.lerp(edge.co, t)
            offset = edge.co.y - skin_depth(edge.co.x, edge.co.z)
            point.y = skin_depth(point.x, point.z) + offset * smoothstep(.45, 1, t)
            loop.append(mesh.verts.new(point))
        for i, point in enumerate(loop):
            previous_i = (i - 1) % len(loop)
            vertices = ((core, loop[previous_i], point) if not prior_ring else
                        (prior_ring[previous_i], loop[previous_i], point, prior_ring[i]))
            mesh.faces.new(vertices)
        prior_ring = loop
    bmesh.ops.holes_fill(mesh, edges=[edge for edge in mesh.edges if edge.is_boundary], sides=0)


def make_rig():
    skeleton = bpy.data.armatures.new("MeshySkeleton")
    rig = bpy.data.objects.new("MeshyRig", skeleton)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")

    def joint(name, base, tip, parent=None):
        bone = skeleton.edit_bones.new(name)
        bone.head, bone.tail = base, tip
        if parent:
            bone.parent = skeleton.edit_bones[parent]

    joint("hips", (0, 0, .69), (0, 0, .86))
    joint("spine", (0, .01, .86), (0, .025, 1.34), "hips")
    joint("head", (0, .02, 1.37), (0, .02, 1.74), "spine")
    for side, sign in (("R", -1), ("L", 1)):
        def at(x, y, z):
            return sign * x, y, z

        joint(f"upper_arm.{side}", at(.31, .024, 1.31), at(.485, .012, 1.075), "spine")
        joint(f"forearm.{side}", at(.485, .012, 1.075), at(.604, -.026, .91), f"upper_arm.{side}")
        joint(f"hand.{side}", at(.604, -.026, .91), at(.674, -.042, .79), f"forearm.{side}")
        joint(f"thigh.{side}", at(.148, .022, .75), at(.18, -.01, .482), "hips")
        joint(f"shin.{side}", at(.18, -.01, .482), at(.201, .011, .174), f"thigh.{side}")
        joint(f"foot.{side}", at(.201, .011, .174), at(.216, -.115, .072), f"shin.{side}")
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


def bind(body, rig):
    body.parent = rig
    skin = body.modifiers.new("Skin", "ARMATURE")
    skin.object = rig
    groups = {bone.name: body.vertex_groups.new(name=bone.name) for bone in rig.data.bones}
    for v in body.data.vertices:
        x, _, z = v.co
        side = "R" if x < 0 else "L"
        arm = smoothstep(.25, .43, abs(x)) * smoothstep(.49, .60, z) * (1 - smoothstep(1.33, 1.44, z))
        forearm = 1 - smoothstep(1.03, 1.14, z)
        hand = max(1 - smoothstep(.87, .965, z), smoothstep(.60, .65, abs(x)))
        legs = (1 - smoothstep(.64, .81, z)) * (1 - arm)
        shin = 1 - smoothstep(.43, .55, z)
        foot = 1 - smoothstep(.13, .235, z)
        trunk = 1 - arm - legs
        head = smoothstep(1.34, 1.44, z)
        chest = smoothstep(.77, 1.01, z)
        weights = {
            f"upper_arm.{side}": arm * (1 - forearm), f"forearm.{side}": arm * forearm * (1 - hand),
            f"hand.{side}": arm * forearm * hand,
            f"thigh.{side}": legs * (1 - shin), f"shin.{side}": legs * shin * (1 - foot),
            f"foot.{side}": legs * shin * foot, "hips": trunk * (1 - head) * (1 - chest),
            "spine": trunk * (1 - head) * chest, "head": trunk * head,
        }
        assert abs(sum(weights.values()) - 1) < 1e-5
        if abs(x) > .60 and z < .88:
            assert weights[f"hand.{side}"] > .85 and weights[f"thigh.{side}"] < 1e-6
        for name, weight in weights.items():
            if weight > 0.0001:
                groups[name].add([v.index], weight, "REPLACE")


def add_shapes(body):
    body.shape_key_add(name="Basis")
    shapes = {}
    for name in ("TorsoSlim", "TorsoBroad", "ArmsSlim", "ArmsBroad", "LegsSlim", "LegsBroad",
                 "HeadWide", "FaceStern", "FaceKind"):
        shapes[name] = body.shape_key_add(name=name)
    for v in body.data.vertices:
        x, y, z = v.co
        side = abs(x)
        torso = smoothstep(.70, .87, z) * (1 - smoothstep(1.24, 1.38, z)) * (1 - smoothstep(.25, .43, side))
        arms = smoothstep(.32, .50, side) * smoothstep(.72, .92, z) * (1 - smoothstep(1.30, 1.40, z))
        legs = (1 - smoothstep(.46, .77, z)) * smoothstep(.075, .19, z)
        chest = smoothstep(1.04, 1.19, z) * (1 - smoothstep(1.25, 1.37, z))
        chest *= (1 - smoothstep(.21, .33, side)) * smoothstep(.035, .17, -y)
        upper_arm = arms * smoothstep(1.00, 1.16, z)
        upper_arm *= 1 - smoothstep(1.24, 1.36, z)
        scalp = smoothstep(1.40, 1.55, z)
        muzzle = smoothstep(.08, .20, -y) * (1 - smoothstep(.075, .13, side))
        muzzle *= smoothstep(1.513, 1.557, z) * (1 - smoothstep(1.586, 1.625, z))
        jaw = smoothstep(1.37, 1.46, z) * (1 - smoothstep(1.49, 1.57, z))
        positions = {
            "TorsoSlim": (x * (1 - .28 * torso), y * (1 - .35 * torso) + .025 * chest, z),
            "TorsoBroad": (x * (1 + .34 * torso), y * (1 + .34 * torso) - .040 * chest, z),
            "ArmsSlim": (x * (1 - .13 * arms), y * (1 - .27 * arms), z + .018 * arms),
            "ArmsBroad": (x * (1 + .14 * arms), y * (1 + .32 * arms + .20 * upper_arm), z - .015 * arms),
            "LegsSlim": (x * (1 - .19 * legs), y * (1 - .26 * legs), z + .025 * legs),
            "LegsBroad": (x * (1 + .26 * legs), y * (1 + .28 * legs), z - .024 * legs),
            "HeadWide": (x * (1 + .17 * scalp), y, z),
            "FaceStern": (x * (1 + .13 * muzzle + .12 * jaw), y - .042 * muzzle, z),
            "FaceKind": (x * (1 - .10 * muzzle - .10 * jaw), y + .035 * muzzle, z),
        }
        for name, point in positions.items():
            shapes[name].data[v.index].co = point
    return shapes


def attach_to_head(obj, rig):
    obj.parent = rig
    mod = obj.modifiers.new("Skin", "ARMATURE")
    mod.object = rig
    obj.vertex_groups.new(name="head").add(list(range(len(obj.data.vertices))), 1, "REPLACE")


def face_texture(expression):
    size = 512
    image = bpy.data.images.new(f"Meshy face {expression}", width=size, height=size, alpha=True)
    features = {
        "neutral": (.024, .028, 1.644, 1.708, .008, -.10, -.009, 1.495, .075, .012),
        "stern": (.026, .017, 1.644, 1.700, .010, .32, -.005, 1.502, .068, -.010),
        "kind": (.026, .032, 1.649, 1.720, .007, -.12, -.010, 1.491, .080, .018),
    }
    eye_w, eye_h, eye_z, brow_z, brow_h, slope, arch, lip_z, lip_w, lip_curve = features[expression]
    brushes = []
    for side in (-1, 1):
        brushes.extend((
            (side * .071, eye_z, eye_w + .0015, eye_h + .0018, (.29, .14, .076), 0, 0),
            (side * .071, eye_z, eye_w, eye_h, (.80, .72, .58), .085 * side if expression == "stern" else 0, 0),
            (side * .069, eye_z, .014, eye_h * .70, (.17, .068, .029), 0, 0),
            (side * .068, eye_z, .008, eye_h * .46, (.023, .012, .008), 0, 0),
            (side * .068 - .004, eye_z + eye_h * .28, .004, .004, (.95, .86, .71), 0, 0),
            (side * .073, brow_z, .040, brow_h, (.065, .03, .016), slope * side, arch),
        ))
    brushes.append((0, lip_z, lip_w, .0035, (.096, .041, .023), 0, lip_curve))
    pixels = array("f", [0.0]) * (size * size * 4)
    for cx, cz, rx, rz, color, slope, curve in brushes:
        first = max(0, int(((cx - rx) / .36 + .5) * size) - 1)
        last = min(size, int(((cx + rx) / .36 + .5) * size) + 2)
        for column in range(first, last):
            x = ((column + .5) / size - .5) * .36 - cx
            center = cz + slope * x + curve * (x / rx)**2
            bottom = max(0, int((center - rz - 1.435) / .34 * size) - 1)
            top = min(size, int((center + rz - 1.435) / .34 * size) + 2)
            for row in range(bottom, top):
                z = 1.435 + (row + .5) / size * .34 - center
                radius = ((x / rx)**2 + (z / rz)**2)**.5
                alpha = 1 - smoothstep(.93, 1.02, radius)
                if not alpha:
                    continue
                start = 4 * (row * size + column)
                old = pixels[start + 3]
                out = alpha + old * (1 - alpha)
                for channel, value in enumerate(color):
                    pixels[start + channel] = (alpha * value + (1 - alpha) * old * pixels[start + channel]) / out
                pixels[start + 3] = out
    image.pixels.foreach_set(pixels)
    filename = "meshy_face.png" if expression == "neutral" else f"meshy_face_{expression}.png"
    image.filepath_raw = str(ASSETS / filename)
    image.file_format = "PNG"
    image.save()
    return image


def apply_face_texture(body, image):
    nodes = body.data.materials[0].node_tree
    shader = nodes.nodes.get("Principled BSDF")
    paint = nodes.nodes.new("ShaderNodeTexImage")
    paint.image = image
    paint.extension = "CLIP"
    projection = nodes.nodes.new("ShaderNodeUVMap")
    projection.uv_map = "Face projection"
    coverage = nodes.nodes.new("ShaderNodeUVMap")
    coverage.uv_map = "Face coverage"
    channels = nodes.nodes.new("ShaderNodeSeparateXYZ")
    alpha = nodes.nodes.new("ShaderNodeMath")
    alpha.operation = "MULTIPLY"
    color = nodes.nodes.new("ShaderNodeMixRGB")
    color.inputs[1].default_value = shader.inputs["Base Color"].default_value
    nodes.links.new(projection.outputs["UV"], paint.inputs["Vector"])
    nodes.links.new(coverage.outputs["UV"], channels.inputs[0])
    nodes.links.new(channels.outputs["X"], alpha.inputs[0])
    nodes.links.new(paint.outputs["Alpha"], alpha.inputs[1])
    nodes.links.new(alpha.outputs[0], color.inputs[0])
    nodes.links.new(paint.outputs["Color"], color.inputs[2])
    nodes.links.new(color.outputs[0], shader.inputs["Base Color"])


def hair_cap(style, rig, surface):
    vertices, faces = [], []
    rings, steps = 20, 64
    ends = 8 if style == 2 else 0
    for j in range(rings + ends + 1):
        t = min(1.0, max(.002, j / rings))
        fall = (j - rings) / ends if j > rings else 0
        for i in range(steps):
            theta = 2 * pi * i / steps
            front = cos(theta)
            edge = 1.17 - .29 * front
            detail = .11 * sin(theta * 8 + t * 2) if style == 8 else .05 * sin(theta * 4)
            edge += detail
            if style == 2:
                edge += .125 * (1 - max(0, front))
            angle = t * edge
            ridge = .012 * sin(theta * 11 + t * (6 if style == 2 else 1))
            if style == 2:
                ridge += .011 * cos(7 * theta + 2.2 * t) * sin(pi * t)
            elif style == 8:
                ridge += .038 * (.5 + .5 * cos(theta * 14 + t * 10))**2 * sin(pi * t)**.65
            width = .190 if style == 2 else .172
            depth = .183 if style == 2 else .166
            x = (width + ridge) * sin(angle) * sin(theta)
            y = .036 - (depth + ridge) * sin(angle) * front
            z = 1.615 + (.238 + ridge) * cos(angle)
            center = Vector((0, .042, 1.615))
            offset = Vector((x, y, z)) - center
            hit, _, _, distance = surface.ray_cast(center, offset.normalized(), .28)
            padding = .023 if style == 2 else .012
            fitted = offset.length + (.012 if style == 2 else 0)
            if hit is not None and hit.z > 1.535:
                fitted = max(fitted, distance + padding)
            point = center + offset.normalized() * fitted
            if style == 2:
                # The outer rows continue the crown behind the ears to chin length.
                flow = smoothstep(.11, .80, 1 - front)
                ends_at = 1.488 + .018 * sin(5 * theta + .5) + .012 * sin(9 * theta + 1.5)
                point.z -= fall * (.012 + flow * max(0, point.z - ends_at))
                point.y += (.026 + .043 * (1 - smoothstep(.20, .75, abs(front)))) * fall * flow
                point.y += .012 * sin(6 * theta + 2.4 * fall) * fall * flow
                point.x *= 1 - .10 * fall * flow
                assert point.z >= 1.425 and abs(point.x) < .29
            vertices.append(point)
            if j:
                a = (j - 1) * steps + i
                b = (j - 1) * steps + (i + 1) % steps
                faces.append((a, b, b + steps, a + steps))
    faces.append(tuple(range(steps - 1, -1, -1)))
    mesh = bpy.data.meshes.new(f"Hair{style}")
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(mesh.name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.data.materials.append(material(f"hair_{style}", (.183, .074, .031)))
    for face in obj.data.polygons:
        face.use_smooth = True
    attach_to_head(obj, rig)
    return obj


def render_cards(hair, shapes, output=ART, camera_position=(.64, -4.1, 1.82)):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 340
    scene.render.resolution_y = 210
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "WEBP"
    scene.render.image_settings.quality = 87
    scene.world = bpy.data.worlds.new("Portrait background")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (.055, .032, .021, 1)
    bg.inputs[1].default_value = .73

    def aim(obj, point):
        obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()

    cam = bpy.data.objects.new("Portrait camera", bpy.data.cameras.new("Portrait lens"))
    scene.collection.objects.link(cam)
    cam.data.type = "ORTHO"
    scene.camera = cam
    for index, (position, power, size, tint) in enumerate((
        ((-2.5, -3.7, 4.2), 430, 4.0, (1, .88, .73)),
        ((2.6, -2, 2.1), 155, 3.2, (.74, .84, 1)),
        ((1, 1.9, 3.1), 290, 2.5, (1, .73, .43)),
    )):
        light = bpy.data.lights.new(f"Studio {index}", "AREA")
        light.energy, light.size, light.color = power, size, tint
        obj = bpy.data.objects.new(light.name, light)
        scene.collection.objects.link(obj)
        obj.location = position
        aim(obj, (0, 0, 1.25))

    def shot(name, scale, position, point):
        cam.data.ortho_scale = scale
        cam.location = position
        aim(cam, point)
        scene.render.filepath = str(output / f"{name}.webp")
        bpy.ops.render.render(write_still=True)

    for key, obj in hair.items():
        obj.hide_render = key != 2
    for index, suffix in enumerate(("", "Broad", "Slim")):
        for part in ("Torso", "Arms", "Legs"):
            for variant in ("Broad", "Slim"):
                shapes[part + variant].value = float(suffix == variant)
        shot(f"build-{index}", 3.26, camera_position, (0, .02, .94))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--cards", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    body = body_from_meshy(args.source)
    rig = make_rig()
    bind(body, rig)
    shapes = add_shapes(body)
    surface = surface_of(body)
    paint = face_texture("neutral")
    face_texture("stern")
    face_texture("kind")
    hair = {name: hair_cap(name, rig, surface) for name in HAIRSTYLES if name != 1}
    bpy.ops.export_scene.gltf(filepath=str(ASSETS / "avatar_meshy.glb"), export_format="GLB",
                             export_animations=False, export_morph=True)
    if args.cards:
        ART.mkdir(parents=True, exist_ok=True)
        apply_face_texture(body, paint)
        render_cards(hair, shapes)


if __name__ == "__main__":
    main()
