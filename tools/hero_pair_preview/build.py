"""Build fitted review meshes and three looping animations from the two Meshy sculpts."""
import argparse
import json
from math import copysign, cos, exp, pi, sin, tau
from pathlib import Path
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from geometry import flow_lock, smoothstep
import female_variants
import male_variants

SOURCE = HERE.parents[1] / "openspec/changes/hero-remote-mvp/references/visual/hero-pair/meshy"

VARIANTS = {"male": male_variants, "female": female_variants}

PROFILES = {
    "male": dict(shoulder=(.145, .038, .699), elbow=(.211, .019, .586),
                 wrist=(.274, -.026, .474), hand=(.308, -.036, .423),
                 hip=(.090, .007, .461), knee=(.094, .008, .274),
                 ankle=(.114, .044, .101), toe=(.123, -.073, .027),
                 neck=.775, hem=.416, belt=.533, cuff=(.209, .592),
                 arm_line=.131, arm_slope=.36, head_y=.013, boot=.185),
    "female": dict(shoulder=(.090, .018, .706), elbow=(.144, .028, .576),
                   wrist=(.205, .022, .466), hand=(.235, .012, .425),
                   hip=(.072, .015, .471), knee=(.067, .021, .303),
                   ankle=(.080, .044, .100), toe=(.081, -.038, .028),
                   neck=.769, hem=.451, belt=.551, cuff=(.139, .589),
                   arm_line=.083, arm_slope=.33, head_y=.013, boot=.183),
}

def surface(name, rgb, detail, roughness=.85, *, light=False):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = roughness
    if detail:
        n = 128 if light else 256
        y, x = np.mgrid[0:n, 0:n] / n
        rng = np.random.default_rng(7)
        noise = rng.normal(0, .028, (n, n))
        warp = np.sin(tau * 28 * x)
        weft = np.sin(tau * 28 * y)
        wear = np.sin(tau * (3 * x + 2 * y)) * np.sin(tau * (x - 4 * y))
        if detail == "linen":
            grain = .029 * (warp + weft) + .020 * warp * weft + .056 * wear + noise
        elif detail == "hair":
            grain = .10 * np.sin(tau * (28 * x + 2 * y)) + .080 * wear + noise
        else:
            grain = .055 * wear + .035 * (warp * weft) + noise
        rgb_linear = np.clip(np.array(rgb)[None, None, :] * (1 + grain[:, :, None]), 0, 1)
        alpha = np.ones((n, n, 1))
        image = bpy.data.images.new(name + " texture", n, n, alpha=False)
        rgb_srgb = np.where(rgb_linear < .00313, 12.92 * rgb_linear, 1.055 * rgb_linear ** (1/2.4) - .055)
        image.pixels.foreach_set(np.concatenate((rgb_srgb, alpha), axis=2).astype(np.float32).ravel())
        image.pack()
        node = mat.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        mat.node_tree.links.new(node.outputs["Color"], shader.inputs["Base Color"])
    return mat

def make_mesh(name, verts, faces, mat, scale=1):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    model = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(model)
    model.data.materials.append(mat)
    uv = data.uv_layers.new(name="Texture")
    for face in data.polygons:
        face.use_smooth = True
        for loop in face.loop_indices:
            p = data.vertices[data.loops[loop].vertex_index].co
            u = p.x if abs(face.normal.y) > .48 else p.y
            uv.data[loop].uv = (u * scale, p.z * scale)
    return model

def load_sculpt(profile):
    bpy.ops.import_scene.gltf(filepath=str(SOURCE / f"{profile}-base.glb"))
    obj = next(o for o in bpy.context.scene.objects if o.type == "MESH")
    points = [obj.matrix_world @ v.co for v in obj.data.vertices]
    min_z, max_z = min(p.z for p in points), max(p.z for p in points)
    height = max_z - min_z
    mid_x = (min(p.x for p in points) + max(p.x for p in points)) / 2
    coords = [Vector((p.x - mid_x, p.y, p.z - min_z)) / height for p in points]
    faces = [tuple(f.vertices) for f in obj.data.polygons]
    bpy.data.objects.remove(obj, do_unlink=True)
    return coords, faces

def body_shape(profile, strength, chest_volume):
    def transform(point):
        p = Vector(point)
        x, y, z = p
        side = abs(x)
        body = smoothstep(.375, .51, z) * (1 - smoothstep(.714, .784, z))
        lower = smoothstep(.10, .23, z) * (1 - smoothstep(.42, .54, z))
        upper = smoothstep(.44, .57, z) * (1 - smoothstep(.695, .759, z))
        arm = smoothstep(.105, .218, side) * smoothstep(.28, .42, z)
        arm *= 1 - smoothstep(.71, .78, z)
        core = (1 - smoothstep(.11, .24, side)) * body
        if profile == "male":
            lateral = .16 * body + .10 * lower + .08 * arm
            depth = .24 * core + .13 * lower + .16 * arm
            chest = .015 * strength * upper * (1 - smoothstep(.12, .19, side))
        else:
            lateral = .16 * body + .12 * lower + .095 * arm
            depth = .23 * core + .17 * lower + .16 * arm
            breast = exp(-((side - .041) / .047) ** 2 - ((z - .680) / .061) ** 2)
            breast *= 1 - smoothstep(.089, .136, side)
            chest = breast * chest_volume
        p.x *= 1 + strength * lateral
        p.y = .016 + (y - .016) * (1 + strength * depth)
        p.y -= chest * (1 - smoothstep(-.063, -.025, y))
        if profile == "male":
            # Keep the reference likeness, but rebalance the head, legs, and hands.
            head = smoothstep(.783, .820, z)
            p.x *= 1 - .145 * head
            p.y = .009 + (p.y - .009) * (1 - .145 * head)
            p.z += .054 * smoothstep(.075, .463, z) - .15 * head * (z - .805)
            lower_waist = (1 - smoothstep(.58, .675, z)) * smoothstep(.43, .53, z)
            p.y = .024 + (p.y - .024) * (1 - .09 * lower_waist * (1 - smoothstep(.11, .22, side)))
            hand = smoothstep(.208, .267, side) * (1 - smoothstep(.425, .483, z))
            wrist_x = copysign(.274 * (1 + strength * .11), x)
            p.x += (wrist_x - p.x) * .16 * hand
            p.y += (-.024 - p.y) * .14 * hand
            p.z += (.475 + .054 - p.z) * .14 * hand
            shoe = 1 - smoothstep(.041, .112, z)
            p.y = .011 + (p.y - .011) * (1 - .09 * shoe)
        return p
    return transform

