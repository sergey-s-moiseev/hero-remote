"""Regional monsters and their base profiles, shared by combat and the art build."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Monster:
    name: str
    body: str
    level: int
    hp: int
    attack: int
    moveset: str
    tags: tuple[str, ...]
    surface_level: int = 0
    surface_hp: int = 0


MONSTERS = {
    "burrow_marten": Monster("Норная куница", "rat", 1, 16, 3, "blunt", ("beast", "vermin"), surface_hp=-1),
    "thorn_hare": Monster("Колючий заяц", "rat", 2, 18, 3, "blunt", ("beast",), surface_hp=1),
    "pollen_slug": Monster("Пыльцевый слизень", "forest", 2, 22, 3, "cast", ("vermin",), surface_hp=2),
    "reed_viper": Monster("Камышовая гадюка", "worm", 2, 17, 4, "thrust", ("beast",), surface_hp=-2),
    "river_otter": Monster("Речная выдра", "rat", 2, 21, 3, "blunt", ("beast",), surface_hp=1),
    "marsh_leech": Monster("Болотная пиявка", "worm", 3, 22, 3, "blunt", ("vermin",), surface_level=1, surface_hp=2),
    "reed_toad": Monster("Камышовая жаба", "toad", 3, 23, 4, "blunt", ("beast",), surface_hp=2),
    "moss_boar": Monster("Мшистый вепрь", "boar", 4, 35, 7, "blunt", ("beast",), surface_level=1, surface_hp=2),
    "night_wolf": Monster("Сумеречный волк", "boar", 5, 28, 8, "slash", ("beast",), surface_level=2),
    "ash_cap": Monster("Пепельная поганка", "fungus", 4, 32, 5, "cast", ("vermin",), surface_hp=2),
    "bark_weevil": Monster("Берёзовый долгоносик", "crawler", 3, 22, 4, "thrust", ("vermin",), surface_hp=1),
    "birch_wisp": Monster("Берёзовый огонёк", "bat", 4, 18, 4, "cast", ("construct",), surface_level=1, surface_hp=-2),
    "orchard_fox": Monster("Садовая лисица", "boar", 3, 22, 5, "slash", ("beast",), surface_hp=-1),
    "orchard_wasp": Monster("Яблоневая оса", "bat", 3, 17, 5, "thrust", ("vermin",), surface_hp=-3),
    "bramble_boar": Monster("Терновый секач", "boar", 4, 29, 5, "blunt", ("beast",), surface_level=1, surface_hp=2),
    "shale_crab": Monster("Сланцевый краб", "crawler", 4, 27, 5, "blunt", ("beast",), surface_level=1, surface_hp=2),
    "silt_crawler": Monster("Иловый ползун", "crawler", 3, 20, 5, "thrust", ("vermin",), surface_hp=-1),
    "mud_slug": Monster("Глинистый слизень", "forest", 3, 25, 4, "blunt", ("vermin",), surface_hp=2),
    "chalk_golem": Monster("Меловой голем", "dungeon", 6, 33, 6, "blunt", ("construct",), surface_level=2, surface_hp=3),
    "flint_beetle": Monster("Кремнёвый жук", "crawler", 4, 22, 6, "thrust", ("vermin",)),
    "quarry_gecko": Monster("Карьерный геккон", "toad", 4, 21, 5, "slash", ("beast",), surface_hp=-1),
    "soot_bat": Monster("Сажевый нетопырь", "bat", 4, 29, 7, "blunt", ("beast", "vermin")),
    "cellar_millipede": Monster("Подвальная многоножка", "crawler", 5, 39, 7, "thrust", ("vermin",)),
    "ossuary_sentry": Monster("Сторож костницы", "dungeon", 7, 56, 9, "slash", ("undead",)),
    "slag_hound": Monster("Шлаковая гончая", "boar", 12, 76, 12, "slash", ("construct", "beast")),
    "runestone_sentry": Monster("Рунный надзиратель", "dungeon", 15, 92, 14, "cast", ("construct",)),
}

SURFACE_POOLS = {
    "meadow_burrows": ("rat", "burrow_marten", "thorn_hare", "pollen_slug"),
    "creek": ("rat", "reed_viper", "river_otter", "marsh_leech", "reed_toad"),
    "forest": ("forest", "boar", "fungus", "moss_boar", "night_wolf", "ash_cap"),
    "birch_edge": ("sporeling", "bark_weevil", "birch_wisp", "ash_cap"),
    "fallow_orchard": ("boar", "orchard_fox", "orchard_wasp", "bramble_boar"),
    "river_stones": ("crawler", "shale_crab", "silt_crawler", "mud_slug"),
    "quarry": ("fungus", "chalk_golem", "flint_beetle", "quarry_gecko"),
}

ROOM_POOLS = {
    "cellar_store": ("rat", "cellar_millipede"),
    "cellar_vault": ("bat", "soot_bat"),
    "cellar_cistern": ("crawler", "marsh_leech", "cellar_millipede"),
    "cellar_hollows": ("sporeling", "soot_bat", "mud_slug"),
    "archive": ("sporeling", "dungeon", "ossuary_sentry"),
    "pantry": ("rat", "crawler", "cellar_millipede"),
    "antechamber": ("dungeon", "crawler", "ossuary_sentry"),
    "records_vault": ("crawler", "sporeling", "ossuary_sentry"),
    "cistern": ("bat", "crawler", "soot_bat", "cellar_millipede"),
    "pump_room": ("rat", "bat", "silt_crawler"),
    "maintenance": ("crawler", "cellar_millipede"),
    "exit_passage": ("bat", "soot_bat"),
}
