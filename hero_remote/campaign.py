"""Автономный поход от ратуши до подземелья."""
from dataclasses import asdict, dataclass, replace
from itertools import islice
from math import ceil, dist
from random import Random
from time import time

from .actor_appearance import adventurer_look, hero_look, npc_look, street_looks
from .campaign_map import (ARRIVALS, DUNGEON, FORTRESS_FLOORS, FORTRESS_GUARD_ROOMS, FORTRESS_PACK_ROOMS, FORTRESS_PORTALS,
                           FORTRESS_ROOMS, FORTRESS_SUPPLY_ROOMS, GUILD_INTERIOR, GUILD_PLACES, NEIGHBORS,
                           PLACES, PORTAL, PORTALS, POSITIONS, SAFE_ZONES, SIGHT_DISTANCE, TAVERN_FLOORS, UNDERGROUND,
                           VISITS, dungeon_plan, fortress_plan, map_snapshot, next_hop, tavern_stair_route, travel_path,
                           unlocked_surface_edges, visible_path)
from .decisions import SIGN_TRUST, Mind, choose, decision_options
from .equipment import CATALOG, FAMILIES_BY_SLOT, item_id, random_equipment
from .flavor import ENEMY_NAMES, NPC_LINES, REPEAT_QUEST_LINES, TAVERN_QUEST_LINES
from .inventory import (BUY_PRICE, GEAR, MAX_DURABILITY, OUTFIT_ARMOR, RARITY_RANK, RARITY_ROLLS, REPLACEMENTS,
                        SELL_PRICE, SHIELD_ARMOR, SLOTS, UNARMED_DAMAGE, WEAPON_DAMAGE, Stack, add, can_add,
                        count, describe_item, equipment_rating, gear_allowed, gear_price, item_bonuses, item_rarity,
                        remove, roll_rarity, shop_price, take_equipment)
from .local_quests import (CIVIC_QUESTS, FORTRESS_HUNT_ENEMIES, FORTRESS_MAX_LEVEL, FORTRESS_MIN_LEVEL,
                          FORTRESS_QUESTS, HUNT_PACK_SIZE, LOCAL_QUESTS, SURFACE_QUESTS)
from .policy import Context, DecisionPolicy
from .progression import (ABILITY_NAMES, APTITUDES, CLASSES, RESPEC_COST, RESPEC_SECONDS,
                          allocate_aptitudes, class_candidates, next_level_xp)
from .solo_adventures import advance_outings, end_hire, independent_campaign, next_outing_tick, outing_snapshot
from .status_effects import EFFECTS, FORTRESS_KEY_EFFECT, PARTY_ABILITIES, TEMPLE_BLESSINGS
from .terrain import ENCOUNTERS
from .world import (ATTACKS, DIRECTIONS, ELITE_SKILLS, ENEMIES, ENEMY_LEVELS, RECOVERY_DESTINATION,
                    SIGN_DAMAGE, TICK_SECONDS, World, scale_divine_effect)


NPCS = {
    "clerk": ("Савва, архивариус", "town_hall", "house_1"),
    "innkeeper": ("Агата, трактирщица", "tavern", "house_2"),
    "caretaker": ("Лука, смотритель храма", "temple", "house_3"),
    "physician": ("Домна · лекарь", "hospital", "hospital"),
    "guard": ("Ульяна, дозорная", "town_hall", "house_4"),
    "guild_registrar": ("Фрол, писарь гильдии", "guild_reception", "guild_reception"),
    "guild_instructor": ("Ярина, наставница", "guild_training", "guild_training"),
    "guild_ranker": ("Ермолай, старшина гильдии", "guild_office", "guild_office"),
    "guild_pet_trainer": ("Пахом, дрессировщик", "guild_kennel", "guild_kennel"),
    "blacksmith": ("Семён, кузнец", "smithy", "smithy"),
    "tavern_server": ("Мира · официантка", "tavern", "tavern"),
    "guild_server": ("Тимон · официант гильдии", "guild_board", "guild_board"),
    "ferryman": ("Рада · смотрительница переправы", "ferry", "ferry"),
    "quarry_master": ("Глеб · мастер каменоломни", "quarry_office", "quarry_office"),
}
FORTRESS_NPCS = {
    "west_ranger": ("Ефим · дозорный", "west_post", "west_post"),
    "charcoal_burner": ("Неля · углежог", "charcoal_camp", "charcoal_camp"),
    "forest_keeper": ("Ратмир · лесник", "forest_camp", "forest_camp"),
    "east_lookout": ("Валя · сигнальщица", "east_post", "east_post"),
}
NPCS.update(FORTRESS_NPCS)
@dataclass(frozen=True)
class Adventurer:
    name: str
    specialization: str
    gender: str
    position: tuple
    level_offset: int
    weapon: str
    outfit: str
    shield: str | None = None

    @property
    def role(self):
        return CLASSES[self.specialization].role

    @property
    def equipment(self):
        return {"main_hand": self.weapon, "outfit": self.outfit, "off_hand": self.shield}


ADVENTURERS = {
    "party_taya": Adventurer("Тая", "class_mage", "female", (56.7, 14.36), 0, "mage_staff", "mage_robe"),
    "party_klim": Adventurer("Клим", "class_healer", "male", (58.5, 18.0), -1, "healer_staff", "healer_robe"),
    "party_vara": Adventurer("Варя", "class_knight", "female", (62.2, 19.0), 1, "war_axe", "plate_armor", "steel_shield"),
    "party_miron": Adventurer("Мирон", "class_knight", "male", (63.9, 18.9), 0, "longsword", "paladin_plate", "steel_shield"),
    "party_lada": Adventurer("Лада", "class_trickster", "female", (57.8, 17.4), 0, "hunting_bow", "leather_armor"),
}
ROLE_LABELS = {"damage": "Урон", "healer": "Лекарь", "tank": "Танк"}
PET_SKILLS = {"boar": "Грудью за смету", "bat": "Ультразвуковая проверка", "rat": "Подгрызть смету"}
PET_COSTS = (8, 16, 24)


@dataclass(frozen=True)
class QuestDefinition:
    title: str
    objective: str
    level: int
    xp: int
    rank: int = 0
    rarity: str = "common"
    description: str = ""


QUESTS = {
    "field": QuestDefinition("Бой с чучелом", "Победить чучело на учебном поле", 1, 16,
                             description="Гильдия отправляет новичков на учебное поле. Чучелу велели проверить, кто готов к первой вылазке."),
    "forest": QuestDefinition("Чудище на меже", "Победить противника на Лесной меже", 2, 20,
                              description="На лесной тропе завелось чудище. Путники обходят межу, пока гильдия не расчистит дорогу."),
    "archive": QuestDefinition("Выписка из архива", "Забрать выписку в Подземном архиве", 3, 24, 1,
                               description="В приёмной требуют выписку из старых книг. Единственный экземпляр остался в подземном архиве."),
    "boss_room": QuestDefinition("Вызов начальнику архива", "Победить начальника архива", 5, 55, 2, "legendary",
                                 "Начальник заперся в кабинете и встречает проверяющих ударной волной. Гильдия поручила разобраться с ним группе."),
    "records_vault": QuestDefinition("Пропавшая ведомость", "Найти ведомость в хранилище", 4, 29, 2,
                                     description="В книгах гильдии не сходятся итоги. Верни ведомость, оставленную в подземном хранилище."),
    "reliquary": QuestDefinition("Печать под охраной", "Одолеть голема и забрать печать", 4, 38, 2, "epic",
                                 "Голем охраняет старую печать. Без неё в приёмной отказываются заверять отчёт."),
    "pantry": QuestDefinition("Кладовая опись", "Забрать опись из кладовой", 3, 22, 1,
                               description="Никто наверху не знает, что осталось в кладовой. Последнюю опись забыли среди припасов."),
    "antechamber": QuestDefinition("Снять караул", "Зачистить подземную караульную", 3, 27, 1,
                                    description="Подземная стража всё ещё держит пост. Освободи караульную, чтобы через неё снова можно было пройти."),
    "cistern": QuestDefinition("Кто живёт в цистерне", "Зачистить подземную цистерну", 4, 29,
                                description="Из цистерны слышны всплески. Рабочие не спустятся к воде, пока гильдия не выяснит, кто там поселился."),
    "pump_room": QuestDefinition("Насос замолчал", "Зачистить насосную", 5, 34,
                                  description="Насос в подземелье остановился. Расчисти помещение, чтобы рабочие добрались до механизма."),
    "overseer_room": QuestDefinition("Последняя ревизия", "Победить ревизора", 5, 52, 2, "legendary",
                                     "Ревизор прервал проверку и занял зал. Гильдия собирает группу, чтобы освободить помещение."),
    "warden_room": QuestDefinition("Свеча под водой", "Победить ризничего в затопленной часовне", 5, 46, 2, "epic",
                                   "Даже после затопления ризничий не покинул часовню. Гильдия просит освободить её и подготовить безопасный вход."),
}
QUEST_ROTATION = ("field", "forest", "archive", "boss_room", "records_vault", "cistern",
                  "pantry", "antechamber", "pump_room", "warden_room", "overseer_room")
RECOVERY_QUESTS = frozenset(("archive", "pantry", "records_vault"))
LESSONS = ((1, "Удар по предмету спора"), (2, "Самооборона по инструкции"), (3, "Доврачебное зельеварение"))
RANKS = ((0, "Вне штата"), (1, "Стажёр с печатью"), (3, "Штатный герой"), (6, "Ветеран отчётности"))
PRAYER_TICKS = 8
PRAYER_GAIN = 32
HOSPITAL_TREATMENT_COST = 1
ATTENTION_TICKS = int(30 / TICK_SECONDS)
TRUST_LOSS_PER_DAY = 5
SIGN_REFLECTION_TICKS = int(60 / TICK_SECONDS)
PEER_POTION_PRICE = 7
COMPANION_LOOT_BONUS = 20
SURFACE_RESPAWN_TICKS = ceil(22 / TICK_SECONDS)
BOSS_DAMAGE = 9
MAX_EXPEDITION_TIER = 5
FORTRESS_TRACKING_SPEED = 2.6
FORTRESS_DEPARTURE_HP_PERCENT = 80
HUNT_LOCATIONS = {"hunt_forest": "forest", "hunt_creek": "creek", "hunt_quarry": "quarry"}
PASTIME_LOCATIONS = {**HUNT_LOCATIONS, "tavern_drink": "tavern", "guild_chat": "guild_board"}
SOLO_DEVOTION_PLACE = "temple"
TAVERN_DRINK_COST = 2
TABLE_SCENE_TICKS = 24
DIALOGUE_EVENTS = {
    "quest_available": "guild_registrar", "quest_accepted": "guild_registrar", "quest_reward": "guild_registrar",
    "guild_training": "guild_instructor", "class_decision": "guild_instructor", "guild_rank": "guild_ranker",
    "class_reset": "guild_instructor",
    "trade": "innkeeper", "room_ready": "innkeeper", "smith_trade": "blacksmith", "gear_repaired": "blacksmith",
    "gear_replaced": "blacksmith", "prayer": "caretaker", "hospital_treatment": "physician",
    "tavern_drink": "tavern_server",
}
DIALOGUE_MAX_TICKS = ceil(30 / TICK_SECONDS)
SMITH_DIALOGUE_MAX_TICKS = ceil(8 / TICK_SECONDS)
SMITH_DIALOGUE_EVENTS = frozenset(kind for kind, npc in DIALOGUE_EVENTS.items() if npc == "blacksmith")
NPC_SHIFT_TICKS = 120
DANGERS = {"field": "training", "forest": "forest", "creek": "rat", "quarry": "fungus",
           "antechamber": "dungeon", "boss_room": "boss",
           "cistern": "bat", "pump_room": "rat", "reliquary": "seal_guard", "warden_room": "warden", "overseer_room": "overseer",
           "archive": "sporeling", "pantry": "rat", "records_vault": "crawler", "maintenance": "crawler",
           "exit_passage": "bat",
           "fortress_barracks": "dwarf_guard", "fortress_armory": "dwarf_guard", "fortress_watch": "bastion_captain",
           "fortress_gallery": "dwarf_guard", "fortress_rampart": "dwarf_guard",
           "fortress_palisade": "dwarf_guard", "fortress_sallyport": "crawler",
           "fortress_workshop": "forge_sentinel", "fortress_furnace": "forge_sentinel", "fortress_foundry": "furnace_keeper",
           "fortress_smelter": "forge_sentinel", "fortress_slag": "crawler",
           "fortress_crane": "forge_sentinel", "fortress_casting": "forge_sentinel",
           "fortress_runeworks": "forge_sentinel", "fortress_treasury": "dwarf_guard",
           "fortress_catacombs": "dwarf_guard", "fortress_library": "crawler",
           "fortress_observatory": "forge_sentinel", "fortress_crypt": "dwarf_guard",
           "fortress_keep": "fortress_castellan"}
RARE_ROOMS = ("boss_room", "reliquary", "warden_room", "overseer_room")
# Each room has a minimum delve level and a maximum pack size.
PACKS = {"archive": (4, 2), "pantry": (3, 3), "antechamber": (3, 4),
         "exit_passage": (4, 2), "records_vault": (4, 3), "cistern": (3, 4),
         "pump_room": (4, 3), "maintenance": (5, 2)}
PACK_VARIANTS = {"archive": ("sporeling", "dungeon"), "pantry": ("rat", "crawler"),
                 "antechamber": ("dungeon", "crawler"), "records_vault": ("crawler", "sporeling"),
                 "cistern": ("bat", "crawler"), "pump_room": ("rat", "bat")}
FOREST_ENEMIES = ("forest", "boar", "fungus")
CHEST_LOOT = {"pantry": ("junk",), "records_vault": ("junk", "junk"), "cistern": ("potion", "junk")}
CHEST_LOOT.update(dict.fromkeys(FORTRESS_SUPPLY_ROOMS, ("potion",)))
CHEST_NOTICE_TICKS = 6
CHEST_APPROACH_TICKS = 10
CHEST_RETURN_TICKS = 8
CORPSE_TICKS = 40
SMITH_ACTIONS = {"upgrade_weapon": "main_hand", "upgrade_offhand": "off_hand",
                 "upgrade_outfit": "outfit", "upgrade_accessory": "accessory"}
DUNGEON_PATHS = {
    "dungeon_entry": "dungeon_landing",
    "dungeon_landing": "archive",
    "pantry": "exit_passage",
    "cistern": "maintenance",
    "pump_room": "maintenance",
    "reliquary": "antechamber",
    "maintenance": "boss_room",
    "antechamber": "boss_room",
}
TRIAL_TAGS = {"strike": "melee", "magic": "magic", "distract": "cunning", "first_aid": "medicine"}


@dataclass
class Travel:
    origin: str
    destination: str
    start_tick: int
    end_tick: int


@dataclass
class Quest:
    quest_id: int | str
    template: str
    status: str
    level: int | None = None
    companions: tuple[str, ...] = ()

    def __post_init__(self):
        self.companions = tuple(self.companions)