def core_mesh(coords, faces):
    mesh = bmesh.new()
    mesh_verts = [mesh.verts.new(p) for p in coords]
    for face in faces:
        try:
            mesh.faces.new([mesh_verts[i] for i in face])
        except ValueError:
            continue
    bmesh.ops.remove_doubles(mesh, verts=list(mesh.verts), dist=.00008)
    bmesh.ops.recalc_face_normals(mesh, faces=list(mesh.faces))
    bmesh.ops.smooth_vert(mesh, verts=list(mesh.verts), factor=.32,
                         use_axis_x=True, use_axis_y=True, use_axis_z=True)
    return mesh

def cut(mesh, point, normal):
    bmesh.ops.bisect_plane(mesh, geom=[*mesh.verts, *mesh.edges, *mesh.faces],
                           plane_co=point, plane_no=normal, dist=.000005)

def in_arm(c, p):
    return abs(p.x) > c["arm_line"] + c["arm_slope"] * max(0, .657 - p.z) and .285 < p.z < .72

def sleeve_distance(c, p):
    return .56 * (abs(p.x) - c["cuff"][0]) - .83 * (p.z - c["cuff"][1])

def fit_surfaces(mesh, c, mats):
    cut(mesh, (0, 0, c["neck"] - .010), (0, 0, 1))
    cut(mesh, (0, 0, c["belt"] - .003), (0, 0, 1))
    cut(mesh, (0, 0, c["boot"] - .014), (0, 0, 1))
    for side in (-1, 1):
        cut(mesh, (side * c["cuff"][0], 0, c["cuff"][1]), (.56 * side, 0, -.83))
    mesh.normal_update()
    patches = {"Body": [], "Trousers": []}
    for face in mesh.faces:
        p = face.calc_center_median()
        if p.z >= c["neck"] - .010 or (in_arm(c, p) and sleeve_distance(c, p) > 0):
            patches["Body"].append(face)
        elif c["boot"] - .014 < p.z < c["belt"] - .003 and not in_arm(c, p):
            patches["Trousers"].append(face)
    results = []
    male = c["neck"] > .772
    elbow = Vector(c["elbow"])
    wrist = Vector(c["wrist"])
    axis = (wrist - elbow).normalized()
    for name, patch in patches.items():
        ids, vertices, faces = {}, [], []
        clothing = name == "Trousers"
        for face in patch:
            polygon = []
            for v in face.verts:
                if v not in ids:
                    ids[v] = len(vertices)
                    pos = v.co + v.normal * (.004 if clothing else 0)
                    if not clothing and c["neck"] - .011 <= pos.z < c["neck"] + .040:
                        radius_x, radius_y = (.065, .060) if male else (.046, .048)
                        yy = pos.y - .005
                        radial = ((pos.x / radius_x)**2 + (yy / radius_y)**2)**.5
                        fade = smoothstep(c["neck"] + .008, c["neck"] + .040, pos.z)
                        tuck = min(1.0, 1.0/max(radial, .01))
                        factor = tuck + (1 - tuck) * fade
                        pos.x *= factor
                        pos.y = .005 + yy * factor
                    if not clothing and pos.z < c["neck"] - .060:
                        point = Vector((abs(pos.x), pos.y, pos.z))
                        center = elbow + (point - elbow).dot(axis) * axis
                        radial = point - center
                        fit = 1 - smoothstep(.009, .039, sleeve_distance(c, pos))
                        radius = .044 if male else .029
                        if radial.length > radius:
                            point = point.lerp(center + radial.normalized() * radius, fit)
                            pos = Vector((copysign(point.x, pos.x), point.y, point.z))
                    if clothing and pos.z >= c["hem"] - .005:
                        width, front, back = (.153,.137,.106) if male else (.094,.078,.073)
                        fall = 1 - smoothstep(c["hem"], c["belt"] - .009, pos.z)
                        width += .044 * fall
                        depth = (front if pos.y < 0 else back) + .021 * fall
                        radial = ((pos.x/width)**2 + (pos.y/depth)**2)**.5
                        if radial > .94:
                            tuck = smoothstep(c["hem"]-.005, c["hem"]+.021, pos.z)
                            correction = 1 - (1 - .94/radial)*tuck
                            pos.x *= correction
                            pos.y *= correction
                    vertices.append(pos)
                polygon.append(ids[v])
            faces.append(polygon)
        mat = mats["trousers"] if clothing else mats["body"]
        obj = make_mesh(name, vertices, faces, mat, 2.05)
        if clothing:
            bpy.context.view_layer.objects.active = obj
            polish = obj.modifiers.new("Relax cloth over the legs", "SMOOTH")
            polish.factor = 0.80
            polish.iterations = 12
            bpy.ops.object.modifier_apply(modifier=polish.name)
        results.append(obj)
    return results


