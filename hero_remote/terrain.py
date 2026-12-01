"""Shared surface layout for the simulation, Godot and the browser map."""
from dataclasses import astuple, dataclass
from functools import cache
from heapq import heappop, heappush
from itertools import pairwise
from math import ceil, cos, dist, hypot, sin, sqrt
from random import Random


BOUNDS = (-34, -34, 108, 36)
INLAND_SCATTER_WEST = -17
HERO_RADIUS = 0.34
ROAD_SAFE_RADIUS = 1.20
HOSTILE_POST_BUFFER = 2.15
CELLAR_FOOTPRINT = (1.35, -2.95, -0.52)
CELLAR_OPENING = (-13, 8, -11, 10)
DUNGEON_LODGE = (2.79, -5.80, -0.85)
FORTRESS_WALLS = (5.6, -6.0, -0.95)
COAST = ((-25, -34), (-23.4, -29), (-24.1, -22), (-26.4, -15), (-25.6, -11),
         (-24.1, -7), (-23.2, -3), (-23.8, 2), (-25.5, 8), (-25, 13),
         (-23.0, 19), (-22.2, 24), (-24.6, 30), (-25.8, 36))
COAST_DECK = (-33.3, -4.7, -20.7, -1.3)
COAST_INLAND_EDGE = max(x for x, _ in COAST) + HERO_RADIUS
COAST_MODELS = (
    ("salt-pier", -27.0, -3.0, 0.0),
    ("salt-harbor-office", -19.5, -6.5, 0.0),
    ("salt-warehouse", -21.7, -10.6, 0.0),
    ("salt-beacon", -23.2, -14.8, 0.0),
    ("salt-cog", -31.0, 2.0, 0.0),
    ("salt-skiff", -28.3, -6.7, 1.1),
)
COAST_ROADS = (
    ((-9.9, 5.0), (-11.0, 5.0), (-12.5, 3.0), (-16.8, -3.0), (-21.0, -3.0)),
    ((-16.8, -3.0), (-20.9, 5.9)),
)
COAST_SCENERY = (
    (-20.3, -20.8, .31, "pine"), (-21.0, -17.5, .30, "pine"), (-17.9, -16.0, .28, "tree"),
    (-18.7, -12.4, .28, "pine"), (-22.1, -8.9, .39, "rock"),
    (-24.0, 11.8, .43, "rock"), (-23.1, 15.6, .48, "rock"), (-20.7, 15.3, .34, "pine"),
    (-19.1, 18.8, .31, "pine"), (-17.7, 21.1, .27, "tree"), (-20.4, 24.4, .33, "pine"),
    (-18.2, 28.9, .27, "tree"), (-23.4, 32.9, .49, "rock"),
)
TOWN_BUILDINGS = {
    "tavern": (12.0, 8.0, 0.0), "town_hall": (9.0, 7.0, -1.570796),
    "temple": (8.0, 7.0, 1.570796), "house_1": (7.0, 6.0, -1.570796),
    "house_2": (7.0, 6.0, 0.0), "house_3": (7.0, 6.0, 3.141593),
    "house_4": (7.0, 6.0, 3.141593), "smithy": (9.0, 7.0, 1.570796),
    "ferry": (5.0, 4.0, 3.141593), "quarry_office": (6.0, 5.0, 1.570796),
    "hospital": (9.0, 7.0, 3.141593),
}
# Extra width and front reach in the fitted render meshes, measured from each door anchor.
# Footpaths use the wall footprint. Trees and ground cover also clear its eaves and verandas.
TOWN_OVERHANGS = {
    "tavern": (0.62, 0.10), "town_hall": (0.08, 0.90), "temple": (0.71, 0.90),
    "hospital": (0.08, 1.25), "smithy": (0.08, 0.21), "quarry_office": (0.61, 0.20),
    "house_1": (0.90, 0.10), "house_2": (1.02, 0.10), "house_3": (1.00, 0.10), "house_4": (1.02, 0.10),
    "ferry": (0.73, -0.20),
}
COAST_CANOPIES = {
    "salt-harbor-office": (1.92, -1.37, 1.37), "salt-warehouse": (3.00, -2.85, 2.09),
    "salt-beacon": (1.03, -1.03, 1.03),
}
LANDMARK_CANOPIES = {
    "watch-post": (1.27, -0.91, 0.91), "signal-tower": (1.34, -1.17, 1.28),
    "charcoal-kiln": (1.16, -1.19, 1.20), "cold-kiln": (1.23, -1.21, 1.23),
    "camp-tent": (1.37, -1.14, 1.00),
}
TOWN_POSITIONS = {
    "tavern": (0.0, -4.8), "town_hall": (10.5, -3.9), "temple": (-10.7, -11.0),
    "house_1": (10.65, -17.0), "house_2": (-6.5, -19.0), "house_3": (10.3, 8.3),
    "house_4": (10.4, 23.6), "smithy": (-11.9, 11.7), "hospital": (-3.3, 9.0),
}
ROOM_CAPACITY = {
    "tavern": (30, 10), "guild_board": (16, 10), "temple": (10, 6),
    "town_hall": (6, 6), "smithy": (4, 6), "hospital": (6, 4),
    **{f"house_{n}": (3 + int(n == 1), 2) for n in range(1, 5)},
}
TAVERN_BED_X = (-4.88, -2.79, -.75, 2.98, 4.75)
TAVERN_LEGACY_BED = 3
TOWN_VISITS = {
    "tavern": ((0, -1.0), (0, -2.04), (.40, -2.51)),
    "town_hall": ((0, -1.03), (0, -1.58), (.36, -1.87)),
    "temple": ((0, -1.05), (0, -1.93)),
    "smithy": ((0, -1.01), (0, -1.73), (.27, -2.12)),
    "ferry": ((0, -1.0), (0, -1.68)), "quarry_office": ((0, -1.0), (0, -1.68)),
    "hospital": ((0, -1.05), (0, -2.2), (0.62, -2.7)),
    **{f"house_{n}": ((0, -1.03), (0, -1.76)) for n in range(1, 5)},
}
TAVERN_LAYOUT = {
    "stair_foot": (-4.74, 0.0, -1.15),
    "stair_top": (-4.74, 2.35, -5.20),
    "corridor_z": -5.78,
    "bed_door": (2.12, 2.35, -6.10),
    "bed_approach": (2.12, 2.35, -7.22),
    "bed_surface": (2.98, 3.043, -7.50),
    "beds": tuple((x, 3.043, -7.50) for x in TAVERN_BED_X),
}
HOSPITAL_BEDS = ((-2.82, .693, -3.27),
                 *((x, .693, -6.37) for x in (-3.39, -1.76, 1.76, 3.39)))
