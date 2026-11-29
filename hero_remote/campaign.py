"""Автономный поход от ратуши до подземелья."""
from collections import deque
from dataclasses import asdict, dataclass, replace
from itertools import islice
from math import ceil, dist
from random import Random
from time import time

from .actor_appearance import TOWN_LOOKS, adventurer_look, hero_look, npc_look, street_looks
from .campaign_map import (ARRIVALS, CELLAR_ROOMS, DUNGEON, FORTRESS_FLOORS, FORTRESS_GUARD_ROOMS, FORTRESS_PACK_ROOMS, FORTRESS_PORTALS,
                           FORTRESS_ROOMS, FORTRESS_SUPPLY_ROOMS, GUILD_INTERIOR, GUILD_PLACES, NEIGHBORS, SURFACE,
                           PLACES, PORTAL, PORTALS, POSITIONS, SAFE_ZONES, SIGHT_DISTANCE, SURFACE_PLACES,
                           TAVERN_FLOORS, UNDERGROUND,
                           VISITS, cellar_plan, dungeon_plan, fortress_plan, map_snapshot, next_hop, plan_journey,
                           tavern_stair_route, travel_path, unlocked_surface_edges, visible_path, with_visits)
from .decisions import PRIORITIES, SIGN_TRUST, Mind, choose, decision_options, prior_scores
from .enemy_behavior import preferred_action as enemy_preferred_action, temperament as enemy_temperament
from .equipment import AMMUNITION, CATALOG, FAMILIES_BY_SLOT, ammunition_for, item_id, random_equipment
from .flavor import (ADVENTURER_REACTIONS, ENEMY_NAMES, NPC_ENCOUNTERS, NPC_LINES, REPEAT_QUEST_LINES,
                     TAVERN_QUEST_LINES, is_guild_contract_speech, match_hero_gender)
from .guild_cards import ACTION as CARDS_ACTION, plan_card_visit, start_game as start_card_game
from .hero_tactics import PendingCombatDecision, combat_prior, observed_lessons, preferred_action as hero_preferred_action
from .inventory import (BUY_PRICE, GEAR, MAX_DURABILITY, OUTFIT_ARMOR, RARITY_RANK, RARITY_ROLLS, REPLACEMENTS,
                        SELL_PRICE, SHIELD_ARMOR, SLOTS, UNARMED_DAMAGE, WEAPON_DAMAGE, Stack, add, can_add,
                        count, describe_item, equipment_rating, gear_allowed, gear_price, item_bonuses, item_rarity,
                        occupies_both_hands, remove, roll_rarity, shop_price, take_equipment)
from .learning import LearningState
from .local_quests import (ARCHIVE_MAX_LEVEL, ARCHIVE_MIN_LEVEL, CIVIC_QUESTS, COAST_QUESTS, FORTRESS_HUNT_ENEMIES,
                          FORTRESS_MAX_LEVEL, FORTRESS_MIN_LEVEL, FORTRESS_QUESTS, HUNT_PACK_SIZE,
                          LOCAL_QUESTS, NPC_COMMISSIONS, REPEATABLE_QUESTS, SURFACE_QUESTS)
from .policy import Context, DecisionPolicy
from .possession import HeroInfluence
from .progression import (ABILITY_NAMES, APTITUDES, CLASSES, HUNTER_AFFINITY, MASTERY_THRESHOLDS, PREFERRED_SKILLS,
                          RESPEC_COST, RESPEC_SECONDS, allocate_aptitudes, animal_affinity, class_candidates,
                          next_level_xp, skill_rank)
from .solo_adventures import advance_outings, end_hire, independent_campaign, next_outing_tick, outing_snapshot
from .status_effects import EFFECTS, FORTRESS_KEY_EFFECT, PARTY_ABILITIES, TEMPLE_BLESSINGS
from .terrain import ENCOUNTERS, HUNTING_GROUNDS
from .world import (ATTACKS, DAWN_HOUR, DAY_CYCLE_TICKS, DAYLIGHT_TICKS, DIRECTIONS, ELITE_SKILLS, ENEMIES, ENEMY_LEVELS,
                    FATIGUE_ATTACK_PERCENT, FATIGUE_INCOMING_PERCENT, NIGHT_MOB_ATTACK_PERCENT, NIGHT_RECOVERY_PERCENT,
                    RECOVERY_DESTINATION,
                    SIGN_COOLDOWN_TICKS,
                    SIGN_DAMAGE, TICK_SECONDS, Actor, World, scale_divine_effect)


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
    "harbor_master": ("Марфа · смотрительница порта", "trade_port", "trade_port"),
    "dockworker": ("Степан · мастер причала", "sea_pier", "sea_pier"),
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
    "party_klim": Adventurer("Клим", "class_healer", "male", (59.02, 17.54), -1, "healer_staff", "healer_robe"),
    "party_vara": Adventurer("Варя", "class_knight", "female", (62.2, 18.7), 1, "war_axe", "plate_armor", "steel_shield"),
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
                             description="Гильдия отправляет новичков на учебное поле отработать удары по неподвижному чучелу."),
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
QUEST_LEVEL_WINDOW = 3
LESSONS = ((1, "Удар по предмету спора"), (2, "Самооборона по инструкции"), (3, "Доврачебное зельеварение"))
RANKS = ((0, "Вне штата"), (1, "Стажёр с печатью"), (3, "Штатный герой"), (6, "Ветеран отчётности"))
PRAYER_TICKS = 8
PRAYER_GAIN = 32
HOSPITAL_TREATMENT_COST = 1
AMMUNITION_RESTOCK_AT = 3
ATTENTION_TICKS = int(30 / TICK_SECONDS)
TRUST_LOSS_PER_DAY = 5
LOW_PRANA_THRESHOLD = 25
LOW_PRANA_TRUST_TICKS = int(5 * 60 / TICK_SECONDS)
SIGN_REFLECTION_TICKS = int(60 / TICK_SECONDS)
PEER_POTION_PRICE = 7
SURFACE_RESPAWN_TICKS = ceil(22 / TICK_SECONDS)
NPC_ATTACK_TICKS = ceil(2 / TICK_SECONDS)
NPC_TREATMENT_TICKS = ceil(95 / TICK_SECONDS)
ENEMY_NOTICE_RADIUS = 3.35
NIGHT_NOTICE_RADIUS = 5.6
NIGHT_ESCAPE_SPEED = 7.7
CIVILIAN_NOTICE_RADIUS = 4.3
FORTRESS_TRACKING_SPEED = 2.6
FORTRESS_DEPARTURE_HP_PERCENT = 80
DUNGEON_DEPARTURE_HP_PERCENT = 50
SURFACE_COMBAT = {"creek": (2, 18, 3), "quarry": (3, 23, 4), "forest": (2, 27, 5),
                  **{key: (ground.level, ground.hp, ground.damage) for key, ground in HUNTING_GROUNDS.items()}}
CELLAR_COMBAT = {"cellar_store": (12, 2), "cellar_vault": SURFACE_COMBAT["old_cellar"][1:],
                 "cellar_cistern": (18, 3), "cellar_hollows": (20, 4)}
SURFACE_HUNTS_BEFORE_CELLAR = 3
SURFACE_HUNTS_BEFORE_DELVE = 6
HUNT_LOCATIONS = {"hunt_forest": "forest", "hunt_creek": "creek", "hunt_quarry": "quarry",
                  **{f"hunt_{key}": key for key in HUNTING_GROUNDS}}
HUNT_ACTIONS = frozenset((*HUNT_LOCATIONS, "hunt_supplies"))
COMBAT_ATTACKS = frozenset((*ATTACKS, "assist_attack", "assist_spell", "assist_shoot", "assist_hunt"))
PASTIME_LOCATIONS = {**HUNT_LOCATIONS, "tavern_drink": "tavern", "guild_chat": "guild_board"}
SOLO_DEVOTION_PLACE = "temple"
TAVERN_DRINK_COST = 2
TABLE_SCENE_TICKS = 24
NIGHT_TABLE_TICKS = int(28 / TICK_SECONDS)
NIGHT_SOCIAL_LOCATIONS = {"tavern_drink": "tavern", "tavern_chat": "tavern", "guild_chat": "guild_board"}
TALK_DISTANCE = 6.0
GUILD_TABLEMATES = ("party_klim", "party_vara", "party_taya", "party_lada", "party_miron")
NIGHT_SHELTERS = (GUILD_PLACES - {"guild_gate"}) | {"tavern", "tavern_upper", RECOVERY_DESTINATION,
                                                  "temple", "house_1", "house_2", "house_3", "house_4"}
DIALOGUE_EVENTS = {
    "quest_available": "guild_registrar", "quest_accepted": "guild_registrar", "quest_reward": "guild_registrar",
    "guild_training": "guild_instructor", "class_decision": "guild_instructor", "guild_rank": "guild_ranker",
    "class_reset": "guild_instructor",
    "trade": "innkeeper", "room_ready": "innkeeper", "smith_trade": "blacksmith", "gear_repaired": "blacksmith",
    "gear_replaced": "blacksmith", "prayer": "caretaker", "hospital_treatment": "physician",
    "tavern_drink": "tavern_server",
    "tavern_chat": "tavern_server",
    "dock_manifest": "dockworker",
}
DIALOGUE_MAX_TICKS = ceil(30 / TICK_SECONDS)
SMITH_DIALOGUE_MAX_TICKS = ceil(8 / TICK_SECONDS)
SMITH_DIALOGUE_EVENTS = frozenset(kind for kind, npc in DIALOGUE_EVENTS.items() if npc == "blacksmith")
HERO_REACTIONS = {
    "local_goal_chosen": ("Пора собираться.", "Вот за это дело и возьмусь."),
    "local_quest_objective": ("Вот и добрались до сути.", "Осталось добраться обратно."),
    "defeat": ("Сначала переведу дух.", "Придётся обдумать, где я {просчитался|просчиталась}."),
}
CAST_REACTIONS = {
    "adventurer_solo_accepted": ("Пора собираться.", "Займусь этим лично."),
    "adventurer_solo_defeat": HERO_REACTIONS["defeat"],
    "pet_trained": ("Вот теперь занятие пошло на пользу.", "Будем закреплять пройденное."),
    "npc_routine": ("Пора сменить обстановку.", "У каждого часа своё дело."),
    "hire_declined": ("Сегодня я не пойду.", "Оставлю это дело на другой раз."),
}
NPC_SHIFT_TICKS = 120
HALF_NIGHT_TICKS = (DAY_CYCLE_TICKS - DAYLIGHT_TICKS) // 2
EARLY_NIGHT_STAFF = frozenset({"clerk", "physician", "guild_registrar", "blacksmith", "guild_server"})
LATE_NIGHT_STAFF = frozenset({"tavern_server"})
NIGHT_OWLS = ("caretaker", "guard", "guild_instructor", "guild_ranker", "guild_pet_trainer",
              "ferryman", "quarry_master", "west_ranger", "charcoal_burner", "forest_keeper", "east_lookout")
