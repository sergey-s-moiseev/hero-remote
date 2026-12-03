"""Build the hero's fitted fantasy hats and helmets with embedded Blender textures."""

from array import array
from math import asin, cos, pi, sin, sqrt, tau
from pathlib import Path
from random import Random
import sys

import bpy
from mathutils import Vector


OUTPUT = Path(__file__).resolve().parents[1] / "godot/assets/gear"
SIDES = 36
# Profiles share the rim plane. Each recipe selects its own cut and details.
MODELS = {
    "vessel_helm": "saucepan", "bowl_helm": "guard", "soft_hood": "hood",
    "tall_hood": "tall", "brim_hat": "hat", "crown_helm": "crown",
    "colpak_hood": "tall", "platok_hood": "scarf", "podshlemn_hood": "liner",
    "shlypa_hood": "hat", "kolpak_zh_hood": "droop", "chepec_hood": "bonnet",
    "kapyushon_hood": "hood", "tubeteika_hood": "embroidered",
    "kaska_cap": "work", "treuh_cap": "fur", "vedro_cap": "bucket",
    "taz_cap": "basin", "povazka_cap": "band", "beret_cap": "beret",
    "kartuz_cap": "visor", "kastryulya_helm": "saucepan", "gorshok_helm": "chamber",
    "durchlag_helm": "colander", "shlem_helm": "guard", "korona_helm": "crown",
    "kashtan_helm": "planter", "lyuka_helm": "cast", "parade_helm_helm": "parade",
    "voronka_hood_hood": "funnel", "med_hood_hood": "medical",
    "kepka_cap": "cloth_visor", "mask_cap_cap": "mask",
}
METAL = {"work", "basin", "bucket", "saucepan", "colander", "guard", "cast", "parade", "crown", "funnel"}
POTTERY = {"chamber", "planter"}


def texture(kind):
    name = f"Headwear {kind}"
    if image := bpy.data.images.get(name):
        return image
    size = 192
    rng = Random(1474)
    pixels = array("f")
    marks = [(rng.uniform(.06, .94), rng.uniform(.10, .92), rng.uniform(.018, .10))
             for _ in range(42)]
    for j in range(size):
        v = j / (size - 1)
        near_row = [(u, y, length) for u, y, length in marks if abs(v - y) < .11]
        for i in range(size):
            u = i / (size - 1)
            mottling = sin(u * tau * 11 + v * 15) * cos(v * tau * 7 - u * 21)
            grain = rng.uniform(-.034, .034)
            if kind == "cloth":
                weave = sin(u * tau * 61) * cos(v * tau * 47)
                color = .70 + .07 * mottling + .07 * weave + grain
            elif kind == "clay":
                bands = cos((v + .005 * sin(u * tau * 8)) * tau * 13)
                color = .74 + .08 * mottling + .06 * bands + grain
            else:
                color = .76 + .052 * mottling + .075 * cos(v * tau * 3 + u * tau) + grain
                for x, y, length in near_row:
                    dx = u - x
                    if abs(dx) < length:
                        distance = v - y - dx * .64
                        if abs(distance) < .007:
                            color += (.16 if distance > 0 else -.24) * (1 - abs(dx) / length)
            color = max(.23, min(.98, color))
            pixels.extend((color, color, color, 1.0))
    image = bpy.data.images.new(name, width=size, height=size, alpha=False)
    image.pixels.foreach_set(pixels)
    image.pack()
    return image


def material(name, kind, metallic, roughness, color):
    finish = bpy.data.materials.new(name)
    finish.use_nodes = True
    nodes = finish.node_tree.nodes
    shader = nodes.get("Principled BSDF")
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    tint = nodes.new("ShaderNodeTexImage")
    tint.image = texture(kind)
    finish.node_tree.links.new(tint.outputs["Color"], shader.inputs["Base Color"])
    finish.diffuse_color = (*color, 1.0)
    return finish


def mesh(name, verts, quads, uv, finish, thickness=0.0):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], quads)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(finish)
    layer = data.uv_layers.new().data
    for face, corners in zip(data.polygons, uv, strict=True):
        face.use_smooth = True
        for loop, coordinate in zip(face.loop_indices, corners, strict=True):
            layer[loop].uv = coordinate
    if thickness:
        solid = obj.modifiers.new("Finished edge", "SOLIDIFY")
        solid.thickness = thickness
    return obj