TOWN_PROPS = {"well": (-0.7, 4.55), "stall": (-4.05, 4.65), "bench": (3.05, 1.7, -0.22)}
OUTPOST_PROPS = {"ferry_shelter": (24.55, -5.2), "quarry_cart": (24.75, 18.4)}
# Site, model, world X/Z, yaw and obstacle radius.
LANDMARKS = (
    ("west_post", "watch-post", -8.68, 14.62, 0.42, 1.38),
    ("watch_oak", "watch-oak", -10.60, 24.00, -0.54, 0.62),
    ("charcoal_camp", "charcoal-kiln", 7.40, -18.50, -0.38, 1.30),
    ("cold_kiln", "cold-kiln", 15.40, -24.00, 0.58, 1.15),
    ("forest_camp", "camp-tent", 52.20, -11.80, 0.33, 1.35),
    ("forest_cairn", "cairn", 57.40, -19.00, -0.21, 0.72),
    ("east_post", "watch-post", 91.38, 10.32, -0.84, 1.40),
    ("signal_tower", "signal-tower", 102.40, 16.00, -0.53, 1.38),
    ("quarry_upper", "quarry-cart", 28.90, 23.80, 0.41, 0.94),
    ("mountain_pass", "cairn", 64.40, -17.00, -0.32, 0.66),
    ("ford", "trail-sign", 36.10, -6.32, -0.24, 0.41),
    ("meadow_burrows", "burrow", 21.70, 1.18, 0.78, 0.52),
    ("fallow_orchard", "orchard-tree", 15.88, 12.62, 1.06, 0.42),
    ("birch_edge", "birch", 28.32, 2.22, 1.20, 0.41),
    ("river_stones", "rock", 31.60, 7.20, -0.42, 0.56),
)
SCENIC_LANDMARK_POSITIONS = {"west_post": (-9.55, 15.45)}
TOWN_TREES = (
    (-19.2, -7.2), (-17.4, -9.6), (-12.2, -14.8), (-6.5, -16.1),
    (-4.7, -15.0), (-0.9, -15.6), (2.4, -14.6), (7.7, -10.6),
    (8.7, -12.8), (12.2, -12.7), (16.1, -11.4), (-8.8, 7.1),
    (-6.4, 7.1), (-10.0, 8.3), (3.5, 7.2), (5.7, 11.0), (7.0, 16.5),
)
SCENIC_TOWN_TREES = (
    (-21.25, -10.8), (-16.3, -18.15), (-6.5, -16.1),
    (-0.9, -16.5), (3.2, -16.3), (-8.90, 4.90),
    (3.65, 6.95), (3.85, 16.95), (8.0, 18.3),
)
TOWN_CROWN_REACH = 2.17
TOWN_BARRELS = ((-3.1, -4.15), (2.55, -4.25), (-2.45, 4.5), (1.45, 4.65), (-9.4, 5.75))
TOWN_CLEARING = (-14, -14, 15, 11)

STREET_LOOPS = {
    "villager_basket": ((2.7, 2.5), (-2.7, 1.5), (-3.7, 3.3), (-3.8, 5.7), (0.1, 6.0)),
    "villager_herbs": ((1.9, -2.8), (3.1, -.65), (8.0, .11), (7.1, 2.2), (1.8, 1.0)),
    "cat": ((-4.4, 1.55), (-3.2, 1.9), (-4.5, 2.5), (-5.45, 1.8), (-4.6, .85)),
    "dog": ((4.95, -.3), (6.75, .95), (6.65, 2.8), (5.4, 3.55), (4.35, 2.92)),
    "chicken": ((-3.35, 2.55), (-2.05, 2.08), (-2.0, 3.1), (-2.85, 3.53)),
}


