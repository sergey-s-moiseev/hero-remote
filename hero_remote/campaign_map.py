"""Фиксированный граф мира и видимая игроку карта."""
from collections import deque
from dataclasses import asdict, dataclass
from functools import cache

from .terrain import BuildingInterior, DUNGEON_SITE, GUILD, Surface, building_visits


@dataclass(frozen=True)
class Place:
    id: str
    label: str
    x: float
    y: float
    zone: str


PLACES = {place.id: place for place in (
    Place("square", "Площадь трёх справок", 0, 0.8, "town"),
    Place("tavern", "Таверна «Увольнительная»", 0, -4.5, "town"),
    Place("town_hall", "Ратуша", 5.2, -3.2, "town"),
    Place("temple", "Храм", -5.0, -0.3, "town"),
    Place("house_1", "Дом архивариуса", 10.1, -4.4, "town"),
    Place("house_2", "Дом трактирщицы", -7.0, -4.7, "town"),
    Place("house_3", "Дом смотрителя", 6.0, 4.5, "town"),
    Place("house_4", "Дом дозорной", 9.6, -1.5, "town"),
    Place("market", "Рыночный двор · аукцион", -3.7, 3.3, "town"),
    Place("smithy", "Кузня", -8.1, 4.60, "town"),
    Place("alley", "Переулок печатников", -3.2, -2.8, "town"),
    Place("field", "Учебное поле", 17.1, 1.8, "outdoors"),
    Place("forest", "Лесная межа", 44, -11.2, "outdoors"),
    Place("creek", "Тропа вдоль ручья", 25.5, -10, "outdoors"),
    Place("quarry", "Старая каменоломня", 26, 17, "outdoors"),
    Place("guild_gate", "Гильдия приключенцев", 50.7, 16, "guild"),
    Place("guild_reception", "Приёмная гильдии", 55.2, 16, "guild"),
    Place("guild_board", "Доска объявлений", 58.4, 14.2, "guild"),
    Place("guild_training", "Зал наставника", 62.3, 10.2, "guild"),
    Place("guild_office", "Кабинет распорядителя рангов", 68, 16, "guild"),
    Place("dungeon_entry", "Ворота списанных подвигов", 79.7, 16, "dungeon"),
    Place("archive", "Архив списанных подвигов", 84.2, 16, "dungeon"),
    Place("pantry", "Кладовая", 85.9, 20.5, "dungeon"),
    Place("antechamber", "Подземная караульная", 91.3, 10.2, "dungeon"),
    Place("boss_room", "Кабинет начальника подземелья", 97, 16, "dungeon"),
    Place("exit_passage", "Служебный коридор", 90, 21.6, "dungeon"),
    Place("records_vault", "Хранилище бланков", 88.1, 23.9, "dungeon"),
    Place("cistern", "Подземная цистерна", 93.2, 24, "dungeon"),
    Place("maintenance", "Ремонтный лаз", 96.4, 20.8, "dungeon"),
    Place("pump_room", "Насосная", 93.8, 18.2, "dungeon"),
    Place("reliquary", "Опечатанная кладовая", 86.2, 9.1, "dungeon"),
)}
EDGES = (
    ("square", "tavern"), ("square", "town_hall"), ("tavern", "temple"),
    ("temple", "town_hall"), ("town_hall", "house_1"), ("tavern", "house_2"),
    ("square", "house_3"), ("town_hall", "house_4"), ("square", "field"),
    ("square", "guild_gate"), ("guild_gate", "field"), ("guild_gate", "guild_reception"),
    ("guild_reception", "guild_training"), ("guild_reception", "guild_office"),
    ("guild_training", "guild_office"),
    ("guild_reception", "guild_board"),
    ("field", "forest"), ("field", "dungeon_entry"), ("dungeon_entry", "archive"),
    ("archive", "pantry"), ("archive", "antechamber"), ("antechamber", "boss_room"),
    ("pantry", "exit_passage"), ("antechamber", "exit_passage"),
    ("tavern", "market"), ("market", "square"),
    ("market", "smithy"),
    ("tavern", "alley"), ("alley", "town_hall"), ("alley", "temple"),
    ("field", "creek"), ("creek", "forest"),
    ("field", "quarry"), ("quarry", "dungeon_entry"),
    ("exit_passage", "records_vault"), ("records_vault", "cistern"),
    ("pantry", "records_vault"), ("cistern", "maintenance"),
    ("maintenance", "exit_passage"), ("maintenance", "boss_room"),
    ("records_vault", "pump_room"), ("pump_room", "maintenance"),
    ("archive", "reliquary"), ("reliquary", "antechamber"),
)
DUNGEON = frozenset(place.id for place in PLACES.values() if place.zone == "dungeon")
GUILD_PLACES = frozenset(place.id for place in PLACES.values() if place.zone == "guild")
SAFE_ZONES = frozenset(("town", "guild"))
NEIGHBORS = {node: tuple(b if a == node else a for a, b in EDGES if node in (a, b))
             for node in PLACES}
PUBLIC_MAP = PLACES.keys() - DUNGEON | {"dungeon_entry"}
POSITIONS = {name: (place.x, place.y) for name, place in PLACES.items()}
VISITS = building_visits(POSITIONS)
ARRIVALS = {**POSITIONS, **{name: path[-1] for name, path in VISITS.items()}}
SURFACE = Surface({name: POSITIONS[name] for name in PUBLIC_MAP})
GUILD_INTERIOR = BuildingInterior(POSITIONS, GUILD, ("guild_reception", "guild_training", "guild_office"),
                                  extra_boxes=((58.4, 12.95, 1.55, .24), (58.65, 19.03, 1.18, .52),
                                               (62.15, 20.28, 1.18, .52)))
DUNGEON_INTERIOR = BuildingInterior(POSITIONS, DUNGEON_SITE, ("archive", "antechamber", "boss_room"),
                                    ("pantry", "exit_passage", "records_vault", "cistern", "maintenance",
                                     "pump_room", "reliquary"))


@cache
def open_route(origin, destination):
    # Share the exact same trail in the two directions.
    if origin > destination:
        return open_route(destination, origin)[::-1]
    stops = {origin, destination}
    if stops <= DUNGEON:
        terrain = DUNGEON_INTERIOR
    elif stops <= GUILD_PLACES:
        terrain = GUILD_INTERIOR
    else:
        terrain = SURFACE
    return terrain.route(POSITIONS[origin], POSITIONS[destination])



@cache
def travel_path(origin, destination):
    path = open_route(origin, destination)
    if not path:
        return ()
    return (*reversed(VISITS.get(origin, ())), *path, *VISITS.get(destination, ()))


def next_hop(start, destination):
    queue = deque([(start, start)])
    visited = {start}
    while queue:
        node, first = queue.popleft()
        if node == destination:
            return first
        for neighbor in NEIGHBORS[node]:
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append((neighbor, neighbor if node == start else first))
    raise ValueError("Нет пути")


def map_snapshot(known_rooms):
    seen = PUBLIC_MAP | known_rooms
    return {"nodes": [dict(asdict(place), arrival=ARRIVALS[place.id])
                      for place in PLACES.values() if place.id in seen],
            "edges": [[a, b] for a, b in EDGES if a in seen and b in seen],
            "dungeon_paths": [travel_path(a, b) for a, b in EDGES if {a, b} <= DUNGEON and a in seen and b in seen],
            "terrain": SURFACE.layout}
