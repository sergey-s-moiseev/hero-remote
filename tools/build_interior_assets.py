"""Generate textured cutaway rooms and reusable indoor props for Godot."""
from functools import lru_cache
from math import cos, pi, sin, tau
from pathlib import Path
from random import Random
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from hero_remote.terrain import TOWN_BUILDINGS
from build_avatar_assets import material, name_and_finish
from build_encounter_assets import MATERIALS, box, clear, cylinder, ellipsoid, ring as ring_mesh
from build_guild_assets import mesh
from build_surface_textures import tile_noise

OUTPUT = ROOT / "godot" / "assets" / "interiors"
MATERIALS.update({
    "oak": (.43, .213, .102), "oak_shadow": (.24, .108, .052), "oak_edge": (.55, .303, .137),
    "floor_ash": (.52, .55, .46), "floor_pale": (.59, .60, .51), "floor_washed": (.47, .49, .44),
    "floor_seam": (.245, .254, .208),
    "limewash": (.55, .431, .318), "flagstone": (.42, .381, .33), "cut_stone": (.49, .432, .354),
    "slate": (.61, .62, .60), "brick": (.37, .112, .071), "brick_light": (.53, .181, .113),
    "soot": (.036, .025, .022), "anvil_iron": (.119, .160, .191), "polished": (.34, .41, .43),
    "hide": (.33, .115, .074), "linen_cream": (.74, .60, .41), "quilt": (.078, .31, .29),
    "quilt_red": (.45, .135, .082), "quilt_violet": (.26, .167, .33), "quilt_green": (.25, .32, .12),
    "gold": (.74, .425, .13), "tin": (.30, .37, .37), "terracotta": (.45, .175, .097),
    "bucket_water": (.075, .285, .32), "water": (.082, .31, .34), "red_ember": (.78, .08, .021), "gold_ember": (.96, .42, .041),
    "blue_flame": (.19, .52, .74), "ice_flame": (.45, .78, .83), "moss": (.65, .68, .54),
})
WOOD = {"oak", "oak_shadow", "oak_edge"}
FLOOR_WOOD = ("floor_ash", "floor_pale", "floor_washed")
FABRIC = {"linen_cream", "quilt", "quilt_red", "quilt_violet", "quilt_green", "hide", "paper"}
GLOWS = {"red_ember": .8, "gold_ember": 1.7, "blue_flame": .72, "ice_flame": 1.3}


@lru_cache
def paint(shade):
    mat = material(shade)
    mat.use_backface_culling = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    if shade in GLOWS:
        shader.inputs["Emission Color"].default_value = (*MATERIALS[shade], 1)
        shader.inputs["Emission Strength"].default_value = GLOWS[shade]
        return mat
    if shade in {"anvil_iron", "polished", "gold", "tin"}:
        shader.inputs["Metallic"].default_value = .24
    if shade in FLOOR_WOOD:
        shader.inputs["Roughness"].default_value = .95
    elif shade in WOOD:
        shader.inputs["Roughness"].default_value = .67
    size = 96
    image = bpy.data.images.new(f"Paint_{shade}", size, size, alpha=False)
    seed = int.from_bytes(shade.encode(), "little")
    grain = tile_noise(size, ((4, .10), (11, .04), (29, .035)), seed)
    if shade in WOOD or shade in FLOOR_WOOD:
        along_board = tile_noise(size, ((13, .15),), seed + 1).mean(axis=1)
        grain += along_board[:, None]
    elif shade in FABRIC:
        grain *= .65
    pixels = np.ones((size, size, 4), dtype=np.float32)
    pixels[:, :, :3] = np.clip((1.0 + grain[:, :, None]) * MATERIALS[shade], 0, 1)
    # Image pixels are authored as linear color and encoded as sRGB for glTF.
    image.pixels.foreach_set(pixels.ravel())
    image.pack()
    texture = mat.node_tree.nodes.new("ShaderNodeTexImage")
    texture.image = image
    mat.node_tree.links.new(texture.outputs["Color"], shader.inputs["Base Color"])
    return mat


def center(x, z, y=0):
    """Convert the room layout from Godot axes to Blender axes."""
    return (x, -z, y)


def block(name, x, z, y, width, depth, height, shade, bevel=.025):
    return box(name, center(x, z, y), (width, depth, height), shade, bevel=bevel)


def oval(name, x, z, y, width, depth, height, shade):
    return ellipsoid(name, center(x, z, y), (width, depth, height), shade)


def post(name, x, z, low, high, bottom, top, shade):
    return cylinder(name, center(x, z, low), center(x, z, high), bottom, top, shade)


def spans(name, start, end, base, tip, shade):
    return cylinder(name, center(*start), center(*end), base, tip, shade)


def ring(name, location, radius, thickness, shade):
    return ring_mesh(name, location, radius, thickness, shade, None)


