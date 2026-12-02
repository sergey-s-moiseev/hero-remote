"""Model the gear catalog's market tools, vessels, and oddments in Blender."""
from math import cos, sin, tau
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_field_equipment import OUTPUT, make_piece, merge_meshes, set_lathe_uv, texture_material
from build_household_gear import bar, box, turn
from build_trough_gear import cord, markers


PANELS = ("door", "shutter", "signboard", "baking_tray", "grater", "crate", "bench")
TOOLS = ("oar", "spoon", "mop", "rake", "pitchfork", "pick", "shovel", "scythe", "crowbar", "crutch", "anchor")
VESSELS = ("bell", "chamber_pot", "colander", "candle")
ROUNDWARE = ("wheel", "millstone", "horseshoe")
ODDMENTS = ("key", "seal", "medallion", "boot", "apron", "wet_towel", "ledger", "scroll",
            "fish", "cabbage", "rope", "net")


def shell(name, points, depth, face, edge=None):
    """Bevel the outline and close both faces of an irregular struck or carved piece."""
    cx = sum(x for x, _ in points) / len(points)
    cz = sum(z for _, z in points) / len(points)
    area = sum(x * z1 - z * x1 for (x, z), (x1, z1) in zip(points, points[1:] + points[:1]))
    if area < 0:
        points = points[::-1]
    rings = [[(cx + (x - cx) * scale, -height, cz + (z - cz) * scale) for x, z in points]
             for scale, height in ((.001, depth[0]), (.94, depth[0]), (1, depth[0] + .009),
                                   (1, depth[1] - .009), (.94, depth[1]), (.001, depth[1]))]
    spans = [max(abs(point[axis]) for point in points) * 2.1 for axis in (0, 1)]
    make_piece(name, rings, [face, edge or face, edge or face, edge or face, face], spans)


def stretched_turn(name, at, radii, material, *, sides=28, forward=False):
    part = turn(name, at, radii, material, forward, sides)
    set_lathe_uv(part, min(h for h, _ in radii), max(h for h, _ in radii))
    return part


def oval(name, at, scale, material, *, segments=18):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=12, location=at)
    obj = bpy.context.object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(material)
    for face in obj.data.polygons:
        face.use_smooth = True
    return obj


def pebble_strap(name, x, z, length, paint, *, tilt=0):
    plate = box(name, (x, -.105, z), (length, .025, .041), paint["iron"], .008)
    plate.rotation_euler.y = tilt
    for offset in (-.38, .38):
        bar("Rounded repair nail", (x + offset * length, -.113, z),
            (x + offset * length, -.125, z), .0065, .0044, paint["brass"], sides=8)


def rear_loop(paint, width=.15, y=-.065, z=0):
    cord("Shaped rear grip", [(-width, y, z), (-width * .73, -.006, z),
         (0, .004, z), (width * .73, -.006, z), (width, y, z)], paint["hide"], .019)


