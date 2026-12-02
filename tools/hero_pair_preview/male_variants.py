"""Male customization shapes in the fitting model's original normalized coordinates."""

from dataclasses import dataclass
from math import cos, exp, sin, tau

from mathutils import Vector

from geometry import smoothstep


FACES = {
    0: "Спокойное",
    1: "Удлинённое",
    2: "Широкое",
    3: "Суровое",
    4: "Горбинка",
    5: "Мягкое",
    6: "Высокие скулы",
    7: "Курносое",
    8: "Зрелое",
    9: "Хитрое",
}

HAIRSTYLES = {
    0: "Короткие",
    1: "Без волос",
    2: "Длинные волны",
    3: "Высокий зачёс",
    4: "Косой пробор",
    5: "Ёжик",
    6: "Пучок",
    7: "Низкий хвост",
    8: "Кудри",
    9: "Две косы",
}


@dataclass(frozen=True)
class FaceShape:
    jaw_width: float = 0
    chin_length: float = 0
    chin_depth: float = 0
    cheek_depth: float = 0
    nose_width: float = 0
    nose_depth: float = 0
    nose_lift: float = 0
    bridge_depth: float = 0
    eye_open: float = 0
    brow: float = 0
    smile: float = 0
    crooked: float = 0


FACE_SHAPES = {
    1: FaceShape(jaw_width=-.38, chin_length=.022, chin_depth=.007,
                 cheek_depth=-.008, nose_width=-.34, nose_depth=.009),
    2: FaceShape(jaw_width=.35, chin_length=.005, chin_depth=.017,
                 cheek_depth=.006, nose_width=.40, nose_depth=-.007),
    3: FaceShape(jaw_width=.16, chin_depth=.007, nose_width=.10,
                 eye_open=-.26, brow=-.011, smile=-.016),
    4: FaceShape(jaw_width=-.24, chin_length=.014, nose_width=-.25,
                 nose_depth=.018, nose_lift=-.014, bridge_depth=.023, brow=-.004),
    5: FaceShape(jaw_width=.14, chin_length=-.009, chin_depth=-.008,
                 cheek_depth=.017, nose_width=-.10, nose_depth=-.009,
                 eye_open=.44, brow=.007, smile=.009),
    6: FaceShape(jaw_width=-.30, chin_length=.012, cheek_depth=.020,
                 nose_width=-.17, nose_depth=-.004, bridge_depth=.009, eye_open=-.12),
    7: FaceShape(jaw_width=.04, chin_length=-.017, chin_depth=-.006,
                 cheek_depth=.009, nose_width=.19, nose_depth=-.014,
                 nose_lift=.014, smile=.006),
    8: FaceShape(jaw_width=.24, chin_length=.025, chin_depth=.017,
                 cheek_depth=-.018, bridge_depth=.012, eye_open=-.36, brow=-.008),
    9: FaceShape(jaw_width=-.05, chin_depth=.004, nose_depth=.004,
                 eye_open=.11, brow=.007, smile=.008, crooked=.011),
}


def _oval(x, y, z, center, spread):
    dx, dy, dz = x - center[0], y - center[1], z - center[2]
    return exp(-((dx / spread[0])**2 + (dy / spread[1])**2 + (dz / spread[2])**2))


def transform_face(point, face_id):
    """Deform the face while leaving its UVs, attachment line, and rig in place."""
    x, y, z = point
    if face_id == 0 or not .782 < z < .973 or y >= .015:
        return Vector(point)
    shape = FACE_SHAPES[face_id]
    attachment_fade = smoothstep(.782, .813, z) * (1 - smoothstep(.947, .973, z))
    attachment_fade *= 1 - smoothstep(-.018, .015, y)
    if attachment_fade == 0:
        return Vector(point)

    jaw = _oval(x, y, z, (.005, -.047, .833), (.104, .060, .027))
    chin = _oval(x, y, z, (.009, -.077, .815), (.046, .047, .021))
    cheek = sum(_oval(x, y, z, (side, -.057, .870), (.023, .034, .020))
                for side in (-.057, .066))
    nose_center = .013
    nose = _oval(x, y, z, (nose_center, -.095, .878), (.029, .036, .023))
    bridge = _oval(x, y, z, (nose_center, -.072, .907), (.018, .039, .027))
    mouth_corner = sum(_oval(x, y, z, (side, -.073, .846), (.018, .032, .013))
                       for side in (-.028, .049))

    dx = shape.jaw_width * x * jaw + shape.nose_width * (x - nose_center) * nose
    dx += shape.crooked * nose
    dy = -shape.chin_depth * chin - shape.cheek_depth * cheek
    dy -= shape.nose_depth * nose + shape.bridge_depth * bridge
    dz = -shape.chin_length * (.65 * chin + .35 * jaw) + shape.nose_lift * nose
    dz += mouth_corner * (shape.smile + shape.crooked * (.5 if x > .01 else -1))
    for eye_x, eye_z in ((-.025, .903), (.047, .911)):
        eye = _oval(x, y, z, (eye_x, -.065, eye_z), (.024, .043, .018))
        brow = _oval(x, y, z, (eye_x, -.061, eye_z + .027), (.027, .049, .013))
        dz += shape.eye_open * (z - eye_z) * eye
        dz += shape.brow * brow + shape.crooked * brow * (.5 if eye_x > 0 else -.45)

    return Vector((x + dx * attachment_fade, y + dy * attachment_fade,
                   z + dz * attachment_fade))


