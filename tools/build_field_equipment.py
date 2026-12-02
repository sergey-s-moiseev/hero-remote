"""Build grip-centred field equipment in Blender with packed, UV-painted surfaces.

Run: blender -b --python-exit-code 1 --python tools/build_field_equipment.py
The grip is at the origin. Blender -Y becomes the outward Godot +Z face.
"""
from math import cos, pi, sin, sqrt, tau
from pathlib import Path
from random import Random
import sys

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_household_gear import bar, box, turn


OUTPUT = Path(__file__).resolve().parents[1] / "godot/assets/gear"
SIZE = 256
Y, X = np.mgrid[:SIZE, :SIZE] / (SIZE - 1)


def scratch_mask(seed, count, spread):
    rng = Random(seed)
    result = np.zeros_like(X)
    for _ in range(count):
        center_x, center_y = rng.random(), rng.random()
        angle = rng.uniform(-pi, pi)
        x, y = X - center_x, Y - center_y
        along = x * cos(angle) + y * sin(angle)
        across = -x * sin(angle) + y * cos(angle)
        distance = rng.uniform(*spread)
        scratch = np.maximum(0, 1 - np.abs(along) / distance)
        scratch *= np.exp(-((across - .024 * along * np.abs(along)) / rng.uniform(.002, .005)) ** 2)
        result += scratch * rng.uniform(.26, .88)
    return np.clip(result, 0, 1)


def texture_material(name, color, finish, *, stripe=None, crest=False):
    broad = np.sin(13 * X + 7 * Y) * np.cos(17 * Y - 5 * X)
    grain = np.cos(100 * X + 4 * np.sin(9 * Y) + 2 * np.cos(20 * X))
    swirls = np.sin(33 * X - 58 * Y + 2 * np.cos(16 * X) + 2 * np.cos(12 * Y))
    grain_detail = np.sin(535 * X + 17 * np.sin(11 * Y))
    scratches = scratch_mask(139, 61, (.008, .051))
    random = np.random.default_rng(91)
    dither = random.uniform(-.055, .055, X.shape)
    shade = .96 + .14 * broad + .055 * swirls + dither
    color = np.array(color)
    rgb = shade[:, :, None] * color

    if finish in ("wood", "paint"):
        plank_x = X * 7 + .013 * np.sin(19 * Y)
        seam = np.exp(-((np.abs(plank_x - np.rint(plank_x))) / .027) ** 2)
        grain = .11 * grain + .08 * grain_detail + .053 * np.cos(410 * X + 3 * np.sin(8 * Y))
        rgb *= (1 + grain - .45 * seam)[:, :, None]
        if stripe:
            axis = X + .36 * Y if crest else X
            region = np.abs(axis - (.68 if crest else .50)) < (.134 if crest else .250)
            if crest:
                # Three rising leaves on a stem, kept broad enough to read from the game camera.
                offset = X - .5
                blade = (np.abs(offset) < .011) & (Y > .32) & (Y < .72)
                for height in (.42, .51, .60):
                    leaf_x = np.abs(offset) - .045
                    leaf_y = Y - height - .65 * np.abs(offset)
                    blade |= ((leaf_x / .050) ** 2 + (leaf_y / .023) ** 2 < 1)
                region = blade
            damaged = (scratches > .28) | ((broad + swirls * .41 > .80) & (grain_detail > .22))
            rgb[region & ~damaged] = (shade[:, :, None] * np.array(stripe))[region & ~damaged]
        rgb *= (1 - .40 * scratches)[:, :, None]
    elif finish == "metal":
        pits = np.maximum(0, np.sin(139 * X + 2 * np.sin(63 * Y)) * np.cos(163 * Y + 3 * np.sin(49 * X))) ** 3
        rgb *= (1 - .32 * pits + .09 * grain_detail)[:, :, None]
        rgb += scratches[:, :, None] * np.array((.19, .19, .17))
        oxide = np.maximum(0, broad + .45 * swirls - .27) * (.4 + .6 * pits)
        rgb += oxide[:, :, None] * np.array((.08, -.020, -.038))
    elif finish == "cloth":
        longitudinal = np.cos(173 * X + .38 * np.sin(47 * Y))
        transverse = np.cos(179 * Y + .40 * np.sin(38 * X))
        weave = .13 * longitudinal * transverse + .062 * (longitudinal + transverse)
        rgb *= (1 + weave + .13 * scratches)[:, :, None]
    else:
        fold = .12 * np.sin(122 * Y + 4 * np.cos(33 * X)) + .10 * grain_detail
        rgb *= (1 + fold + .28 * scratches)[:, :, None]

    # Image values are authored in a display-referred palette; glTF handles transfer.
    pixels = np.ones((SIZE, SIZE, 4), dtype=np.float32)
    pixels[:, :, :3] = np.clip(rgb, 0, 1)
    image = bpy.data.images.new(name + " patina", width=SIZE, height=SIZE, alpha=False)
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    material = bpy.data.materials.new(name)
    material.diffuse_color = (*color, 1)
    material.use_nodes = True
    tree = material.node_tree
    bsdf = tree.nodes["Principled BSDF"]
    bsdf.inputs["Metallic"].default_value = .25 if finish == "metal" else 0
    bsdf.inputs["Roughness"].default_value = .59 if finish == "metal" else .88 if finish == "cloth" else .81
    paint = tree.nodes.new("ShaderNodeTexImage")
    paint.image = image
    tree.links.new(paint.outputs["Color"], bsdf.inputs["Base Color"])
    return material