def ring_mesh(name, rows, mats, band_rows=None, reverse=False, caps=False):
    count = len(rows[0])
    faces = []
    for row in range(1, len(rows)):
        for step in range(count):
            a = (row - 1) * count + step
            b = (row - 1) * count + (step + 1) % count
            face = (a, b, b + count, a + count)
            faces.append(face[::-1] if reverse else face)
    if caps:
        faces.extend([tuple(reversed(range(count))), tuple(range((len(rows)-1)*count, len(rows)*count))])
    model = make_mesh(name, [vertex for row in rows for vertex in row], faces, mats[0], 2.05)
    for material in mats[1:]:
        model.data.materials.append(material)
    for face in model.data.polygons:
        face.material_index = (band_rows or {}).get(face.index // count, 0)
    return model


def torso_outfit(profile, c, mats):
    # z, half width, front extent and back extent of the cloth panel.
    male = (
        (.510, .151, .133, .101), (.545, .151, .138, .105),
        (.588, .151, .130, .106), (.635, .163, .124, .106),
        (.678, .171, .108, .102), (.704, .160, .094, .094),
        (.731, .139, .076, .082), (.755, .100, .063, .071),
        (.770, .078, .062, .072), (.780, .074, .062, .071), (.786, .074, .062, .071),
    )
    female = (
        (.529, .096, .078, .073), (.553, .092, .080, .073),
        (.593, .085, .079, .070), (.635, .096, .083, .071),
        (.670, .108, .089, .074), (.700, .112, .087, .075),
        (.725, .102, .075, .069), (.748, .076, .057, .061),
        (.766, .055, .045, .058), (.774, .052, .045, .057), (.781, .052, .045, .057),
    )
    shape = male if profile == "male" else female
    rows = []
    for z, width, front, back in shape:
        row = []
        for i in range(80):
            angle = tau * i / 80
            x = width * copysign(abs(sin(angle))**.84, sin(angle))
            y = -(front if cos(angle) >= 0 else back) * cos(angle)
            y += .0015 * sin(angle*5 + z*35)
            row.append((x, y, z))
        rows.append(row)
    return ring_mesh("Shirt", rows, [mats["shirt"]], caps=True)


def sleeves_for(profile, c, mats):
    male = profile == "male"
    sleeves = []
    elbow, cuff = Vector(c["elbow"]), Vector((c["cuff"][0], c["elbow"][1] - .012, c["cuff"][1]))
    shoulder = Vector(c["shoulder"])
    sizes = (.061, .058, .053, .045, .046, .047) if male else (.038, .036, .034, .030, .032, .033)
    for side in (-1, 1):
        start = shoulder.lerp(Vector((0, .023, shoulder.z + .005)), .45)
        finish = cuff + Vector((.007,0,-.013))
        centers = [start, shoulder.lerp(cuff, .28), shoulder.lerp(cuff, .55),
                   shoulder.lerp(cuff, .80), cuff, finish]
        rows = []
        for j, (center, radius) in enumerate(zip(centers, sizes)):
            axis = (centers[min(j+1, 5)] - centers[max(0,j-1)]).normalized()
            across = Vector((0, -1, 0)).cross(axis).normalized()
            depth = axis.cross(across).normalized()
            row = []
            for k in range(48):
                theta = tau*k/48
                p = center + radius * (cos(theta)*across + .87*sin(theta)*depth)
                p.x *= side
                row.append(p)
            rows.append(row)
        # The ring definition is mirrored for the opposite sleeve.
        sleeves.append(ring_mesh("Sleeve " + ("L" if side > 0 else "R"), rows,
                                [mats["shirt"]], reverse=side < 0, caps=True))
    return sleeves


def assembled_shirt(profile, c, mats):
    torso = torso_outfit(profile, c, mats)
    sleeves = sleeves_for(profile, c, mats)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in [torso, *sleeves]:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(obj.data)
        bm.free()
        obj.select_set(True)
    bpy.context.view_layer.objects.active = torso
    bpy.ops.object.join()
    torso.data.remesh_voxel_size = .0032
    bpy.ops.object.voxel_remesh()
    bm = bmesh.new()
    bm.from_mesh(torso.data)
    for _ in range(3):
        bmesh.ops.smooth_vert(bm, verts=list(bm.verts), factor=.54,
                             use_axis_x=True, use_axis_y=True, use_axis_z=True)
    waist = c["belt"] - .011
    collar = c["neck"] + .005
    cut(bm, (0, 0, waist), (0, 0, 1))
    cut(bm, (0, 0, collar), (0, 0, 1))
    for side in (-1, 1):
        cut(bm, (side * (c["cuff"][0] + .008), 0, c["cuff"][1] - .004), (.56 * side, 0, -.83))
    visible = []
    for face in bm.faces:
        p = face.calc_center_median()
        arm = in_arm(c, p)
        if p.z <= collar and (sleeve_distance(c, p) <= .008 if arm else p.z >= waist):
            visible.append(face)
    ids, vertices, faces = {}, [], []
    for f in visible:
        face = []
        for v in f.verts:
            if v not in ids:
                ids[v] = len(vertices)
                vertices.append(v.co.copy())
            face.append(ids[v])
        faces.append(face)
    bm.free()
    bpy.data.objects.remove(torso, do_unlink=True)
    result = make_mesh("Shirt", vertices, faces, mats["shirt"], 2.05)
    result.data.materials.append(mats["trim"])
    for face in result.data.polygons:
        p = face.center
        if p.z > collar - .007 or (in_arm(c, p) and sleeve_distance(c, p) > .001):
            face.material_index = 1
    return result


def boots_for(profile, c, mats):
    male = profile == "male"
    sizes = [
        (.003, .059,.075,.056,-.021), (.011,.065,.084,.059,-.023),
        (.024,.066,.086,.059,-.022), (.043,.064,.084,.054,-.019),
        (.066,.057,.064,.052,-.004), (.088,.050,.040,.044,.026),
        (.111,.048,.037,.045,.033), (.151,.056,.045,.058,.033),
        (.177,.064,.053,.063,.030), (.192,.065,.053,.064,.029),
    ] if male else [
        (.003,.045,.061,.043,-.005), (.011,.051,.068,.047,-.006),
        (.024,.052,.070,.047,-.006), (.042,.051,.067,.046,-.003),
        (.062,.048,.051,.043,.012), (.088,.042,.035,.041,.031),
        (.111,.041,.033,.043,.036), (.151,.046,.041,.048,.032),
        (.175,.049,.043,.049,.028), (.191,.050,.043,.050,.028),
    ]
    objects = []
    x_base = c["ankle"][0]
    for side in (-1, 1):
        rows = []
        for z, width, front, back, center in sizes:
            row = []
            x = x_base - .027 * smoothstep(.09, .185, z) if male else x_base - .013 * smoothstep(.09, .185, z)
            for k in range(48):
                theta = tau*k/48
                offset = width * copysign(abs(sin(theta)) ** .78, sin(theta))
                depth = -(front if cos(theta)>0 else back)*copysign(abs(cos(theta))**.78, cos(theta))
                row.append((side * (x + offset), center + depth, z))
            rows.append(row)
        objects.append(ring_mesh("Boot " + ("L" if side > 0 else "R"), rows,
                                 [mats["boots"], mats["sole"], mats["leather_edge"]],
                                 {0:1, 1:1, 8:2}, reverse=side < 0, caps=True))
    return objects


def belt_for(profile, c, mats):
    width, front, back = (.154,.139,.107) if profile == "male" else (.095,.081,.074)
    rows = []
    for z, thickness in ((c["belt"]-.014,.006), (c["belt"]-.011,.010),
                         (c["belt"]+.006,.010), (c["belt"]+.009,.006)):
        row = []
        for k in range(96):
            theta = tau * k / 96
            depth = front if cos(theta) >= 0 else back
            row.append(((width+thickness)*sin(theta), -(depth+thickness)*cos(theta), z))
        rows.append(row)
    return ring_mesh("Belt", rows, [mats["belt"]])


def facial_offset(point, profile, expression):
    x, y, z = point
    female = profile == "female"
    eyes = ((-.031, .894), (.043, .901)) if female else ((-.025, .903), (.047, .911))
    mouth_x, mouth_z = (.012, .840) if female else (.010, .849)

    def patch(cx, cz, width, height):
        return exp(-((x - cx) / width) ** 2 - ((z - cz) / height) ** 2)

    front = 1 - smoothstep(-.060, -.012, y)
    brows = sum(patch(cx, cz + .031, .027, .012) for cx, cz in eyes)
    corners = sum(patch(mouth_x + side * .030, mouth_z + .002, .017, .012) for side in (-1, 1))
    lower_lip = patch(mouth_x, mouth_z - .012, .030, .018)
    if expression == "Neutral":
        inner_brows = sum(patch(cx + side * .015, cz + .023, .022, .018)
                          for (cx, cz), side in zip(eyes, (1, -1)))
        return Vector((0, .008 * front * brows, front * (.007 * inner_brows - .004 * corners)))
    if expression == "Smile":
        return Vector((0, -.004 * front * corners, .012 * front * corners))
    if expression == "Frown":
        return Vector((0, 0, -.007 * front * (brows + corners)))
    if expression == "BrowRaise":
        return Vector((0, 0, .011 * front * brows))
    return Vector((0, .003 * front * lower_lip, -.013 * front * lower_lip))


def paint_face(obj, profile, light=False):
    skin = (.53, .26, .145)
    n = 256 if light else 512
    row, col = np.mgrid[0:n, 0:n] / (n - 1)
    x, z = .29 * col - .145, .755 + .275 * row
    rng = np.random.default_rng(9)
    rgb = np.broadcast_to(skin, (n, n, 3)).copy()
    def ink(color, alpha):
        nonlocal rgb
        weight = np.clip(alpha, 0, 1)[:, :, None]
        rgb += (np.array(color) - rgb) * weight

    female = profile == "female"
    def patch(cx, cz, rx, rz):
        return np.exp(-(((x-cx)/rx)**2+((z-cz)/rz)**2))

    for center in (-.040, .064):
        ink((.57,.20,.102), .31 * patch(center,.868,.024,.018))
        for i in range(28):
            px = center + rng.normal(0,.012)
            pz = .872 + rng.normal(0,.008)
            ink((.33,.134,.067), .68 * patch(px,pz,.0006+rng.random()*.001,.0008))
    mouth_x = .012 if female else .010
    mouth_z = .840 if female else .849
    lip_center = mouth_z + .001 * ((x-mouth_x)/.043)**2
    lip_form = np.exp(-(((x-mouth_x)/(.028 if female else .042))**4+
                        ((z-lip_center)/(.0058 if female else .0029))**2))
    ink((.38,.110,.075) if female else (.36,.139,.083), (.78 if female else .58)*lip_form)
    eyes = [(-.031,.894,.021,.011,.19),(.043,.901,.018,.010,-.34)] if female else [
        (-.025,.903,.022,.008,.10),(.047,.911,.017,.007,.17)]
    for i, (cx, cz, rx, rz, angle) in enumerate(eyes):
        xx, zz = x-cx,z-cz
        u = xx * cos(angle) - zz * sin(angle)
        v = xx * sin(angle) + zz * cos(angle)
        lens = (u/rx)**2 + (v/rz)**2
        white = np.clip((1.08-lens)*9, 0, 1)
        ink((.11,.043,.020), .66 * np.clip((1.34-lens)*4.8, 0, 1))
        ink((.83,.72,.58), white)
        pupil_x = cx+.0035
        pupil_z = cz+.0008
        r = ((x-pupil_x)/.0067)**2 + ((z-pupil_z)/.0076)**2
        ink((.29,.130,.044), white * np.clip((1-r)*7,0,1))
        ink((.028,.015,.008), white * np.clip((.39-r)*9,0,1))
        ink((.94,.88,.76), white * patch(pupil_x-.0022,pupil_z+.0027,.00145,.0015))
        brow_z = cz + .035 + (x-cx) * (-.12 if i == 0 else .12)
        brow = np.exp(-(((x-cx)/.024)**4+((z-brow_z)/.0052)**2))
        ink((.103,.043,.018), .90*brow)

    mat = surface("Painted face", skin, None, .72)
    tex = bpy.data.images.new("Hand-painted eyes, brows and freckles", n, n, alpha=False)
    rgb_srgb = np.where(rgb < .00313, 12.92 * rgb, 1.055 * rgb ** (1/2.4) - .055)
    tex.pixels.foreach_set(np.concatenate((rgb_srgb,np.ones((n,n,1))),axis=2).astype(np.float32).ravel())
    tex.pack()
    shader = mat.node_tree.nodes.get("Principled BSDF")
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = tex
    node.extension = "EXTEND"
    mat.node_tree.links.new(node.outputs["Color"],shader.inputs["Base Color"])
    obj.data.materials.append(mat)
    uv = obj.data.uv_layers.active
    for f in obj.data.polygons:
        pos = f.center
        if pos.y >= -.010 or pos.z <= .755:
            continue
        f.material_index = 1
        for loop in f.loop_indices:
            p = obj.data.vertices[obj.data.loops[loop].vertex_index].co
            uv.data[loop].uv = ((p.x+.145)/.29,(p.z-.755)/.275)

def tunic_skirt(profile, c, mats):
    verts, faces = [], []
    segments = 96
    join_z = c["belt"] - .009
    center = Vector((0, 0, join_z))
    width, front, back = (.153, .137, .106) if profile == "male" else (.094,.078,.073)
    for j, fall in enumerate((0, .13, .28, .43, .58, .73, .88, .94, 1)):
        for i in range(segments):
            theta = tau * i / segments
            heading = Vector((sin(theta), -cos(theta), 0))
            depth = front if cos(theta) > 0 else back
            r = 1 / ((heading.x / width)**2 + (heading.y / depth)**2)**.5 + .002
            flare = fall * (.025 + .025 * sin(theta)**2 + .0025 * cos(6*theta))
            p = center + heading * (r + flare)
            p.z = join_z + fall * (c["hem"] - join_z) + .002 * fall**2 * cos(4*theta)
            verts.append(p)
            if j:
                a = (j-1)*segments+i
                b = (j-1)*segments+(i+1)%segments
                faces.append((b,a,a+segments,b+segments))
    skirt = make_mesh("Tunic hem", verts, faces, mats["shirt"], 5)
    skirt.data.materials.append(mats["trim"])
    for f in list(skirt.data.polygons)[-segments:]:
        f.material_index = 1
    stitch_v, stitch_f = [], []
    for i in range(0, segments, 2):
        n = (len(verts) - 2 * segments)
        first, second = verts[n+i], verts[n+(i+1)%segments]
        outward = (first - center).xy.normalized()
        offset = Vector((outward.x, outward.y, 0)) * .0017
        flow_lock(stitch_v, stitch_f, [(*(first + offset), .0006),
                  (*((first + second)/2 + offset), .00105), (*(second + offset), .0006)])
    return skirt, make_mesh("Hem stitches", stitch_v, stitch_f, mats["thread"])

def trim_front(profile, c, tree, materials):
    verts, faces = [], []
    z_top = c["neck"] - .009
    for side in (-1, 1):
        for i in range(7):
            z = z_top - (.007 + .0044 * i)
            x = side * (.022 - .0026 * i)
            point, _, _, _ = tree.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))
            if point is not None:
                y = min(point.y - .012, (-.061 if profile == "male" else -.047) - .0012*i)
                flow_lock(verts, faces, [(x-.0012, y, z-.0019, .0002),
                                         (x, y-.0009, z, .00115),
                                         (x+.0013, y, z+.0019, .0002)])
    stitch = make_mesh("Tunic stitches", verts, faces, materials["thread"])
    p, _, _, _ = tree.ray_cast(Vector((0, -1, c["belt"] - .006)), Vector((0, 1, 0)))
    z, y = c["belt"] - .006, (-.157 if profile == "male" else -.096)
    verts, faces = [], []
    for a, b in (((-.022, -.010), (.022, -.010)), ((-.022, .010), (.022, .010)),
                 ((-.022, -.010), (-.022, .010)), ((.022, -.010), (.022, .010)),
                 ((-.019, 0), (.012, 0))):
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        flow_lock(verts, faces, [(a[0], y, z+a[1], .0022), (mid[0], y, z+mid[1], .0026),
                                 (b[0], y, z+b[1], .0022)])
    return stitch, make_mesh("Brass buckle", verts, faces, materials["brass"])

