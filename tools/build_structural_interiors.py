"""Build the textured room structure kit and archive furnishings in Blender."""

from math import cos, sin, tau
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_interior_assets import (
    MATERIALS, WOOD, block, book, cabinet, center, clear, export, mesh, oval, pot, spans,
)

MATERIALS.update({
    "oak_end": (.37, .159, .064),
    "soffit_plank": (.32, .149, .066),
    "linen_tie": (.43, .23, .10),
    "wax_seal": (.39, .058, .029),
    "dust_thread": (.63, .57, .46),
})
WOOD.update({"oak_end", "soffit_plank"})


def rings(name, outlines, levels, shade):
    stride = len(outlines[0])
    coordinates = [center(x, z, y) for outline, y in zip(outlines, levels, strict=True) for x, z in outline]
    # Outlines are clockwise as seen from inside Blender's top view after the axes conversion.
    faces = [tuple(range(stride)), tuple(reversed(range((len(levels)-1)*stride, len(levels)*stride)))]
    for row in range(len(levels)-1):
        for col in range(stride):
            a, b = row*stride+col, row*stride+(col+1)%stride
            faces.append((b, a, a+stride, b+stride))
    return mesh(name, coordinates, faces, shade, flat=True)


def corner_shape(chips):
    a, b, c, d = chips
    return [(-.5+a,-.5), (.5-b,-.5), (.5,-.5+b), (.5,.5-c),
            (.5-c,.5), (-.5+d,.5), (-.5,.5-d), (-.5,-.5+a)]


def scaled(outline, scale=1.0, slide=0.0):
    return [(x * scale + slide, z * scale) for x, z in outline]


def plaster():
    edge = corner_shape((.048,.031,.039,.047))
    outlines = [scaled(edge,.974), edge, scaled(edge,.989), scaled(edge,.966)]
    rings("Trowelled lime-plaster panel", outlines, [-.5,-.477,.479,.5], "limewash")


def beam():
    outline = [
        (-.50,-.28), (-.437,-.5), (.430,-.5), (.50,-.31),
        (.50,.28), (.439,.50), (-.419,.50), (-.50,.26),
    ]
    # The dark, rubbed shoulders frame the lighter chamfered face.
    shoulder = scaled(outline,.967)
    rings("Lower beam shoulder", [shoulder,outline], [-.5,-.446], "oak_end")
    rings("Upper beam shoulder", [outline,shoulder], [.446,.5], "oak_end")
    rings("Adze-faced heartwood", [outline, outline], [-.447,.447], "oak")


def moulding():
    # Boards run along X. Bevels follow the raised center of the solid moulding.
    edge = corner_shape((.035,.026,.037,.043))
    outlines = [scaled(edge,.87), scaled(edge,.99), scaled(edge,.91), edge, scaled(edge,.90)]
    rings("Grooved oak cap", outlines, [-.5,-.36,-.08,.20,.5], "oak_edge")