def shell(name, rings, finish, *, start=0.0, end=tau, shift=0.0, folds=0.0, teeth=0.0, thickness=.005):
    points = []
    for index, (height, width, depth) in enumerate(rings):
        for segment in range(SIDES + 1):
            angle = start + (end - start) * segment / SIDES
            x = width * cos(angle)
            y = depth * sin(angle)
            ripples = folds * cos(9 * angle + .5 * index)
            point_height = height + (teeth * max(0.0, cos(angle * 7)) if index == len(rings) - 1 else 0.0)
            points.append((x * (1 + ripples) + shift * index / (len(rings) - 1),
                           y * (1 + ripples), point_height))
    faces, uv = [], []
    for row in range(len(rings) - 1):
        for col in range(SIDES):
            bottom = row * (SIDES + 1) + col
            top = bottom + SIDES + 1
            faces.append((bottom, bottom + 1, top + 1, top))
            a, b = col / SIDES, (col + 1) / SIDES
            c, d = row / (len(rings) - 1), (row + 1) / (len(rings) - 1)
            uv.append(((a, c), (b, c), (b, d), (a, d)))
    return mesh(name, points, faces, uv, finish, thickness)


def tube(name, points, finish, radius):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 8
    curve.bevel_depth = radius
    curve.bevel_resolution = 2
    curve.use_fill_caps = True
    spline = curve.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for point, coordinate in zip(spline.bezier_points, points, strict=True):
        point.co = coordinate
        point.handle_left_type = point.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    curve.materials.append(finish)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    obj.select_set(False)


def stud(name, location, size, finish):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=1, location=location)
    dot = bpy.context.object
    dot.name = name
    dot.scale = size
    dot.data.materials.append(finish)
    for face in dot.data.polygons:
        face.use_smooth = True
    dot.select_set(False)
    return dot


def buckle(name, location, dimensions, finish, roll=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.rotation_euler.y = roll
    obj.data.materials.append(finish)
    bevel = obj.modifiers.new("Bevel", "BEVEL")
    bevel.width = .009
    bevel.segments = 3
    obj.select_set(False)


def pins(count, height, width, depth, finish, radius=.012):
    for index in range(count):
        angle = index * tau / count
        stud("Hammered rivet", (width * cos(angle), depth * sin(angle), height),
             (radius, radius, radius), finish)


def vents(count, height, width, depth, finish):
    for index in range(count):
        angle = index * tau / count
        x, y = cos(angle), sin(angle)
        bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=.010, depth=.0015,
                                            location=(width * x, depth * y, height))
        aperture = bpy.context.object
        aperture.name = "Dark vent recess"
        aperture.rotation_euler = Vector((x, y, .34)).to_track_quat("Z", "Y").to_euler()
        aperture.data.materials.append(finish)
        aperture.select_set(False)


def lining(finish, width=.190, depth=.195, height=.004):
    shell("Rolled lower hem", [(height - .017, width - .006, depth - .006),
                               (height - .010, width + .005, depth + .006),
                               (height + .008, width + .005, depth + .006),
                               (height + .013, width, depth)], finish, thickness=.006)


def pottery(style, body, trim, liner):
    profiles = {
        "saucepan": [(0, .192, .204), (.041, .200, .208), (.145, .197, .194),
                    (.162, .172, .175), (.174, .125, .126), (.178, .001, .001)],
        "bucket": [(0, .201, .208), (.026, .205, .207), (.162, .177, .175),
                   (.192, .160, .151), (.197, .001, .001)],
        "chamber": [(0, .194, .202), (.058, .212, .221), (.128, .194, .197),
                    (.172, .135, .139), (.184, .095, .098), (.185, .001, .001)],
        "planter": [(0, .194, .204), (.042, .202, .209), (.175, .157, .151),
                    (.203, .135, .132), (.210, .001, .001)],
        "funnel": [(0, .196, .201), (.026, .197, .202), (.168, .121, .126),
                   (.212, .077, .074), (.267, .050, .050), (.285, .001, .001)],
    }
    shell("Hand-formed vessel", profiles[style], body)
    lining(liner, profiles[style][0][1], profiles[style][0][2])
    shell("Rolled vessel rim", [(.007, .198, .209), (.027, .204, .213), (.043, .202, .211)], trim)
    if style == "saucepan":
        shell("Raised lid seam", [(.148, .190, .187), (.161, .181, .184), (.173, .154, .158)], trim)
        stud("Lid knob", (0, 0, .192), (.042, .038, .024), liner)
        for side in (-1, 1):
            tube("Cast loop handle", [(side * .193, -.069, .099), (side * .248, -.057, .110),
                                      (side * .251, .053, .112), (side * .193, .070, .10)], trim, .015)
    elif style in {"bucket", "chamber"}:
        if style == "bucket":
            tube("Bucket wire", [(-.194, .015, .093), (-.210, .027, .178), (0, .03, .252),
                                 (.214, .027, .172), (.191, .015, .093)], trim, .010)
            tube("Wood grip", [(-.048, .03, .248), (0, .03, .252), (.049, .03, .247)], liner, .018)
        else:
            tube("Glazed loop", [(.166, -.028, .151), (.250, -.038, .151),
                                (.268, -.043, .090), (.208, -.027, .068)], trim, .021)
    elif style == "planter":
        for height, width in [(.063, .198), (.089, .189), (.152, .171)]:
            shell("Thrown decoration", [(height, width, width + .004),
                                        (height + .008, width, width + .006)], trim, thickness=.002)
    return .207, .213, .028