def hair_for(profile, c, tree, mat, style):
    verts, faces = [], []
    center = Vector((0, c["head_y"], .905))
    steps, rings = 88, 30
    female = profile == "female"
    settings = VARIANTS[profile].hair_parameters(style)
    standard = settings.get("depth", .016 if female else .013)
    bands = settings.get("bands", 8 if female else 6)
    curl_depth, ridge = settings.get("curl", .013), settings.get("ridge", .005)
    drop = settings.get("back_drop", .079 if female else .043)
    side_flare = settings.get("side_flare", .11)
    sweep = settings.get("sweep", 0.0)
    is_new_cap = settings["kind"] == "cap"
    max_depth = settings.get("max_depth", .086 if female else .092)
    for j in range(rings + 1):
        t = max(.006, j/rings)
        samples = []
        for i in range(steps):
            theta = tau * i/steps
            front = cos(theta)
            back = smoothstep(.1, .95, 1 - front)
            curl = sin(theta * bands + t*4 + .8 + sweep*t*3)
            edge = 1.46 - .60 * front + .09 * sin(3 * theta)
            edge += settings.get("hairline", 0) + settings.get("front_height", 0) * max(0, front)
            angle = max(.47, edge) * t
            azimuth = theta + sweep * t * .38 * max(0, front)
            vec = Vector((sin(azimuth)*sin(angle), -cos(azimuth)*sin(angle), cos(angle)))
            _, _, _, depth = tree.ray_cast(center, vec, .22)
            depth = depth if depth is not None else .081
            if is_new_cap:
                # Long lateral rays can hit an ear instead of the scalp.
                limit = smoothstep(.58, .89, abs(sin(theta))) * smoothstep(.99, 1.28, angle)
                depth += (min(depth, max_depth) - depth) * limit
            samples.append((theta, vec, depth, curl, back))
        for i, (theta, vec, depth, curl, back) in enumerate(samples):
            if is_new_cap:
                depth = sum(samples[(i + offset) % steps][2] * weight
                            for offset, weight in zip(range(-2, 3), (1, 2, 3, 2, 1))) / 9
            wave = (standard + curl_depth * curl + ridge * sin(18 * theta - 9 * t)) * (sin(pi * t * .84) ** .55)
            point = center + vec * (depth + standard + wave)
            fall = smoothstep(.61, 1, t) * back
            point.z -= fall * (drop + min(.013, drop*.5) * sin(9 * theta))
            point.y += .013 * fall
            point.x *= 1 + side_flare * fall
            verts.append(point)
            if j:
                a = (j-1)*steps+i
                b = (j-1)*steps+(i+1)%steps
                faces.append((a, b, b+steps, a+steps))
    faces.append(tuple(range(steps - 1, -1, -1)))
    for side, length in [(-1, 1), (1, .82)]:
        for i in range(settings.get("locks", 4)):
            spread = i * .006
            flow_lock(verts, faces, [
                (side*(.008+spread), -.036+spread, 1.016+i*.0009, .002),
                (side*(.034+spread), -.050+spread, 1.024-i*.003, .016),
                (side*(.067+spread), -.053+spread, 1.002-i*.003, .014),
                (side*(.079+spread), -.043+spread, .962-i*.004, .013),
                (side*(.074+spread), -.031+spread, .924 - length*(.020 if female else .004)-i*.004, .001),
            ])
    for tuft in settings.get("tufts", ()):
        flow_lock(verts, faces, tuft)
    return make_mesh(f"Hair{style}", verts, faces, mat, 2.5)