def ceiling():
    block("Oak ceiling bedding", 0, 0, .194, 1.00, 1.00, .604, "oak_shadow", .014)
    for index in range(12):
        z = -.5+(index+.5)/12
        shade = ("soffit_plank", "oak", "oak_end")[(index*5)//3%3]
        block("Closed tongue-and-groove board",0,z,-.296,1.00,1/12-.0015,.403,shade,.005)
    for x in [-.34,.34]:
        for index in range(8):
            z = -.438+.125*index
            oval("Recessed peg end",x,z,-.493,.010,.012,.009,"oak_shadow")


def pantry_cupboard():
    cabinet(0,0,1.72,.54,height=.79)
    for x, shade, scale in [(-.53,"terracotta",.76),(-.31,"quilt_green",.58),(.59,"tin",.91)]:
        pot(x,-.03,.84,shade,scale)
    book(.19,.046,.86,"quilt_red",.29)
    block("Folded kitchen cloth",.22,-.114,.849,.44,.23,.024,"linen_cream",.009)
    for x in [-.74,.74]:
        block("Solid cupboard foot",x,.04,.059,.120,.38,.118,"oak_end",.014)


def masonry(style):
    if style == "ashlar":
        corners = (.076,.047,.093,.057)
        cuts = [(-.50,.93),(-.375,.99),(.33,1.0),(.5,.85)]
    elif style == "coping":
        corners = (.081,.064,.053,.109)
        cuts = [(-.5,.86),(-.33,.97),(.28,1.0),(.50,.86)]
    else:
        corners = (.067,.033,.050,.058)
        cuts = [(-.50,.92),(-.26,1.0),(.27,.99),(.50,.94)]
    outline = corner_shape(corners)
    sections = [scaled(outline,width, .012*sin(index*1.4)) for index, (_,width) in enumerate(cuts)]
    rings(f"Chiselled {style}", sections, [level for level, _ in cuts], "slate")


def folios():
    for x,z,angle,col,size in [(-.25,-.08,-.21,"quilt_red",.42),
                              (.12,.06,.37,"quilt",.52),(.36,-.22,-.26,"quilt_violet",.32)]:
        present = set(bpy.context.scene.objects)
        book(x,z,.060,col,size)
        pivot = Vector(center(x,z,.06))
        rotation = Matrix.Rotation(angle, 3, "Z")
        for obj in set(bpy.context.scene.objects) - present:
            obj.rotation_euler.z += angle
            obj.location = pivot + rotation @ (obj.location - pivot)
    for x,z in [(-.17,.21),(.26,-.13)]:
        leaf = block("Loose yellowed page",x,z,.016,.29,.43,.014,"paper",.007)
        leaf.rotation_euler.z = .21 if x > 0 else -.35


def scrolls():
    for x,z,y,turn in [(-.21,.08,.056,-.34), (.17,-.13,.063,.22), (.03,-.31,.043,.13)]:
        dx, dz = .28*cos(turn), .28*sin(turn)
        a, b = (x-dx,z-dz,y), (x+dx,z+dz,y)
        spans("Rolled parchment",a,b,.052,.046,"paper")
        spans("Linen tie", (x-dx*.095,z-dz*.095,y),(x+dx*.095,z+dz*.095,y),.056,.055,"linen_tie")
        oval("Old red wax knot",x,z,y+.05,.025,.032,.012,"wax_seal")
    scrap = block("Unrolled map edge",-.06,.26,.013,.45,.37,.013,"paper",.008)
    scrap.rotation_euler.z = .27


def fragments():
    for x,z,y,turn in [(-.23,-.14,.063,.33),(.24,.15,.062,-.38),(-.10,.26,.05,.19)]:
        block("Splintered book board",x,z,y,.32,.40,.048,"oak_end",.017).rotation_euler.z = turn
        block("Torn book cloth",x,z+.013,y+.025,.27,.34,.016,"quilt_red",.006).rotation_euler.z = turn
    block("Bent page bundle",.21,-.25,.093,.27,.32,.091,"paper",.019).rotation_euler.z = .38
    for x,z in [(-.38,.11),(.41,-.23)]:
        block("Loose clasp",x,z,.025,.084,.046,.027,"gold",.009)


def archive_web():
    hub = Vector((-.105,.042,.011))
    anchors = [(-.46,0,.33),(-.15,-.02,.33),(.136,.005,.30),(.43,-.01,.19),(.49,0,-.05),
               (.36,.026,-.24),(.11,-.011,-.31),(-.18,0,-.32),(-.46,.01,-.22)]
    radii = [Vector(point) for point in anchors]
    for point in radii:
        spans("Dusty radial strand",hub,point,.0053,.0038,"dust_thread")
    for ring_index, level in enumerate((.26,.48,.70,.89)):
        for index, (first, second) in enumerate(zip(radii, radii[1:])):
            if (ring_index * 3 + index) % 8 == 4:
                continue
            a = hub.lerp(first,level-.026*sin(index*2.2))
            b = hub.lerp(second,level+.024*cos(index*1.8))
            sag = (a+b)*.5 + Vector((0,.019+.01*ring_index,-.020))
            spans("Sagging web thread",a,sag,.0039,.0038,"dust_thread")
            spans("Sagging web thread",sag,b,.0038,.0038,"dust_thread")


MODELS = {
    "room_plaster_panel": plaster,
    "room_timber_beam": beam,
    "room_coping": moulding,
    "room_ceiling_boards": ceiling,
    "tavern_pantry": pantry_cupboard,
    "crypt_ashlar": lambda: masonry("ashlar"),
    "crypt_coping": lambda: masonry("coping"),
    "crypt_paving": lambda: masonry("paving"),
    "archive_fallen_folios": folios,
    "archive_rolled_parchment": scrolls,
    "archive_damaged_bindings": fragments,
    "archive_corner_web": archive_web,
}


if __name__ == "__main__":
    selected = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else MODELS
    for name in selected:
        clear()
        MODELS[name]()
        export(name)
