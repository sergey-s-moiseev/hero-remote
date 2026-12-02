"""Карта поверхности и план текущей вылазки."""
from collections import deque
from dataclasses import asdict, dataclass, replace
from functools import cache, lru_cache
from math import ceil, cos, dist, hypot, sin
from random import Random

from .local_quests import LOCAL_QUESTS
from .terrain import (BuildingInterior, GUILD, GUILD_FURNISHINGS, HUNTING_GROUNDS, TAVERN_BED_X, TAVERN_LAYOUT,
                      TOWN_BUILDINGS, TOWN_POSITIONS,
                      RIVER, RIVER_RADIUS, Surface, _near_line, _segment_distance, building_visits)
from .world import TICK_SECONDS


@dataclass(frozen=True)
class Place:
    id: str
    label: str
    x: float
    y: float
    zone: str


PLACES = {place.id: place for place in (
    Place("square", "Колодезная площадь", 0, 0.8, "town"),
    Place("tavern", "Таверна «Кривой гвоздь»", *TOWN_POSITIONS["tavern"], "town"),
    Place("tavern_upper", "Комната над таверной", *TOWN_POSITIONS["tavern"], "town"),
    Place("town_hall", "Ратуша", *TOWN_POSITIONS["town_hall"], "town"),
    Place("temple", "Храм Тихой свечи", *TOWN_POSITIONS["temple"], "town"),
    Place("hospital", "Городской госпиталь", *TOWN_POSITIONS["hospital"], "town"),
    Place("house_1", "Дом архивариуса", *TOWN_POSITIONS["house_1"], "town"),
    Place("house_2", "Дом трактирщицы", *TOWN_POSITIONS["house_2"], "town"),
    Place("house_3", "Дом смотрителя", *TOWN_POSITIONS["house_3"], "town"),
    Place("house_4", "Дом дозорной", *TOWN_POSITIONS["house_4"], "town"),
    Place("market", "Рыночный двор", -3.7, 3.3, "town"),
    Place("smithy", "Кузня «Две наковальни»", *TOWN_POSITIONS["smithy"], "town"),
    Place("alley", "Переулок печатников", -3.2, -2.8, "town"),
    Place("coast_road", "Соляная тропа", -16.8, -3.0, "outdoors"),
    Place("sea_pier", "Соляная пристань", -29.8, -3.0, "outdoors"),
    Place("trade_port", "Торговый порт", -20.9, 5.9, "outdoors"),
    Place("crossroads", "Развилка за Оракуловом", 16.129, 3.495, "outdoors"),
    Place("field", "Учебное поле", 17.1, 1.8, "outdoors"),
    Place("forest", "Лесная межа", 44, -11.2, "outdoors"),
    Place("creek", "Тропа вдоль ручья", 25.5, -10, "outdoors"),
    Place("quarry", "Каменоломня Белый срез", 27.25, 17, "outdoors"),
    Place("ferry", "Паромная будка", 26.9, -7.1, "outdoors"),
    Place("ford", "Северный брод", 34.9, -8.4, "outdoors"),
    Place("quarry_office", "Табельная каменоломни", 23.6, 16.1, "outdoors"),
    Place("quarry_upper", "Верхняя выработка", 28.9, 21.4, "outdoors"),
    Place("west_post", "Западная застава", -11, 14, "outdoors"),
    Place("watch_oak", "Дозорный дуб", -13, 24, "outdoors"),
    Place("charcoal_camp", "Лагерь углежогов", 10, -17, "outdoors"),
    Place("cold_kiln", "Холодная печь", 13, -24, "outdoors"),
    Place("forest_camp", "Дальний лесной кордон", 49, -13, "outdoors"),
    Place("forest_cairn", "Лесной курган", 55, -19, "outdoors"),
    Place("east_post", "Восточный дозор", 92, 8, "outdoors"),
    Place("signal_tower", "Сигнальная башня", 100, 16, "outdoors"),
    Place("mountain_pass", "Каменный перевал", 62, -17, "outdoors"),
    Place("fortress_gate", "Ворота Горного Затвора", 62, -25, "outdoors"),
    Place("arena", "Сыпучий круг", 66, 0, "town"),
    Place("guild_gate", "Гильдия искателей приключений", 50.7, 16, "guild"),
    Place("guild_reception", "Приёмная гильдии", 55.2, 16, "guild"),
    Place("guild_board", "Доска поручений", 58.4, 14.2, "guild"),
    Place("guild_training", "Тренировочный зал", 62.3, 10.2, "guild"),
    Place("guild_kennel", "Двор дрессировщика", 65.8, 20.4, "guild"),
    Place("guild_office", "Кабинет старшины", 68, 16, "guild"),
    *(Place(key, ground.label, *ground.arrival, "outdoors") for key, ground in HUNTING_GROUNDS.items()),
    Place("cellar_steps", "Каменный спуск", -66, 9, "dungeon"),
    Place("cellar_store", "Бочарная кладовая", -66, 0, "dungeon"),
    Place("cellar_vault", "Сырой свод", -57, 0, "dungeon"),
    Place("cellar_cistern", "Подпольная цистерна", -76, -12, "dungeon"),
    Place("cellar_hollows", "Заросший лаз", -56, -22, "dungeon"),
    Place("dungeon_entry", "Архивная сторожка", 79.7, 16, "dungeon"),
    Place("dungeon_landing", "Подземный спуск", 212, -10, "dungeon"),
    Place("archive", "Подземный архив", 212, 0, "dungeon"),
    Place("pantry", "Кладовая", 200, 0, "dungeon"),
    Place("antechamber", "Караульная", 212, 12, "dungeon"),
    Place("boss_room", "Кабинет начальника архива", 224, 24, "dungeon"),
    Place("exit_passage", "Служебный коридор", 200, 12, "dungeon"),
    Place("records_vault", "Хранилище ведомостей", 200, 24, "dungeon"),
    Place("cistern", "Цистерна", 200, 36, "dungeon"),
    Place("warden_room", "Затопленная часовня", 200, 48, "dungeon"),
    Place("maintenance", "Ремонтный лаз", 216, 36, "dungeon"),
    Place("pump_room", "Насосная", 208, 24, "dungeon"),
    Place("overseer_room", "Ревизионный зал", 236, 12, "dungeon"),
    Place("reliquary", "Хранилище печатей", 224, 12, "dungeon"),
    Place("fortress_entry", "Вход в Горный Затвор", 300, 0, "dungeon"),
    Place("fortress_barracks", "Дворфские казармы", 288, 0, "dungeon"),
    Place("fortress_armory", "Старая оружейная", 312, 0, "dungeon"),
    Place("fortress_courtyard", "Внутренний двор", 300, 18, "dungeon"),
    Place("fortress_gallery", "Стрелковая галерея", 286, 27, "dungeon"),
    Place("fortress_rampart", "Обход стены", 314, 27, "dungeon"),
    Place("fortress_mess", "Солдатская трапезная", 300, 36, "dungeon"),
    Place("fortress_palisade", "Разбитые баррикады", 286, 45, "dungeon"),
    Place("fortress_sallyport", "Тайная калитка", 314, 45, "dungeon"),
    Place("fortress_watch", "Зал воротной стражи", 300, 12, "dungeon"),
    Place("fortress_foundry_entry", "Лестница в литейную", 300, 36, "dungeon"),
    Place("fortress_workshop", "Мастерские", 288, 36, "dungeon"),
    Place("fortress_furnace", "Остывшие горны", 312, 36, "dungeon"),
    Place("fortress_aqueduct", "Охладительный канал", 300, 118, "dungeon"),
    Place("fortress_smelter", "Плавильные печи", 286, 127, "dungeon"),
    Place("fortress_slag", "Отвод шлака", 314, 127, "dungeon"),
    Place("fortress_depot", "Склад слитков", 300, 136, "dungeon"),
    Place("fortress_crane", "Зал подъёмников", 286, 145, "dungeon"),
    Place("fortress_casting", "Литейные формы", 314, 145, "dungeon"),
    Place("fortress_foundry", "Литейный зал", 300, 48, "dungeon"),
    Place("fortress_vault_entry", "Лестница в твердыню", 300, 72, "dungeon"),
    Place("fortress_runeworks", "Рунная мастерская", 288, 72, "dungeon"),
    Place("fortress_treasury", "Казна Затвора", 312, 72, "dungeon"),
    Place("fortress_grotto", "Кристальный грот", 300, 218, "dungeon"),
    Place("fortress_catacombs", "Рунные гробницы", 286, 227, "dungeon"),
    Place("fortress_library", "Каменная летопись", 314, 227, "dungeon"),
    Place("fortress_sanctum", "Чертог предков", 300, 236, "dungeon"),
    Place("fortress_observatory", "Зал звёздных карт", 286, 245, "dungeon"),
    Place("fortress_crypt", "Склеп каменных королей", 314, 245, "dungeon"),
    Place("fortress_keep", "Тронный зал", 300, 84, "dungeon"),
)}
EDGES = (
    ("square", "tavern"), ("tavern", "tavern_upper"), ("square", "town_hall"), ("tavern", "temple"),
    ("temple", "town_hall"), ("town_hall", "house_1"), ("tavern", "house_2"),
    ("square", "house_3"), ("town_hall", "house_4"), ("square", "field"), ("square", "crossroads"), ("crossroads", "field"),
    ("square", "guild_gate"), ("guild_gate", "crossroads"), ("guild_gate", "field"),
    ("guild_gate", "guild_reception"),
    ("guild_reception", "guild_training"), ("guild_reception", "guild_office"),
    ("guild_training", "guild_office"), ("guild_office", "guild_kennel"),
    ("guild_reception", "guild_board"),
    ("guild_gate", "arena"), ("arena", "mountain_pass"),
    ("crossroads", "forest"), ("crossroads", "dungeon_entry"), ("dungeon_entry", "dungeon_landing"), ("dungeon_landing", "archive"),
    ("archive", "pantry"), ("archive", "antechamber"), ("antechamber", "boss_room"),
    ("pantry", "exit_passage"), ("antechamber", "exit_passage"),
    ("tavern", "market"), ("market", "square"),
    ("market", "smithy"),
    ("smithy", "coast_road"), ("coast_road", "sea_pier"), ("coast_road", "trade_port"),
    ("square", "hospital"), ("market", "hospital"),
    ("tavern", "alley"), ("alley", "town_hall"), ("alley", "temple"),
    ("crossroads", "creek"), ("creek", "forest"),
    ("crossroads", "quarry"), ("quarry", "dungeon_entry"),
    ("creek", "ferry"), ("creek", "ford"), ("ford", "forest"),
    ("quarry", "quarry_office"), ("quarry_office", "quarry_upper"),
    ("quarry", "quarry_upper"),
    ("exit_passage", "records_vault"), ("records_vault", "cistern"),
    ("cistern", "maintenance"), ("cistern", "warden_room"),
    ("maintenance", "boss_room"),
    ("records_vault", "pump_room"), ("pump_room", "maintenance"),
    ("archive", "reliquary"), ("reliquary", "antechamber"), ("archive", "overseer_room"),
    ("square", "west_post"), ("west_post", "watch_oak"),
    ("crossroads", "charcoal_camp"), ("charcoal_camp", "cold_kiln"),
    ("forest", "forest_camp"), ("forest_camp", "forest_cairn"), ("forest_camp", "mountain_pass"),
    ("guild_gate", "east_post"), ("east_post", "signal_tower"),
    ("guild_gate", "mountain_pass"), ("mountain_pass", "fortress_gate"),
    *((ground.access, key) for key, ground in HUNTING_GROUNDS.items()),
    ("old_cellar", "cellar_steps"), ("cellar_steps", "cellar_store"), ("cellar_store", "cellar_vault"),
)
FORTRESS_FLOORS = (
    ("fortress_entry", "fortress_barracks", "fortress_armory", "fortress_courtyard",
     "fortress_gallery", "fortress_rampart", "fortress_mess", "fortress_palisade", "fortress_sallyport", "fortress_watch"),
    ("fortress_foundry_entry", "fortress_workshop", "fortress_furnace", "fortress_aqueduct",
     "fortress_smelter", "fortress_slag", "fortress_depot", "fortress_crane", "fortress_casting", "fortress_foundry"),
    ("fortress_vault_entry", "fortress_runeworks", "fortress_treasury", "fortress_grotto",
     "fortress_catacombs", "fortress_library", "fortress_sanctum", "fortress_observatory", "fortress_crypt", "fortress_keep"),
)
FORTRESS_BIOMES = (("bastion", "Казармы"), ("foundry", "Литейная"), ("depths", "Рунная твердыня"))
FORTRESS_GUARD_ROOMS = frozenset(rooms[-1] for rooms in FORTRESS_FLOORS)
FORTRESS_PACK_ROOMS = frozenset(room for rooms in FORTRESS_FLOORS for room in (rooms[4], rooms[5], rooms[7], rooms[8]))
FORTRESS_SUPPLY_ROOMS = frozenset(room for rooms in FORTRESS_FLOORS for room in (rooms[3], rooms[6]))
FORTRESS_ROOMS = {room: floor for floor, rooms in enumerate(FORTRESS_FLOORS, 1) for room in rooms}
FORTRESS_PORTALS = (("fortress_gate", "fortress_entry"), ("fortress_watch", "fortress_foundry_entry"),
                    ("fortress_foundry", "fortress_vault_entry"))