def make_rig(c, transform):
    armature = bpy.data.armatures.new("Skeleton")
    rig = bpy.data.objects.new("Character", armature)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    def joint(name, a, b, parent=None, side=1):
        bone = armature.edit_bones.new(name)
        bone.head = transform((a[0]*side, *a[1:]))
        bone.tail = transform((b[0]*side, *b[1:]))
        if parent:
            bone.parent = armature.edit_bones[parent]
    hip, chest, neck = (0,.022,.465), (0,.017,.59), (0,.013,c["neck"])
    joint("hips", hip, chest)
    joint("spine", chest, neck, "hips")
    joint("head", neck, (0,c["head_y"],.945), "spine")
    for label, side in (("L", 1), ("R", -1)):
        for name, start, end, parent in (
            ("upper_arm", "shoulder", "elbow", "spine"),
            ("forearm", "elbow", "wrist", f"upper_arm.{label}"),
            ("hand", "wrist", "hand", f"forearm.{label}"),
            ("thigh", "hip", "knee", "hips"),
            ("shin", "knee", "ankle", f"thigh.{label}"),
            ("foot", "ankle", "toe", f"shin.{label}"),
        ):
            joint(f"{name}.{label}", c[start], c[end], parent, side)
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig

def bind(obj, rig, c):
    obj.parent = rig
    mod = obj.modifiers.new("Deform", "ARMATURE")
    mod.object = rig
    mod.use_deform_preserve_volume = True
    groups = {bone.name: obj.vertex_groups.new(name=bone.name) for bone in rig.data.bones}
    shoulder = Vector(c["shoulder"])
    elbow_center = Vector(c["elbow"])
    wrist = Vector(c["wrist"])
    forearm_axis = (wrist - elbow_center).normalized()
    for vertex in obj.data.vertices:
        x, y, z = vertex.co
        point = Vector((abs(x), y, z))
        side = "L" if x > 0 else "R"
        if obj.name in ("Belt", "Brass buckle", "Tunic hem", "Hem stitches"):
            weights = {"hips": 1}
        elif obj.name == "Body" and z < c["wrist"][2] - .018:
            # The visible body below the wrist is skin from the hands only.
            weights = {f"hand.{side}": 1}
        else:
            arm_line = c["arm_line"] + c["arm_slope"] * max(0, .657 - z)
            arm = smoothstep(arm_line-.013, arm_line+.016, abs(x))
            arm *= smoothstep(.265, .300, z) * (1-smoothstep(.704, .748, z))
            if obj.name == "Body" and z < c["neck"] - .02:
                arm = 1
            elif obj.name == "Shirt":
                shoulder_line = c["arm_line"] + c["arm_slope"] * max(0, .665 - z)
                chest_front = smoothstep(.008, .078, -y) * smoothstep(.59, .66, z)
                shoulder_line += .027 * chest_front
                arm = smoothstep(shoulder_line - .015, shoulder_line + .037, abs(x))
                arm *= 1 - smoothstep(shoulder.z + .006, shoulder.z + .063, z)
                arm_axis = (elbow_center - shoulder).normalized()
                along = (point - shoulder).dot(arm_axis)
                radius = (point - shoulder - arm_axis * along).length
                sleeve = smoothstep(.021, .049, along) * (1 - smoothstep(.048, .067, radius))
                sleeve *= smoothstep(shoulder.x - .010, shoulder.x + .032, abs(x))
                arm = max(arm, sleeve)
                # Cloth over the ribs follows the torso even with the elbow raised.
                side_guard = smoothstep(shoulder.x - .010, shoulder.x + .023, abs(x))
                underarm = 1 - smoothstep(shoulder.z - .045, shoulder.z - .005, z)
                arm *= 1 - underarm * (1 - side_guard)
            elif obj.name in ("Tunic stitches", "Trousers") or obj.name.startswith("Boot"):
                arm = 0
            elbow_offset = (point - elbow_center).dot(forearm_axis)
            elbow = smoothstep(-.043, .036, elbow_offset)
            if obj.name == "Shirt":
                elbow *= .12
            hand = smoothstep(-.021, .023, (point - wrist).dot(forearm_axis))
            leg = (1-smoothstep(.405, .502, z)) * (1-arm)
            if obj.name != "Trousers" and not obj.name.startswith("Boot"):
                leg = 0
            knee = 1-smoothstep(c["knee"][2]-.037, c["knee"][2]+.037, z)
            foot = 1-smoothstep(c["ankle"][2]-.029, c["ankle"][2]+.035, z)
            torso = 1-arm-leg
            head = smoothstep(c["neck"]-.012, c["neck"]+.025, z)
            spine = smoothstep(c["belt"]-.034, c["belt"]+.09, z)
            weights = {
                f"upper_arm.{side}": arm*(1-elbow), f"forearm.{side}": arm*elbow*(1-hand),
                f"hand.{side}": arm*elbow*hand, f"thigh.{side}": leg*(1-knee),
                f"shin.{side}": leg*knee*(1-foot), f"foot.{side}": leg*knee*foot,
                "hips": torso*(1-head)*(1-spine), "spine": torso*(1-head)*spine, "head": torso*head,
            }
        strongest = sorted(weights.items(), key=lambda item: -item[1])[:4]
        total = sum(w for _, w in strongest)
        for name, amount in strongest:
            if amount > 0.0001:
                groups[name].add([vertex.index], amount / total, "REPLACE")