def _knotted_braids():
    strands = []
    for side in (-1, 1):
        for strand in range(3):
            path = []
            for step in range(15):
                t = step / 14
                phase = tau * (3.0 * t + strand / 3)
                braid_width = .0063 * (1 - .52 * t)
                x = side * (.076 + .013 * sin(2.2 * t) + braid_width * cos(phase))
                y = -.010 - .065 * t + braid_width * sin(phase)
                z = .938 - .126 * t
                path.append((x, y, z, .0082 * (1 - .86 * t)))
            strands.append(tuple(path))
    return tuple(strands)


def _curl_tufts():
    paths = []
    for center_x, center_y, center_z in (
        (-.041, -.055, .989), (-.014, -.063, 1.005), (.018, -.064, 1.008),
        (.047, -.051, .990), (.066, -.025, .970), (-.066, -.025, .971),
    ):
        path = []
        for step in range(8):
            t = step / 7
            angle = tau * (.86 * t + .08)
            radius = .015 * (1 - .68 * t)
            path.append((center_x + radius * cos(angle), center_y - .007 * sin(tau * .5 * t),
                         center_z + radius * sin(angle), .007 * (1 - .75 * t)))
        paths.append(tuple(path))
    return tuple(paths)


HAIR_SHAPES = {
    0: dict(kind="cap", depth=.008, curl=.005, ridge=.003, locks=0,
            back_drop=.008, side_flare=.019, hairline=-.095, front_height=.055,
            sweep=.24, bands=9, tufts=(
                ((.044, -.021, 1.003, .002), (.018, -.040, 1.010, .010),
                 (-.019, -.049, 1.003, .010), (-.053, -.029, .980, .006),
                 (-.061, -.003, .965, .001)),
                ((.035, -.042, .996, .001), (.008, -.055, .998, .008),
                 (-.025, -.051, .992, .009), (-.053, -.037, .973, .006),
                 (-.058, -.010, .960, .001)),
            )),
    1: dict(kind="bald"),
    2: dict(kind="approved"),
    3: dict(kind="cap", depth=.019, curl=.008, ridge=.004, locks=0,
            back_drop=.002, side_flare=.004, hairline=-.15, front_height=-.16,
            sweep=.39, bands=7, tufts=(
                ((-.054,-.044,.984,.004),(-.027,-.065,1.015,.019),
                 (.013,-.064,1.039,.024),(.052,-.024,1.035,.020),(.047,.014,1.005,.003)),
                ((-.043,-.027,.996,.004),(-.015,-.046,1.031,.019),
                 (.031,-.035,1.046,.022),(.061,.002,1.032,.015),(.049,.031,1.002,.003)),
            )),
    4: dict(kind="cap", depth=.011, curl=.004, ridge=.003, locks=0,
            back_drop=.005, side_flare=.008, hairline=-.039, front_height=.095,
            sweep=-.56, bands=11, tufts=(
                ((.034,-.025,1.005,.002),(.015,-.051,1.004,.014),
                 (-.023,-.065,.989,.019),(-.055,-.074,.969,.016),(-.062,-.052,.944,.002)),
                ((.039,-.040,.995,.003),(.010,-.070,.990,.011),
                 (-.020,-.078,.978,.017),(-.049,-.078,.956,.012),(-.060,-.050,.940,.002)),
            )),
    5: dict(kind="cap", depth=.0038, curl=.0015, ridge=.001, locks=0,
            back_drop=0, side_flare=0, hairline=-.14, front_height=.01,
            sweep=.02, bands=25),
    6: dict(kind="cap", depth=.006, curl=.002, ridge=.002, locks=0,
            back_drop=0, side_flare=.002, hairline=-.094, front_height=-.14,
            sweep=.42, bands=13, tufts=(
                ((-.014, .038, .995, .005), (-.027, .052, 1.014, .017),
                 (-.013, .058, 1.029, .019), (.014, .057, 1.029, .019),
                 (.026, .049, 1.014, .016), (.012, .036, .995, .005)),
                ((.014, .040, .998, .004), (.020, .068, 1.012, .012),
                 (.006, .072, 1.026, .015), (-.015, .065, 1.025, .012),
                 (-.023, .059, 1.008, .006)),
            )),
    7: dict(kind="cap", depth=.009, curl=.003, ridge=.003, locks=0,
            back_drop=.010, side_flare=.005, hairline=-.07, front_height=-.108,
            sweep=.52, bands=12, tufts=(
                ((.001, .061, .941, .006), (.003, .080, .929, .012),
                 (.005, .099, .907, .017), (.008, .114, .878, .016),
                 (.009, .121, .844, .014), (.010, .123, .814, .009),
                 (.011, .123, .787, .002)),
                ((-.001, .062, .938, .004), (-.004, .091, .915, .009),
                 (-.006, .108, .890, .013), (-.009, .123, .863, .013),
                 (-.010, .128, .826, .008), (-.011, .127, .806, .002)),
            )),
    8: dict(kind="cap", depth=.012, curl=.015, ridge=.004, locks=0,
            back_drop=.015, side_flare=.10, hairline=.045, front_height=.054,
            sweep=-.15, bands=10, tufts=_curl_tufts()),
    9: dict(kind="cap", depth=.013, curl=.007, ridge=.003, locks=2,
            back_drop=.043, side_flare=.067, hairline=.040, front_height=.042,
            sweep=.17, bands=8, tufts=_knotted_braids()),
}


def hair_parameters(style_id):
    """Return crown settings and optional canonical paths for swept or tied strands."""
    return HAIR_SHAPES[style_id].copy()