def panel(shape, p):
    if shape in ("door", "shutter", "signboard"):
        width, height = {"door": (.47, .82), "shutter": (.39, .59), "signboard": (.52, .41)}[shape]
        sections = 5 if shape != "signboard" else 4
        for idx in range(sections):
            w = width / sections
            x = (idx - (sections - 1) / 2) * w
            h = height * (1 - .045 * (idx % 3))
            contour = [(x - w * .47, -h * .5), (x - w * .48, h * .46), (x - w * .39, h * .5),
                       (x + w * .46, h * .49), (x + w * .48, -h * .48)]
            shell("Split oak board", contour, (.051, .103), p["oak" if idx % 3 else "ash"], p["walnut"])
        for z in (-height * .29, height * .29):
            pebble_strap("Hammered hand strap", -width * .07, z, width * .81, p)
            box("Back crosspiece", (0, -.042, z), (width * .84, .036, .057), p["walnut"], .009)
        if shape == "door":
            oval("Turned oak latch", (.13, -.128, .035), (.032, .022, .019), p["brass"])
            box("Latch plate", (.11, -.115, .035), (.068, .016, .098), p["iron"], .008)
        elif shape == "shutter":
            for row in range(5):
                slat = box("Louver", (0, -.110, (row - 2) * .072), (width * .76, .040, .054), p["ash"], .011)
                slat.rotation_euler.x = .31
        else:
            cord("Old hanging wire", [(-.185, -.073, .165), (-.102, -.054, .256), (0, -.049, .275),
                 (.102, -.055, .251), (.185, -.074, .165)], p["hide"], .009)
        rear_loop(p)
    elif shape in ("baking_tray", "grater"):
        grater = shape == "grater"
        w, h = (.29, .46) if grater else (.43, .53)
        shell("Tin sheet", [(-w * .44, -h * .5), (w * .44, -h * .5), (w * .5, -h * .44),
              (w * .5, h * .44), (w * .43, h * .50), (-w * .42, h * .50),
              (-w * .50, h * .43), (-w * .50, -h * .43)], (.058, .095), p["iron"], p["steel"])
        for x in (-w * .47, w * .47):
            box("Rolled flange", (x, -.105, 0), (.026, .025, h * .85), p["steel"], .011)
        for z in (-h * .44, h * .44):
            box("Rolled flange", (0, -.105, z), (w * .90, .026, .026), p["steel"], .011)
        if grater:
            for row in range(6):
                for col in range(3):
                    x, z = (col - 1) * .061 + .012 * (row % 2), (row - 2.5) * .057
                    oval("Punched grate opening", (x, -.095, z), (.015, .005, .009), p["soot"], segments=10)
                    bar("Raised grate lip", (x - .015, -.101, z + .008), (x + .014, -.101, z + .008),
                        .004, .003, p["steel"], sides=6)
        rear_loop(p, .105, -.055)
    elif shape == "crate":
        for row in range(4):
            z = (row - 1.5) * .115
            for y in (-.245, -.077):
                box("Crate plank", (0, y, z), (.41, .030, .109), p["oak" if row % 2 else "ash"], .012)
            for side in (-1, 1):
                box("Crate stave", (side * .208, -.162, z), (.031, .173, .105), p["walnut"], .010)
        for side in (-1, 1):
            box("Corner brace", (side * .167, -.268, 0), (.044, .030, .462), p["walnut"], .010)
            for z in (-.174, 0, .174):
                bar("Bright nail", (side * .167, -.278, z), (side * .167, -.287, z),
                    .007, .004, p["iron"], sides=7)
        rear_loop(p, .11, -.075)
    else:
        for index in range(3):
            x = (index - 1) * .113
            box("Benchtop board", (x, -.092, .145), (.111, .051, .716),
                p["oak" if index != 1 else "ash"], .016)
        for z in (-.113, .372):
            for x in (-.113, .113):
                bar("Joined bench leg", (x, -.070, z), (x * 1.19, .145, z * 1.05),
                    .040, .030, p["walnut"], sides=8)
            box("Cross stretcher", (0, .059, z), (.28, .046, .052), p["ash"], .010)
        rear_loop(p, .091, -.078)