def export(name, *, single=False):
    objects = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    for obj in objects:
        shade = obj.data.materials[0].name
        paint(shade)
        # Project along each face's dominant axis. Grain follows local mesh coordinates.
        data = obj.data
        uv = (data.uv_layers.active or data.uv_layers.new(name="Paint")).data
        scale = obj.scale
        for face in data.polygons:
            axis = max(range(3), key=lambda i: abs(face.normal[i]))
            a, b = [(1, 2), (0, 2), (0, 1)][axis]
            for loop in face.loop_indices:
                vertex = data.vertices[data.loops[loop].vertex_index].co
                uv[loop].uv = (vertex[a] * scale[a] * 1.09 + obj.location[a]*.16,
                               vertex[b] * scale[b] * 1.09 + obj.location[b]*.16)
    if not single:
        bpy.ops.object.select_all(action="SELECT")
        bpy.context.view_layer.objects.active = objects[0]
        if len(objects) > 1:
            bpy.ops.object.join()
        # Origins at the room anchor keep placement and camera framing predictable.
        bpy.context.scene.cursor.location = (0, 0, 0)
        bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    bpy.context.object.name = "Geometry"
    OUTPUT.mkdir(exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(OUTPUT/f"{name}.glb"), export_format="GLB",
                             export_animations=False)


