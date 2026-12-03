"""Места и авторские реплики импульсов вселения."""

from math import dist

from .campaign_map import ARRIVALS, PLACES


OUTDOOR_FIND_SITES = {"field", "forest", "creek", "quarry", "quarry_upper", "sea_pier", "trade_port",
                      "west_post", "east_post", "forest_camp", "charcoal_camp"}
WATER_SITES = {"creek", "sea_pier", "trade_port", "cistern"}
VIEWS = {"field", "quarry", "quarry_upper", "west_post", "east_post", "forest_camp"}
RECREATION_LINES = {
    "skip_stone": "Ещё один скачок. Камешек пока не сдался.",
    "wish": "Монетку не достать. Желание пока при мне.",
    "missed_wish": "Монетка ушла в щель. Придётся пожелать без неё.",
    "tavern_song": "Кружка на месте. Теперь можно дослушать припев.",
    "pet_animal": "Ну здравствуй. Дай почешу за ухом.",
    "dance": "Ноги сами вспомнили пару шагов.",
    "take_view": "Запомню, как здесь выглядит дорога.",
}
REFUSALS = {
    "busy": "Некогда. Сейчас другое дело.", "tired": "Сил пока маловато.",
    "no_mood": "Сегодня что-то не тянет.", "principle": "Пожалуй, воздержусь.",
}


def select_inspection(objects, position, forward, radius=3):
    candidates = []
    for obj in objects:
        point = obj["position"]
        length = dist(point, position)
        ahead = sum((target - current) * heading for target, current, heading in zip(point, position, forward))
        if length <= radius and (length <= .1 or ahead > 0):
            candidates.append((length, obj["id"], obj))
    return min(candidates, default=(None, None, None))[2]


def nearby_scene(campaign, site, position, *, radius=8):
    objects = []
    for location, place in PLACES.items():
        if location not in ARRIVALS or place.zone not in {"town", "guild"} or location == "square":
            continue
        point = ARRIVALS[location]
        if dist(position, point) <= radius:
            objects.append({"id": location, "kind": "building", "name": place.label, "position": list(point)})
    if site in campaign.chests and campaign.chests[site]["state"] != "open":
        objects.append({"id": site, "kind": "chest", "name": "Сундук", "position": list(ARRIVALS[site])})
    if site in {"temple", "tavern", "guild_board", "square"}:
        kind, label = {"temple": ("relic", "Свечи у храмового алтаря"), "tavern": ("sign", "Вывеска таверны"),
                       "guild_board": ("sign", "Доска гильдии"), "square": ("sign", "Столб с городскими объявлениями")}[site]
        objects.append({"id": f"notice:{site}", "kind": kind, "name": label, "position": list(ARRIVALS[site])})
    return objects