def implement(shape, p):
    heights = {"oar": .83, "spoon": .35, "mop": .78, "rake": .87, "pitchfork": .84,
               "pick": .62, "shovel": .75, "scythe": .92, "crowbar": .60, "crutch": .77}
    if shape == "anchor":
        bar("Rounded anchor shank", (0, 0, -.19), (0, 0, .35), .036, .028, p["iron"])
        cord("Forged crescent", [(-.25, 0, .17), (-.21, 0, .043), (-.10, 0, -.14),
             (0, 0, -.168), (.14, 0, -.13), (.234, 0, .018), (.27, 0, .16)],
             p["iron"], .036)
        for side in (-1, 1):
            shell("Cast iron fluke", [(side * .18, .082), (side * .28, .244), (side * .34, .099)],
                  (-.021, .030), p["iron"], p["steel"])
        bar("Oak crossbar", (-.14, 0, .326), (.14, 0, .326), .035, .031, p["walnut"])
        cord("Cast eye", [(.044 * cos(tau * i / 20), 0, .4 + .049 * sin(tau * i / 20))
             for i in range(21)], p["steel"], .012)
        return
    top = heights[shape]
    if shape == "crowbar":
        cord("Bent forged pry bar", [(0, 0, -.181), (0, 0, .08), (.013, 0, .36),
             (.025, 0, .53), (.087, 0, .607), (.148, 0, .592)], p["iron"], .023)
        shell("Split pry claw", [(.090, .561), (.119, .622), (.180, .601), (.167, .553),
              (.148, .575), (.140, .549)], (-.013, .020), p["steel"])
        return
    base = -.21 if shape != "spoon" else -.115
    stretched_turn("Smooth ash handle", (0, 0, 0),
                             [(base, .003), (base + .013, .027), (-.06, .024),
                              (.028, .025), (.25, .020), (top, .018)], p["ash"], sides=14)
    if shape == "crutch":
        bar("Upper shoulder rest", (-.121, 0, top), (.121, 0, top), .035, .035, p["oak"])
        for side in (-1, 1):
            bar("Crutch upright", (side * .027, 0, .17), (side * .103, 0, top), .021, .018, p["walnut"])
        bar("Leather palm grip", (-.072, 0, .43), (.072, 0, .43), .025, .025, p["hide"])
    elif shape == "mop":
        for idx in range(17):
            angle = idx * tau / 17
            bar("Knotted mop yarn", (.025 * cos(angle), .023 * sin(angle), top - .088),
                ((.083 + .008 * (idx % 4)) * cos(angle), .057 * sin(angle), top + (idx % 5) * .023),
                .015, .007, p["rope"] if idx % 3 else p["cloth"], sides=7)
        bar("Linen knot", (0, 0, top - .086), (0, 0, top - .038), .057, .058, p["rope"], sides=16)
    elif shape in ("rake", "pitchfork"):
        rake = shape == "rake"
        bar("Forged crosspiece", (-.157, 0, top), (.157, 0, top), .025, .019, p["iron"])
        count = 7 if rake else 3
        for idx in range(count):
            x = (idx / (count - 1) - .5) * .282
            cord("Curved tine", [(x, 0, top), (x * 1.06, -.027, top + (.065 if rake else .105)),
                  (x * 1.11, -.071, top + (.119 if rake else .201))],
                 p["steel"], .009 if rake else .013)
    elif shape in ("oar", "spoon", "shovel"):
        if shape == "spoon":
            oval("Carved spoon bowl", (0, -.018, top + .064), (.073, .034, .104), p["oak"])
            oval("Rounded inside bowl", (0, -.043, top + .068), (.057, .013, .083), p["ash"])
        else:
            wide = .091 if shape == "oar" else .129
            shell("Carved blade" if shape == "oar" else "Turned shovel scoop",
                  [(-.030, top - .105), (.035, top - .105), (.086, top + .036),
                   (wide, top + .152), (wide * .77, top + .249), (0, top + .277),
                   (-wide * .82, top + .240), (-wide, top + .124), (-.063, top + .013)],
                  (-.009, .038), p["oak" if shape == "oar" else "iron"], p["ash" if shape == "oar" else "steel"])
    else:
        if shape == "pick":
            points = [(-.27, -.132), (-.18, .015), (-.089, .056), (.063, .057),
                      (.178, .033), (.242, -.076), (.154, -.033), (.06, -.007), (-.118, -.016)]
        else:
            points = [(-.028, -.033), (.085, -.091), (.218, -.121), (.356, -.091),
                      (.439, -.028), (.319, -.048), (.212, -.033), (.115, .013), (.052, .056)]
        shell("Beveled tool blade", [(x, z + top) for x, z in points],
              (-.019, .027), p["iron"], p["steel"])
        bar("Grip ferrule", (0, 0, top - .094), (0, 0, top - .007), .033, .038, p["iron"])


