"""Build original skinned outfits for the six production avatar bodies."""
from math import copysign, cos, pi, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path[:0] = [str(path) for path in Path(__file__).resolve().parents[:2]]
from build import PROFILES, body_shape, make_rig, smoothstep
from build_avatar_assets import cylinder
from build_field_equipment import texture_material
from build_world_characters import MATERIALS, box, ellipsoid
from fit_wardrobe import BUILDS, fit_lower_layers, section
from paint_game_assets import repaint_base_colors

STYLES = {
    "workwear": (.04, 1.02, "vest"), "vest": (.00, 1.03, "vest"),
    "scout": (.03, 1.07, "leather"), "quilt": (.03, 1.10, "quilt"),
    "leather": (.01, 1.09, "leather"), "coat": (.23, 1.08, "coat"),
    "scholar": (.10, 1.04, "robe"), "healer": (.12, 1.06, "healer"),
    "robe": (.27, 1.07, "robe"), "guard": (.01, 1.13, "brigandine"),
    "brigandine": (.025, 1.10, "brigandine"), "scales": (.025, 1.11, "scales"),
    "mail": (.035, 1.07, "mail"), "lamellar": (.02, 1.12, "lamellar"),
    "plate": (.015, 1.16, "plate"),
}
PAINT = {
    "garment_cloth": ((.32, .30, .25), "cloth"),
    "garment_trim": ((.67, .45, .19), "cloth"),
    "garment_shadow": ((.24, .145, .093), "leather"),
    "garment_metal": ((.38, .43, .45), "metal"),
    "garment_brass": ((.72, .44, .17), "metal"),
    "garment_thread": ((.45, .30, .15), "cloth"),
}
MATERIALS.update({name: color for name, (color, _) in PAINT.items()})


