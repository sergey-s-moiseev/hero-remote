"""Build the guild's textured cutaway shell and removable roof in Blender."""
from math import cos, pi, sin, tau
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_environment_assets import MATERIALS, OUTPUT, PALETTE, box, cylinder, export, mesh, shaped_stone, timber

PALETTE.update({
    "roof_shadow": ((.12, .21, .23), (1, 1, 1)),
    "limestone": ((.53, .46, .34), (1, 1, 1)),
    "guild_glass": ((.28, .42, .36), (1, 1, 1)),
    "guild_cloth": ((.36, .10, .055), (1, 1, 1)),
    "brass_light": ((.72, .52, .22), (1, 1, 1)),
    "guild_floor": ((.34, .32, .285), (1.85, 1.85, 1)),
})
MATERIALS.update({name: value[0] for name, value in PALETTE.items()})


def radial(radius, angle, height):
    return radius * cos(angle), radius * sin(angle), height


def segment(name, start, end, inner_bottom, outer_bottom, inner_top, outer_top, base, top, shade):
    vertices = [radial(r, a, z) for z, radii in ((base, (inner_bottom, outer_bottom)),
                                                (top, (inner_top, outer_top)))
                for r in radii for a in (start, end)]
    faces = [(1, 3, 2, 0), (4, 6, 7, 5), (0, 2, 6, 4),
             (3, 1, 5, 7), (0, 4, 5, 1), (2, 3, 7, 6)]
    obj = mesh(name, vertices, faces, shade, flat=True)
    uv = obj.data.uv_layers.new().data
    for face in obj.data.polygons:
        for corner, index in enumerate(face.loop_indices):
            uv[index].uv = ((0, 1, 1, 0)[corner], (0, 0, 1, 1)[corner])
    return obj


def ashlar(row, height, radius, depth, *, cutaway=False, front_only=False):
    count = 48
    for index in range(count):
        angle = (index+.5*(row % 2))*tau/count
        if abs(angle-pi) < .17:
            continue
        front = sin(angle) < .06
        if (cutaway and row > 0 and front) or (front_only and not front):
            continue
        width = tau/count*.486
        material = ("limestone", "ashlar", "stone", "shale")[(index+row*5) % 4]
        segment("Weathered masonry", angle-width, angle+width, radius-depth, radius, radius-depth, radius,
                height, height+.40, material)


def entrance():
    for side in (-1, 1):
        for row in range(5):
            box("Limestone arch jamb", (-10.13, side*1.34, .26+row*.44), (.90, .56, .437),
                ("ashlar", "limestone", "stone")[(row+side)%3], bevel=.067)
        timber("Oak portico post", (-10.77, side*1.55, 0), (-10.77, side*1.53, 3.17), (.18, .19), "dark_wood")
        timber("Angled porch brace", (-10.77, side*1.55, 2.52), (-10.77, side*1.04, 3.18),
               (.13, .13), "oak")
        box("Guild pennant", (-10.60, side*1.72, 2.49), (.065, .40, .92), "guild_cloth", bevel=.035)
    for index in range(9):
        angle = (index+.5)*pi/9
        wedge = box("Deep arch voussoir", (-10.11, 1.30*cos(angle), 2.12+1.09*sin(angle)),
                    (.87, .51, .47), ("limestone", "ashlar", "stone")[index%3], bevel=.062)
        wedge.rotation_euler.x = angle-pi/2
    box("Entry nameplate", (-10.66, 0, 3.42), (.21, 3.40, .40), "dark_wood", bevel=.064)
    box("Brass entry tablet", (-10.78, 0, 3.42), (.07, 2.95, .27), "brass", bevel=.045)
    box("Stone threshold", (-10.23, 0, -.029), (2.14, 2.83, .10), "limestone", bevel=.035)


def shell():
    cylinder("Cobbled guild foundation", (0, 0, -.19), (0, 0, -.017), 10.52, 10.47, "grout")
    for row in range(4):
        ashlar(row, -.12+row*.412, 10.52, .58, cutaway=True)
    edges = 96
    vertices = [(0, 0, -.014), *(radial(10.35, index*tau/edges, -.014) for index in range(edges))]
    faces = [(0, index + 1, (index + 1) % edges + 1) for index in range(edges)]
    floor = mesh("Continuous worn limestone floor", vertices, faces, "guild_floor", flat=True)
    uv = floor.data.uv_layers.new().data
    for loop in floor.data.loops:
        x, y, _ = floor.data.vertices[loop.vertex_index].co
        uv[loop.index].uv = (.5 + x/21, .5 + y/21)
    cylinder("Compass medallion bed", (0, 0, -.058), (0, 0, -.007), 2.26, 2.26, "shale")
    for index in range(32):
        theta = index*tau/32
        segment("Brass medallion rim", theta-.093, theta+.093, 2.10, 2.25, 2.10, 2.25,
                -.023, -.003, "brass")
    for index in range(8):
        theta = index*tau/8
        size = 1.86 if index % 2 == 0 else 1.32
        obj = mesh("Inlaid compass", [radial(size, theta, -.001), radial(.52, theta+.45, -.001),
                                     radial(.22, theta+pi, -.001), radial(.52, theta-.45, -.001)],
                   [(0, 1, 2, 3)], "brass_light" if index % 2 == 0 else "roof_light", flat=True)
        uv = obj.data.uv_layers.new().data
        for loop in obj.data.loops:
            uv[loop.index].uv = (loop.index in (1, 2), loop.index in (2, 3))
    for x, y in ((-5, 4.7), (0, 7), (5, 4.7), (0, -5.8)):
        cylinder("Carved sandstone pillar base", (x, y, -.01), (x, y, .26), .39, .32, "limestone")
        timber("Heavy octagonal pillar", (x, y, .23), (x-.035, y+.022, 2.46), (.42, .42), "dark_wood")
        box("Oak collar", (x, y, 2.36), (.55, .55, .19), "oak", bevel=.052)
        box("Painted pillar capital", (x, y, 2.55), (.64, .62, .20), "roof_light", bevel=.043)
    entrance()