DANGERS = {"field": "training", "forest": "forest", "creek": "rat", "quarry": "fungus",
           "cellar_store": "rat", "cellar_vault": "bat", "cellar_cistern": "crawler", "cellar_hollows": "sporeling",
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
# Лимит журнала событий: с запасом покрывает окна рефлексии, диалогов, снапшота
# и сканы недавних охот. Длинные регрессионные тесты поднимают лимит локально.
HISTORY_LIMIT = 20_000


def _trim_events(world, limit=HISTORY_LIMIT):
    excess = len(world.events) - limit
    if excess <= 0:
        return
    pending = world.pending_sign
    if pending is not None:
        # Страховка: ожидающий знак не обрезаем, даже если он старше лимита.
        excess = min(excess, pending.seq - 1 - world.event_offset)
    if excess > 0:
        del world.events[:excess]
        world.event_offset += excess


@dataclass
class Travel:
    origin: str
    destination: str
    start_tick: int
    end_tick: int
    approach: tuple = ()
    reason: str = ""
    journey: bool = False
    purpose: str = ""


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
        self.hero_gender = "male"
        self.solo_adventurer = solo_adventurer
        self.solo_worlds = {}
        self.surface_claims = {}
        self.ambush = None
        self.npc_injuries = {}
        self._surface_host = self
        self._surface_actor = "hero"
        self.shared_world = None
        self.shared_actor_id = None
        self.appearance = hero_look(seed)
        self.world = World(seed)
        self.possession = HeroInfluence(self)
        self.minds = {actor_id: Mind.from_seed(actor_id, seed) for actor_id in ("hero", *NPCS, *ADVENTURERS)}
        self.world.hero.aptitudes = allocate_aptitudes(self.minds["hero"], self.world.hero.level)
        self.policies = {actor_id: DecisionPolicy(actor_id, seed=seed) for actor_id in self.minds}
        self.combat_selections = {}
        self._combat_learning = {}
        self.learning = LearningState(seed)
        self._behavior_now = None
        self.route_selection = None
        self.journey = None
        self.location = "square"
        self.travel = None
        self.quest = None
        self.side_quest = None
        self.tavern_quest = None
        self.quest_history = []
        self.local_quests = {}
        self.local_evidence = {}
        self.local_quest_sources = {}
        self.local_quest_levels = {}
        self.local_goal = None
        self.local_detour = None
        self.next_local_trip = 0
        self.local_deferrals = 0
        self.commission_cursor = 0
        self.commission_history = []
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
        self.low_prana_ticks = 0
        self.reflected_sign = 0
        self.backpack = [Stack("potion")]
        self.ammunition = dict.fromkeys(AMMUNITION, 0)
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
        self.cellar_visit_id = 0
        self.cellar_level = 0
        self.room_kills = {}
        self.rest_until = 0
        self.rest_paid = 0
        self.room_ready = False
        self.at_town_since = 0
        self.pastime = None
        self.practice_ability = None
        self.pastime_history = []
        self.hunts_since_cellar = 0
        self.hunts_since_delve = 0
        self.night_leisure = {}
        self.next_pastime_trip = 2 + Random(f"pastime-start:{seed}").randrange(2)
        self.combat_stall = {}
        self.npc_jobs = {actor_id: "work" for actor_id in NPCS}
        self.playing_dialogues = frozenset()
        self.finished_dialogue = None
        self.retreating = False
        self.practiced_abilities = set()
        self.boss_attempted = False

    def snapshot(self):
        world = self.world
        hero = world.hero
        profile = CLASSES.get(hero.specialization)
        fight = world.combat
        signs = {**world.sign_effects, **(fight.sign_effects if fight else {})}
        effects = [self._status_snapshot(slot, active) for slot, active in world.status_effects.items()]
        if fatigue := self._night_fatigue():
            effects.append(fatigue)
        combat = None
        if fight:
            enemy = world.actors[fight.enemy_id]
            night_remaining = world.night_ticks_left
            night_empowered = bool(night_remaining and enemy.kind != "training")
            combat = {"enemy_id": fight.enemy_id, "enemy_hp": enemy.hp,
                      "enemy_max_hp": enemy.max_hp, "round_id": fight.round_id,
                      "level": enemy.level, "attack": enemy.damage, "elite": self._elite_dungeon(self.location),
                      "elite_skill": world.elite_skill(), "slot": fight.room_slot,
                      "night_empowered": night_empowered}
            if night_empowered:
                effects.append({"id": "night_enemy_strength", "name": "Ночное усиление врага",
                                "icon": "sword", "kind": "curse",
                                "description": f"Сила атак противника +{NIGHT_MOB_ATTACK_PERCENT}%.",
                                "expires_tick": world.tick + night_remaining, "source": "Ночь"})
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
                "travel": trip, "pursuit": self._pursuit(), "conversation": self._conversation(),
                "ambient_dialogue": self._nearby_guild_dialogue(),
                "audible_speakers": [actor for actor in ("hero", *NPCS, *ADVENTURERS) if self._speaker_nearby(actor)],
                "pastime": {key: value for key, value in self.pastime.items() if key != "social_contact"}
                if self.pastime else None,
                "guild_rank": RANKS[self.guild_rank][1],
                "guild_skills": [name for _, name in LESSONS[:world.hero.guild_training]],
                "skill_mastery": [
                    {"id": action, "name": ABILITY_NAMES[action], "rank": skill_rank(experience)}
                    for action, experience in sorted(hero.skill_experience.items()) if action in ABILITY_NAMES
                ],
                "auction": self.auction, "praying": world.tick < self.prayer_until,
                "encounters": self._surface_encounters(),
                "room_encounters": [self._room_encounter(location) for location in DANGERS
                                    if location in visible_rooms and self._room_remaining(location)],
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
                "dawn_hour": DAWN_HOUR, "daylight_ticks": DAYLIGHT_TICKS, "day_cycle_ticks": DAY_CYCLE_TICKS,
                "quest": self._quest_snapshot(self.quest) if self.quest else None,
                "quests": self._quest_log(),
                "goal_destination": self._local_destination() if self.local_goal else None,
                "archives": {"eligible": self._archive_level_eligible(),
                             "min_level": ARCHIVE_MIN_LEVEL, "max_level": ARCHIVE_MAX_LEVEL},
                "fortress": {"eligible": self._fortress_level_eligible(),
                             "min_level": FORTRESS_MIN_LEVEL, "max_level": FORTRESS_MAX_LEVEL,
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
                         for actor_id, (label, shop, home) in NPCS.items()],
                "street_looks": street_looks(self.shared_world.roster_seed if self.shared_world else self.seed),
                "inventory": [self._inventory_entry(stack) for stack in self.backpack],
                "inventory_capacity": SLOTS,
                "healing_cooldown": ceil(max(0, world.healing_ready_tick - world.tick) * TICK_SECONDS),
                "equipment": self.equipment.copy(),
                "equipment_details": self._equipped_details(),
                "ammunition": [self._ammunition_entry(kind) for kind in AMMUNITION if self.ammunition[kind]],
                "ammunition_stock": [self._ammunition_entry(kind) for kind in AMMUNITION]
                                    if self.location == "market" else [],
                "smith_stock": self._smith_stock_snapshot() if self.location == "smithy" else [],
                "sign_pending": world.pending_sign is not None,
                "sign_effects": {name: effect["hits"] for name, effect in signs.items()},
                "sign_modifiers": {name: effect["modifier"] for name, effect in signs.items()},
                "status_effects": effects,
                "sign_wait_until": self.sign_wait_until,
                "durability": {slot: {"current": value, "max": MAX_DURABILITY[slot]}
                               for slot, value in self.durability.items() if self.equipment[slot]},
                "equipment_rarity": self.equipment_rarity.copy(),
                "sign_ready_tick": world.sign_ready_tick, "sign_cooldown_ticks": SIGN_COOLDOWN_TICKS,
                "rest_until": self.rest_until,
                "recovery_end_tick": world.recovery_end_tick, "healing_ready_tick": world.healing_ready_tick,
                "delve_id": self.delve_id,
                "delve_level": (self._cellar_enemy_level() if self.location in CELLAR_ROOMS else self.delve_level
                                if self.location in UNDERGROUND else None)}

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

    def _night_fatigue(self):
        if remaining := self.world.night_ticks_left:
            return {"id": "night_fatigue", "name": "Усталость", "icon": "frailty", "kind": "curse",
                    "description": f"Урон атак −{abs(FATIGUE_ATTACK_PERCENT)}%. "
                                   f"Получаемый в бою урон +{FATIGUE_INCOMING_PERCENT}%. "
                                   f"В укрытии на отдыхе восстанавливает до {NIGHT_RECOVERY_PERCENT}% здоровья за ночь.",
                    "expires_tick": self.world.tick + remaining, "source": "Ночь"}
        return None

    def _quest_snapshot(self, quest):
        if quest.template in SURFACE_QUESTS:
            definition = SURFACE_QUESTS[quest.template]
            description = definition.clue if quest.status == "available" else definition.accepted_line
            hunt = self._key_hunt(quest.template) if quest.status == "accepted" else None
            step = self._next_local_evidence(quest.template) if quest.status == "accepted" else None
            evidence = (definition.evidence if quest.status in ("objective_complete", "rewarded") else
                        [item for item in definition.evidence
                         if item.place in self.local_evidence.get(quest.template, ())])
            destination = hunt[0] if hunt else step.place if step else definition.destination
            level = quest.level or definition.level
            xp, gold = self._local_quest_rewards(quest.template, level)
            return dict(asdict(quest), title=definition.title, objective=step.objective if step else definition.objective,
                        description=description, destination=PLACES[destination].label,
                        source=self._local_quest_source(quest.template),
                        evidence=[item.finding for item in evidence],
                        level=level, xp=xp, gold=gold, rarity="common",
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
        entries.extend(Quest(self._local_quest_id(key), key, status, self._local_quest_level(key))
                       for key, status in self.local_quests.items()
                       if status != "rewarded")
        return [self._quest_snapshot(quest) for quest in (*entries, *reversed(self.quest_history))]

    def _class_rules(self):
        profile = CLASSES.get(self.world.hero.specialization)
        return {"ability": ABILITY_NAMES[profile.ability], "equipment": profile.equipment_description} if profile else None

    def _inventory_entry(self, stack):
        rarity = item_rarity(stack.item, stack.rarity)
        row = dict(asdict(stack), rarity=rarity, **describe_item(stack.item, rarity))
        if ammo := ammunition_for(stack.item):
            row["ammunition"] = self._ammunition_entry(ammo)
        if stack.item in GEAR:
            row["wearable"] = gear_allowed(stack.item, self.world.hero.specialization)
        return row

    def _npc_snapshot(self, actor_id, label, shop, home):
        actor = {"id": actor_id, "label": label, "job": self._npc_job(actor_id),
                 "location": self._npc_location(actor_id, shop, home)}
        injury = self.npc_injuries.get(actor_id)
        if injury and self._surface_tick() < injury["until"]:
            offset = self.world.tick - self._surface_tick()
            actor["injury"] = {**injury, **{key: injury[key] + offset for key in ("attacked", "flee", "until")}}
        look = npc_look(self.shared_world.roster_seed if self.shared_world else self.seed, actor_id)
        if look:
            actor["look"] = look
        return actor

    def _adventurer_class(self, member):
        if solo := self.solo_worlds.get(member):
            return solo.world.hero.specialization
        return ADVENTURERS[member].specialization

    def _adventurer(self, member):
        adventurer = ADVENTURERS[member]
        stock = self.adventurer_stock[member]
        solo = self.solo_worlds.get(member)
        actor = solo.world.hero if solo else None
        pet = stock.get("pet")
        specialization = self._adventurer_class(member)
        profile = CLASSES[specialization]
        level = self._adventurer_level(member)
        buff_id = PARTY_ABILITIES.get(specialization)
        buff = EFFECTS.get(buff_id)
        details = solo._equipped_details() if solo else {}
        outfit = details.get("outfit", {}).get("visual", {})
        if specialization == "class_healer" and outfit.get("shape") == "robe":
            outfit["style"] = "healer"
        waiting = not any(stock.get(key) for key in ("outing", "return_to_board", "night_social"))
        outing = outing_snapshot(solo) if solo and member not in self.party else None
        if waiting and outing and solo.location == "guild_board" and not solo.travel:
            outing["position"] = adventurer.position
        if self.shared_world and (leader := self.shared_world.hired_by(member)) and leader is not self:
            outing = self.shared_world.hired_outing(self, leader)
            waiting = False
        return {"id": member, "name": adventurer.name, "role": ROLE_LABELS[profile.role],
                "class": profile.name, "class_icon": profile.icon, "class_color": profile.name_color,
                "gender": adventurer.gender, "level": level,
                "xp": stock.get("level_xp", 0), "next_level_xp": next_level_xp(level),
                "hire_price": self._hire_fee(), "earned_xp": stock.get("xp", 0),
                "gold": stock["gold"], "hp": actor.hp if actor else 100,
                "max_hp": actor.max_hp if actor else 100,
                "aptitudes": actor.aptitudes.copy() if actor else {},
                "guild_training": actor.guild_training if actor else 0,
                "skill_mastery": {action: skill_rank(experience) for action, experience in actor.skill_experience.items()}
                if actor else {},
                "outing": outing, "guild_waiting": waiting,
                "appearance": adventurer_look(self.shared_world.roster_seed if self.shared_world else self.seed, member),
                "guild_position": adventurer.position,
                "guild_path": GUILD_INTERIOR.route(adventurer.position, ARRIVALS["guild_board"]),
                "equipment": solo.equipment if solo else adventurer.equipment,
                "equipment_details": details,
                "fatigue": self._night_fatigue(),
                "pet": pet, "pet_skill": PET_SKILLS.get(pet), "pet_rank": stock.get("pet_rank", 0),
                "buff": {"id": buff_id, "name": buff.name, "description": buff.description,
                         "icon": buff.icon} if buff else None}

    def _adventurer_level(self, member):
        return self.adventurer_stock[member]["level"]

    def _expedition_level(self, *, fortress=False):
        levels = [self.world.hero.level, *(self._adventurer_level(member) for member in self.party)]
        level = ceil((sum(levels) / len(levels) * 3 + max(levels)) / 4)
        if fortress:
            return min(FORTRESS_MAX_LEVEL, max(FORTRESS_MIN_LEVEL, level))
        return level

    def _archive_level_eligible(self):
        return ARCHIVE_MIN_LEVEL <= self.world.hero.level <= ARCHIVE_MAX_LEVEL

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
                preferred = (x + dx, y + 0.84)
                if post := SURFACE.roadside_post(preferred, (x, y)):
                    return location, kind, post
        return None

    def _surface_level(self):
        host = self._surface_host
        realm = self.shared_world
        heroes = ([session.campaign.world.hero.level for session in realm.players.values()] if realm
                  else [host.world.hero.level])
        levels = [*heroes, *(host._adventurer_level(member) for member in ADVENTURERS)]
        count = len(levels)
        return (2 * sum(levels) + count) // (2 * count)

    def _surface_stats(self, location):
        claim = self._surface_claim(location)
        if claim and "stats" in claim:
            return tuple(claim["stats"])
        baseline, hp, damage = SURFACE_COMBAT[location]
        level = self._surface_level()
        growth = max(0, level - baseline)
        return level, hp + growth * 2, damage + growth // 4

    @staticmethod
    def _elite_dungeon(room):
        return room in DUNGEON or room in FORTRESS_ROOMS

    def _enemy_visual_stats(self, location, kind):
        if location in UNDERGROUND:
            level = self._enemy_level(kind, location=location)
            hp, damage = self._underground_stats(location, kind, level)
        elif location in SURFACE_COMBAT:
            level, hp, damage = self._surface_stats(location)
        else:
            level = ENEMY_LEVELS[kind]
            hp, damage = ENEMIES[kind]
        return {"level": level, "hp": hp, "attack": damage, "elite": self._elite_dungeon(location)}

    def _surface_encounters(self):
        hunt = self._key_hunt()
        entries = []
        for location, position in ENCOUNTERS.items():
            claim = self._surface_claim(location)
            if (location in self.occupancies and not (claim and "actor" in claim)) or (claim and "respawn" in claim):
                continue
            kind = claim["kind"] if claim else self._enemy_kind(location)
            if (self.ambush and self.ambush["site"] == location and not self.ambush.get("fleeing")
                    and self.location == location and not self.travel):
                position = self.ambush.get("to", position)
            entries.append({"location": location, "position": position, "kind": kind,
                            **self._enemy_visual_stats(location, kind)})
        # Saves made during the former surface fight can still finish it.
        if self.location == "old_cellar" and self.world.combat:
            ground = HUNTING_GROUNDS[self.location]
            entries.append({"location": self.location, "position": ground.encounter, "kind": ground.kind,
                            **self._enemy_visual_stats(self.location, ground.kind)})
        if hunt:
            location, kind, position = hunt
            level, hp, damage = self._patrol_stats(kind)
            entries.append({"location": location, "position": position, "kind": kind,
                            "level": level, "hp": hp, "attack": damage})
        return entries

    def _nearby_enemy(self, point, *, excluded=(), radius=ENEMY_NOTICE_RADIUS):
        sources = sorted((dist(point, post), location, post) for location, post in ENCOUNTERS.items()
                         if location != "field" and location not in excluded and location not in self.occupancies)
        for distance, location, post in sources:
            if distance > radius:
                break
            if self._surface_claim(location) is None and SURFACE.hostile_clear(point, post):
                return location
        return None

    def _pursuit(self):
        chase = self.ambush
        if chase and "until" in chase and self.world.tick <= chase["until"]:
            return chase.copy()
        return None

    def _chase(self, site, point, until):
        post = ENCOUNTERS[site]
        distance = dist(post, point)
        progress = max(0, 1 - 1.08 / distance) if distance else 0
        target = tuple(a + (b - a) * progress for a, b in zip(post, point))
        return {"site": site, "enemy": self._enemy_kind(site), "from": post, "to": target,
                "start": self.world.tick, "until": until}

    def _flee_surface(self, origin, point, site):
        road = SURFACE.road_refuge(point)
        routes = []
        entry_points = (point, road) if road is not None and road != point else (point,)
        for entry in entry_points:
            for shelter in ("square", "guild_gate"):
                path = SURFACE.road_route(entry, ARRIVALS[shelter])
                if path:
                    path = (point, *path) if entry != point else path
                    length = sum(dist(a, b) for a, b in zip(path, path[1:]))
                    routes.append((SURFACE.distance_to_shelter(path), length, shelter, path))
        if not routes:
            return False
        safe_distance, length, destination, path = min(routes)
        world = self.world
        duration = max(2, ceil(length / (NIGHT_ESCAPE_SPEED * TICK_SECONDS)))
        tick = world.tick
        self.retreating = True
        self.pastime = None
        self.journey = None
        self.ambush = {"site": site, "destination": destination, "fleeing": True}
        if SURFACE.hostile_clear(ENCOUNTERS[site], point):
            safe_tick = tick + ceil(safe_distance * duration / max(0.001, length))
            self.ambush.update(self._chase(site, point, safe_tick))
        self.travel = Travel(origin, destination, tick, tick + duration, path, "night_escape")
        world.record("surface_escape", "hero", location=site, destination=destination, enemy=self._enemy_kind(site))
        return True

    def _intercept_travel(self):
        trip = self.travel
        if (self.ambush or self.world.tick <= trip.start_tick or
                {trip.origin, trip.destination} & UNDERGROUND or
                {trip.origin, trip.destination} == TAVERN_FLOORS or
                (not trip.journey and all(PLACES[place].zone != "outdoors" for place in (trip.origin, trip.destination)))):
            return False
        path = trip.approach or self._travel_path(trip.origin, trip.destination)
        if not path:
            return False
        lengths = [dist(a, b) for a, b in zip(path, path[1:])]
        fraction = min(1.0, (self.world.tick - trip.start_tick) / (trip.end_tick - trip.start_tick))
        remaining = sum(lengths) * fraction
        for a, b, length in zip(path, path[1:], lengths):
            if remaining <= length and length:
                point = tuple(x + (y-x) * remaining / length for x, y in zip(a, b))
                break
            remaining -= length
        else:
            point = path[-1]
        night = bool(self.world.night_ticks_left)
        excluded = () if night else (trip.destination,)
        if self.retreating and not night:
            # An enemy at the site being abandoned must not pull the retreat back to it.
            excluded += (trip.origin,)
        radius = NIGHT_NOTICE_RADIUS if night else ENEMY_NOTICE_RADIUS
        site = self._nearby_enemy(point, excluded=excluded, radius=radius)
        if site is None:
            return False
        if night:
            return self._flee_surface(trip.origin, point, site)
        arrival = ARRIVALS[site]
        if not (SURFACE.hostile_clear(point, arrival) and SURFACE.hostile_clear(ENCOUNTERS[site], arrival)):
            return False
        approach = (point, arrival)
        duration = max(2, ceil(dist(*approach) / (4.6 * TICK_SECONDS)))
        tick = self.world.tick
        self.journey = None
        self.ambush = self._chase(site, arrival, tick + duration)
        self.ambush["destination"] = trip.destination
        self.travel = Travel(trip.origin, site, tick, tick + duration, approach)
        self.world.record("surface_ambush", "hero", location=site, enemy=self._enemy_kind(site))
        return True

    def _handle_ambush(self, now):
        if self.ambush is None:
            return False
        site = self.ambush["site"]
        if self.ambush.get("fleeing") or self.location != site or self.retreating:
            self.ambush = None
            return False
        if self._room_remaining(site):
            if self.world.night_ticks_left and self._flee_surface(site, ARRIVALS[site], site):
                return True
            if not self._use_potion_when_wounded():
                self._start_combat(self._enemy_kind(site), now)
            return True
        if self._collect_loot():
            return True
        destination = self.ambush["destination"]
        self.ambush = None
        self._move(destination)
        return True

    def _attack_exposed_civilians(self):
        tick = self.world.tick
        for actor, (_, shop, home) in NPCS.items():
            if injury := self.npc_injuries.get(actor):
                if tick < injury["until"] + 240:
                    continue
                del self.npc_injuries[actor]
            post = self._npc_location(actor, shop, home)
            if post is None or PLACES[post].zone != "outdoors" or post in VISITS:
                continue
            x, z = POSITIONS[post]
            radius = NIGHT_NOTICE_RADIUS if self.world.night_ticks_left else CIVILIAN_NOTICE_RADIUS
            site = self._nearby_enemy((x + 0.95, z + 0.52), radius=radius)
            if site is None:
                continue
            kind = self._enemy_kind(site)
            damage = self._enemy_visual_stats(site, kind)["attack"]
            self.npc_injuries[actor] = {"enemy": kind, "site": site, "damage": damage,
                                        "attacked": tick, "flee": tick + NPC_ATTACK_TICKS,
                                        "until": tick + NPC_TREATMENT_TICKS}
            event = self.world.record("civilian_attacked", actor, enemy=kind, location=post, damage=damage)
            self._mind(actor).remember(self._shared_event_id(event), "ambushed", (post, kind), important=True)

    def _surface_claimant(self):
        return self.shared_actor_id or self._surface_actor

    def _surface_tick(self):
        return self.shared_world.phase.tick if self.shared_world else self._surface_host.world.tick

    def _surface_claim(self, location):
        claim = self._surface_host.surface_claims.get(location)
        tick = self._surface_tick()
        if claim and claim.get("respawn", tick + 1) > tick:
            return claim
        return None

    def _release_surface(self, *, defeated=False):
        claim = self._surface_claim(self.location)
        if claim and claim.get("actor") == self._surface_claimant():
            claims = self._surface_host.surface_claims
            if defeated:
                claims[self.location] = {"respawn": self._surface_tick() + SURFACE_RESPAWN_TICKS}
            else:
                del claims[self.location]

    @staticmethod
    def _dungeon_reward_cap(location):
        if location in DUNGEON:
            return ARCHIVE_MAX_LEVEL
        if location in FORTRESS_ROOMS:
            return FORTRESS_MAX_LEVEL
        return None

    def _outleveled(self, location):
        cap = self._dungeon_reward_cap(location)
        return cap is not None and self.world.hero.level > cap

    def _npc_job(self, actor):
        if self.shared_world and not self.shared_world.is_host(self):
            return self.shared_world.host._npc_job(actor)
        night_left = self.world.night_ticks_left
        if night_left and actor != "innkeeper":
            late = night_left <= HALF_NIGHT_TICKS
            duty = LATE_NIGHT_STAFF if late else EARLY_NIGHT_STAFF
            seed = self.shared_world.roster_seed if self.shared_world else self._surface_host.seed
            slot = seed + self._surface_tick() // DAY_CYCLE_TICKS
            night_owl = NIGHT_OWLS[slot % len(NIGHT_OWLS)]
            if actor not in duty and (actor != night_owl or late != bool(slot % 2)):
                return "take_break"
        return self.npc_jobs[actor]

    def _npc_location(self, actor, shop, home):
        if self.shared_world and not self.shared_world.is_host(self):
            return self.shared_world.host._npc_location(actor, shop, home)
        tick = self._surface_tick() if self.shared_world else self.world.tick
        if injury := self.npc_injuries.get(actor):
            if injury["flee"] <= tick < injury["until"]:
                return RECOVERY_DESTINATION
        if self._npc_job(actor) == "work":
            return shop
        if self.world.night_ticks_left:
            return home if home != shop else None
        seed = self.shared_world.roster_seed if self.shared_world else self.seed
        if actor == "guard" and (seed + tick // 120) % 2:
            return "tavern"
        return home

    def _social_actor_id(self):
        return getattr(self, "shared_actor_id", None) or self._surface_actor

    def _available_to_talk(self):
        return not (self.travel or self.ambush or self.world.combat or self.world.recovery_end_tick) and self.world.hero.hp > 0

    def _speaker_nearby(self, actor):
        if actor == "hero":
            return True
        if actor == self._social_actor_id() or not self._available_to_talk():
            return False
        host = self._surface_host
        if actor in NPCS:
            _, shop, home = NPCS[actor]
            return host._npc_location(actor, shop, home) == self.location
        if shared := getattr(self, "shared_world", None):
            return shared.can_meet(self, actor)
        if actor in ADVENTURERS:
            solo = host.solo_worlds.get(actor)
            if actor in host.party:
                return (host.location == self.location and host._available_to_talk()
                        and (solo is None or solo.world.hero.hp > 0))
            stock = host.adventurer_stock[actor]
            if solo and (not solo._available_to_talk() or solo.location != self.location):
                return False
            if solo and any(stock.get(key) for key in ("outing", "return_to_board", "night_social")):
                return True
            return (self.location == "guild_board"
                    and dist(ARRIVALS[self.location], ADVENTURERS[actor].position) <= TALK_DISTANCE)
        return False

    def _guild_conversations(self):
        host = self._surface_host
        players = (session.campaign for session in self.shared_world.players.values()) if self.shared_world else (host,)
        for speaker in (*players, *host.solo_worlds.values()):
            activity = speaker.pastime
            if (activity and activity["action"] == "guild_chat" and activity["until"] > speaker.world.tick
                    and (contact := activity.get("social_contact"))):
                yield speaker, contact["partner"]

    def _nearby_guild_dialogue(self):
        if self.location != "guild_board" or not self._available_to_talk():
            return None
        for speaker, partner in self._guild_conversations():
            if (speaker.solo_adventurer and speaker is not self and self._speaker_nearby(speaker._surface_actor)
                    and self._speaker_nearby(partner) and (line := speaker._conversation())):
                return {key: value for key, value in line.items() if key != "_voice"} | {
                    "seq": f"{speaker._surface_actor}:{line['seq']}"}
        return None

    def _conversation(self):
        if self.travel or self.world.combat or self.world.recovery_end_tick:
            return None
        for event in reversed(self.world.events):
            age = self.world.tick - event.tick
            if age >= DIALOGUE_MAX_TICKS:
                break
            if event.kind not in NPC_LINES and event.kind not in ("local_quest_accepted", "local_quest_reward",
                                                                  "shared_meeting"):
                continue
            if event.kind == "room_ready" and self.npc_jobs["innkeeper"] != "work":
                return None
            speech = event.details["speech"] if "speech" in event.details else self._dialogue_line(event)
            if not speech or speech["location"] != self.location or not self._speaker_nearby(speech["npc"]):
                return None
            if event.kind in SMITH_DIALOGUE_EVENTS and age >= SMITH_DIALOGUE_MAX_TICKS:
                return None
            reading_ticks = ceil(max(3.5, 1.25 + len(speech["line"]) / 16) / TICK_SECONDS)
            if event.kind in {"guild_chat", "shared_meeting"} and "interaction" in event.details:
                reading_ticks = min(reading_ticks, TABLE_SCENE_TICKS)
            if event.seq in self.playing_dialogues or (age < reading_ticks and event.seq != self.finished_dialogue):
                actor = speech["npc"]
                voice = event.details.get("_voice") or self._voice_context(actor, event)
                return {**speech, "seq": event.seq, "_voice": {**voice, **self._voice_genders(actor)}}
            return None
        return None

    def _dialogue_line(self, event):
        if event.kind in ("local_quest_accepted", "local_quest_reward"):
            quest = SURFACE_QUESTS[event.details["target"]]
            if (self.location != quest.office or not self._speaker_nearby(quest.giver)
                    or not self._surface_host._npc_at_office(quest.giver, quest.office)):
                return None
            line = quest.accepted_line if event.kind == "local_quest_accepted" else quest.reward_line
            return {"npc": quest.giver, "location": quest.office, "speaker": NPCS[quest.giver][0],
                    "line": match_hero_gender(line, self._visitor_gender())}
        npc = DIALOGUE_EVENTS.get(event.kind)
        lines = NPC_LINES[event.kind]
        if event.details.get("silent_turn_in"):
            return None
        if self.location == "guild_reception" and event.kind in ("quest_available", "quest_accepted"):
            for index in range(event.seq - self.world.event_offset - 2, -1, -1):
                previous = self.world.events[index]
                if previous.kind in ("arrived", "travel_started", "defeat"):
                    break
                if previous.kind == "quest_reward":
                    event.details["silent_turn_in"] = True
                    return None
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
            elif event.kind == "party_formed" and npc in ADVENTURER_REACTIONS:
                lines = (ADVENTURER_REACTIONS[npc]["party_formed"],)
        elif event.kind == "quest_accepted" and event.details.get("location") == "tavern":
            npc = "innkeeper"
            lines = TAVERN_QUEST_LINES
        elif event.details.get("turn_in_batch"):
            lines = ("Все отчёты приняты. Вот награда за выполненные поручения.",)
        elif event.kind == "quest_reward" and sum(q.template == event.details.get("target")
                                                  for q in self.quest_history) > 1:
            lines = REPEAT_QUEST_LINES
        if not self._speaker_nearby(npc):
            return None
        if npc in NPCS:
            speaker = NPCS[npc][0]
            if not self._surface_host._npc_at_office(npc, self.location):
                return None
        elif npc in ADVENTURERS:
            speaker = ADVENTURERS[npc].name
        else:
            return None
        rng = Random(f"dialogue-v1:{self.seed}:{npc}:{event.seq}")
        return {"npc": npc, "location": self.location, "speaker": speaker,
                "line": match_hero_gender(rng.choice(lines), self._visitor_gender())}

    def _visitor_gender(self):
        adventurer = ADVENTURERS.get(self._surface_actor)
        return adventurer.gender if adventurer else self.hero_gender

    def _voice_genders(self, actor_id):
        hero_gender = self._visitor_gender()
        speaker = TOWN_LOOKS.get(actor_id) or ADVENTURERS.get(actor_id)
        if self.shared_world and actor_id in self.shared_world.players:
            speaker = self.shared_world.players[actor_id]
        return {"hero_gender": hero_gender, "speaker_gender": speaker.gender if speaker else hero_gender}

    def _voice_context(self, actor_id, event, memory=None):
        mind = self._mind(actor_id)
        target = event.details.get("target")
        if actor_id == "hero":
            other = SURFACE_QUESTS[target].giver if isinstance(target, str) and target in SURFACE_QUESTS else None
        elif event.kind == "pet_trained":
            other = event.details["owner"]
        elif event.kind in CAST_REACTIONS and event.kind != "hire_declined":
            other = None
        else:
            other = self._social_actor_id()
        tags = {event.kind, self.location}
        if solo := self.solo_worlds.get(actor_id):
            tags.add(solo.location)
        for tag in (other, target, event.details.get("location")):
            if isinstance(tag, str):
                tags.add(tag)
        memory_tags = tags
        if is_guild_contract_speech(actor_id, event.kind):
            memory_tags = {target} if isinstance(target, str) else set()
        memories = mind.recollections(memory_tags, limit=3, related_only=True)
        if memory:
            memories = (memory, *(episode for episode in memories if episode.event_id != memory.event_id))[:3]
        quirk_context = {"spoon_collector": "spoon", "map_collector": "map"}
        relevance = quirk_context.get(mind.quirk)
        quest_context = {}
        if event.kind in ("local_quest_accepted", "local_quest_reward") and target in SURFACE_QUESTS:
            quest = SURFACE_QUESTS[target]
            quest_context = {"title": quest.title, "stage": event.kind}
            if event.kind == "local_quest_reward":
                earlier = next((item for item in reversed(self.world.events)
                                if item.seq < event.seq and item.kind == "local_quest_accepted"
                                and item.details.get("quest_id") == event.details.get("quest_id")), None)
                if earlier:
                    quest_context["earlier_line"] = (earlier.details.get("speech") or {}).get("line", quest.accepted_line)
        shared = getattr(self, "shared_world", None)
        if shared and (session := shared.players.get(actor_id)):
            state = session.campaign.learning.characters.get("hero")
        else:
            learning_actor = self._learning_actor(actor_id)
            state = self._surface_host.learning.characters.get(learning_actor)
        learned_rules = state.voice_rules() if state else []
        return {
            **self._voice_genders(actor_id),
            "traits": asdict(mind.traits),
            **({"quirk": mind.quirk} if not relevance or relevance in tags else {}),
            **({"quest": quest_context} if quest_context else {}),
            "outlook": {**asdict(mind.outlook), "value": PRIORITIES[mind.outlook.priority]},
            "state": {"fear": mind.fear, "confidence": mind.confidence, "divine_trust": mind.trust},
            "toward_other": mind.relationships.get(other, 50) if other else None,
            "preferences": mind.preferences.copy(),
            **({"learned_rules": learned_rules} if learned_rules else {}),
            "memories": [{"outcome": episode.outcome, "tags": list(episode.tags)}
                         for episode in memories],
        }

    def _remember_exchange(self, actor_id, partner_id, event_id, outcome, tags=(), *, change=1,
                           partner_change=None, important=False):
        actor, partner = self._mind(actor_id), self._mind(partner_id)
        if actor is partner:
            return
        actor.remember(event_id, outcome, (partner_id, *tags), important=important, relations={partner_id: change})
        partner.remember(event_id, outcome, (actor_id, *tags), important=important,
                         relations={actor_id: change if partner_change is None else partner_change})

    def _remember_conversation(self, event, speaker):
        if not self._speaker_nearby(speaker):
            return
        details = event.details
        tags = (self.location, *(details[key] for key in ("target", "skill", "rank", "item")
                                 if isinstance(details.get(key), str)))
        if event.kind == "gear_repaired":
            tags += tuple(item["item"] for item in details.get("items", ()) if isinstance(item, dict))
        delta = 3 if event.kind in ("quest_reward", "local_quest_reward", "party_formed") else 1
        self._remember_exchange(self._social_actor_id(), speaker, f"conversation:{self._shared_event_id(event)}",
                                event.kind, tags, change=delta, important=event.kind == "guild_chat" or delta > 1)

    def _cast_visit(self, event):
        destination = event.details["destination"]
        visitor = self._social_actor_id()
        outing = f"outing:{self.world.hero.trips}"
        candidates = []
        for npc, (_, workplace, _) in NPCS.items():
            if workplace != destination or not self._surface_host._npc_at_office(npc, destination):
                continue
            previous = next((episode for episode in reversed(self._mind(npc).recent)
                             if episode.outcome == "workplace_visit" and visitor in episode.tags), None)
            if previous and outing in previous.tags:
                continue
            last_visit = (previous.event_id if type(previous.event_id) is int else previous.order) if previous else 0
            candidates.append((last_visit, npc))
        if not candidates:
            return
        last, npc = min(candidates)
        mind = self._mind(npc)
        opening, outcomes, recollection = NPC_ENCOUNTERS[npc]
        episodes = mind.recollections((visitor, destination), limit=12, related_only=True)
        recalled = {tag for episode in mind.recent if episode.outcome == "visit_recollection"
                    and visitor in episode.tags for tag in episode.tags}
        previous_event = next((episode for episode in episodes if episode.outcome in outcomes
                               and (visitor in episode.tags or episode.outcome == "ambushed")
                               and f"memory:{episode.event_id}" not in recalled), None)
        if previous_event:
            self._set_reaction(event, npc, recollection, memory=previous_event)
            mind.remember(f"recalled:{self._shared_event_id(event)}", "visit_recollection",
                          (visitor, f"memory:{previous_event.event_id}"))
        elif not last:
            self._set_reaction(event, npc, opening)
        mind.remember(self._shared_event_id(event), "workplace_visit", (visitor, destination, outing))

    def _shared_event_id(self, event):
        return f"{self._social_actor_id()}:{event.seq}" if self._social_actor_id() != "hero" else event.seq

    def intervene(self, kind, request_id, now):
        if self.solo_adventurer:
            return None
        world = self.world
        if self.possession.active:
            return world._signs.get(request_id)
        previous = world.pending_sign
        hp_before = world.hero.hp
        event = world.intervene(kind, request_id, now, extra_effects=self._sign_effects(kind),
                                location=self.location, allow_healing=not self.rest_until,
                                trust=self.minds["hero"].trust)
        if event and event is not previous and event is world.pending_sign:
            event.details["hp_before"] = hp_before
            if world.combat:
                event.details["encounter_id"] = world.combat.encounter_id
            hero_policy = self.policies["hero"]
            hero_policy.interrupt(target_type=self.location)
            if world.combat:
                enemy = world.actors[world.combat.enemy_id]
                hero_policy.interrupt(target_type=enemy.kind)
                if enemy.kind != "training":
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
        if action := observation.facts.get("preferred_tactic"):
            return next(choice for choice in decision_options(observation) if choice.action_id == action)
        return choose(observation)

    def _mind(self, actor_id):
        if actor_id == "hero" or actor_id == self._social_actor_id():
            return self.minds["hero"]
        host = self._surface_host
        if actor_id in NPCS:
            return host.minds[actor_id]
        if shared := getattr(self, "shared_world", None):
            if mind := shared.mind(actor_id):
                return mind
        if actor_id in ADVENTURERS:
            if solo := host.solo_worlds.get(actor_id):
                return solo.minds["hero"]
            return host.minds[actor_id]
        return self.minds[actor_id]

    def _observation(self, actor_id, situation, goal, facts, actions, tags):
        mind = self._mind(actor_id)
        observation = mind.observe(situation, goal, facts, tuple(actions), tags)
        return replace(observation, actor_id=actor_id) if actor_id != mind.actor_id else observation

    def _record_choice(self, actor_id, situation, result, source):
        details = {}
        state = self._surface_host.learning.characters.get(self._learning_actor(actor_id))
        if state and state.rows:
            row = state.rows[next(reversed(state.rows))]
            if (row["tick"] == self._surface_host.world.tick and row["situation"] == situation
                    and result.action_id == row["action"] and (row["delta"] or row["prior_delta"])):
                details = {"prior_action": row["prior_action"], "prior_reason_code": row["reason_code"],
                           "student_delta": row["delta"], "prior_delta": row["prior_delta"]}
        self.world.record("decision", actor_id, situation=situation, action=result.action_id,
                          reason_code=result.reason_code, source=source, **details)

    def _learning_actor(self, actor_id):
        return self._surface_actor if actor_id == "hero" else actor_id

    def _learning_context(self, campaign):
        hero = campaign.world.hero
        equipped = [slot for slot, item in campaign.equipment.items() if item and slot in MAX_DURABILITY]
        durability = sum(campaign.durability.get(slot, 0) for slot in equipped)
        maximum = sum(MAX_DURABILITY[slot] for slot in equipped)
        contracts = (campaign.quest, campaign.side_quest, campaign.tavern_quest)
        active_quest = any(quest and quest.status == "accepted" for quest in contracts) or campaign.local_goal
        phase = campaign.world.phase_clock or campaign.world
        until_night = max(0, DAYLIGHT_TICKS - phase.tick % DAY_CYCLE_TICKS)
        return {
            "hp": hero.hp, "max_hp": hero.max_hp, "potions": hero.potions, "gold": hero.gold, "level": hero.level,
            "durability_ratio": durability / max(1, maximum), "night": bool(campaign.world.night_ticks_left),
            "quest_pressure": 1 - min(1, until_night * TICK_SECONDS / 120) if active_quest else 0,
            "elite_skill": campaign.world.elite_skill(),
            "divine": bool(campaign.world.pending_sign or campaign.world.sign_effects
                           or campaign.world.combat and campaign.world.combat.sign_effects),
            "practice": bool(campaign.world.combat and campaign.world.combat.reward_level_cap == 0),
        }

    def _learning_measure(self, actor_id):
        actor_id = self._learning_actor(actor_id)
        host = self._surface_host
        holder = host.solo_worlds.get(actor_id, self if actor_id == self._surface_actor else host)
        hero = holder.world.hero
        stock = host.adventurer_stock[actor_id] if actor_id in host.party else None
        return {
            "hp": hero.hp, "gold": stock["gold"] if stock else hero.gold,
            "potions": stock["potions"] if stock else hero.potions,
            "durability": sum(holder.durability.values()),
            "quests": holder.completed_quests + sum(status == "rewarded" for status in holder.local_quests.values()),
            "seconds": host.world.tick * TICK_SECONDS,
        }

    def _learning_choose(self, observation, prior_decision, scores=None, *, explore=(), episode_id=None,
                         policy_kind=None):
        actor = self._learning_actor(observation.actor_id)
        host = self._surface_host
        if actor not in ("hero", *ADVENTURERS) or prior_decision not in decision_options(observation):
            return prior_decision, None, None
        state = host.learning.for_actor(actor)
        holder = host.solo_worlds.get(actor, self)
        tick = host.world.tick
        if scores is None:
            scores = prior_scores(observation)
        if policy_kind is None:
            policy_kind = {
                "route": "travel", "surface_route": "travel", "outing": "travel", "quarry_path": "travel",
                "pastime": "pastime", "form_party": "party",
            }.get(observation.situation)
        horizon = {"travel": 240, "pastime": 480, "party": DAY_CYCLE_TICKS}.get(policy_kind, 1)
        settle_at = None if policy_kind in {"combat", "social"} else tick + horizon
        choice, source, row_id = state.choose(
            observation, prior_decision, scores, self._learning_context(holder), enabled=host.learning.enabled,
            epsilon=host.learning.epsilon, explore=explore, episode_id=episode_id, policy_kind=policy_kind,
            tick=tick, measurement=self._learning_measure(actor), settle_at=settle_at,
        )
        local_goal = observation.facts.get("local_goals", {}).get(choice.action_id)
        if local_goal is not None:
            state.follow_quest(row_id, f"local:{self._local_quest_id(choice.action_id)}", tick + DAY_CYCLE_TICKS)
        elif choice.action_id == "accept_quest" and observation.situation in ("quest", "tavern_quest"):
            state.follow_quest(row_id, f"guild:{episode_id}", tick + DAY_CYCLE_TICKS)
        elif observation.situation == "surface_route" and episode_id is not None:
            state.rows[row_id]["destination"] = episode_id
        elif choice.action_id in {"pursue_quest", "go_solo"}:
            measurement, _ = state.pending[row_id]
            state.pending[row_id] = (measurement, tick + 1)
        return choice, source, (actor, row_id)

    def _learning_settle(self, row_id, *, outcome=None, extra=None, defeat=False):
        if row_id is not None:
            actor, sequence = row_id
            self._surface_host.learning.for_actor(actor).settle(
                sequence, self._learning_measure(actor), outcome=outcome, extra=extra, defeat=defeat,
            )

    def _learning_discard(self, row_id):
        if row_id is not None:
            actor, sequence = row_id
            self._surface_host.learning.for_actor(actor).discard(sequence)

    def _learning_finish(self, kind, *, defeat=False, extra=None):
        actor = self._surface_actor
        state = self._surface_host.learning.characters.get(actor)
        if state:
            for row_id in tuple(state.pending):
                if state.rows[row_id]["kind"] == kind:
                    self._learning_settle((actor, row_id), defeat=defeat, extra=extra)

    def _update_learning(self, previous_tick, new_events):
        if self.world.tick == previous_tick:
            return
        host = self._surface_host
        actors = (self._surface_actor,) if self.solo_adventurer else ("hero", *self.party)
        defeated = any(event.kind == "defeat" for event in new_events)
        arrived = defeated or any(event.kind in ("arrived", "quest_reward", "local_quest_reward") for event in new_events)
        destinations = {event.details["destination"] for event in new_events if event.kind == "arrived"}
        party_finished = defeated or any(event.kind == "party_disbanded" for event in new_events)
        turned_in = {
            f"{'local' if event.kind == 'local_quest_reward' else 'guild'}:{event.details['quest_id']}"
            for event in new_events if event.kind in ("quest_reward", "local_quest_reward")
        }
        for actor in actors:
            state = host.learning.for_actor(actor)
            state.seconds += (self.world.tick - previous_tick) * TICK_SECONDS
            for key, (_, due) in tuple(state.pending.items()):
                if due is None:
                    continue
                row = state.rows[key]
                own_defeat = defeated and actor == self._surface_actor
                quest = row.get("follow_quest")
                if quest is not None:
                    if quest in turned_in or own_defeat or host.world.tick >= due:
                        self._learning_settle((actor, key), defeat=own_defeat, extra={"quests": int(quest in turned_in)})
                elif (host.world.tick >= due or own_defeat
                      or row["kind"] == "travel" and (row.get("destination") in destinations
                                                      if row.get("destination") else arrived)
                      or row["kind"] == "party" and party_finished):
                    self._learning_settle((actor, key), defeat=own_defeat)
        if self is host:
            for actor, state in sorted(self.learning.characters.items()):
                if self.shared_world and not self.shared_world.is_host(self) and actor in ADVENTURERS:
                    continue
                state.update(enabled=self.learning.enabled, submit=self.learning.submit,
                             world_id=self.learning.world_id, emit=self._learning_rule)

    def _learning_rule(self, actor, rule, active):
        self.world.record("learning_rule", actor, rule=rule, active=active)

    def _select(self, actor_id, situation, goal, facts, actions, tags=()):
        observation = self._observation(actor_id, situation, goal, facts, actions, tags)
        result = self.decide(observation)
        if result in decision_options(observation):
            result, source, _ = self._learning_choose(observation, result)
            self._record_choice(actor_id, situation, result, source or "provider")
            return result
        return None

    def _behavior_choice(self, observation, local_actions=None, *, scope=None, explore=()):
        local = observation if local_actions is None else replace(observation, actions=tuple(local_actions))
        prior = self.decide(local)
        decision, source, _ = self._learning_choose(
            observation, prior, episode_id=scope.episode_id if isinstance(scope, Context) else scope,
            explore=explore)
        return decision, source or "provider"

    def _learning_ready(self):
        state = self._surface_host.learning
        actor = state.characters.get(self._surface_actor)
        return state.enabled and actor is not None and actor.ready and not actor.model_failed

    def _decide_behavior(self, actor_id, situation, goal, facts, actions, tags=(), *, local_actions=None, scope=None,
                         record_prior=True, explore=()):
        observation = self._observation(actor_id, situation, goal, facts, actions, tags)
        choice, source = self._behavior_choice(observation, local_actions, scope=scope, explore=explore)
        if choice in decision_options(observation):
            if source and (record_prior or source in {"student", "exploration"}):
                self._record_choice(actor_id, situation, choice, source)
            return choice
        return None

    def _policy_select(self, actor_id, situation, goal, facts, actions, context, tags):
        observation = self._observation(actor_id, situation, goal, facts, actions, tags)
        selection = self.policies[actor_id].select(observation, context, self.decide)
        if selection:
            choice, source, _ = self._learning_choose(observation, selection.decision, episode_id=context.episode_id)
            if source:
                selection = replace(selection, decision=choice, source=source)
                self.policies[actor_id].interrupt()
            self._record_choice(actor_id, situation, selection.decision, selection.source)
        return selection

    def _equipment_version(self, actor_id):
        if actor_id != "hero":
            return "creature"
        return "/".join(f"{item}:{self.equipment_rarity[slot]}" if item and self._has_ammunition(item) else "-"
                        for slot, item in sorted(self.equipment.items()))

    def advance(self, now, *, guild_wait_target=None):
        events = self.world.events
        previous = len(events)
        previous_tick = self.world.tick
        previous_activity = self.pastime
        if guild_wait_target is None:
            self._offer_learning_practice(now)
        self._advance(now, guild_wait_target=guild_wait_target)
        if previous_activity and (contact := previous_activity.get("social_contact")) and (
                previous_activity is not self.pastime or not self._speaker_nearby(contact["partner"])):
            self._finish_social_contact(previous_activity, "interrupted")
        new_events = events[previous:]
        defeated = any(event.kind == "defeat" for event in new_events)
        for event in new_events:
            if event.kind in NPC_LINES or event.kind in ("local_quest_accepted", "local_quest_reward"):
                speech = event.details["speech"] = self._dialogue_line(event)
                if speech:
                    speaker = speech["npc"]
                    event.details["_voice"] = self._voice_context(speaker, event)
                    if "interaction" not in event.details:
                        self._remember_conversation(event, speaker)
            if not self.solo_adventurer:
                if lines := HERO_REACTIONS.get(event.kind):
                    self._set_reaction(event, "hero", lines)
                elif lines := CAST_REACTIONS.get(event.kind):
                    speaker = "guild_pet_trainer" if event.kind == "pet_trained" else event.actor_id
                    reaction = ADVENTURER_REACTIONS.get(speaker, {}).get(event.kind, lines)
                    self._set_reaction(event, speaker, reaction)
                elif event.kind == "arrived":
                    self._cast_visit(event)
                if event.kind == "pet_trained":
                    owner = event.details["owner"]
                    self._mind("guild_pet_trainer").remember(event.seq, event.kind,
                                                              (owner, "guild_kennel", event.details["kind_of_pet"]),
                                                              relations={owner: 1})
            if event.kind != "victory" or not defeated:
                self._reflect_on_adventure(event)
        if not self.solo_adventurer and self.world.tick > previous_tick:
            self._update_low_prana_trust()
            self.possession.eject_if_low_trust()
        self._update_learning(previous_tick, new_events)
        _trim_events(self.world, HISTORY_LIMIT)

    def _offer_learning_practice(self, now):
        world = self.world
        if (self.location not in {"guild_board", "guild_training"} or not self._learning_ready()
                or world.paused or world.combat or world.recovery_end_tick or not world.hero.hp
                or world.night_ticks_left or self.travel or self.party or self.pastime or self.rest_until
                or self.retreating or self.possession.active or self._conversation()):
            return
        host = self._surface_host
        state = host.learning.for_actor(self._surface_actor)
        if state.seconds - state.last_practice < DAY_CYCLE_TICKS * TICK_SECONDS:
            return
        if not self.solo_adventurer and self._guild_target() is not None:
            return
        if self.shared_world and (self.shared_world.following(self)
                                  or self.shared_actor_id in self.shared_world.expeditions):
            return
        state.last_practice = state.seconds
        world.start_combat("training", now, reward_level_cap=0)
        self.combat_stall.clear()

    def _update_low_prana_trust(self):
        world = self.world
        if world.prana >= LOW_PRANA_THRESHOLD:
            self.low_prana_ticks = 0
            return
        self.low_prana_ticks += 1
        if self.low_prana_ticks < LOW_PRANA_TRUST_TICKS:
            return
        self.low_prana_ticks = 0
        mind = self.minds["hero"]
        if mind.trust > 0:
            mind.trust -= 1
            world.record("divine_attitude", "hero", outcome="low_prana", change=-1, trust=mind.trust)

    def _set_reaction(self, event, speaker, lines, *, memory=None):
        line = lines if isinstance(lines, str) else lines[int(self._mind(speaker).outlook.prudence > 50)]
        event.details["_reaction"] = {
            "actor": speaker, "line": match_hero_gender(line, self._visitor_gender()),
            "location": self.location if self._speaker_nearby(speaker) else None,
            "context": self._voice_context(speaker, event, memory),
        }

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
            self.possession.eject_if_low_trust()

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
        offset = self.world.event_offset
        for index in range(event.seq - offset - 2, -1, -1):
            prior = events[index]
            if prior.tick < cutoff:
                break
            if prior.kind != "sign_interpreted":
                continue
            sign_seq = prior.details["sign_seq"]
            if sign_seq - offset - 1 < 0:
                break
            sign = events[sign_seq - offset - 1]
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

    def _advance(self, now, *, guild_wait_target=None):
        world = self.world
        if world.paused:
            return
        self.possession.advance()
        self._behavior_now = now
        realm = self.shared_world
        if realm and (expedition := realm.following(self)) and realm.follow(self, now, expedition):
            return
        conversation = self._conversation()
        if not conversation:
            self._react_to_sign()
        previous = len(world.events)
        fight = world.combat
        if fight:
            self._combat_choices(now)
        world.advance(now)
        if not fight and world.night_ticks_left and self._resting_in_shelter():
            world.recover_at_night(world.hero)
            for member in self.party:
                solo = self.solo_worlds.get(member)
                if solo and not solo.world.recovery_end_tick:
                    world.recover_at_night(solo.world.hero)
        if not self.solo_adventurer and (not realm or realm.is_host(self)):
            roster = ({member: profile for member, profile in ADVENTURERS.items() if realm.hired_by(member) is None}
                      if realm else ADVENTURERS)
            advance_outings(self, roster, now)
            if realm:
                realm.bind_solos()
        for enemy_id, corpse in tuple(self.corpses.items()):
            if world.tick >= corpse["expires_tick"]:
                del self.corpses[enemy_id]

        # Consume the authoritative round events once; decisions themselves do not mutate the world.
        if fight:
            round_events = world.events[previous:]
            for event in round_events:
                self._apply_combat_event(event, fight.enemy_id)
            self._settle_combat_round(fight, round_events)
            if not world.combat:
                self._complete_combat(round_events)
                if fight.enemy_id != "boss":
                    self.minds.pop(fight.enemy_id, None)
                    self.policies.pop(fight.enemy_id, None)
        routine_tick = self._surface_tick() if realm else world.tick
        if (not world.night_ticks_left and (not realm or realm.is_host(self))
                and routine_tick % NPC_SHIFT_TICKS == 0):
            self._npc_routines(now)
        if PLACES[self.location].zone in SAFE_ZONES and (world.tick - self.at_town_since) % 40 == 0:
            self.minds["hero"].recover_in_town()
        if self.party and not world.combat and not self.travel and PLACES[self.location].zone in SAFE_ZONES:
            self._companion_field_treatment()
        if conversation or world.combat or world.recovery_end_tick:
            if world.recovery_end_tick:
                self.possession.stop("unavailable")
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
                if self._learning_ready() and not (critical or fortress_recovery) and "prayer_chosen" not in self.occupancies:
                    choice = self._decide_behavior("hero", "temple_prayer", "decide_whether_to_pray",
                                                   {"prana": world.prana, "hp": hero.hp, "max_hp": hero.max_hp},
                                                   ("pray", "skip_prayer"), ("temple",), local_actions=("pray",),
                                                   record_prior=False)
                    if choice is None:
                        return
                    if choice.action_id == "skip_prayer":
                        self.occupancies["prayer_skipped"] = "checked"
                    else:
                        self.occupancies["prayer_chosen"] = "checked"
                if critical or fortress_recovery or "prayer_skipped" not in self.occupancies:
                    self._pray()
                    return
        if not self.solo_adventurer and (not realm or realm.is_host(self)) and world.tick % 12 == 0:
            self._attack_exposed_civilians()
        if self.travel:
            if self._walking_underground():
                self._explore_dungeon()
            elif self._intercept_travel():
                return
            if world.tick >= self.travel.end_tick:
                self._arrive()
            return
        if self.rest_until:
            self._check_rest()
            return
        if fight or world.tick < self.sign_wait_until:
            return
        if self._handle_ambush(now):
            return
        if self.possession.consider_rest():
            return
        if world.night_ticks_left:
            if self.pastime and self.pastime["action"] == CARDS_ACTION and self._run_pastime(now):
                return
            if not self._night_turn_in():
                self._spend_night(now)
            return
        if self.pastime and (self.pastime.get("night") or self.pastime["action"] == "night_rest"):
            self.pastime = None
        if guild_wait_target is not None:
            self._spend_guild_wait(now, guild_wait_target)
            return
        if PLACES[self.location].zone in SAFE_ZONES and world.hero.level > ARCHIVE_MAX_LEVEL:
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
        self._stow_empty_weapon()
        self._equip_spare()
        safe = PLACES[self.location].zone in SAFE_ZONES
        too_wounded = self._too_wounded_for_expedition()
        if safe and too_wounded:
            if not world.can_restore_health(world.hero):
                if self._can_buy_tavern_potion():
                    self._trade()
                return
            if self._rest():
                return
        hero = world.hero
        if safe and not too_wounded and self._restock_ammunition():
            return
        if (safe and not too_wounded and hero.hp * 2 < hero.max_hp
                and not (self.pastime or self.local_goal or self.auction or count(self.backpack, "junk"))
                and len(self.backpack) < SLOTS - 1
                and (not world.can_restore_health(hero) or not hero.gold and not hero.potions)):
            needs = ["health"] if hero.potions else ["health", "potion"]
            if self._start_supply_hunt(needs, reason="recover_supplies"):
                return
        if (safe and not too_wounded and not self.solo_adventurer
                and not self.pastime and not world.hero.gold
                and world.hero.hp * 2 >= world.hero.max_hp):
            if count(self.backpack, "junk"):
                self._trade()
            elif not self._unload_pack():
                self._start_supply_hunt([] if hero.potions else ["potion"], reason="empty_purse")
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
        if (self.journey and not self.travel and not fight and not world.recovery_end_tick
                and not self.retreating and not world.night_ticks_left and not self.pastime):
            # Возвращение к исходному делу после остановки по пути.
            if self._start_journey_leg():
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

    def _resting_in_shelter(self):
        return (self.location in NIGHT_SHELTERS and not self.travel
                and not self.world.combat and not self.world.recovery_end_tick)

    def _night_leisure(self):
        cycle = self._surface_host.world.tick // DAY_CYCLE_TICKS
        if self.night_leisure.get("cycle") != cycle:
            self.night_leisure = {"cycle": cycle}
        return self.night_leisure

    def _night_turn_in(self):
        host = self._surface_host
        registrar = "guild_registrar"
        guild_ready = self._guild_turn_ins() if host._npc_at_office(registrar, "guild_reception") else ()
        local_ready = [key for key, status in self.local_quests.items() if status == "objective_complete"
                       and host._npc_at_office(SURFACE_QUESTS[key].giver, SURFACE_QUESTS[key].office)]
        if guild_ready and self.location == "guild_reception":
            self.pastime = None
            self._turn_in_guild(guild_ready)
            return True
        for key in local_ready:
            if self.location == SURFACE_QUESTS[key].office:
                self.pastime = None
                self._reward_local_quest(key)
                return True
        if (self.retreating or self._too_wounded_for_expedition() or PLACES[self.location].zone not in SAFE_ZONES):
            return False
        offices = ({"guild_reception"} if guild_ready else set())
        offices.update(SURFACE_QUESTS[key].office for key in local_ready)
        offices = {office for office in offices if PLACES[office].zone in SAFE_ZONES}
        if offices:
            destination = min(offices, key=lambda office: (dist(POSITIONS[office], POSITIONS[self.location]), office))
            self._move(destination)
            if self.travel:
                self.pastime = None
                return True
        return False

    def _npc_at_office(self, actor, office):
        _, shop, home = NPCS[actor]
        return shop == office and self._npc_job(actor) == "work" and self._npc_location(actor, shop, home) == office

    def _spend_night(self, now):
        world = self.world
        if PLACES[self.location].zone not in SAFE_ZONES:
            self.pastime = None
            if not self.retreating and self._collect_loot():
                return
            self.retreating = True
            self._move("square")
            return
        if (self._needs_town_treatment() and self._rest()) or self._seek_prayer() or self._smith():
            self.pastime = None
            return
        leisure = self._night_leisure()
        next_action = self.pastime["action"] if self.pastime else None
        if self.location == "guild_board" and start_card_game(self):
            return
        if next_action == "tavern_sleep":
            if self._book_tavern_room():
                return
        elif next_action in NIGHT_SOCIAL_LOCATIONS and self._run_pastime(now):
            return
        if self.location != "guild_board" and plan_card_visit(self):
            self.pastime = {"action": "guild_chat", "target": "guild_board", "until": 0, "night": True}
            self._run_pastime(now)
            return
        hero = world.hero
        if (not self.solo_adventurer and self.location in {"tavern", "tavern_upper"}
                and leisure.get("last") and not leisure.get("booked")
                and not self._needs_town_treatment()
                and hero.gold >= world.balance.tavern_rest_cost + BUY_PRICE["potion"]
                and world.night_ticks_left > int((world.balance.tavern_rest_seconds + 12) / TICK_SECONDS)):
            self.pastime = {"action": "tavern_sleep", "target": "tavern_upper", "until": 0, "night": True}
            if self._book_tavern_room():
                return
        near_dawn = world.night_ticks_left < int(45 / TICK_SECONDS)
        if self.solo_adventurer:
            tavern = self._surface_actor in tuple(ADVENTURERS)[::2]
        else:
            last = leisure.get("last")
            tavern = (last != "tavern_chat" if last else PLACES[self.location].zone == "town")
        if near_dawn:
            tavern = PLACES[self.location].zone == "town"
        action = "tavern_chat" if tavern else "guild_chat"
        if (tavern and not leisure.get("drank") and not self._needs_town_treatment()
                and hero.gold >= TAVERN_DRINK_COST + 2):
            action = "tavern_drink"
        self.pastime = {"action": action, "target": NIGHT_SOCIAL_LOCATIONS[action], "until": 0, "night": True}
        self._run_pastime(now)

    def _routine_observation(self, actor_id, shift):
        _, shop, home = NPCS[actor_id]
        return self._observation(actor_id, "routine", "manage_duties",
                                 {"previous_job": self.npc_jobs[actor_id], "shift": shift,
                                  "visitor_present": self.location == shop, "visitor": self._surface_actor,
                                  "workplace": PLACES[shop].label, "break_place": PLACES[home].label},
                                 ("work", "take_break"), ("town", self._surface_actor, shop, home))

    def _npc_routines(self, now):
        shift = self.world.tick // NPC_SHIFT_TICKS
        for actor_id, (_, shop, home) in NPCS.items():
            if shop == home:
                continue
            observation = self._routine_observation(actor_id, shift)
            choice = self.decide(observation)
            if choice not in decision_options(observation):
                continue
            self._record_choice(actor_id, "routine", choice, "provider")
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
        round_token = world.combat_token("hero")[:3]
        for actor_id, pending in tuple(self._combat_learning.items()):
            if pending.token != round_token:
                self._learning_discard(pending.row_id)
                del self._combat_learning[actor_id]
        episode_id = f"combat:{self._surface_actor}:{fight.encounter_id}"
        if now >= fight.deadline:
            return
        if self.shared_world and not self.solo_adventurer:
            self.shared_world.prepare_support(self)
        enemy = world.actors[fight.enemy_id]
        blocked_weapon = self._stow_empty_weapon()
        buff_available = "party" not in world.status_effects and not any(
            action in PARTY_ABILITIES.values() for action in fight.assistance.values())
        for member in self.party:
            solo = independent_campaign(self, member, ADVENTURERS[member])
            solo._stow_empty_weapon()
            weapon = solo._usable_weapon()
            if member in fight.assistance:
                if fight.assistance[member] in ("assist_shoot", "assist_hunt") and not ammunition_for(weapon):
                    fight.assistance[member] = "assist_attack"
                continue
            if now >= fight.deadline or solo.world.hero.hp <= 0:
                continue
            companion = solo.world.hero
            stock = self.adventurer_stock[member]
            ready = stock.get("healing_ready_tick", 0)
            if companion.hp * 2 <= companion.max_hp and stock["potions"] and world.tick >= ready:
                stock["potions"] -= 1
                stock["healing_ready_tick"] = world.tick + ceil(world.balance.healing_cooldown_seconds / TICK_SECONDS)
                companion.hp += min(companion.max_hp - companion.hp, max(1, companion.max_hp // 12))
                world.record("companion_potion", member, hp=companion.hp)
            facts = world.combat_facts("hero")
            specialization = companion.specialization
            shape = CATALOG[weapon].shape if weapon in CATALOG else weapon
            facts["role"] = CLASSES[specialization].role
            facts["own_health"] = companion.hp
            facts["own_max_health"] = companion.max_hp
            facts["potions"] = stock["potions"]
            facts["enemy_level"] = enemy.level
            facts["elite_skill"] = world.elite_skill()
            visitor = self._social_actor_id()
            team = tuple(peer for peer in self.party if peer != member)
            facts.update(interlocutor=visitor, visitor=visitor, party_members=team)
            actions = ("assist_attack", "assist_guard")
            if facts["role"] == "healer" and facts["hp"] < facts["max_hp"] and world.can_restore_health(world.hero):
                actions += ("assist_heal",)
            buff_action = PARTY_ABILITIES.get(specialization)
            if buff_action and buff_available:
                actions += (buff_action,)
            lessons = solo.minds["hero"].combat_lessons.get(enemy.kind, ())
            if facts["elite_skill"] == "quake" and "quake" in lessons and "assist_guard" in fight.assistance.values():
                actions = tuple(action for action in actions if action != "assist_guard")
            elif (facts["elite_skill"] == "mend" and "mend" in lessons
                  and not any(action in ("assist_attack", "assist_spell", "assist_shoot", "assist_hunt")
                              for action in fight.assistance.values())):
                actions = ("assist_attack",)
            observation = self._observation(member, "party_combat", "protect_party", facts,
                                            actions, (self.location, visitor, facts["enemy_kind"], *team))
            prior = self.decide(observation)
            if prior in decision_options(observation):
                aid, source, row_id = self._learning_choose(observation, prior, combat_prior(observation, prior),
                                                           episode_id=episode_id, policy_kind="combat")
                self._record_choice(member, "party_combat", aid, source or "provider")
                action = aid.action_id
                if action == "assist_attack":
                    if ammunition_for(weapon):
                        stock = self.adventurer_stock[member]
                        pet = stock.get("pet")
                        action = "assist_hunt" if pet else "assist_shoot"
                    elif shape in ("staff", "wand", "mage_staff"):
                        action = "assist_spell"
                fight.assistance[member] = action
                if row_id is not None:
                    self._combat_learning[member] = PendingCombatDecision(row_id, round_token, action, False)
                if action == buff_action:
                    buff_available = False
        fight.pet_support = {stock["pet"]: stock["pet_rank"] for member, action in fight.assistance.items()
                             if action == "assist_hunt" and (stock := self.adventurer_stock[member]).get("pet")
                             and stock.get("pet_rank")}
        own_pet, rank = self._own_pet()
        if own_pet and rank and world.actors[fight.enemy_id].kind != "training":
            fight.pet_support[own_pet] = max(rank, fight.pet_support.get(own_pet, 0))
        if world.night_ticks_left and enemy.kind != "training":
            if "hero" not in fight.choices and "flee" in world.combat_options("hero"):
                world.submit("hero", world.combat_token("hero"), "flee", now)
        participants = ("hero",) if enemy.kind == "training" else ("hero", fight.enemy_id)
        for actor_id in participants:
            if actor_id in fight.choices:
                continue
            legal = original = world.combat_options(actor_id)
            actor = world.actors[actor_id]
            finishing = ()
            if actor_id == "hero":
                if "flee" in original and fight.group_required and self.party and not self._able_party():
                    original = ("flee",)
                incoming = max((world.attack_damage(enemy, actor, action) for action in
                                world.combat_options(fight.enemy_id) if action in ATTACKS),
                               default=0)
                if world.elite_skill() == "quake":
                    incoming += world.quake_damage(enemy)
                incoming = world.hero_damage_taken(incoming)
                if incoming:
                    incoming = max(1, incoming + world.sign_modifier(world.sign_effects, "frailty")
                                   + world.sign_modifier(world.sign_effects, "ward"))
                    incoming = world.fatigue_damage_taken(incoming)
                if actor.hp > incoming and (not fight.group_required or fight.assistance):
                    barrier = -world.sign_modifier(fight.sign_effects, "foe_barrier")
                    finishing = tuple(action for action in original if action in ATTACKS
                                      and max(1, world.attack_damage(actor, enemy, action) - barrier) >= enemy.hp)
                if finishing:
                    original = finishing
                elif ("first_aid" in original and actor.hp * 5 <= actor.max_hp * 3
                      and world.first_aid_health() > incoming):
                    original = ("first_aid",)
                elif "potion" in original and actor.hp * 5 <= actor.max_hp * 3:
                    if world.potion_health(actor) > incoming:
                        original = ("potion",)
                    elif actor.hp > incoming:
                        original = tuple(action for action in original if action != "potion")
                if (blocked_weapon and "flee" in original
                        and actor.hp <= self._retreat_hp() + self._fight_cost(enemy)):
                    original = ("flee",)
                elif (self._group_in_archives() and not world.night_ticks_left
                      and "flee" in original and actor.hp > self._retreat_hp() + incoming
                      and self._archive_fight_ready(enemy.kind, enemy=enemy)):
                    original = tuple(action for action in original if action != "flee") or original
                elif ("flee" in original and not fight.group_required and "attack" in original
                      and actor.hp > self._retreat_hp() + self._fight_cost(enemy)):
                    original = tuple(action for action in original if action != "flee")
            if actor_id == "hero" and self.location == "field" and self.practice_ability in original:
                original = (self.practice_ability,)
            options = tuple(action for action in original
                            if self.combat_stall.get(f"{actor_id}:{action}", 0) < 3) or original
            facts = world.combat_facts(actor_id) if actor_id == "hero" else world.enemy_combat_facts()
            if actor_id == "hero" and blocked_weapon:
                facts["out_of_ammunition"] = True
            enemy_kind = facts["enemy_kind"]
            opponent = fight.enemy_id if actor_id == "hero" else "hero"
            finishing_round = finishing or actor_id != "hero" and facts["enemy_hp"] <= actor.damage
            risk = "finishing" if finishing_round else "threat"
            if actor_id == "hero":
                facts.update(previous_action=fight.previous_actions.get("hero"),
                             specialization=actor.specialization,
                             opponent_previous_action=fight.previous_actions.get(fight.enemy_id),
                             previous_damage_taken=fight.previous_damage.get("hero", 0),
                             incoming_damage=incoming, reserve_hp=self._retreat_hp(),
                             enemy_level=enemy.level,
                             elite_skill=world.elite_skill(), covered="assist_guard" in fight.assistance.values(),
                             opening=bool(actor.distraction),
                             attack_damage={action: world.attack_damage(actor, enemy, action)
                                            for action in options if action in ATTACKS})
                lessons = self.minds["hero"].combat_lessons.get(enemy_kind, ())
                facts["combat_lessons"] = sorted(lessons)
                facts["exit_available"] = "flee" in options
                facts["preferred_tactic"] = hero_preferred_action(facts, options, lessons)
            else:
                mind = self.minds[actor_id]
                facts["temperament"] = enemy_temperament(actor.kind, mind)
                facts["previous_losses"] = sum(episode.outcome == "defeat"
                                               for episode in mind.recollections(("hero",), related_only=True))
                facts["preferred_tactic"] = enemy_preferred_action(facts, options)
            if tactic := facts["preferred_tactic"]:
                risk = f"{risk}:{tactic}"
            context = Context(str(fight.encounter_id), enemy_kind, opponent, risk,
                              threats=(enemy_kind,),
                              equipment_version=self._equipment_version(actor_id))
            observation = self._observation(actor_id, "combat", "survive", facts, options,
                                            (self.location, enemy_kind))
            policy = self.policies[actor_id]
            selected = policy.select(observation, context, self.decide)
            if selected is None:
                continue
            choice, source, row_id = selected.decision, selected.source, None
            if actor_id == "hero":
                scores = combat_prior(observation, choice)
                probes = self._combat_probe_options(fight, enemy, facts, options, legal, finishing, blocked_weapon)
                if probes:
                    observation = replace(observation, actions=tuple(dict.fromkeys((*options, *probes))))
                choice, learning_source, row_id = self._learning_choose(
                    observation, choice, scores, explore=probes, episode_id=episode_id, policy_kind="combat")
                source = learning_source or source
            self._record_choice(actor_id, "combat", choice, source)
            if world.submit(actor_id, world.combat_token(actor_id), choice.action_id, now):
                if row_id is not None:
                    self._combat_learning[actor_id] = PendingCombatDecision(row_id, round_token, choice.action_id,
                                                                          source == "exploration")
                selections = self.combat_selections.setdefault(actor_id, [])
                if choice != selected.decision:
                    policy.interrupt()
                elif selected.source != "plan" and not any(s.key == selected.key for s in selections):
                    selections.append(selected)
            elif row_id is not None:
                self._learning_discard(row_id)

    def _combat_probe_options(self, fight, enemy, facts, options, legal, finishing, blocked_weapon):
        hero = self.world.hero
        if enemy.kind == "training" and fight.reward_level_cap == 0:
            return tuple(action for action in ("defend", "potion", "strike", "magic", "distract")
                         if action in legal and (action != "potion" or hero.potions > 1))
        if (len(options) < 2 or finishing or fight.group_required or self.party or blocked_weapon
                or self.world.night_ticks_left or self.retreating or self.local_goal
                or any(quest and quest.status == "accepted" and quest.template == self.location
                       for quest in (self.quest, self.side_quest, self.tavern_quest))
                or enemy.kind in ELITE_SKILLS):
            return ()
        # The training dummy cannot inflict damage. In a real hunt leave a margin for
        # two extra enemy turns, including a failed escape, and keep a spare potion.
        if enemy.kind == "training":
            return tuple(action for action in ("defend", "potion")
                         if action in options and (action != "potion" or hero.potions > 1))
        pastime = self.pastime or {}
        if (self.location not in SURFACE_COMBAT or self.location in UNDERGROUND
                or pastime.get("target") != self.location or pastime.get("action") not in HUNT_LOCATIONS
                or any(pastime.get(reason) for reason in ("hire_fund", "recovery_fund", "dungeon_prep"))
                or hero.hp * 4 < hero.max_hp * 3
                or hero.hp <= self._retreat_hp() + self._fight_cost(enemy) + 2 * facts["incoming_damage"]
                or any(item and self.durability[slot] <= 4 for slot, item in self.equipment.items())
                or not any(memory.outcome == "victory" and self.location in memory.tags
                           for memory in self.minds["hero"].recollections((self.location,), related_only=True))):
            return ()
        return tuple(action for action in ("defend", "potion", "flee")
                     if action in legal and (action == "flee" or action in options)
                     and (action != "potion" or hero.potions > 1))

    def _settle_combat_round(self, fight, events):
        round_event = next((event for event in events if event.kind == "round_resolved"), None)
        if round_event is None or not self._combat_learning:
            return
        details = round_event.details
        token = (details["encounter_id"], details["round_id"], fight.revision)
        defeated = any(event.kind == "defeat" for event in events)
        actions = {**details["choices"], **details["assistance"]}
        attackers = sum(action in COMBAT_ATTACKS for actor_id, action in actions.items() if actor_id != fight.enemy_id)
        damage = details["damage"].get(fight.enemy_id, 0) / max(1, attackers)
        support = {"assist_heal": ("party_healing", "ally_healing"),
                   "assist_guard": ("party_guard", "ally_damage_prevented")}
        for actor_id, pending in self._combat_learning.items():
            action = actions.get(actor_id)
            if pending.token != token or pending.action != action:
                self._learning_discard(pending.row_id)
                continue
            actor = self.world.hero if actor_id == "hero" else self.solo_worlds[actor_id].world.hero
            extra = {"damage_dealt": damage if action in COMBAT_ATTACKS else 0,
                     "escaped": actor_id in details["escaped"]}
            if action in support:
                field, outcome = support[action]
                if amount := details.get(field):
                    extra[outcome] = amount / sum(assist == action for assist in details["assistance"].values())
            self._learning_settle(pending.row_id, defeat=defeated or actor.hp <= 0,
                                  extra=extra)
            if pending.practice:
                self.world.record("combat_practice", actor_id, encounter_id=token[0], round_id=token[1], action=action)
        self._combat_learning.clear()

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

    def _remember_combat_outcome(self, event, outcome, tags, *, important):
        regard = {"victory": 6, "defeat": -3, "escaped": -1}.get(outcome, 0)
        encounter = f"encounter:{self.world.encounters}"
        hero = self.world.hero
        difficult = outcome == "victory" and hero.hp * 3 <= hero.max_hp
        tags = (*tags, encounter)
        visitor = self._social_actor_id()
        event_id = f"group:{self._shared_event_id(event)}" if self.party else event.seq
        self.minds["hero"].remember(event_id, outcome, (*self.party, *tags),
                                    important=important or difficult,
                                    relations=dict.fromkeys(self.party, regard))
        for member in self.party:
            mind = self._mind(member)
            teammates = tuple(peer for peer in self.party if peer != member)
            shared = (visitor, *tags, *teammates)
            rescue = any(memory.outcome in ("covered_hero", "treated_hero")
                         for memory in mind.recollections((encounter,), related_only=True))
            own_health = self.solo_worlds[member].world.hero if member in self.solo_worlds else None
            hard_won = outcome == "victory" and (
                difficult or (own_health and own_health.hp * 3 <= own_health.max_hp))
            if hard_won:
                shared += ("hard_won",)
            change = regard
            if mind.outlook.priority == "preparation" and hard_won:
                change = 1
            elif mind.outlook.priority == "solidarity" and rescue:
                change += 3
            mind.remember(event_id, outcome, shared,
                          important=important or tags[1] in ELITE_SKILLS or hard_won,
                          relations={visitor: change, **dict.fromkeys(teammates, regard // 2)})

    def _remember_group_help(self, event, enemy_id, tags):
        if event.details["escaped"]:
            return
        encounter = event.details.get("encounter_id", self.world.encounters)
        damage = event.details.get("damage", {})
        enemy_attacked = event.details.get("choices", {}).get(enemy_id) in ATTACKS
        quake = event.details.get("elite_skill") == "quake"
        for member, action in event.details.get("assistance", {}).items():
            if action == "assist_guard" and (enemy_attacked or quake):
                outcome = "covered_hero"
            elif action == "assist_heal" and event.details.get("party_healing"):
                outcome = "treated_hero"
            elif member in event.details.get("companion_damage", {}):
                outcome = "took_hit_for_party"
            else:
                continue
            visitor = self._social_actor_id()
            memory_id = f"{outcome}:{visitor}:{encounter}:{member}"
            witness = (*tags, f"encounter:{encounter}")
            regard = 2 if "hero" in damage or outcome == "treated_hero" else 0
            self._remember_exchange(visitor, member, memory_id, outcome, witness, change=regard, partner_change=0)
            for peer in self.party:
                if peer != member and peer in event.details["assistance"]:
                    self._mind(peer).remember(memory_id, outcome, (member, visitor, *witness),
                                              relations={member: 1} if regard else None)

    def _apply_combat_event(self, event, enemy_id):
        world = self.world
        kind = enemy_id.split("-", 1)[0]
        tags = (self.location, kind)
        if event.kind == "round_resolved":
            choices = event.details["choices"]
            if self.shared_world and not self.solo_adventurer:
                self.shared_world.apply_round(self, event)
            if kind != "training":
                learners = {"hero": world.hero, **{member: self.solo_worlds[member].world.hero
                                                    for member in event.details.get("assistance", {})
                                                    if member in self.solo_worlds}}
                damage = {**event.details["damage"], **event.details.get("companion_damage", {})}
                for actor_id, learner in learners.items():
                    for lesson in observed_lessons(event.details, enemy_id, learner.max_hp, damage.get(actor_id, 0)):
                        learned = self._mind(actor_id).combat_lessons.setdefault(kind, set())
                        if lesson not in learned:
                            learned.add(lesson)
                            world.record("combat_lesson", actor_id, enemy=kind, lesson=lesson)
            self._remember_group_help(event, enemy_id, tags)
            shot = None
            assists = {}
            if not event.details["escaped"]:
                if choices["hero"] == "attack":
                    shot = self._fire_ammunition()
                for member, action in event.details.get("assistance", {}).items():
                    if action not in ("assist_shoot", "assist_hunt"):
                        continue
                    solo = self.solo_worlds[member]
                    if assist_shot := solo._fire_ammunition():
                        assists[member] = assist_shot
                        solo._wear_gear("attack", {}, fired=assist_shot["weapon"])
                        solo._after_shot(assist_shot, journal=world, actor=member)
            event.details.update(shot=shot, assist_shots=assists)
            self._wear_gear(choices["hero"], event.details["damage"], fired=shot["weapon"] if shot else None)
            if shot:
                self._after_shot(shot)
            for member, damage in event.details.get("companion_damage", {}).items():
                if member not in ADVENTURERS:
                    continue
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
                self.practiced_abilities.add(self.practice_ability)
                self.practice_ability = None
            if choices["hero"] == "potion":
                remove(self.backpack, "potion")
                world.record("potion_used", "hero", hp=world.hero.hp)
                self.minds["hero"].remember(event.seq, "ability", tags, direction="medicine", success=True)
            if choices["hero"] == "first_aid":
                healed = event.details.get("first_aid", 0)
                self._learn_skill(event, "first_aid", tags, success=bool(healed))
                if healed:
                    world.record("first_aid", "hero", healed=healed)
            if choices["hero"] in DIRECTIONS:
                success = bool(event.details["damage"].get(enemy_id)) or choices["hero"] == "distract"
                self._learn_skill(event, choices["hero"], tags, success=success)
            if kind != "training":
                self._learn_assistance(event, enemy_id, tags)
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
                self._remember_combat_outcome(event, hero_outcome, tags, important=kind == "boss")
                if self.shared_world and not self.solo_adventurer:
                    self.shared_world.outcome(self, event, hero_outcome)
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
                if ("hero" in escaped and world.night_ticks_left
                        and self.location in ENCOUNTERS and self.location != "field"):
                    self._flee_surface(self.location, ARRIVALS[self.location], self.location)
        elif event.kind == "victory":
            if kind == "training" and event.details.get("rewards_suppressed"):
                self.world.location = "town"
                return
            if self.location in SURFACE_COMBAT:
                self.hunts_since_cellar = min(self.hunts_since_cellar + 1, SURFACE_HUNTS_BEFORE_CELLAR)
                self.hunts_since_delve = min(self.hunts_since_delve + 1, SURFACE_HUNTS_BEFORE_DELVE)
            enemy_stats = self._enemy_visual_stats(self.location, kind)
            self._release_surface(defeated=True)
            self._remember_combat_outcome(event, "victory", tags, important=kind == "boss")
            if kind != "training":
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
            if self.shared_world and not self.solo_adventurer:
                self.shared_world.outcome(self, event, "victory")
            if not tamed:
                self.corpses[enemy_id] = {"location": self.location, "kind": kind,
                                          "expires_tick": event.tick + CORPSE_TICKS,
                                          **enemy_stats}
                if self.location in UNDERGROUND:
                    slot = -1 if kind == "mimic" else self.room_kills.get(self.location, 1) - 1
                    self.corpses[enemy_id]["slot"] = slot
                elif tracked:
                    level, hp, damage = self._patrol_stats(kind)
                    self.corpses[enemy_id].update(position=hunt[2], level=level, hp=hp, attack=damage)
                elif self.ambush and self.ambush["site"] == self.location and "to" in self.ambush:
                    self.corpses[enemy_id]["position"] = self.ambush["to"]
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
                if self.pastime and self.pastime.get("dungeon_prep") and not world.hero.potions and "potion" not in supplies:
                    supplies = ("potion", *supplies)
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
            self._remember_combat_outcome(event, "defeat", tags, important=True)
            if self.shared_world and not self.solo_adventurer:
                self.shared_world.outcome(self, event, "defeat")
            if kind != "training":
                self.minds[enemy_id].remember(event.seq, "victory", ("hero",), important=kind == "boss")
            self.location = event.details["destination"]
            self._finish_trip(interrupted=True)

    def _own_pet(self):
        if self.solo_adventurer and self._surface_actor in ADVENTURERS:
            stock = self._surface_host.adventurer_stock[self._surface_actor]
            return stock.get("pet"), stock.get("pet_rank", 0)
        hero = self.world.hero
        return hero.pet, hero.pet_rank

    def _remember_animal(self, mind, event_id, outcome, kind):
        mind.preferences.setdefault("animals", animal_affinity(mind))
        mind.remember(event_id, outcome, (kind, self.location), direction="animals", success=True,
                      important=outcome == "animal_tamed")

    def _tame_enemy(self, kind):
        if kind not in PET_SKILLS:
            return False
        hero = self.world.hero
        if self.location in HUNTING_GROUNDS or self.location in {"forest", "creek", "quarry"}:
            mind = self.minds["hero"]
            if not hero.specialization and animal_affinity(mind) >= HUNTER_AFFINITY - 4:
                event_id = f"animal-observed:{self.world.encounters}:{kind}"
                self._remember_animal(mind, event_id, "animal_observed", kind)
        for actor_id in ("hero", *self.party):
            member = self._surface_actor if actor_id == "hero" and self.solo_adventurer else actor_id
            subject = self if actor_id == "hero" else self.solo_worlds.get(actor_id)
            specialization = subject.world.hero.specialization if subject else self._adventurer_class(member)
            mind = self._mind(actor_id)
            affinity = animal_affinity(mind)
            stock = self._surface_host.adventurer_stock.get(member)
            owned = stock.get("pet") if stock is not None else hero.pet
            if owned or not (specialization == "class_hunter" or
                             specialization == "class_trickster" and affinity >= HUNTER_AFFINITY - 2):
                continue
            if subject and subject.world.hero.hp <= 0:
                continue
            choice = self._select(actor_id, "animal_encounter", "choose_whether_to_tame",
                                  {"animal": kind, "animal_affinity": affinity},
                                  ("tame_animal", "leave_animal"), (kind, self.location))
            if choice and choice.action_id == "tame_animal":
                if stock is None:
                    hero.pet = kind
                else:
                    stock["pet"] = kind
                adventurer = ADVENTURERS.get(member)
                hunter = adventurer.name if adventurer else ("Героиня" if self.hero_gender == "female" else "Герой")
                event = self.world.record("animal_tamed", actor_id, hunter=hunter,
                                          gender=adventurer.gender if adventurer else self.hero_gender, animal=kind)
                self._remember_animal(mind, f"tame:{self._shared_event_id(event)}", event.kind, kind)
                return True
        return False

    def _learn_skill(self, event, action, tags, *, success, actor_id="hero"):
        mind = self._mind(actor_id)
        event_id = f"skill:{self._shared_event_id(event)}:{action}"
        if event_id in mind._seen:
            return
        mind.remember(event_id, "ability", tags, direction=PREFERRED_SKILLS[action], success=success)
        if success:
            actor = self.world.hero if actor_id == "hero" else self.solo_worlds[actor_id].world.hero
            experience = actor.skill_experience.get(action, 0)
            actor.skill_experience[action] = min(MASTERY_THRESHOLDS[-1], experience + 1)

    def _learn_assistance(self, event, enemy_id, tags):
        for member, action in event.details.get("assistance", {}).items():
            if member not in self.solo_worlds:
                continue
            profile = CLASSES[self.solo_worlds[member].world.hero.specialization]
            if action == "assist_heal" and event.details.get("party_healing"):
                self._learn_skill(event, "first_aid", tags, success=True, actor_id=member)
            elif ((action == "assist_spell" and profile.ability == "magic") or
                  (action == "assist_attack" and profile.ability == "strike")):
                self._learn_skill(event, profile.ability, tags,
                                  success=bool(event.details["damage"].get(enemy_id)),
                                  actor_id=member)
            elif action == "assist_hunt" and (pet := self.adventurer_stock[member].get("pet")):
                self._remember_animal(self._mind(member), f"pet-assist:{self.world.encounters}", "hunted_with_pet", pet)

    def _dungeon_plan(self):
        if self.location in CELLAR_ROOMS:
            return self._cellar_plan()
        if self.location in FORTRESS_ROOMS or "fortress_gate" in self.occupancies:
            return fortress_plan(self.seed, self.layout_id)
        return dungeon_plan(self.seed, self.layout_id)

    def _cellar_plan(self):
        visit = self.cellar_visit_id + int(self.location not in CELLAR_ROOMS)
        return cellar_plan(self.seed, visit)

    def _cellar_enemy_level(self):
        return self.cellar_level if self.location in CELLAR_ROOMS and self.cellar_level else self.world.hero.level

    def _travel_snapshot(self, travel):
        trip = asdict(travel) if travel else None
        if trip:
            leg = {travel.origin, travel.destination}
            trip["portal"] = leg in PORTALS
            if trip["portal"]:
                trip["portal_direction"] = ("exit" if travel.destination not in UNDERGROUND else
                                            "stairs" if leg <= UNDERGROUND else "enter")
            approach = trip.pop("approach")
            trip["path"] = () if trip["portal"] else approach or self._travel_path(travel.origin, travel.destination)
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

    def _move(self, destination, *, compare_routes=False):
        if self.solo_adventurer and destination == "tavern_upper":
            return
        if self.journey and (self.retreating or destination != self.journey.goal and destination not in (
                leg.destination for leg in self.journey.legs)):
            # Смена плана вне маршрута отменяет незавершённую поездку.
            self.journey = None
        origin = self.location
        plan = fortress_plan(self.seed, self.layout_id) if destination in FORTRESS_ROOMS else self._dungeon_plan()
        routes = (*unlocked_surface_edges(self.local_quests), FORTRESS_PORTALS[0])
        hop = next_hop(origin, destination, plan, routes)
        if hop == origin:
            return
        player_route = self.possession.route_pending()
        compare_routes = destination != "old_cellar" and (player_route or compare_routes and self._learning_ready())
        if (origin in SURFACE_PLACES and destination in SURFACE_PLACES and (hop != destination or compare_routes)
                and self._start_surface_journey(destination, compare_routes=compare_routes,
                                                fallback_direct=hop == destination and not player_route)):
            return
        leg = {origin, hop}
        if ((origin == "dungeon_entry" and leg == PORTAL and not self._archive_level_eligible())
                or (origin == "fortress_gate" and hop == "fortress_entry" and not self._fortress_can_enter())
                or (origin in ("fortress_watch", "fortress_foundry") and leg in PORTALS
                    and self.fortress_progress < FORTRESS_ROOMS[origin])):
            self.world.record("route_blocked", "hero", destination=hop)
            return
        if (origin, hop) in (("dungeon_entry", "dungeon_landing"), ("fortress_gate", "fortress_entry")) and (
                self._redirect_unready_delve(fortress=hop == "fortress_entry")):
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
        departure = self._departure_details(destination)
        self.travel = Travel(origin, hop, self.world.tick, self.world.tick + duration,
                             purpose=departure.get("purpose", ""))
        self.world.record("travel_started", "hero", origin=origin, destination=hop, **departure)
        if self._walking_underground():
            self._explore_dungeon()

    def _travel_towards(self, destination, *, via=()):
        """Идти к конечной цели по спланированному проходимому маршруту.

        Транзитные места проходятся без визитов; остановки via посещаются с причиной."""
        journey = self.journey
        if (journey and journey.goal == destination and journey.legs
                and journey.legs[0].origin == self.location):
            return self._start_journey_leg()
        if not self._start_surface_journey(destination, via=via, compare_routes=True):
            self._move(destination)
            return self.travel is not None
        return True

    def _start_surface_journey(self, destination, *, via=(), compare_routes=False, fallback_direct=False):
        options = {
            "via": via, "extra_edges": unlocked_surface_edges(self.local_quests),
            "risk_posts": tuple(post for site, post in ENCOUNTERS.items() if site != "field"),
            "tracking_speed": FORTRESS_TRACKING_SPEED if self._key_hunt() else None,
        }
        self.journey = shortcut = plan_journey(self.location, destination, **options)
        if (self.journey and compare_routes and (self._learning_ready() or self.possession.route_pending())
                and self._behavior_now is not None
                and not self.retreating and not self.world.night_ticks_left):
            road = plan_journey(self.location, destination, keep_roads=True, **options)
            if (road and road.ticks - self.journey.ticks >= 6 and self.journey.exposed - road.exposed >= .10):
                choice = self._choose_surface_route(self.journey, road)
                if choice is None:
                    self.journey = None
                    return True
                self.journey = choice
        if fallback_direct and self.journey is shortcut:
            self.journey = None
            return False
        return self.journey is not None and self._start_journey_leg()

    def _choose_surface_route(self, shortcut, road):
        suggested = self.possession.choose_route(shortcut, road)
        if suggested is not None:
            return suggested
        hero = self.world.hero
        routes = {"explore": shortcut, "familiar_route": road}
        estimates = {
            action: {"destination": PLACES[route.goal].label, "ticks": route.ticks,
                     "exposed_percent": round(100 * route.exposed), "stops": {
                         PLACES[stop].label: route.reasons.get(stop, "") for stop in route.stops}}
            for action, route in routes.items()
        }
        local = "familiar_route" if hero.hp * 4 < hero.max_hp * 3 else "explore"
        if not self._learning_ready():
            return routes[local]
        probe = (("familiar_route",) if local == "explore" and not self.party and not self.local_goal
                 and road.exposed < shortcut.exposed else ())
        choice = self._decide_behavior("hero", "surface_route", "choose_surface_route",
                                       {"routes": estimates, "hp": hero.hp, "max_hp": hero.max_hp,
                                        "origin": PLACES[self.location].label},
                                       tuple(routes), (self.location, shortcut.goal), local_actions=(local,),
                                       scope=shortcut.goal, record_prior=False, explore=probe)
        return routes[choice.action_id] if choice else None

    def _departure_details(self, destination):
        if self.retreating:
            return {"purpose": "Возвращается в укрытие"}
        if self.local_goal and destination == self._local_destination():
            key = self.local_goal
            status = self.local_quests.get(key)
            phase = {"accepted": "Выполняет поручение", "objective_complete": "Сдаёт поручение"}
            return {"quest_id": self._local_quest_id(key),
                    "purpose": f"{phase.get(status, 'Идёт за поручением')} «{SURFACE_QUESTS[key].title}»"}
        if self.quest and self.quest.status == "accepted" and destination == self.quest.template:
            return {"quest_id": self.quest.quest_id, "purpose": "Выполняет поручение"}
        if destination == "smithy":
            return {"purpose": "Идёт к кузнецу за снаряжением или ремонтом"}
        if destination == "hospital":
            return {"purpose": "Идёт за лечением"}
        if self.pastime and self.pastime.get("target") == destination and self.pastime["action"] in HUNT_ACTIONS:
            return {"purpose": "Идёт на охоту"}
        return {}

    def _start_journey_leg(self):
        journey = self.journey
        if journey is None or not journey.legs or journey.legs[0].origin != self.location:
            self.journey = None
            return False
        leg = journey.legs[0]
        world = self.world
        duration = ceil(leg.ticks * (100 + world.effect_modifier("travel_time")) / 100)
        tick = world.tick
        # Проход мимо места не порождает визит: подход к двери только у остановок и цели.
        approach = with_visits(leg.origin, leg.destination, leg.path)
        departure = self._departure_details(journey.goal)
        if reason := journey.reasons.get(leg.destination):
            departure["purpose"] = reason
        self.travel = Travel(leg.origin, leg.destination, tick, tick + duration, approach, journey=True,
                             purpose=departure.get("purpose", ""))
        world.record("travel_started", "hero", origin=leg.origin, destination=leg.destination,
                     goal=journey.goal, journey=True, **departure)
        if (PLACES[leg.origin].zone in SAFE_ZONES and PLACES[leg.destination].zone not in SAFE_ZONES):
            world.location = "training"
            world.record("trip_started", "hero", trip=world.hero.trips + 1)
        rest = journey.legs[1:]
        self.journey = replace(journey, legs=rest) if rest else None
        return True

    def _arrive(self):
        trip = self.travel
        self.travel = None
        self.location = trip.destination
        if self._outleveled(self.location):
            self.loot.pop(self.location, None)
        if trip.origin == "tavern" and self.location != "tavern_upper":
            self.room_ready = False
        self.world.record("arrived", "hero", origin=trip.origin, destination=self.location,
                          start_tick=trip.start_tick, **({"approach": trip.approach} if trip.approach else {}))
        if self.journey:
            if trip.destination == self.journey.goal:
                self.journey = None
            elif trip.destination in self.journey.stops:
                self.world.record("journey_stop", "hero", location=trip.destination,
                                  goal=self.journey.goal, reason=self.journey.reasons.get(trip.destination, ""))
        if self.route_selection:
            self.policies["hero"].complete(self.route_selection, success=True)
            self.route_selection = None
        was_safe = PLACES[trip.origin].zone in SAFE_ZONES
        is_safe = PLACES[self.location].zone in SAFE_ZONES
        if was_safe and not is_safe:
            if not trip.journey:
                # Выход из безопасной зоны в пути путешествия учтён при старте участка.
                self.world.location = "training"
                self.world.record("trip_started", "hero", trip=self.world.hero.trips + 1)
        elif is_safe and (not was_safe or trip.reason == "night_escape"):
            self.world.return_to_town()
            self._finish_trip()
        self._discover_local_evidence()
        if self.location in UNDERGROUND:
            if trip.origin == "old_cellar":
                self.hunts_since_cellar = 0
                self.cellar_visit_id += 1
                self.cellar_level = self.world.hero.level
                self.known_rooms.clear()
                self.known_corridors.clear()
            if self.location not in CELLAR_ROOMS and not self.delve_level:
                self.hunts_since_delve = 0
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
            highest = max(rolls.values())
            leaders = [member for member, roll in rolls.items() if roll == highest]
            winner = leaders[0] if len(leaders) == 1 else rng.choice(leaders)
            if winner == "hero":
                self.loot.setdefault(self.location, []).append(drop)
            else:
                stock = self.adventurer_stock[winner]
                if item == "potion":
                    stock["potions"] += 1
                else:
                    qualities = stock.setdefault("loot", {}).setdefault(item, {})
                    qualities[rarity] = qualities.get(rarity, 0) + 1
            self.world.record("loot_roll", winner, item=item, rarity=rarity, rolls=rolls)

    def _finish_trip(self, *, interrupted=False):
        abandon_local_goal = interrupted or self.retreating
        if abandon_local_goal:
            self.journey = None
        if self.delve_level:
            self.world.record("delve_finished", "hero", delve_id=self.delve_id)
        self.occupancies.clear()
        self.ambush = None
        self.room_kills.clear()
        self.delve_level = 0
        self.cellar_level = 0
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

    def _local_quest_id(self, key):
        return f"{key}:{self.commission_cursor}" if key in REPEATABLE_QUESTS else key

    def _local_quest_source(self, key):
        source = SURFACE_QUESTS[key].source
        return self.local_quest_sources.get(key, "encounter" if source == "discovery" else source)

    def _matches_quest_level(self, level):
        return abs(self.world.hero.level - level) <= QUEST_LEVEL_WINDOW

    def _local_quest_level(self, key):
        return self.local_quest_levels.get(key, SURFACE_QUESTS[key].level)

    @staticmethod
    def _local_quest_rewards(key, level):
        quest = SURFACE_QUESTS[key]
        boost = max(0, level - max(ARCHIVE_MAX_LEVEL, quest.level)) if key in REPEATABLE_QUESTS else 0
        return quest.xp + 3 * boost, quest.gold + boost

    def _next_local_evidence(self, key):
        evidence = self.local_evidence.get(key, ())
        return next((item for item in SURFACE_QUESTS[key].evidence if item.place not in evidence), None)

    def _record_local_clue(self, key, *, discovered=False, level=None):
        self.local_quests[key] = "available"
        self.local_evidence.pop(key, None)
        quest = SURFACE_QUESTS[key]
        self.local_quest_levels[key] = quest.level if level is None else level
        source = "encounter" if quest.source == "discovery" and not discovered else quest.source
        self.local_quest_sources[key] = source
        self.world.record("local_quest_clue", quest.giver if key in REPEATABLE_QUESTS else "hero",
                          target=key, quest_id=self._local_quest_id(key), source=source,
                          level=self._local_quest_level(key))

    def _discover_local_evidence(self):
        if not self.completed_quests:
            return
        for key, quest in LOCAL_QUESTS.items():
            if (quest.source != "discovery" or self.location != quest.destination
                    or self.world.hero.level < quest.level
                    or not self._matches_quest_level(quest.level)
                    or self.local_quests.get(key) not in (None, "available")):
                continue
            if key not in self.local_quests:
                self._record_local_clue(key, discovered=True)
            self.local_quest_sources[key] = "discovery"
            self._check_local_evidence(key)
            if not (self.local_goal or self.pastime or self.retreating or self._fortress_level_eligible()):
                self.local_goal = key

    def _check_local_evidence(self, key):
        world = self.world
        if step := self._next_local_evidence(key):
            if self.location != step.place:
                return
            self.local_evidence.setdefault(key, []).append(step.place)
            event = world.record("local_quest_evidence", "hero", target=key, quest_id=self._local_quest_id(key),
                                 location=step.place, finding=step.finding)
            self.minds["hero"].remember(event.seq, "found_local_evidence", (key, step.place), important=True)
            if key == "salt_manifest" and step.place == "sea_pier":
                world.record("dock_manifest", "dockworker", location=step.place)
            if self._next_local_evidence(key):
                return
        self.local_quests[key] = "objective_complete"
        event = world.record("local_quest_objective", "hero", target=key, quest_id=self._local_quest_id(key))
        self.minds["hero"].remember(event.seq, "completed_local_objective", ("outdoors", key), important=True)

    def _local_destination(self, key=None):
        if key is None and self.local_detour:
            return self.local_detour
        key = key or self.local_goal
        quest = SURFACE_QUESTS[key]
        if hunt := self._key_hunt(key):
            return hunt[0]
        if self.local_quests[key] != "accepted":
            return quest.office
        step = self._next_local_evidence(key)
        return step.place if step else quest.destination

    def _remember_commission(self, key):
        giver = REPEATABLE_QUESTS[key].giver
        self.commission_history = [item for item in self.commission_history if REPEATABLE_QUESTS[item].giver != giver]
        self.commission_history.append(key)

    def _post_local_commission(self):
        level = self.world.hero.level
        outstanding = next((key for key in REPEATABLE_QUESTS
                            if self.local_quests.get(key) in ("available", "accepted", "objective_complete")), None)
        if outstanding and (self.local_quests[outstanding] != "available"
                            or self._matches_quest_level(self._local_quest_level(outstanding))):
            return True
        by_giver = {}
        for key, quest in REPEATABLE_QUESTS.items():
            if (quest.level > level or (key in CIVIC_QUESTS and
                    (quest.level > ARCHIVE_MAX_LEVEL) != (level > ARCHIVE_MAX_LEVEL))):
                continue
            if self._surface_host._npc_at_office(quest.giver, quest.office):
                by_giver.setdefault(quest.giver, []).append(key)
        if outstanding:
            giver = REPEATABLE_QUESTS[outstanding].giver
            if outstanding in by_giver.get(giver, ()):
                self._record_local_clue(outstanding, level=level)
                return True
        if not by_giver:
            return True
        previous_by_giver = {REPEATABLE_QUESTS[key].giver: key for key in self.commission_history}
        # Give each available NPC a turn before returning to the most recent giver.
        order = [giver for giver in by_giver if giver not in previous_by_giver]
        order.extend(giver for giver in previous_by_giver if giver in by_giver)
        giver = order[0]
        keys = by_giver[giver]
        previous = previous_by_giver.get(giver)
        if previous in keys and len(keys) > 1:
            offset = keys.index(previous)
            keys = keys[offset + 1:] + keys[:offset]
        else:
            offset = (self.seed + self.commission_cursor) % len(keys)
            keys = keys[offset:] + keys[:offset]
        target = keys[0]
        if outstanding:
            del self.local_quests[outstanding]
            self.local_quest_levels.pop(outstanding, None)
        self._record_local_clue(target, level=level)
        return True

    def _local_work(self, now, *, safe_only=False):
        world, hero = self.world, self.world.hero
        safe = PLACES[self.location].zone in SAFE_ZONES
        if (self.local_quests.get(self.local_goal) == "available"
                and not self._matches_quest_level(self._local_quest_level(self.local_goal))):
            self.local_goal = self.local_detour = None
        if not self.local_goal:
            key_hunt = not safe_only and self._fortress_level_eligible() and self._fortress_parts() < len(FORTRESS_QUESTS)
            commission_cooldown = False
            if not safe or (not key_hunt and (not self.completed_quests
                                             or self.occupancies.get("town_trial") == "pending")):
                return False
            if key_hunt:
                for key in FORTRESS_QUESTS:
                    if key not in self.local_quests:
                        self._record_local_clue(key, level=hero.level)
                    elif self.local_quests[key] == "available" and not self._matches_quest_level(self._local_quest_level(key)):
                        self.local_quest_levels[key] = hero.level
            else:
                if not safe_only and self._fortress_pending():
                    return False
                for key, quest in (LOCAL_QUESTS | COAST_QUESTS).items():
                    if key not in self.local_quests and self._matches_quest_level(quest.level):
                        self._record_local_clue(key)
                if hero.trips < self.next_local_trip:
                    commission_cooldown = bool(not self.local_deferrals and self.quest_history
                                               and self.quest_history[-1].template in REPEATABLE_QUESTS)
                    if not safe_only and not commission_cooldown:
                        return False
                if (not safe_only and self.quest and self.quest.status == "accepted"
                        and self.quest.template in DUNGEON and self._major_delve_due()):
                    commission_cooldown = True
                if not commission_cooldown and not self._post_local_commission():
                    return True
            candidates = {}
            pool = FORTRESS_QUESTS if key_hunt else LOCAL_QUESTS | COAST_QUESTS | REPEATABLE_QUESTS
            for key, quest in pool.items():
                status = self.local_quests.get(key)
                level = self._local_quest_level(key)
                if status in (None, "rewarded") or (status == "available"
                        and (hero.level < quest.level or not self._matches_quest_level(level))):
                    continue
                if key in REPEATABLE_QUESTS and status == "available" and commission_cooldown:
                    continue
                if (key in NPC_COMMISSIONS and status in ("available", "objective_complete")
                        and not self._surface_host._npc_at_office(quest.giver, quest.office)):
                    continue
                if safe_only:
                    if quest.hunt_route:
                        continue
                else:
                    if quest.combat_detour and hero.hp * 4 < hero.max_hp * 3:
                        continue
                    if hero.hp * 2 < hero.max_hp and PLACES[quest.destination].zone not in SAFE_ZONES:
                        continue
                destination = self._local_destination(key)
                xp, gold = self._local_quest_rewards(key, level)
                candidates[key] = {"destination": PLACES[destination].label, "objective": quest.objective,
                                   "level": level, "gold": gold, "xp": xp, "status": status,
                                   "source": self._local_quest_source(key), "giver": quest.giver,
                                   "distance": round(dist(POSITIONS[self.location], POSITIONS[destination])),
                                   "combat_detour": bool(quest.combat_detour or quest.hunt_route),
                                   "new_lead": key not in REPEATABLE_QUESTS}
            if not candidates:
                return False
            # A detour can wait for a fresher hero, but a viable outing cannot be deferred forever.
            can_defer = (not safe_only and not key_hunt and self.local_deferrals < 2
                         and all(self.local_quests[key] == "available" for key in candidates))
            actions = (*candidates, "pursue_quest") if can_defer else tuple(candidates)
            choice = self._decide_behavior("hero", "outing", "choose_next_destination", {
                "hp": hero.hp, "max_hp": hero.max_hp, "location": PLACES[self.location].label,
                "local_goals": candidates,
            }, actions, ("outdoors", *candidates, *(item["giver"] for item in candidates.values())))
            if choice is None:
                return True
            if choice.action_id == "pursue_quest":
                self.local_deferrals += 1
                self.next_local_trip = hero.trips + 1
                return False
            self.local_deferrals = 0
            self.local_goal = choice.action_id
            world.record("local_goal_chosen", "hero", target=self.local_goal,
                         quest_id=self._local_quest_id(self.local_goal), destination=self._local_destination())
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
            if not self._travel_towards(destination):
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
        if (key in NPC_COMMISSIONS and status in ("available", "objective_complete")
                and not self._surface_host._npc_at_office(quest.giver, quest.office)):
            self.local_goal = None
            if not safe:
                self._move("square")
                return True
            return False
        quest_id = self._local_quest_id(key)
        if status == "available":
            self.local_quests[key] = "accepted"
            event = world.record("local_quest_accepted", quest.giver, target=key, quest_id=quest_id,
                                 source=self._local_quest_source(key), level=self._local_quest_level(key),
                                 recipient=self._surface_actor)
            self._mind(quest.giver).remember(self._shared_event_id(event), "gave_local_quest",
                                            (self._surface_actor, key), important=True)
            if (quest.combat_detour and hero.hp * 4 >= hero.max_hp * 3 and hero.potions
                    and self._room_remaining(quest.combat_detour)):
                choice = self._select("hero", "quarry_path", "recover_shift_log",
                                      {"hp": hero.hp, "max_hp": hero.max_hp}, ("attack", "bypass"),
                                      (quest.combat_detour,))
                if choice and choice.action_id == "attack":
                    self.local_detour = quest.combat_detour
        elif status == "accepted":
            self._check_local_evidence(key)
        else:
            self._reward_local_quest(key)
        return True

    def _reward_local_quest(self, key):
        world, hero = self.world, self.world.hero
        quest = SURFACE_QUESTS[key]
        quest_id = self._local_quest_id(key)
        self.local_quests[key] = "rewarded"
        level = self._local_quest_level(key)
        self.quest_history = [*self.quest_history[-4:], Quest(quest_id, key, "rewarded", level)]
        companions = ()
        if quest.hunt_route:
            companions = next((event.details.get("companions", ()) for event in reversed(world.events)
                               if event.kind == "fortress_patrol_cleared" and event.details["target"] == key), ())
        xp, gold = self._local_quest_rewards(key, level)
        reward = self._party_reward(xp, gold, companions)
        supplies = key == "quarry_log" and not hero.potions and add(self.backpack, "potion")
        if supplies:
            hero.potions += 1
        event = world.record("local_quest_reward", quest.giver, target=key, quest_id=quest_id,
                             supplies=bool(supplies), **reward)
        self._mind(quest.giver).remember(self._shared_event_id(event), "rewarded_local_quest",
                                        (self._surface_actor, key), important=True)
        if key in REPEATABLE_QUESTS:
            self.commission_cursor += 1
            self._remember_commission(key)
        elif key in FORTRESS_QUESTS and self._fortress_parts() == len(FORTRESS_QUESTS):
            world.record("fortress_key_assembled", "hero", destination="fortress_gate")
            world.apply_status(FORTRESS_KEY_EFFECT, FORTRESS_KEY_EFFECT, "hero")
        if self.local_goal == key:
            self.local_goal = None
        self.retreating = PLACES[self.location].zone not in SAFE_ZONES
        # Returning from an outdoor turn-in closes the current outing.
        self.next_local_trip = hero.trips + 2 + (self.retreating and key in REPEATABLE_QUESTS)

    def _consider_pastime(self):
        world, hero = self.world, self.world.hero
        if (self.pastime or PLACES[self.location].zone not in SAFE_ZONES or self.retreating
                or hero.trips < self.next_pastime_trip or not self.completed_quests
                or hero.hp * 4 < hero.max_hp * 3 or self.auction or len(self.backpack) >= SLOTS - 2
                or any(quest and quest.status == "objective_complete"
                                               for quest in (self.quest, self.side_quest))):
            return False
        last = self.pastime_history[-1] if self.pastime_history else None
        reserved = self._reserved_hunting_sites()
        actions = [action for action in PASTIME_LOCATIONS if action != last
                   and (action != "tavern_drink" or hero.gold >= TAVERN_DRINK_COST + 2)
                   and (HUNT_LOCATIONS.get(action) != "old_cellar" or self.hunts_since_cellar >= SURFACE_HUNTS_BEFORE_CELLAR)
                   and (action not in HUNT_LOCATIONS or self._available_hunt(HUNT_LOCATIONS[action], reserved))]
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
        if target == "old_cellar" and action in HUNT_ACTIONS:
            if self.location in CELLAR_ROOMS:
                self._outside(now)
            else:
                self._move(CELLAR_ROOMS[0])
            return True
        if self.location != target:
            if action in HUNT_ACTIONS or action == "practice_ability":
                moving = self._travel_towards(target)
            else:
                self._move(target)
                moving = self.travel is not None
            if not moving:
                self.pastime = None
            return True
        if action in HUNT_ACTIONS or action == "practice_ability":
            self._outside(now)
            return True
        if action == "pray":
            self._pray(devotional=True)
            self.pastime = None
            return True
        if until:
            if world.tick < until:
                return True
            if "social_contact" in activity:
                self._finish_social_contact(activity, "completed")
            else:
                self._learning_finish("pastime")
            self.pastime = None
            return False
        if action == "tavern_drink":
            if hero.gold < TAVERN_DRINK_COST:
                self.pastime = None
                return False
            hero.gold -= TAVERN_DRINK_COST
            event = world.record(action, "hero", cost=TAVERN_DRINK_COST)
        elif action == "tavern_chat":
            event = world.record(action, "hero", location="tavern")
        else:
            event = self._start_guild_chat(activity)
            if event is None:
                self.pastime = None
                return False
        activity["started"] = world.tick
        if activity.get("night"):
            leisure = self._night_leisure()
            leisure["last"] = action
            if action == "tavern_drink":
                leisure["drank"] = True
            duration = NIGHT_TABLE_TICKS + (self.seed + world.tick) % 41 - 20
            activity["until"] = world.tick + min(duration, world.night_ticks_left)
        else:
            activity["until"] = world.tick + TABLE_SCENE_TICKS
        self.minds["hero"].remember(event.seq, action, ("town", target))
        return True

    def _spend_guild_wait(self, now, destination):
        if self.pastime and self.pastime["action"] == "guild_chat" and self._run_pastime(now):
            return
        if any(partner == self._surface_actor for _, partner in self._guild_conversations()):
            return
        if self.location != destination:
            self._move(destination)
            return
        stock = self._surface_host.adventurer_stock[self._surface_actor]
        if (destination == "guild_board" and self._surface_tick() + TABLE_SCENE_TICKS <= stock["next_outing_tick"]
                and (self.world.tick + self.seed) % TABLE_SCENE_TICKS == 0):
            self.pastime = {"action": "guild_chat", "target": destination, "until": 0}
            self._run_pastime(now)

    def _start_guild_chat(self, activity):
        visitor = self._social_actor_id()
        host = self._surface_host
        speakers = {host, *host.solo_worlds.values()}
        if shared := getattr(self, "shared_world", None):
            speakers.update(session.campaign for session in shared.players.values())
        busy = {
            actor for speaker in speakers if speaker.pastime and (contact := speaker.pastime.get("social_contact"))
            for actor in (speaker._social_actor_id(), contact["partner"])
        }
        if visitor in busy:
            return None
        recent = set()
        tick = self._surface_tick()
        for speaker in speakers:
            if (last := speaker.night_leisure.get("recent_contact")) and last[1] > tick:
                pair = {speaker._social_actor_id(), last[0]}
                recent.update(pair - {visitor} if visitor in pair else ())
        partners = {f"talk_{member.removeprefix('party_')}": member for member in GUILD_TABLEMATES
                    if member not in busy and member not in recent
                    and member not in host.party and self._speaker_nearby(member)}
        if not partners and "guild_server" not in busy | recent and self._speaker_nearby("guild_server"):
            partners["talk_host"] = "guild_server"
        if not partners:
            return None
        observation = self._observation("hero", "social_partner", "find_tablemate",
                                        {"interlocutors": partners}, tuple(partners), tuple(partners.values()))
        scores = {action: observation.relationships.get(partner, 50) + .01 * (len(partners) - index)
                  for index, (action, partner) in enumerate(partners.items())}
        prior = max(decision_options(observation), key=lambda option: scores[option.action_id])
        choice, source, receipt = self._learning_choose(observation, prior, scores,
                                                        explore=tuple(partners), policy_kind="social")
        partner = partners[choice.action_id]
        if source:
            self._record_choice("hero", observation.situation, choice, source)

        reply_receipt = None
        refused = False
        if partner in ADVENTURERS:
            response = self._observation(partner, "social_reply", "answer_tablemate",
                                         {"interlocutor": visitor, "visitor": visitor},
                                         ("accept_chat", "decline_chat"), (visitor, self.location))
            regard = response.relationships.get(visitor, 50)
            acceptance = 40 + regard / 2 + response.outlook.sociability / 5
            scores = {"accept_chat": acceptance, "decline_chat": 57}
            prior = max(decision_options(response), key=lambda option: scores[option.action_id])
            reply, source, reply_receipt = self._learning_choose(response, prior, scores, policy_kind="social")
            refused = reply.action_id == "decline_chat"
            if source:
                self._record_choice(partner, response.situation, reply, source)

        activity["speaker_id"] = partner
        name = ADVENTURERS[partner].name if partner in ADVENTURERS else NPCS[partner][0].split(" · ")[0]
        event = self.world.record("guild_chat_declined" if refused else "guild_chat", "hero", speaker_id=partner,
                                  partner=name, interaction={"with": partner, "status": "ongoing"})
        activity["social_contact"] = {
            "partner": partner, "sequence": event.seq, "started": self.world.tick,
            "receipts": [value for value in (receipt, reply_receipt) if value is not None],
        }
        if refused:
            self._finish_social_contact(activity, "declined")
            return None
        return event

    def _finish_social_contact(self, activity, status):
        contact = activity.pop("social_contact")
        partner = contact["partner"]
        visitor = self._social_actor_id()
        if status == "completed" and not self._speaker_nearby(partner):
            status = "interrupted"
        event_index = contact["sequence"] - self.world.event_offset - 1
        event = self.world.events[event_index] if 0 <= event_index < len(self.world.events) else None
        completed = status == "completed"
        changes = [0, 0]
        if status != "interrupted":
            perspectives = ((self._mind(visitor), partner), (self._mind(partner), visitor))
            before = [mind.relationships.get(other, 50) for mind, other in perspectives]
            event_id = f"conversation:{visitor}:{contact['sequence']}"
            self._remember_exchange(visitor, partner, event_id, "guild_chat" if completed else "chat_declined",
                                    (self.location,), change=1 if completed else -1,
                                    partner_change=1 if completed else 0, important=completed)
            changes = [mind.relationships.get(other, 50) - score
                       for (mind, other), score in zip(perspectives, before, strict=True)]
            if completed and activity.get("night"):
                self._night_leisure()["recent_contact"] = (partner, self._surface_tick() + TABLE_SCENE_TICKS)
        if event:
            event.details["interaction"]["status"] = status
        outcome = {"seconds": max(0, self.world.tick - contact["started"]) * TICK_SECONDS}
        for receipt, change in zip(contact["receipts"], changes):
            extra = {"social": 1. if completed else -.25, "relationship_delta": change}
            self._learning_settle(receipt, outcome=outcome, extra=extra)
        self._learning_finish("pastime", extra={"social": 1. if completed else -.25, "relationship_delta": changes[0]})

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
        self.possession.stop("prayer")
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
                              hunter=ADVENTURERS[member].name, gender=ADVENTURERS[member].gender, skill=PET_SKILLS[pet],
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
        if self._own_pet_training_cost() is not None:
            return "guild_kennel"
        if (self._next_lesson() or sum(hero.aptitudes.values()) < hero.level
                or self._class_options() or self._respec_plan()):
            return "guild_training"
        if self.guild_rank + 1 < len(RANKS) and self.completed_quests >= RANKS[self.guild_rank + 1][0]:
            return "guild_office"
        if self._guild_turn_ins() or (hero.level <= ARCHIVE_MAX_LEVEL and
                                      (not self.quest or self.quest.status != "accepted")):
            return "guild_reception"
        return None

    def _own_pet_training_cost(self):
        hero = self.world.hero
        if (self.solo_adventurer or hero.pet not in PET_SKILLS or hero.pet_rank >= len(PET_COSTS)
                or hero.pet_training_trip == hero.trips):
            return None
        cost = PET_COSTS[hero.pet_rank]
        return cost if hero.gold >= cost + self.world.balance.tavern_rest_cost else None

    def _train_own_pet(self):
        cost = self._own_pet_training_cost()
        if cost is None:
            return
        hero = self.world.hero
        hero.gold -= cost
        hero.pet_rank += 1
        hero.pet_training_trip = hero.trips
        event = self.world.record("pet_trained", "hero", owner="hero", kind_of_pet=hero.pet, payer="hero",
                                  hunter="Героиня" if self.hero_gender == "female" else "Герой",
                                  gender=self.hero_gender, rank=hero.pet_rank,
                                  skill=PET_SKILLS[hero.pet], cost=cost)
        self._remember_animal(self.minds["hero"], f"pet-training:{event.seq}", "trained_pet", hero.pet)

    def _class_options(self):
        return self.world.class_options(animals=animal_affinity(self.minds["hero"]))

    def _eligible_classes(self, aptitudes):
        return class_candidates(aptitudes, animals=animal_affinity(self.minds["hero"]))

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
        return self.world.hero.hp <= self._retreat_hp()

    def _retreat_hp(self):
        return self.world.hero.max_hp * self.world.balance.min_expedition_hp_percent // 100

    def _fight_cost(self, enemy):
        world, hero = self.world, self.world.hero
        attack = world.attack_damage(hero, enemy, "attack")
        role = CLASSES.get(hero.specialization)
        if role and role.ability in ATTACKS:
            # Count the extra damage of the class ability once per fight.
            attack_bonus = max(0, world.attack_damage(hero, enemy, role.ability) - attack)
        else:
            attack_bonus = 0
        rounds = max(1, ceil((enemy.hp - attack_bonus) / attack))
        incoming = world.fatigue_damage_taken(world.hero_damage_taken(world.attack_damage(enemy, hero, "attack")))
        frailty = world.sign_modifier(world.sign_effects, "frailty")
        return rounds * incoming + min(2, rounds) * max(0, frailty)

    def _delve_readiness(self, *, fortress=False):
        hero = self.world.hero
        level = self._expedition_level(fortress=fortress)
        if fortress:
            rooms = ("fortress_barracks",)
        else:
            rooms = ("archive", "antechamber")
            if self.quest and self.quest.status == "accepted" and self.quest.template in PACKS:
                rooms += (self.quest.template,)
        cost = max(self._estimate_pack_cost(room, level) for room in rooms)
        reserve = self._retreat_hp()
        threshold = FORTRESS_DEPARTURE_HP_PERCENT if fortress else DUNGEON_DEPARTURE_HP_PERCENT
        reasons = []
        if hero.hp * 100 < hero.max_hp * threshold or hero.hp <= reserve + cost:
            reasons.append("health")
        usable_gear = (self._usable_weapon() and self.equipment["outfit"]
                       and min(self.durability["main_hand"], self.durability["outfit"]) > 4)
        if not usable_gear or hero.max_hp <= reserve + cost:
            reasons.append("equipment")
        if not hero.potions or not count(self.backpack, "potion"):
            reasons.append("potion")
        return reasons

    def _estimate_pack_cost(self, room, level):
        cost = 0
        for index in range(min(2, self._pack_size(room, level=level))):
            kind = self._pack_member(room, index)
            hp, damage = self._underground_stats(room, kind, level)
            cost += self._fight_cost(Actor("estimate", kind, hp, hp, damage, level=level))
        return cost

    def _surface_fight_cost(self, target, kind):
        if target == "old_cellar":
            return sum(self._surface_fight_cost(room, DANGERS[room]) for room in self._cellar_plan().rooms
                       if room in CELLAR_COMBAT and self._room_remaining(room))
        if target in CELLAR_COMBAT:
            level = self._cellar_enemy_level()
            hp, damage = self._underground_stats(target, kind, level)
        else:
            level, hp, damage = self._surface_stats(target)
        return self._fight_cost(Actor("estimate", kind, hp, hp, damage, level=level))

    def _redirect_unready_delve(self, *, fortress=False):
        if not (reasons := self._delve_readiness(fortress=fortress)):
            return False
        if self.route_selection:
            self.policies["hero"].complete(self.route_selection, success=False)
            self.route_selection = None
        self._prepare_delve(reasons)
        return True

    def _prepare_delve(self, reasons):
        safe = PLACES[self.location].zone in SAFE_ZONES
        if "health" in reasons and (not safe or not count(self.backpack, "junk")) and self._start_supply_hunt(reasons):
            return
        if (safe and not self._too_wounded_for_expedition()
                and self.quest and self.quest.status == "accepted" and self.quest.template in DUNGEON
                and self._local_work(self._behavior_now, safe_only=True)):
            return
        if safe and "potion" in reasons and self._can_buy_tavern_potion() and self._trade():
            return
        if safe and "equipment" in reasons and self._smith():
            return
        if self._start_supply_hunt(reasons):
            return
        if safe:
            self._rest()
        else:
            self.retreating = True
            self._move("square")

    def _start_supply_hunt(self, reasons, *, reason="dungeon_prep"):
        world, hero = self.world, self.world.hero
        reserved = self._reserved_hunting_sites()
        candidates = []
        for target in SURFACE_COMBAT:
            if target in reserved or not self._room_remaining(target):
                continue
            cost = self._surface_fight_cost(target, self._enemy_kind(target))
            if hero.hp > self._retreat_hp() + cost + 2:
                tier_priority = -SURFACE_COMBAT[target][0] if "equipment" in reasons and "health" not in reasons else 0
                candidates.append((tier_priority, cost, dist(POSITIONS[self.location], POSITIONS[target]), target))
        if not candidates:
            return False
        # Скан ограничен окном истории: после обрезки журнала последние охоты гарантированно в окне.
        recent_hunts = list(islice((event.details["target"] for event in reversed(world.events)
                                    if event.kind in ("hunt_started", "hire_hunt_started")),
                                   SURFACE_HUNTS_BEFORE_CELLAR))
        prefer_cellar = len(recent_hunts) == SURFACE_HUNTS_BEFORE_CELLAR and "old_cellar" not in recent_hunts
        _, _, _, target = min(candidates, key=lambda entry: ((entry[3] == "old_cellar") != prefer_cellar, entry))
        self.pastime = {"action": "hunt_supplies", "target": target, "until": 0, "dungeon_prep": True}
        world.record("hunt_started", "hero", target=target, reason=reason, needs=reasons)
        self._move(target, compare_routes=True)
        return True

    def _reserved_hunting_sites(self):
        host = self._surface_host
        return {other.pastime["target"] for other in (host, *host.solo_worlds.values())
                if other is not self and not other.retreating and other.pastime
                and other.pastime["action"] in HUNT_ACTIONS}

    def _available_hunt(self, target, reserved):
        return (target not in reserved and self._room_remaining(target)
                and self.world.hero.hp > self._retreat_hp() + self._surface_fight_cost(target, self._enemy_kind(target)))

    def _fortress_needs_recovery(self):
        hero = self.world.hero
        return hero.hp * 100 < hero.max_hp * FORTRESS_DEPARTURE_HP_PERCENT

    def _needs_town_treatment(self):
        hero = self.world.hero
        threshold = 75 if self.solo_adventurer or self.world.night_ticks_left else 60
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
        if self._major_delve_due() and self._can_check_party():
            self._move("guild_board")
            return
        if self.location not in ("square", "market"):
            if self.location == "tavern":
                self._choose_route("market", "square", f"trip-{hero.trips}")
            else:
                self._move("square")
            return
        self._depart()

    def _major_delve_due(self):
        return self.hunts_since_delve >= SURFACE_HUNTS_BEFORE_DELVE

    def _start_free_hunt(self):
        reserved = self._reserved_hunting_sites()
        cellar_action = "hunt_old_cellar"
        if (self.hunts_since_cellar >= SURFACE_HUNTS_BEFORE_CELLAR
                and self._available_hunt("old_cellar", reserved)):
            action = cellar_action
        else:
            actions = [action for action, site in HUNT_LOCATIONS.items()
                       if action != cellar_action and self._available_hunt(site, reserved)]
            if not actions:
                return False
            cycle = self.seed + self.world.hero.trips
            action = actions[cycle % len(actions)]
        target = HUNT_LOCATIONS[action]
        self.pastime = {"action": action, "target": target, "until": 0}
        self.world.record("hunt_started", "hero", target=target, reason="free_hunt")
        self._move(target, compare_routes=True)
        return True

    def _depart(self):
        if self.quest and self.quest.status == "accepted":
            if self.quest.template == "field":
                self._move("field")
                return
            if self.quest.template == "forest":
                self._move("crossroads")
                return
        fortress = self._fortress_pending()
        archives = self._archive_level_eligible()
        if (fortress or archives) and self._redirect_unready_delve(fortress=fortress):
            return
        if (fortress or archives) and self._major_delve_due():
            if not self.party and self._requires_party() and self._check_party():
                return
            self._move("fortress_entry" if fortress else "crossroads")
        elif not self._start_free_hunt():
            self._rest()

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
        elif target == "guild_kennel":
            self._train_own_pet()
        elif target == "guild_training":
            if sum(hero.aptitudes.values()) < hero.level:
                hero.aptitudes = allocate_aptitudes(self.minds["hero"], hero.level, hero.aptitudes)
                world.record("aptitudes_allocated", "hero", aptitudes=hero.aptitudes)
            elif options := self._class_options():
                choice = self._select("hero", "class_choice", "specialize", hero.aptitudes, options)
                if choice and world.select_class(choice.action_id, animals=animal_affinity(self.minds["hero"])):
                    self._stow_incompatible_gear()
                    if hero.specialization:
                        self._queue_practice()
            elif plan := self._respec_plan():
                options = self._eligible_classes(plan)
                if hero.specialization == "class_trickster" and "class_hunter" in options:
                    options = tuple(action for action in options if action != hero.specialization)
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
            if self._guild_trade() or (self._major_delve_due() and self._check_party()):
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
        options = self._eligible_classes(plan)
        if hero.specialization not in options or (
                hero.specialization == "class_trickster" and "class_hunter" in options):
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
        candidates = self._eligible_classes(plan)
        return plan if preference in candidates and hero.specialization not in candidates else None

    def _reset_class(self, aptitudes, specialization):
        world = self.world
        hero = world.hero
        if (self.location != "guild_training" or self.travel or world.paused or world.combat
                or self.rest_until or world.recovery_end_tick or not hero.specialization
                or specialization == hero.specialization or specialization not in self._eligible_classes(aptitudes)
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
        self.practice_ability = None if ability in self.practiced_abilities else ability

    def _practice_new_ability(self):
        if (not self.practice_ability or self.party or self.pastime
                or self.quest and self.quest.status != "rewarded"
                or self.practice_ability == "first_aid" and not self.world.first_aid_health()):
            return False
        self.pastime = {"action": "practice_ability", "target": "field", "until": 0}
        return self._run_pastime(self._behavior_now)

    def _group_candidates(self):
        if self.solo_adventurer or self.world.night_ticks_left:
            return ()
        candidates = tuple(ADVENTURERS)
        rotation = (self.seed + self.world.hero.trips) % len(candidates)
        count = len(candidates) if self._requires_party() else (
            (self.seed + self.world.hero.trips) % (len(candidates) + 1))
        idle = tuple(member for member in candidates[rotation:] + candidates[:rotation]
                     if not self.adventurer_stock[member].get("outing")
                     and not self.adventurer_stock[member].get("return_to_board")
                     and self.adventurer_stock[member].get("hire_declined_until", 0) <= self._surface_tick()
                     and not (self.shared_world and self.shared_world.hired_by(member)))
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
        reserved = self._reserved_hunting_sites()
        actions = [action for action, site in HUNT_LOCATIONS.items()
                   if self._available_hunt(site, reserved)
                   and (hero.hp * 4 >= hero.max_hp * 3 and hero.level > 3 or SURFACE_COMBAT[site][0] <= 3)]
        if not actions:
            return
        action = actions[(self.seed + hero.trips) % len(actions)]
        target = HUNT_LOCATIONS[action]
        self.pastime = {"action": action, "target": target, "until": 0, "hire_fund": True}
        self.world.record("hire_hunt_started", "hero", target=target, gold=hero.gold, hire_price=self._hire_fee())
        self._move(target, compare_routes=True)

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
            if (member in self.party or stock.get("outing") or f"traded:{member}" in self.occupancies
                    or self.location == "guild_board" and not self._speaker_nearby(member)):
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
        interlocutors = {action: offer[0] for action, offer in offers.items()}
        choice = self._decide_behavior("hero", "guild_trade", "prepare_trip", {
            "gold": hero.gold, "interlocutors": interlocutors,
            "offers": {action: {"partner": member, "items": [stack.item for stack in items] or ["potion"],
                                "price": price} for action, (member, items, price) in offers.items()},
        }, (*actions, "keep_gold"), tuple(interlocutors.values()), local_actions=actions)
        if not choice:
            return True
        action = choice.action_id
        if action == "keep_gold":
            self.occupancies["guild_trade_skipped"] = "checked"
            return False
        member, items, price = offers[action]
        stock = self.adventurer_stock[member]
        visitor = self._social_actor_id()
        accepted = self._decide_behavior(member, "guild_trade", "prepare_trip", {
            "price": price, "gold": stock["gold"], "potions": stock["potions"],
            "interlocutor": visitor, "visitor": visitor,
            "hero_offer": action, "items": [stack.item for stack in items] or ["potion"],
        }, ("accept_trade", "decline_trade"), (visitor, "guild_board"))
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
        candidates = [member for member in candidates if self._speaker_nearby(member)]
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
        relationships = self.minds["hero"].relationships
        roles = {member: CLASSES[self._adventurer_class(member)].role for member in candidates}
        choice = self._decide_behavior("hero", "form_party", "prepare_trip", {
            "candidates": len(candidates), "roles": list(roles.values()), "party_members": tuple(candidates),
            "applicants": [{"id": member, "role": role} for member, role in roles.items()],
            "boss_contract": fortress or target == "boss_room", "target": target,
            "group_required": required, "gold": self.world.hero.gold,
            "companions_per_action": {"form_party": 2, "recruit_one": 1, "go_solo": 0},
            "cost_per_action": {"form_party": 2 * fee, "recruit_one": fee, "go_solo": 0},
        }, actions, ("guild_board", target, *candidates), local_actions=local, scope=scope)
        if choice is None:
            return True
        if choice.action_id == "go_solo":
            self.occupancies["party_checked"] = "checked"
            return False
        profile = CLASSES.get(self.world.hero.specialization)
        hero_role = profile.role if profile else "damage"
        candidates = sorted(candidates, key=lambda member: relationships.get(member, 50), reverse=True)
        preferred = tuple(role for role in ("healer", "tank", "damage") if role != hero_role)
        limit = 1 if choice.action_id == "recruit_one" else 2
        ranked = []
        if required:
            # First fill complementary roles, then consider the remaining applicants.
            ranked = [member for role in preferred
                       if (member := next((candidate for candidate in candidates
                                           if roles[candidate] == role), None))]
            ranked.extend(member for member in candidates if member not in ranked)
        else:
            ranked = sorted(candidates, key=lambda member: roles[member] == hero_role)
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
            stock["hire_declined_until"] = self._surface_tick() + ceil(35 / TICK_SECONDS)
            stock["next_outing_tick"] = self._surface_tick()
            self.world.record("hire_declined", member, fee=fee, target=target)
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
            solo = self.solo_worlds[member]
            if solo.pastime and "social_contact" in solo.pastime:
                solo._finish_social_contact(solo.pastime, "interrupted")
            solo.pastime = None
            solo.world.hero.gold = stock["gold"]
            if ammo := solo._ammunition_to_buy():
                solo._buy_ammunition(ammo, journal=self.world, actor=member)
                stock["gold"] = solo.world.hero.gold
                solo._equip_spare()
        self.party = members
        event = self.world.record("party_formed", "hero", members=[ADVENTURERS[member].name for member in self.party],
                                  speaker_id=members[0], fee=fee, cost=cost, target=target)
        for member in members:
            self._mind(member).remember(f"hire:{event.seq}", "joined_party", ("hero", target, "guild_board"))
        self.minds["hero"].remember(f"hire:{event.seq}", "hired_party", (*members, target, "guild_board"))
        return True

    def _hire_reply(self, member, fee, target, limit, scope):
        solo = independent_campaign(self, member, ADVENTURERS[member])
        actor = solo.world.hero
        stock = self.adventurer_stock[member]
        visitor = self._social_actor_id()
        facts = {"role": CLASSES[actor.specialization].role, "target": target, "hire_fee": fee,
                 "interlocutor": visitor, "visitor": visitor, "party_members": tuple(self.party),
                 "hero_level": self.world.hero.level, "level": stock["level"], "gold": stock["gold"],
                 "hp": actor.hp, "max_hp": actor.max_hp, "party_size": limit + 1,
                 "hero_hp": self.world.hero.hp, "hero_max_hp": self.world.hero.max_hp,
                 "hero_supplies": self.world.hero.potions, "own_supplies": stock["potions"],
                 "has_own_plan": bool(solo.local_goal or (solo.quest and solo.quest.status == "accepted"))}
        observation = solo._observation("hero", "join_party", "decide_whether_to_join", facts,
                                        ("join_party", "decline_party"), ("guild_board", visitor, target))
        observation = replace(observation, actor_id=member)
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

    def _contract_level(self, target):
        return max(QUESTS[target].level, self.world.hero.level) if target in DUNGEON else QUESTS[target].level

    def _guild_quest(self):
        world = self.world
        if ready := self._guild_turn_ins():
            self._turn_in_guild(ready)
            return
        if self.quest and self.quest.status == "accepted":
            return
        if self.tavern_quest:
            self.quest, self.tavern_quest = self.tavern_quest, None
        elif (not self.quest or self.quest.status != "available"
              or not self._quest_eligible(self.quest.template, self.quest.level or QUESTS[self.quest.template].level)):
            available = [room for room in QUEST_ROTATION if self._quest_eligible(room)]
            if not available:
                return
            available = [room for room in available if f"deferred:{room}" not in self.occupancies] or available
            offset = self.guild_rotation % len(available)
            target = available[offset]
            self.guild_rotation += 1
            self.quest_cursor += 1
            self.quest = Quest(self.quest_cursor, target, "available", self._contract_level(target))
            world.record("quest_available", "guild_registrar", quest_id=self.quest.quest_id, target=target,
                         level=self.quest.level, recipient=self._surface_actor)
        else:
            target = self.quest.template
            if (target in ("boss_room", "records_vault") and self.side_quest is None
                    and self._quest_eligible("reliquary") and "deferred:reliquary" not in self.occupancies):
                self.side_quest = Quest("dungeon_seal", "reliquary", "available", self._contract_level("reliquary"))
                world.record("quest_available", "guild_registrar", quest_id=self.side_quest.quest_id,
                             target=self.side_quest.template, level=self.side_quest.level, recipient=self._surface_actor)
                return
            if self.side_quest and self.side_quest.status == "available":
                self._accept_quest(self.side_quest)
                return
            self._accept_quest(self.quest)

    def _turn_in_guild(self, quests):
        rewards = [self._reward_quest(quest) for quest in quests]
        if len(rewards) > 1:
            for event in rewards[:-1]:
                event.details["silent_turn_in"] = True
            rewards[-1].details["turn_in_batch"] = [quest.template for quest in quests]

    def _accept_quest(self, quest):
        target = quest.template
        definition = QUESTS[target]
        level = quest.level or definition.level
        if not self._quest_eligible(target, level):
            if quest is self.side_quest:
                self.side_quest = None
            return
        local = ("accept_quest",)
        alternative = quest is self.side_quest or any(
            room != target and self._quest_eligible(room) and f"deferred:{room}" not in self.occupancies
            for room in QUEST_ROTATION)
        actions = (*local, "defer_quest") if alternative else local
        choice = self._decide_behavior("hero", "quest", "prepare_trip", {
            "title": definition.title, "objective": definition.objective, "level": level,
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
                              location="guild_reception", level=level)

    def _quest_eligible(self, target, quest_level=None):
        definition = QUESTS[target]
        level = self.world.hero.level
        if self.solo_adventurer and definition.rarity != "common":
            return False
        if self.guild_rank < definition.rank:
            return False
        if not self._matches_quest_level(self._contract_level(target) if quest_level is None else quest_level):
            return False
        if target in DUNGEON:
            return self._archive_level_eligible() and level >= definition.level
        if target == "field":
            return level <= 2
        if target == "forest":
            return level < ARCHIVE_MIN_LEVEL
        return True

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
        self._mind("guild_registrar").remember(self._shared_event_id(event), "rewarded_quest",
                                              (self._surface_actor, "guild_reception"))
        return event

    def _party_reward(self, xp, gold, companions):
        reward = self.world.distribute_rewards(xp, gold, companions)
        self._credit_companions(reward)
        return reward

    def _credit_companions(self, reward):
        for member, share in reward.get("shares", {}).items():
            if self.shared_world and member not in ADVENTURERS:
                self.shared_world.credit(member, share)
                continue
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
        unfamiliar = tuple(action for action, direction in PREFERRED_SKILLS.items() if direction not in mind.preferences)
        choice = self._select("hero", "training", "practice", {}, unfamiliar + ("familiar_route",), ("town",))
        if not choice:
            return
        if choice.action_id in PREFERRED_SKILLS:
            event = world.record("trial", "hero", action=choice.action_id, location=self.location, success=True)
            mind.remember(event.seq, "trial", ("town",), direction=PREFERRED_SKILLS[choice.action_id], success=True)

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
                offset = hero.trips % len(targets)
                target = targets[offset]
                level = self._contract_level(target)
                if self._learning_ready():
                    definition = QUESTS[target]
                    choice = self._decide_behavior("hero", "tavern_quest", "prepare_trip", {
                        "title": definition.title, "objective": definition.objective, "level": level,
                        "hero_level": hero.level,
                    }, ("accept_quest", "defer_quest"), ("tavern", target), local_actions=("accept_quest",),
                        scope=self.quest_cursor + 1, record_prior=False)
                    if choice is None:
                        return True
                    if choice.action_id == "defer_quest":
                        self.occupancies["tavern_story"] = "heard"
                        return False
                self.occupancies["tavern_story"] = "heard"
                self.quest_cursor += 1
                contract = Quest(self.quest_cursor, target, "accepted", level)
                if self.quest and self.quest.status in ("accepted", "objective_complete"):
                    self.tavern_quest = contract
                else:
                    self.quest = contract
                world.record("quest_accepted", "hero", quest_id=contract.quest_id,
                             target=target, location="tavern", level=contract.level)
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
        night_left = world.night_ticks_left
        duration = int(world.balance.tavern_rest_seconds / TICK_SECONDS)
        if (not night_left and not self.solo_adventurer and hero.gold
                and self.location not in (RECOVERY_DESTINATION, "temple") and self._use_potion_when_wounded()):
            return True
        cost = world.balance.tavern_rest_cost
        tavern_available = (not self.solo_adventurer and night_left >= duration and hero.gold >= cost
                            and (hero.potions or hero.gold >= cost + BUY_PRICE["potion"]))
        physician_on_duty = self._surface_host._npc_at_office("physician", RECOVERY_DESTINATION)
        if (physician_on_duty and hero.gold >= HOSPITAL_TREATMENT_COST
                and (self.location == RECOVERY_DESTINATION or not tavern_available)):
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
        return self._book_tavern_room()

    def _book_tavern_room(self):
        world = self.world
        hero = world.hero
        duration = int(world.balance.tavern_rest_seconds / TICK_SECONDS)
        cost = world.balance.tavern_rest_cost
        if self.solo_adventurer or world.night_ticks_left < duration or hero.gold < cost:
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
        self._night_leisure()["booked"] = True
        if self.pastime and self.pastime["action"] == "tavern_sleep":
            self.pastime = None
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
        if not 0 < hero.hp * 5 <= hero.max_hp * 3 or not self.world.drink_potion(hero):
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
        self._mind("innkeeper").remember(self._shared_event_id(event), "trade", (self._surface_actor, "potion"))
        return True

    def _smith_stock(self):
        hero = self.world.hero
        rng = Random(f"smith-v1:{self.seed}:{hero.trips}:{hero.level}")
        families = {slot: tuple(family for family in FAMILIES_BY_SLOT[slot]
                                if gear_allowed(item_id(family, 1, 0), hero.specialization))
                    for slot in SMITH_ACTIONS.values()}
        return {action: random_equipment(rng, hero.level, slots=(slot,), minimum=max(1, hero.level - 1),
                                         families_by_slot=families)
                for action, slot in SMITH_ACTIONS.items() if families[slot]}

    def _smith_stock_snapshot(self):
        return [dict(item=item, price=shop_price(item), **describe_item(item))
                for item in self._smith_stock().values()]

    def _smith(self):
        night = bool(self.world.night_ticks_left)
        if night and not self._surface_host._npc_at_office("blacksmith", "smithy"):
            return False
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
        upgrades = {} if night else self._smith_stock()
        for action, item in upgrades.items():
            slot = GEAR[item]
            previous = self.equipment[slot]
            reserve = 0 if slot in REPLACEMENTS and previous is None else self.world.balance.tavern_rest_cost
            ammo = ammunition_for(item)
            ammunition_price = AMMUNITION[ammo].price if ammo and not self.ammunition[ammo] else 0
            if (hero.gold >= shop_price(item) + reserve + ammunition_price and self._is_upgrade(item)
                    and (previous is not None and can_add(self.backpack, previous)
                         or previous is None and slot == "accessory" and hero.level >= 2)):
                actions.append(action)
        upgrade_slots = {GEAR[upgrades[action]] for action in actions if action in upgrades}
        replacement_slot = None if night else next((slot for slot in self._missing_replacement_slots()
                                                     if slot not in upgrade_slots), None)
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
        return bool(self._missing_replacement_slots())

    def _missing_replacement_slots(self):
        return [slot for slot in REPLACEMENTS if self.equipment[slot] is None and self._slot_available(slot)]

    def _ammunition_entry(self, kind):
        product = AMMUNITION[kind]
        return {"item": kind, "name": product.name, "quantity": self.ammunition[kind],
                "pack_size": product.pack_size, "price": product.price}

    def _equipped_details(self):
        details = {slot: describe_item(item, self.equipment_rarity[slot], visual=True)
                   for slot, item in self.equipment.items() if item}
        if ammo := ammunition_for(self.equipment["main_hand"]):
            details["main_hand"].update(ammunition=self._ammunition_entry(ammo), usable=self.ammunition[ammo] > 0)
        return details

    def _has_ammunition(self, item):
        ammo = ammunition_for(item)
        return ammo is None or self.ammunition[ammo] > 0

    def _usable_weapon(self):
        item = self.equipment["main_hand"]
        return item if self._has_ammunition(item) else None

    def _ammunition_to_buy(self):
        equipped = self.equipment["main_hand"]
        if ammo := ammunition_for(equipped):
            if self.ammunition[ammo] <= AMMUNITION_RESTOCK_AT and self.world.hero.gold >= AMMUNITION[ammo].price:
                return ammo
        candidates = [stack for stack in self.backpack
                      if (ammo := ammunition_for(stack.item)) and self.ammunition[ammo] == 0
                      and self._is_upgrade(stack.item, stack.rarity, stack.durability)
                      and self.world.hero.gold >= AMMUNITION[ammo].price]
        if candidates:
            best = max(candidates, key=lambda stack: self._gear_rating(stack.item, stack.rarity, stack.durability))
            return ammunition_for(best.item)
        return None

    def _restock_ammunition(self):
        ammo = self._ammunition_to_buy()
        if ammo is None:
            return False
        if self.location != "market":
            self._move("market")
            return self.travel is not None
        self._buy_ammunition(ammo)
        self._equip_spare()
        return True

    def _buy_ammunition(self, ammo, *, journal=None, actor="hero"):
        product = AMMUNITION[ammo]
        if self.world.hero.gold < product.price:
            return False
        self.world.hero.gold -= product.price
        self.ammunition[ammo] += product.pack_size
        self._sync_equipment_bonuses()
        (journal or self.world).record("ammunition_bought", actor, item=ammo, price=product.price,
                                       quantity=product.pack_size)
        return True

    def _fire_ammunition(self):
        weapon = self._usable_weapon()
        ammo = ammunition_for(weapon)
        if ammo is None:
            return None
        self.ammunition[ammo] -= 1
        return {"weapon": weapon, "visual": CATALOG[weapon].visual(), "item": ammo}

    def _after_shot(self, shot, *, journal=None, actor="hero"):
        if self._stow_empty_weapon(journal=journal, actor=actor):
            (journal or self.world).record("ammunition_empty", actor, item=shot["item"])

    def _stow_empty_weapon(self, *, journal=None, actor="hero"):
        weapon = self.equipment["main_hand"]
        if self._has_ammunition(weapon):
            return False
        if not add(self.backpack, weapon, self.durability["main_hand"], self.equipment_rarity["main_hand"]):
            self._sync_equipment_bonuses()
            return True
        self.equipment["main_hand"] = None
        self.equipment_rarity.pop("main_hand")
        self.durability["main_hand"] = 0
        self._sync_equipment_bonuses()
        (journal or self.world).record("ammunition_stowed", actor, weapon=weapon, item=ammunition_for(weapon))
        return False

    def _slot_available(self, slot):
        return slot != "off_hand" or not occupies_both_hands(self._usable_weapon())

    def _gear_rating(self, item, rarity, durability):
        specialization = self.world.hero.specialization
        score, quality = equipment_rating(item, item_rarity(item, rarity), specialization)
        off_hand = self.equipment["off_hand"]
        if off_hand and occupies_both_hands(item):
            score -= equipment_rating(off_hand, self.equipment_rarity["off_hand"], specialization)[0]
        return score, quality, MAX_DURABILITY[GEAR[item]] if durability is None else durability

    def _is_upgrade(self, item, rarity=None, durability=None):
        if not self._slot_available(GEAR[item]) or not gear_allowed(item, self.world.hero.specialization) or durability == 0:
            return False
        slot = GEAR[item]
        equipped = self.equipment[slot]
        return equipped is None or not self._has_ammunition(equipped) or self._gear_rating(item, rarity, durability) > self._gear_rating(
            equipped, self.equipment_rarity[slot], self.durability[slot])

    def _stow_incompatible_gear(self):
        for slot, item in self.equipment.items():
            if item and not gear_allowed(item, self.world.hero.specialization):
                # A legacy save can have all eight pack slots occupied.
                self.backpack.append(Stack(item, durability=self.durability[slot], rarity=self.equipment_rarity[slot]))
                self.equipment[slot] = None
                self.equipment_rarity.pop(slot)
                self.durability[slot] = 0
        self._sync_equipment_bonuses()

    def _equip_upgrade(self, item, durability=None, rarity=None):
        slot = GEAR[item]
        if not self._slot_available(slot) or not gear_allowed(item, self.world.hero.specialization) or durability == 0:
            raise ValueError("equipment unavailable")
        previous = self.equipment[slot]
        if previous is not None:
            self.backpack.append(Stack(previous, durability=self.durability[slot], rarity=self.equipment_rarity[slot]))
        self.equipment[slot] = item
        self.durability[slot] = MAX_DURABILITY[slot] if durability is None else durability
        self.equipment_rarity[slot] = item_rarity(item, rarity)
        self._sync_equipment_bonuses()
        self.world.record("equipped", "hero", slot=slot, item=item, rarity=self.equipment_rarity[slot])

    def _sync_equipment_bonuses(self):
        hero = self.world.hero
        weapon = self._usable_weapon()
        hero.damage = WEAPON_DAMAGE.get(weapon, UNARMED_DAMAGE)
        hero.armor = OUTFIT_ARMOR.get(self.equipment["outfit"], 0)
        if self._slot_available("off_hand"):
            hero.armor += SHIELD_ARMOR.get(self.equipment["off_hand"], 0)
        bonuses = {}
        for slot, item in self.equipment.items():
            if item and (slot != "main_hand" or weapon) and self._slot_available(slot):
                for skill, bonus in item_bonuses(item, self.equipment_rarity[slot]).items():
                    bonuses[skill] = min(8, bonuses.get(skill, 0) + bonus)
        hero.skill_bonuses = bonuses

    def _set_durability(self, slot, value):
        item = self.equipment[slot]
        rarity = self.equipment_rarity.get(slot)
        if value == 0:
            self.equipment[slot] = None
            self.equipment_rarity.pop(slot, None)
        self.durability[slot] = value
        if value == 0 and item:
            self._sync_equipment_bonuses()
            self.world.record("gear_broken", "hero", item=item, rarity=rarity)

    def _equip_spare(self):
        best_by_slot = {}
        for stack in self.backpack:
            slot = GEAR.get(stack.item)
            if not slot or not self._has_ammunition(stack.item) or not self._is_upgrade(stack.item, stack.rarity, stack.durability):
                continue
            rating = self._gear_rating(stack.item, stack.rarity, stack.durability)
            if slot not in best_by_slot or rating > best_by_slot[slot][0]:
                best_by_slot[slot] = (rating, stack)
        equipped = False
        for slot, (_, stack) in best_by_slot.items():
            if not self._slot_available(slot):
                continue
            take_equipment(self.backpack, stack)
            self._equip_upgrade(stack.item, stack.durability, stack.rarity)
            equipped = True
        return equipped

    def _wear_gear(self, action, damage, *, fired=None):
        weapon = fired or self._usable_weapon()
        slots = []
        if weapon and (fired or (action in ATTACKS and any(actor != "hero" for actor in damage))):
            slots.append("main_hand")
        if "hero" in damage:
            if not occupies_both_hands(weapon):
                slots.append("off_hand")
            slots.append("outfit")
            if self.world.tick % 2 == 0:
                slots.append("accessory")
        for slot in slots:
            if self.equipment[slot] and self._slot_available(slot) and self.durability[slot] > 0:
                self._set_durability(slot, self.durability[slot] - 1)

    def _run_auction(self):
        world = self.world
        if world.night_ticks_left:
            return
        if self.auction is None:
            quantity = min(5 if len(self.backpack) >= SLOTS - 2 else 3, count(self.backpack, "junk"))
            if not quantity:
                return
            price = quantity * SELL_PRICE["junk"]
            duration = 8
            daylight_left = DAYLIGHT_TICKS - self._surface_host.world.tick % DAY_CYCLE_TICKS
            overnight = DAY_CYCLE_TICKS - DAYLIGHT_TICKS if daylight_left <= duration else 0
            self.auction = {"quantity": quantity, "price": price, "end_tick": world.tick + duration + overnight}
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

    def _group_in_archives(self):
        return bool(self.delve_level and self.party and self.location in DUNGEON)

    def _next_archive_room(self):
        neighbors = self._dungeon_plan().neighbors
        pending = deque([self.location])
        visited = {self.location}
        while pending:
            room = pending.popleft()
            if self._room_remaining(room):
                return room
            for neighbor in neighbors[room]:
                if neighbor in DUNGEON and neighbor not in visited:
                    visited.add(neighbor)
                    pending.append(neighbor)
        return None

    def _archive_fight_ready(self, kind, *, enemy=None):
        if not (self._able_party() and self._usable_weapon() and self.equipment["outfit"]):
            return False
        if enemy is None:
            level = self._enemy_level(kind)
            hp, damage = self._underground_stats(self.location, kind, level)
            enemy = Actor("estimate", kind, hp, hp, damage, level=level)
        return self.world.hero.hp > self._retreat_hp() + self._fight_cost(enemy)

    def _outside(self, now):
        world = self.world
        hero = world.hero
        grouped = self._group_in_archives()
        if (self._outleveled(self.location)
                or (self.location == "dungeon_entry" and not self._archive_level_eligible())
                or (self.location == "fortress_gate" and not self._fortress_can_enter())):
            self.retreating = True
            self._move("square")
            return
        must_retreat = self._too_wounded_for_expedition() or (grouped and not self._able_party())
        if not (grouped and (self.retreating or must_retreat)) and self._check_chest(now):
            return
        if self.retreating or must_retreat:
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
        cellar = self.location in CELLAR_ROOMS
        hunting = (self.pastime and self.pastime["target"] == ("old_cellar" if cellar else self.location)
                   and self.pastime["action"] in HUNT_ACTIONS)
        passing_field = self.location == "field" and self.quest and self.quest.status == "accepted" and self.quest.template != "field"
        exposed = self.location in ENCOUNTERS and self._nearby_enemy(ARRIVALS[self.location], radius=1.55) == self.location
        if (kind and self._room_remaining(self.location) and not passing_field
                and (cellar or self.location not in ("creek", "quarry") and self.location not in HUNTING_GROUNDS
                     or hunting or exposed)):
            if self.location in (*RARE_ROOMS, *FORTRESS_GUARD_ROOMS) and not self._able_party():
                world.record("group_required", "hero", location=self.location)
                self.retreating = True
                return
            if kind == "boss" and not grouped:
                choice = self._select("hero", "boss_encounter", "survive",
                                      {"hp": hero.hp, "max_hp": hero.max_hp, "companions": len(self.party)},
                                      ("attack", "return_town"))
                if not choice:
                    return
                if choice.action_id == "return_town":
                    self.retreating = True
                    return
            if hunting and self.pastime.get("dungeon_prep"):
                cost = self._surface_fight_cost(self.location, kind)
                if hero.hp <= self._retreat_hp() + cost + 2:
                    self.retreating = True
                    self._move("square")
                    return
            elif self._use_potion_when_wounded():
                return
            if grouped and not self._archive_fight_ready(kind):
                self.retreating = True
                return
            self._start_combat(kind, now)
            return
        if cellar:
            rooms = tuple(self._cellar_plan().rooms)
            index = rooms.index(self.location)
            if index + 1 < len(rooms):
                self._move(rooms[index + 1])
            else:
                self.retreating = True
                self._move("square")
            return
        if (hunting and self.pastime.get("dungeon_prep") and self.location not in self.occupancies
                and self._surface_claim(self.location) and self._start_supply_hunt(self._delve_readiness())):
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
        if self._fortress_pending() and not self.pastime and self.location not in UNDERGROUND:
            if self._major_delve_due():
                self._move("fortress_entry")
            elif not self._start_free_hunt():
                self.retreating = True
                self._move("square")
            return
        if hero.level > ARCHIVE_MAX_LEVEL and not self.pastime and self.location not in DUNGEON:
            self._move("square")
            return
        if grouped:
            next_quest = next((quest for quest in (self.quest, self.side_quest)
                               if quest and quest.template in DUNGEON and quest.status == "accepted"
                               and (quest.template in RECOVERY_QUESTS
                                    or self._room_remaining(quest.template))), None)
            if next_quest and next_quest.template == self.location:
                world.record("quest_token", "hero", quest_id=next_quest.quest_id)
                self._complete_quest(next_quest)
            elif (target := next_quest.template if next_quest else self._next_archive_room()):
                self._move(target)
            else:
                self.retreating = True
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
            elif hero.level < ARCHIVE_MIN_LEVEL:
                self._move("forest")
            elif not self._redirect_unready_delve():
                if self._major_delve_due():
                    self._choose_route("quarry", "dungeon_entry", f"trip-{hero.trips}")
                elif not self._start_free_hunt():
                    self._move("square")
        elif self.location == "creek":
            self._move("ferry" if self.local_quests.get("ford_sign") == "rewarded" else "forest")
        elif self.location == "ferry" and self.local_quests.get("ford_sign") == "rewarded":
            self._move("ford")
        elif self.location == "ford":
            self._move("forest")
        elif self.location == "quarry":
            if hero.level < ARCHIVE_MIN_LEVEL:
                self._move("square")
            elif not self._redirect_unready_delve():
                if self._major_delve_due():
                    self._move("dungeon_entry")
                elif not self._start_free_hunt():
                    self._move("square")
        elif self.location == "dungeon_entry" and not self._major_delve_due():
            if not self._start_free_hunt():
                self._move("square")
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
        if location == "old_cellar":
            return None
        if location == "forest":
            if self.shared_world:
                claim = self._surface_claim(location)
                if claim and (kind := claim.get("kind")):
                    return kind
                slot = self.shared_world.roster_seed + self._surface_tick() // 1200
            else:
                host = self._surface_host
                slot = host.seed + host.world.hero.trips
            return FOREST_ENEMIES[slot % len(FOREST_ENEMIES)]
        if location in PACK_VARIANTS or location in FORTRESS_PACK_ROOMS:
            return self._pack_member(location, self.room_kills.get(location, 0))
        return HUNTING_GROUNDS[location].kind if location in HUNTING_GROUNDS else DANGERS.get(location)

    def _pack_member(self, location, index):
        if location in FORTRESS_PACK_ROOMS and index == 1:
            return "forge_sentinel" if FORTRESS_ROOMS[location] > 1 else "dwarf_guard"
        variants = PACK_VARIANTS.get(location, (DANGERS[location],))
        return variants[index % len(variants)]

    def _room_encounter(self, location):
        members = self._room_members(location)
        return {"location": location, "count": len(members), "members": members,
                "stats": [self._enemy_visual_stats(location, kind) for kind in members],
                "first_slot": self.room_kills.get(location, 0)}

    def _room_members(self, location):
        first = self.room_kills.get(location, 0)
        return [self._pack_member(location, first + index) for index in range(self._room_remaining(location))]

    def _pack_size(self, location, *, level=None):
        if location in FORTRESS_PACK_ROOMS:
            return 2
        if location not in PACKS:
            return int(location in DANGERS or location in HUNTING_GROUNDS)
        minimum, limit = PACKS[location]
        level = level if level is not None else self.delve_level or self.world.hero.level
        return min(limit, max(0, level - minimum + 1))

    def _room_remaining(self, location):
        if location == "old_cellar":
            return (0 if location in self.occupancies or self._surface_claim(location) else
                    sum(self._room_remaining(room) for room in self._cellar_plan().rooms if room in CELLAR_COMBAT))
        if location in FORTRESS_ROOMS and FORTRESS_ROOMS[location] <= self.fortress_progress:
            return 0
        if location in ENCOUNTERS and (claim := self._surface_claim(location)):
            if claim.get("actor") != self._surface_claimant():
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

    def _enemy_level(self, kind, *, location=None):
        location = location or self.location
        if location in CELLAR_COMBAT:
            return self._cellar_enemy_level()
        if location in SURFACE_COMBAT:
            return self._surface_stats(location)[0]
        if floor := FORTRESS_ROOMS.get(location):
            return min(FORTRESS_MAX_LEVEL, (self.delve_level or self._expedition_level(fortress=True)) + floor - 1)
        level = self.delve_level or self._expedition_level()
        return max(ENEMY_LEVELS[kind], level) if kind in ELITE_SKILLS else level

    def _patrol_stats(self, kind):
        if (fight := self.world.combat) and fight.bounty:
            enemy = self.world.actors[fight.enemy_id]
            if enemy.kind == kind:
                return enemy.level, enemy.max_hp, enemy.damage
        level = self._surface_level()
        hp, damage = ENEMIES[kind]
        growth = max(0, level - FORTRESS_MIN_LEVEL)
        return level, max(32, hp * 3 // 5 + growth), min(8, 3 + damage // 5)

    def _start_combat(self, kind, now, *, hunt=False):
        if self.location in ENCOUNTERS and not hunt:
            claim = self._surface_claim(self.location)
            if claim and claim.get("actor") != self._surface_claimant():
                return
        if hunt:
            level, hp, damage = self._patrol_stats(kind)
            enemy_id = self.world.start_combat(kind, now, level=level, stats=(hp, damage),
                                               group_required=True, companions=self.party, bounty=18)
        elif self.location in UNDERGROUND:
            level = self._enemy_level(kind)
            slot = -1 if kind == "mimic" else self.room_kills.get(self.location, 0)
            enemy_id = self.world.start_combat(kind, now, level=level,
                                               stats=self._underground_stats(self.location, kind, level),
                                               group_required=kind in ELITE_SKILLS, room_slot=slot,
                                               reward_level_cap=self._dungeon_reward_cap(self.location),
                                               companions=self.party)
            if damage_taken := self.fortress_guard_damage.get(self.location):
                guard = self.world.actors[enemy_id]
                guard.hp = max(1, guard.max_hp - damage_taken)
        else:
            if self.location in SURFACE_COMBAT:
                level, hp, damage = self._surface_stats(self.location)
                enemy_id = self.world.start_combat(kind, now, level=level, stats=(hp, damage), companions=self.party)
            else:
                enemy_id = self.world.start_combat(kind, now, companions=self.party)
            if self.location in ENCOUNTERS:
                claim = {"actor": self._surface_claimant(), "kind": kind}
                if self.location in SURFACE_COMBAT:
                    claim["stats"] = [level, hp, damage]
                self._surface_host.surface_claims[self.location] = claim
        if kind != "training" and enemy_id not in self.minds:
            self.minds[enemy_id] = Mind.from_seed(enemy_id, self.seed)
            self.policies[enemy_id] = DecisionPolicy(enemy_id, seed=self.seed)
        if kind == "boss":
            self.boss_attempted = True
        self.combat_stall.clear()

    @staticmethod
    def _underground_stats(room, kind, level):
        if room in CELLAR_COMBAT:
            hp, damage = CELLAR_COMBAT[room]
            growth = level - 1
            return hp + 3 * growth, damage + growth // 3
        hp, damage = ENEMIES[kind]
        fortress = room in FORTRESS_ROOMS
        if fortress and kind not in ELITE_SKILLS and kind != "mimic":
            hp = 54 + min(12, hp // 8)
            damage = 8 + int(FORTRESS_ROOMS[room] > 1)
        elif not fortress and kind not in ELITE_SKILLS and kind != "mimic":
            # Elite packs still fight one at a time, with shorter health bars than bosses.
            hp = hp * 3 // 4
            damage = max(5, damage - 2)
        base_level = FORTRESS_MIN_LEVEL + FORTRESS_ROOMS[room] - 1 if fortress else ENEMY_LEVELS[kind]
        growth = max(0, level - base_level) if fortress else level - base_level
        elite_boss = kind in ELITE_SKILLS
        hp += (2 if fortress else 4 if elite_boss else 3) * growth
        damage += growth // (2 if elite_boss and not fortress else 3)
        if kind in ("boss", "fortress_castellan"):
            hp = (hp * 145 + 99) // 100
            damage += 1 if kind == "boss" else 3
        elif kind in ("warden", "overseer", "bastion_captain", "furnace_keeper"):
            hp = (hp * 124 + 99) // 100
            damage += 1
        return max(12, hp), max(3, damage)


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
            if self._group_in_archives():
                if self._use_potion_when_wounded():
                    return
                if not self._archive_fight_ready("mimic"):
                    self.retreating = True
                    return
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
                and not self.world.boss_rewarded and self.boss_attempted)

    def _choose_route(self, sidetrack, direct, episode):
        hero = self.world.hero
        neighbors = self._dungeon_plan().neighbors.get(self.location, NEIGHBORS[self.location])
        facts = {"visible_exits": len(neighbors), "exit_available": True,
                 "hp": hero.hp, "max_hp": hero.max_hp, "potions": hero.potions,
                 "route_destinations": {"explore": sidetrack, "familiar_route": direct},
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
                                                   ("explore", "familiar_route"), context,
                                                   (self.location, sidetrack, direct))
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
        upgrade = item in GEAR and self._has_ammunition(item) and self._is_upgrade(item, rarity)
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