def _curved(line):
    for _ in range(2):
        corners = []
        for a, b in zip(line, line[1:]):
            corners.extend(tuple(round(x + (y - x) * t, 3) for x, y in zip(a, b)) for t in (0.17, 0.83))
        line = (line[0], *corners, line[-1])
    return line


# The road centre lines are shared by the renderer and the outdoor route planner.
ROADS = tuple(map(_curved, (
    ((6.1, 0.8), (10, 3.2), (14.6, 3.4), (19, 4.5), (25, 6.8), (30, 8.7),
     (34, 9), (39, 9), (44, 10.8), (48, 14.4), (50.7, 16), (53, 16)),
    ((13, 1.5), (16, -2.5), (18, -6.8), (23, -8.7), (27, -8.1), (31, -8),
     (36, -8), (39, -4.7), (42, 1.2), (45.5, 6.3), (44, 10.8)),
    ((43, 10.4), (49, 5.0), (59, 3.3), (71, 4.6), (76, 9), (75.9, 14.9), (76.7, 16.35), (79.7, 16.25)),
    ((26, 7.2), (24, 11.4), (24.5, 15.7), (26.5, 19.6), (27.6, 22.8), (28.5, 29), (30, 34)),
    ((59, 3.3), (61, -2), (65, -8), (64, -13), (62, -17), (60.8, -21), (62, -25)),
    ((59, 3.3), (62.6, 2.5), (66, 0), (68.8, 2.1), (71, 4.6)),
)))
RIVER = _curved(((19, -30), (24, -24), (28, -18), (31, -13), (31, -8), (31, -3),
         (34, 3), (34, 9), (34, 13), (31, 17), (31, 22), (35, 28), (37, 34)))
RIVER_RADIUS = 1.38
BRIDGES = ((31, -8), (34, 9))
BRIDGE_WIDTH = 3.2
GROVES = ((11, -14, 9, 7), (22, -21, 8, 8), (43, -19, 13, 10),
          (52, -8, 10, 12), (58, 3, 9, 10), (43, 20, 8, 8),
          (20, 18, 10, 9), (9, 14, 9, 8), (-9, 13, 10, 11))
GUILD = (62, 16, 10.6)
# Partition endpoints, then the distance from the start to the doorway and its width.
GUILD_PARTITIONS = (
    (56.60, 7.45, 56.60, 24.55, 8.55, 1.90),
    (56.60, 12.55, 66.75, 12.55, 4.55, 2.05),
    (66.75, 7.35, 66.75, 18.55, 8.70, 1.80),
    (66.75, 18.55, 72.15, 18.55, 0.0, 0.0),
)
# Type, world X/Z and half extents of the furniture visible in the guild.
GUILD_FURNISHINGS = (
    ("trophies", 55.75, 20.50, 1.0, .42),
    ("trophies", 65.95, 22.70, 1.0, .42),
    ("table", 59.35, 22.70, 1.25, .53),
    ("bench", 59.35, 23.59, 1.13, .19),
    ("bench", 59.35, 21.81, 1.13, .19),
    ("equipment", 69.35, 18.63, .49, .34),
    ("archives", 58.30, 9.21, .84, .28),
    ("bench", 65.82, 9.40, .72, .21),
    ("banner", 61.62, 24.46, .38, .28),
)
LAKE = (20.6, -15.7, 5.3)
MOUNTAINS = ((15, 26.4, 4.2, 6.7), (20.3, 26.3, 3.8, 7.8), (24.9, 27.5, 3.0, 5.2),
             (42, -26.8, 3.9, 7.8), (47.4, -28, 4.6, 10.3), (53.4, -27.4, 4.5, 8.0),
             (70.8, -28, 5.0, 10.6), (77.8, -25.8, 4.7, 8.6))
IDOLS = ((13.2, -4.4, .45, "idol"), (25.3, -13.3, .45, "idol"),
         (40.2, -11.7, .45, "idol"), (48.1, 13.1, .45, "idol"))
@dataclass(frozen=True)
class HuntingGround:
    label: str
    access: str
    arrival: tuple[float, float]
    encounter: tuple[float, float]
    kind: str
    level: int
    hp: int
    damage: int