UNDERGROUND = frozenset(place.id for place in PLACES.values()
                        if place.zone == "dungeon" and place.id != "dungeon_entry")
CELLAR_ROOMS = ("cellar_steps", "cellar_store", "cellar_vault", "cellar_cistern", "cellar_hollows")
CELLAR_PORTAL = frozenset(("old_cellar", CELLAR_ROOMS[0]))
DUNGEON = UNDERGROUND - FORTRESS_ROOMS.keys() - set(CELLAR_ROOMS)
GUILD_PLACES = frozenset(place.id for place in PLACES.values() if place.zone == "guild")
SAFE_ZONES = frozenset(("town", "guild"))
NEIGHBORS = {node: tuple(b if a == node else a for a, b in EDGES if node in (a, b))
             for node in PLACES}
PUBLIC_MAP = PLACES.keys() - UNDERGROUND
POSITIONS = {name: (place.x, place.y) for name, place in PLACES.items()}
VISITS = building_visits(POSITIONS)
archive_x, archive_z = POSITIONS["dungeon_entry"]
VISITS["dungeon_entry"] = ((archive_x, archive_z - 0.60), (archive_x, archive_z - 1.90))
TAVERN_FLOORS = frozenset(("tavern", "tavern_upper"))
tx, tz = POSITIONS["tavern"]
yaw = TOWN_BUILDINGS["tavern"][2]