def turret_window(theta, z, radius, scale=1.0):
    # Openings are blind leaded windows in a mortared timber surround.
    for offset, material, width, height in ((0, "dark_wood", 1.0, 1.45), (.06, "guild_glass", .72, 1.14)):
        panel = box("Guild bay window", radial(radius+offset, theta, z), (.10, width*scale, height*scale), material,
                    bevel=.075)
        panel.rotation_euler.z = theta
    for offset in (-.18, .18):
        crossbar = box("Leaded window mullion", radial(radius+.13, theta+offset*scale/radius, z),
                       (.075, .054, 1.11*scale), "dark_wood", bevel=.018)
        crossbar.rotation_euler.z = theta
    sill = box("Carved limestone sill", radial(radius+.09, theta, z-.61*scale),
               (.24, 1.14*scale, .143*scale), "limestone", bevel=.038)
    sill.rotation_euler.z = theta


def porch_roof():
    for side in (-1, 1):
        timber("Porch gable fascia", (-11.70, 0, 4.31), (-11.70, side*1.77, 3.55),
               (.20, .23), "dark_wood")
        for row in range(6):
            y = side*(row+.5)*.29
            for column in range(6):
                tile = box("Entry canopy slate", (-11.59+column*.30, y, 4.27-.42*abs(y)),
                           (.33, .33, .11), ("roof_teal", "roof_light", "roof_shadow")[(row+column)%3],
                           bevel=.027)
                tile.rotation_euler.x = -side*.37
    timber("Porch ridge", (-11.80, 0, 4.35), (-9.72, 0, 4.35), (.16, .16), "oak")


def roof():
    porch_roof()
    for row in range(1, 4):
        ashlar(row, -.12+row*.412, 10.52, .58, front_only=True)
    for row in range(4):
        ashlar(row, 1.47 + row*.413, 10.53, .61)
    for index in range(12):
        theta = (index+.18)*tau/12
        if abs(theta-pi) < .25:
            continue
        a = radial(10.53, theta, 1.51)
        b = radial(10.53, theta, 3.31)
        timber("Mortised facade rib", a, b, (.17, .22), "dark_wood")
        if index % 3 != 0:
            turret_window(theta+.20, 2.20, 10.57)
    for i in range(56):
        theta = i*tau/56
        segment("Oak eave beam", theta-.055, theta+.055, 10.08, 10.95, 10.08, 10.91, 3.05, 3.36, "dark_wood")
    for row in range(10):
        low = 10.93 - row*.947
        high = low - 1.01
        z = 3.35 + row*.42 + .054*sin(row)
        count = max(14, round(low * 5.9))
        for index in range(count):
            theta = (index+.5*(row%2))*tau/count
            pitch = tau/count*.505
            shade = ("roof_teal", "roof_light", "roof_teal", "roof_shadow")[(index+row*3)%4]
            height = .026*sin(index*2.14+row)
            segment("Overlapping curved slate", theta-pitch, theta+pitch, low-.04, low+.06, high-.06, high,
                    z+height, z+.46+height, shade)
    cylinder("Cupola carved plinth", (0, 0, 7.44), (0, 0, 7.69), 1.65, 1.47, "limestone")
    cylinder("Timber cupola", (0, 0, 7.62), (0, 0, 8.79), 1.28, 1.22, "dark_wood")
    for index in range(8):
        turret_window(index*tau/8, 8.10, 1.22, .58)
    for i in range(16):
        theta = i*tau/16
        segment("Glazed cupola shingle", theta-.20, theta+.20, 1.45, 1.64, .13, .26,
                8.72, 9.67, "roof_teal" if i%2 else "roof_light")
    cylinder("Finial", (0, 0, 9.53), (0, 0, 10.33), .095, .033, "brass")
    shaped_stone("Gilded finial knob", (0, 0, 10.11), (.17, .17, .17), "brass_light", 10)


if __name__ == "__main__":
    OUTPUT.mkdir(parents=True, exist_ok=True)
    assets = {"guild-hall": shell, "guild-hall-roof": roof}
    names = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else assets
    for name in names:
        export(name, assets[name], OUTPUT, normalize=False)