def make_piece(name, rings, paint, uv_scales):
    count = len(rings[0])
    faces = [(index, index + 1 if index + 1 < count else 0,
              count + (index + 1) % count, count + index)
             for index in range(count)]
    faces = [tuple(i + band * count for i in face) for band in range(len(rings) - 1) for face in faces]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([point for ring in rings for point in ring], [], faces)
    mesh.update()
    material_slots = [paint] if isinstance(paint, bpy.types.Material) else paint
    for material in material_slots:
        mesh.materials.append(material)
    uv = mesh.uv_layers.new()
    for polygon in mesh.polygons:
        polygon.use_smooth = True
        polygon.material_index = (polygon.index // count) % len(material_slots)
        for index in polygon.loop_indices:
            x, _, z = mesh.vertices[mesh.loops[index].vertex_index].co
            uv.data[index].uv = (.5 + x / uv_scales[0], .5 + z / uv_scales[1])
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def shield_outline(shape):
    # Rays through the sculpted outline keep radial rings and UVs coherent across the rim.
    if shape in ("pot_lid", "round_shield", "bone_shield"):
        radius = {"pot_lid": .235, "round_shield": .255, "bone_shield": .258}[shape]
        return radius * 2, radius * 2, [
            (radius * cos(t) * (1 + .012 * sin(5 * t)), radius * sin(t))
            for t in (i * tau / 64 for i in range(64))
        ]
    guide = {
        "kite_shield": [(0, -.287), (.10, -.196), (.172, -.066), (.202, .087),
                        (.207, .227), (.155, .278), (0, .298)],
        "tower_shield": [(0, -.350), (.158, -.332), (.212, -.262), (.222, .209),
                         (.180, .291), (.109, .331), (0, .352)],
    }[shape]
    corners = guide + [(-x, z) for x, z in reversed(guide[1:-1])]
    points = [
        (x0 * (1 - t) + x1 * t, z0 * (1 - t) + z1 * t)
        for (x0, z0), (x1, z1) in zip(corners, corners[1:] + corners[:1])
        for t in (0, .12, .50, .88)
    ]
    return max(x for x, _ in points) * 2, max(z for _, z in points) * 2, points


def shield_ring(outline, radius, depth):
    return [(x * radius, -depth, z * radius) for x, z in outline]


def build_shield(shape, paint):
    width, height, outline = shield_outline(shape)
    lid = shape == "pot_lid"
    curved = .044 if lid else .032
    panel = {
        "pot_lid": paint["lid"], "round_shield": paint["oak"],
        "bone_shield": paint["walnut"], "kite_shield": paint["livery"],
        "tower_shield": paint["banner"],
    }[shape]
    rim = paint["bronze"] if shape in ("pot_lid", "bone_shield") else paint["iron"]
    rings = [
        shield_ring(outline, .001, .033),
        shield_ring(outline, .53, .023),
        shield_ring(outline, .94, .013),
        shield_ring(outline, .975, .019),
        shield_ring(outline, 1, .028),
        shield_ring(outline, 1, .045),
        shield_ring(outline, .974, .054),
        shield_ring(outline, .904, .052),
        shield_ring(outline, .872, .048),
        shield_ring(outline, .58, .047 + curved * .65),
        shield_ring(outline, .001, .047 + curved),
    ]
    make_piece("Beaten shield plate", rings, [
        panel, panel, rim, rim, rim, rim, rim, rim, panel, panel,
    ], (width, height))

    if not lid:
        for z in (-height * .21, height * .19):
            box("Back rail", (0, -.009, z), (.66 * width, .025, .049), paint["walnut"], .006)
        for row in range(0, len(outline), 4):
            x, z = outline[row]
            bar("Rim rivet", (x * .934, -.050, z * .934),
                (x * .934, -.063, z * .934), .009, .005, paint["bronze"], sides=8)

    y = -(.047 + curved)
    if shape in ("pot_lid", "round_shield", "bone_shield"):
        radius = .052 if lid else .084
        center = turn("Hammered umbo", (0, y, 0), [
            (-.010, .001), (-.010, radius), (.003, radius), (.017, radius * .76),
            (.044, radius * .51), (.05, radius * .22), (.053, .001),
        ], rim, True, sides=32)
        set_turn_uv(center, radius * 2, .068)
        for t in (i * tau / 6 for i in range(6)):
            x, z = radius * .86 * cos(t), radius * .86 * sin(t)
            bar("Umbo pin", (x, y, z), (x, y - .018, z), .007, .004, paint["iron" if lid else "bronze"], sides=8)
    if shape == "bone_shield":
        for side in (-1, 1):
            for row in range(3):
                point = (side * (.084 + row * .029), -.087, .138 - row * .116)
                tip = (side * (.166 + row * .019), -.071, .168 - row * .120)
                bar("Boar ivory inlay", point, tip, .019, .007, paint["ivory"], sides=10)
    if shape == "tower_shield":
        for x in (-.076, .076):
            box("Ridge", (x, -.086, .004), (.031, .552, .034), rim, .009)


def set_turn_uv(obj, width, height):
    uv = obj.data.uv_layers.new()
    for index, loop in enumerate(obj.data.loops):
        x, y, z = obj.data.vertices[loop.vertex_index].co
        u = .5 + x / width
        v = .5 + y / width + z / height * .08
        uv.data[index].uv = (u, v)


def pin_profile(radius):
    return [(-.105, .001), (-.104, .030), (-.092, .036), (-.071, .031), (.010, .026),
            (.048, .031), (.053, radius * .68), (.064, radius * .91), (.088, radius),
            (.176, radius * .98), (.314, radius * .97), (.443, radius),
            (.465, radius * .89), (.483, radius * .67), (.487, .029), (.527, .027),
            (.566, .034), (.577, .028), (.581, .001)]


def set_lathe_uv(obj, bottom, top):
    from math import atan2
    uv = obj.data.uv_layers.new()
    for face in obj.data.polygons:
        angles = [atan2(obj.data.vertices[obj.data.loops[index].vertex_index].co.y,
                        obj.data.vertices[obj.data.loops[index].vertex_index].co.x) / tau + .5
                  for index in face.loop_indices]
        for index, angle in zip(face.loop_indices, angles):
            z = obj.data.vertices[obj.data.loops[index].vertex_index].co.z
            u = (angle + (1 if min(angles) < .1 and max(angles) > .9 and angle < .1 else 0))
            uv.data[index].uv = ((z - bottom) / (top - bottom), u)


def build_pin(shape, paint):
    ironbound = shape == "ironbound_rolling_pin"
    fine = shape == "fine_rolling_pin"
    radius = .064 if ironbound else .058
    spindle = turn("Turned oak spindle", (0, 0, 0), pin_profile(radius),
                   paint["walnut" if ironbound else "pin"], sides=32)
    set_lathe_uv(spindle, -.11, .59)
    for z in ((.091, .268, .447) if ironbound else (.083, .453) if fine else (.064, .473)):
        half = .018 if ironbound else .006 if fine else .003
        edge_profile = [(z - half, radius * .95), (z - half * .7, radius * 1.04),
                        (z + half * .7, radius * 1.03), (z + half, radius * .95)]
        binding = turn("Spindle hoops", (0, 0, 0), edge_profile,
                       paint["iron" if ironbound else "bronze" if fine else "walnut"], sides=24)
        set_lathe_uv(binding, z - half, z + half)
        if ironbound:
            for angle in (i * tau / 5 for i in range(5)):
                start = (radius * cos(angle), radius * sin(angle), z)
                end = (start[0] * 1.18, start[1] * 1.18, z)
                bar("Hoop rivet", start, end, .007, .005, paint["bronze"], sides=8)
    for z in (-.070, -.047, -.024, -.001, .022):
        grip = turn("Incised grip rings", (0, 0, 0), [(z - .002, .028), (z, .032), (z + .003, .028)],
                    paint["leather" if ironbound else "walnut"], sides=20)
        set_lathe_uv(grip, z - .003, z + .004)


def build_blade(shape, paint):
    dagger = shape == "dagger"
    length = .34 if dagger else .73
    width = .052 if dagger else .059
    pommel = -.137 if dagger else -.183
    guard_height = .089 if dagger else .117
    blade = [
        (.0, .54), (.042, 1.0), (.18, .94), (.56, .82), (.80, .67),
        (.93, .40), (1, .007),
    ]
    blade_rings = []
    for t, spread in blade:
        x = width * spread
        y = .022 * sqrt(spread)
        z = guard_height + length * t
        blade_rings.append([(x * kx, y * ky, z) for kx, ky in
                            ((1, 0), (.65, 1), (-.65, 1), (-1, 0), (-.65, -1), (.65, -1))])
    make_piece("Forged blade with bevel", blade_rings, paint["blade"], (width * 2, length * 1.8))
    for side in (-1, 1):
        bar("Curved bronze guard", (0, 0, guard_height),
            (side * width * 1.85, 0, guard_height - .024), .030, .018, paint["bronze"])
        bar("Quillon terminal", (side * width * 1.80, 0, guard_height - .020),
            (side * width * 1.98, 0, guard_height - .036), .021, .013, paint["bronze"])
    bar("Wrapped hilt", (0, 0, pommel + .019), (0, 0, guard_height), .028, .031, paint["leather"])
    for row in range(7):
        center = pommel + .034 + row * (guard_height - pommel - .05) / 7
        ring = turn("Grip stitching", (0, 0, 0), [(center - .003, .030),
                    (center - .001, .033), (center + .003, .032)], paint["walnut"], sides=14)
        set_lathe_uv(ring, center - .003, center + .003)
    bar("Bronze pommel", (0, 0, pommel - .013), (0, 0, pommel + .029), .024, .039, paint["bronze"])
    bar("Pommel cap", (0, 0, pommel - .027), (0, 0, pommel - .008), .013, .027, paint["iron"])


def build_axe(_shape, paint):
    shaft = turn("Carved ash helve", (0, 0, 0), [
        (-.19, .005), (-.183, .029), (-.146, .030), (-.093, .025), (.0, .023),
        (.16, .024), (.35, .026), (.54, .028), (.70, .022), (.741, .019), (.745, .002),
    ], paint["pin"], sides=20)
    set_lathe_uv(shaft, -.19, .75)
    for vertex in shaft.data.vertices:
        z = vertex.co.z
        vertex.co.x += .027 * (abs(z) ** 2 if z > 0 else 9 * z ** 2)
        vertex.co.y *= .78
    for row in range(10):
        z = -.132 + row * .026
        wrap = turn("Wrapped leather helve", (0, 0, 0), [
            (z - .010, .025), (z - .008, .031), (z + .008, .031), (z + .011, .026),
        ], paint["leather"] if row % 3 else paint["walnut"], sides=16)
        set_lathe_uv(wrap, z - .012, z + .012)
    bar("Head collar", (.012, 0, .537), (.013, 0, .728), .038, .035, paint["iron"], sides=12)
    # The long crescent stays on local -X, the same side as the fitted axe.
    outline = [(-.040, .553), (-.082, .510), (-.142, .490), (-.181, .457),
               (-.195, .507), (-.192, .568), (-.179, .624), (-.179, .652),
               (-.150, .715), (-.108, .766), (-.077, .733), (-.047, .701),
               (.036, .711), (.078, .724), (.118, .690), (.128, .668),
               (.095, .628), (.044, .610), (.036, .561)]
    center_z = .625
    # Walk outward across the reverse face and inward along the visible bevel.
    outline.reverse()
    rings = [[(x * scale, -depth, center_z + (z - center_z) * scale) for x, z in outline]
             for scale, depth in ((.001, -.033), (.78, -.032), (1, -.009),
                                  (1, .009), (.81, .033), (.001, .035))]
    make_piece("Notched crescent edge", rings,
               [paint["iron"], paint["blade"], paint["blade"], paint["blade"], paint["iron"]], (.46, 1.46))
    for direction in (-1, 1):
        for x, z in ((-.12, .626), (-.10, .664), (-.074, .641)):
            bar("Bronze maker's mark", (x, .031 * direction, z),
                (x, .039 * direction, z), .011, .007, paint["bronze"], sides=8)


def merge_meshes(name):
    bpy.ops.object.select_all(action="SELECT")
    bpy.context.view_layer.objects.active = bpy.context.selected_objects[0]
    bpy.ops.object.convert(target="MESH")
    bpy.ops.object.join()
    bpy.context.object.name = name


def paints():
    return {
        "lid": texture_material("Iron lid", (.39, .45, .45), "metal"),
        "iron": texture_material("Fire-blackened steel", (.22, .26, .27), "metal"),
        "blade": texture_material("Blade steel", (.56, .61, .63), "metal"),
        "bronze": texture_material("Scraped old bronze", (.50, .32, .15), "metal"),
        "oak": texture_material("Oak with ochre work", (.44, .30, .17), "wood", stripe=(.51, .37, .18), crest=True),
        "pin": texture_material("Kitchen oak", (.54, .34, .16), "wood"),
        "walnut": texture_material("Black walnut", (.33, .22, .14), "wood"),
        "ivory": texture_material("Worked ivory", (.71, .64, .49), "leather"),
        "livery": texture_material("Blue levy paint", (.24, .35, .41), "paint", stripe=(.58, .45, .26)),
        "banner": texture_material("Maroon company paint", (.39, .24, .19), "paint", stripe=(.73, .54, .23), crest=True),
        "leather": texture_material("Leather wrapping", (.30, .18, .105), "leather"),
    }


def main():
    for builder, shapes in (
        (build_shield, ("pot_lid", "round_shield", "bone_shield", "kite_shield", "tower_shield")),
        (build_pin, ("rolling_pin", "fine_rolling_pin", "ironbound_rolling_pin")),
        (build_blade, ("sword", "dagger")),
        (build_axe, ("axe",)),
    ):
        for shape in shapes:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            builder(shape, paints())
            merge_meshes(shape)
            bpy.ops.export_scene.gltf(filepath=str(OUTPUT / f"{shape}.glb"), export_format="GLB",
                export_apply=True, export_animations=False, export_image_format="JPEG", export_jpeg_quality=87)


if __name__ == "__main__":
    main()