def steel(style, body, trim, liner):
    high = .174 if style not in {"guard", "parade"} else .204
    rings = [(0, .192, .202), (.026, .197, .207), (.072, .188, .192),
             (.119, .164, .164), (high-.012, .087, .099), (high, .002, .002)]
    if style in {"basin", "colander", "cast"}:
        rings[1] = (.039, .210, .217)
        rings[2] = (.083, .205, .213)
        if style == "cast":
            rings[-3:] = [(.12, .194, .193), (.147, .154, .152), (.158, .002, .002)]
    shell("Cuirassed bowl", rings, body)
    lining(liner, .196, .204)
    shell("Forged brow band", [(.009, .198, .207), (.020, .205, .213),
                              (.044, .201, .209), (.050, .197, .205)], trim)
    if style in {"guard", "parade"}:
        shell("Riveted neck skirt", [(-.048, .208, .214), (-.035, .209, .215),
                                    (.014, .201, .213)], body, start=-.11, end=pi+.11)
        for side in (-1, 1):
            tube("Dome rib", [(side*.143, -.140, .054), (side*.126, -.123, .128),
                              (side*.064, -.080, .177), (side*.009, -.007, high)], trim, .008)
        buckle("Nose bar", (0, -.214, -.014), (.049, .023, .136), trim)
        if style == "guard":
            pins(9, .032, .205, .215, liner, .009)
        else:
            tube("Parade crest", [(0, -.119, .150), (0, -.071, .232), (0, .024, .259),
                                 (0, .127, .210), (.026, .159, .171)], trim, .027)
            stud("Brow cockade", (0, -.218, .058), (.043, .020, .045), trim)
            stud("Cockade enamel", (0, -.236, .058), (.027, .009, .029), body)
    elif style == "colander":
        vents(19, .048, .210, .217, liner)
        vents(17, .079, .208, .214, liner)
        vents(13, .108, .184, .190, liner)
        for side in (-1, 1):
            tube("Hanging ear", [(side*.19, -.057, .050), (side*.235, -.04, .050),
                                 (side*.241, .033, .058), (side*.191, .059, .057)], trim, .011)
    elif style == "cast":
        for index in range(9):
            angle = index * pi / 9
            x, y = .145 * cos(angle), .145 * sin(angle)
            tube("Casting lattice", [(-x, -y, .151), (x, y, .151)], liner, .005)
        for x in (-.071, .071):
            tube("Lifting loop", [(x, -.044, .155), (x, -.021, .179), (x, .038, .160)], trim, .013)
    elif style == "basin":
        shell("Flanged basin lip", [(.044, .208, .217), (.033, .234, .243), (.045, .242, .249),
                                    (.062, .232, .240), (.065, .214, .222)], trim)
    else:
        for side in (-1, 1):
            tube("Stamped safety rib", [(side*.137, -.150, .055), (side*.129, -.118, .114),
                                         (side*.071, -.068, .153), (side*.039, .029, .165)], trim, .011)
        pins(10, .034, .203, .212, liner, .010)
    return .205, .213, .028