def planks(x, z, width, depth):
    count = round(depth/.24)
    row_depth = depth/count
    for row in range(count):
        at = z-depth*.5+(row+.5)*row_depth
        cut = .20 + ((row*7)%11)*.058
        for index, (fraction, offset) in enumerate(((cut, cut*.5-.5), (1-cut, cut*.5))):
            shade = FLOOR_WOOD[(row*2 + index + row//4) % len(FLOOR_WOOD)]
            block("Matte ash floorboard", x+offset*width, at, -.062, fraction*width-.013,
                  row_depth-.012, .108, shade, .011)


def room_shell(kind, width, depth):
    front, back = -.63, -.63-depth
    midpoint = (front+back)*.5
    stone_floor = kind in ("smithy", "temple")
    subfloor = "flagstone" if stone_floor else "floor_seam"
    block("Subfloor", 0, midpoint, -.068, width, depth, .097, subfloor, .011)
    if stone_floor:
        rows, columns = round(depth/.48), round(width/.72)
        step_x, step_z = width/columns, depth/rows
        for row in range(rows):
            for col in range(columns):
                block("Worn floor flag", (col+.5)*step_x-width*.5, front-(row+.5)*step_z, -.061,
                      step_x-.019, step_z-.018, .11, "flagstone" if (row+col*3)%5 else "cut_stone", .026)
    else:
        planks(0, midpoint, width, depth)
    if kind != "tavern":
        height = .64 if kind.startswith("house_") else 1.08
        block("Lime plaster cutaway", 0, back+.095, height*.5, width, .19, height, "limewash")
        block("Back rail", 0, back+.107, height-.08, width+.05, .23, .12, "oak")
        for side in (-1, 1):
            block("Timber end post", side*(width*.5-.12), back+.107, height*.48, .16, .24, height, "oak_shadow")
    for side in (-1, 1):
        edge = side*(width*.5-.10)
        block("Low side wall", edge, midpoint, .13, .20, depth, .26, "flagstone", .045)
        block("Dressed coping", edge, midpoint, .284, .24, depth, .073, "oak", .025)
        width_side = width*.5-.64
        block("Cutaway entrance", side*(.64+width_side*.5), front, .13, width_side, .25, .26,
              "cut_stone", .038)


def book(x, z, y, shade="quilt", size=.28):
    block("Paper block", x, z, y, size*.91, size*.72, .052, "paper", .009)
    for offset in (-.03, .03):
        block("Leather cover", x, z, y+offset, size, size*.79, .019, shade, .007)
    block("Spine", x-size*.46, z, y, .031, size*.80, .074, shade, .009)


def pot(x, z, y, shade, scale=1):
    post("Pot foot", x, z, y, y+.033*scale, .086*scale, .093*scale, shade)
    oval("Thrown clay", x, z, y+.105*scale, .12*scale,.116*scale,.11*scale,shade)
    post("Neck", x,z,y+.159*scale,y+.212*scale,.067*scale,.079*scale,shade)
    ring("Turned lip", center(x,z,y+.212*scale), .067*scale,.015*scale,shade)
    post("Pot interior",x,z,y+.195*scale,y+.202*scale,.060*scale,.060*scale,"soot")


def table(x, z, width, depth, *, height=.81):
    for side in (-1, 1):
        for row in (-1, 1):
            leg = block("Tapered trestle", x+side*(width*.5-.105), z+row*(depth*.5-.11),
                        height*.44, .116, .126, height*.88, "oak_shadow")
            leg.rotation_euler.y = .043*-side
        block("Trestle rail", x+side*(width*.5-.095), z, height*.41, .125, depth*.92, .081, "oak")
    block("Cross stretcher", x,z,height*.40,width*.91,.10,.095,"oak_shadow")
    for index in range(3):
        block("Tabletop plank", x,z+(index-1)*depth/3,height-.05,width+(.027 if index==1 else 0),
              depth/3-.007,.106,"oak_edge" if index%2 else "oak",.022)


def bench(x,z,width,depth=.35):
    block("Bench seat",x,z,.405,width,depth,.105,"oak_edge",.035)
    for side in (-1,1):
        block("Wide foot",x+side*(width*.5-.105),z,.175,.13,depth*.89,.35,"oak_shadow")
    block("Bench brace",x,z,.22,width*.85,.089,.071,"oak")


def cabinet(x,z,width,depth=.35, *, height=.74):
    block("Cabinet carcass",x,z,height*.47,width,depth,height*.93,"oak_shadow")
    block("Moulded top",x,z,height,width+.07,depth+.055,.10,"oak_edge")
    for side in (-1,1):
        block("Fielded door",x+side*width*.25,z+depth*.52,height*.52,width*.44,.052,height*.66,"oak",.018)
        oval("Drawer pull",x+side*width*.12,z+depth*.62,height*.57,.030,.026,.030,"gold")
        for offset in (-1,1):
            block("Inset panel",x+side*width*.25,z+depth*.56,height*(.51+offset*.23),width*.34,
                  .025,.039,"oak_edge",.007)


def runner(x,z,width,depth,shade):
    block("Fringed runner",x,z,.012,width,depth,.026,shade,.011)
    for side in (-1,1):
        block("Woven border",x+side*(width*.5-.069),z,.027,.025,depth*.92,.007,"gold",.002)
    for row in range(4):
        for side in (-1,1):
            diamond = block("Woven diamond",x+side*width*.16,z+(row-1.5)*depth*.22,.027,
                            .064,.064,.007,"linen_cream",.002)
            diamond.rotation_euler.z = pi/4


def bed(x,z,width,depth,shade):
    for side in (-1,1):
        for row in (-1,1):
            block("Bedpost",x+side*width*.47,z+row*depth*.46,.31,.126,.126,.62,"oak_shadow",.029)
    block("Frame",x,z,.378,width,depth,.18,"oak")
    block("Headboard",x,z-depth*.47,.659,width+.08,.14,.52,"oak_shadow",.045)
    block("Mattress",x,z,.515,width*.94,depth*.92,.201,"linen_cream",.079)
    for i in range(4):
        block("Quilt panel",x,z+depth*(.31-i*.17),.641,width*.93,depth*.18,.103,shade,.038)
    for side in (-1,1):
        block("Quilt stitch",x+side*width*.37,z+depth*.058,.697,.028,depth*.63,.009,"gold",.003)
    block("Pillow",x,z-depth*.34,.647,width*.65,.31,.161,"linen_cream",.071)


def lantern(warm=True):
    block("Iron wall bracket", 0, -.13, -.04, .11,.13,.32,"anvil_iron")
    spans("Hook", (0,-.13,.13),(0,0,.19), .022,.015,"tin")
    post("Lamp foot",0,0,-.169,-.108,.124,.113,"anvil_iron")
    post("Lamp roof",0,0,.102,.18,.137,.038,"anvil_iron")
    oval("Glass",0,0,0,.096,.095,.124,"gold_ember" if warm else "ice_flame")
    for index in range(4):
        angle = pi*.25+index*pi*.5
        x,z = .101*cos(angle),.101*sin(angle)
        post("Lamp grille",x,z,-.118,.111,.013,.013,"anvil_iron")


def fire(x,z,y,warm=True,scale=1.0):
    rng = Random(37)
    for index in range(13):
        offset_x, offset_z = rng.uniform(-.30,.30)*scale, rng.uniform(-.17,.17)*scale
        oval("Live coal",x+offset_x,z+offset_z,y, .067*scale,.059*scale,.037*scale,
             "red_ember" if warm else "blue_flame")
    for i in range(5):
        offset = (i-2)*.092*scale
        flame = oval("Feathered flame",x+offset,z,y+.11*scale,.060*scale,.060*scale,
                     (.13+.021*(i%3))*scale,"gold_ember" if warm else "ice_flame")
        flame.rotation_euler.y = .24*sin(i*2)


def forge():
    x,z = -2.28,-3.28
    block("Hearth plinth",x,z,.13,1.28,.99,.26,"flagstone",.055)
    block("Firebrick apron",x,z+.11,.35,1.13,.76,.22,"brick")
    block("Recessed firebox",x,z-.33,.73,.85,.14,.76,"soot",.03)
    for side in (-1,1):
        for row in range(3):
            block("Firebrick pier",x+side*(.48+.018*(row%2)),z,.46+row*.169,
                  .247,.82,.16,"brick_light" if (row+side)%3 else "brick",.025)
    for i in range(9):
        angle = pi*(i+.5)/9
        arch = block("Hearth voussoir",x+.462*cos(angle),z+.37,.79+.31*sin(angle),
                     .19,.21,.17,"brick_light" if i%3 else "cut_stone",.025)
        arch.rotation_euler.y = -angle
    block("Forge mantel",x,z-.02,1.179,1.23,.91,.138,"flagstone",.047)
    for row in range(4):
        for side in (-1,1):
            block("Chimney brick",x+side*(.145+.026*(row%2)),z-.19,1.318+row*.15,
                  .34,.46,.145,"brick_light" if (row+side)%3 else "brick")
    block("Chimney crown",x,z-.19,1.89,.79,.61,.134,"cut_stone",.04)
    block("Open flue",x,z-.19,1.964,.49,.36,.029,"soot",.010)
    fire(x,z+.24,.50)
    for dx in (-.30,-.10,.10,.30):
        spans("Grate rod",(x+dx,z+.38,.452),(x+dx,z-.21,.44),.018,.018,"anvil_iron")
    anvil(x+.57, -2.07)

    # The air pipe links the leather bellows to the side of the firebox.
    table(x+1.05,-3.77,.90,.63,height=.57)
    for level in range(4):
        oval("Bellows leather fold",x+1.07,-3.77,.64+level*.053,.345-.02*level,.221,.062,"hide")
    cover = oval("Bellows top",x+1.07,-3.77,.84,.345,.225,.044,"oak_edge")
    cover.rotation_euler.y = -.18
    oval("Bellows bottom",x+1.07,-3.77,.621,.37,.235,.045,"oak_shadow")
    spans("Brass nozzle",(x+.76,-3.73,.68),(x+.41,-3.65,.65),.072,.031,"gold")
    spans("Bellows lever",(x+.95,-3.77,.87),(x+1.47,-3.74,1.12),.041,.031,"oak")
    spans("Lever handle",(x+1.465,-3.88,1.12),(x+1.445,-3.65,1.12),.043,.043,"oak_shadow")
    cabinet(2.89,-3.76,1.06,height=.62)
    for i in range(3):
        block("Iron stock",2.62+i*.26,-3.76,.71,.083,.31,.082,"anvil_iron",.013)
    cabinet(-2.62,-7.05,1.63,.47,height=.92)
    cabinet(2.64,-7.05,1.57,.47,height=.93)
    bucket(-3.77,-1.62,.24)


def anvil(x, z):
    post("Split stump", x, z, 0, .54, .279, .303, "oak_shadow")
    post("Stump top", x, z, .48, .546, .305, .303, "oak_edge")
    for y in (.099, .431):
        ring("Stump band", center(x, z, y), .286, .022, "anvil_iron")
    block("Anvil foot", x, z, .573, .52, .32, .10, "anvil_iron", .036)
    block("Anvil waist", x+.05, z, .666, .28, .23, .163, "anvil_iron", .032)
    block("Anvil heel", x+.13, z, .781, .51, .341, .14, "anvil_iron", .04)
    block("Hammered face", x+.12, z, .858, .49, .32, .046, "polished", .016)
    rings = [(-.70, .028, .743, .014), (-.505, .084, .756, .049), (-.11, .144, .764, .068)]
    vertices = [center(x+dx, z+dz, y) for dx, width, y, thick in rings
                for dz, y in [(-width,y), (0,y+thick), (width,y), (0,y-thick*.61)]]
    sides = [(ring*4+j, ring*4+(j+1)%4, (ring+1)*4+(j+1)%4, (ring+1)*4+j)
             for ring in range(2) for j in range(4)]
    horn = mesh("Tapered anvil horn", vertices, [(3,2,1,0), *sides, (8,9,10,11)], "anvil_iron", flat=True)
    bpy.context.view_layer.objects.active = horn
    horn.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    block("Hardy hole", x+.309, z-.01, .883, .061, .066, .010, "soot", .006)
    spans("Tongs handle", (x+.04,z-.04,.90), (x+.32,z-.20,.92), .022, .016, "oak_shadow")
    block("Tongs jaws", x-.036, z, .90, .181, .092, .045, "polished", .015)


def tavern_ground():
    bucket(-2.86, -2.82, .23)


def tavern_upper():
    # Match the stair opening in Town and the route in campaign_map.
    for x0, x1, z0, z1 in (
        (-5.90, 5.90, -8.57, -5.20),
        (-5.90, 5.90, -1.07, -.69),
        (-5.90, -5.47, -5.20, -1.07),
        (-4.01, 5.90, -5.20, -1.07),
    ):
        x, z = (x0+x1)*.5, (z0+z1)*.5
        width, depth = x1-x0, z1-z0
        block("Joist deck", x, z, -.115, width, depth, .11, "floor_seam", .006)
        planks(x, z, width, depth)

    # Furnish the two bedrooms and leave an open aisle to each bed.
    for x, quilt in ((-4.88, "quilt_red"), (-2.79, "quilt_green"), (-.75, "quilt_violet"),
                     (2.98, "quilt"), (4.75, "quilt_red")):
        bed(x, -7.46, 1.05, 1.89, quilt)
    cabinet(1.07, -8.26, .97)
    cabinet(5.04, -4.83, 1.13)
    cabinet(-2.96, -8.34, .85)
    block("Bedside stand", 3.88, -7.93, .335, .51, .48, .67, "oak", .036)
    pot(3.88, -7.93, .675, "terracotta", .63)
    for x in (-2.62, .59, 3.79):
        runner(x, -5.73, 2.72, .48, "quilt_red")
    runner(2.08, -7.15, .49, 1.60, "quilt_green")
    runner(1.39, -2.61, 3.55, 1.84, "quilt_green")
    table(1.48, -2.69, 1.22, .70)
    bench(1.48, -3.41, 1.45)
    bench(1.48, -2.00, 1.45)
    pot(1.77, -2.76, .81, "terracotta", .81)
    book(1.18, -2.60, .81)
    cabinet(4.53, -3.17, 1.44, .44, height=1.06)
    bucket(5.19, -1.41, .33)
    bucket(5.27, -2.36, .29)
    block("Linen chest", 4.70, -1.21, .31, .68, .48, .62, "oak", .038)
    block("Linen chest lid", 4.70, -1.21, .64, .73, .52, .115, "oak_edge", .036)
    block("Linen chest lock", 4.70, -.955, .52, .10, .027, .088, "anvil_iron", .012)

    # The long sides and near edge of the well are fenced. The north landing stays open.
    for x in (-5.51, -3.97):
        block("Stair well edge beam", x, -3.135, -.08, .14, 4.23, .22, "oak_shadow", .017)
        block("Landing handrail", x, -3.135, .94, .125, 4.24, .094, "oak_edge", .028)
        for index in range(14):
            z = -1.07 - index*(4.13/13)
            thick = index in (0, 13)
            block("Newel" if thick else "Square baluster", x, z, .45, .14 if thick else .072,
                  .14 if thick else .072, .90, "oak", .018)
            if thick:
                block("Newel cap", x, z, .99, .17, .17, .075, "oak_edge", .029)
    block("Stair well end rail", -4.74, -1.07, .94, 1.58, .125, .094, "oak_edge", .026)
    for index in range(1, 5):
        block("End baluster", -5.51+index*.308, -1.07, .45, .072, .072, .90, "oak", .016)


def tavern_stairs():
    x, foot, top, rise, count = -4.74, -1.15, -5.20, 2.35, 14
    tread, riser = (foot-top)/count, rise/count
    for index in range(count):
        z = foot - (index+.5)*tread
        height = (index+1)*riser
        block("Rounded oak tread", x, z+.009, height-.040, 1.29, tread+.029, .080,
              "oak_edge" if index%3 == 0 else "oak", .024)
        block("Closed stair riser", x, z+tread*.414, height-.123, 1.24, .070, .147,
              "oak_shadow", .011)
    for offset in (-.53, .53):
        spans("Long stair stringer", (x+offset, foot+.01, .025),
              (x+offset, top-.05, 2.15), .092, .092, "oak_shadow")
    block("Landing support", x-.51, top+.13, 1.11, .19, .22, 2.22, "oak_shadow", .017)
    block("Landing support", x+.51, top+.13, 1.11, .19, .22, 2.22, "oak_shadow", .017)
    for side in (-1, 1):
        rail_x = x+side*.606
        spans("Polished banister", (rail_x, foot+.04, .94),
              (rail_x, top+.03, rise+.94), .061, .054, "oak_edge")
        for index in range(0, count+1):
            fraction = index/count
            z = foot - fraction*(foot-top)
            height = fraction*rise
            thick = index in (0, count)
            block("Stair newel" if thick else "Stair spindle", rail_x, z, height+.46,
                  .12 if thick else .055, .12 if thick else .055, .92, "oak", .015)
            if thick:
                block("Stair newel cap", rail_x, z, height+.98, .152, .152, .080, "oak_edge", .024)


def bucket(x, z, radius):
    sides = 14
    rings = ((0, .86), (.285, 1.0), (.285, .89), (.042, .77))
    vertices = [center(x + radius*r*cos(i*tau/sides), z - radius*r*sin(i*tau/sides), height)
                for height, r in rings for i in range(sides)]
    faces = []
    for row in range(len(rings) - 1):
        for i in range(sides):
            a, b = row*sides + i, row*sides + (i+1) % sides
            faces.append((a, b, b+sides, a+sides))
    staves = mesh("Open staved bucket", vertices, faces, "oak", flat=True)
    staves.data.materials.append(material("oak_shadow"))
    for face in staves.data.polygons:
        face.material_index = int(face.index % sides % 4 == 0)
    post("Bucket bottom", x, z, .024, .043, radius*.81, radius*.80, "oak_shadow")
    bpy.ops.mesh.primitive_circle_add(vertices=sides, radius=radius*.871, fill_type="NGON",
                                      location=center(x, z, .242))
    name_and_finish(bpy.context.object, "Water inside bucket", "bucket_water", None)
    for y, ring_scale in ((.065, .90), (.271, .998)):
        ring("Tub hoop", center(x, z, y), radius*ring_scale, .016, "tin")


def hospital():
    # The central aisle stays open between the front door and the wide ward entry.
    runner(0, -2.62, 1.38, 3.34, "quilt_green")
    runner(0, -6.08, 1.38, 2.37, "quilt_green")
    bench(-3.11, -1.31, 1.78)
    bed(-2.82, -3.23, .98, 1.96, "quilt")
    table(-1.83, -4.18, .53, .41, height=.64)
    pot(-1.83, -4.18, .65, "tin", .73)
    table(3.13, -2.72, 1.70, .69)
    book(2.51, -2.66, .82, "quilt_red", .31)
    for x, shade in ((2.94, "linen_cream"), (3.27, "quilt"), (3.64, "terracotta")):
        pot(x, -2.80, .82, shade, .81)
    cabinet(3.30, -4.11, 1.53, .47, height=.94)
    for i, shade in enumerate(("terracotta", "quilt", "linen_cream", "tin")):
        pot(2.80+i*.33, -4.12, .99, shade, .76)
    for x, shade in ((-3.39, "quilt"), (-1.76, "quilt_green"), (1.76, "quilt_green"), (3.39, "quilt")):
        bed(x, -6.33, .97, 1.93, shade)
    for x in (-3.50, 3.50):
        bucket(x, -5.09, .20)


def cottage(kind):
    index = int(kind[-1]) - 1
    shade = ["quilt_violet", "quilt_red", "quilt_green", "quilt"][index]
    # One bedroom behind the partition, one living area by the front door.
    bed(-1.86, -5.30, .97, 1.87, shade)
    cabinet(2.12, -6.17, 1.16, .42, height=.91)
    runner(0, -2.05, 1.18, 2.27, shade)
    table(2.06, -2.53, 1.24, .76)
    bench(2.06, -1.89, 1.27)
    book(2.23, -2.56, .81, shade)
    pot(1.68, -2.56, .82, "terracotta")
    cabinet(-2.39, -2.76, .91, .40, height=.82)
    if index == 0:
        book(-2.39, -2.76, .91, "quilt_violet", .36)
        book(-2.43, -2.76, .99, "quilt_red")
    elif index == 1:
        bucket(-1.65, -2.92, .20)
    elif index == 2:
        spans("Broom handle", (-2.97, -2.89, .21), (-2.95, -3.15, 1.21), .028, .024, "oak")
        oval("Broom straw", -2.97, -2.89, .174, .105, .068, .18, "linen_cream")
    else:
        oval("Spare shield", -2.46, -2.87, 1.01, .24, .064, .27, "tin")
        oval("Shield boss", -2.46, -2.80, 1.02, .087, .041, .087, "gold")


def furnishings(kind):
    if kind == "smithy":
        forge()
    elif kind == "tavern":
        tavern_ground()
    elif kind == "hospital":
        hospital()
    elif kind in ("ferry","quarry_office"):
        table(-1.47,-3.04,1.24,.59)
        book(-1.45,-3.06,.83)
        bench(1.59,-3.55,1.06)
        if kind == "ferry":
            pot(-1.78,-3.09,.82,"water")
            for i in range(3):
                ring("Coiled rope",center(-1.94,-3.77,.056+i*.041),.17-i*.012,.027,"linen_cream")
        else:
            for i in range(3):
                block("Stone sample",-1.01-.13*i,-3.15,.85,.10,.12,.09,"flagstone")
            cabinet(1.67,-4.92,1.28,.43,height=.88)
    elif kind == "town_hall":
        table(-2.68,-3.51,1.67,.69)
        book(-2.48,-3.59,.82)
        book(-2.92,-3.47,.82,"quilt_red",.24)
        cabinet(-3.32,-2.30,1.18)
        bench(2.72,-2.30,1.38)
        runner(0,-2.61,1.26,3.51,"quilt_red")
        for x in (-2.85, 2.85):
            cabinet(x,-7.02,1.75,.46,height=1.0)
        table(1.92,-5.96,1.52,.66)
        book(1.92,-5.96,.81)
    elif kind == "temple":
        block("Altar foot",0,-6.69,.106,1.28,.62,.21,"flagstone",.06)
        block("Carved altar",0,-6.69,.50,1.03,.50,.70,"cut_stone",.071)
        block("Altar cap",0,-6.69,.875,1.36,.67,.14,"flagstone",.055)
        seal = block("Altar seal",0,-6.421,.57,.21,.05,.21,"gold",.035)
        seal.rotation_euler.y = pi/4
        for x in (-.49,-.35,.35,.49):
            post("Altar candle",x,-6.60,.95,1.10,.043,.039,"linen_cream")
            oval("Candle flame",x,-6.60,1.13,.024,.021,.044,"gold_ember")
        for side in (-1,1):
            bench(side*2.49,-2.64,1.36)
            bench(side*2.49,-3.88,1.36)
            cabinet(side*2.47,-6.93,.87)
        runner(0,-2.74,1.15,3.59,"quilt")
        runner(0,-5.59,1.15,1.32,"quilt")
    elif kind.startswith("house_"):
        cottage(kind)


def dungeon_prop(kind):
    if kind in ("torch", "cold_torch"):
        post("Torch pedestal",0,0,0,.129,.25,.23,"flagstone")
        post("Weathered stem",0,0,.10,.60,.135,.103,"cut_stone")
        post("Brazier bowl",0,0,.55,.688,.13,.225,"anvil_iron")
        ring("Brazier rim",center(0,0,.681),.208,.025,"gold")
        fire(0,0,.68,kind=="torch",.63)
    elif kind == "crate":
        block("Cargo trunk",0,0,.235,.62,.59,.47,"oak_shadow",.042)
        for i in range(4):
            block("Lid plank",0,(i-1.5)*.145,.50,.65,.14,.074,"oak_edge",.017)
        for x in (-.22,.22):
            block("Iron strap",x,.30,.265,.061,.048,.52,"anvil_iron")
            oval("Strap nail",x,.331,.315,.022,.012,.022,"gold")
        pot(.167,-.118,.538,"terracotta",.77)
    elif kind == "pool":
        block("Stone wash basin",0,0,.045,.68,.68,.091,"cut_stone",.042)
        oval("Wet stone",0,0,.09,.26,.27,.021,"water")
        ring("Ripple",center(0,0,.108),.123,.009,"tin")
    elif kind == "altar":
        block("Plinth",0,0,.27,.50,.51,.54,"flagstone",.047)
        block("Carved cap",0,0,.552,.64,.64,.135,"cut_stone",.040)
        post("Carved seal",0,.33,.501,.609,.10,.10,"gold")
        book(0,-.016,.658,"quilt_red",.32)
    elif kind == "bastion":
        block("Weapon stand",0,0,.105,.56,.55,.21,"flagstone")
        for x in (-.21,.21):
            block("Oak upright",x,0,.68,.104,.16,1.13,"oak_shadow")
        for y in (.29,.94):
            block("Rack crossbar",0,.025,y,.53,.15,.091,"oak_edge")
        oval("Dented shield",0,.114,.70,.245,.076,.306,"brick_light")
        oval("Boss",0,.181,.71,.103,.061,.107,"gold")
        spans("Halberd",(-.175,-.03,.19),(.19,-.035,1.40),.027,.027,"oak")
        oval("Axe crest",.165,-.03,1.27,.131,.044,.12,"tin")
    elif kind == "foundry":
        block("Basin stone",0,0,.26,.70,.69,.52,"brick",.06)
        block("Crucible rim",0,0,.54,.74,.69,.13,"anvil_iron",.05)
        oval("Molten slag",0,0,.613,.269,.254,.035,"red_ember")
        for i in range(4):
            block("Grate",0,(i-1.5)*.15,.65,.67,.049,.059,"anvil_iron")
    elif kind == "depths":
        block("Cluster bed",0,0,.066,.58,.52,.15,"slate",.065)
        for i in range(4):
            x,z = (i-1.5)*.124, (.08 if i%2 else -.091)
            y,h = .11,.30+.107*(i%3)
            bpy.ops.mesh.primitive_cone_add(vertices=5,radius1=.10,radius2=.039,
                                           depth=h, location=center(x,z,y+h*.50))
            crystal = name_and_finish(bpy.context.object,"Salt crystal","blue_flame" if i%2 else "ice_flame",None)
            crystal.rotation_euler.y = .25*(i-1.5)
            cylinder("Facet tip",center(x+(i-1.5)*.044,z,y+h*.97),center(x+(i-1.5)*.061,z,y+h+.09),
                     .056,.003,"ice_flame")


def portal():
    block("Portal step",0,-.49,.102,2.72,1.34,.20,"flagstone",.064)
    block("Portal threshold",0,-.80,.22,2.56,.92,.23,"cut_stone",.051)
    block("Shadowed entry",0,-1.43,1.18,2.10,.21,2.04,"soot",.046)
    for side in (-1,1):
        for i in range(4):
            block("Portal pier",side*1.135,-1.12,.39+i*.408,.40,.56,.397,
                  "flagstone" if i%2 else "cut_stone",.048)
    for i in range(11):
        angle = pi*(i+.5)/11
        stone = block("Portal voussoir",1.129*cos(angle),-1.12,1.79+1.04*sin(angle),.363,.54,.405,
                      "cut_stone" if i%3 else "flagstone",.046)
        stone.rotation_euler.y = -angle
    oval("Portal keystone",0,-.796,2.86,.113,.055,.128,"blue_flame")


def guild_board():
    block("Board backing",0,0,1.47,3.10,.21,1.65,"oak",.067)
    for side in (-1,1):
        block("Board post",side*1.44,-.056,1.01,.19,.27,2.02,"oak_shadow",.037)
        block("Pinned parchment",side*.74,.117,1.48,1.29,.039,1.41,"paper",.017)
        block("Rule",side*.74,.145,1.53,1.11,.014,.024,"oak_edge",.004)
        for x in (.25,1.22):
            oval("Tack",side*x,.149,2.09,.027,.012,.030,"gold")


def guild_fixture(kind):
    if kind == "seated_table":
        table(0,0,2.33,1.02,height=.86)
        bench(0,.86,2.02)
        book(.64,-.10,.91)
        for x in (-.88,.91):
            pot(x,-.06,.86,"terracotta",.73)
    elif kind == "guild_table":
        table(0,0,1,1,height=.885)
        book(-.18,.06,.92)
        pot(.31,-.08,.885,"terracotta",.52)
    elif kind == "guild_bench":
        bench(0,0,1,1)
    elif kind == "guild_trophies":
        table(0,0,1,1,height=.885)
        block("Display cloth",0,0,.894,.92,.89,.023,"quilt_red")
        for i in range(3):
            x = (i-1)*.293
            block("Trophy foot",x,0,.951,.176,.35,.073,"oak_shadow")
            if i == 1:
                post("Trophy stem",x,0,.98,1.18,.035,.028,"gold")
                post("Trophy cup",x,0,1.13,1.26,.06,.096,"gold")
                ring("Cup rim",center(x,0,1.26),.093,.012,"polished")
            else:
                oval("Ceremonial shield",x,0,1.15,.115,.08,.185,"quilt_red" if i else "quilt")
                oval("Shield boss",x,.067,1.16,.041,.023,.048,"gold")
    elif kind == "guild_archives":
        for x in (-.453,.453):
            block("Shelf upright",x,0,.955,.093,1,1.91,"oak_shadow")
        for i in range(4):
            y = .13+i*.44
            block("Shelf plank",0,0,y,1,.94,.096,"oak")
            for index in range(6):
                x = (index-2.5)*.135
                shade = ["quilt","quilt_red","quilt_violet","quilt_green"][(i+index)%4]
                height = .25+.03*(index%3)
                volume = block("Guild ledger",x,-.041,y+.044+height*.50,.102,.54,height,shade,.014)
                volume.rotation_euler.y = .05*sin(index*2+i)
    elif kind == "guild_equipment":
        cabinet(0,0,.94,.95,height=1)
        oval("Marshal helmet",0,0,1.16,.20,.32,.16,"anvil_iron")
        oval("Helmet brim",0,.064,1.072,.22,.4,.061,"gold")
    elif kind == "guild_banner":
        block("Banner base",0,0,.066,.91,.94,.13,"oak")
        post("Banner pole",0,0,0,2.30,.061,.054,"oak_shadow")
        block("Banner rod",0,.09,2.24,.95,.092,.07,"oak_edge")
        block("Banner cloth",0,.14,1.81,.86,.059,.86,"quilt_red",.021)
        device = block("Embroidered seal",0,.186,1.84,.245,.032,.245,"gold",.027)
        device.rotation_euler.y = pi/4
    elif kind == "kennel":
        runner(0,0,1.23,.87,"quilt_green")
        for x in (-.23,.23):
            post("Feeding bowl",x,-.31,0,.165,.116,.133,"terracotta")
            ring("Feeding bowl rim",center(x,-.31,.155),.121,.018,"gold")


def build_room(kind):
    width, depth, _ = TOWN_BUILDINGS[kind]
    clear()
    room_shell(kind, width, depth)
    furnishings(kind)
    export(kind)


def build():
    for kind in TOWN_BUILDINGS:
        build_room(kind)
    for name, builder in (("lantern",lantern),("tavern_upper",tavern_upper),("tavern_stairs",tavern_stairs),
                          ("portal",portal),("guild_board",guild_board)):
        clear()
        builder()
        export(name)
    for kind in ("torch","cold_torch","crate","pool","altar","bastion","foundry","depths"):
        clear()
        dungeon_prop(kind)
        export(kind)
    for kind in ("seated_table","guild_table","guild_bench","guild_trophies","guild_archives","guild_equipment",
                 "guild_banner","kennel"):
        clear()
        guild_fixture(kind)
        export(kind)
    clear()
    block("Fog ground",0,0,0,1,1,1,"slate",.014)
    export("fog_module",single=True)
    clear()
    for x,z,y in ((-.23,.18,-.08),(.26,.20,-.05),(-.09,-.21,.04)):
        oval("Split rubble",x,z,y,.28,.26,.36,"slate")
    export("rubble_module")
    clear()
    for i in range(3):
        tip = oval("Moss frond",(i-1)*.25,.03*sin(i*2),0,.12,.42,.32,"moss")
        tip.rotation_euler.z = (i-1)*.41
    export("moss_module")


if __name__ == "__main__":
    if "--" not in sys.argv:
        build()
    else:
        for name in sys.argv[sys.argv.index("--") + 1:]:
            if name in {"tavern_upper", "tavern_stairs"}:
                clear()
                {"tavern_upper": tavern_upper, "tavern_stairs": tavern_stairs}[name]()
                export(name)
            else:
                build_room(name)