def add_hand_grip(body, rig, profile, side):
    grip = body.shape_key_add(name=f"Grip{side}", from_mix=False)
    grip.value = 0
    rest = rig.data.bones[f"hand.{side}"].matrix_local
    to_hand = rest.inverted()
    female = profile == "female"
    mirror = 1 if side == "R" else -1
    hand_group = body.vertex_groups[f"hand.{side}"].index
    for vertex, target in zip(body.data.vertices, grip.data):
        if vertex.co.x * mirror >= 0 or vertex.co.z > (.47 if female else .53):
            continue
        if not any(group.group == hand_group and group.weight > .5 for group in vertex.groups):
            continue
        x, y, z = to_hand @ vertex.co
        across = x * mirror
        knuckles = (.037 if female else .055) - (.26 if female else .16) * max(across, 0)
        radius = .015 if female else .020
        travel = max(0, y - knuckles)
        # Bring the fingertips around the handle toward the thumb without over-bending the knuckles.
        angle = min(3.15, travel / (radius * .81))
        finger = smoothstep(-.039, -.020, across)
        palm_depth = (.002 if female else .008) - .22 * across
        arc = max(.007, radius - (z - palm_depth))
        thumb = (1 - finger) * smoothstep(.008, .047, y)
        tip = max(0, travel - angle * radius * .81) * .30
        curl_y = (arc * sin(angle) + tip * cos(angle) - travel) * finger
        curl_z = (arc * (1 - cos(angle)) + tip * sin(angle)) * finger
        target.co = rest @ Vector((x + mirror * .022 * thumb, y + curl_y, z + curl_z + .018 * thumb))