def container(shape, p):
    if shape == "candle":
        stretched_turn("Poured candle", (0, -.027, .05), [(0, .006), (.006, .046), (.025, .052),
                       (.283, .043), (.289, .026), (.285, .008)], p["wax"], sides=22)
        bar("Charring wick", (0, -.027, .334), (0, -.027, .365), .006, .004, p["soot"], sides=7)
        for angle, height in ((.4, .21), (1.8, .14), (3.4, .229), (5.3, .102)):
            oval("Solidified tallow", (.044 * cos(angle), -.027 + .044 * sin(angle), height),
                 (.013, .011, .038), p["wax"])
        return
    if shape == "bell":
        stretched_turn("Cast bronze bell", (0, -.029, 0), [
            (-.215, .132), (-.203, .134), (-.188, .121), (-.121, .083), (-.006, .058),
            (.027, .041), (.038, .013), (.025, .012), (.018, .039), (-.027, .049),
            (-.132, .070), (-.195, .113), (-.213, .117), (-.215, .132),
        ], p["brass"], sides=34)
        bar("Iron clapper", (0, -.029, -.057), (0, -.029, -.215), .014, .021, p["iron"])
        bar("Bell handle", (0, -.029, .032), (0, -.029, .135), .023, .030, p["oak"])
        return
    pot = shape == "chamber_pot"
    radius = .145 if pot else .168
    stretched_turn("Hollow fired clay vessel" if pot else "Beaten tin colander", (0, -.049, -.059), [
        (-.145, .001), (-.142, radius * .61), (-.104, radius * .76), (-.048, radius * .92),
        (.046, radius), (.074, radius * .98), (.082, radius * .86), (.066, radius * .84),
        (.014, radius * .82), (-.051, radius * .74), (-.104, radius * .57), (-.113, .001),
    ], p["clay"] if pot else p["steel"], sides=34)
    for side in ((1,) if pot else (-1, 1)):
        cord("Sculpted side handle", [(side * radius * .91, -.049, -.002), (side * radius * 1.20, -.048, .023),
            (side * radius * 1.32, -.048, -.020), (side * radius * 1.23, -.048, -.076),
            (side * radius * .81, -.049, -.101)], p["brass"] if pot else p["iron"], .015)
    if not pot:
        for row, z in enumerate((-.089, -.052, -.014)):
            r = radius * (.78 + row * .063)
            for angle in (tau * i / 16 + row * .12 for i in range(16)):
                oval("Pierced drain", (r * cos(angle), -.049 + r * sin(angle), z - .059),
                     (.007, .007, .005), p["soot"], segments=8)


def ring_tool(shape, p):
    if shape == "horseshoe":
        cord("Asymmetric hammered shoe", [(.154 * cos(.23 + tau * .77 * i / 22), -.077,
             .160 * sin(.23 + tau * .77 * i / 22)) for i in range(23)], p["iron"], .027)
        for angle in (.51, 1.04, 1.57, 2.09, 2.60, 3.13, 3.67, 4.24):
            x, z = .154 * cos(angle), .160 * sin(angle)
            bar("Farrier nail hole", (x, -.098, z), (x, -.106, z), .0075, .005, p["soot"], sides=8)
        return
    wheel = shape == "wheel"
    radius = .28 if wheel else .255
    stretched_turn("Bent ash rim" if wheel else "Dressed grinding stone", (0, -.069, 0), [
        (-.035, radius * (.88 if wheel else .003)), (-.032, radius * .96), (-.017, radius),
        (.033, radius), (.048, radius * .95), (.066, radius * (.87 if wheel else .08)),
        (.034, radius * (.87 if wheel else .08)), (-.035, radius * (.88 if wheel else .003)),
    ], p["oak"] if wheel else p["stone"], forward=True, sides=40)
    if wheel:
        for angle in (i * tau / 8 for i in range(8)):
            bar("Tapered oak spoke", (.058 * cos(angle), -.077, .058 * sin(angle)),
                (radius * .94 * cos(angle), -.077, radius * .94 * sin(angle)), .027, .020, p["ash"], sides=8)
        bar("Hub in bronze collar", (0, -.045, 0), (0, -.125, 0), .073, .056, p["brass"], sides=16)
    else:
        for index in range(10):
            angle = index * tau / 10
            bar("Uneven milling flute", (.057 * cos(angle), -.123, .057 * sin(angle)),
                (.215 * cos(angle + .17), -.119, .215 * sin(angle + .17)),
                .007, .004, p["iron"], sides=6)
    rear_loop(p, .103, -.042)