class Campaign:
    def __init__(self, seed=0, *, solo_adventurer=False):
        self.seed = seed
        self.solo_adventurer = solo_adventurer
        self.solo_worlds = {}
        self.surface_claims = {}
        self._surface_host = self
        self._surface_actor = "hero"
        self.appearance = hero_look(seed)
        self.world = World(seed)
        self.minds = {actor_id: Mind.from_seed(actor_id, seed) for actor_id in ("hero", *NPCS, *ADVENTURERS)}
        self.world.hero.aptitudes = allocate_aptitudes(self.minds["hero"], self.world.hero.level)
        self.policies = {actor_id: DecisionPolicy(actor_id, seed=seed) for actor_id in self.minds}
        self.combat_selections = {}
        self._live_combat = None
        self._behavior = None
        self._behavior_now = None
        self.model_combat = False
        self.route_selection = None
        self.location = "square"
        self.travel = None
        self.quest = None
        self.side_quest = None
        self.tavern_quest = None
        self.quest_history = []
        self.local_quests = {}
        self.local_goal = None
        self.local_detour = None
        self.next_local_trip = 0
        self.local_deferrals = 0
        self.civic_cursor = 0
        self.fortress_progress = 0
        self.fortress_hunt_kills = {}
        self.fortress_room_kills = {}
        self.fortress_guard_damage = {}
        self.party = []
        self.adventurer_stock = {member: {"gold": 14, "xp": 0, "level": 1, "potions": 1, "gear": {}, "loot": {},
                                         "next_outing_tick": next_outing_tick(seed, member, 0)}
                                 for member in ADVENTURERS}
        self.quest_cursor = 0
        self.guild_rotation = 0
        self.sign_wait_until = 0
        self.guild_rank = 0
        self.completed_quests = 0
        self.auction = None
        self.prayer_until = 0
        self.watched_ticks = 0
        self.reflected_sign = 0
        self.backpack = [Stack("potion")]
        self.equipment = {"main_hand": "rolling_pin", "off_hand": "pot_lid",
                          "outfit": "starter_outfit", "accessory": None}
        self.durability = MAX_DURABILITY.copy()
        self.equipment_rarity = {slot: item_rarity(item) for slot, item in self.equipment.items() if item}
        self.known_rooms = set()
        self.known_corridors = set()
        self.layout_id = 0
        self.occupancies = {}
        self.loot = {}
        self.chests = {}
        self.corpses = {}
        self.delve_id = 0
        self.delve_level = 0
        self.room_kills = {}
        self.rest_until = 0
        self.rest_paid = 0
        self.room_ready = False
        self.at_town_since = 0
        self.pastime = None
        self.practice_ability = None
        self.pastime_history = []
        self.next_pastime_trip = 2 + Random(f"pastime-start:{seed}").randrange(2)
        self.combat_stall = {}
        self.npc_jobs = {actor_id: "work" for actor_id in NPCS}
        self.playing_dialogues = frozenset()
        self.finished_dialogue = None
        self.retreating = False

    def attach_combat_provider(self, provider, world_id):
        from .live_combat import CombatChoices

        enabled = provider is not None
        if self.model_combat != enabled:
            self.model_combat = enabled
            for policy in self.policies.values():
                policy.reset_provider()
            self.combat_selections.clear()
            self.route_selection = None
        self._live_combat = CombatChoices(provider, world_id) if enabled else None

    def attach_behavior_provider(self, provider, world_id):
        from .behavior import BehaviorChoices

        self._behavior = BehaviorChoices(provider, world_id)
        for member, solo in self.solo_worlds.items():
            solo.attach_behavior_provider(provider, f"{world_id}:solo:{member}")

    def snapshot(self):
        world = self.world
        hero = world.hero
        profile = CLASSES.get(hero.specialization)
        fight = world.combat
        signs = {**world.sign_effects, **(fight.sign_effects if fight else {})}
        combat = None
        if fight:
            enemy = world.actors[fight.enemy_id]
            combat = {"enemy_id": fight.enemy_id, "enemy_hp": enemy.hp,
                      "enemy_max_hp": enemy.max_hp, "round_id": fight.round_id,
                      "level": enemy.level, "elite_skill": world.elite_skill(), "slot": fight.room_slot}
            if self.location in RARE_ROOMS:
                combat.update(rarity=QUESTS[self.location].rarity)
            elif self.location in FORTRESS_GUARD_ROOMS:
                combat.update(rarity="legendary" if enemy.kind == "fortress_castellan" else "epic")
        trip = self._travel_snapshot(self.travel)
        plan = self._dungeon_plan()
        floor = FORTRESS_ROOMS.get(self.location)
        visible_rooms = self.known_rooms if floor is None else self.known_rooms.intersection(FORTRESS_FLOORS[floor - 1])
        lead = ()
        if self._walking_underground():
            path, distance, length = self._dungeon_progress()
            lead = visible_path(path, min(length, distance + SIGHT_DISTANCE))
        return {"tick": world.tick, "location": self.location,
                "travel": trip, "conversation": self._conversation(),
                "pastime": self.pastime.copy() if self.pastime else None,
                "guild_rank": RANKS[self.guild_rank][1],
                "guild_skills": [name for _, name in LESSONS[:world.hero.guild_training]],
                "auction": self.auction, "praying": world.tick < self.prayer_until,
                "encounters": self._surface_encounters(),
                "room_encounters": [{"location": location, "count": self._room_remaining(location),
                                     "members": self._room_members(location),
                                     "first_slot": self.room_kills.get(location, 0)}
                                    for location in DANGERS
                                    if location in visible_rooms
                                    and self._room_remaining(location)],
                "rare_enemies": [{"location": room, "kind": DANGERS[room],
                                  "level": self._enemy_level(DANGERS[room]), "rarity": QUESTS[room].rarity}
                                 for room in RARE_ROOMS if room in self.known_rooms
                                 and "dungeon_entry" in self.occupancies and room not in self.occupancies]
                                + [{"location": room, "kind": DANGERS[room], "level": self._enemy_level(DANGERS[room]),
                                    "rarity": "legendary" if room == "fortress_keep" else "epic"}
                                   for room in sorted(FORTRESS_GUARD_ROOMS & visible_rooms)
                                   if self._room_remaining(room)],
                "chest_visit": self._chest_visit(),
                "chests": [{"location": location, "open": chest["state"] == "open"}
                           for location, chest in self.chests.items() if chest["state"] != "revealed"],
                "corpses": [dict(corpse, enemy_id=enemy_id,
                                 position=corpse.get("position", ENCOUNTERS.get(corpse["location"])))
                            for enemy_id, corpse in self.corpses.items()],
                "hero": dict(asdict(hero), next_level_xp=hero.next_level_xp),
                "appearance": self.appearance.copy(),
                "hero_class": profile.name if profile else None, "hero_class_icon": profile.icon if profile else None,
                "aptitudes": [{"name": name, "points": world.hero.aptitudes.get(key, 0)}
                              for key, name in APTITUDES.items()],
                "class_rules": self._class_rules(),
                "enemy_names": ENEMY_NAMES, "prana": world.prana, "divine_trust": self.minds["hero"].trust,
                "is_night": bool(world.night_ticks_left),
                "quest": self._quest_snapshot(self.quest) if self.quest else None,
                "quests": self._quest_log(),
                "goal_destination": self._local_destination() if self.local_goal else None,
                "fortress": {"eligible": self._fortress_level_eligible(),
                             "parts": self._fortress_parts(), "total_parts": len(FORTRESS_QUESTS),
                             "floor": floor, "floors": len(FORTRESS_FLOORS), "cleared": self.fortress_progress},
                "party": [self._adventurer(member) for member in self.party],
                "guild_adventurers": [dict(self._adventurer(member), looking_for_group=member in self._group_candidates())
                                      for member in ADVENTURERS if member not in self.party],
                "known_map": map_snapshot(self.known_rooms, plan, self.known_corridors, lead,
                                          open_routes=unlocked_surface_edges(self.local_quests), floor=floor,
                                          fortress_locked=not self._fortress_can_enter()),
                "combat": combat,
                "npcs": [self._npc_snapshot(actor_id, label, shop, home)
                         for actor_id, (label, shop, home) in NPCS.items()
                         if actor_id not in FORTRESS_NPCS or hero.level >= FORTRESS_MIN_LEVEL],
                "street_looks": street_looks(self.seed),
                "inventory": [self._inventory_entry(stack) for stack in self.backpack],
                "inventory_capacity": SLOTS,
                "equipment": self.equipment.copy(),
                "equipment_details": {slot: describe_item(item, self.equipment_rarity[slot], visual=True)
                                      for slot, item in self.equipment.items() if item},
                "smith_stock": self._smith_stock_snapshot() if self.location == "smithy" else [],
                "sign_pending": world.pending_sign is not None,
                "sign_effects": {name: effect["hits"] for name, effect in signs.items()},
                "sign_modifiers": {name: effect["modifier"] for name, effect in signs.items()},
                "status_effects": [self._status_snapshot(slot, active)
                                   for slot, active in world.status_effects.items()],
                "sign_wait_until": self.sign_wait_until,
                "durability": {slot: {"current": value, "max": MAX_DURABILITY[slot]}
                               for slot, value in self.durability.items() if self.equipment[slot]},
                "equipment_rarity": self.equipment_rarity.copy(),
                "sign_ready_tick": world.sign_ready_tick, "rest_until": self.rest_until,
                "recovery_end_tick": world.recovery_end_tick, "healing_ready_tick": world.healing_ready_tick,
                "delve_id": self.delve_id,
                "delve_level": self.delve_level if self.location in UNDERGROUND else None}

    def _status_snapshot(self, slot, active):
        effect = EFFECTS[active.effect_id]
        if slot == "party":
            source = ADVENTURERS[active.source].name
        elif slot == "boss":
            source = ENEMY_NAMES[active.source.split("-", 1)[0]]
        elif slot == FORTRESS_KEY_EFFECT:
            source = "Поручения Горного Затвора"
        else:
            source = "Храм"
        return {"id": active.effect_id, "name": effect.name, "description": effect.description,
                "icon": effect.icon, "kind": "curse" if slot == "boss" else "blessing",
                "expires_tick": active.expires_tick, "source": source}

    def _quest_snapshot(self, quest):
        if quest.template in SURFACE_QUESTS:
            definition = SURFACE_QUESTS[quest.template]
            description = definition.clue if quest.status == "available" else definition.accepted_line
            hunt = self._key_hunt(quest.template) if quest.status == "accepted" else None
            return dict(asdict(quest), title=definition.title, objective=definition.objective,
                        description=description, destination=PLACES[hunt[0] if hunt else definition.destination].label,
                        level=definition.level, xp=definition.xp, gold=definition.gold, rarity="common",
                        giver=NPCS[definition.giver][0], turn_in=PLACES[definition.office].label,
                        **({"reward_item": "Деталь ключа Горного Затвора", "group_required": True,
                            "targets": len(definition.hunt_route) * HUNT_PACK_SIZE,
                            "defeated": self.fortress_hunt_kills.get(quest.template, 0)}
                           if definition.hunt_route else {}))
        definition = QUESTS[quest.template]
        rewarded = not self._outleveled(quest.template)
        return dict(asdict(quest), title=definition.title, objective=definition.objective,
                    description=definition.description, destination=PLACES[quest.template].label,
                    turn_in=PLACES["guild_reception"].label, gold=self._quest_gold(quest) if rewarded else 0,
                    level=quest.level or definition.level, xp=self._quest_xp(quest) if rewarded else 0,
                    rarity=definition.rarity,
                    group_required=definition.rarity != "common")

    def _quest_log(self):
        entries = [quest for quest in (self.quest, self.side_quest, self.tavern_quest)
                   if quest and quest.status != "rewarded"]
        entries.extend(Quest(key, key, status) for key, status in self.local_quests.items()
                       if status != "rewarded")
        return [self._quest_snapshot(quest) for quest in (*entries, *reversed(self.quest_history))]

    def _class_rules(self):
        profile = CLASSES.get(self.world.hero.specialization)
        return {"ability": ABILITY_NAMES[profile.ability], "equipment": profile.equipment_description} if profile else None

    def _inventory_entry(self, stack):
        rarity = item_rarity(stack.item, stack.rarity)
        row = dict(asdict(stack), rarity=rarity, **describe_item(stack.item, rarity))
        if stack.item in GEAR:
            row["wearable"] = gear_allowed(stack.item, self.world.hero.specialization)
        return row

    def _npc_snapshot(self, actor_id, label, shop, home):
        actor = {"id": actor_id, "label": label, "job": self.npc_jobs[actor_id],
                 "location": self._npc_location(actor_id, shop, home)}
        look = npc_look(self.seed, actor_id)
        if look:
            actor["look"] = look
        return actor

    def _adventurer(self, member):
        adventurer = ADVENTURERS[member]
        stock = self.adventurer_stock[member]
        solo = self.solo_worlds.get(member)
        actor = solo.world.hero if solo else None
        pet = stock.get("pet")
        specialization = actor.specialization if actor else adventurer.specialization
        profile = CLASSES[specialization]
        buff = EFFECTS.get(PARTY_ABILITIES.get(specialization))
        details = ({slot: describe_item(item, solo.equipment_rarity[slot], visual=True)
                    for slot, item in solo.equipment.items() if item} if solo else {})
        outfit = details.get("outfit", {}).get("visual", {})
        if specialization == "class_healer" and outfit.get("shape") == "robe":
            outfit["style"] = "healer"
        return {"id": member, "name": adventurer.name, "role": ROLE_LABELS[profile.role],
                "class": profile.name, "class_icon": profile.icon, "class_color": profile.name_color,
                "gender": adventurer.gender, "level": self._adventurer_level(member),
                "hire_price": self._hire_fee(), "earned_xp": stock.get("xp", 0),
                "gold": stock["gold"], "hp": actor.hp if actor else 100,
                "max_hp": actor.max_hp if actor else 100,
                "aptitudes": actor.aptitudes.copy() if actor else {},
                "guild_training": actor.guild_training if actor else 0,
                "outing": outing_snapshot(solo) if solo and (stock.get("outing") or stock.get("return_to_board")) else None,
                "appearance": adventurer_look(self.seed, member),
                "guild_position": adventurer.position,
                "guild_path": GUILD_INTERIOR.route(adventurer.position, ARRIVALS["guild_board"]),
                "equipment": solo.equipment if solo else adventurer.equipment,
                "equipment_details": details,
                "pet": pet, "pet_skill": PET_SKILLS.get(pet), "pet_rank": stock.get("pet_rank", 0),
                "buff": {"name": buff.name, "description": buff.description, "icon": buff.icon} if buff else None}

    def _adventurer_level(self, member):
        return self.adventurer_stock[member]["level"]

    def _expedition_level(self, *, fortress=False):
        levels = [self.world.hero.level, *(self._adventurer_level(member) for member in self.party)]
        level = ceil((sum(levels) / len(levels) * 3 + max(levels)) / 4)
        return min(FORTRESS_MAX_LEVEL, max(FORTRESS_MIN_LEVEL, level)) if fortress else min(MAX_EXPEDITION_TIER, level)

    def _fortress_parts(self):
        return sum(self.local_quests.get(key) == "rewarded" for key in FORTRESS_QUESTS)

    def _fortress_level_eligible(self):
        return not self.solo_adventurer and FORTRESS_MIN_LEVEL <= self.world.hero.level <= FORTRESS_MAX_LEVEL

    def _fortress_can_enter(self):
        return self._fortress_level_eligible() and self._fortress_parts() == len(FORTRESS_QUESTS)

    def _fortress_pending(self):
        return self._fortress_can_enter() and self.fortress_progress < len(FORTRESS_FLOORS)

    def _key_hunt(self, key=None):
        key = key or self.local_goal
        quest = FORTRESS_QUESTS.get(key)
        if quest and self.local_quests.get(key) == "accepted":
            stop, slot = divmod(self.fortress_hunt_kills.get(key, 0), HUNT_PACK_SIZE)
            if stop < len(quest.hunt_route):
                location = quest.hunt_route[stop]
                enemies = FORTRESS_HUNT_ENEMIES[location]
                kind = enemies[(stop + slot) % len(enemies)]
                x, y = POSITIONS[location]
                dx = (0.30 if location == "quarry_upper" else 1.28) if slot else -1.28
                return location, kind, (x + dx, y + 0.84)
        return None

    def _surface_encounters(self):
        hunt = self._key_hunt()
        entries = []
        for location, position in ENCOUNTERS.items():
            claim = self._surface_claim(location)
            if location in self.occupancies or (claim and "respawn" in claim):
                continue
            entries.append({"location": location, "position": position,
                            "kind": claim["kind"] if claim else self._enemy_kind(location)})
        if hunt:
            location, kind, position = hunt
            entries.append({"location": location, "position": position, "kind": kind})
        return entries

    def _surface_claim(self, location):
        claim = self._surface_host.surface_claims.get(location)
        if claim and claim.get("respawn", self._surface_host.world.tick + 1) > self._surface_host.world.tick:
            return claim
        return None

    def _release_surface(self, *, defeated=False):
        claim = self._surface_claim(self.location)
        if claim and claim.get("actor") == self._surface_actor:
            claims = self._surface_host.surface_claims
            if defeated:
                claims[self.location] = {"respawn": self._surface_host.world.tick + SURFACE_RESPAWN_TICKS}
            else:
                del claims[self.location]

    @staticmethod
    def _dungeon_reward_cap(location):
        if location in DUNGEON:
            return FORTRESS_MIN_LEVEL - 1
        if location in FORTRESS_ROOMS:
            return FORTRESS_MAX_LEVEL
        return None

    def _outleveled(self, location):
        cap = self._dungeon_reward_cap(location)
        return cap is not None and self.world.hero.level > cap

    def _npc_location(self, actor, shop, home):
        if self.npc_jobs[actor] == "work":
            return shop
        if actor == "guard" and (self.seed + self.world.tick // 120) % 2:
            return "tavern"
        return home

    def _conversation(self):
        if self.travel or self.world.combat or self.world.recovery_end_tick:
            return None
        for event in reversed(self.world.events):
            age = self.world.tick - event.tick
            if age >= DIALOGUE_MAX_TICKS:
                break
            if event.kind not in NPC_LINES and event.kind not in ("local_quest_accepted", "local_quest_reward"):
                continue
            if event.kind == "room_ready" and self.npc_jobs["innkeeper"] != "work":
                return None
            speech = event.details["speech"] if "speech" in event.details else self._dialogue_line(event)
            if not speech or speech["location"] != self.location:
                return None
            if event.kind in SMITH_DIALOGUE_EVENTS and age >= SMITH_DIALOGUE_MAX_TICKS:
                return None
            reading_ticks = ceil(max(3.5, 1.25 + len(speech["line"]) / 16) / TICK_SECONDS)
            if event.seq in self.playing_dialogues or (age < reading_ticks and event.seq != self.finished_dialogue):
                return {**speech, "seq": event.seq}
            return None
        return None

    def _dialogue_line(self, event):
        if event.kind in ("local_quest_accepted", "local_quest_reward"):
            quest = SURFACE_QUESTS[event.details["target"]]
            _, office, home = NPCS[quest.giver]
            if self._npc_location(quest.giver, office, home) != quest.office:
                return None
            line = quest.accepted_line if event.kind == "local_quest_accepted" else quest.reward_line
            return {"npc": quest.giver, "location": quest.office, "speaker": NPCS[quest.giver][0], "line": line}
        npc = DIALOGUE_EVENTS.get(event.kind)
        lines = NPC_LINES[event.kind]
        if event.kind in SMITH_DIALOGUE_EVENTS and self.location == "smithy":
            for index in range(event.seq - self.world.event_offset - 2, -1, -1):
                previous = self.world.events[index]
                if previous.kind in ("arrived", "travel_started", "defeat"):
                    break
                if previous.kind in SMITH_DIALOGUE_EVENTS and previous.details.get("speech"):
                    return None
        if event.kind in ("guild_chat", "party_formed", "adventurer_trade"):
            if self.location != "guild_board":
                return None
            npc = event.details.get("speaker_id")
            if not npc:
                npc = self.party[0] if event.kind == "party_formed" and self.party else "guild_server"
            if event.kind == "adventurer_trade":
                lines = lines[event.details["action"]]
        elif event.kind == "quest_accepted" and event.details.get("location") == "tavern":
            npc = "innkeeper"
            lines = TAVERN_QUEST_LINES
        elif event.kind == "quest_reward" and sum(q.template == event.details.get("target")
                                                  for q in self.quest_history) > 1:
            lines = REPEAT_QUEST_LINES
        if npc in NPCS:
            speaker, workplace, _ = NPCS[npc]
            if self.location != workplace or self.npc_jobs[npc] != "work":
                return None
        elif npc in ADVENTURERS:
            speaker = ADVENTURERS[npc].name
        else:
            return None
        rng = Random(f"dialogue-v1:{self.seed}:{npc}:{event.seq}")
        return {"npc": npc, "location": self.location, "speaker": speaker, "line": rng.choice(lines)}

    def intervene(self, kind, request_id, now):
        if self.solo_adventurer:
            return None
        world = self.world
        previous = world.pending_sign
        hp_before = world.hero.hp
        event = world.intervene(kind, request_id, now, extra_effects=self._sign_effects(kind),
                                location=self.location, allow_healing=not self.rest_until,
                                trust=self.minds["hero"].trust)
        if event and event is not previous and event is world.pending_sign:
            event.details["hp_before"] = hp_before
            if world.combat:
                event.details["encounter_id"] = world.combat.encounter_id
            if self._behavior:
                self._behavior.discard("hero")
            hero_policy = self.policies["hero"]
            hero_policy.interrupt(target_type=self.location)
            if world.combat:
                enemy = world.actors[world.combat.enemy_id]
                hero_policy.interrupt(target_type=enemy.kind)
                self.policies[enemy.actor_id].interrupt()
                self.combat_selections.clear()
            if event.details["effect"] == "lightning" and self.rest_until:
                world.hero.gold += self.rest_paid
                world.record("rest_interrupted", "hero", refund=self.rest_paid, location=self.location)
                self.rest_until = self.rest_paid = 0
        return event

    def _sign_effects(self, kind):
        world = self.world
        if kind not in ("positive", "negative") or world.recovery_end_tick or self.rest_until:
            return {}
        hero = world.hero
        fight = world.combat
        trust = self.minds["hero"].trust
        worn = [slot for slot, item in self.equipment.items() if item]
        names = []
        if kind == "positive":
            if any(MAX_DURABILITY[slot] - self.durability[slot] >= 4 for slot in worn):
                names.append("mend_gear")
            if trust >= 25 and hero.potions == 0 and can_add(self.backpack, "potion"):
                names.append("supply_potion")
            if trust >= 50 and len(self.backpack) < SLOTS:
                names.append("gift_gear")
            if hero.next_level_xp is not None:
                names.append("boon_xp")
            if "ward" not in world.sign_effects and (fight or self.location in DUNGEON):
                names.append("ward")
            if fight and "foe_exposed" not in fight.sign_effects:
                names.append("foe_exposed")
        else:
            if any(self.durability[slot] > 4 for slot in worn):
                names.append("wear_gear")
            if trust >= 25 and hero.potions > 0 and count(self.backpack, "potion"):
                names.append("lost_potion")
            if "frailty" not in world.sign_effects and (fight or self.location in DUNGEON):
                names.append("frailty")
            if fight and "foe_barrier" not in fight.sign_effects:
                names.append("foe_barrier")
            if not fight and not self.travel and self.sign_wait_until <= world.tick:
                names.append("headwind")
        return dict.fromkeys(names, self._apply_sign_effect)

    def _apply_sign_effect(self, effect):
        world = self.world
        hero = world.hero
        trust = self.minds["hero"].trust
        if effect in SIGN_DAMAGE:
            base = SIGN_DAMAGE[effect]
            modifier = scale_divine_effect(abs(base), trust) * (1 if base > 0 else -1)
            status = {"hits": 2, "modifier": modifier}
            if effect in ("ward", "frailty"):
                world.sign_effects[effect] = status
                return status.copy()
            world.combat.sign_effects[effect] = status
            return {**status, "enemy_id": world.combat.enemy_id}
        if effect in ("mend_gear", "wear_gear"):
            repairing = effect == "mend_gear"
            slots = [slot for slot, item in self.equipment.items() if item and (
                     MAX_DURABILITY[slot] - self.durability[slot] >= 4 if repairing else self.durability[slot] > 4)]
            slot = min(slots, key=lambda key: self.durability[key] / MAX_DURABILITY[key])
            before = self.durability[slot]
            amount = scale_divine_effect((7 if repairing else 3) + hero.level, trust)
            value = min(MAX_DURABILITY[slot], before + amount) if repairing else max(1, before - amount)
            self._set_durability(slot, value)
            return {"item": self.equipment[slot], "rarity": self.equipment_rarity[slot],
                    "amount": abs(value - before)}
        if effect == "supply_potion":
            add(self.backpack, "potion")
            hero.potions += 1
            return {}
        if effect == "lost_potion":
            remove(self.backpack, "potion")
            hero.potions -= 1
            return {}
        if effect == "gift_gear":
            rng = Random(f"gift-v1:{self.seed}:{world.tick}")
            item = random_equipment(rng, hero.level, minimum=max(1, hero.level - 1))
            add(self.backpack, item, rarity="green")
            return {"item": item, "rarity": "green"}
        if effect == "boon_xp":
            return {"amount": world.award_xp(scale_divine_effect(8, trust))}
        duration = scale_divine_effect(18 + 2 * hero.level, trust)
        self.sign_wait_until = world.tick + duration
        return {"duration_ticks": duration}

    def decide(self, observation):
        return choose(observation)

    def _observation(self, actor_id, situation, goal, facts, actions, tags):
        if solo := self.solo_worlds.get(actor_id):
            observation = solo.minds["hero"].observe(situation, goal, facts, tuple(actions), tags)
            return replace(observation, actor_id=actor_id)
        return self.minds[actor_id].observe(situation, goal, facts, tuple(actions), tags)

    def _record_choice(self, actor_id, situation, result, source):
        self.world.record("decision", actor_id, situation=situation, action=result.action_id,
                          reason_code=result.reason_code, source=source)

    def _select(self, actor_id, situation, goal, facts, actions, tags=()):
        observation = self._observation(actor_id, situation, goal, facts, actions, tags)
        result = self.decide(observation)
        if result in decision_options(observation):
            self._record_choice(actor_id, situation, result, "provider")
            return result
        return None

    def _behavior_choice(self, observation, local_actions=None, *, scope=None):
        local = observation if local_actions is None else replace(observation, actions=tuple(local_actions))
        if self._behavior is None or self._behavior_now is None or len(observation.actions) == 1:
            return self.decide(local), "provider"
        token = (self.location, self.world.hero.trips, self.delve_id, observation.actions, observation.facts, scope)
        return self._behavior.select(token, observation, self._behavior_now, lambda: self.decide(local))

    def _decide_behavior(self, actor_id, situation, goal, facts, actions, tags=(), *, local_actions=None, scope=None):
        observation = self._observation(actor_id, situation, goal, facts, actions, tags)
        choice, source = self._behavior_choice(observation, local_actions, scope=scope)
        if choice in decision_options(observation):
            if source:
                self._record_choice(actor_id, situation, choice, source)
            return choice
        return None

    def _policy_select(self, actor_id, situation, goal, facts, actions, context, tags, *, now=None):
        observation = self._observation(actor_id, situation, goal, facts, actions, tags)
        provider = self.decide
        behavior_source = None
        if self._live_combat and situation == "combat":
            provider = lambda obs: self._live_combat.decide(self.world, obs, now)
        elif self._behavior and situation == "route":
            def provider(obs):
                nonlocal behavior_source
                choice, behavior_source = self._behavior_choice(obs, scope=context)
                return choice
        selection = self.policies[actor_id].select(observation, context, provider)
        if selection:
            self._record_choice(actor_id, situation, selection.decision, behavior_source or selection.source)
        return selection

    def _equipment_version(self, actor_id):
        if actor_id != "hero":
            return "creature"
        return "/".join(f"{item}:{self.equipment_rarity[slot]}" if item else "-"
                        for slot, item in sorted(self.equipment.items()))

    def advance(self, now):
        events = self.world.events
        previous = len(events)
        self._advance(now)
        new_events = events[previous:]
        defeated = any(event.kind == "defeat" for event in new_events)
        for event in new_events:
            if event.kind in NPC_LINES or event.kind in ("local_quest_accepted", "local_quest_reward"):
                event.details["speech"] = self._dialogue_line(event)
            if event.kind != "victory" or not defeated:
                self._reflect_on_adventure(event)

    def observe_player(self):
        self.watched_ticks = min(ATTENTION_TICKS, self.watched_ticks + 1)

    def neglect_player(self, days):
        mind = self.minds["hero"]
        old = mind.trust
        self.watched_ticks = 0
        mind.trust = max(0, old - days * TRUST_LOSS_PER_DAY)
        if mind.trust != old:
            self.world.record("divine_attitude", "hero", outcome="absence", change=mind.trust - old,
                              trust=mind.trust)

    def _reflect_on_adventure(self, event):
        if self.solo_adventurer:
            return
        success = event.kind in ("quest_reward", "local_quest_reward", "victory")
        if not success and event.kind != "defeat":
            return
        mind = self.minds["hero"]
        watched = success and self.watched_ticks >= ATTENTION_TICKS
        if watched:
            self.watched_ticks = 0
        interpretation = None
        cutoff = event.tick - SIGN_REFLECTION_TICKS
        events = self.world.events
        for index in range(event.seq - 2, -1, -1):
            prior = events[index]
            if prior.tick < cutoff:
                break
            if prior.kind != "sign_interpreted":
                continue
            sign_seq = prior.details["sign_seq"]
            sign = events[sign_seq - 1]
            if sign_seq <= self.reflected_sign or sign.tick < cutoff:
                break
            encounter = sign.details.get("encounter_id")
            related = (event.kind in ("victory", "defeat") and encounter == self.world.encounters
                       if encounter is not None else self.location == sign.details.get("location"))
            if related:
                self.reflected_sign = sign_seq
                interpretation = prior.details["interpretation_id"]
                break
        change = int(watched)
        if interpretation and mind.trust:
            expected = {"approval": (2, -2), "trial": (2, 0), "call_to_change": (2, -1), "unclear": (0, -1)}
            rng = Random(f"outcome-faith-v1:{self.seed}:{sign_seq}:{event.seq}")
            change += expected[interpretation][not success] + rng.randint(-1, 1)
        if change:
            old = mind.trust
            mind.remember(f"faith:{event.seq}", "divine_reflection", ("faith",), trust_change=change)
            if mind.trust != old:
                self.world.record("divine_attitude", "hero", outcome=event.kind, outcome_seq=event.seq, watched=watched,
                                  interpreted=interpretation, change=mind.trust - old, trust=mind.trust)

    def _advance(self, now):
        world = self.world
        if world.paused:
            return
        self._behavior_now = now
        conversation = self._conversation()
        if not conversation:
            self._react_to_sign()
        previous = len(world.events)
        fight = world.combat
        if self._live_combat:
            self._live_combat.prune("hero", fight.enemy_id if fight else None)
        if fight:
            self._combat_choices(now)
        world.advance(now)
        if not self.solo_adventurer:
            advance_outings(self, ADVENTURERS, now)
        for enemy_id, corpse in tuple(self.corpses.items()):
            if world.tick >= corpse["expires_tick"]:
                del self.corpses[enemy_id]

        # Consume the authoritative round events once; decisions themselves do not mutate the world.
        if fight:
            for event in world.events[previous:]:
                self._apply_combat_event(event, fight.enemy_id)
            if not world.combat:
                self._complete_combat(world.events[previous:])
                if fight.enemy_id != "boss":
                    self.minds.pop(fight.enemy_id, None)
                    self.policies.pop(fight.enemy_id, None)
        if world.tick % NPC_SHIFT_TICKS == 0:
            self._npc_routines(now)
        elif self._behavior and world.tick % NPC_SHIFT_TICKS == NPC_SHIFT_TICKS - 8:
            shift = world.tick // NPC_SHIFT_TICKS + 1
            mobile = tuple(actor for actor, (_, shop, home) in NPCS.items() if shop != home)
            actor_id = mobile[(self.seed + shift) % len(mobile)]
            observation = self._routine_observation(actor_id, shift)
            self._behavior.prefetch_routine((shift, self.npc_jobs[actor_id]), observation, now + 2.5)
        if PLACES[self.location].zone in SAFE_ZONES and (world.tick - self.at_town_since) % 40 == 0:
            self.minds["hero"].recover_in_town()
        if self.party and not world.combat and not self.travel and PLACES[self.location].zone in SAFE_ZONES:
            self._companion_field_treatment()
        if conversation or world.combat or world.recovery_end_tick:
            return
        if self.location == "temple" and not self.travel and not self.rest_until:
            if world.tick < self.prayer_until:
                return
            hero = world.hero
            critical = hero.hp * 5 <= hero.max_hp * 2
            wounded = hero.hp * 4 < hero.max_hp * 3
            fortress_recovery = self._fortress_pending() and not hero.gold and self._fortress_needs_recovery()
            wants_prayer = (critical or fortress_recovery
                            or (self._needs_prana() or wounded) and "prayer_skipped" not in self.occupancies)
            if wants_prayer and world.can_restore_health(hero):
                if self._behavior and not (critical or fortress_recovery) and "prayer_chosen" not in self.occupancies:
                    choice = self._decide_behavior("hero", "temple_prayer", "decide_whether_to_pray",
                                                   {"prana": world.prana, "hp": hero.hp, "max_hp": hero.max_hp},
                                                   ("pray", "skip_prayer"), ("temple",), local_actions=("pray",))
                    if choice is None:
                        return
                    if choice.action_id == "skip_prayer":
                        self.occupancies["prayer_skipped"] = "checked"
                    else:
                        self.occupancies["prayer_chosen"] = "checked"
                if critical or fortress_recovery or "prayer_skipped" not in self.occupancies:
                    self._pray()
                    return
        if self.travel:
            if self._walking_underground():
                self._explore_dungeon()
            if world.tick >= self.travel.end_tick:
                self._arrive()
            return
        if self.rest_until:
            self._check_rest()
            return
        if fight or world.tick < self.sign_wait_until:
            return
        if PLACES[self.location].zone in SAFE_ZONES and world.hero.level >= FORTRESS_MIN_LEVEL:
            for slot in ("quest", "side_quest", "tavern_quest"):
                quest = getattr(self, slot)
                if quest and quest.template in DUNGEON and quest.status in ("available", "accepted"):
                    setattr(self, slot, None)
        if self.location in GUILD_PLACES and self._guild_turn_ins():
            if self.location == "guild_reception":
                self._guild_quest()
            else:
                self._move("guild_reception")
            return
        self._equip_spare()
        safe = PLACES[self.location].zone in SAFE_ZONES
        too_wounded = self._too_wounded_for_expedition()
        if safe and too_wounded:
            if not world.can_restore_health(world.hero):
                if not self._surface_host.world.night_ticks_left and self._can_buy_tavern_potion():
                    self._trade()
                return
            if self._rest():
                return
        if (safe and not too_wounded and not self.solo_adventurer
                and not self.pastime and not world.hero.gold
                and world.hero.hp * 2 >= world.hero.max_hp):
            if count(self.backpack, "junk"):
                self._trade()
            elif not self._unload_pack():
                self.pastime = {"action": "hunt_creek", "target": "creek", "until": 0, "recovery_fund": True}
                world.record("hunt_started", "hero", target="creek", reason="empty_purse")
                self._move("creek")
            return
        recovering_for_key = (not self.party and self._fortress_level_eligible() and not self._fortress_can_enter()
                              and world.hero.hp * 2 < world.hero.max_hp)
        if (safe
                and (recovering_for_key or (self._fortress_pending() and self._fortress_needs_recovery()))):
            if not self._rest() and not world.hero.gold and self.location != "temple":
                self._move("temple")
            return
        if self.pastime and self._run_pastime(now):
            return
        if self._local_work(now):
            return
        if not self._fortress_pending() and self._consider_pastime():
            return
        if self.location in GUILD_PLACES:
            self._guild()
        elif PLACES[self.location].zone == "town":
            self._town()
        else:
            self._outside(now)

    def _routine_observation(self, actor_id, shift):
        _, shop, home = NPCS[actor_id]
        return self._observation(actor_id, "routine", "manage_duties",
                                 {"previous_job": self.npc_jobs[actor_id], "shift": shift,
                                  "workplace": PLACES[shop].label, "break_place": PLACES[home].label},
                                 ("work", "take_break"), ("town",))

    def _npc_routines(self, now):
        shift = self.world.tick // NPC_SHIFT_TICKS
        for actor_id, (_, shop, home) in NPCS.items():
            if shop == home:
                continue
            observation = self._routine_observation(actor_id, shift)
            choice = self._behavior.routine((shift, self.npc_jobs[actor_id]), observation, now) if self._behavior else None
            source = "jev" if choice else "provider"
            choice = choice or self.decide(observation)
            if choice not in decision_options(observation):
                continue
            self._record_choice(actor_id, "routine", choice, source)
            if choice and choice.action_id != self.npc_jobs[actor_id]:
                self.npc_jobs[actor_id] = choice.action_id
                self.world.record("npc_routine", actor_id, job=choice.action_id)
        self._train_companion_pets()

    def _react_to_sign(self):
        world = self.world
        sign = world.pending_sign
        if not sign:
            return
        kind = f'{sign.details["kind_of_sign"]}_sign'
        options = ("persist", "reconsider", "pray") if self.location == "temple" and not self.travel else ("persist", "reconsider")
        tags = (self.location,)
        rng = Random(f"sign-reaction-v1:{self.seed}:{sign.seq}")
        choice = self._select("hero", kind, "survive", {"hp": world.hero.hp, "max_hp": world.hero.max_hp,
                                                       "effect": sign.details["effect"],
                                                       "reaction_roll": rng.randint(-14, 14)}, options, tags)
        if not choice or not world.interpret(choice.interpretation_id, sign.seq):
            return
        self._remember_sign(sign, kind, tags, choice.interpretation_id, rng)
        if choice.action_id == "reconsider":
            self.combat_stall.clear()
            self.retreating = PLACES[self.location].zone not in SAFE_ZONES and world.hero.hp * 2 < world.hero.max_hp
            if self._needs_prana():
                self.occupancies.pop("prayer_skipped", None)
        elif choice.action_id == "pray":
            self._pray()

    def _remember_sign(self, sign, kind, tags, interpretation, rng):
        world = self.world
        mind = self.minds["hero"]
        effect = sign.details["effect"]
        endangered = sign.details.get("hp_before", world.hero.hp) * 2 <= world.hero.max_hp
        reason = interpretation
        change = SIGN_TRUST[interpretation]
        if (effect == "heal" and endangered) or (effect == "ward" and sign.details.get("encounter_id") is not None):
            change += 2
            reason = "timely_help"
        elif interpretation == "trial":
            change += round((mind.traits.bravery - mind.fear) / 35)
        elif kind == "negative_sign" and endangered:
            change -= 1
        recent_signs = 0
        for event in reversed(world.events):
            if event.tick < sign.tick - SIGN_REFLECTION_TICKS:
                break
            recent_signs += event.kind == "sign"
        repeated = recent_signs >= 3
        change += rng.choice((-2, -1, 0, 0, 1, 2)) - 2 * repeated
        if repeated and change < 0:
            reason = "too_many_signs"
        old = mind.trust
        mind.remember(sign.seq, kind, tags, important=True, interpretation_id=interpretation,
                      trust_change=change if old else 0)
        if mind.trust != old:
            world.record("divine_attitude", "hero", outcome="sign", sign_seq=sign.seq, reason=reason,
                         interpreted=interpretation, change=mind.trust - old, trust=mind.trust)

    def _combat_choices(self, now):
        world = self.world
        fight = world.combat
        buff_available = "party" not in world.status_effects and not any(
            action in PARTY_ABILITIES.values() for action in fight.assistance.values())
        for member in self.party:
            if member in fight.assistance or now >= fight.deadline:
                continue
            solo = self.solo_worlds.get(member)
            if solo and solo.world.hero.hp <= 0:
                continue
            if solo:
                companion = solo.world.hero
                stock = self.adventurer_stock[member]
                ready = stock.get("healing_ready_tick", 0)
                if companion.hp * 2 <= companion.max_hp and stock["potions"] and world.tick >= ready:
                    stock["potions"] -= 1
                    stock["healing_ready_tick"] = world.tick + ceil(world.balance.healing_cooldown_seconds / TICK_SECONDS)
                    companion.hp += min(companion.max_hp - companion.hp, max(1, companion.max_hp // 12))
                    world.record("companion_potion", member, hp=companion.hp)
            facts = world.combat_facts("hero")
            specialization = solo.world.hero.specialization if solo else ADVENTURERS[member].specialization
            weapon = solo.equipment["main_hand"] if solo else ADVENTURERS[member].weapon
            shape = CATALOG[weapon].shape if weapon in CATALOG else weapon
            facts["role"] = CLASSES[specialization].role
            facts["elite_skill"] = world.elite_skill()
            actions = ("assist_attack", "assist_guard")
            if facts["role"] == "healer" and facts["hp"] < facts["max_hp"] and world.can_restore_health(world.hero):
                actions += ("assist_heal",)
            buff_action = PARTY_ABILITIES.get(specialization)
            if buff_action and buff_available:
                actions += (buff_action,)
            aid = self._select(member, "party_combat", "protect_party", facts,
                               actions, (self.location,))
            if aid:
                action = aid.action_id
                if action == "assist_attack":
                    if shape in ("bow", "crossbow", "sling", "hunting_bow"):
                        stock = self.adventurer_stock[member]
                        pet = stock.get("pet")
                        action = "assist_hunt" if pet else "assist_shoot"
                        if pet and stock.get("pet_rank"):
                            fight.pet_support[pet] = stock["pet_rank"]
                    elif shape in ("staff", "wand", "mage_staff"):
                        action = "assist_spell"
                fight.assistance[member] = action
                if action == buff_action:
                    buff_available = False
        for actor_id in ("hero", fight.enemy_id):
            if actor_id in fight.choices:
                continue
            original = world.combat_options(actor_id)
            actor = world.actors[actor_id]
            finishing = ()
            if actor_id == "hero":
                if fight.group_required and self.party and not self._able_party():
                    original = ("flee",)
                enemy = world.actors[fight.enemy_id]
                incoming = max((world.attack_damage(enemy, actor, action) for action in
                                world.combat_options(fight.enemy_id) if action in ATTACKS),
                               default=0)
                if world.elite_skill() == "quake":
                    incoming += 8 + enemy.level
                incoming = world.hero_damage_taken(incoming)
                if incoming:
                    incoming += world.sign_modifier(world.sign_effects, "frailty")
                if actor.hp > incoming and (not fight.group_required or fight.assistance):
                    barrier = -world.sign_modifier(fight.sign_effects, "foe_barrier")
                    finishing = tuple(action for action in original if action in ATTACKS
                                      and max(1, world.attack_damage(actor, enemy, action) - barrier) >= enemy.hp)
                if finishing:
                    original = finishing
                elif "potion" in original and actor.hp * 5 <= actor.max_hp * 3:
                    if world.potion_health(actor) > incoming:
                        original = ("potion",)
                    elif actor.hp > incoming:
                        original = tuple(action for action in original if action != "potion")
            if actor_id == "hero" and self.location == "field" and self.practice_ability:
                if self.practice_ability in original:
                    original = (self.practice_ability,)
                elif (self.practice_ability == "first_aid" and fight.round_id == 1
                      and actor.hp == actor.max_hp and world.can_restore_health(actor)):
                    original = ("defend",)
            options = tuple(action for action in original
                            if self.combat_stall.get(f"{actor_id}:{action}", 0) < 3)
            facts = world.combat_facts(actor_id)
            enemy_kind = facts["enemy_kind"]
            opponent = fight.enemy_id if actor_id == "hero" else "hero"
            finishing_round = finishing or actor_id != "hero" and facts["enemy_hp"] <= actor.damage
            risk = "finishing" if finishing_round else "threat"
            context = Context(str(fight.encounter_id), enemy_kind, opponent, risk,
                              threats=(enemy_kind,),
                              equipment_version=self._equipment_version(actor_id))
            selected = self._policy_select(actor_id, "combat", "survive", facts, options or original,
                                           context, (self.location, enemy_kind), now=now)
            if selected and world.submit(actor_id, world.combat_token(actor_id), selected.decision.action_id, now):
                selections = self.combat_selections.setdefault(actor_id, [])
                if selected.source != "plan" and not any(s.key == selected.key for s in selections):
                    selections.append(selected)

    def _companion_field_treatment(self):
        world = self.world
        for member in self.party:
            solo = self.solo_worlds.get(member)
            if not solo:
                continue
            actor = solo.world.hero
            stock = self.adventurer_stock[member]
            if (not 0 < actor.hp * 4 < actor.max_hp * 3 or stock["gold"] < 4
                    or world.tick < stock.get("healing_ready_tick", 0)):
                continue
            healed = min(actor.max_hp - actor.hp, actor.max_hp // 4)
            actor.hp += healed
            stock["gold"] -= 4
            actor.gold = stock["gold"]
            stock["healing_ready_tick"] = world.tick + ceil(world.balance.healing_cooldown_seconds / TICK_SECONDS)
            world.record("companion_treated", member, healed=healed, cost=4)

    def _complete_combat(self, events):
        won = any(event.kind == "victory" for event in events)
        defeated = any(event.kind == "defeat" for event in events)
        for actor_id, selections in self.combat_selections.items():
            policy = self.policies[actor_id]
            success = (won and not defeated) if actor_id == "hero" else (defeated and not won)
            for selection in selections:
                policy.complete(selection, success=success)
            policy.interrupt()
        self.combat_selections.clear()

    def _apply_combat_event(self, event, enemy_id):
        world = self.world
        kind = enemy_id.split("-", 1)[0]
        tags = (self.location, kind)
        if event.kind == "round_resolved":
            choices = event.details["choices"]
            self._wear_gear(choices["hero"], event.details["damage"])
            for member, damage in event.details.get("companion_damage", {}).items():
                solo = independent_campaign(self, member, ADVENTURERS[member])
                companion = solo.world.hero
                companion.hp = max(0, companion.hp - damage)
                solo._wear_gear("defend", {"hero": damage})
                if companion.hp == 0:
                    world.record("companion_down", member)
            if self.location in FORTRESS_GUARD_ROOMS and world.combat:
                guard = world.actors[enemy_id]
                previous = self.fortress_guard_damage.get(self.location, 0)
                self.fortress_guard_damage[self.location] = max(previous, guard.max_hp - guard.hp)
            if self.location == "field" and choices["hero"] == self.practice_ability:
                world.record("ability_practiced", "hero", action=self.practice_ability)
                self.practice_ability = None
            if choices["hero"] == "potion":
                remove(self.backpack, "potion")
                world.record("potion_used", "hero", hp=world.hero.hp)
                self.minds["hero"].remember(event.seq, "ability", tags, direction="medicine", success=True)
            if choices["hero"] == "first_aid":
                healed = event.details.get("first_aid", 0)
                self.minds["hero"].remember(event.seq, "ability", tags, direction="medicine", success=bool(healed))
                if healed:
                    world.record("first_aid", "hero", healed=healed)
            if choices["hero"] in DIRECTIONS:
                direction = TRIAL_TAGS[choices["hero"]]
                success = bool(event.details["damage"].get(enemy_id)) or choices["hero"] == "distract"
                self.minds["hero"].remember(event.seq, "ability", tags, direction=direction, success=success)
            if event.details["damage"] or "potion" in choices.values() or event.details["escaped"] or event.details.get("elite_skill"):
                self.combat_stall.clear()
            else:
                for actor_id, action in choices.items():
                    key = f"{actor_id}:{action}"
                    self.combat_stall[key] = self.combat_stall.get(key, 0) + 1
            if not world.combat and event.details["escaped"]:
                escaped = event.details["escaped"]
                hero_outcome = "escaped" if "hero" in escaped else "opponent_escaped"
                enemy_outcome = "escaped" if enemy_id in escaped else "opponent_escaped"
                self.minds["hero"].remember(event.seq, hero_outcome, tags, important=kind == "boss")
                self.minds[enemy_id].remember(event.seq, enemy_outcome, ("hero",), important=kind == "boss")
                if self.location not in UNDERGROUND:
                    self.occupancies[self.location] = "avoided"
                elif "hero" not in escaped:
                    if kind == "mimic" and self.location in self.chests:
                        self._leave_chest(self.chests[self.location])
                    elif kind != "mimic":
                        self._remove_room_enemy()
                self.retreating = self.retreating or "hero" in escaped
                self._release_surface(defeated=enemy_id in escaped)
        elif event.kind == "victory":
            self._release_surface(defeated=True)
            self.minds["hero"].remember(event.seq, "victory", tags, important=kind == "boss")
            for member in self.party:
                if solo := self.solo_worlds.get(member):
                    solo.minds["hero"].remember(f"group:{event.seq}", "victory", tags, important=kind in ELITE_SKILLS)
            self.minds[enemy_id].remember(event.seq, "defeat", ("hero",), important=kind == "boss")
            hunt = self._key_hunt()
            tracked = hunt is not None and hunt[:2] == (self.location, kind) and bool(self.party)
            if tracked:
                key = self.local_goal
                kills = self.fortress_hunt_kills.get(key, 0) + 1
                self.fortress_hunt_kills[key] = kills
                if kills % HUNT_PACK_SIZE == 0:
                    world.record("fortress_patrol_cleared", "hero", target=key, location=self.location,
                                 cleared=kills // HUNT_PACK_SIZE, total=len(FORTRESS_QUESTS[key].hunt_route),
                                 companions=tuple(self.party))
            if self.location in UNDERGROUND:
                if kind != "mimic":
                    self._remove_room_enemy()
            elif not tracked:
                self.occupancies[self.location] = "cleared"
            if kind == "mimic" and self.location in self.chests:
                self._leave_chest(self.chests[self.location])
            rewarded = not event.details.get("rewards_suppressed")
            tamed = rewarded and not tracked and self._tame_enemy(kind)
            self._credit_companions(event.details)
            if not tamed:
                self.corpses[enemy_id] = {"location": self.location, "kind": kind,
                                          "expires_tick": event.tick + CORPSE_TICKS}
                if self.location in UNDERGROUND:
                    slot = -1 if kind == "mimic" else self.room_kills.get(self.location, 1) - 1
                    self.corpses[enemy_id]["slot"] = slot
                elif tracked:
                    self.corpses[enemy_id]["position"] = hunt[2]
            if rewarded:
                level = event.details["level"]
                supplies = ("junk",) * (1 + int(self.location in UNDERGROUND and level >= 5))
                if ((self.location in UNDERGROUND and kind != "mimic" and not self._room_remaining(self.location)
                        and (self._pack_size(self.location) >= 2 or self.location in RARE_ROOMS))
                        or (tracked and kills % HUNT_PACK_SIZE == 0)):
                    supplies += ("potion",)
                if tamed:
                    supplies = tuple(item for item in supplies if item == "potion")
                if self.location == "forest" and not world.hero.potions and world.hero.trips % 3 == 2:
                    supplies += ("potion",)
                self._drop_loot(supplies, level, source=None if tamed else kind)
                if self.pastime and self.pastime.get("hire_fund") and self.location == self.pastime["target"]:
                    bounty = self._hire_fee() + 12
                    world.hero.gold += bounty
                    world.record("hire_hunt_paid", "hero", gold=bounty, location=self.location)
            if (self.quest and self.quest.template == self.location and self.location != "forest"
                    and self.location not in RECOVERY_QUESTS and kind != "mimic"
                    and not self._room_remaining(self.location)):
                self._complete_quest()
            if (kind == "seal_guard" and self.side_quest and self.side_quest.status == "accepted"):
                self.world.record("quest_token", "hero", quest_id=self.side_quest.quest_id)
                self._complete_quest(self.side_quest)
            floor = FORTRESS_ROOMS.get(self.location)
            if floor and floor > self.fortress_progress and self.location in FORTRESS_GUARD_ROOMS:
                self.fortress_guard_damage.pop(self.location, None)
                self.fortress_progress = floor
                reward = (self._party_reward(100 * floor, 20 * floor, self.party) if rewarded
                          else {"xp": 0, "gold": 0})
                world.record("fortress_floor_cleared", "hero", floor=floor, **reward)
        elif event.kind == "defeat":
            self._release_surface()
            self.minds["hero"].remember(event.seq, "defeat", tags, important=True)
            self.minds[enemy_id].remember(event.seq, "victory", ("hero",), important=kind == "boss")
            for member in self.party:
                if solo := self.solo_worlds.get(member):
                    solo.minds["hero"].remember(f"group:{event.seq}", "defeat", tags, important=True)
            self.location = event.details["destination"]
            self._finish_trip(interrupted=True)

    def _tame_enemy(self, kind):
        if kind not in PET_SKILLS:
            return False
        for member in self.party:
            stock = self.adventurer_stock[member]
            if ADVENTURERS[member].weapon == "hunting_bow" and not stock.get("pet"):
                stock["pet"] = kind
                self.world.record("animal_tamed", member, hunter=ADVENTURERS[member].name, animal=kind)
                return True
        return False

    def _dungeon_plan(self):
        if self.location in FORTRESS_ROOMS or "fortress_gate" in self.occupancies:
            return fortress_plan(self.seed, self.layout_id)
        return dungeon_plan(self.seed, self.layout_id)

    def _travel_snapshot(self, travel):
        trip = asdict(travel) if travel else None
        if trip:
            leg = {travel.origin, travel.destination}
            trip["portal"] = leg in PORTALS
            if trip["portal"]:
                trip["portal_direction"] = ("exit" if travel.destination not in UNDERGROUND else
                                            "stairs" if leg <= UNDERGROUND else "enter")
            trip["path"] = () if trip["portal"] else self._travel_path(travel.origin, travel.destination)
            if {trip["origin"], trip["destination"]} == TAVERN_FLOORS:
                _, trip["heights"] = tavern_stair_route(trip["origin"])
        return trip

    def _travel_path(self, origin, destination, *, follow_roads=True):
        if {origin, destination} <= UNDERGROUND and {origin, destination} not in PORTALS:
            return self._dungeon_plan().path(origin, destination)
        return travel_path(origin, destination, follow_roads=follow_roads)

    def _walking_underground(self):
        if not self.travel:
            return False
        leg = {self.travel.origin, self.travel.destination}
        return leg <= UNDERGROUND and leg not in PORTALS

    def _dungeon_progress(self):
        trip = self.travel
        path = self._travel_path(trip.origin, trip.destination)
        length = sum(dist(a, b) for a, b in zip(path, path[1:]))
        fraction = (self.world.tick - trip.start_tick) / (trip.end_tick - trip.start_tick)
        return path, length * fraction, length

    def _discover_room(self, room):
        if room not in self.known_rooms:
            self.known_rooms.add(room)
            self.world.record("room_discovered", "hero", room=room)

    def _explore_dungeon(self):
        _, distance, length = self._dungeon_progress()
        if length - distance <= SIGHT_DISTANCE:
            self._discover_room(self.travel.destination)

    def _move(self, destination):
        if self.solo_adventurer and destination == "tavern_upper":
            return
        origin = self.location
        plan = fortress_plan(self.seed, self.layout_id) if destination in FORTRESS_ROOMS else self._dungeon_plan()
        routes = (*unlocked_surface_edges(self.local_quests), FORTRESS_PORTALS[0])
        hop = next_hop(origin, destination, plan, routes)
        if hop == origin:
            return
        leg = {origin, hop}
        if ((origin == "dungeon_entry" and leg == PORTAL and self.world.hero.level >= FORTRESS_MIN_LEVEL)
                or (origin == "fortress_gate" and hop == "fortress_entry" and not self._fortress_can_enter())
                or (origin in ("fortress_watch", "fortress_foundry") and leg in PORTALS
                    and self.fortress_progress < FORTRESS_ROOMS[origin])):
            self.world.record("route_blocked", "hero", destination=hop)
            return
        path = self._travel_path(origin, hop)
        if not path:
            if self.route_selection:
                self.policies["hero"].complete(self.route_selection, success=False)
                self.route_selection = None
            self.world.record("route_blocked", "hero", destination=hop)
            return
        duration = 8
        # Preserve the simulation's travel times when the outdoor trail follows a longer road.
        timing_path = self._travel_path(origin, hop, follow_roads=False) or path
        if leg not in PORTALS and (len(timing_path) > 2 or origin in GUILD_PLACES or hop in GUILD_PLACES or any(
                PLACES[place].zone in ("outdoors", "dungeon") for place in (origin, hop))):
            tracking = self._key_hunt() and all(PLACES[place].zone in ("outdoors", "guild") for place in leg)
            measured_path = path if tracking else timing_path
            length = sum(dist(a, b) for a, b in zip(measured_path, measured_path[1:]))
            speed = (2.25 if {origin, hop} == TAVERN_FLOORS else
                     FORTRESS_TRACKING_SPEED if tracking else 3.5 if origin in VISITS or hop in VISITS else 4.6)
            duration = max(duration, ceil(length / (speed * TICK_SECONDS)))
        duration = ceil(duration * (100 + self.world.effect_modifier("travel_time")) / 100)
        self.travel = Travel(origin, hop, self.world.tick, self.world.tick + duration)
        self.world.record("travel_started", "hero", origin=origin, destination=hop)
        if self._walking_underground():
            self._explore_dungeon()

    def _arrive(self):
        trip = self.travel
        self.travel = None
        self.location = trip.destination
        if self._outleveled(self.location):
            self.loot.pop(self.location, None)
        if trip.origin == "tavern" and self.location != "tavern_upper":
            self.room_ready = False
        self.world.record("arrived", "hero", origin=trip.origin, destination=self.location, start_tick=trip.start_tick)
        if self.route_selection:
            self.policies["hero"].complete(self.route_selection, success=True)
            self.route_selection = None
        was_safe = PLACES[trip.origin].zone in SAFE_ZONES
        is_safe = PLACES[self.location].zone in SAFE_ZONES
        if was_safe and not is_safe:
            self.world.location = "training"
            self.world.record("trip_started", "hero", trip=self.world.hero.trips + 1)
        elif not was_safe and is_safe:
            self.world.return_to_town()
            self._finish_trip()
        if self.location in UNDERGROUND:
            if not self.delve_level:
                fortress = self.location in FORTRESS_ROOMS
                self.occupancies["fortress_gate" if fortress else "dungeon_entry"] = "entered"
                self.delve_id += 1
                self.layout_id = self.delve_id
                self.known_rooms.clear()
                self.known_corridors.clear()
                self.delve_level = self._expedition_level(fortress=fortress)
                if fortress:
                    self.room_kills.update(self.fortress_room_kills)
                self.world.record("delve_started", "hero", delve_id=self.delve_id, level=self.delve_level,
                                  **({"site": "fortress"} if fortress else {}))
            if {trip.origin, self.location} <= UNDERGROUND and {trip.origin, self.location} not in PORTALS:
                paths = self._dungeon_plan().paths
                edge = (trip.origin, trip.destination)
                self.known_corridors.add(edge if edge in paths else edge[::-1])
            self._discover_room(self.location)
        if self.location in CHEST_LOOT and self.location not in self.chests and (
                self.location not in ("pantry", "records_vault") or self.location not in self.occupancies):
            self.chests[self.location] = {"state": "closed", "noticed_tick": self.world.tick}

    def _drop_loot(self, supplies, level, *, source):
        items = []
        rng = Random(f"equipment-v1:{self.seed}:{self.delve_id}:{self.world.tick}:{self.location}")
        elite = source in ELITE_SKILLS
        starter = source == "training" and self.equipment["main_hand"] == "rolling_pin" and self.world.hero.level <= 2
        chance = .09 if source == "training" else self.world.balance.ordinary_gear_drop_percent / 100
        if source and (elite or source in ("chest", "mimic") or starter or rng.random() < chance):
            slots = ("main_hand",) if starter else tuple(self.equipment)
            tier = min(5, level + int(elite and rng.randrange(4) == 0))
            item = random_equipment(rng, tier, slots=slots, minimum=max(1, tier - 1))
            rarity = roll_rarity(rng.randrange(RARITY_ROLLS), tier)
            if elite:
                minimum_quality = "purple" if source in ("boss", "overseer") else "blue"
                if RARITY_RANK[rarity] < RARITY_RANK[minimum_quality]:
                    rarity = minimum_quality
            elif source == "chest" and RARITY_RANK[rarity] < RARITY_RANK["green"]:
                rarity = "green"
            if starter and not self._is_upgrade(item, rarity):
                item = "short_sword.1.4"
                rarity = "white"
            items.append({"item": item, "rarity": rarity})
        items.extend(supplies)
        if not self.party:
            self.loot.setdefault(self.location, []).extend(items)
            return
        for drop in items:
            item = drop["item"] if isinstance(drop, dict) else drop
            rarity = item_rarity(item, drop.get("rarity") if isinstance(drop, dict) else None)
            rolls = {member: rng.randint(1, 100) for member in (*self.party, "hero")}
            winner = max(rolls, key=lambda member: rolls[member] + (COMPANION_LOOT_BONUS if member != "hero" else 0))
            if winner == "hero":
                self.loot.setdefault(self.location, []).append(drop)
            else:
                stock = self.adventurer_stock[winner]
                if item == "potion":
                    stock["potions"] += 1
                else:
                    qualities = stock.setdefault("loot", {}).setdefault(item, {})
                    qualities[rarity] = qualities.get(rarity, 0) + 1
            self.world.record("loot_roll", winner, item=item, rarity=rarity, rolls=rolls,
                              bonus=COMPANION_LOOT_BONUS)

    def _finish_trip(self, *, interrupted=False):
        abandon_local_goal = interrupted or self.retreating
        if self.delve_level:
            self.world.record("delve_finished", "hero", delve_id=self.delve_id)
        self.occupancies.clear()
        self.room_kills.clear()
        self.delve_level = 0
        self.layout_id = 0
        self.known_rooms.clear()
        self.known_corridors.clear()
        self.corpses = {enemy: body for enemy, body in self.corpses.items() if body["location"] not in UNDERGROUND}
        self.loot.clear()
        self.chests.clear()
        if self.party and (abandon_local_goal or self.local_goal not in FORTRESS_QUESTS):
            for member in self.party:
                stock = self.adventurer_stock[member]
                if stock.get("pet"):
                    stock["pet_expeditions"] = stock.get("pet_expeditions", 0) + 1
                end_hire(self, member, ADVENTURERS[member])
            self.world.record("party_disbanded", "hero")
            self.party.clear()
        self.retreating = False
        self.at_town_since = self.world.tick
        self.pastime = None
        if self.local_goal and abandon_local_goal:
            self.local_goal = self.local_detour = None
            self.next_local_trip = self.world.hero.trips + 1

    def _local_destination(self, key=None):
        if key is None and self.local_detour:
            return self.local_detour
        key = key or self.local_goal
        quest = SURFACE_QUESTS[key]
        if hunt := self._key_hunt(key):
            return hunt[0]
        return quest.destination if self.local_quests[key] == "accepted" else quest.office

    def _local_work(self, now):
        world, hero = self.world, self.world.hero
        safe = PLACES[self.location].zone in SAFE_ZONES
        if not self.local_goal:
            key_hunt = self._fortress_level_eligible() and self._fortress_parts() < len(FORTRESS_QUESTS)
            if not safe or (not key_hunt and (not self.completed_quests
                                             or self.occupancies.get("town_trial") == "pending")):
                return False
            if key_hunt:
                for key in FORTRESS_QUESTS:
                    if key not in self.local_quests:
                        self.local_quests[key] = "available"
                        world.record("local_quest_clue", "hero", target=key)
            else:
                if self._fortress_pending():
                    return False
                for key in LOCAL_QUESTS:
                    if key not in self.local_quests:
                        self.local_quests[key] = "available"
                        world.record("local_quest_clue", "hero", target=key)
                if hero.trips < self.next_local_trip:
                    return False
                civic_key = tuple(CIVIC_QUESTS)[(self.seed + self.civic_cursor) % len(CIVIC_QUESTS)]
                if hero.level >= CIVIC_QUESTS[civic_key].level and self.local_quests.get(civic_key, "rewarded") == "rewarded":
                    self.local_quests[civic_key] = "available"
                    world.record("local_quest_clue", "hero", target=civic_key)
            candidates = {}
            pool = FORTRESS_QUESTS if key_hunt else LOCAL_QUESTS | CIVIC_QUESTS
            for key, quest in pool.items():
                status = self.local_quests.get(key)
                if status in (None, "rewarded"):
                    continue
                if quest.combat_detour and hero.hp * 4 < hero.max_hp * 3:
                    continue
                if hero.hp * 2 < hero.max_hp and PLACES[quest.destination].zone not in SAFE_ZONES:
                    continue
                destination = self._local_destination(key)
                candidates[key] = {"destination": PLACES[destination].label, "objective": quest.objective,
                                   "gold": quest.gold, "xp": quest.xp, "status": status,
                                   "distance": round(dist(POSITIONS[self.location], POSITIONS[destination])),
                                   "combat_detour": bool(quest.combat_detour or quest.hunt_route),
                                   "new_lead": key not in CIVIC_QUESTS}
            if not candidates:
                return False
            # A detour can wait for a fresher hero, but a viable outing cannot be deferred forever.
            can_defer = (not key_hunt and self.local_deferrals < 2
                         and all(self.local_quests[key] == "available" for key in candidates))
            actions = (*candidates, "pursue_quest") if can_defer else tuple(candidates)
            choice = self._decide_behavior("hero", "outing", "choose_next_destination", {
                "hp": hero.hp, "max_hp": hero.max_hp, "location": PLACES[self.location].label,
                "local_goals": candidates,
            }, actions, ("outdoors",))
            if choice is None:
                return True
            if choice.action_id == "pursue_quest":
                self.local_deferrals += 1
                self.next_local_trip = hero.trips + 1
                return False
            self.local_deferrals = 0
            self.local_goal = choice.action_id
            world.record("local_goal_chosen", "hero", target=self.local_goal,
                         destination=self._local_destination())
        if self.retreating or self._too_wounded_for_expedition():
            self.retreating = True
            self._move("square")
            return True
        if self._collect_loot() or self.retreating:
            return True
        key = self.local_goal
        quest = SURFACE_QUESTS[key]
        if hunt := self._key_hunt():
            if safe:
                if hero.hp * 3 < hero.max_hp * 2:
                    if not self._rest() and not hero.gold and self.location != "temple":
                        self._move("temple")
                    return True
                repair_needed = self._needs_replacement() or any(
                    self.durability[slot] <= 8 for slot, item in self.equipment.items() if item)
                if self._unload_pack() or (repair_needed and self._smith()):
                    return True
            if not self.party and self._check_party():
                return True
            if self.party and not self._able_party():
                self.retreating = True
                self._move("square")
                return True
            if self.location == hunt[0] and self.party:
                if not self._use_potion_when_wounded():
                    self._start_combat(hunt[1], now, hunt=True)
                return True
        destination = self._local_destination()
        if self.location != destination:
            self._move(destination)
            if not self.travel:
                self.local_goal = self.local_detour = None
                self.next_local_trip = hero.trips + 1
                self.retreating = not safe
            return True
        if self.local_detour:
            if self._room_remaining(self.location):
                self._start_combat(self._enemy_kind(self.location), now)
                return True
            self.local_detour = None
            self._drop_loot(("junk", "potion"), hero.level, source=None)
            world.record("local_cache_found", "hero", location=self.location)
            return True
        status = self.local_quests[key]
        if status == "available":
            self.local_quests[key] = "accepted"
            event = world.record("local_quest_accepted", quest.giver, target=key)
            self.minds[quest.giver].remember(event.seq, "gave_local_quest", ("hero", key), important=True)
            if quest.combat_detour and self._room_remaining(quest.combat_detour):
                choice = self._select("hero", "quarry_path", "recover_shift_log",
                                      {"hp": hero.hp, "max_hp": hero.max_hp}, ("attack", "bypass"),
                                      (quest.combat_detour,))
                if choice and choice.action_id == "attack":
                    self.local_detour = quest.combat_detour
        elif status == "accepted":
            self.local_quests[key] = "objective_complete"
            event = world.record("local_quest_objective", "hero", target=key)
            self.minds["hero"].remember(event.seq, "completed_local_objective", ("outdoors", key), important=True)
        else:
            self.local_quests[key] = "rewarded"
            self.quest_history = [*self.quest_history[-4:], Quest(f"{key}-{world.tick}", key, "rewarded")]
            companions = ()
            if quest.hunt_route:
                companions = next((event.details.get("companions", ()) for event in reversed(world.events)
                                   if event.kind == "fortress_patrol_cleared" and event.details["target"] == key), ())
            reward = self._party_reward(quest.xp, quest.gold, companions)
            supplies = key == "quarry_log" and not hero.potions and add(self.backpack, "potion")
            if supplies:
                hero.potions += 1
            event = world.record("local_quest_reward", quest.giver, target=key, supplies=bool(supplies), **reward)
            self.minds[quest.giver].remember(event.seq, "rewarded_local_quest", ("hero", key), important=True)
            if key in CIVIC_QUESTS:
                self.civic_cursor += 1
            elif key in FORTRESS_QUESTS and self._fortress_parts() == len(FORTRESS_QUESTS):
                world.record("fortress_key_assembled", "hero", destination="fortress_gate")
                world.apply_status(FORTRESS_KEY_EFFECT, FORTRESS_KEY_EFFECT, "hero")
            self.local_goal = None
            self.next_local_trip = hero.trips + 2
            self.retreating = not safe
        return True

    def _consider_pastime(self):
        world, hero = self.world, self.world.hero
        if (self.pastime or PLACES[self.location].zone not in SAFE_ZONES or self.retreating
                or hero.trips < self.next_pastime_trip or not self.completed_quests
                or hero.hp * 4 < hero.max_hp * 3 or self.auction or len(self.backpack) >= SLOTS - 2
                or any(quest and quest.status == "objective_complete"
                                               for quest in (self.quest, self.side_quest))):
            return False
        last = self.pastime_history[-1] if self.pastime_history else None
        actions = [action for action in PASTIME_LOCATIONS if action != last
                   and (action != "tavern_drink" or hero.gold >= TAVERN_DRINK_COST + 2)]
        destinations = PASTIME_LOCATIONS
        if self.solo_adventurer and last != "pray":
            actions.append("pray")
            destinations = {**PASTIME_LOCATIONS, "pray": SOLO_DEVOTION_PLACE}
        actions.append("pursue_quest")
        rng = Random(f"pastime-v1:{self.seed}:{hero.trips}")
        recent_hunts = sum(action in HUNT_LOCATIONS for action in self.pastime_history)
        variation = {action: rng.randrange(35) - 18 * (recent_hunts if action in HUNT_LOCATIONS
                                                       else self.pastime_history.count(action))
                     for action in actions}
        variation["pursue_quest"] = rng.randrange(11)
        choice = self._decide_behavior("hero", "pastime", "choose_between_a_break_and_work", {
            "hp": hero.hp, "max_hp": hero.max_hp, "gold": hero.gold, "location": PLACES[self.location].label,
            "recent_pastimes": self.pastime_history, "variation": variation,
            "destinations": {action: PLACES[destinations[action]].label
                             for action in actions if action in destinations},
        }, actions, ("town", "guild_board", "forest"))
        if choice is None:
            return True
        action = choice.action_id
        self.next_pastime_trip = hero.trips + rng.randint(2, 4)
        if action == "pursue_quest":
            return False
        target = destinations[action]
        self.pastime_history = [*self.pastime_history[-2:], action]
        self.pastime = {"action": action, "target": target, "until": 0}
        if action in HUNT_LOCATIONS:
            world.record("hunt_started", "hero", target=target)
        return self._run_pastime(self._behavior_now)

    def _run_pastime(self, now):
        world, hero = self.world, self.world.hero
        activity = self.pastime
        action, target, until = (activity[key] for key in ("action", "target", "until"))
        if self.retreating:
            self.pastime = None
            return False
        if self.location != target:
            self._move(target)
            if not self.travel:
                self.pastime = None
            return True
        if action in HUNT_LOCATIONS or action == "practice_ability":
            self._outside(now)
            return True
        if action == "pray":
            self._pray(devotional=True)
            self.pastime = None
            return True
        if until:
            if world.tick < until:
                return True
            self.pastime = None
            return False
        if action == "tavern_drink":
            if hero.gold < TAVERN_DRINK_COST:
                self.pastime = None
                return False
            hero.gold -= TAVERN_DRINK_COST
            event = world.record(action, "hero", cost=TAVERN_DRINK_COST)
        else:
            speaker = next((member for member in ("party_klim", "party_vara") if member not in self.party),
                           "guild_server")
            name = ADVENTURERS[speaker].name if speaker in ADVENTURERS else NPCS[speaker][0].split(" · ")[0]
            event = world.record(action, "hero", speaker_id=speaker, partner=name)
            activity["speaker_id"] = speaker
        activity["started"] = world.tick
        activity["until"] = world.tick + TABLE_SCENE_TICKS
        self.minds["hero"].remember(event.seq, action, ("town", target))
        return True

    def _complete_quest(self, quest=None):
        quest = quest or self.quest
        if quest and quest.status == "accepted":
            if QUESTS[quest.template].rarity != "common" and not self.party:
                return
            quest.status = "objective_complete"
            quest.companions = tuple(self.party)
            self.world.record("quest_objective", "hero", quest_id=quest.quest_id, target=quest.template)

    def _pray(self, *, devotional=False):
        world = self.world
        hero = world.hero
        if (self.location != "temple" or self.travel or world.combat or world.recovery_end_tick
                or not world.can_restore_health(hero)
                or (world.prana >= 100 and hero.hp >= hero.max_hp and not devotional)
                or world.tick < self.prayer_until):
            return
        gain = min(100 - world.prana, scale_divine_effect(PRAYER_GAIN, self.minds["hero"].trust))
        world.prana += gain
        self.prayer_until = world.tick + PRAYER_TICKS
        healed = world.restore_health(hero, percent=10)
        if not healed:
            world.start_healing_cooldown()
        rng = Random(f"temple-blessing:{self.seed}:{world.tick}")
        if rng.randrange(4) == 0:
            world.apply_status("temple", rng.choice(tuple(TEMPLE_BLESSINGS)), "caretaker", replace_existing=True)
        world.record("prayer", "hero", location=self.location, prana=gain, healed=healed)

    def _train_companion_pets(self):
        for member, stock in self.adventurer_stock.items():
            pet = stock.get("pet")
            rank = stock.get("pet_rank", 0)
            expedition = stock.get("pet_expeditions", 0)
            if (member in self.party or stock.get("outing") or pet not in PET_SKILLS or rank >= len(PET_COSTS)
                    or stock.get("pet_training_expedition") == expedition):
                continue
            cost = PET_COSTS[rank]
            if stock["gold"] < cost:
                continue
            stock["gold"] -= cost
            stock["pet_rank"] = rank + 1
            stock["pet_training_expedition"] = expedition
            self.world.record("pet_trained", member, owner=member, kind_of_pet=pet, payer=member,
                              hunter=ADVENTURERS[member].name, skill=PET_SKILLS[pet],
                              rank=rank + 1, cost=cost)

    def _next_lesson(self):
        hero = self.world.hero
        if hero.guild_training < len(LESSONS):
            level, lesson = LESSONS[hero.guild_training]
            if hero.level >= level:
                return lesson
        return None

    def _guild_target(self):
        hero = self.world.hero
        if (self._next_lesson() or sum(hero.aptitudes.values()) < hero.level
                or self.world.class_options() or self._respec_plan()):
            return "guild_training"
        if self.guild_rank + 1 < len(RANKS) and self.completed_quests >= RANKS[self.guild_rank + 1][0]:
            return "guild_office"
        if self._guild_turn_ins() or (hero.level < FORTRESS_MIN_LEVEL and
                                      (not self.quest or self.quest.status != "accepted")):
            return "guild_reception"
        return None

    def _seek_prayer(self):
        world = self.world
        if (not self._needs_prana() or self.location == "temple" or "prayer_skipped" in self.occupancies
                or not world.can_restore_health(world.hero)):
            return False
        self._move("temple")
        return True

    def _needs_prana(self):
        prana = self.world.prana
        trust = self.minds["hero"].trust
        return trust > 0 and (prana <= 25 or prana < 50 and trust >= 60)

    def _too_wounded_for_expedition(self):
        hero = self.world.hero
        return hero.hp * 100 <= hero.max_hp * self.world.balance.min_expedition_hp_percent

    def _fortress_needs_recovery(self):
        hero = self.world.hero
        return hero.hp * 100 < hero.max_hp * FORTRESS_DEPARTURE_HP_PERCENT

    def _needs_town_treatment(self):
        hero = self.world.hero
        threshold = 75 if self.solo_adventurer or self._surface_host.world.night_ticks_left else 60
        return hero.hp * 100 < hero.max_hp * threshold

    def _town(self):
        hero = self.world.hero
        if self._seek_prayer():
            return
        if self.location == "tavern" and self._tavern_story():
            return
        if self.auction:
            if self.location != "market":
                self._move("market")
            else:
                self._run_auction()
            return
        if self._needs_town_treatment() and self._rest():
            return
        if self._unload_pack():
            return
        if self._needs_replacement() and self._smith():
            return
        target = self._guild_target()
        if target:
            self._move(target)
            return
        if self._trade() or self._smith():
            return
        if self._can_check_party():
            self._move("guild_board")
            return
        if self.location != "square":
            if self.location == "tavern":
                self._choose_route("market", "square", f"trip-{hero.trips}")
            else:
                self._move("square")
            return
        self._depart()

    def _depart(self):
        if not self.party and self._requires_party() and self._check_party():
            return
        if self._fortress_pending():
            self._move("fortress_entry")
        elif self.world.hero.level >= FORTRESS_MIN_LEVEL:
            action = tuple(HUNT_LOCATIONS)[(self.seed + self.world.hero.trips) % len(HUNT_LOCATIONS)]
            target = HUNT_LOCATIONS[action]
            self.pastime = {"action": action, "target": target, "until": 0}
            self.world.record("hunt_started", "hero", target=target)
            self._move(target)
        elif self.quest and self.quest.template == "field" and self.quest.status == "accepted":
            self._move("field")
        else:
            self._move("crossroads")

    def _guild(self):
        world = self.world
        hero = world.hero
        if self._seek_prayer() or (self._needs_town_treatment() and self._rest()):
            return
        if self._unload_pack():
            return
        if self._needs_replacement():
            self._move("smithy")
            return
        if self.occupancies.get("town_trial") == "pending":
            self._trial()
            return
        if self._practice_new_ability():
            return
        target = self._guild_target()
        if target and self.location != target:
            self._move(target)
        elif target == "guild_training":
            if sum(hero.aptitudes.values()) < hero.level:
                hero.aptitudes = allocate_aptitudes(self.minds["hero"], hero.level, hero.aptitudes)
                world.record("aptitudes_allocated", "hero", aptitudes=hero.aptitudes)
            elif options := world.class_options():
                choice = self._select("hero", "class_choice", "specialize", hero.aptitudes, options)
                if choice and world.select_class(choice.action_id):
                    self._stow_incompatible_gear()
                    if hero.specialization:
                        self._queue_practice()
            elif plan := self._respec_plan():
                options = class_candidates(plan)
                choice = self._select("hero", "class_choice", "specialize", plan, options)
                if choice:
                    self._reset_class(plan, choice.action_id)
            elif lesson := self._next_lesson():
                hero.guild_training += 1
                xp = world.award_xp(8)
                world.record("guild_training", "hero", skill=lesson, xp=xp)
                if hero.guild_training == 1 and not hero.specialization:
                    self.occupancies["town_trial"] = "pending"
        elif target == "guild_office":
            self.guild_rank += 1
            world.record("guild_rank", "hero", rank=RANKS[self.guild_rank][1])
        elif target == "guild_reception":
            self._guild_quest()
        else:
            if self._guild_trade() or self._check_party():
                return
            if self._can_buy_tavern_potion():
                self._move("tavern")
            else:
                self._depart()

    def _respec_plan(self):
        world = self.world
        hero = world.hero
        if (not hero.specialization or hero.gold < RESPEC_COST + world.balance.tavern_rest_cost
                or (hero.last_respec_at is not None
                    and (world.event_clock or time)() < hero.last_respec_at + RESPEC_SECONDS)):
            return None
        mind = self.minds["hero"]
        plan = allocate_aptitudes(mind, hero.level)
        if hero.specialization not in class_candidates(plan):
            return plan

        slot = "main_hand"
        item = self.equipment[slot]
        equipped = equipment_rating(item, self.equipment_rarity[slot], hero.specialization)[0] if item else UNARMED_DAMAGE
        best = max((stack for stack in self.backpack if GEAR.get(stack.item) == slot
                    and stack.durability != 0 and not gear_allowed(stack.item, hero.specialization)),
                   key=lambda stack: equipment_rating(stack.item, item_rarity(stack.item, stack.rarity)),
                   default=None)
        if best is None:
            return None
        rarity = item_rarity(best.item, best.rarity)
        scores = {key: equipment_rating(best.item, rarity, key)[0] for key in CLASSES if gear_allowed(best.item, key)}
        if not scores:
            return None
        preference = max(scores, key=scores.get)
        if scores[preference] < equipped + 2:
            return None
        plan = allocate_aptitudes(mind, hero.level, focus=CLASSES[preference].aptitude)
        candidates = class_candidates(plan)
        return plan if preference in candidates and hero.specialization not in candidates else None

    def _reset_class(self, aptitudes, specialization):
        world = self.world
        hero = world.hero
        if (self.location != "guild_training" or self.travel or world.paused or world.combat
                or self.rest_until or world.recovery_end_tick or not hero.specialization
                or specialization == hero.specialization or specialization not in class_candidates(aptitudes)
                or sum(aptitudes.values()) != hero.level or hero.gold < RESPEC_COST):
            return False
        now = (world.event_clock or time)()
        if hero.last_respec_at is not None and now < hero.last_respec_at + RESPEC_SECONDS:
            return False
        previous = hero.specialization
        hero.gold -= RESPEC_COST
        hero.last_respec_at = now
        hero.aptitudes = aptitudes.copy()
        hero.specialization = specialization
        self._stow_incompatible_gear()
        self._queue_practice()
        world.record("class_reset", "hero", previous=previous, action=specialization, cost=RESPEC_COST,
                     aptitudes=hero.aptitudes)
        return True

    def _queue_practice(self):
        ability = CLASSES[self.world.hero.specialization].ability
        practiced = any(event.kind == "ability_practiced" and event.details["action"] == ability
                        for event in self.world.events)
        self.practice_ability = None if practiced else ability

    def _practice_new_ability(self):
        if (not self.practice_ability or self.party or self.pastime
                or self.quest and self.quest.status != "rewarded"
                or self.practice_ability == "first_aid" and not self.world.can_restore_health(self.world.hero)):
            return False
        self.pastime = {"action": "practice_ability", "target": "field", "until": 0}
        return self._run_pastime(self._behavior_now)

    def _group_candidates(self):
        if self.solo_adventurer:
            return ()
        candidates = tuple(ADVENTURERS)
        rotation = (self.seed + self.world.hero.trips) % len(candidates)
        count = len(candidates) if self._requires_party() else (
            (self.seed + self.world.hero.trips) % (len(candidates) + 1))
        idle = tuple(member for member in candidates[rotation:] + candidates[:rotation]
                     if not self.adventurer_stock[member].get("outing")
                     and not self.adventurer_stock[member].get("return_to_board")
                     and self.adventurer_stock[member].get("hire_declined_until", 0) <= self.world.tick)
        return idle[:count]

    def _able_party(self):
        return any(member not in self.solo_worlds or self.solo_worlds[member].world.hero.hp > 0
                   for member in self.party)

    def _hire_fee(self):
        minimum = 12 + min(self.world.hero.level, FORTRESS_MAX_LEVEL)
        return max(minimum, ceil(self.world.hero.gold / 5))

    def _affordable_companions(self):
        reserve = self.world.balance.tavern_rest_cost
        return max(0, (self.world.hero.gold - reserve) // self._hire_fee())

    def _earn_hire_fee(self):
        if PLACES[self.location].zone not in SAFE_ZONES:
            self._move("square")
            return
        if (self._unload_pack() or (self.world.hero.hp * 3 < self.world.hero.max_hp * 2 and self._rest())
                or (self._needs_replacement() and self._smith())):
            return
        hero = self.world.hero
        # The guild sends under-equipped heroes after smaller targets.
        actions = ("hunt_creek", "hunt_quarry") if hero.hp * 4 < hero.max_hp * 3 or hero.level <= 3 else tuple(HUNT_LOCATIONS)
        action = actions[(self.seed + hero.trips) % len(actions)]
        target = HUNT_LOCATIONS[action]
        self.pastime = {"action": action, "target": target, "until": 0, "hire_fund": True}
        self.world.record("hire_hunt_started", "hero", target=target, gold=hero.gold, hire_price=self._hire_fee())
        self._move(target)

    def _requires_party(self):
        return not self.solo_adventurer and (bool(self._key_hunt()) or self._fortress_pending() or any(
            quest and quest.status == "accepted" and QUESTS[quest.template].rarity != "common"
            for quest in (self.quest, self.side_quest)))

    def _guild_trade(self):
        if self.solo_adventurer or "guild_trade_skipped" in self.occupancies:
            return False
        hero = self.world.hero
        can_restock = not hero.potions and can_add(self.backpack, "potion")
        offers = {}
        spares = self._spare_gear()
        for member, stock in self.adventurer_stock.items():
            if member in self.party or stock.get("outing") or f"traded:{member}" in self.occupancies:
                continue
            slots = set(stock["gear"])
            items = []
            total = 0
            for stack in spares:
                slot, price = GEAR[stack.item], gear_price(stack)
                if slot in stock["gear"]:
                    continue
                if can_restock and stock["potions"] and price >= 5:
                    offers.setdefault("barter_gear", (member, [stack], 0))
                if slot not in slots and total + price <= stock["gold"]:
                    slots.add(slot)
                    items.append(stack)
                    total += price
            if items:
                offers.setdefault("sell_to_peer", (member, items, total))
            if (can_restock and stock["potions"]
                    and hero.gold >= PEER_POTION_PRICE + self.world.balance.tavern_rest_cost):
                offers.setdefault("buy_from_peer", (member, [], PEER_POTION_PRICE))
        if not offers:
            return False
        if self.location != "guild_board":
            self._move("guild_board")
            return True
        actions = tuple(offers)
        choice = self._decide_behavior("hero", "guild_trade", "prepare_trip", {
            "gold": hero.gold,
            "offers": {action: {"partner": member, "items": [stack.item for stack in items] or ["potion"],
                                "price": price} for action, (member, items, price) in offers.items()},
        }, (*actions, "keep_gold"), local_actions=actions)
        if not choice:
            return True
        action = choice.action_id
        if action == "keep_gold":
            self.occupancies["guild_trade_skipped"] = "checked"
            return False
        member, items, price = offers[action]
        stock = self.adventurer_stock[member]
        accepted = self._decide_behavior(member, "guild_trade", "prepare_trip", {
            "price": price, "gold": stock["gold"], "potions": stock["potions"],
            "hero_offer": action, "items": [stack.item for stack in items] or ["potion"],
        }, ("accept_trade", "decline_trade"))
        if accepted is None:
            return True
        self.occupancies[f"traded:{member}"] = "checked"
        if accepted.action_id != "accept_trade":
            return False
        for stack in items:
            stock["gear"][GEAR[stack.item]] = asdict(stack)
            take_equipment(self.backpack, stack)
        if action in ("barter_gear", "buy_from_peer"):
            stock["potions"] -= 1
            add(self.backpack, "potion")
            hero.potions += 1
        direction = 1 if action == "sell_to_peer" else -1
        hero.gold += direction * price
        stock["gold"] -= direction * price
        if action == "sell_to_peer":
            details = {"items": [{"item": stack.item, "rarity": item_rarity(stack.item, stack.rarity),
                                   "price": gear_price(stack)} for stack in items]}
        elif items:
            details = {"item": items[0].item, "rarity": items[0].rarity}
        else:
            details = {"item": "potion"}
        self.world.record("adventurer_trade", "hero", action=action, partner=ADVENTURERS[member].name,
                          price=price, speaker_id=member, **details)
        return True

    def _check_party(self):
        if not self._can_check_party():
            return False
        candidates = self._group_candidates()
        required = self._requires_party()
        affordable = self._affordable_companions()
        if not affordable:
            self._earn_hire_fee()
            return True
        if self.location != "guild_board":
            self._move("guild_board")
            return True
        if not candidates:
            if "waiting_for_hire" not in self.occupancies:
                self.occupancies["waiting_for_hire"] = "checked"
                self.world.record("party_waiting", "hero")
            return True
        budget = min(len(candidates), affordable)
        fortress = self._fortress_pending()
        hunt = self._key_hunt()
        if hunt:
            target, scope = hunt[0], self.local_goal
        elif fortress:
            target, scope = "fortress_keep", "fortress"
        else:
            target, scope = self.quest.template, self.quest.quest_id
        local = ("form_party",) if budget >= 2 else ("recruit_one",)
        if not required:
            local += ("go_solo",)
        actions = (*local, "recruit_one") if budget >= 2 else local
        fee = self._hire_fee()
        choice = self._decide_behavior("hero", "form_party", "prepare_trip", {
            "candidates": len(candidates), "roles": [ADVENTURERS[member].role for member in candidates],
            "boss_contract": fortress or target == "boss_room", "target": target,
            "group_required": required, "gold": self.world.hero.gold,
            "companions_per_action": {"form_party": 2, "recruit_one": 1, "go_solo": 0},
            "cost_per_action": {"form_party": 2 * fee, "recruit_one": fee, "go_solo": 0},
        }, actions, ("guild_board",), local_actions=local, scope=scope)
        if choice is None:
            return True
        if choice.action_id == "go_solo":
            self.occupancies["party_checked"] = "checked"
            return False
        profile = CLASSES.get(self.world.hero.specialization)
        hero_role = profile.role if profile else "damage"
        preferred = tuple(role for role in ("healer", "tank", "damage") if role != hero_role)
        limit = 1 if choice.action_id == "recruit_one" else 2
        ranked = []
        if required:
            # First fill complementary roles, then consider the remaining applicants.
            ranked = [member for role in preferred
                       if (member := next((candidate for candidate in candidates
                                           if ADVENTURERS[candidate].role == role), None))]
            ranked.extend(member for member in candidates if member not in ranked)
        else:
            ranked = sorted(candidates, key=lambda member: ADVENTURERS[member].role == hero_role)
        members, declined = [], []
        for member in ranked:
            reply = self._hire_reply(member, fee, target, limit, scope)
            if reply is None:
                return True
            if reply.action_id == "decline_party":
                declined.append(member)
                continue
            members.append(member)
            if len(members) == limit:
                break
        for member in declined:
            stock = self.adventurer_stock[member]
            stock["hire_declined_until"] = self.world.tick + ceil(35 / TICK_SECONDS)
            stock["next_outing_tick"] = self.world.tick
            self.world.record("hire_declined", member, fee=fee)
        if not members:
            if not required:
                self.occupancies["party_checked"] = "checked"
            return required
        self.occupancies["party_checked"] = "checked"
        cost = fee * len(members)
        self.world.hero.gold -= cost
        for member in members:
            stock = self.adventurer_stock[member]
            stock["gold"] += fee
            self.solo_worlds[member].world.hero.gold = stock["gold"]
        self.party = members
        self.world.record("party_formed", "hero", members=[ADVENTURERS[member].name for member in self.party],
                          speaker_id=members[0], fee=fee, cost=cost)
        return True

    def _hire_reply(self, member, fee, target, limit, scope):
        solo = independent_campaign(self, member, ADVENTURERS[member])
        actor = solo.world.hero
        stock = self.adventurer_stock[member]
        facts = {"role": CLASSES[actor.specialization].role, "target": target, "hire_fee": fee,
                 "hero_level": self.world.hero.level, "level": stock["level"], "gold": stock["gold"],
                 "hp": actor.hp, "max_hp": actor.max_hp, "party_size": limit + 1}
        observation = solo._observation("hero", "join_party", "decide_whether_to_join", facts,
                                        ("join_party", "decline_party"), ("guild_board",))
        observation = replace(observation, actor_id=member)
        solo._behavior_now = self._behavior_now
        reply, source = solo._behavior_choice(observation, scope=scope)
        if reply in decision_options(observation):
            if source:
                self._record_choice(member, "join_party", reply, source)
            return reply
        return None

    def _can_check_party(self):
        return (not self.party
                and (self._key_hunt() or self._fortress_pending() or
                 self.quest is not None and self.quest.status == "accepted" and self.quest.template in DUNGEON)
                and (self._requires_party() or
                     ("party_checked" not in self.occupancies and self._affordable_companions()
                      and bool(self._group_candidates()))))

    def _guild_turn_ins(self):
        return tuple(quest for quest in (self.side_quest, self.quest)
                     if quest and quest.status == "objective_complete")

    def _guild_quest(self):
        world = self.world
        if ready := self._guild_turn_ins():
            for quest in ready:
                self._reward_quest(quest)
            return
        if self.tavern_quest and (not self.quest or self.quest.status != "accepted"):
            self.quest, self.tavern_quest = self.tavern_quest, None
        elif not self.quest or self.quest.status != "available" or not self._quest_eligible(self.quest.template):
            available = [room for room in QUEST_ROTATION if self._quest_eligible(room)]
            if not available:
                return
            available = [room for room in available if f"deferred:{room}" not in self.occupancies] or available
            target = available[self.guild_rotation % len(available)]
            self.guild_rotation += 1
            self.quest_cursor += 1
            self.quest = Quest(self.quest_cursor, target, "available", world.hero.level if target in DUNGEON else None)
            world.record("quest_available", "guild_registrar", quest_id=self.quest.quest_id, target=target)
        else:
            target = self.quest.template
            if (target in ("boss_room", "records_vault") and self.side_quest is None
                    and self._quest_eligible("reliquary") and "deferred:reliquary" not in self.occupancies):
                self.side_quest = Quest("dungeon_seal", "reliquary", "available", world.hero.level)
                world.record("quest_available", "guild_registrar", quest_id=self.side_quest.quest_id,
                             target=self.side_quest.template)
                return
            if self.side_quest and self.side_quest.status == "available":
                self._accept_quest(self.side_quest)
                return
            self._accept_quest(self.quest)

    def _accept_quest(self, quest):
        target = quest.template
        if not self._quest_eligible(target):
            if quest is self.side_quest:
                self.side_quest = None
            return
        local = ("accept_quest",)
        alternative = quest is self.side_quest or any(
            room != target and self._quest_eligible(room) and f"deferred:{room}" not in self.occupancies
            for room in QUEST_ROTATION)
        actions = (*local, "defer_quest") if self._behavior and alternative else local
        definition = QUESTS[target]
        choice = self._decide_behavior("hero", "quest", "prepare_trip", {
            "title": definition.title, "objective": definition.objective, "level": definition.level,
            "rarity": definition.rarity, "hero_level": self.world.hero.level,
        }, actions, ("guild_reception", target), local_actions=local, scope=quest.quest_id)
        if choice and choice.action_id == "defer_quest":
            self.occupancies[f"deferred:{target}"] = "checked"
            if quest is self.side_quest:
                self.side_quest = None
            else:
                self.quest = None
        elif choice:
            quest.status = "accepted"
            self.world.record("quest_accepted", "hero", quest_id=quest.quest_id, target=target,
                              location="guild_reception")

    def _quest_eligible(self, target):
        definition = QUESTS[target]
        level = self.world.hero.level
        if self.solo_adventurer and definition.rarity != "common":
            return False
        if self.guild_rank < definition.rank:
            return False
        return (definition.level <= level < FORTRESS_MIN_LEVEL if target in DUNGEON
                else abs(level - definition.level) <= 1)

    @staticmethod
    def _quest_xp(quest):
        definition = QUESTS[quest.template]
        return definition.xp + 5 * max(0, (quest.level or definition.level) - definition.level)

    def _quest_gold(self, quest):
        gold = 18 if quest is self.side_quest else self.world.balance.contract_base_gold + self.guild_rank
        definition = QUESTS[quest.template]
        boost = max(0, (quest.level or definition.level) - definition.level)
        if quest.template in DUNGEON:
            gold += definition.level * 2 + boost * 4
        return gold

    def _reward_quest(self, quest):
        world = self.world
        rewarded = not self._outleveled(quest.template)
        gold = self._quest_gold(quest) if rewarded else 0
        quest.status = "rewarded"
        self.completed_quests += 1
        self.quest_history.append(quest)
        self.quest_history = self.quest_history[-5:]
        reward = (self._party_reward(self._quest_xp(quest), gold, quest.companions) if rewarded
                  else {"xp": 0, "gold": 0})
        event = world.record("quest_reward", "hero", quest_id=quest.quest_id, target=quest.template,
                             location="guild_reception", **reward)
        self.minds["guild_registrar"].remember(event.seq, "rewarded_quest", ("hero", "guild_reception"))

    def _party_reward(self, xp, gold, companions):
        reward = self.world.distribute_rewards(xp, gold, companions)
        self._credit_companions(reward)
        return reward

    def _credit_companions(self, reward):
        for member, share in reward.get("shares", {}).items():
            stock = self.adventurer_stock[member]
            stock["xp"] = stock.get("xp", 0) + share["xp"]
            stock["gold"] += share["gold"]
            level = self._adventurer_level(member)
            progress = stock.get("level_xp", 0) + share["xp"]
            while (threshold := next_level_xp(level)) is not None and progress >= threshold:
                progress -= threshold
                level += 1
            stock["level"], stock["level_xp"] = level, progress
            if solo := self.solo_worlds.get(member):
                actor = solo.world.hero
                actor.max_hp += 5 * (level - actor.level)
                actor.level, actor.xp, actor.gold = level, progress, stock["gold"]

    def _trial(self):
        world = self.world
        mind = self.minds["hero"]
        self.occupancies["town_trial"] = "offered"
        if world.hero.specialization:
            return
        unfamiliar = tuple(action for action, direction in TRIAL_TAGS.items() if direction not in mind.preferences)
        choice = self._select("hero", "training", "practice", {}, unfamiliar + ("familiar_route",), ("town",))
        if not choice:
            return
        if choice.action_id in TRIAL_TAGS:
            event = world.record("trial", "hero", action=choice.action_id, location=self.location, success=True)
            mind.remember(event.seq, "trial", ("town",), direction=TRIAL_TAGS[choice.action_id], success=True)

    def _tavern_story(self):
        world, hero = self.world, self.world.hero
        if "tavern_story" in self.occupancies or hero.hp * 4 < hero.max_hp * 3:
            return False
        roll = Random(f"tavern:{self.seed}:{hero.trips}").randrange(8)
        if roll < 3 and hero.trips % 3 == 0 and self.tavern_quest is None:
            current = self.quest.template if self.quest and self.quest.status != "rewarded" else None
            targets = [room for room in ("pantry", "cistern", "forest", "field")
                       if room != current and self._quest_eligible(room)]
            if targets:
                target = targets[hero.trips % len(targets)]
                if self._behavior:
                    definition = QUESTS[target]
                    choice = self._decide_behavior("hero", "tavern_quest", "prepare_trip", {
                        "title": definition.title, "objective": definition.objective, "level": definition.level,
                        "hero_level": hero.level,
                    }, ("accept_quest", "defer_quest"), ("tavern", target), local_actions=("accept_quest",))
                    if choice is None:
                        return True
                    if choice.action_id == "defer_quest":
                        self.occupancies["tavern_story"] = "heard"
                        return False
                self.occupancies["tavern_story"] = "heard"
                self.quest_cursor += 1
                contract = Quest(self.quest_cursor, target, "accepted", hero.level if target in DUNGEON else None)
                if self.quest and self.quest.status in ("accepted", "objective_complete"):
                    self.tavern_quest = contract
                else:
                    self.quest = contract
                world.record("quest_accepted", "hero", quest_id=contract.quest_id,
                             target=target, location="tavern")
                return True
        self.occupancies["tavern_story"] = "heard"
        if roll == 7:
            damage = 4 + hero.level
            hero.hp = max(1, hero.hp - damage)
            world.record("tavern_scuffle", "hero", location="tavern", damage=damage)
            return True
        return False

    def _rest(self):
        world = self.world
        hero = world.hero
        if not world.can_restore_health(hero) or not 0 < hero.hp < hero.max_hp or world.recovery_end_tick:
            return False
        night_left = self._surface_host.world.night_ticks_left
        duration = int(world.balance.tavern_rest_seconds / TICK_SECONDS)
        if (not night_left and not self.solo_adventurer and hero.gold
                and self.location not in (RECOVERY_DESTINATION, "temple") and self._use_potion_when_wounded()):
            return True
        cost = world.balance.tavern_rest_cost
        tavern_available = (not self.solo_adventurer and night_left >= duration and hero.gold >= cost
                            and (hero.potions or hero.gold >= cost + BUY_PRICE["potion"]))
        if hero.gold >= HOSPITAL_TREATMENT_COST and (self.location == RECOVERY_DESTINATION or not tavern_available):
            if self.location != RECOVERY_DESTINATION:
                self._move(RECOVERY_DESTINATION)
                return True
            healed = world.restore_health(hero)
            if healed:
                hero.gold -= HOSPITAL_TREATMENT_COST
                world.record("hospital_treatment", "physician", healed=healed, cost=HOSPITAL_TREATMENT_COST,
                             location=RECOVERY_DESTINATION)
            return bool(healed)
        if not tavern_available:
            if self.location != "temple" and ("prayer_skipped" not in self.occupancies or hero.hp * 5 <= hero.max_hp * 2):
                self._move("temple")
                return True
            return False
        if self.location != "tavern_upper":
            if self.location == "tavern" and not self.room_ready and self.npc_jobs["innkeeper"] == "work":
                self.room_ready = True
                world.record("room_ready", "hero", location=self.location)
                return True
            self._move("tavern_upper")
            return True
        self.room_ready = False
        self.rest_paid = cost
        hero.gold -= self.rest_paid
        self.rest_until = world.tick + duration
        self.world.record("rest_started", "hero", location=self.location, cost=self.rest_paid)
        return True

    def _check_rest(self):
        if self.world.tick >= self.rest_until:
            self.rest_until = self.rest_paid = 0
            if self.location == "tavern_upper":
                healed = self.world.restore_health(self.world.hero, percent=15)
                self.world.record("rested", "hero", location=self.location, healed=healed)

    def _use_potion_when_wounded(self):
        hero = self.world.hero
        if hero.hp * 5 > hero.max_hp * 3 or not self.world.drink_potion(hero):
            return False
        remove(self.backpack, "potion")
        self.world.record("potion_used", "hero", hp=hero.hp)
        return True

    def _unload_pack(self):
        if len(self.backpack) < SLOTS - 2:
            return False
        spares = self._spare_gear()
        if self.location == "smithy" and spares and not self.auction:
            self._sell_spares(spares)
            return True
        if count(self.backpack, "junk"):
            if self.location == "market":
                self._run_auction()
            else:
                self._move("market")
            return True
        if spares:
            self._move("smithy")
            return True
        return False

    def _spare_gear(self):
        return [stack for stack in self.backpack if stack.item in GEAR and stack.durability != 0]

    def _sell_spares(self, spares):
        items = [{"item": stack.item, "rarity": item_rarity(stack.item, stack.rarity), "price": gear_price(stack)}
                 for stack in spares]
        for stack in spares:
            take_equipment(self.backpack, stack)
        price = sum(row["price"] for row in items)
        hero = self.world.hero
        hero.gold += price
        self.world.record("smith_trade", "hero", action="sell_gear", items=items, price=price, gold=hero.gold)

    def _repair_gear(self, slots):
        hero = self.world.hero
        items = []
        for slot in slots:
            if not hero.gold:
                break
            missing = MAX_DURABILITY[slot] - self.durability[slot]
            cost = min(hero.gold, ceil(missing / 2))
            restored = min(missing, cost * 2)
            hero.gold -= cost
            self._set_durability(slot, self.durability[slot] + restored)
            items.append({"item": self.equipment[slot], "rarity": self.equipment_rarity[slot],
                          "cost": cost, "restored": restored})
        self.world.record("gear_repaired", "hero", items=items,
                          cost=sum(row["cost"] for row in items), restored=sum(row["restored"] for row in items))

    def _can_buy_tavern_potion(self):
        world = self.world
        hero = world.hero
        return ("tavern_trade_skipped" not in self.occupancies and not hero.potions
                and hero.gold >= BUY_PRICE["potion"] + world.balance.tavern_rest_cost
                and can_add(self.backpack, "potion"))

    def _trade(self):
        hero = self.world.hero
        actions = []
        if count(self.backpack, "junk"):
            if self.location != "market":
                self._move("market")
            else:
                self._run_auction()
            return True
        if "tavern_trade_skipped" in self.occupancies:
            return False
        surplus = min(hero.potions, count(self.backpack, "potion")) - 1
        if surplus > 0:
            actions.append("sell_potion")
        if self._can_buy_tavern_potion():
            actions.append("buy_potion")
        if not actions:
            return False
        if self.location != "tavern":
            self._move("tavern")
            return True
        choice = self._decide_behavior("hero", "trade", "prepare_trip", {
            "gold": hero.gold, "hp": hero.hp, "potions": hero.potions,
            "buy_price": BUY_PRICE["potion"], "sell_price": SELL_PRICE["potion"],
            "sell_quantity": max(0, surplus),
        }, (*actions, "keep_gold"), ("tavern",), local_actions=actions)
        if not choice:
            return True
        action = choice.action_id
        if action == "keep_gold":
            self.occupancies["tavern_trade_skipped"] = "checked"
            return False
        if action == "sell_potion":
            for _ in range(surplus):
                remove(self.backpack, "potion")
            hero.potions -= surplus
            price = surplus * SELL_PRICE["potion"]
            hero.gold += price
            details = {"quantity": surplus, "price": price}
        else:
            add(self.backpack, "potion")
            hero.potions += 1
            hero.gold -= BUY_PRICE["potion"]
            details = {}
        event = self.world.record("trade", "hero", action=action, item="potion", gold=hero.gold, **details)
        self.minds["innkeeper"].remember(event.seq, "trade", ("hero", "potion"))
        return True

    def _smith_stock(self):
        hero = self.world.hero
        rng = Random(f"smith-v1:{self.seed}:{hero.trips}:{hero.level}")
        families = {slot: tuple(family for family in FAMILIES_BY_SLOT[slot]
                                if gear_allowed(item_id(family, 1, 0), hero.specialization))
                    for slot in SMITH_ACTIONS.values()}
        return {action: random_equipment(rng, hero.level, slots=(slot,), minimum=max(1, hero.level - 1),
                                         families_by_slot=families)
                for action, slot in SMITH_ACTIONS.items()}

    def _smith_stock_snapshot(self):
        return [dict(item=item, price=shop_price(item), **describe_item(item))
                for item in self._smith_stock().values()]

    def _smith(self):
        if "smith_trade_skipped" in self.occupancies and not self._needs_replacement():
            return False
        hero = self.world.hero
        spares = self._spare_gear()
        worn = sorted((slot for slot, item in self.equipment.items()
                       if item and self.durability[slot] * 2 <= MAX_DURABILITY[slot]),
                      key=lambda slot: self.durability[slot] / MAX_DURABILITY[slot])
        actions = []
        if spares:
            actions.append("sell_gear")
        if worn and hero.gold:
            actions.append("repair_gear")
        upgrades = self._smith_stock()
        for action, item in upgrades.items():
            slot = GEAR[item]
            previous = self.equipment[slot]
            reserve = 0 if slot in REPLACEMENTS and previous is None else self.world.balance.tavern_rest_cost
            if (hero.gold >= shop_price(item) + reserve and self._is_upgrade(item)
                    and (previous is not None and can_add(self.backpack, previous)
                         or previous is None and slot == "accessory" and hero.level >= 2)):
                actions.append(action)
        upgrade_slots = {GEAR[upgrades[action]] for action in actions if action in upgrades}
        replacement_slot = next((slot for slot in REPLACEMENTS if not self.equipment[slot]
                                 and slot not in upgrade_slots), None)
        if replacement_slot:
            actions.append("replace_gear")
        if not actions:
            return False
        if self.location != "smithy":
            self._move("smithy")
            return True
        options = (*actions, "keep_gold") if not self._needs_replacement() else actions
        choice = self._decide_behavior("hero", "smith", "prepare_trip", {
            "gold": hero.gold,
            "sell_items": [{"item": stack.item, "price": gear_price(stack)} for stack in spares],
            "repair_items": [{"item": self.equipment[slot],
                              "cost": ceil((MAX_DURABILITY[slot] - self.durability[slot]) / 2)} for slot in worn],
            "upgrades": {action: {"item": item, "price": shop_price(item)}
                         for action, item in upgrades.items() if action in actions},
        }, options, ("smithy",), local_actions=actions)
        if not choice:
            return True
        action = choice.action_id
        if action == "keep_gold":
            self.occupancies["smith_trade_skipped"] = "checked"
            return False
        if action == "repair_gear":
            self._repair_gear(worn)
        elif action == "sell_gear":
            self._sell_spares(spares)
        elif action == "replace_gear":
            item, price = REPLACEMENTS[replacement_slot]
            cost = min(hero.gold, price)
            hero.gold -= cost
            self._equip_upgrade(item)
            self.world.record("gear_replaced", "hero", item=item, rarity=self.equipment_rarity[replacement_slot], cost=cost)
        else:
            item = upgrades[action]
            self._equip_upgrade(item)
            hero.gold -= shop_price(item)
            self.world.record("smith_trade", "hero", action=action, item=item,
                              rarity=self.equipment_rarity[GEAR[item]], gold=hero.gold)
        return True

    def _needs_replacement(self):
        return any(self.equipment[slot] is None for slot in REPLACEMENTS)

    def _gear_rating(self, item, rarity, durability):
        return (*equipment_rating(item, item_rarity(item, rarity), self.world.hero.specialization),
                MAX_DURABILITY[GEAR[item]] if durability is None else durability)

    def _is_upgrade(self, item, rarity=None, durability=None):
        if not gear_allowed(item, self.world.hero.specialization) or durability == 0:
            return False
        slot = GEAR[item]
        equipped = self.equipment[slot]
        return equipped is None or self._gear_rating(item, rarity, durability) > self._gear_rating(
            equipped, self.equipment_rarity[slot], self.durability[slot])

    def _stow_incompatible_gear(self):
        for slot, item in self.equipment.items():
            if item and not gear_allowed(item, self.world.hero.specialization):
                # A legacy save can have all eight pack slots occupied.
                self.backpack.append(Stack(item, durability=self.durability[slot], rarity=self.equipment_rarity[slot]))
                previous_bonus = self._gear_bonus(slot)
                self.equipment[slot] = None
                self.equipment_rarity.pop(slot)
                self.durability[slot] = 0
                self._apply_bonus_delta(slot, previous_bonus)
        self._sync_skill_bonuses()

    def _equip_upgrade(self, item, durability=None, rarity=None):
        if not gear_allowed(item, self.world.hero.specialization) or durability == 0:
            raise ValueError("equipment unavailable")
        slot = GEAR[item]
        previous = self.equipment[slot]
        bonus_before = self._gear_bonus(slot)
        if previous is not None:
            self.backpack.append(Stack(previous, durability=self.durability[slot], rarity=self.equipment_rarity[slot]))
        self.equipment[slot] = item
        self.durability[slot] = MAX_DURABILITY[slot] if durability is None else durability
        self.equipment_rarity[slot] = item_rarity(item, rarity)
        self._apply_bonus_delta(slot, bonus_before)
        self._sync_skill_bonuses()
        self.world.record("equipped", "hero", slot=slot, item=item, rarity=self.equipment_rarity[slot])

    def _sync_skill_bonuses(self):
        bonuses = {}
        for slot, item in self.equipment.items():
            if item:
                for skill, bonus in item_bonuses(item, self.equipment_rarity[slot]).items():
                    bonuses[skill] = min(8, bonuses.get(skill, 0) + bonus)
        self.world.hero.skill_bonuses = bonuses

    def _gear_bonus(self, slot):
        item = self.equipment[slot]
        if slot == "main_hand":
            return WEAPON_DAMAGE[item] if item is not None else UNARMED_DAMAGE
        return OUTFIT_ARMOR.get(item, SHIELD_ARMOR.get(item, 0))

    def _apply_bonus_delta(self, slot, previous_bonus):
        delta = self._gear_bonus(slot) - previous_bonus
        if slot == "main_hand":
            self.world.hero.damage += delta
        else:
            self.world.hero.armor += delta

    def _set_durability(self, slot, value):
        previous_bonus = self._gear_bonus(slot)
        item = self.equipment[slot]
        rarity = self.equipment_rarity.get(slot)
        if value == 0:
            self.equipment[slot] = None
            self.equipment_rarity.pop(slot, None)
        self.durability[slot] = value
        self._apply_bonus_delta(slot, previous_bonus)
        if value == 0 and item:
            self._sync_skill_bonuses()
            self.world.record("gear_broken", "hero", item=item, rarity=rarity)

    def _equip_spare(self):
        best_by_slot = {}
        for stack in self.backpack:
            slot = GEAR.get(stack.item)
            if not slot or not self._is_upgrade(stack.item, stack.rarity, stack.durability):
                continue
            rating = self._gear_rating(stack.item, stack.rarity, stack.durability)
            if slot not in best_by_slot or rating > best_by_slot[slot][0]:
                best_by_slot[slot] = (rating, stack)
        for _, stack in best_by_slot.values():
            take_equipment(self.backpack, stack)
            self._equip_upgrade(stack.item, stack.durability, stack.rarity)
        return bool(best_by_slot)

    def _wear_gear(self, action, damage):
        slots = []
        if action in ("attack", "strike", "magic") and any(actor != "hero" for actor in damage):
            slots.append("main_hand")
        if "hero" in damage:
            slots.extend(("off_hand", "outfit"))
            if self.world.tick % 2 == 0:
                slots.append("accessory")
        for slot in slots:
            if self.equipment[slot] and self.durability[slot] > 0:
                self._set_durability(slot, self.durability[slot] - 1)

    def _run_auction(self):
        world = self.world
        if self.auction is None:
            quantity = min(5 if len(self.backpack) >= SLOTS - 2 else 3, count(self.backpack, "junk"))
            if not quantity:
                return
            price = quantity * SELL_PRICE["junk"]
            self.auction = {"quantity": quantity, "price": price, "end_tick": world.tick + 8}
            world.record("auction_opened", "hero", quantity=quantity, price=price)
            return
        quantity = min(self.auction["quantity"], count(self.backpack, "junk"))
        reserve = quantity * SELL_PRICE["junk"]
        if world.tick < self.auction["end_tick"]:
            if world.tick >= self.auction["end_tick"] - 4 and self.auction["price"] == reserve:
                premium = int(quantity > 1) + (self.seed + world.hero.trips) % 2
                if premium:
                    self.auction["price"] += premium
                    world.record("auction_bid", "hero", quantity=quantity, price=self.auction["price"])
            return
        price = self.auction["price"] if quantity == self.auction["quantity"] else reserve
        for _ in range(quantity):
            remove(self.backpack, "junk")
        world.hero.gold += price
        world.record("auction_sold", "hero", quantity=quantity, gold=price)
        self.auction = None

    def _outside(self, now):
        world = self.world
        hero = world.hero
        if self._outleveled(self.location):
            self.retreating = True
            self._move("square")
            return
        if not self._room_remaining(self.location) and self._check_chest(now):
            return
        if self.retreating or self._too_wounded_for_expedition():
            self.retreating = True
            self._move("square")
            return
        if self._collect_loot() or self.retreating:
            return
        if (self.location in FORTRESS_SUPPLY_ROOMS and self.party and hero.hp * 10 < hero.max_hp * 7
                and FORTRESS_ROOMS[self.location] > self.fortress_progress
                and f"field_aid:{self.location}" not in self.occupancies):
            if healed := world.restore_health(hero, percent=25):
                self.occupancies[f"field_aid:{self.location}"] = "used"
                world.record("fortress_field_aid", "hero", location=self.location, healed=healed)
                return
        kind = self._enemy_kind(self.location)
        hunting = self.pastime and self.pastime["target"] == self.location and self.pastime["action"] in HUNT_LOCATIONS
        passing_field = self.location == "field" and self.quest and self.quest.status == "accepted" and self.quest.template != "field"
        if (kind and self._room_remaining(self.location) and not passing_field
                and (self.location not in ("creek", "quarry") or hunting)):
            if self.location in (*RARE_ROOMS, *FORTRESS_GUARD_ROOMS) and not self._able_party():
                world.record("group_required", "hero", location=self.location)
                self.retreating = True
                return
            if kind == "boss":
                choice = self._select("hero", "boss_encounter", "survive",
                                      {"hp": hero.hp, "max_hp": hero.max_hp, "companions": len(self.party)},
                                      ("attack", "return_town"))
                if not choice:
                    return
                if choice.action_id == "return_town":
                    self.retreating = True
                    return
            if self._use_potion_when_wounded():
                return
            self._start_combat(kind, now)
            return
        if (self.location in ENCOUNTERS and self.location not in self.occupancies and self._surface_claim(self.location)
                and ((hunting and (self.pastime.get("hire_fund") or self.pastime.get("recovery_fund")))
                     or (self.quest and self.quest.status == "accepted" and self.quest.template == self.location))):
            marker = f"waiting_for_mob:{self.location}"
            if marker not in self.occupancies:
                self.occupancies[marker] = "checked"
                world.record("surface_contested", "hero", location=self.location,
                             competitor=self._surface_claim(self.location).get("actor"))
            return
        if hunting and self.location != "forest":
            self.retreating = True
            self._move("square")
            return
        if floor := FORTRESS_ROOMS.get(self.location):
            guard_room = FORTRESS_FLOORS[floor - 1][-1]
            if floor == len(FORTRESS_FLOORS) and self.fortress_progress >= floor:
                self.retreating = True
                self._move("square")
            elif self.location != guard_room:
                self._move(guard_room)
            else:
                self._move(FORTRESS_FLOORS[floor][0])
            return
        if self._fortress_pending() and not self.pastime and self.location not in DUNGEON:
            self._move("fortress_entry")
            return
        if hero.level >= FORTRESS_MIN_LEVEL and not self.pastime and self.location not in DUNGEON:
            self._move("square")
            return
        if self.location in DUNGEON and self.quest and self.quest.template in DUNGEON:
            target = self.quest.template
            if self.quest.status == "objective_complete":
                if (self.side_quest and self.side_quest.status == "accepted"
                        and self._room_remaining(self.side_quest.template) and hero.hp * 3 >= hero.max_hp * 2):
                    self._move(self.side_quest.template)
                else:
                    self.retreating = True
                return
            if self.quest.status == "accepted" and self.location == target and target in RECOVERY_QUESTS:
                world.record("quest_token", "hero", quest_id=self.quest.quest_id)
                self._complete_quest()
                return
            if self.quest.status == "accepted" and target != "boss_room":
                if self.location == target:
                    self.retreating = True
                else:
                    self._move(target)
                return
        if self.location == "forest":
            if self.quest and self.quest.template == "forest" and self.occupancies.get("forest") == "cleared":
                self._complete_quest()
            self.retreating = True
        elif self.location == "field":
            if self.pastime or not self.quest or self.quest.template == "field":
                self._move("square")
            else:
                self._move("crossroads")
        elif self.location == "crossroads":
            if self.quest and self.quest.template == "forest":
                self._choose_route("creek", "forest", f"trip-{hero.trips}")
            else:
                self._choose_route("quarry", "dungeon_entry", f"trip-{hero.trips}")
        elif self.location == "creek":
            self._move("ferry" if self.local_quests.get("ford_sign") == "rewarded" else "forest")
        elif self.location == "ferry" and self.local_quests.get("ford_sign") == "rewarded":
            self._move("ford")
        elif self.location == "ford":
            self._move("forest")
        elif self.location == "quarry":
            self._move("dungeon_entry")
        elif self.location == "archive":
            if self._needs_boss_detour():
                self._move("pantry")
            else:
                self._choose_route("pantry", "antechamber", f"delve-{self.delve_id}")
        elif self.location == "exit_passage":
            if self._needs_boss_detour():
                self._move("records_vault")
            else:
                self._choose_route("records_vault", "antechamber", f"delve-{self.delve_id}")
        elif self.location == "records_vault":
            self._choose_route("pump_room", "cistern", f"delve-{self.delve_id}")
        elif self.location in DUNGEON_PATHS:
            self._move(DUNGEON_PATHS[self.location])
        else:
            self.retreating = True

    def _enemy_kind(self, location):
        if location == "forest":
            host = self._surface_host
            return FOREST_ENEMIES[(host.seed + host.world.hero.trips) % len(FOREST_ENEMIES)]
        if location in PACK_VARIANTS or location in FORTRESS_PACK_ROOMS:
            return self._pack_member(location, self.room_kills.get(location, 0))
        return DANGERS.get(location)

    def _pack_member(self, location, index):
        if location in FORTRESS_PACK_ROOMS and index == 1:
            return "forge_sentinel" if FORTRESS_ROOMS[location] > 1 else "dwarf_guard"
        variants = PACK_VARIANTS.get(location, (DANGERS[location],))
        return variants[index % len(variants)]

    def _room_members(self, location):
        first = self.room_kills.get(location, 0)
        return [self._pack_member(location, first + index) for index in range(self._room_remaining(location))]

    def _pack_size(self, location):
        if location in FORTRESS_PACK_ROOMS:
            return 2
        if location not in PACKS:
            return int(location in DANGERS)
        minimum, limit = PACKS[location]
        level = self.delve_level or self.world.hero.level
        return min(limit, max(0, level - minimum + 1))

    def _room_remaining(self, location):
        if location in FORTRESS_ROOMS and FORTRESS_ROOMS[location] <= self.fortress_progress:
            return 0
        if location in ENCOUNTERS and (claim := self._surface_claim(location)):
            if claim.get("actor") != self._surface_actor:
                return 0
        if location in self.occupancies:
            return 0
        return max(0, self._pack_size(location) - self.room_kills.get(location, 0))

    def _remove_room_enemy(self):
        self.room_kills[self.location] = self.room_kills.get(self.location, 0) + 1
        if self.location in FORTRESS_ROOMS:
            self.fortress_room_kills[self.location] = self.room_kills[self.location]
        if not self._room_remaining(self.location):
            self.occupancies[self.location] = "cleared"

    def _enemy_level(self, kind):
        if floor := FORTRESS_ROOMS.get(self.location):
            return min(FORTRESS_MAX_LEVEL, (self.delve_level or self._expedition_level(fortress=True)) + floor - 1)
        level = self.delve_level or self._expedition_level()
        return max(ENEMY_LEVELS[kind], level) if kind in ELITE_SKILLS else level

    def _start_combat(self, kind, now, *, hunt=False):
        if self.location in ENCOUNTERS and not hunt:
            claim = self._surface_claim(self.location)
            if claim and claim.get("actor") != self._surface_actor:
                return
        if hunt:
            level = min(FORTRESS_MAX_LEVEL, self.world.hero.level)
            hp, damage = ENEMIES[kind]
            enemy_id = self.world.start_combat(kind, now, level=level,
                                               stats=(max(32, hp * 3 // 5 + level - 11), min(8, 3 + damage // 5)),
                                               group_required=True, companions=self.party, bounty=18)
        elif self.location in UNDERGROUND:
            level = self._enemy_level(kind)
            hp, damage = ENEMIES[kind]
            fortress = self.location in FORTRESS_ROOMS
            if fortress and kind != "mimic" and self.location not in FORTRESS_GUARD_ROOMS:
                hp = 46 + min(10, hp // 8)
                damage = 8 + int(FORTRESS_ROOMS[self.location] > 1)
            if kind == "boss":
                damage = BOSS_DAMAGE
            if not fortress and kind not in ELITE_SKILLS and kind != "mimic":
                # Packs fight in sequence, so individual enemies have less health.
                hp = hp * 3 // 5
                damage = max(4, damage - 3)
            baseline = FORTRESS_MIN_LEVEL + FORTRESS_ROOMS[self.location] - 1 if fortress else ENEMY_LEVELS[kind]
            growth = max(0, level - baseline) if fortress else level - baseline
            scaled_hp = hp + (2 if fortress else 4) * growth
            scaled_damage = damage + (growth // 3 if fortress else growth)
            slot = -1 if kind == "mimic" else self.room_kills.get(self.location, 0)
            enemy_id = self.world.start_combat(kind, now, level=level,
                                               stats=(max(12, scaled_hp), max(3, scaled_damage)),
                                               group_required=kind in ELITE_SKILLS, room_slot=slot,
                                               reward_level_cap=self._dungeon_reward_cap(self.location),
                                               companions=self.party)
            if damage_taken := self.fortress_guard_damage.get(self.location):
                guard = self.world.actors[enemy_id]
                guard.hp = max(1, guard.max_hp - damage_taken)
        else:
            enemy_id = self.world.start_combat(kind, now, companions=self.party)
            if self.location in ENCOUNTERS:
                self._surface_host.surface_claims[self.location] = {"actor": self._surface_actor, "kind": kind}
        if enemy_id not in self.minds:
            self.minds[enemy_id] = Mind.from_seed(enemy_id, self.seed)
            self.policies[enemy_id] = DecisionPolicy(enemy_id, seed=self.seed)
        self.combat_stall.clear()

    def _chest_visit(self):
        chest = self.chests.get(self.location)
        if self.travel or not chest:
            return None
        if chest["state"] == "approaching":
            return {"phase": "approach", "start_tick": chest["approach_started"], "end_tick": chest["approach_until"]}
        if chest["state"] == "revealed" and self.world.combat and self.world.combat.enemy_id.startswith("mimic-"):
            return {"phase": "mimic"}
        if self.world.tick < chest.get("return_until", 0):
            return {"phase": "return", "start_tick": chest["return_started"], "end_tick": chest["return_until"]}
        return None

    def _leave_chest(self, chest):
        chest["return_started"] = self.world.tick
        chest["return_until"] = self.world.tick + CHEST_RETURN_TICKS

    def _check_chest(self, now):
        chest = self.chests.get(self.location)
        if not chest or self.world.combat or self._room_remaining(self.location):
            return False
        if chest["state"] == "approaching":
            if self.world.tick >= chest["approach_until"]:
                self._open_chest(chest, now)
            return True
        if chest["state"] != "closed":
            return self.world.tick < chest.get("return_until", 0)
        if self.world.tick < chest["noticed_tick"] + CHEST_NOTICE_TICKS:
            return True
        chest["state"] = "approaching"
        chest["approach_started"] = self.world.tick
        chest["approach_until"] = self.world.tick + CHEST_APPROACH_TICKS
        self.world.record("chest_examined", "hero", location=self.location)
        return True

    def _open_chest(self, chest, now):
        if self._outleveled(self.location):
            chest["state"] = "open"
            self._leave_chest(chest)
            self.world.record("chest_opened", "hero", location=self.location, empty=True)
            return
        if (self.location not in FORTRESS_SUPPLY_ROOMS
                and Random(f"{self.seed}:{self.delve_id}:{self.location}").randrange(4) == 0):
            chest["state"] = "revealed"
            self.world.record("mimic_revealed", "hero", location=self.location)
            self._start_combat("mimic", now)
            return
        chest["state"] = "open"
        self._leave_chest(chest)
        self.world.record("chest_opened", "hero", location=self.location)
        supplies = CHEST_LOOT[self.location]
        if self.delve_level >= 5:
            supplies += ("potion",)
        self._drop_loot(supplies, self.delve_level or 3, source="chest")

    def _needs_boss_detour(self):
        return (self.quest is not None and self.quest.template == "boss_room"
                and not self.world.boss_rewarded
                and any(event.kind == "encounter_started" and event.actor_id == "boss"
                        for event in reversed(self.world.events)))

    def _choose_route(self, sidetrack, direct, episode):
        hero = self.world.hero
        neighbors = self._dungeon_plan().neighbors.get(self.location, NEIGHBORS[self.location])
        facts = {"visible_exits": len(neighbors), "exit_available": True,
                 "hp": hero.hp, "max_hp": hero.max_hp, "potions": hero.potions,
                 "destinations": {"explore": PLACES[sidetrack].label, "familiar_route": PLACES[direct].label}}
        if PLACES[self.location].zone in ("town", "outdoors") and hero.hp * 4 >= hero.max_hp * 3 and not self.retreating:
            recent = list(islice((event.details["destination"] for event in reversed(self.world.events)
                                  if event.kind == "travel_started" and event.details["origin"] == self.location
                                  and event.details["destination"] in (sidetrack, direct)), 3))
            if len(recent) >= 2 and recent.count(recent[0]) == len(recent):
                alternative = "explore" if recent[0] == direct else "familiar_route"
                facts["route_interest"] = {alternative: len(recent) * 12}
                facts["recent_passages"] = {PLACES[recent[0]].label: len(recent)}
        goal = f"{self.location}:{direct}"
        context = Context(episode, self.location, goal, "safe",
                          safe=True, force_new="route_interest" in facts,
                          equipment_version=self._equipment_version("hero"))
        self.route_selection = self._policy_select("hero", "route", "explore", facts,
                                                   ("explore", "familiar_route"), context, (self.location,))
        if self.route_selection:
            self._move(sidetrack if self.route_selection.decision.action_id == "explore" else direct)

    def _discard_for(self, item, rarity, upgrade):
        if item not in GEAR or PLACES[self.location].zone in SAFE_ZONES:
            return None
        value = gear_price(Stack(item, rarity=rarity))
        significant = False
        if upgrade:
            slot = GEAR[item]
            equipped = self.equipment[slot]
            if equipped:
                old_score = self._gear_rating(equipped, self.equipment_rarity[slot], self.durability[slot])[0]
                new_score = self._gear_rating(item, rarity, None)[0]
                significant = new_score - old_score >= 1.5
        rare = RARITY_RANK[rarity] >= RARITY_RANK["blue"]
        if not significant and not rare:
            return None
        candidates = []
        for index, stack in enumerate(self.backpack):
            if stack.item == "potion":
                continue
            worth = gear_price(stack) if stack.item in GEAR else SELL_PRICE[stack.item] * stack.quantity
            if significant or value > worth:
                candidates.append((worth, index))
        return min(candidates)[1] if candidates else None

    def _collect_loot(self):
        if self._outleveled(self.location):
            self.loot.pop(self.location, None)
            return False
        items = self.loot.get(self.location)
        if not items:
            return False
        drop = items[0]
        item = drop["item"] if isinstance(drop, dict) else drop
        rarity = item_rarity(item, drop.get("rarity") if isinstance(drop, dict) else None)
        if item == "potion" and self.world.hero.potions:
            items.pop(0)
            return True
        upgrade = item in GEAR and self._is_upgrade(item, rarity)
        stowed = self.equipment[GEAR[item]] if upgrade else item
        discard = None
        if stowed is not None and not can_add(self.backpack, stowed):
            discard = self._discard_for(item, rarity, upgrade)
            if discard is None:
                items.pop(0)
                return True
        essential = item in ("junk", "potion") or RARITY_RANK[rarity] >= RARITY_RANK["blue"]
        actions = ("take_loot",) if essential else ("take_loot", "leave_loot")
        choice = self._select("hero", "loot", "collect_supplies", {"item": item, "upgrade": upgrade},
                              actions, (self.location,))
        if not choice:
            return True
        items.pop(0)
        if choice.action_id == "take_loot":
            if discard is not None:
                stack = self.backpack.pop(discard)
                self.world.record("loot_discarded", "hero", item=stack.item, quantity=stack.quantity,
                                  rarity=item_rarity(stack.item, stack.rarity), replacement=item,
                                  replacement_rarity=rarity)
            self.world.record("loot", "hero", item=item, rarity=rarity)
            if upgrade:
                self._equip_upgrade(item, rarity=rarity)
            else:
                add(self.backpack, item, rarity=rarity if item in GEAR else None)
                if item == "potion":
                    self.world.hero.potions += 1
        return True