def _tavern_waypoints():
    foot, top = TAVERN_LAYOUT["stair_foot"], TAVERN_LAYOUT["stair_top"]
    corridor = TAVERN_LAYOUT["corridor_z"]
    door, approach = TAVERN_LAYOUT["bed_door"], TAVERN_LAYOUT["bed_approach"]
    return ((0.0, 0.0, -1.02), (foot[0], 0.0, -1.02), foot, top, (top[0], top[1], corridor),
            (door[0], door[1], corridor), door, approach)


def _tavern_world_route(waypoints):
    return tuple((round(tx + x * cos(yaw) + z * sin(yaw), 4),
                  round(tz - x * sin(yaw) + z * cos(yaw), 4), height)
                 for x, height, z in waypoints)


TAVERN_ROUTE = _tavern_world_route(_tavern_waypoints())
ARRIVALS = {**POSITIONS, **{name: path[-1] for name, path in VISITS.items()},
            "tavern_upper": TAVERN_ROUTE[-1][:2]}
SURFACE = Surface({name: POSITIONS[name] for name in PUBLIC_MAP if name != "tavern_upper"})
GUILD_INTERIOR = BuildingInterior(POSITIONS, GUILD, ("guild_reception", "guild_training", "guild_office"),
                                  extra_boxes=((58.4, 12.95, 1.55, .24), (58.65, 19.03, 1.18, .52),
                                               (58.65, 19.89, 1.01, .175), (58.65, 18.17, 1.01, .175),
                                               (62.15, 20.28, 1.18, .52), (62.15, 21.14, 1.01, .175),
                                               (62.15, 19.42, 1.01, .175),
                                               *(fixture[1:] for fixture in GUILD_FURNISHINGS)))