def metal_oddment(shape, p):
    if shape == "key":
        cord("Oval forged key bow", [(.055 * cos(t), -.055, -.13 + .061 * sin(t))
             for t in [tau * i / 24 for i in range(25)]], p["brass"], .013)
        bar("Iron key stem", (0, -.055, -.088), (0, -.055, .194), .016, .014, p["iron"])
        shell("Worn forked bit", [(-.018, .137), (.079, .137), (.079, .177), (.056, .177),
             (.056, .157), (.035, .157), (.035, .200), (-.018, .200)], (.041, .066), p["iron"], p["steel"])
    elif shape == "seal":
        stretched_turn("Turned seal handle", (0, -.039, 0), [
            (-.145, .001), (-.143, .044), (-.112, .053), (-.065, .038),
            (.028, .034), (.109, .049), (.139, .039), (.150, .005),
        ], p["walnut"], sides=24)
        oval("Worn armorial stamp", (0, -.038, -.147), (.044, .049, .020), p["brass"])
        for index in range(4):
            z = .016 + index * .019
            bar("Stamped maker band", (-.027, -.074, z), (.028, -.074, z),
                .004, .004, p["brass"], sides=6)
    else:
        stretched_turn("Pressed medallion", (0, -.076, -.021), [
            (-.016, .006), (-.012, .094), (0, .104), (.011, .104),
            (.021, .094), (.024, .083), (.017, .078), (.022, .004),
        ], p["brass"], sides=30, forward=True)
        cord("Stamped three petals", [(-.061, -.1, -.019), (-.034, -.100, .010), (0, -.108, -.058),
             (.034, -.101, .010), (.060, -.101, -.019)], p["iron"], .0065)
        cord("Neck ring", [(-.027, -.061, .068), (-.027, -.040, .113),
             (0, -.038, .136), (.028, -.040, .113), (.027, -.061, .067)], p["brass"], .007)


