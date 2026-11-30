"""Теги видов противников. Первый тег определяет след победы."""

ENEMY_TAGS = {
    "training": ("construct",),
    "forest": ("vermin",),
    "boar": ("beast",),
    "fungus": ("vermin",),
    "dungeon": ("undead",),
    "mimic": ("mimic",),
    "bat": ("beast", "vermin"),
    "rat": ("vermin",),
    "seal_guard": ("construct", "bureaucrat"),
    "boss": ("bureaucrat",),
    "warden": ("undead",),
    "overseer": ("bureaucrat",),
    "sporeling": ("vermin",),
    "crawler": ("vermin",),
    "dwarf_guard": ("construct",),
    "forge_sentinel": ("construct",),
    "fortress_castellan": ("construct",),
    "bastion_captain": ("construct",),
    "furnace_keeper": ("construct",),
}

TAG_NAMES = {
    "beast": {"nom": "звери", "gen": "зверей"},
    "vermin": {"nom": "вредители", "gen": "вредителей"},
    "undead": {"nom": "нежить", "gen": "нежити"},
    "construct": {"nom": "конструкты", "gen": "конструктов"},
    "mimic": {"nom": "мимики", "gen": "мимиков"},
    "bureaucrat": {"nom": "чиновники", "gen": "чиновников"},
}