def action(rig, label, duration):
    frames = round(30 * duration)
    ad = rig.animation_data_create()
    act = bpy.data.actions.new(label)
    ad.action = act
    bones = rig.pose.bones
    def rotate(name, x=0, y=0, z=0):
        basis = rig.data.bones[name].matrix_local.to_quaternion()
        pose = bones[name]
        pose.rotation_mode = "QUATERNION"
        pose.rotation_quaternion = basis.inverted() @ Quaternion((0,0,1), z) @ Quaternion((0,1,0), y) @ Quaternion((1,0,0), x) @ basis
    for frame in list(range(1, frames+1, 3)) + [frames+1]:
        t = (frame - 1) / frames
        cycle = t * tau
        walk = label == "Walk"
        wave = smoothstep(.02,.24,t) * (1-smoothstep(.69,.97,t)) if label == "Wave" else 0
        hips_basis = rig.data.bones["hips"].matrix_local.to_quaternion()
        bones["hips"].location = hips_basis.inverted() @ Vector((.005*sin(cycle),0,.004*sin(2*cycle) if walk else .003*sin(cycle)))
        rotate("hips", z=(.047 if walk else .017)*sin(cycle))
        rotate("spine", x=.022*sin(cycle), z=-.06*sin(cycle) if walk else -.022*sin(cycle))
        rotate("head", y=.032*sin(cycle+.6), z=.045*sin(cycle-.6)+.07*wave)
        for side, sign in (("L",1),("R",-1)):
            stride = sin(cycle) * sign
            upper = .20 - wave*.95 if side=="L" else .20
            rotate(f"upper_arm.{side}", x=(-.36*stride if walk else .035*sin(cycle))* (1-wave), y=sign*upper)
            rotate(f"forearm.{side}", x=-.07-.16*max(0,stride) if walk else -.085-(.18*wave if side=="L" else 0),
                   y=-sign*.025-(.99*wave if side=="L" else 0))
            rotate(f"hand.{side}", y=sign*.07+(wave*.19*sin(t*8*tau) if side=="L" else 0))
            toward_body = 1 - wave if side == "L" else 1
            bones[f"forearm.{side}"].rotation_quaternion @= Quaternion((0, 1, 0), sign * .47 * toward_body)
            bones[f"hand.{side}"].rotation_quaternion @= Quaternion((0, 1, 0), sign * .96 * toward_body)
            back = max(0, -stride)
            rotate(f"thigh.{side}", x=.30*stride if walk else sign*.014*sin(cycle))
            rotate(f"shin.{side}", x=.41*back if walk else .02)
            rotate(f"foot.{side}", x=-.20*stride-.28*back if walk else -.016)
        for bone in bones:
            bone.keyframe_insert("rotation_quaternion", frame=frame, group=bone.name)
        bones["hips"].keyframe_insert("location", frame=frame, group="hips")
    slot = ad.action_slot
    ad.action = None
    track = ad.nla_tracks.new()
    track.name = label
    strip = track.strips.new(label, 1, act)
    strip.action_slot = slot
    track.mute = True

def simplify_for_web(obj, ratio):
    simplify = obj.modifiers.new("Web silhouette", "DECIMATE")
    simplify.ratio = ratio
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=simplify.name)