def cloth(style, body, trim, liner):
    rings = [(0, .190, .196), (.028, .198, .205), (.083, .178, .181), (.123, .149, .145),
             (.162, .098, .105), (.182, .003, .005)]
    shift = 0.0
    if style in {"tall", "droop"}:
        rings[3:] = [(.155, .144, .139), (.236, .087, .079), (.309, .001, .006)]
        shift = .076 if style == "droop" else -.046
    elif style in {"beret", "embroidered"}:
        rings[1:] = [(.017, .193, .200), (.048, .224, .222), (.084, .207, .192),
                     (.116, .155, .148), (.132, .003, .005)]
        shift = .023 if style == "beret" else 0.0
    elif style == "visor":
        rings[1:4] = [(.025, .192, .207), (.073, .205, .222), (.128, .167, .171)]
    shell("Sewn crown", rings, body, shift=shift, folds=.023)
    lining(trim, .192, .200)
    if style in {"hood", "liner", "scarf", "bonnet", "fur", "mask", "medical"}:
        lower = -.119 if style in {"hood", "scarf", "fur"} else -.082
        shell("Tailored ear and nape panels", [(lower, .229, .202), (lower+.014, .239, .220),
               (-.022, .228, .221), (.017, .194, .205)], liner, start=-.23, end=pi+.23, folds=.018)
        shell("Panel piping", [(lower-.004, .230, .203), (lower+.012, .240, .221)], trim,
              start=-.23, end=pi+.23, folds=.018)
        if style in {"scarf", "bonnet", "fur", "medical"}:
            for side in (-1, 1):
                start = (side*.191, -.015, -.073)
                tube("Cloth tie", [start, (side*.181, -.071, -.129), (side*.160, -.078, -.170)], trim, .010)
            if style in {"scarf", "bonnet"}:
                stud("Knot", (0, .201, -.083), (.062, .032, .033), trim)
        if style in {"mask", "medical"}:
            buckle("Stitched forehead badge", (0, -.206, .031), (.059, .018, .040), trim)
    if style in {"hat", "visor", "cloth_visor"}:
        start, end = (-pi + .2, -.2) if style != "hat" else (0.0, tau)
        outer = (.211, .291) if style != "hat" else (.257, .274)
        shell("Curved peak", [(.021, .190, .197), (.008, *outer), (.026, *outer),
                              (.036, .191, .199)], liner, start=start, end=end, thickness=.006)
        shell("Bound peak", [(.007, *outer), (.025, outer[0] + .002, outer[1] + .003)],
              trim, start=start, end=end)
    if style in {"tall", "droop", "beret"}:
        radius = .024 if style == "beret" else .030
        stud("Wrapped tassel", (shift, 0, rings[-1][0]), (radius, radius, radius), trim)
    if style in {"embroidered", "band"}:
        for i in range(12):
            angle = i * tau / 12
            points = [(w*cos(angle+a), d*sin(angle+a), z)
                      for a, w, d, z in [(-.09, .196, .206, .030), (0, .211, .222, .060),
                                         (.09, .196, .206, .030)]]
            tube("Braided stitch", points, trim, .007)
    return .195, .205, .009


def crown(body, trim, liner):
    shell("Cut foil diadem", [(0, .191, .200), (.034, .195, .205), (.083, .184, .188)],
          body, teeth=.086, thickness=.009)
    lining(trim, .192, .200)
    shell("Padded crown liner", [(0.007, .189, .198), (.025, .193, .202), (.06, .188, .189)],
          liner)
    for i in range(7):
        angle = i * tau / 7
        x, y = .183*cos(angle), .192*sin(angle)
        stud("Foil cabochon", (x, y, .078), (.022, .017, .026), trim)
        stud("Glass bead", (x*1.065, y*1.065, .081), (.014, .012, .017), liner)
    return .195, .205, .009


def markers(width, depth, height):
    for x, name in [(-.070, "StampAnchor"), (.065, "ScarAnchor"), (.102, "FastenerAnchor")]:
        marker = bpy.data.objects.new(name, None)
        bpy.context.collection.objects.link(marker)
        marker.location = (x, -depth * sqrt(1 - (x / width) ** 2), height)
        marker.rotation_euler.z = asin(x / width)


def build(asset, style):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    kind = "steel" if style in METAL else "clay" if style in POTTERY else "cloth"
    body = material("Painted body", kind, .43 if kind == "steel" else 0, .51 if kind == "steel" else .78,
                    (.42, .47, .48) if kind == "steel" else (.31, .36, .27))
    trim = material("Trim hardware", "steel" if kind == "steel" else "cloth",
                    .48 if kind == "steel" else 0, .48 if kind == "steel" else .72, (.71, .50, .24))
    liner = material("Lining and inset", "cloth", 0, .86, (.18, .13, .09))
    if style in {"bucket", "saucepan", "chamber", "planter", "funnel"}:
        at = pottery(style, body, trim, liner)
    elif style == "crown":
        at = crown(body, trim, liner)
    elif style in METAL:
        at = steel(style, body, trim, liner)
    else:
        at = cloth(style, body, trim, liner)
    markers(*at)
    bpy.ops.export_scene.gltf(filepath=str(OUTPUT / f"{asset}.glb"), export_format="GLB",
                              export_apply=True, export_animations=False, export_image_format="AUTO")


def main(selected=()):
    OUTPUT.mkdir(exist_ok=True)
    for name, style in MODELS.items():
        if not selected or name in selected:
            build(name, style)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ())