PORTAL = frozenset(("dungeon_entry", "dungeon_landing"))
PORTALS = frozenset((PORTAL, CELLAR_PORTAL, *map(frozenset, FORTRESS_PORTALS)))
ROOM_SIZES = {
    "dungeon_landing": (3, 2), "archive": (4, 3), "pantry": (4, 4),
    "antechamber": (3, 3), "boss_room": (5, 4), "exit_passage": (2, 3),
    "records_vault": (4, 4), "cistern": (4, 4), "maintenance": (3, 2),
    "overseer_room": (4, 4), "warden_room": (4, 3), "pump_room": (2, 3), "reliquary": (3, 4),
}
BENDS = {
    ("archive", "overseer_room"): ((212, -5), (236, -5)),
    ("antechamber", "boss_room"): ((212, 24),),
    ("archive", "reliquary"): ((224, 0),),
    ("maintenance", "boss_room"): ((224, 36),),
    ("pump_room", "maintenance"): ((208, 30), (216, 30)),
}


def _dungeon_path(a, b):
    if (b, a) in BENDS:
        return (POSITIONS[a], *reversed(BENDS[b, a]), POSITIONS[b])
    return (POSITIONS[a], *BENDS.get((a, b), ()), POSITIONS[b])


def _room_tiles(center, size):
    x, y = center
    rx, ry = size
    return {(x + i, y + j) for i in range(-rx, rx + 1) for j in range(-ry, ry + 1)
            if (abs(i), abs(j)) != (rx, ry)}


def _corridor_tiles(path):
    tiles = set()
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        tiles.update((x, y) for x in range(min(ax, bx) - 1, max(ax, bx) + 2)
                     for y in range(min(ay, by) - 1, max(ay, by) + 2))
    return tiles


DUNGEON_EDGES = tuple(edge for edge in EDGES if set(edge) <= DUNGEON)
CELLAR_EDGES = tuple(edge for edge in EDGES if set(edge) <= set(CELLAR_ROOMS))
SIGHT_DISTANCE = 9.0