def build(output, profile, chest_volume=0, name=None, strength=0, light=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    c = PROFILES[profile]
    coords, faces = load_sculpt(profile)
    transform = body_shape(profile, strength, chest_volume)
    mesh = core_mesh(coords, faces)
    mesh.verts.index_update()
    tree = BVHTree.FromPolygons([v.co for v in mesh.verts], [[v.index for v in f.verts] for f in mesh.faces])
    mats = {
        "body": surface("Warm skin", (.53,.26,.145), "grain", .72, light=light),
        "shirt": surface("Blue-green woven linen", (.040,.116,.101), "linen", light=light),
        "trim": surface("Olive bound edges", (.104,.178,.128), "linen", light=light),
        "thread": surface("Ochre thread", (.55,.29,.092), None, light=light),
        "trousers": surface("Earth brown woven trousers", (.132,.077,.039), "linen", light=light),
        "boots": surface("Boot leather", (.073,.034,.018), "grain", .73, light=light),
        "belt": surface("Belt leather", (.083,.040,.019), "grain", .67, light=light),
        "leather_edge": surface("Leather cuff", (.146,.072,.033), "grain", light=light),
        "sole": surface("Dark soles", (.060,.032,.018), "grain", light=light),
        "brass": surface("Antique brass", (.59,.31,.081), None, .47, light=light),
    }
    mats["brass"].node_tree.nodes.get("Principled BSDF").inputs["Metallic"].default_value = .6
    objects = fit_surfaces(mesh, c, mats)
    paint_face(objects[0], profile, light)
    objects.extend((assembled_shirt(profile, c, mats), belt_for(profile, c, mats)))
    objects.extend(boots_for(profile, c, mats))
    objects += trim_front(profile, c, tree, mats)
    objects += tunic_skirt(profile, c, mats)
    mesh.free()
    rig = make_rig(c, transform)
    for obj in objects:
        if light and len(obj.data.polygons) > 2000:
            simplify_for_web(obj, .55)
        bind(obj, rig, c)
        positions = [vertex.co.copy() for vertex in obj.data.vertices] if obj.name == "Body" else []
        neutral = [point + facial_offset(point, profile, "Neutral") if point.z > .78 else point
                   for point in positions]
        for vertex in obj.data.vertices:
            vertex.co = transform(neutral[vertex.index] if neutral else vertex.co)
        if positions:
            obj.shape_key_add(name="Basis")
            for face_id in range(1, 10):
                shape = obj.shape_key_add(name=f"Face{face_id}")
                for vertex, position, rest in zip(shape.data, positions, neutral):
                    vertex.co = transform(rest + VARIANTS[profile].transform_face(position, face_id) - position)
            if not light:
                for expression in ("Smile", "Frown", "BrowRaise", "JawOpen"):
                    shape = obj.shape_key_add(name=expression, from_mix=False)
                    for vertex, position, rest in zip(shape.data, positions, neutral):
                        if position.z > .78:
                            vertex.co = transform(rest + facial_offset(position, profile, expression))
                for side in ("R", "L"):
                    add_hand_grip(obj, rig, profile, side)
        obj.data.update()
    scene = bpy.context.scene
    scene.render.fps = 30
    for label, duration in [("Idle", 3.2), ("Walk", 1.15), ("Wave", 2.6)]:
        action(rig, label, duration)
    for track in rig.animation_data.nla_tracks:
        track.mute = False
    scene.frame_start = 1
    scene.frame_end = 97
    scene.frame_set(1)
    model_name = name or profile
    bpy.ops.export_scene.gltf(filepath=str(output / f"{model_name}.glb"),
                             export_format="GLB", export_animation_mode="NLA_TRACKS",
                             export_animations=True, export_force_sampling=True, export_morph=True)
    print("Built", profile, [(obj.name, len(obj.data.polygons)) for obj in objects], flush=True)

def build_hair(output, profile, light=False):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    c = PROFILES[profile]
    coords, faces = load_sculpt(profile)
    mesh = core_mesh(coords, faces)
    mesh.verts.index_update()
    tree = BVHTree.FromPolygons([v.co for v in mesh.verts], [[v.index for v in f.verts] for f in mesh.faces])
    material = surface("Chestnut hair", (.168,.064,.024), "hair", .66, light=light)
    transform = body_shape(profile, 0, 0)
    for style in VARIANTS[profile].HAIRSTYLES:
        if VARIANTS[profile].hair_parameters(style)["kind"] == "bald":
            continue
        hair = hair_for(profile, c, tree, material, style)
        for vertex in hair.data.vertices:
            vertex.co = transform(vertex.co)
        if light:
            simplify_for_web(hair, .55)
        hair.data.update()
    mesh.free()
    bpy.ops.export_scene.gltf(filepath=str(output / f"{profile}-hair.glb"),
                             export_format="GLB", export_animations=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--hair-only", action="store_true")
    parser.add_argument("--light", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.output.mkdir(parents=True, exist_ok=True)
    if not args.hair_only:
        build(args.output, "male", light=args.light)
        build(args.output, "male", name="male-fuller", strength=1, light=args.light)
        build(args.output, "male", name="male-slim", strength=-1, light=args.light)
        build(args.output, "female", .011, "female", light=args.light)
        build(args.output, "female", .041, "female-fuller", .97, light=args.light)
        build(args.output, "female", 0, "female-slim", -.94, light=args.light)
    catalog = {}
    for profile, variants in VARIANTS.items():
        if set(variants.FACES) != set(range(10)) or set(variants.HAIRSTYLES) != set(range(10)):
            raise ValueError(f"Incomplete {profile} face or hair catalogue")
        build_hair(args.output, profile, args.light)
        catalog[profile] = {
            "faces": [variants.FACES[i] for i in range(10)],
            "hair": [variants.HAIRSTYLES[i] for i in range(10)],
        }
    (args.output.parent / "appearance_catalog.json").write_text(
        json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
