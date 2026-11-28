"""Female face shapes and hair silhouettes for the Hero Remote fitting room.

Work in the neutral sculpt's normalized Blender coordinates, with +Z up and
the face toward -Y. Face deformations leave the scalp and neck in place so
the same hairstyle and body can be fitted to every face.
"""

from dataclasses import dataclass
from math import cos, exp, sin, tau

from mathutils import Vector

FACES = {
    0: "Спокойное",
    1: "Округлое",
    2: "Угловатое",
    3: "Суровое",
    4: "Удлинённое",
    5: "Мягкое",
    6: "Скуластое",
    7: "Внимательное",
    8: "Самоуверенное",
    9: "Широкое",
}

HAIRSTYLES = {
    0: "Короткая",
    1: "Без волос",
    2: "Длинная волна",
    3: "Каре",
    4: "Косы",
    5: "Высокий хвост",
    6: "Пучок",
    7: "Косой пробор",
    8: "Кудри",
    9: "Прямые до плеч",
}


@dataclass(frozen=True)
class Face:
    jaw: float = 0
    chin: float = 0
    cheek_width: float = 0
    cheek_depth: float = 0
    nose_width: float = 0
    nose_depth: float = 0
    eyes: float = 0
    brow: float = 0
    smile: float = 0
    asymmetry: float = 0


# Widths are fractional scales and the other displacements use normalized height.
_SHAPES = {
    1: Face(jaw=.23, chin=.013, cheek_width=.16, cheek_depth=.008,
            nose_width=.09, nose_depth=-.006, eyes=.08, brow=.002, smile=.003),
    2: Face(jaw=.19, chin=-.012, cheek_width=-.10, cheek_depth=-.006,
            nose_width=-.20, nose_depth=.004, eyes=-.08, brow=-.002, smile=-.001),
    3: Face(jaw=.05, chin=-.003, cheek_width=-.09, cheek_depth=-.004,
            nose_width=.02, eyes=-.27, brow=-.011, smile=-.012),
    4: Face(jaw=-.20, chin=-.019, cheek_width=-.14, cheek_depth=-.006,
            nose_width=-.17, nose_depth=.020, eyes=-.12, brow=.003),
    5: Face(jaw=-.06, chin=.010, cheek_width=.09, cheek_depth=.004,
            nose_width=-.06, nose_depth=-.013, eyes=.25, brow=.006, smile=.010),
    6: Face(jaw=-.14, chin=-.006, cheek_width=.24, cheek_depth=.012,
            nose_width=-.09, nose_depth=.003, eyes=-.08, brow=.004, smile=-.002),
    7: Face(jaw=-.09, chin=-.002, cheek_width=-.13, cheek_depth=-.006,
            nose_width=-.09, nose_depth=-.004, eyes=.36, brow=.013, smile=.001),
    8: Face(jaw=-.04, chin=-.005, cheek_width=.02, cheek_depth=.004,
            nose_width=-.04, nose_depth=.006, eyes=-.12, brow=.004,
            smile=.004, asymmetry=.012),
    9: Face(jaw=.30, chin=.002, cheek_width=.08, cheek_depth=.011,
            nose_width=.24, nose_depth=.010, eyes=-.04, brow=-.002, smile=.002),
}


def _smoothstep(low, high, value):
    t = max(0.0, min(1.0, (value - low) / (high - low)))
    return t * t * (3 - 2 * t)


def _gaussian(value, center, width):
    return exp(-((value - center) / width) ** 2)


def transform_face(point, face_id):
    """Return a local morph of the approved face while retaining correspondence."""
    if face_id == 0:
        return Vector(point)

    shape = _SHAPES[face_id]
    x, y, z = point
    front = _smoothstep(.004, .054, -y)
    height = _smoothstep(.788, .814, z) * (1 - _smoothstep(.948, .972, z))
    sides = 1 - _smoothstep(.086, .115, abs(x))
    face = front * height * sides
    if not face:
        return Vector(point)

    horizontal = x - .005
    side = abs(horizontal)
    jaw = _gaussian(z, .821, .035)
    chin = _gaussian(z, .816, .029) * _gaussian(horizontal, 0, .047)
    cheek = _gaussian(z, .866, .027) * _gaussian(side, .056, .035)
    nose = _gaussian(horizontal, .006, .028) * _gaussian(z, .872, .028)
    mouth = _gaussian(z, .841, .014) * _gaussian(side, .027, .024)
    mouth_side = max(-1., min(1., horizontal / .034))

    eye_x, eye_z = (-.031, .894) if x < .005 else (.043, .901)
    eye = _gaussian(x, eye_x, .024) * _gaussian(z, eye_z, .030)
    brow = _gaussian(x, eye_x, .027) * _gaussian(z, eye_z + .034, .017)
    # Separate the directional expression from the symmetric bone structure.
    emphasis = -.45 if x < .005 else 1.

    return Vector((
        x + face * horizontal * (shape.jaw * jaw + shape.cheek_width * cheek
                                 + shape.nose_width * nose),
        y - face * (shape.nose_depth * nose + shape.cheek_depth * cheek),
        z + face * (shape.chin * chin + shape.eyes * (z - eye_z) * eye
                    + (shape.brow + shape.asymmetry * emphasis) * brow
                    + (shape.smile + shape.asymmetry * mouth_side) * mouth),
    ))