@dataclass(frozen=True)
class DungeonPlan:
    centers: dict
    paths: dict
    rooms: dict
    fixtures: dict
    neighbors: dict
    floor: frozenset
    bounds: tuple

    def path(self, origin, destination):
        if (origin, destination) in self.paths:
            return self.paths[origin, destination]
        return self.paths[destination, origin][::-1]

    def visible_layout(self, rooms, corridors, lead=()):
        floor = set().union(*(self.rooms[room] for room in rooms))
        for edge in corridors:
            floor.update(_corridor_tiles(self.paths[edge]))
        if lead:
            floor.update(_corridor_tiles(lead))
        openings = {(x, y, dx, dy) for x, y in floor for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                    if (x + dx, y + dy) in self.floor and (x + dx, y + dy) not in floor}
        return {"bounds": self.bounds, "tiles": sorted(floor), "openings": sorted(openings)}


def _axis_positions(values, rng):
    values = sorted(values)
    positions = {values[0]: values[0]}
    for left, right in zip(values, values[1:]):
        positions[right] = positions[left] + right - left + rng.randrange(0, 5)
    return positions


@lru_cache(maxsize=96)
def cellar_plan(seed=None, visit_id=0):
    entry, store, vault, *extra = CELLAR_ROOMS
    if not visit_id:
        # Keep the layout of expeditions that were already in progress when the save was made.
        centers = {room: POSITIONS[room] for room in (entry, store, vault)}
        paths = {edge: _dungeon_path(*edge) for edge in CELLAR_EDGES}
        sizes = {entry: (3, 2), store: (3, 3), vault: (3, 3)}
        return _build_plan(centers, paths, sizes, Random("old-cellar"))
    rng = Random(f"old-cellar-v1:{seed}:{visit_id}")
    order = (entry, store, *rng.sample(extra, rng.randint(0, 2)), vault)
    centers = {entry: POSITIONS[entry]}
    sizes = {entry: (3, 2)}
    paths = {}
    side = rng.choice((-1, 1))
    for index, (origin, room) in enumerate(zip(order, order[1:])):
        x, z = centers[origin]
        next_z = z - rng.randint(8, 11)
        next_x = x + side * rng.randint(8, 11) if index else x
        centers[room] = (next_x, next_z)
        sizes[room] = (rng.randint(3, 4), rng.randint(2, 3))
        paths[origin, room] = ((x, z), (x, next_z), (next_x, next_z)) if next_x != x else ((x, z), (x, next_z))
        side *= -1
    return _build_plan(centers, paths, sizes, rng)


@lru_cache(maxsize=48)
def dungeon_plan(seed=None, delve_id=0):
    edges = DUNGEON_EDGES
    centers = {room: POSITIONS[room] for room in sorted(DUNGEON)}
    paths = {edge: _dungeon_path(*edge) for edge in edges}
    sizes = dict(ROOM_SIZES)
    rng = Random(f"dungeon-v1:{seed}:{delve_id}")
    if delve_id:
        # Keep contract rooms reachable while changing hallway lengths, room outlines
        # and the way the sealed room connects to the main circuit.
        closed = rng.choice((None, ("archive", "reliquary"), ("reliquary", "antechamber")))
        paths.pop(closed, None)
        points = set(centers.values()).union(*(path for path in paths.values()))
        xs = _axis_positions({x for x, _ in points}, rng)
        ys = _axis_positions({y for _, y in points}, rng)
        reflected = rng.choice((False, True))

        def relocate(point):
            x, y = point
            return (438 - xs[x] if reflected else xs[x], ys[y])

        branch_rooms = {"warden_room": "overseer_room", "overseer_room": "warden_room"} if rng.randrange(2) else {}
        def role(room):
            return branch_rooms.get(room, room)

        centers = {role(room): relocate(point) for room, point in centers.items()}
        paths = {(role(a), role(b)): tuple(map(relocate, path)) for (a, b), path in paths.items()}
        sizes = {role(room): (rx + rng.randrange(2), ry + rng.randrange(2))
                 for room, (rx, ry) in sizes.items()}
    return _build_plan(centers, paths, sizes, rng)