HUNTING_GROUNDS = {
    "meadow_burrows": HuntingGround("Луговые норы", "field", (20.5, -0.9), (22.0, -0.8), "rat", 1, 16, 3),
    "old_cellar": HuntingGround("Старый погреб", "west_post", (-12.0, 10.7), (-13.5, 10.1), "bat", 1, 15, 3),
    "fallow_orchard": HuntingGround("Заброшенный сад", "crossroads", (16.5, 10.3), (18.1, 10.5), "boar", 2, 22, 4),
    "birch_edge": HuntingGround("Берёзовая опушка", "crossroads", (26.0, 1.6), (27.4, 0.8), "sporeling", 2, 18, 3),
    "river_stones": HuntingGround("Прибрежные камни", "birch_edge", (28.78, 9.60), (28.6, 10.8), "crawler", 2, 20, 4),
}
# The forest lair keeps its distance to the node but sits north of it, outside the forester camp's notice radius.
BASE_ENCOUNTERS = {"field": (19, 0.9), "forest": (44.0, -8.93), "creek": (26.8, -11.2), "quarry": (28.45, 17.77)}
ENCOUNTERS = {**BASE_ENCOUNTERS,
              **{key: ground.encounter for key, ground in HUNTING_GROUNDS.items() if key != "old_cellar"}}


def building_visits(positions):
    visits = {}
    for name, path in TOWN_VISITS.items():
        x, y = positions[name]
        yaw = TOWN_BUILDINGS[name][2]
        c, s = cos(yaw), sin(yaw)
        visits[name] = tuple((round(x + dx*c + dy*s, 4), round(y - dx*s + dy*c, 4)) for dx, dy in path)
    return visits