def build_garment(name, profile, transform, rig):
    hem, bulk, style = STYLES[name]
    cloth, trim, shadow, metal, brass, thread = PAINT
    vertices, faces, face_uvs, surface_ids = [], [], [], []
    fitted = PROFILES[profile]

    def point(angle, height, relief=0):
        side = abs(sin(angle))
        fitted_height = height
        if style == "vest" and height > .44:
            # The rim follows the armhole around the outer shoulder rather than
            # continuing as a full-height collar around the torso.
            fitted_height -= (height - .44) * .70 * smoothstep(.58, .99, side)
        z, width, front, back = section(profile, max(0, fitted_height))
        if height < 0:
            z += height * (.64 + .13 * sin(angle) ** 2)
        flare = hem * max(0, 1 - height * 3) * .85
        shoulder = 1 + (bulk - 1) * smoothstep(.23, .77, height)
        if style == "vest":
            shoulder *= 1 - .11 * smoothstep(.52, .94, height) * side
        x = copysign(abs(sin(angle)) ** .86, sin(angle))
        depth = front if cos(angle) > 0 else back
        return (x * (width * (1 + flare) * shoulder + relief + .005),
                -cos(angle) * (depth * (1.045 + flare) + relief + .007), z)

    def strip(low, high, start, end, shade, relief=0, columns=8, rows=1):
        offset = len(vertices)
        for row in range(rows + 1):
            for col in range(columns + 1):
                vertices.append(point(start + (end - start) * col / columns,
                                      low + (high - low) * row / rows, relief))
        for row in range(rows):
            for col in range(columns):
                index = offset + row * (columns + 1) + col
                faces.append((index, index + 1, index + columns + 2, index + columns + 1))
                # Keep the weave continuous across individual strips.
                left, right = [(start + (end - start) * col / columns) / tau
                               for col in (col, col + 1)]
                bottom, top = [low + (high - low) * row / rows for row in (row, row + 1)]
                face_uvs.append(((left, bottom), (right, bottom), (right, top), (left, top)))
                surface_ids.append(tuple(PAINT).index(shade))

    skirt = -hem
    strip(skirt, 1, -pi, pi, cloth, columns=36, rows=15)
    strip(skirt, skirt + .062, -pi, pi, trim, .013, 36, 4)
    for height in (skirt + .016, skirt + .052):
        strip(height, height + .011, -pi, pi, thread, .016, 36, 2)
    if style == "vest":
        strip(.967, 1, -pi, pi, trim, .006, 36, 4)
    else:
        strip(.952, 1, -pi, pi, trim, .011, 36, 4)
    strip(.21, .315, -pi, pi, shadow, .016, 36, 4)
    for height in (.22, .295):
        strip(height, height + .014, -pi, pi, thread, .020, 36, 2)
    buckle = box("Belt buckle", point(.10, .264, .018), (.071, .021, .038), brass, bevel=.006)
    inset = box("Buckle inset", point(.10, .264, .031), (.043, .010, .021), shadow, bevel=.004)
    decor = [buckle, inset]
    if style in ("quilt", "leather", "coat", "robe", "healer", "plate"):
        for side, arm in ((-1, "upper_arm.R"), (1, "upper_arm.L")):
            start = Vector(fitted["shoulder"])
            end = Vector(fitted["elbow"])
            start.x *= side
            end.x *= side
            radius = .076 if profile == "male" else .055
            sleeve_end = start.lerp(end, .68 if style != "plate" else .48)
            cap = cylinder("Sleeve cap", start.lerp(end, -.10), sleeve_end,
                           radius, radius * .78, shadow if style == "plate" else cloth)
            cuff = cylinder("Tailored cuff", sleeve_end.lerp(start, .20), sleeve_end.lerp(end, .05),
                            radius * .85, radius * .83, trim)
            pieces = [cap, cuff]
            if style == "plate":
                for row in range(3):
                    fraction = row * .12
                    shoulder = start.lerp(end, fraction + .033)
                    lame = ellipsoid("Curved shoulder lame", shoulder,
                                     (radius * (.92 - row * .08), radius * (1.35 - row * .12),
                                      radius * (.90 - row * .10)), metal)
                    lame.rotation_euler.y = side * (.14 + row * .13)
                    pieces.append(lame)
            for piece in pieces:
                weights = piece.vertex_groups.new(name=arm)
                weights.add(list(range(len(piece.data.vertices))), 1, "REPLACE")
                decor.append(piece)

    if style in ("vest", "coat", "leather", "robe", "healer"):
        for side in (-1, 1):
            center = side * (.48 if style in ("healer", "robe") else .22)
            strip(.34, .92, center - .075, center + .075, trim, .012, rows=8)
            if style in ("coat", "leather"):
                strip(.59, .88, side * .98 - .21, side * .98 + .21, shadow, .018, rows=4)
        for height in (.42, .55, .68):
            decor.append(ellipsoid("Toggle", point(.09, height, .019), (.018, .011, .010), brass))
        if style == "coat":
            strip(skirt, .325, -.9, -.35, shadow, .009, rows=6)
            strip(skirt, .325, .34, .88, shadow, .009, rows=6)
        if style in ("robe", "healer"):
            for angle in (-.47, .46):
                strip(skirt + .08, .19, angle - .05, angle + .05, trim, .009, rows=4)
    elif style == "quilt":
        for segment in range(18):
            angle = segment * tau / 18
            strip(.35, .89, angle - .025, angle + .025, thread, .010, 1, 8)
        for height in (.43, .56, .69, .82):
            strip(height, height + .022, -pi, pi, thread, .011, 36, 2)
    elif style == "mail":
        for row in range(12):
            height = .335 + .051 * row
            for col in range(28):
                angle = (col + .5 * (row % 2)) * tau / 28
                strip(height, height + .032, angle - .072, angle + .081,
                      metal if (row + col * 2) % 5 else shadow, .010 + .003 * (row % 2), 2)
        for angle in (-.81, -.41, 0, .41, .81):
            strip(.37, .89, angle - .030, angle + .030, shadow, .016, 2, 8)
    elif style in ("scales", "lamellar"):
        for row in range(4):
            height = .37 + .12 * row
            for col in range(12):
                angle = (col + .5 * (row % 2)) * tau / 12
                strip(height, height + .073, angle - .224, angle + .224,
                      metal if style == "scales" else trim, .022, 4, 3)
                strip(height, height + .020, angle - .20, angle + .20, shadow, .025, 4)
    elif style == "brigandine":
        for center in (0, pi):
            strip(.34, .88, center - 1.19, center + 1.19, shadow, .014, columns=18, rows=10)
            for row, height in enumerate((.38, .51, .64, .77, .86)):
                for col in range(7):
                    angle = center + (col - 3.10 + .32 * (row % 2)) * .30
                    strip(height, height + .027, angle - .056, angle + .056, brass, .021, 2)
            for angle in (-.89, .89):
                strip(.35, .89, center + angle - .030, center + angle + .030, trim, .024, 2, 10)
    else:
        for center in (0, pi):
            for low, high, width, relief in ((.33, .46, 1.08, .027), (.43, .57, 1.16, .035),
                                              (.54, .71, 1.24, .040), (.68, .92, 1.07, .036)):
                strip(low, high, center - width, center + width, metal, relief, 16, 5)
                strip(low + .008, low + .036, center - width, center + width, shadow, relief + .005, 16, 3)
                for offset in (-.78, -.38, .38, .78):
                    angle = center + offset
                    strip(low + .042, low + .067, angle - .047, angle + .047, brass, relief + .008, 3)
            strip(.685, .915, center - .085, center + .085, metal, .053, 6, 8)
            for side in (-1, 1):
                angle = center + side * 1.03
                strip(.57, .89, angle - .062, angle + .062, trim, .050, 3, 8)
                strip(.768, .805, angle - .038, angle + .038, brass, .054, 3)

    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    uv = mesh.uv_layers.new()
    for material_name in PAINT:
        mesh.materials.append(bpy.data.materials[material_name])
    for face, shade, coords in zip(mesh.polygons, surface_ids, face_uvs):
        face.material_index = shade
        face.use_smooth = True
        for index, texcoord in zip(face.loop_indices, coords):
            uv.data[index].uv = texcoord
    garment = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(garment)
    bpy.ops.object.select_all(action="DESELECT")
    for piece in (*decor, garment):
        piece.select_set(True)
    bpy.context.view_layer.objects.active = garment
    bpy.ops.object.join()
    garment.parent = rig
    modifier = garment.modifiers.new("Garment deformation", "ARMATURE")
    modifier.object = rig
    hips = garment.vertex_groups.new(name="hips")
    spine = garment.vertex_groups.new(name="spine")
    belt = fitted["belt"]
    for vertex in garment.data.vertices:
        if not vertex.groups:
            weight = smoothstep(belt - .034, belt + .09, vertex.co.z)
            hips.add([vertex.index], 1 - weight, "REPLACE")
            spine.add([vertex.index], weight, "REPLACE")
        vertex.co = transform(vertex.co)


def main():
    starter, output = (Path(arg) for arg in sys.argv[sys.argv.index("--") + 1:])
    output.mkdir(parents=True, exist_ok=True)
    for profile, builds in BUILDS.items():
        for name, strength, chest in builds:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            for material_name, (color, grain) in PAINT.items():
                texture_material(material_name, color, grain)
            transform = body_shape(profile, strength, chest)
            rig = make_rig(PROFILES[profile], transform)
            for style in STYLES:
                build_garment(style, profile, transform, rig)
            fit_lower_layers(starter, profile, transform, rig)
            for layer in ("trousers", "boot_l", "boot_r"):
                repaint_base_colors(bpy.data.objects[layer])
            bpy.ops.export_scene.gltf(filepath=str(output / f"{name}.glb"), export_format="GLB",
                                     export_animations=False, export_image_format="JPEG", export_jpeg_quality=86)


if __name__ == "__main__":
    main()