@lru_cache(maxsize=48)
def fortress_plan(seed, delve_id):
    rng = Random(f"fortress-v2:{seed}:{delve_id}")
    centers, paths, sizes = {}, {}, {}
    for floor, rooms in enumerate(FORTRESS_FLOORS):
        entry, *wings = rooms
        x, y = 300 + rng.randint(-3, 3), floor * 105
        centers[entry] = (x, y)
        for left, right, junction in zip(wings[::3], wings[1::3], wings[2::3]):
            if rng.randrange(2):
                left, right = right, left
            next_y = y + rng.randint(20, 25)
            centers.update({junction: (x, next_y), left: (x - rng.randint(14, 19), (y + next_y) // 2),
                            right: (x + rng.randint(14, 19), (y + next_y) // 2)})
            edges = [(entry, left), (entry, right), (left, junction), (right, junction)]
            closed = rng.randrange(5)
            if closed < len(edges):
                edges.pop(closed)
            for a, b in edges:
                start, end = centers[a], centers[b]
                corner = (end[0], start[1]) if a == entry else (start[0], end[1])
                paths[a, b] = (start, corner, end)
            entry, y = junction, next_y
        sizes.update({room: (rng.randint(4, 6), rng.randint(3, 5)) for room in rooms})
    return _build_plan(centers, paths, sizes, rng, FORTRESS_PORTALS)


def _build_plan(centers, paths, sizes, rng, portals=()):
    rooms = {room: _room_tiles(center, sizes[room]) for room, center in centers.items()}
    corridor_tiles = set().union(*(_corridor_tiles(path) for path in paths.values()))
    fixtures = {}
    for room, tiles in rooms.items():
        x, y = centers[room]
        # Keep props in perimeter pockets beyond the walking lanes and combat space.
        pockets = sorted((i, j) for i, j in tiles - corridor_tiles
                         if max(abs(x - i), abs(y - j)) >= 3)
        rng.shuffle(pockets)
        posts = [(i + 0.21 * ((i < x) - (i > x)), j + 0.21 * ((j < y) - (j > y))) for i, j in pockets]
        if posts:
            first, *others = posts
            posts = [first, *(point for point in others if _segment_distance(point, (x, y), first) >= 0.95)]
        fixtures[room] = tuple(posts[:3])
    floor = frozenset(corridor_tiles.union(*rooms.values()))
    xs, ys = zip(*floor)
    bounds = min(xs) - 2, min(ys) - 2, max(xs) + 2, max(ys) + 2
    neighbors = {room: tuple(other for other in NEIGHBORS[room] if other not in UNDERGROUND)
                 + tuple(b if a == room else a for a, b in (*paths, *portals) if room in (a, b))
                 for room in centers}
    return DungeonPlan(centers, paths, rooms, fixtures, neighbors, floor, bounds)


def visible_path(path, distance):
    result = [path[0]]
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        length = hypot(bx - ax, by - ay)
        if distance < length:
            step = max(0, int(distance))
            if step:
                result.append((ax + (bx - ax) * step // int(length),
                               ay + (by - ay) * step // int(length)))
            break
        result.append((bx, by))
        distance -= length
    return tuple(result)


def dungeon_layout(rooms):
    plan = dungeon_plan()
    return plan.visible_layout(rooms, (edge for edge in DUNGEON_EDGES if set(edge) <= rooms))


@cache
def open_route(origin, destination, *, follow_roads=True):
    # Share the exact same trail in the two directions.
    if origin > destination:
        return open_route(destination, origin, follow_roads=follow_roads)[::-1]
    stops = {origin, destination}
    if stops == TAVERN_FLOORS:
        return tavern_stair_route(origin)[0]
    if stops in PORTALS:
        return (POSITIONS[origin], POSITIONS[destination])
    if stops <= set(CELLAR_ROOMS):
        return cellar_plan().path(origin, destination)
    if stops <= DUNGEON:
        return _dungeon_path(origin, destination)
    start, goal = POSITIONS[origin], POSITIONS[destination]
    if stops <= GUILD_PLACES:
        return GUILD_INTERIOR.route(start, goal)
    if follow_roads and ("guild_gate" in stops or any(PLACES[place].zone == "outdoors" for place in stops)):
        return SURFACE.road_route(start, goal)
    return SURFACE.route(start, goal)



@cache
def tavern_stair_route(origin, bed=None):
    waypoints = TAVERN_ROUTE
    if bed is not None:
        x = TAVERN_BED_X[bed]
        door, height, z = TAVERN_LAYOUT["bed_door"]
        door = -3.89 if bed < 3 else door
        waypoints = _tavern_world_route((*_tavern_waypoints()[:5],
                                        (door, height, TAVERN_LAYOUT["corridor_z"]),
                                        (door, height, z), (door, height, -6.32), (x, height, -6.32)))
    route = ((ARRIVALS["tavern"][0], ARRIVALS["tavern"][1], 0.0), *waypoints)
    if origin == "tavern_upper":
        route = route[::-1]
    return tuple((x, z) for x, z, _ in route), tuple(height for _, _, height in route)


@cache
def travel_path(origin, destination, *, follow_roads=True):
    if {origin, destination} == TAVERN_FLOORS:
        return tavern_stair_route(origin)[0]
    path = open_route(origin, destination, follow_roads=follow_roads)
    if not path:
        return ()
    return with_visits(origin, destination, path)


def with_visits(origin, destination, path):
    return (*reversed(VISITS.get(origin, ())), *path, *VISITS.get(destination, ()))


def unlocked_surface_edges(local_quests):
    return tuple(quest.unlock for key, quest in LOCAL_QUESTS.items()
                 if quest.unlock and local_quests.get(key) == "rewarded")


def next_hop(start, destination, plan=None, extra_edges=()):
    """Первый шаг к цели; при недостижимой цели возвращает start («некуда идти»)."""
    queue = deque([(start, start)])
    visited = {start}
    while queue:
        node, first = queue.popleft()
        if node == destination:
            return first
        neighbors = plan.neighbors.get(node, NEIGHBORS[node]) if plan is not None else NEIGHBORS[node]
        neighbors += tuple(b if a == node else a for a, b in extra_edges if node in (a, b))
        for neighbor in neighbors:
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append((neighbor, neighbor if node == start else first))
    return start


SURFACE_PLACES = frozenset(
    place.id for place in PLACES.values()
    if place.zone in ("town", "outdoors") and place.id != "tavern_upper"
) | {"guild_gate", "dungeon_entry"}
# Натянутый обход не должен подходить к известному посту противника ближе,
# чем зона его внимания: иначе быстрый путь несёт несопоставимый риск засады.
RISK_POST_RADIUS = 3.85


@dataclass(frozen=True)
class JourneyLeg:
    origin: str
    destination: str
    path: tuple
    ticks: int


@dataclass(frozen=True)
class Journey:
    """Проходимый план от текущего положения к конечной цели с остановками."""
    goal: str
    legs: tuple          # участки движения; транзитные места визитов не создают
    stops: tuple         # обязательные остановки с визитом
    reasons: dict        # причина каждой остановки: действие по цели, лечение, закупка, встреча, разведка, смена плана
    transit: tuple       # места, пройденные насквозь без визита
    path: tuple          # проходимая геометрия всех участков
    length: float
    ticks: int           # ожидаемое время без учёта эффектов
    exposed: float       # доля пути вне укрытий
    crossings: tuple     # точки переправ через реку


def _surface_chain(origin, goal, extra_edges=(), blocked=frozenset()):
    if origin == goal:
        return (origin,)
    queue = deque([origin])
    previous = {origin: None}
    while queue:
        node = queue.popleft()
        neighbors = NEIGHBORS[node] + tuple(b if a == node else a for a, b in extra_edges if node in (a, b))
        for neighbor in neighbors:
            if neighbor in previous or neighbor in blocked:
                continue
            if neighbor not in SURFACE_PLACES:
                continue
            previous[neighbor] = node
            if neighbor == goal:
                chain = [neighbor]
                while chain[-1] != origin:
                    chain.append(previous[chain[-1]])
                return tuple(reversed(chain))
            queue.append(neighbor)
    return None


def _run_ticks(a, b, length, tracking_speed):
    if tracking_speed and all(PLACES[place].zone in ("outdoors", "guild") for place in (a, b)):
        speed = tracking_speed
    else:
        speed = 3.5 if a in VISITS or b in VISITS else 4.6
    return max(8, ceil(length / (speed * TICK_SECONDS)))


def _risk_guard(posts, radius):
    """Отклонить натянутый сегмент, выходящий вне укрытий к известному посту противника."""
    if not posts:
        return None

    def guard(a, b):
        leg = dist(a, b)
        steps = max(1, ceil(leg / 0.5))
        for index in range(steps + 1):
            point = tuple(a[j] + (b[j] - a[j]) * index / steps for j in (0, 1))
            if any(dist(point, post) <= radius for post in posts) and not SURFACE.sheltered(point):
                return False
        return True

    return guard


def _river_crossings(path):
    samples = []
    for a, b in zip(path, path[1:]):
        leg = dist(a, b)
        steps = max(1, ceil(leg / 0.25))
        for index in range(steps + 1):
            point = tuple(a[j] + (b[j] - a[j]) * index / steps for j in (0, 1))
            if _near_line(point, RIVER, RIVER_RADIUS):
                samples.append(point)
    clusters = []
    for point in samples:
        if clusters and dist(clusters[-1][-1], point) <= 0.75:
            clusters[-1].append(point)
        else:
            clusters.append([point])
    return tuple(tuple(sum(p[j] for p in cluster) / len(cluster) for j in (0, 1)) for cluster in clusters)


def plan_journey(origin, goal, *, via=(), extra_edges=(), blocked=frozenset(), risk_posts=(),
                 tracking_speed=None, keep_roads=False):
    """Построить проходимый путь от origin к goal через обязательные остановки.

    Транзитные места проходятся насквозь. Вернуть None, если маршрут
    по поверхности не прокладывается."""
    requested = tuple(via.items()) if hasattr(via, "items") else tuple((place, "") for place in via)
    stops = tuple(dict.fromkeys(place for place, _ in requested if place not in (origin, goal)))
    journey = _plan_journey(origin, goal, stops, tuple(extra_edges), frozenset(blocked), tuple(risk_posts),
                            tracking_speed, keep_roads)
    return replace(journey, reasons=dict(requested)) if journey else None


@lru_cache(maxsize=512)
def _plan_journey(origin, goal, stops, extra_edges, blocked, risk_posts, tracking_speed, keep_roads):
    places = (origin, *stops, goal)
    if origin == goal or any(place not in SURFACE_PLACES for place in places):
        return None
    guard = _risk_guard(risk_posts, RISK_POST_RADIUS)
    legs, full_path, transit = [], [], []
    for start, end in zip(places, places[1:]):
        run = _surface_chain(start, end, extra_edges, blocked)
        if run is None:
            return None
        transit.extend(run[1:-1])
        path = []
        for a, b in zip(run, run[1:]):
            core = open_route(a, b)
            if not core:
                return None
            path.extend(core if not path or path[-1] != core[0] else core[1:])
        pulled = tuple(path) if keep_roads else SURFACE.shortcut(tuple(path), guard)
        visit_path = with_visits(start, end, pulled)
        length = sum(dist(a, b) for a, b in zip(visit_path, visit_path[1:]))
        legs.append(JourneyLeg(start, end, pulled, _run_ticks(start, end, length, tracking_speed)))
        full_path.extend(visit_path if not full_path else visit_path[1:])
    full_path = tuple(full_path)
    crossings = _river_crossings(full_path)
    if any(SURFACE.river_blocked(crossing) for crossing in crossings):
        return None
    exposed = 0.0
    for a, b in zip(full_path, full_path[1:]):
        leg = dist(a, b)
        steps = max(1, ceil(leg / 0.5))
        exposed += sum(leg / steps for index in range(steps)
                       if not SURFACE.sheltered(tuple(a[j] + (b[j] - a[j]) * index / steps for j in (0, 1))))
    length = sum(dist(a, b) for a, b in zip(full_path, full_path[1:]))
    return Journey(goal, tuple(legs), stops, {}, tuple(transit), full_path, length,
                   sum(leg.ticks for leg in legs), exposed / length if length else 0.0, crossings)


def map_snapshot(known_rooms, plan, corridors, lead=(), *, open_routes=(), floor=None, fortress_locked=True):
    known_rooms = known_rooms & plan.rooms.keys()
    if floor:
        known_rooms &= set(FORTRESS_FLOORS[floor - 1])
    corridors = {edge for edge in corridors if set(edge) <= known_rooms and edge in plan.paths}
    seen = PUBLIC_MAP | known_rooms
    edges = [edge for edge in EDGES if edge not in (*DUNGEON_EDGES, *CELLAR_EDGES)] + sorted(corridors)
    edges.extend(open_routes)
    nodes = []
    for place in PLACES.values():
        if place.id not in seen:
            continue
        node = dict(asdict(place), arrival=ARRIVALS[place.id])
        if place.id == "tavern_upper":
            node["x"], node["y"] = ARRIVALS[place.id]
            node["height"] = TAVERN_ROUTE[-1][2]
        if place.id in UNDERGROUND:
            node["x"], node["y"] = node["arrival"] = plan.centers[place.id]
            node["fixtures"] = plan.fixtures[place.id]
            if place.id in DUNGEON:
                tiles = plan.rooms[place.id]
                node["room_extent"] = (max(abs(x - node["x"]) for x, _ in tiles),
                                       max(abs(z - node["y"]) for _, z in tiles))
            if place.id in ("cellar_cistern", "cellar_hollows"):
                node["water_tiles"] = sorted(plan.rooms[place.id])
            if place.id in FORTRESS_SUPPLY_ROOMS:
                node["supply"] = True
        if place.id == CELLAR_ROOMS[0] or any(place.id in edge for edge in FORTRESS_PORTALS):
            node["portal"] = True
        if place.id == "fortress_gate":
            node["entrance"] = True
            node["locked"] = fortress_locked
        nodes.append(node)
    layout = plan.visible_layout(known_rooms, corridors, lead)
    if CELLAR_ROOMS[0] in plan.rooms:
        layout.update(biome="cellar", biome_name="Старый погреб")
    if floor:
        xs, ys = zip(*(tile for room in FORTRESS_FLOORS[floor - 1] for tile in plan.rooms[room]))
        layout["bounds"] = min(xs) - 2, min(ys) - 2, max(xs) + 2, max(ys) + 2
        layout["biome"], layout["biome_name"] = FORTRESS_BIOMES[floor - 1]
    return {"nodes": nodes, "edges": [edge for edge in edges if set(edge) <= seen],
            "opened_routes": [{"id": a + ":" + b, "path": travel_path(a, b)} for a, b in open_routes],
            "dungeon": layout,
            "terrain": SURFACE.layout}