def _segment_projection(point, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    length_squared = dx * dx + dy * dy
    t = ((point[0] - a[0]) * dx + (point[1] - a[1]) * dy) / length_squared if length_squared else 0
    t = max(0, min(1, t))
    return a[0] + dx * t, a[1] + dy * t


def _segment_distance(point, a, b):
    return dist(point, _segment_projection(point, a, b))


def _near_line(point, line, distance):
    x, y = point
    return any(min(ax, bx) - distance <= x <= max(ax, bx) + distance
               and min(ay, by) - distance <= y <= max(ay, by) + distance
               and _segment_distance(point, (ax, ay), (bx, by)) < distance
               for (ax, ay), (bx, by) in pairwise(line))


def _in_town(point):
    x, y = point
    left, top, right, bottom = TOWN_CLEARING
    return left < x < right and top < y < bottom


def _scatter(positions, landmarks):
    rng = Random(6327)
    protected = [*(point for name, point in positions.items() if name not in HUNTING_GROUNDS or name == "old_cellar"), *BASE_ENCOUNTERS.values()]
    features = []
    for x, y, rx, ry in GROVES:
        for _ in range(42):
            dx, dy = rng.uniform(-1, 1), rng.uniform(-1, 1)
            if dx * dx + dy * dy > 1:
                continue
            spot = (round(x + dx * rx, 2), round(y + dy * ry, 2))
            if (not (INLAND_SCATTER_WEST < spot[0] < BOUNDS[2] and BOUNDS[1] < spot[1] < BOUNDS[3])
                    or _in_town(spot)
                    or any(dist(spot, feature[:2]) < feature[2] + 0.85 for feature in (LAKE, GUILD, *MOUNTAINS, *IDOLS))
                    or any(dist(spot, center) < (3.75 if center[0] > 11 else 2.2) for center in protected)
                    or any(_near_line(spot, road, 1.32) for road in ROADS)
                    or _near_line(spot, RIVER, 2.25)
                    or any(dist(spot, other[:2]) < 1.45 for other in features)):
                continue
            rock = rng.random() < 0.17
            radius = rng.uniform(0.38, 0.76) if rock else rng.uniform(0.20, 0.34)
            features.append((*spot, round(radius, 2), "rock" if rock else "tree"))
    # A visible cluster between the field and the northern crossing makes the shortcut bend.
    features.extend(((22.0, -3.8, 0.94, "rock"), (22.8, -4.7, 0.82, "rock"),
                     (23.5, -5.35, 0.65, "rock"), (21.2, -3.0, 0.48, "rock")))
    features.extend(IDOLS)
    for _ in range(42):
        spot = (round(rng.uniform(10, 53), 2), round(rng.uniform(-22, 27), 2))
        if (_in_town(spot)
                or any(_near_line(spot, road, 1.55) for road in ROADS) or _near_line(spot, RIVER, 2.0)
                or any(dist(spot, feature[:2]) < feature[2] + 0.65 for feature in (LAKE, GUILD, *MOUNTAINS))
                or any(dist(spot, other[:2]) < 1.05 for other in features)
                or any(dist(spot, place) < 1.5 for place in protected)):
            continue
        kind, radius = rng.choice((("bush", .56), ("twig", .32), ("rock", .30)))
        features.append((*spot, radius, kind))
    clearings = tuple(point for ground in HUNTING_GROUNDS.values() for point in (ground.arrival, ground.encounter))
    return tuple(feature for feature in features
                 if not any(dist(feature[:2], point) < 1.1 + feature[2] for point in clearings)
                 and not any(dist(feature[:2], (x, z)) < radius + feature[2] + .35
                             for _, x, z, _, radius in landmarks))


@dataclass(frozen=True)
class Circle:
    x: float
    y: float
    radius: float

    def hits(self, a, b):
        radius = self.radius + HERO_RADIUS
        if not (min(a[0], b[0]) - radius <= self.x <= max(a[0], b[0]) + radius
                and min(a[1], b[1]) - radius <= self.y <= max(a[1], b[1]) + radius):
            return False
        return _segment_distance((self.x, self.y), a, b) <= radius


@dataclass(frozen=True)
class Box:
    x: float
    y: float
    half_width: float
    back: float
    front: float
    yaw: float

    def _local(self, point, c, s):
        x, y = point[0] - self.x, point[1] - self.y
        return x * c - y * s, x * s + y * c

    def clearance(self, point):
        x, y = self._local(point, cos(self.yaw), sin(self.yaw))
        return hypot(max(0, abs(x) - self.half_width), max(0, self.back - y, y - self.front))

    def hits(self, a, b):
        c, s = cos(self.yaw), sin(self.yaw)
        start, end = self._local(a, c, s), self._local(b, c, s)
        width = self.half_width + HERO_RADIUS
        first, last = 0.0, 1.0
        for origin, target, low, high in (
            (start[0], end[0], -width, width),
            (start[1], end[1], self.back - HERO_RADIUS, self.front + HERO_RADIUS),
        ):
            if origin == target:
                if not low <= origin <= high:
                    return False
                continue
            t1, t2 = sorted(((low - origin) / (target - origin), (high - origin) / (target - origin)))
            first, last = max(first, t1), min(last, t2)
            if first > last:
                return False
        return True


def _visual_footprints(positions, landmarks):
    for name, (width, depth, yaw) in TOWN_BUILDINGS.items():
        eave, front = TOWN_OVERHANGS[name]
        yield Box(*positions[name], width / 2 + eave, -0.70 - depth, front, yaw)
    for name, x, y, yaw in COAST_MODELS:
        if name in COAST_CANOPIES:
            yield Box(x, y, *COAST_CANOPIES[name], yaw)
    for name, x, y, yaw, _ in landmarks:
        if name in LANDMARK_CANOPIES:
            yield Box(x, y, *LANDMARK_CANOPIES[name], yaw)
    yield Box(GUILD[0] - 0.42, GUILD[1], 11.50, -11.65, 12.58, 0)
    yield Box(*OUTPOST_PROPS["ferry_shelter"], 1.12, -0.66, 0.66, 0)
    yield Box(*OUTPOST_PROPS["quarry_cart"], 0.60, -0.72, 0.72, -0.31)
    yield Box(*positions["old_cellar"], *CELLAR_FOOTPRINT, 0)
    yield Box(*positions["dungeon_entry"], *DUNGEON_LODGE, 0)
    if "fortress_gate" in positions:
        yield Box(*positions["fortress_gate"], *FORTRESS_WALLS, 0)


def _scenery_reach(radius, kind):
    # The oak has the widest crown of the scatter models. Allow for its shader sway.
    if kind in {"tree", "pine"}:
        return 1.70 * (0.68 + radius)
    if kind == "twig":
        return 0.86
    if kind == "idol":
        return 0.53
    return radius * 1.22


def _obstacles(positions, scenery, landmarks):
    yield Box(*positions["old_cellar"], *CELLAR_FOOTPRINT, 0)
    lodge_x, lodge_z = positions["dungeon_entry"]
    half_width, back, front = DUNGEON_LODGE
    door_edge = 1.02
    for side in (-1, 1):
        yield Box(lodge_x + side * (half_width + door_edge) / 2, lodge_z,
                  (half_width - door_edge) / 2, back, front, 0)
    yield Box(lodge_x, lodge_z, door_edge, back, -2.30, 0)
    if "fortress_gate" in positions:
        yield Box(*positions["fortress_gate"], *FORTRESS_WALLS, 0)
    yield Circle(*TOWN_PROPS["well"], 0.83)
    yield Box(*TOWN_PROPS["stall"], 1.33, -0.56, 0.56, 0)
    x, y, yaw = TOWN_PROPS["bench"]
    yield Box(x, y, 0.73, -0.28, 0.23, yaw)
    for x, y in TOWN_TREES:
        yield Circle(x, y, 0.23)
    for x, y in TOWN_BARRELS:
        yield Circle(x, y, 0.33)
    yield Box(*OUTPOST_PROPS["ferry_shelter"], 0.94, -0.19, 0.25, 0)
    yield Box(*OUTPOST_PROPS["quarry_cart"], 0.59, -0.51, 0.51, 0)
    yield Box(-19.5, -6.5, 1.76, -1.22, 1.22, 0)
    yield Box(-21.2, 10.5, 2.85, -2.75, 2.02, 0)
    yield Circle(-23.2, -14.8, 1.23)
    for _, x, z, _, radius in landmarks:
        yield Circle(x, z, radius)
    for x, y, radius, kind in scenery:
        if kind != "twig":
            yield Circle(x, y, radius)
    for x, y, radius, *_ in (LAKE, GUILD, *MOUNTAINS):
        yield Circle(x, y, radius)


def coast_x(z):
    for (west, low), (east, high) in pairwise(COAST):
        if z <= high:
            return west + (east - west) * max(0, z - low) / (high - low)
    return COAST[-1][0]


def _coast_clear(a, b):
    if min(a[0], b[0]) >= COAST_INLAND_EDGE:
        return True
    left, top, right, bottom = COAST_DECK
    left, right = left + HERO_RADIUS, right - HERO_RADIUS
    top, bottom = top + HERO_RADIUS, bottom - HERO_RADIUS
    dx, dz = b[0] - a[0], b[1] - a[1]
    cuts = {0.0, 1.0}
    if dx:
        cuts.update(t for x in (left, right) if 0 < (t := (x - a[0]) / dx) < 1)
    if dz:
        cuts.update(t for z in (top, bottom, *(z for _, z in COAST)) if 0 < (t := (z - a[1]) / dz) < 1)
    # Between successive cuts the coastline is linear and the deck rectangular.
    for fraction in (*cuts, *((x + y) / 2 for x, y in pairwise(sorted(cuts)))):
        x, z = a[0] + dx * fraction, a[1] + dz * fraction
        if x < coast_x(z) + HERO_RADIUS and not (left <= x <= right and top <= z <= bottom):
            return False
    return True


def _river_disks():
    # Overlapping disks match the ribbon, except for the decks spanning it.
    for a, b in zip(RIVER, RIVER[1:]):
        steps = ceil(dist(a, b) / 0.36)
        for i in range(steps + 1):
            x, y = (a[j] + (b[j] - a[j]) * i / steps for j in range(2))
            if any(abs(y - by) < BRIDGE_WIDTH / 2 + RIVER_RADIUS - 0.30 and abs(x - bx) < 1.2
                   for bx, by in BRIDGES):
                continue
            yield Circle(x, y, RIVER_RADIUS)


class Surface:
    def __init__(self, positions):
        landmarks = tuple((kind, x, z, yaw, radius) for site, kind, x, z, yaw, radius in LANDMARKS
                          if site in positions)
        buildings = {name: Box(*positions[name], width / 2 + 0.08, -0.7 - depth, -0.57, yaw)
                     for name, (width, depth, yaw) in TOWN_BUILDINGS.items()}
        footprints = tuple(buildings.values())
        visible_landmarks = tuple((kind, *SCENIC_LANDMARK_POSITIONS.get(site, (x, z)), yaw, radius)
                                  for site, kind, x, z, yaw, radius in LANDMARKS if site in positions)
        scenery_footprints = tuple(_visual_footprints(positions, visible_landmarks))

        def clears_buildings(point, reach):
            return all(box.clearance(point) >= reach for box in scenery_footprints)

        town_trees = tuple(point for point in SCENIC_TOWN_TREES if clears_buildings(point, TOWN_CROWN_REACH))
        town_barrels = tuple(point for point in TOWN_BARRELS if clears_buildings(point, 0.38))
        scenery = (*_scatter(positions, landmarks), *COAST_SCENERY)
        visible_scenery = tuple((x, z, radius, kind) for x, z, radius, kind in scenery
                                if clears_buildings((x, z), _scenery_reach(radius, kind))
                                and all(dist((x, z), tree) >= 1.45 for tree in town_trees))
        self.layout = {"bounds": BOUNDS, "roads": (*ROADS, *COAST_ROADS), "river": RIVER, "river_radius": RIVER_RADIUS,
                       "coast": {"label": "Великое море", "line": COAST, "deck": COAST_DECK, "models": COAST_MODELS},
                       "bridges": BRIDGES, "guild": GUILD, "guild_furnishings": GUILD_FURNISHINGS,
                       "guild_partitions": GUILD_PARTITIONS,
                       "lake": LAKE, "mountains": MOUNTAINS, "bridge_width": BRIDGE_WIDTH, "groves": GROVES,
                       "scenery": visible_scenery,
                       "town_buildings": TOWN_BUILDINGS, "town_building_footprints": tuple(map(astuple, footprints)),
                       "scenery_footprints": tuple(map(astuple, scenery_footprints)),
                       "room_capacity": ROOM_CAPACITY, "tavern_layout": TAVERN_LAYOUT, "hospital_beds": HOSPITAL_BEDS,
                       "town_props": TOWN_PROPS, "town_clearing": TOWN_CLEARING,
                       "town_trees": town_trees, "town_barrels": town_barrels, "outpost_props": OUTPOST_PROPS,
                       "dungeon_lodge": (*positions["dungeon_entry"], *DUNGEON_LODGE),
                       "cellar_entrance": (*positions["old_cellar"], *CELLAR_FOOTPRINT),
                       "cellar_opening": CELLAR_OPENING, "landmarks": visible_landmarks}
        if "fortress_gate" in positions:
            self.layout["fortress_walls"] = (*positions["fortress_gate"], *FORTRESS_WALLS)
        self.river_disks = tuple(_river_disks())
        # The navigation footprint also keeps clearances for doors and roads
        # when a crown or other decorative object is culled or moved.
        self.obstacles = (*footprints, *_obstacles(positions, scenery, landmarks), *self.river_disks)
        # A visit can cross its own building footprint along the authored door path.
        self._door_segments = {}
        visits = building_visits(positions)
        for name, footprint in buildings.items():
            for a, b in pairwise((positions[name], *visits[name])):
                self._door_segments[a, b] = self._door_segments[b, a] = footprint
        self.layout["street_loops"] = self._street_paths()

    def river_blocked(self, point):
        return any(disk.hits(point, point) for disk in self.river_disks)

    def shortcut(self, path, guard=None):
        """Натянуть прямую через проходимые участки, сохранив концы пути.

        guard(a, b) дополнительно отклоняет натянутый сегмент, например
        слишком близкий к известным постам противника."""
        if len(path) <= 2:
            return tuple(path)
        pulled = [path[0]]
        index = 0
        while index < len(path) - 1:
            far = len(path) - 1
            while far > index + 1 and not (
                    self.clear(path[index], path[far]) and (guard is None or guard(path[index], path[far]))):
                far -= 1
            pulled.append(path[far])
            index = far
        return tuple(pulled)

    def _street_paths(self):
        paths = {}
        for name, stops in STREET_LOOPS.items():
            legs = [self.route(a, b) for a, b in zip(stops, (*stops[1:], stops[0]))]
            if all(legs):
                paths[name] = (*[point for leg in legs for point in leg[:-1]], stops[0])
        return paths

    def sheltered(self, point):
        return (_in_town(point) or dist(point, (66, 0)) <= 4.1 or dist(point, GUILD[:2]) <= GUILD[2] + 0.8
                or any(_near_line(point, road, ROAD_SAFE_RADIUS) for road in ROADS))

    def hostile_clear(self, start, end):
        if not self.clear(start, end):
            return False
        steps = max(1, ceil(dist(start, end) / 0.30))
        return all(not self.sheltered(tuple(a + (b - a) * i / steps for a, b in zip(start, end)))
                   for i in range(steps + 1))

    def road_refuge(self, point):
        if self.sheltered(point):
            return point
        projections = {_segment_projection(point, a, b) for road in ROADS for a, b in pairwise(road)}
        for candidate in sorted(projections, key=lambda target: (dist(point, target), target)):
            if self.clear(point, candidate):
                return candidate
        return None

    def distance_to_shelter(self, path):
        travelled = 0.0
        for start, end in pairwise(path):
            length = dist(start, end)
            steps = max(1, ceil(length / 0.25))
            for index in range(steps):
                fraction = index / steps
                point = tuple(a + (b - a) * fraction for a, b in zip(start, end))
                if self.sheltered(point):
                    return travelled + length * fraction
            travelled += length
        return travelled

    @cache
    def roadside_post(self, preferred, arrival):
        """Keep a monster's idle footprint outside road shoulders and water."""
        for step in range(21):
            for dx in range(-step, step + 1):
                for dz in range(-step, step + 1):
                    if max(abs(dx), abs(dz)) != step:
                        continue
                    spot = (preferred[0] + dx * 0.25, preferred[1] + dz * 0.25)
                    if (dist(spot, arrival) >= 0.95 and not self.sheltered(spot)
                            and not any(_near_line(spot, road, HOSTILE_POST_BUFFER) for road in ROADS)
                            and self.clear(arrival, spot)):
                        return spot
        return None

    @cache
    def _road_graph(self):
        lanes = []
        for road in ROADS:
            points = [road[0]]
            for a, b in pairwise(road):
                steps = ceil(dist(a, b) / 1.0)
                points.extend(tuple(left + (right - left) * step / steps for left, right in zip(a, b))
                              for step in range(1, steps))
                points.append(b)
            lanes.append(points)

        graph = {point: [] for lane in lanes for point in lane}

        def connect(a, b):
            if a == b or not self.clear(a, b):
                return
            cost = dist(a, b) * 0.35
            graph[a].append((b, cost))
            graph[b].append((a, cost))

        for index, lane in enumerate(lanes):
            for a, b in pairwise(lane):
                connect(a, b)
            for other in lanes[:index]:
                for a in lane:
                    for b in other:
                        if dist(a, b) <= 1.25:
                            connect(a, b)
        return graph

    @cache
    def road_route(self, start, goal):
        graph = self._road_graph()

        def approaches(endpoint):
            close = sorted((dist(endpoint, point), point) for point, edges in graph.items()
                           if edges and dist(endpoint, point) <= 12)
            return {point: distance for distance, point in close[:16] if self.clear(endpoint, point)}

        entrances, exits = approaches(start), approaches(goal)
        if not entrances or not exits:
            return self.route(start, goal)
        frontier = []
        costs = {}
        parents = {}
        for point, cost in entrances.items():
            heappush(frontier, (cost, point))
            costs[point] = cost
        best_cost = dist(start, goal) if self.clear(start, goal) else float("inf")
        end = None
        while frontier:
            cost, point = heappop(frontier)
            if cost >= best_cost:
                break
            if cost != costs[point]:
                continue
            if point in exits and cost + exits[point] < best_cost:
                best_cost = cost + exits[point]
                end = point
            for neighbor, step in graph[point]:
                candidate = cost + step
                if candidate < costs.get(neighbor, float("inf")):
                    costs[neighbor] = candidate
                    parents[neighbor] = point
                    heappush(frontier, (candidate, neighbor))

        if end is None:
            return self.route(start, goal)
        route = [goal]
        while end is not None:
            if end != route[-1]:
                route.append(end)
            end = parents.get(end)
        if route[-1] != start:
            route.append(start)
        return tuple(reversed(route))

    def clear(self, a, b):
        door = self._door_segments.get((tuple(a), tuple(b)))
        return (all(BOUNDS[0] <= x <= BOUNDS[2] and BOUNDS[1] <= y <= BOUNDS[3] for x, y in (a, b))
                and _coast_clear(a, b) and not any(obstacle is not door and obstacle.hits(a, b)
                                                  for obstacle in self.obstacles))

    @cache
    def _steps(self, point):
        x, y = point
        return tuple((neighbor, cost) for dx, dy, cost in (
            (0.5, 0, 0.5), (-0.5, 0, 0.5), (0, 0.5, 0.5), (0, -0.5, 0.5),
            (0.5, 0.5, sqrt(0.5)), (0.5, -0.5, sqrt(0.5)),
            (-0.5, 0.5, sqrt(0.5)), (-0.5, -0.5, sqrt(0.5)),
        ) if self.clear(point, neighbor := (x + dx, y + dy)))

    def _connect(self, point):
        x, y = (round(value * 2) / 2 for value in point)
        return next((cell for cell in sorted(
            ((x + dx, y + dy) for dx in (-0.5, 0, 0.5) for dy in (-0.5, 0, 0.5)),
            key=lambda cell: dist(point, cell)
        ) if self.clear(point, cell)), None)

    @cache
    def route(self, start, goal):
        if self.clear(start, goal):
            return (start, goal)
        source, target = self._connect(start), self._connect(goal)
        if source is None or target is None:
            return ()
        frontier = [(dist(source, target), 0.0, source)]
        distance = {source: 0.0}
        parent = {}
        while frontier:
            _, cost, point = heappop(frontier)
            if point == target:
                chain = [goal, target]
                while point != source:
                    point = parent[point]
                    chain.append(point)
                chain.append(start)
                path = [start]
                last_visible = start
                for candidate in reversed(chain[:-1]):
                    if not self.clear(path[-1], candidate):
                        path.append(last_visible)
                    last_visible = candidate
                path.append(goal)
                return tuple(path)
            if cost != distance[point]:
                continue
            for neighbor, step in self._steps(point):
                next_cost = cost + step
                if next_cost < distance.get(neighbor, float("inf")):
                    distance[neighbor], parent[neighbor] = next_cost, point
                    heappush(frontier, (next_cost + dist(neighbor, target), next_cost, neighbor))
        return ()


class BuildingInterior(Surface):
    def __init__(self, positions, site, room_names, storage_rooms=(), *, extra_boxes=()):
        self.site = site
        gx, gy, _ = site
        furniture = []
        for name, pieces in zip(room_names, (
            ((0, -1.53, 1.07, .34), (-2.24, -1.72, .65, .54)),
            ((0, -1.82, 2.13, .38), (-1.7, -.54, .52, .21)),
            ((0, -1.80, 1.34, .35), (0, -2.62, .36, .36)),
        )):
            x, y = positions[name]
            furniture.extend(Box(x + dx, y + dy, width, -depth, depth, 0)
                             for dx, dy, width, depth in pieces)
        for name in storage_rooms:
            x, y = positions[name]
            furniture.extend((Box(x - 1.05, y - .78, .36, -.32, .32, 0),
                              Box(x + 1.09, y - .92, .36, -.32, .32, 0)))
        furniture.extend(Circle(gx + dx, gy + dy, .39)
                         for dx, dy in ((-5, -4.7), (0, -7), (5, -4.7), (0, 5.8)))
        furniture.extend(Box(x, y, half_width, -depth, depth, 0) for x, y, half_width, depth in extra_boxes)
        for x1, y1, x2, y2, door, width in GUILD_PARTITIONS:
            length = dist((x1, y1), (x2, y2))
            sections = ((0, door - width / 2), (door + width / 2, length)) if width else ((0, length),)
            for start, end in sections:
                fraction = (start + end) / (2 * length)
                thickness = .19
                half_span = (end - start) / 2
                half_x, half_y = (thickness, half_span) if x1 == x2 else (half_span, thickness)
                furniture.append(Box(x1 + (x2 - x1) * fraction, y1 + (y2 - y1) * fraction,
                                     half_x, -half_y, half_y, 0))
        self.obstacles = tuple(furniture)
        self._door_segments = {}

    def clear(self, a, b):
        center = self.site[:2]
        gate_x = center[0] - 9.45
        for x, y in (a, b):
            if dist((x, y), center) > 9.58 and not (
                    center[0] - 11.8 <= x <= gate_x and abs(y - center[1]) <= .76):
                return False
        if min(a[0], b[0]) < gate_x < max(a[0], b[0]):
            gate_y = a[1] + (b[1] - a[1]) * (gate_x - a[0]) / (b[0] - a[0])
            if abs(gate_y - center[1]) > .76:
                return False
        return super().clear(a, b)