def _braids():
    paths = []
    for side in (-1, 1):
        for strand in range(3):
            path = []
            for step in range(15):
                t = step / 14
                twist = tau * (2.6 * t + strand / 3)
                taper = .010 * (1 - .60 * t)
                spreading = .077 + .043 * sin(1.86 * t)
                depth = .031 - .033 * sin(tau * t / 2)
                path.append((
                    side * (spreading + taper * sin(twist)),
                    depth + taper * cos(twist),
                    .968 - .217 * t,
                    .008 * (1 - t) + .003,
                ))
            paths.append(tuple(path))
    return tuple(paths)


def _ponytail():
    return (
        ((-.012, .069, .984, .015), (-.014, .109, 1.023, .023),
         (-.001, .148, 1.015, .029), (.023, .156, .968, .030),
         (.052, .153, .910, .026), (.058, .135, .858, .017),
         (.072, .112, .829, .005)),
        ((.007, .091, .996, .012), (.016, .129, 1.026, .017),
         (.041, .158, .985, .017), (.065, .158, .929, .016),
         (.081, .125, .877, .008), (.092, .098, .852, .002)),
    )


def _bun():
    return (
        ((-.041, .066, .976, .009), (-.028, .081, 1.023, .026),
         (.003, .084, 1.043, .032), (.035, .075, 1.024, .026),
         (.049, .070, .988, .009)),
        ((-.023, .083, .985, .008), (-.018, .109, 1.019, .021),
         (.010, .116, 1.035, .023), (.038, .096, 1.011, .018),
         (.036, .089, .988, .008)),
    )


def _curls():
    crown = Vector((0, .013, .905))
    curls = []
    for row, (angle, count) in enumerate(((.39, 4), (.73, 6), (1.00, 8))):
        for index in range(count):
            theta = tau * (index + .25 * row) / count
            if row == 2 and (cos(theta) > .64 or index == 4):
                continue
            normal = Vector((sin(theta) * sin(angle), -cos(theta) * sin(angle), cos(angle)))
            tangent = Vector((cos(theta), sin(theta), 0))
            across = normal.cross(tangent)
            path = []
            for step in range(7):
                t = step / 6
                phase = tau * (.95 * t + .07 * index)
                curl_radius = .015 - .007 * t
                lift = .089 + .018 * sin(tau * t / 2) + .004 * t
                point = (crown + normal * lift
                         + (tangent * cos(phase) + across * sin(phase)) * curl_radius)
                path.append((*point, .004 + .005 * sin(tau * t / 2)))
            curls.append(tuple(path))
    return tuple(curls)


_SHORT = (
    ((.045, -.033, .989, .007), (.019, -.047, 1.017, .017),
     (-.015, -.061, 1.007, .014), (-.047, -.069, .971, .006),
     (-.059, -.062, .954, .001)),
)

_SIDE_PART = (
    ((-.029, -.043, .991, .005), (-.010, -.068, 1.024, .020),
     (.030, -.076, 1.015, .023), (.058, -.076, .985, .017),
     (.077, -.059, .940, .013), (.082, -.043, .915, .004)),
    ((-.037, -.041, .987, .004), (-.056, -.068, .983, .013),
     (-.074, -.058, .950, .011), (-.082, -.043, .924, .002)),
)

_HAIR = {
    0: dict(kind="cap", depth=.011, curl=.005, ridge=.003, locks=0, back_drop=.002,
            side_flare=.005, hairline=-.13, front_height=-.04, sweep=.13,
            bands=12, tufts=_SHORT),
    1: dict(kind="bald"),
    2: dict(kind="approved"),
    3: dict(kind="cap", depth=.017, curl=.005, ridge=.003, locks=0, back_drop=.072,
            side_flare=.075, hairline=.04, front_height=-.11, sweep=-.05, bands=6),
    4: dict(kind="cap", depth=.009, curl=.003, ridge=.003, locks=0, back_drop=.004,
            side_flare=.01, hairline=-.05, front_height=-.16, sweep=0,
            bands=6, tufts=_braids()),
    5: dict(kind="cap", depth=.011, curl=.003, ridge=.002, locks=0, back_drop=.004,
            side_flare=.01, hairline=-.07, front_height=-.19, sweep=-.05,
            bands=12, tufts=_ponytail()),
    6: dict(kind="cap", depth=.009, curl=.002, ridge=.002, locks=0, back_drop=.001,
            side_flare=.01, hairline=-.04, front_height=-.12, sweep=.04,
            bands=7, tufts=_bun()),
    7: dict(kind="cap", depth=.019, curl=.006, ridge=.004, locks=0, back_drop=.030,
            side_flare=.10, hairline=-.05, front_height=.08, sweep=.42,
            bands=5, tufts=_SIDE_PART),
    8: dict(kind="cap", depth=.012, curl=.005, ridge=.003, locks=0, back_drop=.022,
            side_flare=.06, hairline=.035, front_height=.032, sweep=.07,
            bands=12, tufts=_curls()),
    9: dict(kind="cap", depth=.013, curl=.002, ridge=.003, locks=0, back_drop=.105,
            side_flare=.035, hairline=.06, front_height=-.09, sweep=0, bands=8),
}


def hair_parameters(style_id):
    """Get the silhouette controls of one hairstyle for the common hair builder."""
    return dict(_HAIR[style_id])