def soft_oddment(shape, p):
    if shape == "boot":
        shell("Stitched upper", [(-.084, .148), (.033, .152), (.052, .085), (.064, -.032),
               (.132, -.064), (.143, -.115), (.110, -.145), (-.071, -.152), (-.098, -.123)],
              (.012, .103), p["hide"], p["walnut"])
        shell("Turned boot sole", [(-.092, -.124), (.132, -.116), (.136, -.153), (-.087, -.166)],
              (.001, .108), p["walnut"])
        strap = box("Cobbler's strap", (-.021, -.109, -.013), (.118, .020, .032), p["ash"], .007)
        strap.rotation_euler.y = -.21
        cord("Buckle", [(.010, -.121, -.032), (.044, -.121, -.036), (.049, -.121, -.005),
             (.015, -.121, .001), (.010, -.121, -.032)], p["brass"], .0055)
    elif shape in ("apron", "wet_towel"):
        apron = shape == "apron"
        grid = 14
        vertices = []
        for row in range(grid + 1):
            z = -.18 + row * .36 / grid
            width = .155 - .065 * (row / grid) ** 3 if apron else .137
            for col in range(grid + 1):
                u = col / grid
                x = (2 * u - 1) * width
                y = -.062 - .015 * cos(x * 64) * (1 - row / grid) - (.034 * cos(z * 8) if not apron else 0)
                vertices.append((x + .013 * sin(z * 13), y, z + .008 * sin(u * 14 + row * .12)))
        faces = [(i, i + 1, i + grid + 2, i + grid + 1)
                 for i in range(len(vertices) - grid - 2) if (i + 1) % (grid + 1)]
        mesh = bpy.data.meshes.new("Linen folds")
        mesh.from_pydata(vertices, [], faces)
        mesh.update()
        mesh.materials.append(p["cloth"] if apron else p["wet"])
        mesh.materials.append(p["rope"])
        uv = mesh.uv_layers.new()
        for face in mesh.polygons:
            face.use_smooth = True
            face.material_index = 1 if face.index // grid in (0, 1, grid - 1) else 0
            for index in face.loop_indices:
                v = mesh.loops[index].vertex_index
                uv.data[index].uv = ((v % (grid + 1)) / grid, (v // (grid + 1)) / grid)
        obj = bpy.data.objects.new("Linen folds", mesh)
        bpy.context.collection.objects.link(obj)
        solid = obj.modifiers.new("Cloth thickness", "SOLIDIFY")
        solid.thickness = .006
        if apron:
            shell("Unstitched pocket", [(-.067, -.015), (.074, -.015), (.069, -.10), (-.059, -.11)],
                  (.073, .092), p["hide"], p["cloth"])
            cord("Apron neck loop", [(-.088, -.066, .181), (-.087, -.064, .27), (0, -.027, .324),
                (.089, -.058, .270), (.088, -.067, .181)], p["rope"], .010)
    elif shape == "ledger":
        # Leather-bound leaves, wrapped corners, and two oxidized clasps.
        box("Block of paper leaves", (0, -.062, .033), (.248, .052, .34), p["paper"], .011)
        for y in (-.099, -.025):
            box("Rounded ledger cover", (0, y, .031), (.273, .024, .37), p["hide"], .012)
        box("Leather spine", (-.134, -.061, .031), (.039, .094, .363), p["walnut"], .012)
        for z in (-.066, .126):
            box("Leather binding strap", (.040, -.116, z), (.184, .016, .033), p["walnut"], .006)
            box("Worn brass clasp", (.116, -.123, z), (.028, .015, .041), p["brass"], .009)
        for index in range(10):
            y = -.085 + index * .005
            box("Uneven page edge", (.119, y, .033), (.014, .002, .31), p["paper"], .002)
    else:
        for z in (-.132, .163):
            bar("Rolled parchment rim", (-.118, -.048, z), (.107, -.048, z),
                .030, .025, p["paper"], sides=16)
            bar("Inner curl", (-.102, -.070, z), (.112, -.068, z),
                .019, .018, p["rope"], sides=14)
        shell("Unfurled parchment", [(-.126, -.133), (.109, -.130), (.106, .168),
             (-.128, .155)], (.040, .054), p["paper"], p["rope"])
        for index in range(5):
            z = (index - 1.5) * .040
            box("Faded ink", (-.018 + .012 * (index % 2), -.058, z),
                (.112 - .013 * (index % 3), .0035, .005), p["walnut"], .002)
        oval("Cracked sealing wax", (.034, -.063, -.068), (.032, .013, .026), p["clay"])


def organic(shape, p):
    if shape == "fish":
        body = oval("Silvery scaled body", (0, -.039, .064), (.075, .036, .235), p["fish"], segments=24)
        body.rotation_euler.y = -.16
        shell("Split tail", [(-.028, -.121), (-.119, -.254), (-.016, -.216), (.045, -.280),
             (.040, -.130)], (.032, .057), p["wet"], p["fish"])
        shell("Dorsal fin", [(0, .172), (-.019, .082), (-.098, .019), (-.117, .080), (-.064, .151)],
              (.030, .055), p["wet"])
        for y in (-.071, -.008):
            oval("Eye", (-.019, y, .232), (.019, .012, .019), p["paper"], segments=10)
            oval("Glazed pupil", (-.019, y + (-.009 if y < -.04 else .009), .233),
                 (.010, .007, .012), p["soot"], segments=10)
    elif shape == "cabbage":
        oval("Cabbage heart", (0, -.063, .024), (.097, .086, .099), p["leaf"])
        for idx in range(9):
            angle = tau * idx / 9
            leaf = oval("Furled outer leaf", (.057 * cos(angle), -.057 + .057 * sin(angle), .011),
                        (.072, .041, .095), p["leaf" if idx % 2 else "wet"])
            leaf.rotation_euler.y = cos(angle) * .62
            leaf.rotation_euler.x = sin(angle) * -.58
    else:
        if shape == "rope":
            for idx in range(3):
                cord("Layered rope coil", [(.115 * (1 - .21 * idx) * cos(t), -.043 - idx * .016,
                     .14 * (1 - .14 * idx) * sin(t)) for t in [tau * i / 24 for i in range(25)]],
                     p["rope"], .020)
            cord("Frayed knotted end", [(.07, -.091, .001), (.09, -.095, -.085),
                 (.059, -.107, -.141), (.023, -.074, -.177)], p["hide"], .018)
        else:
            for slope in (-1, 1):
                for offset in range(-4, 5):
                    t = offset * .052
                    points = [(x, -.075 + .036 * (x * x + z * z) * 18, z) for x, z in
                        [(x, slope * x + t) for x in [i * .018 for i in range(-12, 13)]]
                        if abs(x) < .205 and abs(z) < .218]
                    if len(points) > 2:
                        cord("Knot lattice", points, p["rope"], .0054)
            cord("Perimeter rope", [(.202 * cos(t), -.02, .222 * sin(t))
                 for t in [tau * i / 24 for i in range(25)]], p["hide"], .013)


def paints():
    rows = {
        "ash": ((.52, .352, .191), "wood"), "oak": ((.43, .268, .124), "wood"),
        "walnut": ((.285, .181, .101), "wood"), "iron": ((.35, .385, .402), "metal"),
        "steel": ((.56, .591, .604), "metal"), "brass": ((.58, .367, .150), "metal"),
        "hide": ((.371, .203, .113), "leather"), "rope": ((.53, .403, .244), "cloth"),
        "cloth": ((.59, .509, .37), "cloth"), "wet": ((.31, .46, .46), "cloth"),
        "clay": ((.49, .235, .133), "leather"), "wax": ((.77, .624, .401), "leather"),
        "soot": ((.170, .152, .139), "leather"), "paper": ((.69, .583, .390), "cloth"),
        "stone": ((.451, .429, .38), "leather"), "fish": ((.449, .538, .514), "metal"),
        "leaf": ((.422, .504, .292), "cloth"),
    }
    return {name: texture_material(name.title() + " field finish", color, surface)
            for name, (color, surface) in rows.items()}


def oddment(shape, p):
    if shape in ("key", "seal", "medallion"):
        metal_oddment(shape, p)
    elif shape in ("fish", "cabbage", "rope", "net"):
        organic(shape, p)
    else:
        soft_oddment(shape, p)


def put_marks(shape):
    if shape in PANELS:
        at = (.045, -.12, .08)
    elif shape in TOOLS:
        at = (.023, -.029, .08)
    else:
        at = (.023, -.108, .02)
    x, y, z = at
    markers([(x, y, z), (x - .047, y, z), (x + .047, y, z)])


def main():
    requested = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for build, shapes in [(panel, PANELS), (implement, TOOLS), (container, VESSELS),
                          (ring_tool, ROUNDWARE), (oddment, ODDMENTS)]:
        for shape in shapes:
            if requested and shape not in requested:
                continue
            bpy.ops.wm.read_factory_settings(use_empty=True)
            build(shape, paints())
            merge_meshes(shape)
            put_marks(shape)
            bpy.ops.export_scene.gltf(filepath=str(OUTPUT / f"{shape}.glb"), export_format="GLB",
                    export_apply=True, export_animations=False, export_image_format="JPEG", export_jpeg_quality=86)


if __name__ == "__main__":
    main()
