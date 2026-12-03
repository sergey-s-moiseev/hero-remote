"""Автономный поход от ратуши до подземелья."""
from collections import Counter, deque
from dataclasses import asdict, dataclass, replace
from functools import cache
from itertools import islice
from logging import getLogger
from math import ceil, cos, dist, sin, tau
from random import Random
from time import time

from .activities import hero_activity, npc_activity, party_activity
from .arena import (ARENA_COOLDOWN_SECONDS, ARENA_PRANA, ARENA_ROUND_TICKS, ARENA_SEARCH_TICKS,
                    ARENA_TRUST_COST, ArenaMatch,
                    arena_prize, comparable, equipment_score, freeze_fighter)
from .actor_appearance import TOWN_LOOKS, adventurer_look, hero_look, npc_look, street_looks
from .auction import TRADERS, MarketAuction, is_open as market_is_open
from .campaign_map import (ARRIVALS, CELLAR_ROOMS, DUNGEON, FORTRESS_FLOORS, FORTRESS_GUARD_ROOMS, FORTRESS_PACK_ROOMS, FORTRESS_PORTALS,
                           FORTRESS_ROOMS, FORTRESS_SUPPLY_ROOMS, GUILD_INTERIOR, GUILD_PLACES, NEIGHBORS, SURFACE,
                           PLACES, PORTAL, PORTALS, POSITIONS, SAFE_ZONES, SIGHT_DISTANCE, SURFACE_PLACES,
                           TAVERN_FLOORS, UNDERGROUND,
                           VISITS, cellar_plan, dungeon_plan, fortress_plan, map_snapshot, next_hop, plan_journey,
                           tavern_stair_route, travel_path, unlocked_surface_edges, visible_path, with_visits)
from .conversation import (MAX_NARRATED, MAX_TURNS, RECENT_TOPICS, ROUTE_LINES, TABLE_LINES, TOPICS,
                           Conversation, previous_exchange, retain, select_topic)
from .decisions import PRIORITIES, SIGN_TRUST, Mind, backstory_priority, choose, decision_options, prior_scores
from .enemy_behavior import preferred_action as enemy_preferred_action, temperament as enemy_temperament
from .enemy_tags import ENEMY_TAGS
from .monster_roster import FORTRESS_REGIONAL_GUARDS, MONSTERS, ROOM_POOLS, SURFACE_POOLS
from .equipment import (AMMUNITION, CATALOG, GEAR_CONTENT, RECIPE_CATALOG, RECIPE_ORIGINS, ammunition_for,
                        legendary_gear, random_recipe, random_set_item, recipe_id, recipe_pool, set_progress)
from .flavor import (ADVENTURER_REACTIONS, ENEMY_NAMES, NPC_ENCOUNTERS, NPC_LINES, REPEAT_QUEST_LINES,
                     TAVERN_QUEST_LINES, WEATHER_FACTS, WEATHER_LINES, is_guild_contract_speech,
                     match_hero_gender, repeats_dialogue)
from .gear_rules import RULE_VALUES, GearModifiers, RuleContext, rule_bonus, set_bonuses
from .gear_attachment import IMPORTANT_ITEM_EVENTS, ITEM_LINES, initial_taste, item_scene, taste_keys, taste_score
from .guild_cards import ACTION as CARDS_ACTION, plan_card_visit, start_game as start_card_game
from .gear_scars import add_scars
from .hero_tactics import (PendingCombatDecision, combat_prior, combat_style_scores, conserve_resource, observed_lessons,
                           preferred_action as hero_preferred_action, remember_resource, resource_benefit)
from .combat_resources import CLASS_COSTS
from .inventory import (BUY_PRICE, GEAR, ITEM_NAMES, MAX_DURABILITY, RARITY_RANK, RARITY_ROLLS, REPLACEMENTS,
                        SELL_PRICE, SLOTS, SPOKEN_ITEM_NAMES, STACK_LIMIT, UNARMED_DAMAGE,
                        Stack, add, can_add, contextual_rating, count, describe_item, equipment_rating,
                        equipment_stats, gear_allowed, gear_price, gear_properties, item_bonuses,
                        item_rarity, max_durability,
                        occupies_both_hands, property_skills, remove, repair_price, roll_properties, roll_rarity,
                        shop_price, take_equipment)
from .item_journal import journal_catalog, silhouette_for
from .learning import LearningState, sample_action
from .life_effects import (COUNTERACTIONS, LIFE_REVIEWS, RESPONSE_LINES, VOICE_LINES, advance_environment, counter_weight,
                           finish_rest, record_battle, update_nights)
from .local_quests import (ARCHIVE_MAX_LEVEL, ARCHIVE_MIN_LEVEL, BEACON_STAGES, BEACON_STORY, CELLAR_MAX_LEVEL, FESTIVAL_QUESTS,
                           CELLAR_MIN_LEVEL, CIVIC_QUESTS, COAST_QUESTS, DUNGEON_REWARD_GRACE_LEVELS,
                           FORTRESS_FLOOR_BANDS, FORTRESS_HUNT_ENEMIES, FORTRESS_MAX_LEVEL, FORTRESS_MIN_LEVEL,
                           FORTRESS_QUESTS, HUNT_PACK_SIZE, LOCAL_QUESTS, NPC_COMMISSIONS, REPEATABLE_QUESTS,
                           SURFACE_QUESTS, reward_multipliers, scale_reward)
from .npc_brain import (HOUR_TICKS as NPC_HOUR_TICKS, ON_CALL, TAVERN_STAFF, VILLAGERS, Needs,
                        Npc, RoutineContext, advance_needs, advance_routine, decide as npc_routine,
                        routine_snapshot, villager_look)
from .policy import Context, DecisionPolicy
from .possession import HeroInfluence
from .potions import TONICS
from .progression import (ABILITY_NAMES, APTITUDES, CLASSES, HUNTER_AFFINITY, MASTERY_THRESHOLDS, PREFERRED_SKILLS,
                          RESPEC_COST, RESPEC_SECONDS, SPELL_LESSONS, ability_wait, allocate_aptitudes, animal_affinity,
                          class_candidates, class_combat_abilities, mastery_progress,
                          next_level_xp, skill_rank, starting_vocation)
from .solo_adventures import (PATRONS, PATRON_NAMES, advance_outings, end_hire, independent_campaign, next_outing_tick,
                              outing_snapshot)
from .sign_impact import ACTIVITY, LESSONS as SIGN_LESSONS, authored_lesson, authored_text, decision_bias
from .spellbook import BOOKS as SPELLBOOKS, CATALOGUE as SPELL_CATALOGUE, study_choice
from .status_effects import (ActiveEffect, EFFECTS, FORTRESS_KEY_EFFECT, LIFE_EFFECTS, LIFE_ICON_INDEX,
                             PARTY_ABILITIES, PURPOSE_COOLDOWN_SECONDS, TEMPLE_BLESSINGS, TONIC_EFFECTS)
from .terrain import ENCOUNTERS, HOSPITAL_BEDS, HUNTING_GROUNDS, ROOM_CAPACITY, TAVERN_BED_X, TAVERN_LEGACY_BED
from .settlement import KIND as SETTLEMENT_KIND, NAME as SETTLEMENT_NAME
from .seasons import (FESTIVAL_GREETINGS, SEASON_TICKS, HonorBoard, fair_stock, festival_at, festival_snapshot,
                      honor_snapshot, record as record_season, synchronize)
from .weather import surface_speed, weather_for, weather_placement_seed
from .world import (ATTACKS, DAWN_HOUR, DAY_CYCLE_TICKS, DAYLIGHT_TICKS, DIRECTIONS, ELITE_SKILLS, ENEMIES, ENEMY_LEVELS,
                    FATIGUE_ATTACK_PERCENT, FATIGUE_INCOMING_PERCENT, NIGHT_MOB_ATTACK_PERCENT, NIGHT_RECOVERY_PERCENT,
                    RECOVERY_DESTINATION,
                    SIGN_COOLDOWN_TICKS,
                    SIGN_DAMAGE, TICK_SECONDS, Actor, World, scale_divine_effect)


NPCS = {
    "clerk": ("Савва, архивариус", "town_hall", "house_1"),
    "innkeeper": ("Агата, трактирщица", "tavern", "house_2"),
    "caretaker": ("Лука, смотритель храма", "temple", "house_3"),
    "physician": ("Домна · лекарь", "hospital", "house_3"),
    "guard": ("Ульяна, дозорная", "town_hall", "house_4"),
    "guild_registrar": ("Фрол, писарь гильдии", "guild_reception", "house_1"),
    "guild_instructor": ("Ярина, наставница", "guild_training", "house_1"),
    "guild_ranker": ("Ермолай, старшина гильдии", "guild_office", "house_1"),
    "guild_pet_trainer": ("Пахом, дрессировщик", "guild_kennel", "house_1"),
    "blacksmith": ("Семён, кузнец", "smithy", "house_4"),
    "tavern_server": ("Мира · официантка", "tavern", "house_2"),
    "guild_server": ("Тимон · официант гильдии", "guild_board", "house_2"),
    "ferryman": ("Рада · смотрительница переправы", "ferry", "house_3"),
    "quarry_master": ("Глеб · мастер каменоломни", "quarry_office", "house_4"),
    "harbor_master": ("Марфа · смотрительница порта", "trade_port", "house_2"),
    "dockworker": ("Степан · мастер причала", "sea_pier", "house_2"),
}
FORTRESS_NPCS = {
    "west_ranger": ("Ефим · дозорный", "west_post", "house_3"),
    "charcoal_burner": ("Неля · углежог", "charcoal_camp", "house_4"),
    "forest_keeper": ("Ратмир · лесник", "forest_camp", "house_3"),
    "east_lookout": ("Валя · сигнальщица", "east_post", "house_4"),
}
NPCS.update(FORTRESS_NPCS)
MARKET_NPCS = {
    "auctioneer": ("Гордей · аукционист", "market", "house_2"),
    "arrow_merchant": ("Потап · стрельник", "market", "house_3"),
    "herbalist": ("Куделя · травница", "market", "house_4"),
    "fishmonger": ("Весёлка · рыбница", "market", "house_1"),
    "potter": ("Терентий · гончар", "market", "house_4"),
}
NPCS.update(MARKET_NPCS)
LOG = getLogger(__name__)


def npc_identity(actor_id):
    if actor_id not in NPCS:
        return {}
    label, _, _ = NPCS[actor_id]
    name, _, role = label.partition(" · " if " · " in label else ", ")
    look = TOWN_LOOKS.get(actor_id)
    return {"speaker_name": name, "speaker_role": role, **({"speaker_gender": look.gender} if look else {})}


@dataclass(frozen=True)
class Adventurer:
    name: str
    gender: str
    position: tuple
    commissions: tuple[str, ...] = ()


ADVENTURERS = {
    "party_taya": Adventurer("Тая", "female", (57.34, 14.36)),
    "party_klim": Adventurer("Клим", "male", (59.02, 17.54)),
    "party_vara": Adventurer("Варя", "female", (62.2, 18.7)),
    "party_miron": Adventurer("Мирон", "male", (63.9, 18.9)),
    "party_lada": Adventurer("Лада", "female", (57.8, 17.4)),
    "party_neveya": Adventurer("Невея", "female", (64.5, 14.2), ("hospital_linen", "hospital_signs", "temple_wicks")),
    "party_velmir": Adventurer("Вельмир", "male", (64.7, 15.8), ("training_chalk", "charcoal_draft", "pier_lantern_oil")),
    "party_zlata": Adventurer("Злата", "female", (65.0, 17.6), ("watch_dispatches", "east_shutter", "west_track")),
}
STARTER_EQUIPMENT = {"main_hand": "rolling_pin", "off_hand": "pot_lid", "outfit": "starter_outfit",
                     "accessory": None, "head": None, "back": None}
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
CLEARANCE_QUESTS = frozenset(("forest", "antechamber", "cistern", "pump_room"))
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
WEATHER_INTERIORS = VISITS.keys() | TAVERN_FLOORS | (GUILD_PLACES - {"guild_gate"})
WEATHER_DECISIONS = frozenset(("route", "surface_route", "outing", "pastime", "weather_departure"))
WEATHER_REMARK_SCENES = frozenset(("weather_changed", "travel_started", "arrived", "hunt_started"))
GAME_HOUR_TICKS = DAY_CYCLE_TICKS // 24
FORTRESS_DEPARTURE_HP_PERCENT = 80
DUNGEON_DEPARTURE_HP_PERCENT = 50
SURFACE_COMBAT = {"creek": (2, 18, 3), "quarry": (3, 23, 4), "forest": (2, 27, 5),
                  **{key: (ground.level, ground.hp, ground.damage) for key, ground in HUNTING_GROUNDS.items()}}
CELLAR_COMBAT = {"cellar_store": (16, 2), "cellar_vault": (18, 3),
                 "cellar_cistern": (22, 4), "cellar_hollows": (24, 5)}
SURFACE_HUNTS_BEFORE_CELLAR = 3
SURFACE_HUNTS_BEFORE_DELVE = 6
HUNT_LOCATIONS = {"hunt_forest": "forest", "hunt_creek": "creek", "hunt_quarry": "quarry",
                  **{f"hunt_{key}": key for key in HUNTING_GROUNDS}}
HUNT_ACTIONS = frozenset((*HUNT_LOCATIONS, "hunt_supplies"))
COMBAT_ATTACKS = frozenset((*ATTACKS, "assist_attack", "assist_spell", "assist_shoot", "assist_hunt"))
LEGACY_WEAPON_MOVESETS = {
    "sword": "slash", "sabre": "slash", "axe": "slash", "rapier": "thrust", "dagger": "thrust",
    "spear": "polearm", "halberd": "polearm", "double_axe": "two_handed", "staff": "cast", "wand": "cast",
}
VICTORY_ACTS = {
    "cheering_2": ("show", "Показывает"),
    "inspect_loot": ("inspect", "Осматривает добычу"),
    "wiping_sweat": ("wipe", "Вытирает лоб"),
    "victory_idle": ("breathe", "Переводит дух"),
    "victory_idle_3": ("breathe", "Переводит дух"),
}
PASTIME_LOCATIONS = {**HUNT_LOCATIONS, "tavern_drink": "tavern", "tavern_meal": "tavern", "guild_chat": "guild_board"}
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
    "guild_training": "guild_instructor", "spell_learned": "guild_instructor",
    "class_decision": "guild_instructor", "guild_rank": "guild_ranker",
    "class_reset": "guild_instructor",
    "trade": "innkeeper", "room_ready": "innkeeper", "tavern_full": "innkeeper",
    "smith_trade": "blacksmith", "gear_repaired": "blacksmith",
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


@cache
def _spawn_posts(site):
    origin = ENCOUNTERS[site]
    posts = [origin]
    for radius in (1.10, 1.65):
        for index in range(12):
            angle = index * tau / 12
            point = (round(origin[0] + radius * cos(angle), 3), round(origin[1] + radius * sin(angle), 3))
            if SURFACE.hostile_clear(origin, point):
                posts.append(point)
    return tuple(posts)


CHEST_LOOT = {"pantry": ("junk",), "records_vault": ("junk", "junk"), "cistern": ("potion", "junk")}
CHEST_LOOT.update(dict.fromkeys(FORTRESS_SUPPLY_ROOMS, ("potion",)))
CHEST_NOTICE_TICKS = 6
CHEST_APPROACH_TICKS = 10
CHEST_RETURN_TICKS = 8
CORPSE_TICKS = 40
SMITH_ACTIONS = {"upgrade_weapon": "main_hand", "upgrade_offhand": "off_hand",
                 "upgrade_outfit": "outfit", "upgrade_accessory": "accessory",
                 "upgrade_head": "head", "upgrade_back": "back"}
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
        if world.archive_events:
            world.archive_events(world.events[:excess])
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
    tavern_bed: int | None = None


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
    @property
    def location(self):
        return self._location

    @location.setter
    def location(self, value):
        self._location = value
        self.world.underground = value in UNDERGROUND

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
        self._last_weather_phase = None
        self._weather_departure_considered = None
        self._weather_remark_tick = None
        self.appearance = hero_look(seed)
        self.god_id = self.god_name = None
        self.first_named_prayer = False
        self.world = World(seed)
        self.world.life_event = self._remember_life_event
        self.world.season_event = self._record_season_event
        self.possession = HeroInfluence(self)
        self.arena_duel = None
        self.arena_charge = None
        self.arena_ready_at = 0
        self.arena_receipts = {}
        self.arena_metrics = {"calls": 0, "rounds": 0, "outcomes": {}, "rewards": {}}
        self.minds = {actor_id: Mind.from_seed(actor_id, seed) for actor_id in ("hero", *NPCS, *ADVENTURERS)}
        self.world.hero.aptitudes = allocate_aptitudes(self.minds["hero"], self.world.hero.level,
                                                        vocation=starting_vocation(seed))
        self.policies = {actor_id: DecisionPolicy(actor_id, seed=seed) for actor_id in self.minds}
        self.combat_selections = {}
        self._combat_learning = {}
        self.learning = LearningState(seed)
        self._behavior_now = None
        self.route_selection = None
        self.journey = None
        self.location = "square"
        self.scripted_finds = 0
        self.archive_find = False
        self.equipment_properties = {}
        self.equipment_scars = {}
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
        self.beacon_stage = 0
        self.honor_board = HonorBoard()
        self.festival_treat_day = -1
        self.festival_offers = {}
        self.commission_cursor = 0
        self.commission_history = []
        self.fortress_progress = 0
        self.fortress_hunt_kills = {}
        self.fortress_room_kills = {}
        self.fortress_guard_damage = {}
        self.party = []
        self.adventurer_stock = {member: {"gold": self.world.hero.gold, "xp": 0, "level": self.world.hero.level,
                                         "potions": self.world.hero.potions, "gear": {}, "loot": {},
                                         "next_outing_tick": next_outing_tick(seed, member, 0)}
                                 for member in ADVENTURERS}
        self.quest_cursor = 0
        self.guild_rotation = 0
        self.sign_wait_until = 0
        self.guild_rank = 0
        self.completed_quests = 0
        self.auction = None
        self.trophies_returned = False
        self.market_auction = MarketAuction(seed)
        self.prayer_until = 0
        self.watched_ticks = 0
        self.low_prana_ticks = 0
        self.reflected_sign = 0
        self.backpack = [Stack("potion")]
        self.ammunition = dict.fromkeys(AMMUNITION, 0)
        self.equipment = STARTER_EQUIPMENT.copy()
        self.next_item_uid = 1
        self.equipment_uid = {slot: self._allocate_item_uid() for slot, item in self.equipment.items() if item}
        self.affection = {}
        self.taste = {}
        self.keepsake_uid = None
        self._worn_uids = set(self.equipment_uid.values())
        self._item_omens = set()
        self._pack_gear_since = {}
        self._gear_rule_encounter = 0
        self._gear_rule_used = set()
        self.discovered = {}
        self.item_journal_metrics = {"item_discovered": 0, "loot_showcase": 0}
        self.durability = MAX_DURABILITY.copy()
        self.equipment_rarity = {slot: item_rarity(item) for slot, item in self.equipment.items() if item}
        self._gear_context_cache = None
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
        self.rest_bed = None
        self.hospital_bed = None
        self.rest_duration = 0
        self.sign_rules = []
        self.submit_sign_analysis = None
        self.sign_analysis = None
        self.life_state = {}
        self.life_analysis = {}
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
        self.npc_jobs = {}
        self.npc_life = {}
        self.conversations = {}
        self.dialogue_rotation = {}
        self.active_conversation = None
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
        combat_resource = world.combat_resource()
        if not fight and self.shared_world and (expedition := self.shared_world.following(self)):
            leader = self.shared_world.players.get(expedition.leader)
            if leader and leader.campaign.world.combat:
                combat_resource = leader.campaign.world.combat_resource(hero, member=expedition.follower)
        signs = {**world.sign_effects, **(fight.sign_effects if fight else {})}
        effects = self._status_snapshots()
        if fatigue := self._night_fatigue():
            effects.append(fatigue)
        combat = None
        if fight:
            enemy = world.actors[fight.enemy_id]
            night_remaining = world.local_night_ticks_left
            night_empowered = bool(night_remaining and enemy.kind != "training")
            enemy_action = fight.choices.get(enemy.actor_id)
            telegraph = ("guard" if enemy.kind == "dungeon" and enemy_action == "defend"
                         else "charge" if enemy.kind == "boar" and enemy_action in ATTACKS
                         else "reveal" if enemy.kind == "mimic" and fight.round_id == 1 and world.tick < fight.start_tick + 3
                         else "bite" if enemy.kind == "mimic" and enemy_action in ATTACKS else "")
            combat = {"enemy_id": fight.enemy_id, "enemy_hp": enemy.hp,
                      "enemy_max_hp": enemy.max_hp, "round_id": fight.round_id,
                      "round_start_tick": fight.start_tick, "telegraph": telegraph,
                      "level": enemy.level, "attack": enemy.damage, "elite": self._elite_dungeon(self.location),
                      "elite_skill": world.elite_skill(), "slot": fight.room_slot,
                      "night_empowered": night_empowered, "rear_line": list(fight.rear_line)}
            if night_empowered:
                effects.append({"id": "night_enemy_strength", "name": "Ночное усиление врага",
                                "icon": "sword", "kind": "curse",
                                "description": f"Сила атак противника +{NIGHT_MOB_ATTACK_PERCENT}%.",
                                "expires_tick": world.tick + night_remaining, "source": "Ночь"})
            if self.location in RARE_ROOMS:
                combat.update(rarity=QUESTS[self.location].rarity)
            elif self.location in FORTRESS_GUARD_ROOMS:
                combat.update(rarity="legendary" if enemy.kind == "fortress_castellan" else "epic")
            if enemy.kind in {"boss", "overseer", "fortress_castellan"}:
                combat["rank"] = "boss"
            elif combat.get("rarity"):
                combat["rank"] = combat["rarity"]
            elif combat["elite"] or enemy.kind in ELITE_SKILLS:
                combat["rank"] = "elite"
        trip = self._travel_snapshot(self.travel)
        plan = self._dungeon_plan()
        floor = FORTRESS_ROOMS.get(self.location)
        delve_level = self.delve_level if self.location in UNDERGROUND else None
        if self.location in CELLAR_ROOMS:
            delve_level = self._cellar_enemy_level()
        elif floor:
            delve_level = self._expedition_level(fortress=True, floor=floor)
        visible_rooms = self.known_rooms if floor is None else self.known_rooms.intersection(FORTRESS_FLOORS[floor - 1])
        lead = ()
        if self._walking_underground():
            path, distance, length = self._dungeon_progress()
            lead = visible_path(path, min(length, distance + SIGHT_DISTANCE))
        conversation = None if self.arena_duel else self._conversation()
        speaker = conversation["npc"] if conversation else ""
        beacon_stage = self._beacon_host().beacon_stage
        surface_kind, surface_since, _ = self._surface_weather()
        return {"tick": world.tick, "location": self.location,
                "travel": trip, "pursuit": self._pursuit(), "conversation": conversation,
                "conversation_history": self._conversation_history(),
                "activity": "idle" if self.arena_duel else hero_activity(self, speaker), "weather": self._weather_snapshot(),
                "sign_speech": self._recent_sign_speech(),
                "ambient_dialogue": None if self.arena_duel else self._nearby_guild_dialogue() or self._route_dialogue(),
                "audible_speakers": [actor for actor in ("hero", *NPCS, *ADVENTURERS) if self._speaker_nearby(actor)],
                "pastime": {key: value for key, value in self.pastime.items() if key != "social_contact"}
                if self.pastime else None,
                "guild_rank": RANKS[self.guild_rank][1],
                "guild_skills": [name for _, name in LESSONS[:world.hero.guild_training]],
                "skill_mastery": [
                    {"id": action, "name": ABILITY_NAMES[action], "rank": skill_rank(experience)}
                    for action, experience in sorted(hero.skill_experience.items()) if action in ABILITY_NAMES
                ],
                "auction": self.auction,
                "market_auction": self._surface_host.market_auction.snapshot(self._surface_tick()),
                "festival": festival_snapshot(self._surface_tick()),
                "honor": honor_snapshot(self, ADVENTURERS, self._surface_tick()),
                "praying": world.tick < self.prayer_until,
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
                "chest_visit": None if self.arena_duel else self._chest_visit(),
                "chests": [{"location": location, "open": chest["state"] == "open"}
                           for location, chest in self.chests.items() if chest["state"] != "revealed"],
                "corpses": [dict(corpse, enemy_id=enemy_id,
                                 position=corpse.get("position", ENCOUNTERS.get(corpse["location"])))
                            for enemy_id, corpse in self.corpses.items()],
                "hero": dict(asdict(hero), next_level_xp=hero.next_level_xp),
                "combat_resource": combat_resource,
                "appearance": self.appearance.copy(),
                "god_name": self.god_name, "god_disposition": world.sign_disposition(), "backstory": self.backstory,
                "hero_class": profile.name if profile else None, "hero_class_icon": profile.icon if profile else None,
                "aptitudes": [{"name": name, "points": world.hero.aptitudes.get(key, 0)}
                              for key, name in APTITUDES.items()],
                "class_rules": self._class_rules(),
                "enemy_names": ENEMY_NAMES, "prana": world.prana, "divine_trust": self.minds["hero"].trust,
                "is_night": bool(world.night_ticks_left),
                "dawn_hour": DAWN_HOUR, "daylight_ticks": DAYLIGHT_TICKS, "day_cycle_ticks": DAY_CYCLE_TICKS,
                "quest": self._quest_snapshot(self.quest) if self.quest else None,
                "quests": self._quest_log(),
                "beacon_stage": beacon_stage,
                "beacon_lit": beacon_stage == len(BEACON_STAGES),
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
                **self._arena_snapshot(),
                "rage": world.rage.copy() if world.rage_active else None,
                "noticed_tracks": sorted(self.possession.tracks),
                "npcs": [self._npc_snapshot(actor_id, label, shop, home, speaker)
                         for actor_id, (label, shop, home) in NPCS.items()],
                "extras": [self._villager_snapshot(npc) for npc in VILLAGERS],
                "surface_clock": {"tick": self._surface_tick(),
                                  "hour": (DAWN_HOUR + self._surface_tick() / NPC_HOUR_TICKS) % 24,
                                  "weather": surface_kind, "weather_since_tick": surface_since},
                "street_looks": street_looks(self.shared_world.roster_seed if self.shared_world else self.seed),
                "inventory": [self._inventory_entry(stack) for stack in self.backpack if stack.quantity > 0],
                "inventory_capacity": SLOTS,
                "item_journal": self._item_journal_rows(),
                "item_journal_total": len(journal_catalog()),
                "item_journal_catalog": list(journal_catalog().values()),
                "healing_cooldown": ceil(max(0, world.healing_ready_tick - world.tick) * TICK_SECONDS),
                "healing_cooldown_ticks": ceil(world.balance.healing_cooldown_seconds / TICK_SECONDS),
                "equipment": self.equipment.copy(),
                "equipment_details": self._equipped_details(),
                "ammunition": [self._ammunition_entry(kind) for kind in AMMUNITION if self.ammunition[kind]],
                "ammunition_stock": [self._ammunition_entry(kind) for kind in AMMUNITION]
                                    if self.location == "market" else [],
                "smith_stock": self._smith_stock_snapshot() if self.location == "smithy" else [],
                "smith_repair_only": self.location == "smithy" and self._smith_repair_visit(),
                "tonic_stock": self._tonic_stock(),
                "sign_pending": world.pending_sign is not None,
                "sign_effects": {name: effect["hits"] for name, effect in signs.items()},
                "sign_modifiers": {name: effect["modifier"] for name, effect in signs.items()},
                "status_effects": effects, "intoxication": self.world.intoxication,
                "sign_wait_until": self.sign_wait_until,
                "durability": {slot: {"current": value, "max": self._max_worn_durability(slot)}
                               for slot, value in self.durability.items() if self.equipment[slot]},
                "equipment_rarity": self.equipment_rarity.copy(),
                "sign_ready_tick": world.sign_ready_tick, "sign_cooldown_ticks": SIGN_COOLDOWN_TICKS,
                "rest_until": self.rest_until, "rest_bed": self._sleeping_bed(),
                "recovery_end_tick": world.recovery_end_tick, "healing_ready_tick": world.healing_ready_tick,
                "hospital_bed": self.hospital_bed if self._recovering_at_hospital() else None,
                "delve_id": self.delve_id, "delve_level": delve_level}

    def _status_snapshot(self, slot, active):
        effect = EFFECTS[active.effect_id]
        tone = effect.tone
        if active.effect_id in LIFE_EFFECTS:
            source = {"drink": "Таверна", "food": "Таверна", "sleep": "Отдых", "weather": "Погода",
                      "social": "Общение", "fight": "Бой и лечение", "journey": "Путь", "faith": "Вера",
                      "mood": "Настроение", "rage": "Охота"}[slot]
        elif slot == "party":
            source = ADVENTURERS[active.source].name
        elif slot == "boss":
            source = ENEMY_NAMES[active.source.split("-", 1)[0]]
        elif slot == FORTRESS_KEY_EFFECT:
            source = "Поручения Горного Затвора"
        elif slot == "tonic":
            source = "Зелье"
        else:
            source = "Храм"
        if active.effect_id not in LIFE_EFFECTS:
            tone = "debuff" if slot == "boss" else "buff"
        return {"id": active.effect_id, "name": effect.name, "description": effect.description,
                "icon": effect.icon, "kind": "curse" if tone == "debuff" else "blessing",
                "expires_tick": active.expires_tick, "source": source, "tone": tone, "level": active.level,
                "granted_tick": active.granted_tick, "reason": active.reason, "seconds": effect.seconds,
                "atlas_index": LIFE_ICON_INDEX.get(active.effect_id),
                "remaining_ticks": None if active.expires_tick is None else max(0, active.expires_tick - self.world.tick)}

    def _status_snapshots(self):
        world = self.world
        shown = [self._status_snapshot(slot, active) for slot, active in world.local_status_effects()]
        if world.rage_active:
            until = world.rage["until_tick"]
            start = until - int(LIFE_EFFECTS["rage"].seconds / TICK_SECONDS)
            shown.append(self._status_snapshot("rage", ActiveEffect("rage", "hero", until, granted_tick=start)))
        return shown

    def _night_fatigue(self):
        if remaining := self.world.local_night_ticks_left:
            return {"id": "night_fatigue", "name": "Усталость", "icon": "frailty", "kind": "curse", "tone": "debuff",
                    "description": f"Урон атак −{abs(FATIGUE_ATTACK_PERCENT)}%. "
                                   f"Получаемый в бою урон +{FATIGUE_INCOMING_PERCENT}%. "
                                   f"В укрытии на отдыхе восстанавливает до {NIGHT_RECOVERY_PERCENT}% здоровья за ночь.",
                    "expires_tick": self.world.tick + remaining, "source": "Ночь"}
        return None

    def _quest_snapshot(self, quest):
        if quest.status == "expired":
            return None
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
                        description=description, destination=PLACES[destination].label, destination_id=destination,
                        source=self._local_quest_source(quest.template),
                        evidence=[item.finding for item in evidence],
                        level=level, xp=xp, gold=gold, rarity="common",
                        giver=NPCS[definition.giver][0], turn_in=PLACES[definition.office].label, turn_in_id=definition.office,
                        **({"reward_item": "Деталь ключа Горного Затвора", "group_required": True,
                            "targets": len(definition.hunt_route) * HUNT_PACK_SIZE,
                            "defeated": self.fortress_hunt_kills.get(quest.template, 0)}
                           if definition.hunt_route else {}))
        definition = QUESTS[quest.template]
        rewarded = not self._outleveled(quest.template)
        return dict(asdict(quest), title=definition.title, objective=definition.objective,
                    description=definition.description, destination=PLACES[quest.template].label, destination_id=quest.template,
                    turn_in=PLACES["guild_reception"].label, gold=self._quest_gold(quest) if rewarded else 0,
                    turn_in_id="guild_reception",
                    level=quest.level or definition.level, xp=self._quest_xp(quest) if rewarded else 0,
                    rarity=definition.rarity,
                    group_required=definition.rarity != "common")

    def _quest_log(self):
        entries = [quest for quest in (self.quest, self.side_quest, self.tavern_quest)
                   if quest and quest.status not in {"rewarded", "expired"}]
        entries.extend(Quest(self._local_quest_id(key), key, status, self._local_quest_level(key))
                       for key, status in self.local_quests.items()
                       if status != "rewarded")
        return [self._quest_snapshot(quest) for quest in (*entries, *reversed(self.quest_history))]

    def _class_rules(self):
        hero = self.world.hero
        profile = CLASSES.get(hero.specialization)
        if profile is None:
            return None
        costs = CLASS_COSTS.get(hero.specialization, {})
        spells = [{"id": lesson.action, "name": lesson.name, "ready": lesson.id in hero.learned_spells,
                   "price": lesson.cost, "magic_required": lesson.magic_required,
                   "resource_cost": costs.get(lesson.action),
                   "mastery": mastery_progress(hero, lesson.action)}
                  for lesson in SPELL_LESSONS.get(hero.specialization, ())]
        passive = profile.ability == "hidden_stash"
        return {"ability": ABILITY_NAMES[profile.ability], "equipment": profile.equipment_description, "spells": spells,
                "mastery": mastery_progress(hero, profile.ability),
                "resource": self.world.combat_resource()["kind"], "resource_cost": costs.get(profile.ability),
                "rounds": None if passive else ability_wait(hero, profile.ability)}

    def _arena_candidates(self):
        hero = self.world.hero
        score = equipment_score(self.equipment, self.equipment_rarity, hero.specialization)
        host, realm = self._surface_host, self.shared_world
        others = [session.campaign for session in realm.players.values()] if realm else [self]
        reserved = {fighter["id"] for other in others if other.arena_duel
                    for fighter in other.arena_duel.fighters if not fighter["player"]}
        result = []
        for member in ADVENTURERS:
            stock = host.adventurer_stock[member]
            solo = host.solo_worlds.get(member)
            if (member in reserved or any(member in other.party for other in others)
                    or any(stock.get(key) for key in ("outing", "return_to_board", "night_social"))
                    or solo and (solo.world.combat or solo.world.recovery_end_tick or solo.world.hero.hp <= 1)):
                continue
            level = self._adventurer_level(member)
            if solo:
                other_score = equipment_score(solo.equipment, solo.equipment_rarity, solo.world.hero.specialization)
            else:
                other_score = equipment_score(STARTER_EQUIPMENT, {}, None)
            if comparable(hero.level, score, level, other_score):
                result.append(member)
        return result

    def _arena_reserved(self, member):
        realm = self.shared_world
        others = (session.campaign for session in realm.players.values()) if realm else (self,)
        return any(other.arena_duel and any(row["id"] == member and not row["player"]
                                          for row in other.arena_duel.fighters) for other in others)

    def _arena_peer(self):
        if not self.shared_world or not self.shared_world.arena_pair_heroes:
            return None
        score = equipment_score(self.equipment, self.equipment_rarity, self.world.hero.specialization)
        for actor, session in sorted(self.shared_world.players.items()):
            other = session.campaign
            match = other.arena_duel
            if other is self or not match or match.phase != "search" or match.transfer_tick <= self._surface_tick():
                continue
            if len(match.players) == 1:
                fighter = next(row for row in match.fighters if row["id"] == actor)
                if comparable(self.world.hero.level, score, fighter["actor"]["level"], fighter["score"]):
                    return other
        return None

    def _arena_cooldown_remaining(self):
        return max(0, self.arena_ready_at - (self.world.event_clock or time)())

    def _arena_block(self, cooldown):
        if self.arena_duel:
            return "Идёт поединок"
        if cooldown:
            minutes, seconds = divmod(ceil(cooldown), 60)
            hours, minutes = divmod(minutes, 60)
            return f"Арена через {hours:02d}:{minutes:02d}:{seconds:02d}"
        if self.world.prana < ARENA_PRANA:
            return f"Нужно {ARENA_PRANA} праны"
        return None

    def _arena_snapshot(self):
        match = self.arena_duel
        facts, transfer = None, None
        if match:
            arrived = self._arena_arrived()
            transfer = self.world.tick
            if not arrived:
                transfer += max(0, self._arena_transfer_due() - self._surface_tick())
            center = POSITIONS["arena"]
            facts = match.snapshot(self._surface_claimant(), position=(center[0] + 1.18, center[1]))
            facts.update(arrived=arrived, origin=None if arrived else self.arena_charge.get("origin"))
        cooldown = self._arena_cooldown_remaining()
        return {"arena": facts,
                "arena_transfer_tick": transfer, "arena_block": self._arena_block(cooldown),
                "arena_prana_cost": ARENA_PRANA,
                "arena_cooldown_fraction": min(1, cooldown / ARENA_COOLDOWN_SECONDS)}

    def _arena_arrived(self):
        return self.arena_charge.get("arrived", self.location == "arena")

    def _arena_transfer_due(self):
        return self.arena_charge.get("transfer_tick", self.arena_duel.transfer_tick)

    def call_arena(self, request_id, name):
        if request_id in self.arena_receipts:
            return self.arena_receipts[request_id]
        if self._arena_block(self._arena_cooldown_remaining()):
            return None
        world = self.world
        actor_id = self._surface_claimant()
        fighter = freeze_fighter(self, actor_id, name, player=True)
        fighter["actor"]["hp"] = fighter["entry_hp"] = max(1, fighter["entry_hp"])
        peer = self._arena_peer()
        transfer_tick = self._surface_tick() + ARENA_SEARCH_TICKS
        if peer is not None:
            match = peer.arena_duel
            match.fighters = [row for row in match.fighters if row["player"]] + [fighter]
            match.transfer_tick = transfer_tick
            for former in peer.arena_receipts.values():
                if former.details["match_id"] == match.id:
                    former.details.update(opponent=name, opponent_id=actor_id)
            self.shared_world.players[peer._surface_claimant()].dirty = True
        else:
            opponent = self._arena_opponent()
            match = ArenaMatch(f"arena:{actor_id}:{world.event_offset + len(world.events) + 1}",
                               [fighter, opponent], transfer_tick)
        mind = self.minds["hero"]
        trust = min(ARENA_TRUST_COST, mind.trust)
        self.arena_charge = {"prana": ARENA_PRANA, "trust": trust, "sign_ready": world.sign_ready_tick,
                             "location": self.location, "transfer_tick": transfer_tick, "arrived": False,
                             "origin": {"tick": world.tick, "travel": self._travel_snapshot(self.travel),
                                        "chest_visit": self._chest_visit()}}
        world.prana -= ARENA_PRANA
        mind.trust -= trust
        self._interrupt_for_arena()
        world.sign_ready_tick = world.tick + SIGN_COOLDOWN_TICKS
        self.arena_duel = match
        self.arena_metrics["calls"] += 1
        opponent = match.opponent(actor_id)
        event = world.record("arena_called", "hero", match_id=match.id, opponent=opponent["name"],
                             opponent_id=opponent["id"], transfer_tick=world.tick + ARENA_SEARCH_TICKS,
                             prana=ARENA_PRANA, trust_change=-trust)
        self.arena_receipts[request_id] = event
        if len(self.arena_receipts) > 32:
            del self.arena_receipts[next(iter(self.arena_receipts))]
        return event

    def _arena_opponent(self):
        candidates = self._arena_candidates()
        member = self.world.rng.choice(candidates or tuple(ADVENTURERS))
        profile = ADVENTURERS[member]
        if candidates:
            solo = independent_campaign(self._surface_host, member, profile)
            opponent = freeze_fighter(solo, member, profile.name, player=False)
        else:
            opponent = freeze_fighter(self, "arena-sparring", "Спарринг-партнёр", player=False)
            opponent["actor"]["hp"] = opponent["entry_hp"] = self.world.hero.max_hp
        opponent.update(gender=profile.gender, appearance=adventurer_look(self._weather_seed(), member))
        return opponent

    def _interrupt_for_arena(self, *, reason="arena"):
        world = self.world
        if realm := self.shared_world:
            if expedition := realm.following(self) or realm.expeditions.get(self._surface_claimant()):
                realm.end(expedition)
        if self.pastime and self.pastime.get("social_contact"):
            self._finish_social_contact(self.pastime, "interrupted")
        if self.pastime and self.pastime["action"] in {CARDS_ACTION, "meet"}:
            if peer := self._conversation_actor(self.pastime.get("speaker_id")):
                activity = peer.pastime
                if activity and activity["action"] == self.pastime["action"] and (
                        activity.get("game") == self.pastime.get("game")
                        and activity.get("speaker_id") in {self._social_actor_id(), self._surface_actor}):
                    peer.pastime = None
        if dialogue := self._conversation():
            self.finished_dialogue = dialogue["seq"]
        if thread := self._surface_host.conversations.get(self.active_conversation):
            self._close_thread(thread)
        self.possession.stop(reason)
        self.possession.hunt_run = world.rage = None
        if fight := world.combat:
            if fight.enemy_id != "boss":
                world.actors.pop(fight.enemy_id, None)
                self.minds.pop(fight.enemy_id, None)
                self.policies.pop(fight.enemy_id, None)
            for pending in self._combat_learning.values():
                self._learning_discard(pending.row_id)
            self._combat_learning.clear()
            self.combat_selections.clear()
            self.combat_stall.clear()
            world.combat = None
        self._release_surface()
        self.policies["hero"].interrupt()
        self.travel = self.journey = self.route_selection = self.pastime = self.ambush = None
        self.room_ready = self.retreating = False
        if self.rest_until > world.tick:
            duration = self.rest_duration or ceil(world.balance.tavern_rest_seconds / TICK_SECONDS)
            refund = self.rest_paid * min(duration, self.rest_until - world.tick) // max(1, duration)
            world.change_gold(refund, "rest")
            world.record("rest_interrupted", "hero", refund=refund, location=self.location)
        self.rest_until = self.rest_paid = self.rest_duration = self.prayer_until = self.sign_wait_until = 0
        world.pending_sign = self.sign_analysis = None
        world.recovery_end_tick = 0
        world.hero.hp = max(1, world.hero.hp)
        world.set_paused(False, self._behavior_now)
        released = tuple(self.party)
        self._disband_party()
        for member in released:
            solo = self.solo_worlds[member]
            if solo.location in UNDERGROUND:
                solo.location = "guild_gate"
        self.local_goal = self.local_detour = None

    def _transfer_to_arena(self, match):
        if self.world.location != "town" or self.location in UNDERGROUND:
            self.world.return_to_town()
            self._finish_trip(interrupted=True)
        self.arena_charge["arrived"] = True
        self.location = "arena"
        self.world.record("arena_transferred", "hero", match_id=match.id, location="arena")

    def _arena_player_campaigns(self, match):
        realm = self.shared_world
        if realm:
            return {actor: realm.players[actor].campaign for actor in match.players if actor in realm.players}
        return {self._surface_claimant(): self}

    def _arena_spectators(self):
        x, y = POSITIONS.get("arena", (66, 0))
        seed = self._weather_seed()
        rows = []
        for actor, (label, _, _) in NPCS.items():
            if self._npc_job(actor) != "work":
                rows.append({"id": actor, "label": label, "look": npc_look(seed, actor)})
        for villager in VILLAGERS:
            state = self._villager_snapshot(villager)
            if state["routine"] != "work":
                rows.append({"id": villager.id, "label": villager.id, "look": state["look"]})
        for index, row in enumerate(rows[:12]):
            row.update(position=(x - 3 + (index % 6) * 1.2, y + (-4 if index < 6 else 4)), activity="sit")
        return rows[:12]

    def _arena_decision(self, actor_id, facts, actions, *, player, episode_id, round_id):
        if actor_id == "arena-sparring":
            mind = Mind.from_seed(actor_id, self._weather_seed())
        else:
            mind = self._mind("hero" if player else actor_id)
        lessons = mind.combat_lessons.get("arena", ())
        facts["combat_lessons"] = sorted(lessons)
        attacks = facts["attack_damage"]
        if facts["opponent_previous_action"] == "defend":
            attacks = facts["guarded_damage"]
        if facts["hp"] > facts["incoming_damage"] and max(attacks.values()) >= facts["enemy_hp"]:
            actions = (max(attacks, key=attacks.get),)
        elif ("first_aid" in actions and facts["hp"] * 5 <= facts["max_hp"] * 3
                and facts["first_aid_health"] > facts["first_aid_incoming"]):
            actions = ("first_aid",)
        elif conserve_resource(facts, lessons):
            actions = tuple(action for action in actions if action not in attacks or not facts["resource_costs"].get(action))
            facts = {**facts, "attack_damage": {"attack": facts["attack_damage"]["attack"]},
                     "guarded_damage": {"attack": facts["guarded_damage"]["attack"]}}
        observation = mind.observe("arena_combat", "win_arena", facts, actions, ("arena",))
        observation = replace(observation, actor_id="hero" if player else actor_id)
        scores = dict.fromkeys(actions, 0) if len(actions) == 1 else combat_style_scores(observation)
        observation = replace(observation, actions=tuple(scores))
        seed = f"{self.seed}:{episode_id}:{round_id}:{actor_id}"
        if len(actions) > 1 and facts["hp"] > facts["incoming_damage"] * 2:
            facts["spell_variety"] = (seed, mind.traits.bravery, mind.traits.curiosity, mind.outlook.prudence)
        if actor_id == "arena-sparring":
            return sample_action(observation, scores, seed), None
        decision, _, row_id = self._learning_choose(
            observation, choose(observation, scores=scores), scores, episode_id=episode_id,
            policy_kind="combat", variety=(seed, scores))
        return decision.action_id, row_id

    def _advance_arena(self, now):
        world, match = self.world, self.arena_duel
        world.advance(now)
        players = self._arena_player_campaigns(match)
        if set(players) != set(match.players):
            for campaign in players.values():
                campaign._cancel_arena()
            return
        if any(campaign.arena_duel is not match for campaign in players.values()):
            return
        tick = self._surface_tick()
        if match.phase == "search":
            if not self._arena_arrived() and tick >= self._arena_transfer_due():
                self._transfer_to_arena(match)
            if tick >= match.transfer_tick and all(player._arena_arrived() for player in players.values()):
                match.phase = "fight"
                match.next_round_tick = tick + ARENA_ROUND_TICKS
                match.spectators = self._arena_spectators()
        elif tick >= match.next_round_tick:
            match.next_round_tick = tick + ARENA_ROUND_TICKS
            pending = {}

            def decide(actor, facts, actions):
                campaign = players.get(actor, self)
                action, row_id = campaign._arena_decision(actor, facts, actions, player=actor in players,
                                                            episode_id=match.id, round_id=len(match.rounds) + 1)
                if row_id is not None:
                    pending[actor] = (campaign, row_id, facts["hp"], facts["enemy_hp"])
                return action

            facts = match.resolve(decide)
            for actor, (campaign, row_id, hp, enemy_hp) in pending.items():
                rival = match.opponent(actor)["id"]
                outcome = {
                    "hp": facts["hp"][actor] - hp, "seconds": ARENA_ROUND_TICKS * TICK_SECONDS,
                    "damage_dealt": min(enemy_hp, facts["damage"].get(rival, 0)),
                    "resource_spent": facts["resources_spent"].get(actor, 0),
                    "arena_result": ("draw" if match.outcome == "draw" else
                                     "victory" if match.outcome == actor else "defeat" if match.outcome else "ongoing"),
                }
                if spell := facts["spellbook_casts"].get(actor):
                    outcome["spellbook_cast"] = spell
                campaign._learning_settle(row_id, outcome=outcome, defeat=outcome["arena_result"] == "defeat")
                if actor not in players:
                    host = campaign._surface_host
                    host.learning.for_actor(actor).seconds += ARENA_ROUND_TICKS * TICK_SECONDS
                    if self.shared_world:
                        self.shared_world.players[host.shared_actor_id].dirty = True
            for actor, campaign in players.items():
                campaign.arena_metrics["rounds"] += 1
                other = match.opponent(actor)
                keys = {actor: "hero", other["id"]: "arena-opponent"}
                presentation = {key: {keys[who]: value for who, value in facts[key].items()}
                                for key in ("choices", "damage", "care", "hp", "spellbook_casts", "resources_spent")}
                movesets = {keys[fighter["id"]]: fighter["equipment_details"].get("main_hand", {}).get(
                    "visual", {}).get("moveset", "blunt") for fighter in match.fighters}
                event = campaign.world.record("arena_round", "hero", match_id=match.id, round_id=facts["round_id"],
                                      opponent=other["name"], opponent_id=other["id"], movesets=movesets,
                                      spell=[{**cast, "actor": keys[cast["actor"]]} for cast in facts["spell"]],
                                      enemy_defeated=other["id"] in facts["defeated"],
                                      hero_defeated=actor in facts["defeated"], **presentation)
                action = facts["choices"][actor]
                remember_resource(campaign.minds["hero"], f"resource:{event.seq}", "arena", action,
                                  facts["resources_spent"].get(actor), resource_benefit(facts, actor, other["id"]))
            for fighter in match.fighters:
                member = fighter["id"]
                if not fighter["player"] and member != "arena-sparring":
                    action = facts["choices"][member]
                    rival = match.opponent(member)["id"]
                    remember_resource(self._mind(member), f"resource:{match.id}:{facts['round_id']}", "arena", action,
                                      facts["resources_spent"].get(member), resource_benefit(facts, member, rival))
            if match.outcome:
                for campaign in players.values():
                    campaign._finish_arena(match)
        if self.shared_world:
            for actor in players:
                self.shared_world.players[actor].dirty = True

    def _arena_reward(self, match):
        hero = self.world.hero
        gold = 10 + 2 * hero.level
        prize = arena_prize(f"{self.seed}:{match.id}", hero.level, hero.specialization)
        if prize:
            item, rarity = prize["item"], prize["rarity"]
            if not can_add(self.backpack, item):
                properties = roll_properties(item, rarity, seed=f"{self.seed}:{self.next_item_uid}")
                upgrade = self._has_ammunition(item) and self._is_upgrade(item, rarity, property_ids=properties)
                if (index := self._discard_for(item, rarity, upgrade, properties, allow_safe=True)) is not None:
                    dropped = self.backpack.pop(index)
                    self._forget_item(dropped.uid)
            if self._add_pack_item(item, rarity=rarity, scars=("arena_mark",), acquisition="reward", new_scar=True):
                self.arena_metrics["rewards"][rarity] = self.arena_metrics["rewards"].get(rarity, 0) + 1
            else:
                converted = 3 * gear_price(Stack(item, rarity=rarity))
                gold += converted
                prize["converted_gold"] = converted
        self.world.change_gold(gold, "arena")
        return gold, prize

    def _finish_arena(self, match):
        if self.arena_duel is not match:
            return
        actor_id = self._surface_claimant()
        fighter = next(row for row in match.fighters if row["id"] == actor_id)
        opponent = match.opponent(actor_id)
        result = "draw" if match.outcome == "draw" else "victory" if match.outcome == actor_id else "defeat"
        charged_trust = self.arena_charge["trust"]
        self.arena_duel = self.arena_charge = None
        world = self.world
        world.hero.hp = max(1, fighter["actor"]["hp"])
        if not opponent["player"]:
            solo = self._surface_host.solo_worlds.get(opponent["id"])
            if solo:
                solo.world.hero.hp = opponent["actor"]["hp"]
        gold, item = self._arena_reward(match) if result == "victory" else (0, None)
        mind = self.minds["hero"]
        delta = min(5, max(0, charged_trust - 1), 100 - mind.trust) if result == "victory" else 0
        event = world.record("arena_finished", "hero", outcome=result, match_id=match.id, opponent=opponent["name"],
                             opponent_id=opponent["id"], rounds=len(match.rounds), hp=world.hero.hp,
                             gold=gold, prize=item, trust_change=delta, next_location="guild_gate",
                             highlight_round=max(match.rounds, key=lambda facts: sum(facts["damage"].values()))["round_id"])
        finished_at = time() if event.occurred_at_ms is None else event.occurred_at_ms / 1000
        self.arena_ready_at = finished_at + ARENA_COOLDOWN_SECONDS
        tags = ("arena", opponent["id"])
        mind.remember(f"arena:{match.id}", f"arena_{result}", tags, important=True, trust_change=delta)
        if opponent["id"] in ADVENTURERS:
            inverse = {"victory": "defeat", "defeat": "victory", "draw": "draw"}[result]
            self._mind(opponent["id"]).remember(f"arena:{match.id}", f"arena_{inverse}", ("arena", actor_id), important=True)
        self.arena_metrics["outcomes"][result] = self.arena_metrics["outcomes"].get(result, 0) + 1
        self.location = "guild_gate"
        world.sign_ready_tick = world.tick + SIGN_COOLDOWN_TICKS
        return event

    def _cancel_arena(self, match_id=None):
        match, charge = self.arena_duel, self.arena_charge
        if not charge or not (match or match_id):
            return
        arrived = self._arena_arrived()
        self.arena_duel = self.arena_charge = None
        self.world.prana = min(100, self.world.prana + charge["prana"])
        mind = self.minds["hero"]
        mind.trust = min(100, mind.trust + charge["trust"])
        self.world.sign_ready_tick = charge["sign_ready"]
        self.location = "guild_gate" if arrived and charge["location"] in UNDERGROUND else charge["location"]
        self.world.record("arena_cancelled", "hero", match_id=match.id if match else match_id,
                          trust_change=charge["trust"])

    def _inventory_entry(self, stack):
        rarity = item_rarity(stack.item, stack.rarity)
        context = self._gear_display_context() if stack.item in GEAR else None
        row = asdict(stack)
        row.pop("property_ids")
        row.update(rarity=rarity, **describe_item(stack.item, rarity, context=context, scars=stack.scars,
                                                 property_ids=stack.property_ids))
        self._add_set_progress(row)
        if ammo := ammunition_for(stack.item):
            row["ammunition"] = self._ammunition_entry(ammo)
        if stack.item in GEAR:
            row["wearable"] = gear_allowed(stack.item, self.world.hero.specialization)
            row.update(self._item_attachment(stack.uid))
        return row

    def _item_journal_rows(self):
        catalog = journal_catalog()
        rows = []
        for silhouette, entry in self.discovered.items():
            if silhouette in catalog:
                item = entry.get("item", catalog[silhouette]["item"])
                rarity = item_rarity(item, entry.get("rarity"))
                card = describe_item(item, rarity, scars=entry["scars"], property_ids=entry.get("property_ids", ()))
                row = {**catalog[silhouette], **entry, **card, "rarity": rarity, "scars": card.get("scars", []),
                       "origins": [{"id": origin, "name": RECIPE_ORIGINS[origin]["name"]} for origin in entry["origins"]]}
                self._add_set_progress(row)
                row.pop("property_ids", None)
                if place := PLACES.get(entry["first_place"]):
                    row["first_place_name"] = place.label
                rows.append(row)
        return rows

    def _item_card(self, stack):
        rarity = item_rarity(stack.item, stack.rarity)
        detail = {**describe_item(stack.item, rarity, visual=True, context=self._gear_display_context(),
                                  scars=stack.scars, property_ids=stack.property_ids),
                  "item": stack.item, "uid": stack.uid, "rarity": rarity, **self._item_attachment(stack.uid)}
        self._add_set_progress(detail)
        return detail

    def _discover_item(self, stack):
        silhouette = silhouette_for(stack.item)
        if self.solo_adventurer or silhouette is None:
            return
        discovery = None
        if silhouette not in self.discovered:
            self.discovered[silhouette] = {"first_tick": self.world.tick, "first_place": self.location,
                                           "item": stack.item, "rarity": item_rarity(stack.item, stack.rarity),
                                           "origins": [], "scars": [], "property_ids": stack.property_ids}
            self.item_journal_metrics["item_discovered"] += 1
            discovery = self.world.record("item_discovered", "hero", silhouette=silhouette, item=stack.item,
                                          rarity=item_rarity(stack.item, stack.rarity), location=self.location)
        entry = self.discovered[silhouette]
        origin = RECIPE_CATALOG[stack.item].origin
        if origin not in entry["origins"]:
            entry["origins"].append(origin)
        for scar in stack.scars:
            if scar not in entry["scars"]:
                entry["scars"].append(scar)
        return discovery

    def _known_silhouette(self, item):
        return silhouette_for(item) in self.discovered

    def _npc_snapshot(self, actor_id, label, shop, home, speaker):
        state = self._npc_present(actor_id)
        job = "work" if state["routine"] == "work" else "take_break"
        actor = {"id": actor_id, "label": label, "job": job, **state, **npc_identity(actor_id)}
        actor["activity"] = npc_activity(self, actor, speaker)
        injury = self.npc_injuries.get(actor_id)
        if injury and self._surface_tick() < injury["until"]:
            offset = self.world.tick - self._surface_tick()
            actor["injury"] = {**injury, **{key: injury[key] + offset for key in ("attacked", "flee", "until")}}
        look = npc_look(self.shared_world.roster_seed if self.shared_world else self.seed, actor_id)
        if look:
            actor["look"] = look
        return actor

    def _villager_snapshot(self, npc):
        host = self._npc_life_host()
        context = RoutineContext(host._weather_seed(), host._surface_tick(), host._surface_weather()[0])
        state = host.npc_life.get(npc.id) or advance_routine(npc, context, None)
        actor = routine_snapshot(npc, state, context.tick)
        actor["activity"] = {"meal": "sit", "tavern": "sit", "break": "idle", "home": "idle"}.get(
            actor["routine"], actor["routine"])
        return {"id": npc.id, **actor, "look": villager_look(context.seed, npc)}

    def _adventurer_class(self, member):
        solo = self.solo_worlds.get(member)
        return solo.world.hero.specialization if solo else None

    def _adventurer_role(self, member):
        profile = CLASSES.get(self._adventurer_class(member))
        return profile.role if profile else "damage"

    def _adventurer(self, member):
        adventurer = ADVENTURERS[member]
        stock = self.adventurer_stock[member]
        solo = self.solo_worlds.get(member)
        actor = solo.world.hero if solo else None
        pet = stock.get("pet")
        specialization = self._adventurer_class(member)
        profile = CLASSES.get(specialization)
        level = self._adventurer_level(member)
        buff_id = PARTY_ABILITIES.get(specialization)
        buff = EFFECTS.get(buff_id)
        details = solo._equipped_details() if solo else {}
        outfit = details.get("outfit", {}).get("visual", {})
        if specialization == "class_healer" and outfit.get("shape") == "robe":
            outfit["style"] = "healer"
        waiting = not any(stock.get(key) for key in ("outing", "return_to_board", "night_social"))
        outing = None
        if solo and member not in self.party:
            outing = outing_snapshot(solo, () if self.shared_world else tuple(ADVENTURERS))
        if self.shared_world and (leader := self.shared_world.hired_by(member)) and leader is not self:
            outing = self.shared_world.hired_outing(self, leader, member)
            waiting = False
            activity = party_activity(leader)
        elif member in self.party:
            activity = party_activity(self)
        else:
            activity = hero_activity(solo) if solo else "idle"
        return {"id": member, "name": adventurer.name, "role": ROLE_LABELS[self._adventurer_role(member)],
                "god_name": PATRON_NAMES[PATRONS[member]],
                "class": profile.name if profile else None, "class_icon": profile.icon if profile else None,
                "class_color": profile.name_color if profile else None,
                "gender": adventurer.gender, "level": level,
                "xp": stock.get("level_xp", 0), "next_level_xp": next_level_xp(level),
                "hire_price": self._hire_fee(), "earned_xp": stock.get("xp", 0),
                "gold": stock["gold"], "hp": actor.hp if actor else 100,
                "max_hp": actor.max_hp if actor else 100,
                "aptitudes": actor.aptitudes.copy() if actor else {},
                "guild_training": actor.guild_training if actor else 0,
                "skill_mastery": {action: skill_rank(experience) for action, experience in actor.skill_experience.items()}
                if actor else {},
                "outing": outing, "guild_waiting": waiting, "activity": activity,
                "appearance": adventurer_look(self.shared_world.roster_seed if self.shared_world else self.seed, member),
                "guild_position": adventurer.position,
                "guild_path": GUILD_INTERIOR.route(adventurer.position, ARRIVALS["guild_board"]),
                "equipment": solo.equipment if solo else STARTER_EQUIPMENT.copy(),
                "equipment_details": details,
                "status_effects": solo._status_snapshots() if solo else [],
                "intoxication": solo.world.intoxication if solo else 0,
                "fatigue": self._night_fatigue(),
                "pet": pet, "pet_skill": PET_SKILLS.get(pet), "pet_rank": stock.get("pet_rank", 0),
                "buff": {"id": buff_id, "name": buff.name, "description": buff.description,
                         "icon": buff.icon} if buff else None}

    def _adventurer_level(self, member):
        return self.adventurer_stock[member]["level"]

    def _expedition_level(self, *, fortress=False, floor=1):
        levels = [self.world.hero.level, *(self._adventurer_level(member) for member in self.party)]
        level = ceil((sum(levels) / len(levels) * 3 + max(levels)) / 4)
        low, high = FORTRESS_FLOOR_BANDS[floor - 1] if fortress else (ARCHIVE_MIN_LEVEL, ARCHIVE_MAX_LEVEL)
        return min(high, max(low, level))

    def _archive_level_eligible(self):
        return ARCHIVE_MIN_LEVEL <= self.world.hero.level <= ARCHIVE_MAX_LEVEL

    def _cellar_level_eligible(self):
        return CELLAR_MIN_LEVEL <= self.world.hero.level <= CELLAR_MAX_LEVEL

    def _fortress_parts(self):
        return sum(self.local_quests.get(key) == "rewarded" for key in FORTRESS_QUESTS)

    def _fortress_level_eligible(self):
        return not self.solo_adventurer and FORTRESS_MIN_LEVEL <= self.world.hero.level <= FORTRESS_MAX_LEVEL

    def _fortress_can_enter(self):
        return self._fortress_level_eligible() and self._fortress_parts() == len(FORTRESS_QUESTS)

    def _fortress_pending(self):
        return self._fortress_can_enter() and self._fortress_floor_eligible(self.fortress_progress + 1)

    def _fortress_floor_eligible(self, floor):
        return floor <= len(FORTRESS_FLOOR_BANDS) and self.world.hero.level >= FORTRESS_FLOOR_BANDS[floor - 1][0]

    def prepare_fortress_demo(self):
        """Set up a private demo, then use the regular fortress entrance checks."""
        if self.shared_world or self.solo_adventurer or self.world.combat:
            raise ValueError("Для демо нужен отдельный мир героя вне боя")
        if any(event.kind == "demo_world" for event in self.world.events):
            raise ValueError("Герой уже находится в демо-мире")
        self._prepare_demo_actor()
        hero = self.world.hero
        hero.gold, hero.potions = 200, 10
        self.backpack = [stack for stack in self.backpack if stack.item != "potion"]
        self.backpack.extend(Stack("potion", quantity=min(STACK_LIMIT, hero.potions - offset))
                             for offset in range(0, hero.potions, STACK_LIMIT))
        for key, quest in FORTRESS_QUESTS.items():
            self.local_quests[key] = "rewarded"
            self.fortress_hunt_kills[key] = len(quest.hunt_route) * HUNT_PACK_SIZE
        self.world.apply_status(FORTRESS_KEY_EFFECT, FORTRESS_KEY_EFFECT, "hero")

        # The squad stays inside the demo. Fortress fights still use the ordinary party rules.
        demo_specializations = {"party_klim": "class_healer", "party_vara": "class_knight"}
        self.party = list(demo_specializations)
        for member, specialization in demo_specializations.items():
            solo = independent_campaign(self, member, ADVENTURERS[member])
            if fight := solo.world.combat:
                solo.world.actors.pop(fight.enemy_id, None)
                solo.world.combat = None
            solo.travel = solo.journey = solo.pastime = None
            if not solo.world.hero.specialization:
                solo.world.hero.specialization = specialization
            solo._prepare_demo_actor()
            self.adventurer_stock[member].update(level=FORTRESS_MIN_LEVEL, level_xp=0, potions=3)

        self.travel = self.journey = self.route_selection = None
        self.local_goal = self.local_detour = self.pastime = self.ambush = None
        self.rest_until = self.rest_paid = self.prayer_until = self.sign_wait_until = 0
        self.retreating = False
        self.surface_claims.clear()
        phase = self.world.tick % DAY_CYCLE_TICKS
        if phase >= DAYLIGHT_TICKS - ceil(120 / TICK_SECONDS):
            # An ordinary party retreats at night. Start the private demo at the next dawn.
            self.world.tick += DAY_CYCLE_TICKS - phase
        self.delve_level = self.fortress_progress = 0
        self.fortress_room_kills.clear()
        self.fortress_guard_damage.clear()
        for records in (self.room_kills, self.chests, self.loot, self.occupancies):
            for room in FORTRESS_ROOMS:
                records.pop(room, None)
        self.hunts_since_delve = max(self.hunts_since_delve, SURFACE_HUNTS_BEFORE_DELVE)
        self.location = "fortress_gate"
        self._move("fortress_entry")
        if not self.travel or self.travel.destination != "fortress_entry":
            raise ValueError("Снаряжение или баланс мира не позволяют начать вылазку")
        self.world.record("demo_world", "hero", text="Демонстрационный мир: крепость открыта")

    def _prepare_demo_actor(self):
        from .store import CATALOG_VERSION

        hero = self.world.hero
        # Experience is the remainder in the current level, so level 30 starts at zero.
        hero.max_hp += 5 * (FORTRESS_MIN_LEVEL - hero.level)
        hero.level, hero.xp = FORTRESS_MIN_LEVEL, 0
        hero.hp = hero.max_hp
        hero.aptitudes = allocate_aptitudes(self.minds["hero"], hero.level)
        self.world.recovery_end_tick = 0
        catalog = RECIPE_CATALOG if CATALOG_VERSION >= 2 else CATALOG
        best = {}
        for item, entry in catalog.items():
            if entry.level == 5 and gear_allowed(item, hero.specialization):
                rating = self._gear_rating(item, item_rarity(item), max_durability(item))
                if entry.slot not in best or rating > best[entry.slot][0]:
                    best[entry.slot] = (rating, item)
        for slot, (rating, item) in best.items():
            current = self.equipment[slot]
            if (current and gear_allowed(current, hero.specialization) and self.durability[slot] > 0
                    and self._gear_rating(current, self.equipment_rarity[slot], self.durability[slot]) >= rating):
                continue
            if current:
                self._pack_worn_item(slot)
                self.equipment_scars.pop(slot, None)
            self.equipment[slot] = item
            self.equipment_uid[slot] = self._allocate_item_uid()
            self.equipment_rarity[slot] = item_rarity(item)
            self.equipment_properties[slot] = roll_properties(item, seed=f"{self.seed}:{self.equipment_uid[slot]}")
            self.durability[slot] = self._max_worn_durability(slot)
        if ammo := ammunition_for(self.equipment["main_hand"]):
            self.ammunition[ammo] = max(self.ammunition[ammo], AMMUNITION[ammo].bundle)
        self._sync_equipment_bonuses()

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

    def _surface_stats(self, location, kind=None):
        claim = self._surface_claim(location)
        if claim and "stats" in claim:
            return tuple(claim["stats"])
        baseline, hp, damage = SURFACE_COMBAT[location]
        level = self._surface_level()
        growth = max(0, level - baseline)
        mob = MONSTERS.get(kind or self._enemy_kind(location))
        hp, damage = hp + growth * 2, damage + growth // 4
        if mob:
            return max(level, baseline) + mob.surface_level, hp + mob.surface_hp, damage
        return level, hp, damage

    def _surface_post(self, location):
        generation = self._surface_generation(location)
        if not generation:
            return ENCOUNTERS[location]
        posts = _spawn_posts(location)
        return posts[generation % len(posts)]

    @staticmethod
    def _elite_dungeon(room):
        return room in DUNGEON or room in FORTRESS_ROOMS

    def _enemy_visual_stats(self, location, kind):
        if location in UNDERGROUND:
            level = self._enemy_level(kind, location=location)
            hp, damage = self._underground_stats(location, kind, level)
        elif location in SURFACE_COMBAT:
            level, hp, damage = self._surface_stats(location, kind)
        else:
            level = ENEMY_LEVELS[kind]
            hp, damage = ENEMIES[kind]
        return {"level": level, "hp": hp, "attack": damage, "elite": self._elite_dungeon(location)}

    def _surface_encounters(self):
        hunt = self._key_hunt()
        entries = []
        for location in ENCOUNTERS:
            position = self._surface_post(location)
            claim = self._surface_claim(location)
            hidden = location in self.occupancies and location not in SURFACE_POOLS
            if (hidden and not (claim and "actor" in claim)) or (claim and "respawn" in claim):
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
        sources = sorted((dist(point, post), location, post) for location in ENCOUNTERS
                         if location != "field" and location not in excluded and location not in self.occupancies
                         for post in (self._surface_post(location),))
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
        post = self._surface_post(site)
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
        speed = NIGHT_ESCAPE_SPEED * surface_speed(self._surface_weather()[0])
        duration = max(2, ceil(length / (speed * TICK_SECONDS)))
        tick = world.tick
        self.retreating = True
        self.pastime = None
        self.journey = None
        self.ambush = {"site": site, "destination": destination, "fleeing": True}
        if SURFACE.hostile_clear(self._surface_post(site), point):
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
        if self.possession.hunt_run:
            radius *= 1.5
        site = self._nearby_enemy(point, excluded=excluded, radius=radius)
        if site is None:
            return False
        if night:
            return self._flee_surface(trip.origin, point, site)
        arrival = ARRIVALS[site]
        if not (SURFACE.hostile_clear(point, arrival) and SURFACE.hostile_clear(self._surface_post(site), arrival)):
            return False
        approach = (point, arrival)
        speed = 4.6 * surface_speed(self._surface_weather()[0])
        duration = max(2, ceil(dist(*approach) / (speed * TICK_SECONDS)))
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
        tick = self._surface_tick()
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

    def _record_season_event(self, event):
        record_season(self, ADVENTURERS, event)

    def _advance_season(self):
        synchronize(self, ADVENTURERS, self._surface_tick())

    def _visit_festival(self):
        tick = self._surface_tick()
        festival = festival_at(tick)
        if not festival or self.location != festival.location:
            return
        host = self._npc_life_host()
        host._advance_season()
        actor = self._social_actor_id()
        if actor not in host.honor_board.visitors:
            host.honor_board.visitors.add(actor)
            event = self.world.record("festival_visit", "hero", title=festival.title, location=self.location,
                                      festival=festival.id)
            speaker, line = FESTIVAL_GREETINGS[festival.id]
            self._set_reaction(event, speaker, line)
        day = tick // DAY_CYCLE_TICKS
        if festival.id == "harvest" and self.festival_treat_day != day and "food" not in self.world.status_effects:
            self.festival_treat_day = day
            self.world.apply_life_status("full", "harvest_pie")

    def _festival_quests(self):
        tick = self._surface_tick()
        season = festival_at(tick)
        current = f"festival_{season.id}" if season else None
        for key, quest in FESTIVAL_QUESTS.items():
            status = self.local_quests.get(key)
            if key != current and status == "available":
                self._retire_stale_local_quest(key)
            elif (key == current and status in (None, "rewarded") and self.festival_offers.get(key) != tick // SEASON_TICKS
                  and self.world.hero.level >= quest.level and self.location == quest.office):
                self.festival_offers[key] = tick // SEASON_TICKS
                self._record_local_clue(key, level=self.world.hero.level)
        return FESTIVAL_QUESTS

    def _festival_reserve(self, reserve, tick):
        festival = festival_at(tick)
        return (reserve * 11 + 9) // 10 if festival and festival.id == "fair" else reserve

    def _weather_seed(self):
        return self.shared_world.roster_seed if self.shared_world else self._surface_host.seed

    def _surface_weather(self):
        return weather_for(self._weather_seed(), self._surface_tick())

    @staticmethod
    def _exposed_leg(origin, destination):
        leg = {origin, destination}
        return not (leg in PORTALS or leg & UNDERGROUND or leg == TAVERN_FLOORS or leg <= GUILD_PLACES)

    def _weather_speed(self, origin, destination):
        return surface_speed(self._surface_weather()[0]) if self._exposed_leg(origin, destination) else 1

    def _weather_snapshot(self):
        placement_seed = weather_placement_seed(self._weather_seed())
        if self.travel:
            exposed = self._exposed_leg(self.travel.origin, self.travel.destination)
        else:
            exposed = self.location not in UNDERGROUND and self.location not in WEATHER_INTERIORS
        if not exposed:
            return dict(kind="none", since_tick=None, next_tick=None, placement_seed=placement_seed)
        kind, since_tick, next_tick = self._surface_weather()
        return dict(kind=kind, since_tick=since_tick, next_tick=next_tick, placement_seed=placement_seed)

    def _record_weather_change(self):
        phase = self._surface_tick()
        previous = self._last_weather_phase
        self._last_weather_phase = phase
        if previous is None:
            previous = max(0, phase - 1)
        kind, since_tick, next_tick = self._surface_weather()
        if previous < since_tick:
            earlier_kind = weather_for(self._weather_seed(), since_tick - 1)[0]
            self.world.record("weather_changed", "world", weather=kind, previous=earlier_kind,
                              since_tick=since_tick, next_tick=next_tick)

    def _surface_claim(self, location):
        claim = self._surface_host.surface_claims.get(location)
        tick = self._surface_tick()
        if claim and claim.get("respawn", tick + 1) > tick:
            return claim
        return None

    def _surface_generation(self, location):
        return self._surface_host.surface_claims.get(location, {}).get("generation", 0)

    def _release_surface(self, *, defeated=False, rotate=False):
        claim = self._surface_claim(self.location)
        if claim and claim.get("actor") == self._surface_claimant():
            claims = self._surface_host.surface_claims
            generation = claim.get("generation", 0) + int(rotate and self.location in SURFACE_POOLS)
            if defeated or generation:
                claims[self.location] = {"respawn": self._surface_tick() + (SURFACE_RESPAWN_TICKS if defeated else 0),
                                         "generation": generation}
            else:
                del claims[self.location]

    @staticmethod
    def _dungeon_reward_cap(location):
        if location in CELLAR_ROOMS or location == "old_cellar":
            return CELLAR_MAX_LEVEL + DUNGEON_REWARD_GRACE_LEVELS
        if location in DUNGEON:
            return ARCHIVE_MAX_LEVEL + DUNGEON_REWARD_GRACE_LEVELS
        if floor := FORTRESS_ROOMS.get(location):
            return min(FORTRESS_MAX_LEVEL, FORTRESS_FLOOR_BANDS[floor - 1][1] + DUNGEON_REWARD_GRACE_LEVELS)
        return None

    @staticmethod
    def _reward_area(location):
        if location in CELLAR_ROOMS or location == "old_cellar":
            return "cellar"
        if location in DUNGEON:
            return "archive"
        return "fortress" if location in FORTRESS_ROOMS else "surface"

    def _combat_reward_scale(self, kind):
        if kind == "training":
            return None
        floor = FORTRESS_ROOMS.get(self.location)
        level = FORTRESS_FLOOR_BANDS[floor - 1][0] if floor else self.world.hero.level
        xp, _, gold = reward_multipliers(level, self._reward_area(self.location))
        return (xp, gold) if (xp, gold) != (100, 100) else None

    def _outleveled(self, location):
        cap = self._dungeon_reward_cap(location)
        return cap is not None and self.world.hero.level > cap

    def _npc_life_host(self):
        return self.shared_world.host if self.shared_world else self._surface_host

    def _npc_profile(self, actor):
        _, work, home = NPCS[actor]
        role = "auctioneer" if actor == "auctioneer" else None
        mind = self.minds[actor]
        return Npc(actor, work, home, mind.outlook.sociability, role, mind.confidence - mind.fear)

    def _npc_visitors(self):
        players = ([session.campaign for session in self.shared_world.players.values()]
                   if self.shared_world else [self])
        return [*players, *self.solo_worlds.values()]

    @staticmethod
    def _npc_duty_event(actor, visitors):
        if actor == "physician":
            return any(visitor.location == RECOVERY_DESTINATION and not visitor.travel
                       and visitor.world.hero.hp < visitor.world.hero.max_hp for visitor in visitors)
        if actor == "caretaker":
            return any(visitor.location == "temple" and visitor.prayer_until > visitor.world.tick
                       for visitor in visitors)
        return False

    def _npc_waits_for_quest(self, actor, office, visitors):
        mind = self.minds[actor]
        for visitor in visitors:
            goal = visitor.local_goal
            if (goal not in SURFACE_QUESTS or SURFACE_QUESTS[goal].giver != actor
                    or visitor.local_quests.get(goal) != "objective_complete"):
                continue
            if visitor.location != office and (not visitor.travel or visitor.travel.destination != office):
                continue
            traveler = visitor._social_actor_id()
            if any(episode.outcome == "gave_local_quest" and traveler in episode.tags and goal in episode.tags
                   for episode in mind.recollections((traveler, goal), limit=5, related_only=True)):
                return True
        return False

    def _npc_present(self, actor):
        host = self._npc_life_host()
        tick = host._surface_tick()
        npc = host._npc_profile(actor)
        override = host.npc_jobs.get(actor)
        state = None if override else host.npc_life.get(actor)
        if actor in TAVERN_STAFF and state and (
                state["activity"] != "work" or state["location"] != npc.work or state.get("transition")):
            state = None
        if state is None:
            duty = actor in ON_CALL and self._npc_duty_event(actor, host._npc_visitors())
            context = RoutineContext(host._weather_seed(), tick, host._surface_weather()[0], self.location == npc.work,
                                     duty_event=duty)
            state = advance_routine(npc, context, None,
                                    activity="home" if override == "take_break" else override)
        snapshot = routine_snapshot(npc, state, tick)
        injury = host.npc_injuries.get(actor)
        if injury and actor not in TAVERN_STAFF and injury["flee"] <= tick < injury["until"]:
            snapshot.update(routine="recover", location=RECOVERY_DESTINATION,
                            position=ARRIVALS[RECOVERY_DESTINATION], transition=None)
        return snapshot

    def _npc_job(self, actor):
        return "work" if self._npc_present(actor)["routine"] == "work" else "take_break"

    def _npc_location(self, actor, shop, home):
        return self._npc_present(actor)["location"]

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
                return {key: value for key, value in line.items() if key not in {"_voice", "_thread_context"}} | {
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
                                                                  "shared_meeting", "conversation_turn",
                                                                  "conversation_promise"):
                continue
            if event.kind in {"room_ready", "tavern_full"} and self._npc_job("innkeeper") != "work":
                return None
            if event.kind == "conversation_promise" and not event.details.get("speech"):
                continue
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
                line = {**speech, **npc_identity(actor), "seq": event.seq,
                        "_voice": {**voice, **self._voice_genders(actor)}}
                if thread := self._surface_host.conversations.get(event.details.get("_thread")):
                    line["thread"] = thread.snapshot()
                    seq = event.details.get("_thread_turn", event.seq)
                    index = next((i for i, turn in enumerate(thread.turns) if turn["seq"] == seq), len(thread.turns))
                    turns = thread.turns[max(0, index - 6):index]
                    line["_thread_context"] = {
                        "summary": thread.summary, "topic": thread.topic, "allowed": thread.allowed(index + 1),
                        "turns": [turn["line"] for turn in turns],
                        "speakers": [turn["speaker_name"] for turn in turns], "reminder": thread.reminded,
                        "remaining": thread.narrated < MAX_NARRATED, "location": thread.location,
                        "participants": thread.participants,
                    }
                return line
            return None
        return None

    def _conversation_history(self):
        visitor = self._social_actor_id()
        rows = (thread.snapshot(12) for thread in reversed(self._surface_host.conversations.values())
                if thread.state == "ended" and visitor in thread.pair)
        return list(islice(rows, 4))

    def _conversation_name(self, actor):
        if actor in ADVENTURERS:
            return ADVENTURERS[actor].name
        if self.shared_world and actor in self.shared_world.players:
            return self.shared_world.players[actor].name
        return NPCS[actor][0].split(" · ")[0].split(",")[0] if actor in NPCS else "Герой"

    def _thread_for_event(self, event, speech):
        visitor = self._social_actor_id()
        partner = event.details.get("speaker_id", speech["npc"])
        if partner in {visitor, "hero"} and event.kind == "shared_meeting":
            partner = event.details.get("partner", partner)
        if partner in {visitor, "hero"}:
            return
        name = self._conversation_name(partner)
        participants = [{"id": visitor, "name": self._conversation_name(visitor)}, {"id": partner, "name": name}]
        tick = self._surface_tick()
        threads = self._surface_host.conversations
        social = event.kind in NIGHT_SOCIAL_LOCATIONS or event.kind == "shared_meeting"
        previous_social = next((thread for thread in reversed(threads.values())
                                if visitor in thread.pair and thread.turns
                                and (thread.turns[0]["fact"] in NIGHT_SOCIAL_LOCATIONS
                                     or thread.turns[0]["fact"] == "shared_meeting")), None) if social else None
        recent = []
        if social:
            for past in islice(reversed(self.world.events), 48):
                age = event.tick - past.tick
                if age >= GAME_HOUR_TICKS or previous_social and tick - age <= previous_social.started_tick:
                    break
                if past.seq >= event.seq or past.actor_id not in {visitor, partner, "hero"}:
                    continue
                if past.kind == "loot" and (past.details.get("item") not in GEAR
                                            or previous_social and previous_social.topic == "discovery"):
                    continue
                recent.append(past)
        topic = select_topic(event.kind, (past.kind for past in recent), weather=self._surface_weather()[0], social=social)
        if event.kind == "tavern_chat" and topic == "meal" and previous_social and previous_social.topic == "meal":
            topic = "work"
        subject = label = None
        if topic == "discovery":
            subject = next((past.details.get("item") for past in recent if past.kind == "loot"), None)
            label = ITEM_NAMES.get(subject)
        elif topic == "commission":
            subject = event.details.get("target")
            quest = SURFACE_QUESTS.get(subject) or QUESTS.get(subject)
            label = quest.title if quest else None
        previous = threads.get(self.active_conversation)
        if (previous and previous.location == self.location and previous.pair == tuple(sorted((visitor, partner)))
                and tick - previous.started_tick <= TABLE_SCENE_TICKS and len(previous.turns) < MAX_TURNS
                and (not subject or previous.subject in (None, subject))
                and (previous.topic == topic or previous.shift(topic))):
            thread = previous
        else:
            if previous:
                self._close_thread(previous)
            thread = Conversation(f"{visitor}:{event.seq}", participants, self.location, tick, topic,
                                  subject=subject, subject_label=label)
            if past := previous_exchange(threads, thread):
                thread.reminded = past.summary
                if past.subject_label:
                    thread.reminder_line = f'Помнишь наш разговор про «{past.subject_label}»?'
                elif past.topic in TABLE_LINES:
                    thread.reminder_line = f"В нашу прошлую встречу разговор был {TOPICS[past.topic].lower()}."
            retain(threads, thread)
            self.active_conversation = thread.id
        mentions = tuple(ITEM_NAMES[item] for field in ("item", "weapon", "replacement")
                         if isinstance(item := event.details.get(field), str) and item in ITEM_NAMES)
        if label:
            thread.subject, thread.subject_label = subject, label
            mentions += (label,)
        if topic == "discovery" and subject in GEAR and self._owns_conversation_item(subject):
            peer = self._conversation_actor(partner)
            if not peer or not peer._owns_conversation_item(subject):
                if not any(promise["kind"] == "show" and promise["item"] == subject
                           and promise["recipient"] == partner for _, promise in self._pending_promises()):
                    thread.promise("show", visitor, partner, item=subject)
        thread.add(event.seq, partner, name, speech["line"], event.kind, mentions=mentions)
        event.details["_thread"] = thread.id
        if event.kind == "conversation_turn":
            event.details.setdefault("topic", TOPICS[thread.topic])

    def _close_thread(self, thread):
        if thread.state == "ended":
            return
        thread.close()
        if self.active_conversation == thread.id:
            self.active_conversation = None
        for person in thread.participants:
            actor = person["id"]
            subject = (thread.subject,) if thread.subject else ()
            self._mind(actor).remember(f"conversation:{thread.id}", thread.summary,
                                       (thread.location, thread.topic, *subject, *(p for p in thread.pair if p != actor)),
                                       important=bool(thread.promises) or thread.topic in RECENT_TOPICS | {"commission"})
        if len(thread.turns) > 1 or thread.promises:
            row = thread.snapshot(MAX_TURNS)
            self.world.record("conversation_ended", "hero", thread=row)
            if self.shared_world and thread.turns and thread.turns[0]["fact"] == "shared_meeting":
                for actor in thread.pair:
                    if (session := self.shared_world.players.get(actor)) and session.campaign is not self:
                        session.campaign.world.record("conversation_ended", "hero", thread=row)
                        session.dirty = True

    def _expire_thread(self):
        thread = self._surface_host.conversations.get(self.active_conversation)
        if thread and thread.topic == "route" and self.travel and thread.id == self._route_thread_id():
            return
        if thread and (thread.location != self.location or self.travel or self.world.combat
                       or self._surface_tick() - thread.started_tick >= TABLE_SCENE_TICKS) and not (
                           self.pastime and self.pastime.get("started") is not None
                           and self.pastime["until"] > self.world.tick
                           and self.pastime["action"] in NIGHT_SOCIAL_LOCATIONS and not self.travel
                           and thread.location == self.location and not self.world.combat):
            self._close_thread(thread)

    def _route_thread_id(self):
        return f"{self._social_actor_id()}:route:{self.travel.start_tick}"

    def _advance_route_thread(self):
        trip = self.travel
        if (not trip or not self.party or {trip.origin, trip.destination} in PORTALS
                or self.possession.active or self.world.combat
                or self.world.tick - trip.start_tick <= int(30 / TICK_SECONDS)):
            return
        visitor = self._social_actor_id()
        partner = next((actor for actor in self.party if actor in ADVENTURERS), None)
        if partner is None:
            return
        thread_id = self._route_thread_id()
        history = self._surface_host.conversations
        thread = history.get(thread_id)
        if thread is None:
            people = [{"id": actor, "name": self._conversation_name(actor)} for actor in (visitor, partner)]
            subject = self.local_goal if self.local_quests.get(self.local_goal) == "accepted" else None
            label = SURFACE_QUESTS[subject].title if subject else None
            thread = Conversation(thread_id, people, trip.origin, self._surface_tick(), "route",
                                  subject=subject, subject_label=label)
            retain(history, thread)
            self.active_conversation = thread_id
        elapsed = self._surface_tick() - thread.started_tick
        turn = len(thread.turns)
        if thread.state != "open" or turn >= len(ROUTE_LINES) or elapsed < turn * int(8 / TICK_SECONDS):
            return
        person = thread.participants[turn % 2]
        speaker = "hero" if person["id"] == visitor else partner
        line = ROUTE_LINES[turn]
        if thread.subject_label:
            if turn == 0:
                line = f'По дороге обсудим поручение «{thread.subject_label}».'
            elif turn == 1:
                line = "Дойдём до места и сверим приметы с тем, что нам рассказали."
        event = self.world.record("conversation_turn", speaker, topic=TOPICS[thread.topic], _thread=thread.id,
                                  speech={"npc": speaker, "speaker": person["name"], "line": line,
                                          "location": self.location})
        mentions = (thread.subject_label,) if turn == 0 and thread.subject_label else ()
        thread.add(event.seq, person["id"], person["name"], line, event.kind, mentions=mentions)

    def _route_dialogue(self):
        if not self.travel or self.world.combat:
            return None
        thread = self._surface_host.conversations.get(self._route_thread_id())
        if not thread or not thread.turns:
            return None
        for event in reversed(self.world.events):
            if self.world.tick - event.tick >= int(7 / TICK_SECONDS):
                return None
            if event.details.get("_thread") == thread.id:
                return {**event.details["speech"], "seq": event.seq, "thread": thread.snapshot()}
        return None

    def _advance_table_thread(self):
        activity = self.pastime
        if (not activity or not activity.get("night") or activity["action"] not in NIGHT_SOCIAL_LOCATIONS
                or not self._available_to_talk() or self.location != activity["target"]
                or activity.get("started") is None):
            return
        thread = self._surface_host.conversations.get(self.active_conversation)
        if (not thread or not thread.turns or thread.location != self.location
                or thread.turns[0]["fact"] != activity["action"]
                or len(thread.turns) >= 3):
            return
        interval = int(8 / TICK_SECONDS)
        if self.world.tick >= activity["until"] or self.world.tick - activity["started"] < interval * len(thread.turns):
            return
        person = thread.participants[len(thread.turns) - 1]
        actor, name = person["id"], person["name"]
        speaker = "hero" if actor == self._social_actor_id() else actor
        if not self._speaker_nearby(speaker):
            return
        line = TABLE_LINES[thread.topic][len(thread.turns) - 1]
        if thread.topic == "discovery" and thread.subject in GEAR and len(thread.turns) == 1:
            line = f'Мне попалась вещь «{ITEM_NAMES[thread.subject]}». Теперь думаю, где её опробовать.'
        elif thread.reminder_line and len(thread.turns) == 1:
            line = thread.reminder_line
        elif len(thread.turns) == 2 and thread.turns[1]["fact"] == "conversation_recall":
            line = "Помню. Расскажи, что случилось с тех пор."
        event = self.world.record("conversation_turn", speaker, topic=TOPICS[thread.topic],
                                  speech={"npc": speaker, "speaker": name, "line": line,
                                          "location": self.location}, _thread=thread.id)
        event.details["_voice"] = self._voice_context(speaker, event)
        fact = "conversation_recall" if line == thread.reminder_line else event.kind
        thread.add(event.seq, actor, name, line, fact)

    def _conversation_actor(self, actor):
        if actor == self._social_actor_id():
            return self
        if self.shared_world and actor in self.shared_world.players:
            return self.shared_world.players[actor].campaign
        return self._surface_host.solo_worlds.get(actor)

    def _owns_conversation_item(self, item):
        if item in self.equipment.values() or count(self.backpack, item):
            return True
        market = self._surface_host.market_auction
        actor = self._social_actor_id()
        return any(lot.seller == actor and lot.stack.item == item
                   for lot in (*market.pending, *market.lots, *market.claims))

    def _pending_promises(self):
        actor = self._social_actor_id()
        for thread in self._surface_host.conversations.values():
            for promise in thread.promises:
                if promise["owner"] == actor and promise["state"] == "pending":
                    yield thread, promise

    def _promise_treat(self, partner, encounter):
        visitor = self._social_actor_id()
        if any(promise["kind"] == "treat" and promise["recipient"] == partner
               for _, promise in self._pending_promises()):
            return
        identifier = f"{visitor}:support:{encounter}:{partner}"
        history = self._surface_host.conversations
        if identifier in history:
            return
        people = [{"id": actor, "name": self._conversation_name(actor)} for actor in (visitor, partner)]
        thread = Conversation(identifier, people, "tavern", self._surface_tick(), "support")
        thread.promise("treat", visitor, partner)
        retain(history, thread)
        self._close_thread(thread)

    def _promise_result(self, thread, promise, state):
        line = thread.settle(promise, state=state)
        if not line:
            return
        owner, recipient = promise["owner"], promise["recipient"]
        event = self.world.record("conversation_promise", "hero", thread=thread.id,
                                  promise_kind=promise["kind"], state=state, owner=owner, recipient=recipient,
                                  line=line)
        delta = {"meet": -3, "treat": -2}.get(promise["kind"], 0) if state == "broken" else 2
        mid = f"promise:{thread.id}:{promise['kind']}"
        tags = (thread.topic, thread.location, state, *(tag for tag in (thread.subject,) if tag))
        self._mind(owner).remember(mid, line, (recipient, *tags), important=True)
        self._mind(recipient).remember(mid, line, (owner, *tags), important=True, relations={owner: delta})
        if self._speaker_nearby(recipient) or promise["kind"] == "meet":
            event.details["speech"] = {"npc": "hero", "speaker": self._conversation_name(owner),
                                       "location": self.location, "line": line}

    def _check_conversation_promises(self):
        tick = self._surface_tick()
        for thread, promise in self._pending_promises():
            if thread.state != "ended":
                continue
            kind, peer, item = (promise[key] for key in ("kind", "recipient", "item"))
            nearby = self._available_to_talk() and self._speaker_nearby(peer)
            if kind == "meet":
                if tick // DAY_CYCLE_TICKS > promise["due"] // DAY_CYCLE_TICKS:
                    self._promise_result(thread, promise, "broken")
                elif tick >= promise["due"] and nearby and self.location == thread.location and not self.pastime:
                    other = self._conversation_actor(peer)
                    if other and (other.pastime or other.rest_until):
                        continue
                    for participant, partner in ((self, peer), (other, self._social_actor_id())):
                        if participant:
                            participant.pastime = {"action": "meet", "target": thread.location,
                                                  "until": participant.world.tick + TABLE_SCENE_TICKS,
                                                  "speaker_id": partner, "night": True}
                    self._promise_result(thread, promise, "fulfilled")
            elif kind == "show":
                if not self._owns_conversation_item(item):
                    self._promise_result(thread, promise, "broken")
                elif nearby and item in self.equipment.values():
                    self._promise_result(thread, promise, "fulfilled")
            elif nearby and self.location == "tavern" and self._npc_at_office("tavern_server", "tavern"):
                paid = self.world.hero.gold >= TAVERN_DRINK_COST
                if paid:
                    self.world.change_gold(-TAVERN_DRINK_COST, "leisure")
                self._promise_result(thread, promise, "fulfilled" if paid else "broken")

    def _seek_conversation_meeting(self):
        if self.pastime or PLACES[self.location].zone not in SAFE_ZONES:
            return False
        tick, actor = self._surface_tick(), self._social_actor_id()
        for thread in reversed(self._surface_host.conversations.values()):
            if actor not in thread.pair:
                continue
            for promise in thread.promises:
                due = promise["due"]
                if (promise["kind"] == "meet" and promise["state"] == "pending"
                        and due <= tick < (due // DAY_CYCLE_TICKS + 1) * DAY_CYCLE_TICKS
                        and self._conversation_actor(next(person for person in thread.pair if person != actor))):
                    if self.location != thread.location:
                        self._move(thread.location)
                    return True
        return False

    def _dialogue_line(self, event, *, advance_rotation=False):
        if event.kind in ("local_quest_accepted", "local_quest_reward"):
            quest = SURFACE_QUESTS[event.details["target"]]
            if (self.location != quest.office or not self._speaker_nearby(quest.giver)
                    or not self._surface_host._npc_at_office(quest.giver, quest.office)):
                return None
            line = quest.accepted_line if event.kind == "local_quest_accepted" else quest.reward_line
            return {"npc": quest.giver, "location": quest.office, "speaker": NPCS[quest.giver][0],
                    **npc_identity(quest.giver),
                    "line": match_hero_gender(line, self._visitor_gender())}
        npc = DIALOGUE_EVENTS.get(event.kind)
        lines = NPC_LINES[event.kind]
        if event.details.get("silent_turn_in"):
            return None
        if event.kind in {"tavern_chat", "tavern_drink"} and self.location == "tavern":
            companion = event.details.get("speaker_id")
            if not companion and not self._surface_host._npc_at_office(npc, "tavern"):
                companion = self._tavern_tablemate()
            if companion:
                npc = companion
                lines = ("Присаживайся, пока место у огня свободно.", "Давно хотелось посидеть и поболтать.")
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
        line = lines[0]
        if len(lines) > 1 and advance_rotation:
            key = f"{npc}:{line}"
            index = self.dialogue_rotation.get(key, 0)
            variants = list(lines)
            Random(f"dialogue-v2:{self.seed}:{key}").shuffle(variants)
            line = variants[index % len(variants)]
            self.dialogue_rotation[key] = (index + 1) % len(variants)
        elif len(lines) > 1:
            line = Random(f"dialogue-v1:{self.seed}:{npc}:{event.seq}").choice(lines)
        return {"npc": npc, "location": self.location, "speaker": speaker,
                **npc_identity(npc),
                "line": match_hero_gender(line, self._visitor_gender())}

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
        holder = self._life_actor(actor_id) or self
        life_facts = [EFFECTS[active.effect_id].name for active in holder.world.status_effects.values()
                      if active.effect_id in VOICE_LINES]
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
        if self.location in {"east_post", "mountain_pass"} and self._beacon_host().beacon_stage == len(BEACON_STAGES):
            tags.add("beacon")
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
            findings = [step.finding for step in quest.evidence if step.place in self.local_evidence.get(target, ())]
            quest_context = {"title": quest.title, "stage": event.kind,
                             **({"findings": findings} if findings else {})}
            if target in BEACON_STORY:
                stage = BEACON_STAGES.index(target)
                if stage:
                    quest_context["previous_finding"] = BEACON_STORY[BEACON_STAGES[stage - 1]].evidence[0].finding
            if event.kind == "local_quest_reward":
                earlier = next((item for item in reversed(self.world.events)
                                if item.seq < event.seq and item.kind == "local_quest_accepted"
                                and item.details.get("quest_id") == event.details.get("quest_id")), None)
                speech = earlier.details.get("speech") if earlier else None
                quest_context["earlier_line"] = (speech or {}).get("line", quest.accepted_line)
        shared = getattr(self, "shared_world", None)
        if shared and (session := shared.players.get(actor_id)):
            state = session.campaign.learning.characters.get("hero")
        else:
            learning_actor = self._learning_actor(actor_id)
            state = self._surface_host.learning.characters.get(learning_actor)
        learned_rules = state.voice_rules() if state else []
        in_settlement = event.kind == "trip_finished" or PLACES[self.location].zone in ("town", "guild")
        festival = festival_at(self._surface_tick()) if in_settlement else None
        return {
            **self._voice_genders(actor_id),
            "weather": event.details.get("weather") or self._weather_snapshot()["kind"],
            **({"settlement": {"name": SETTLEMENT_NAME, "kind": SETTLEMENT_KIND}} if in_settlement else {}),
            **({"festival": festival.title} if festival else {}),
            "traits": asdict(mind.traits),
            **({"quirk": mind.quirk} if not relevance or relevance in tags else {}),
            **({"quest": quest_context} if quest_context else {}),
            "outlook": {**asdict(mind.outlook), "value": PRIORITIES[mind.outlook.priority]},
            "state": {"fear": mind.fear, "confidence": mind.confidence, "divine_trust": mind.trust},
            "toward_other": mind.relationships.get(other, 50) if other else None,
            "preferences": mind.preferences.copy(),
            **({"learned_rules": learned_rules} if learned_rules else {}),
            **({"life_effects": life_facts} if life_facts else {}),
            "memories": [holder._voice_memory(episode) for episode in memories],
        }

    def _voice_memory(self, episode):
        row = {"outcome": episode.outcome, "tags": list(episode.tags)}
        if episode.outcome == "sign_lesson":
            index = episode.event_id - self.world.event_offset - 1
            if (0 <= index < len(self.world.events) and (lesson := self.world.events[index]).kind == "sign_lesson"
                    and lesson.details.get("cause") in SIGN_LESSONS):
                row["lesson"] = SIGN_LESSONS[lesson.details["cause"]][2]
        elif episode.outcome in {"status_applied", "status_removed"}:
            index = episode.event_id - self.world.event_offset - 1
            if 0 <= index < len(self.world.events):
                if conclusion := self.world.events[index].details.get("conclusion"):
                    row["lesson"] = conclusion
        return row

    def _remember_exchange(self, actor_id, partner_id, event_id, outcome, tags=(), *, change=1,
                           partner_change=None, important=False):
        actor, partner = self._mind(actor_id), self._mind(partner_id)
        if actor is partner:
            return
        actor_world = self._life_actor(actor_id)
        partner_world = self._life_actor(partner_id)
        before = actor.relationships.get(partner_id, 50)
        other_before = partner.relationships.get(actor_id, 50)
        actor_change = actor_world._social_change(change) if actor_world and event_id not in actor._seen else change
        other_change = change if partner_change is None else partner_change
        if partner_world and event_id not in partner._seen:
            other_change = partner_world._social_change(other_change)
        actor.remember(event_id, outcome, (partner_id, *tags), important=important, relations={partner_id: actor_change})
        partner.remember(event_id, outcome, (actor_id, *tags), important=important,
                         relations={actor_id: other_change})
        if actor_world:
            actor_world._social_effect(outcome, partner_id, actor.relationships.get(partner_id, 50) - before)
        if partner_world:
            partner_world._social_effect(outcome, actor_id, partner.relationships.get(actor_id, 50) - other_before)

    def _social_effect(self, outcome, partner, regard):
        if regard > 0 and "conversation" in outcome:
            self.world.apply_life_status("good_company", "conversation")
        elif regard < 0 and any(term in outcome for term in ("declin", "broken", "refus")):
            self.life_state["quarrel_partner"] = partner
            self.world.apply_life_status("quarrel", "disagreement")

    def _social_change(self, change):
        if not change:
            return 0
        bonus = self.world.effect_modifier("social")
        change, self.life_state["social_remainder"] = divmod(
            change * (100 + bonus) + self.life_state.get("social_remainder", 0), 100)
        return change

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
        if self.possession.active or self.arena_duel:
            return world._signs.get(request_id)
        previous = world.pending_sign
        hp_before = world.hero.hp
        trust = self.minds["hero"].trust
        fresh = request_id not in world._signs and world.sign_available(trust)
        activity = hero_activity(self) if fresh else None
        event = world.intervene(kind, request_id, now, extra_effects=self._sign_effects(kind),
                                location=self.location, trust=trust)
        if event and event is not previous and event is world.pending_sign:
            self.life_state.pop("break_until", None)
            event.details["hp_before"] = hp_before
            place = PLACES[self.location].label
            verb = match_hero_gender(ACTIVITY.get(activity, "находил{ся|ась}"), self.hero_gender).strip().capitalize()
            event.details["activity_label"] = f"{verb} · {place}"
            event.details["_sign_activity"] = activity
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
            if self.rest_until > world.tick:
                duration = self.rest_duration or int(world.balance.tavern_rest_seconds / TICK_SECONDS)
                remaining = min(duration, self.rest_until - world.tick)
                refund = self.rest_paid * remaining // max(1, duration)
                world.change_gold(refund, "rest")
                event.details["wakeup_line"] = "Ты?.. Во сне?"
                world.record("rest_interrupted", "hero", sign_seq=event.seq, refund=refund, location=self.location)
                self.rest_until = self.rest_paid = self.rest_duration = 0
                world.apply_life_status("broken_sleep", "sign")
                self.sign_wait_until = max(self.sign_wait_until, world.tick + int(2 / TICK_SECONDS))
                if self.pastime and self.pastime["action"] == "tavern_sleep":
                    self.pastime = None
        return event

    def _sign_effects(self, kind):
        world = self.world
        if kind not in ("positive", "negative") or world.recovery_end_tick:
            return {}
        hero = world.hero
        fight = world.combat
        trust = self.minds["hero"].trust
        worn = [slot for slot, item in self.equipment.items() if item]
        names = []
        if kind == "positive":
            if any(self._max_worn_durability(slot) - self.durability[slot] >= 4 for slot in worn):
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
                     self._max_worn_durability(slot) - self.durability[slot] >= 4 if repairing else self.durability[slot] > 4)]
            slot = min(slots, key=lambda key: self.durability[key] / self._max_worn_durability(key))
            before = self.durability[slot]
            amount = scale_divine_effect((7 if repairing else 3) + hero.level, trust)
            capacity = self._max_worn_durability(slot)
            value = min(capacity, before + amount) if repairing else max(1, before - amount)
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
            rng = Random(f"gift-v2:{self.seed}:{world.tick}")
            origin = rng.choice(tuple(RECIPE_ORIGINS))
            item = random_recipe(rng, origin, hero.level, slot=rng.choice(tuple(self.equipment)))
            self._add_pack_item(item, rarity="green", scars=("gift_ribbon",), acquisition="gift")
            return {"item": item, "rarity": "green"}
        if effect == "boon_xp":
            return {"amount": world.award_xp(scale_divine_effect(8, trust))}
        duration = scale_divine_effect(18 + 2 * hero.level, trust)
        self.sign_wait_until = world.tick + duration
        return {"duration_ticks": duration}

    def decide(self, observation):
        action = observation.facts.get("preferred_tactic")
        if action:
            options = decision_options(observation)
            bias = decision_bias(observation.situation, observation.facts)
            if bias.keys() & set(observation.actions):
                scores = prior_scores(observation)
                baseline = max(score - bias.get(option, 0) for option, score in scores.items())
                scores[action] = baseline + 1 + bias.get(action, 0)
                return max(options, key=lambda choice: scores[choice.action_id])
            return next(choice for choice in options if choice.action_id == action)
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

    def _impulse_observation(self, impulse):
        world = self.world
        mind = self.minds["hero"]
        inclination = (mind.traits.curiosity if impulse in ("look", "inspect") else mind.outlook.sociability)
        activity = hero_activity(self)
        if world.hero.hp * 2 < world.hero.max_hp:
            refusal = "tired"
        elif self.travel or activity not in {"idle", "walk", "idle_sit"}:
            refusal = "busy"
        elif mind.outlook.prudence > 75:
            refusal = "principle"
        else:
            refusal = "no_mood"
        accept = world.rng.randrange(100) < max(15, min(90, (2 * mind.trust + inclination) // 3))
        actions = ("impulse_accept", "impulse_busy", "impulse_tired", "impulse_no_mood", "impulse_principle")
        facts = {"impulse": impulse, "location": self.location, "activity": activity,
                 "hp": world.hero.hp, "max_hp": world.hero.max_hp,
                 "hour": int((DAWN_HOUR + self._surface_tick() / GAME_HOUR_TICKS) % 24),
                 "local_impulse_action": "impulse_accept" if accept
                 else f"impulse_{refusal}"}
        return self._observation("hero", "impulse", "answer_impulse", facts, actions, (self.location, impulse))

    def _decide_impulse(self, impulse):
        return self._resolve_impulse_choice(self._impulse_observation(impulse))

    def _resolve_impulse_choice(self, observation, decision=None, provider=None):
        options = decision_options(observation)
        if decision not in options:
            decision, provider = self.decide(observation), None
        if decision not in options:
            return None
        scores = {choice.action_id: 100 if choice == decision else 0 for choice in options} if provider else None
        result, source, _ = self._learning_choose(observation, decision, scores)
        self._record_choice("hero", "impulse", result, source or provider or "local")
        return result

    def _settle_impulse(self, outcome):
        actor = self._learning_actor("hero")
        state = self._surface_host.learning.characters.get(actor)
        if state and state.rows:
            row_id = next(reversed(state.rows))
            if state.rows[row_id]["situation"] == "impulse":
                self._learning_settle((actor, row_id), extra={"impulse_outcome": outcome})

    def _impulse_people(self, point, *, radius=8):
        nearby = []
        for actor, (name, _, _) in NPCS.items():
            state = self._npc_present(actor)
            position = state.get("position")
            if position and dist(point, position) <= radius:
                nearby.append({"id": actor, "kind": "person", "name": name, "position": list(position),
                               "occupation": state.get("routine"), "location": state["location"]})
        return nearby

    def _impulse_inspection(self, target):
        name = target["name"]
        if target["kind"] == "person":
            actor = target["id"]
            regard = self.minds["hero"].relationships.get(actor, 50)
            fact = f"{name}. Отношение героя — {regard} из 100."
            line = "Добрый день. Здесь сегодня всё спокойно?" if regard >= 50 else "Добрый день. Я только мимо."
            return fact, line
        if target["kind"] in ("building", "sign"):
            place = target["id"].removeprefix("notice:")
            inside = [npc[0] for actor, npc in NPCS.items() if npc[1] == place
                      and self._npc_at_office(actor, place)]
            suffix = f' На месте {", ".join(inside)}.' if inside else ""
            return f"{name}.{suffix}", f"Вот и {name}.{suffix}"
        if target["kind"] == "relic":
            return name, "Эти свечи оставляют здесь после возвращения домой."
        return name, f"Поближе видно лучше. {name}."

    def _impulse_reply(self, target, line):
        actor = target["id"]
        if self._speaker_nearby(actor):
            speech = {"npc": actor, "speaker": target["name"], "line": line,
                      "location": self.location, "continue": "Продолжить"}
            event = self.world.record("conversation_turn", actor, speech=speech, location=self.location)
            self._thread_for_event(event, speech)

    @staticmethod
    def _impulse_drink_cost():
        return TAVERN_DRINK_COST

    def _impulse_mark_tracks(self, site):
        self.possession.tracks.add(site)
        self._discover_local_evidence()

    def _impulse_chest_hint(self, site, chest):
        mimic = (site not in FORTRESS_SUPPLY_ROOMS and chest["state"] != "open"
                 and Random(f"{self.seed}:{self.delve_id}:{site}").randrange(4) == 0)
        return "сундук дышит" if mimic else "обычный сундук"

    def _impulse_elite_hint(self, site):
        kind = self._enemy_kind(site)
        if kind in ELITE_SKILLS:
            return "элита сотрясает землю" if ELITE_SKILLS[kind][0] == "quake" else "элита умеет восстанавливаться"
        return None

    def _impulse_local_rumor(self, site):
        on_post = [npc[0] for actor, npc in NPCS.items() if npc[1] == site and self._npc_at_office(actor, site)]
        if on_post:
            return f'на месте {", ".join(on_post)}'
        if site == "smithy":
            return "у кузнеца есть новое снаряжение"
        if site == "market":
            return "на рынке есть боеприпасы"
        return None

    def _observation(self, actor_id, situation, goal, facts, actions, tags):
        mind = self._mind(actor_id)
        if situation in WEATHER_DECISIONS:
            facts = {**facts, "weather": self._decision_weather()}
        if situation in {"outing", "guild_cards", "pastime", "auction_bid"}:
            if festival := festival_at(self._surface_tick()):
                facts = {**facts, "festival": festival.id}
        if self.solo_adventurer and situation in {"outing", "pastime"}:
            host = self._npc_life_host()
            scores = host.honor_board.points
            own = scores.get(self._social_actor_id(), 0)
            gap = scores.get(host._social_actor_id(), 0) - own
            if gap or own:
                facts = {**facts, "honor_gap": gap}
        if actor_id == "hero" and self.sign_rules:
            self.sign_rules[:] = [rule for rule in self.sign_rules if rule["expires"] > self.world.tick]
            if self.sign_rules:
                facts = {**facts, "sign_lessons": tuple(self.sign_rules)}
        holder = self._life_actor(actor_id)
        if holder is not None:
            effects = [status for status in holder._status_snapshots() if status["id"] in LIFE_EFFECTS]
            if effects or holder._life_rule("wounded"):
                active = [{key: row[key] for key in ("id", "tone", "reason", "remaining_ticks")} for row in effects]
                courage = holder.world.effect_modifier("courage") - 8 * holder._life_rule("wounded")
                facts = {**facts, "life_effects": active, "learning_modifier": holder.world.effect_modifier("learning"),
                         "courage_modifier": courage}
        observation = mind.observe(situation, goal, facts, tuple(actions), tags)
        return replace(observation, actor_id=actor_id) if actor_id != mind.actor_id else observation

    @property
    def backstory(self):
        return self.minds["hero"].backstory

    def set_backstory(self, text):
        mind = self.minds["hero"]
        mind.backstory = text
        if priority := backstory_priority(text):
            mind.outlook = replace(mind.outlook, priority=priority)

    def _life_actor(self, actor_id):
        if actor_id == "hero" or actor_id == self._surface_actor:
            return self
        if self.shared_world and (peer := self.shared_world.players.get(actor_id)):
            return peer.campaign
        return self._surface_host.solo_worlds.get(actor_id)

    def _decision_weather(self):
        return "none" if self.location in UNDERGROUND else self._surface_weather()[0]

    def _record_choice(self, actor_id, situation, result, source):
        details = {}
        state = self._surface_host.learning.characters.get(self._learning_actor(actor_id))
        if state and state.rows:
            row = state.rows[next(reversed(state.rows))]
            if (row["tick"] == self._surface_host.world.tick and row["situation"] == situation
                    and result.action_id == row["action"] and (row["delta"] or row["prior_delta"])):
                details = {"prior_action": row["prior_action"], "prior_reason_code": row["reason_code"],
                           "student_delta": row["delta"], "prior_delta": row["prior_delta"]}
        if situation in WEATHER_DECISIONS:
            details["weather"] = self._decision_weather()
        if actor_id == "hero" and self.sign_rules:
            bias = decision_bias(situation, {"hp": self.world.hero.hp, "max_hp": self.world.hero.max_hp,
                                             "sign_lessons": self.sign_rules})
            if result.action_id in bias:
                details["sign_lesson_bonus"] = bias[result.action_id]
        self.world.record("decision", actor_id, situation=situation, action=result.action_id,
                          reason_code=result.reason_code, source=source, **details)

    def _learning_actor(self, actor_id):
        return self._surface_actor if actor_id == "hero" else actor_id

    def _learning_context(self, campaign):
        hero = campaign.world.hero
        equipped = [slot for slot, item in campaign.equipment.items() if item and slot in MAX_DURABILITY]
        durability = sum(campaign.durability.get(slot, 0) for slot in equipped)
        maximum = sum(campaign._max_worn_durability(slot) for slot in equipped)
        contracts = (campaign.quest, campaign.side_quest, campaign.tavern_quest)
        active_quest = any(quest and quest.status == "accepted" for quest in contracts) or campaign.local_goal
        phase = campaign.world.phase_clock or campaign.world
        until_night = max(0, DAYLIGHT_TICKS - phase.tick % DAY_CYCLE_TICKS)
        return {
            "hp": hero.hp, "max_hp": hero.max_hp, "potions": hero.potions, "gold": hero.gold, "level": hero.level,
            "durability_ratio": durability / max(1, maximum), "night": bool(campaign.world.local_night_ticks_left),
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
                         policy_kind=None, variety=None):
        actor = self._learning_actor(observation.actor_id)
        host = self._surface_host
        if actor not in ("hero", *ADVENTURERS) or prior_decision not in decision_options(observation):
            return prior_decision, None, None
        state = host.learning.for_actor(actor)
        holder = host.solo_worlds.get(actor, self)
        tick = host.world.tick
        if scores is None:
            scores = prior_scores(observation)
        social_margin = {"social_partner": 28, "social_reply": 12, "join_party": 6}.get(observation.situation)
        if social_margin is not None and host.learning.enabled:
            best = max(scores.values())
            candidates = {action: score for action, score in scores.items() if best - score <= social_margin}
            variety = (f"{state.identity}:{tick}:{state.sequence}:{episode_id}", candidates)
        elif (observation.situation == "party_combat" and not observation.facts.get("elite_skill")
              and not observation.facts.get("can_finish")
              and observation.facts.get("hp", 100) * 5 > observation.facts.get("max_hp", 100) * 3):
            candidates = {action: score - (4 if action == "assist_guard" else 0)
                          for action, score in scores.items()}
            variety = (f"{state.identity}:{tick}:{state.sequence}:{episode_id}", candidates)
        if policy_kind is None:
            policy_kind = {
                "route": "travel", "surface_route": "travel", "outing": "travel", "quarry_path": "travel",
                "pastime": "pastime", "form_party": "party", "gear_choice": "gear",
            }.get(observation.situation)
        horizon = {"travel": 240, "pastime": 480, "party": DAY_CYCLE_TICKS}.get(policy_kind, 1)
        settle_at = None if policy_kind in {"combat", "social", "gear"} else tick + horizon
        choice, source, row_id = state.choose(
            observation, prior_decision, scores, self._learning_context(holder), enabled=host.learning.enabled,
            epsilon=host.learning.epsilon, explore=explore, episode_id=episode_id, policy_kind=policy_kind,
            tick=tick, measurement=self._learning_measure(actor), settle_at=settle_at, variety=variety,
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
        elif policy_kind == "gear":
            state.rows[row_id]["gear_uid"] = next(row["uid"] for row in observation.facts["candidates"]
                                                 if row["action"] == choice.action_id)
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
        if decision_bias(observation.situation, observation.facts).keys() & set(observation.actions):
            local_actions = None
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
        if not self.world.paused:
            self._advance_life()
        self._refresh_equipment_rules(upcoming_tick=True)
        if guild_wait_target is None:
            self._offer_learning_practice(now)
        self._advance(now, guild_wait_target=guild_wait_target)
        elapsed = self.world.tick - previous_tick
        if elapsed > 0:
            solos = self._surface_host.solo_worlds
            for member in self.party:
                if (solo := solos.get(member)) and solo.world.status_effects:
                    solo.world.tick += elapsed
                    solo.world._tick_status_effects()
        self._refresh_equipment_rules()
        if not self.solo_adventurer and self.world.tick > previous_tick:
            self._record_weather_change()
        if previous_activity and (contact := previous_activity.get("social_contact")) and (
                previous_activity is not self.pastime or not self._speaker_nearby(contact["partner"])):
            self._finish_social_contact(previous_activity, "interrupted")
        new_events = events[previous:]
        self._pack_age(previous_tick)
        defeated = any(event.kind == "defeat" for event in new_events)
        for event in new_events:
            if event.kind in NPC_LINES or event.kind in ("local_quest_accepted", "local_quest_reward"):
                speech = event.details["speech"] = self._dialogue_line(event, advance_rotation=True)
                if speech:
                    speaker = speech["npc"]
                    event.details["_voice"] = self._voice_context(speaker, event)
                    self._thread_for_event(event, speech)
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
        if self.world.tick > previous_tick:
            self._advance_table_thread()
            self._expire_thread()
            self._advance_route_thread()
            if self.world.tick % 16 == 0:
                self._check_conversation_promises()
            if not self.shared_world and self is self._surface_host:
                self._advance_season()
                self._advance_market_auction()
        add_scars(self, new_events)
        if not self.solo_adventurer and self.world.tick > previous_tick:
            self._maybe_weather_remark(new_events)
            self._update_low_prana_trust()
            self.possession.eject_if_low_trust()
        self._update_learning(previous_tick, new_events)
        _trim_events(self.world, HISTORY_LIMIT)

    def _offer_learning_practice(self, now):
        world = self.world
        if (self.arena_duel or self.location not in {"guild_board", "guild_training"} or not self._learning_ready()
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

    def _maybe_weather_remark(self, events):
        if (self.world.combat or self.location in UNDERGROUND or self.location in WEATHER_INTERIORS
                or not any(event.kind in WEATHER_REMARK_SCENES for event in events)
                or self._weather_snapshot()["kind"] == "none"):
            return
        phase = self._surface_tick()
        kind, since, _ = self._surface_weather()
        if self._weather_remark_tick is not None and (
                self._weather_remark_tick >= since or phase - self._weather_remark_tick < GAME_HOUR_TICKS):
            return
        recent = tuple(islice(self._recent_hero_lines(), 4))
        options = tuple(line for line in WEATHER_LINES[kind]
                        if not repeats_dialogue(line, recent, WEATHER_FACTS[kind]))
        if not options:
            return
        self._weather_remark_tick = phase
        event = self.world.record("weather_remark", "hero", weather=kind, location=self.location)
        self._set_reaction(event, "hero", options if len(options) == 2 else options[0])
        event.details["_reaction"]["options"] = list(options)

    def _recent_hero_lines(self):
        for event in reversed(self.world.events):
            for key in ("_generated_speech", "speech", "_reaction"):
                quote = event.details.get(key) or {}
                if quote.get("npc", quote.get("actor")) == "hero" and quote.get("line"):
                    yield quote["line"]
                    break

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
        if self.arena_duel:
            self._advance_arena(now)
            return
        self.possession.advance()
        self._behavior_now = now
        self._collect_sign_analysis()
        self._collect_life_analysis()
        realm = self.shared_world
        if realm and (expedition := realm.following(self)) and realm.follow(self, now, expedition):
            return
        conversation = self._conversation()
        if not conversation:
            self._react_to_sign()
        previous = len(world.events)
        fight = world.combat
        if fight:
            if world.tick == fight.start_tick and world.hero.hp * 3 <= world.hero.max_hp and not world.rage_active:
                self._use_tonic("yarrow_extract")
            self._combat_choices(now)
            fight.movesets = self._round_movesets(fight)
        world.advance(now)
        if not fight and world.local_night_ticks_left and self._resting_in_shelter():
            hp = world.hero.hp
            world.recover_at_night(world.hero)
            if self.location in self.possession.rest_sites and world.hero.hp > hp:
                gained = min(world.hero.max_hp - world.hero.hp, world.hero.hp - hp)
                world.hero.hp += gained
                self.possession.rest_sites.discard(self.location)
                world.record("camp_rest_bonus", "hero", location=self.location, healed=gained)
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
                if world.rage:
                    outcomes = {event.kind for event in round_events}
                    result = "defeat" if "defeat" in outcomes else "victory" if "victory" in outcomes else "escaped"
                    self._finish_impulse_hunt(result)
                self._complete_combat(round_events)
                if fight.enemy_id != "boss":
                    self.minds.pop(fight.enemy_id, None)
                    self.policies.pop(fight.enemy_id, None)
        if not self.solo_adventurer and (not realm or realm.is_host(self)):
            if not realm:
                self._advance_npc_life()
            if not world.night_ticks_left and self._surface_tick() % NPC_SHIFT_TICKS == 0:
                self._train_companion_pets()
        if PLACES[self.location].zone in SAFE_ZONES and (world.tick - self.at_town_since) % 40 == 0:
            self.minds["hero"].recover_in_town()
        if self.party and not world.combat and not self.travel and PLACES[self.location].zone in SAFE_ZONES:
            self._companion_field_treatment()
        if self._recovering_at_hospital():
            if self.hospital_bed is None:
                self._assign_hospital_bed()
        else:
            self.hospital_bed = None
        if conversation or world.combat or world.recovery_end_tick:
            if world.recovery_end_tick:
                self.possession.stop("unavailable")
            return
        if not self.travel and not self.rest_until and self._use_tonic("clear_head"):
            return
        if self.location == "temple" and not self.travel and not self.rest_until:
            if world.tick < self.prayer_until:
                return
            hero = world.hero
            critical = hero.hp * 5 <= hero.max_hp * 2
            wounded = hero.hp * 4 < hero.max_hp * 3
            fortress_recovery = self._fortress_pending() and not hero.gold and self._fortress_needs_recovery()
            first_prayer = bool(self.god_id and not self.first_named_prayer)
            wants_prayer = (first_prayer or critical or fortress_recovery
                            or (self._needs_prana() or wounded) and "prayer_skipped" not in self.occupancies)
            if wants_prayer and world.can_restore_health(hero):
                if self._learning_ready() and not (first_prayer or critical or fortress_recovery) and "prayer_chosen" not in self.occupancies:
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
                if first_prayer or critical or fortress_recovery or "prayer_skipped" not in self.occupancies:
                    self._pray(devotional=first_prayer)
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
        if world.tick < self.life_state.get("break_until", 0):
            return
        if fight or world.tick < self.sign_wait_until:
            return
        if self.possession.hunt_run and self._continue_impulse_hunt(now):
            return
        if self._handle_ambush(now):
            return
        if (self.pastime and self.pastime["action"] == "weather_shelter" and self._run_pastime(now)
                or self._consider_life_response(now)):
            return
        self._stow_empty_weapon()
        self._equip_spare()
        if world.local_night_ticks_left:
            if self.pastime and self.pastime["action"] == CARDS_ACTION and self._run_pastime(now):
                return
            if not self._night_turn_in() and not self._seek_conversation_meeting():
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
        if not too_wounded and self._buy_tonic():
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
                self._trade_trophies()
            elif not self.auction and not self._unload_pack():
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
        if self._consider_weather_shelter() or self._local_work(now):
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
        return ((self.location in NIGHT_SHELTERS or self.location in self.possession.rest_sites) and not self.travel
                and not self.world.combat and not self.world.recovery_end_tick)

    def _remember_life_event(self, event):
        effect_id = event.details["effect_id"]
        reason = event.details.get("reason") or "life"
        category = "weather" if event.details["slot"] == "weather" else "life"
        self.minds["hero"].remember(event.seq, event.kind, (self.location, effect_id, category, reason),
                                    important=effect_id in LIFE_REVIEWS)
        if event.kind == "status_applied" and (line := VOICE_LINES.get(effect_id)):
            event.details["speech"] = {"npc": "hero", "speaker": "Герой", "line": line}
        if event.kind == "status_applied" and effect_id in LIFE_REVIEWS:
            self._review_life_effect(event, effect_id)

    def _review_life_effect(self, event, effect_id):
        world = self.world
        review_after = self.life_state.setdefault("review_after", {})
        if world.tick < review_after.get(effect_id, 0):
            return
        review_after[effect_id] = world.tick + GAME_HOUR_TICKS
        cause, conclusion = LIFE_REVIEWS[effect_id]
        event.details["conclusion"] = conclusion
        event.details.setdefault("speech", {"npc": "hero", "speaker": "Герой", "line": cause})
        self.life_state.setdefault("advice", {})[effect_id] = world.tick + DAY_CYCLE_TICKS
        if self.submit_sign_analysis and effect_id not in self.life_analysis:
            facts = {"review_type": "life", "effect": effect_id, "cause": event.details["reason"],
                     "place": PLACES[self.location].label, "hp": world.hero.hp, "max_hp": world.hero.max_hp,
                     "gender": self.hero_gender, "traits": asdict(self.minds["hero"].traits)}
            future = self.submit_sign_analysis(facts, {"rule": True})
            if future is not None:
                self.life_analysis[effect_id] = (future, event)

    def _collect_life_analysis(self):
        for effect_id, (future, event) in tuple(self.life_analysis.items()):
            if not future.done():
                continue
            del self.life_analysis[effect_id]
            if future.cancelled():
                continue
            try:
                lesson, text, requests = future.result()
            except Exception:
                LOG.exception("Не удалось разобрать состояние героя")
                continue
            event.details["requests"] = requests
            if lesson and not lesson["rule"]:
                self.life_state["advice"].pop(effect_id, None)
                event.details["conclusion"] = "Герой пока не решил, что привело к этому."
            if text:
                event.details["speech"].update(line=text[0], source="deepseek")
                event.details["conclusion"] = text[1]

    def _life_rule(self, effect_id):
        return self.world.tick < self.life_state.get("advice", {}).get(effect_id, 0)

    def _advance_life(self):
        underground = self.location in UNDERGROUND
        exposed = not underground and (self.travel is not None or self.location not in WEATHER_INTERIORS)
        weather = self._surface_weather()[0] if exposed else "none"
        world = self.world
        advance_environment(world, self.life_state, underground=underground, exposed=exposed, weather=weather)
        update_nights(world, self.life_state)
        working = any(quest and quest.status in ("accepted", "objective_complete")
                      for quest in (self.quest, self.side_quest, self.tavern_quest))
        mood = world.status_effects.get("mood")
        just_accepted = self.life_state.pop("purpose_pending", False)
        if working:
            self.life_state.pop("without_quest", None)
            if mood and mood.effect_id == "idle":
                world.remove_status("mood", reason="quest_accepted")
                mood = None
            if just_accepted and not mood and world.tick >= self.life_state.get("purpose_ready_tick", 0):
                world.apply_life_status("purpose", "guild_quest")
                self.life_state["purpose_ready_tick"] = world.tick + int(PURPOSE_COOLDOWN_SECONDS / TICK_SECONDS)
        else:
            since = self.life_state.setdefault("without_quest", world.tick)
            world.remove_status("mood", reason="quest_finished", effects={"purpose"})
            if not mood and world.tick - since >= DAY_CYCLE_TICKS:
                world.apply_life_status("idle", "no_quest")

    def _consider_life_response(self, now):
        world = self.world
        pending = [active for _, active in world.local_status_effects() if active.effect_id in COUNTERACTIONS
                   and self.life_state.get("responses", {}).get(active.effect_id) != active.granted_tick]
        if not pending:
            return False
        safe = PLACES[self.location].zone in SAFE_ZONES and not self.retreating
        can_rest = (safe and world.night_ticks_left >= int(world.balance.tavern_rest_seconds / TICK_SECONDS)
                    and world.hero.gold >= world.balance.tavern_rest_cost)
        eligible = {
            "seek_shelter": self.location not in UNDERGROUND and self.location not in WEATHER_INTERIORS
                and self._surface_weather()[0] in {"rain", "storm"},
            "take_road": bool(self.pastime and self.pastime["action"] in HUNT_ACTIONS),
            "sober_up": safe,
            "get_treated": safe and world.hero.gold >= HOSPITAL_TREATMENT_COST
                and self._surface_host._npc_at_office("physician", RECOVERY_DESTINATION),
            "rest": can_rest or safe and self.location in WEATHER_INTERIORS,
            "sleep": can_rest and world.night_ticks_left >= int(60 / TICK_SECONDS), "no_cards": True,
            "surface_break": self.location in UNDERGROUND and not self.retreating,
            "make_peace": self.location == "guild_board" and self.pastime is None
                and self.life_state.get("quarrel_partner") in ADVENTURERS,
            "take_quest": safe and not world.night_ticks_left,
        }
        phase = self._surface_tick() % DAY_CYCLE_TICKS
        urgent = (any(quest and quest.status == "accepted" for quest in (self.quest, self.side_quest, self.tavern_quest))
                  and 0 <= DAYLIGHT_TICKS - phase < int(60 / TICK_SECONDS))
        committed = (self._group_in_archives() or self.location in FORTRESS_ROOMS and bool(self.party))
        options = {}
        for active in pending:
            if self.life_state.get("deferred_responses", {}).get(active.effect_id) == [active.granted_tick, urgent, committed]:
                continue
            action, weight = COUNTERACTIONS[active.effect_id]
            if active.effect_id == "broken_sleep" and not can_rest:
                continue
            if self._life_rule(active.effect_id):
                weight += 8
            if eligible[action] and (action not in options or weight > options[action][0]):
                options[action] = (weight, active)
        if not options:
            return False
        choice = self._select("hero", "life_response", "recover", {
            "response_weights": {action: counter_weight(weight, urgent) for action, (weight, _) in options.items()},
            "urgent_quest": urgent,
            "continue_score": 45 if urgent or committed else 30,
        }, ("pursue_quest", *options), (self.location,))
        if choice is None or choice.action_id not in options:
            deferred = self.life_state.setdefault("deferred_responses", {})
            for _, active in options.values():
                deferred[active.effect_id] = [active.granted_tick, urgent, committed]
            return False
        action = choice.action_id
        active = options[action][1]
        acted = self._respond_to_life(action, active, now)
        if acted and not (action == "get_treated" and self.travel):
            self.life_state.setdefault("responses", {})[active.effect_id] = active.granted_tick
            world.record("life_response", "hero", effect_id=active.effect_id, action=action, location=self.location,
                         speech={"npc": "hero", "speaker": "Герой", "line": RESPONSE_LINES[action]})
        return acted

    def _respond_to_life(self, action, active, now):
        world = self.world
        if action == "seek_shelter":
            shelters = ("tavern", "guild_board", "temple", RECOVERY_DESTINATION)
            target = min(shelters, key=lambda place: dist(POSITIONS[place], POSITIONS[self.location]))
            until = self._surface_tick() + GAME_HOUR_TICKS
            self.pastime = {"action": "weather_shelter", "target": target, "until": until}
            return self._run_pastime(now)
        if action == "take_road":
            self.pastime = None
        elif action == "sober_up":
            self.life_state["sober_until"] = active.expires_tick
            if active.effect_id == "legless":
                self.rest_until = active.expires_tick
                self.rest_duration = self.rest_until - world.tick
                self.rest_paid = 0
            self.pastime = None
        elif action == "get_treated":
            if self.location != RECOVERY_DESTINATION:
                self._move(RECOVERY_DESTINATION)
                return bool(self.travel)
            self._treat_life(allow_full=True)
        elif action in {"rest", "sleep"}:
            if active.effect_id == "battle_fatigue" and self.location in WEATHER_INTERIORS:
                self.life_state["fights"] = 0
                self.life_state["break_until"] = world.tick + int(20 / TICK_SECONDS)
                world.remove_status("fight", reason="rest", effects={"battle_fatigue"})
                return True
            self.pastime = {"action": "tavern_sleep", "target": "tavern_upper", "until": 0, "night": True,
                            "sleep_seconds": 60 if action == "sleep" else 0}
            return self._book_tavern_room()
        elif action == "surface_break":
            self.retreating = True
        elif action == "make_peace":
            self.pastime = {"action": "guild_chat", "target": "guild_board", "until": 0,
                            "preferred_partner": self.life_state["quarrel_partner"]}
            return self._run_pastime(now)
        elif action == "no_cards":
            self.life_state["no_cards_until"] = world.tick + DAY_CYCLE_TICKS
        elif action == "take_quest":
            if self.location != "guild_board":
                self._move("guild_board")
            else:
                self._guild()
        return True

    def _treat_life(self, *, allow_full=False):
        world = self.world
        healed = world.restore_health(world.hero)
        if not healed and not allow_full:
            return False
        world.change_gold(-HOSPITAL_TREATMENT_COST, "healing")
        world.remove_status("drink", reason="hospital", effects={"hangover"})
        world.apply_life_status("treated", "hospital")
        world.record("hospital_treatment", "physician", healed=healed, cost=HOSPITAL_TREATMENT_COST,
                     location=RECOVERY_DESTINATION)
        return True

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
        report = self._npc_present(actor)
        return NPCS[actor][1] == office and report["routine"] == "work" and report["location"] == office

    def _spend_night(self, now):
        world = self.world
        if PLACES[self.location].zone not in SAFE_ZONES:
            self.pastime = None
            if not self.retreating and self._collect_loot():
                return
            self.retreating = True
            self._move("square")
            return
        if self.location == "tavern_upper" and self.room_ready and self._book_tavern_room():
            return
        if (self._resting_in_shelter() and self._needs_town_treatment()
                and not world.can_restore_health(world.hero)):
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
        elif (next_action in NIGHT_SOCIAL_LOCATIONS or next_action == "meet") and self._run_pastime(now):
            return
        if self.location != "guild_board" and plan_card_visit(self):
            self.pastime = {"action": "guild_chat", "target": "guild_board", "until": 0, "night": True}
            self._run_pastime(now)
            return
        hero = world.hero
        sleep_budget = world.balance.tavern_rest_cost + (2 if self.solo_adventurer else BUY_PRICE["potion"])
        if (self.location in TAVERN_FLOORS
                and leisure.get("last") and not leisure.get("booked")
                and not self._needs_town_treatment()
                and hero.gold >= sleep_budget
                and world.night_ticks_left > int((world.balance.tavern_rest_seconds + 12) / TICK_SECONDS)):
            self.pastime = {"action": "tavern_sleep", "target": "tavern_upper", "until": 0, "night": True}
            if self._book_tavern_room():
                return
        near_dawn = world.night_ticks_left < int(45 / TICK_SECONDS)
        if self.solo_adventurer:
            roster = tuple(ADVENTURERS)
            start = leisure["cycle"] % len(roster)
            tavern = self._surface_actor in (roster[start:] + roster[:start])[::2]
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

    def _advance_npc_life(self):
        tick = self._surface_tick()
        seed = self._weather_seed()
        weather = self._surface_weather()[0]
        visitors = self._npc_visitors()
        present = {visitor.location for visitor in visitors if visitor._available_to_talk()}
        duty = {actor for actor in ON_CALL if self._npc_duty_event(actor, visitors)}
        market = self.market_auction
        festival = festival_at(tick)
        crowd = set()
        hour = (DAWN_HOUR + tick // NPC_HOUR_TICKS) % 24
        if market.lots and 8 <= hour < 18:
            crowd = {npc.id for npc in Random(f"market-crowd:{seed}:{market.session_tick}").sample(VILLAGERS, 3)}
        seated_budget = sum(ROOM_CAPACITY["tavern"]) - 4
        reserved = {actor for actor, state in self.npc_life.items()
                    if ((state.get("transition") or {}).get("to", state["location"]) == "tavern")}
        for npc in (*(self._npc_profile(actor) for actor in NPCS), *VILLAGERS):
            state = self.npc_life.get(npc.id)
            needs = Needs(**state["needs"]) if state else Needs()
            if state:
                previous_activity = "walk" if state["transition"] else state["activity"]
                needs = advance_needs(needs, previous_activity, tick // NPC_HOUR_TICKS - state["hour"])
            waits = npc.id in NPCS and self._npc_waits_for_quest(npc.id, npc.work, visitors)
            context = RoutineContext(seed, tick, weather, npc.work in present, npc.id in duty, needs, waits,
                                     festival.id if festival else None)
            override = self.npc_jobs.get(npc.id)
            if (injury := self.npc_injuries.get(npc.id)) and npc.id not in TAVERN_STAFF:
                if injury["flee"] <= tick < injury["until"]:
                    self.npc_life[npc.id] = {"activity": "recover", "location": RECOVERY_DESTINATION,
                                             "transition": None, "needs": asdict(needs), "hour": tick // NPC_HOUR_TICKS}
                    continue
                if tick < injury["flee"]:
                    continue
            activity = ("home" if override == "take_break" else override
                        or ("market" if npc.id in crowd else npc_routine(npc, context)))
            if activity == "tavern" and npc.id not in reserved and len(reserved) >= seated_budget:
                activity = "home"
            next_state = advance_routine(npc, context, state, activity=activity)
            self.npc_life[npc.id] = next_state
            destination = (next_state.get("transition") or {}).get("to", next_state["location"])
            if destination == "tavern":
                reserved.add(npc.id)
            else:
                reserved.discard(npc.id)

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
        trust_before = self.minds["hero"].trust
        self._remember_sign(sign, kind, tags, choice.interpretation_id, rng)
        self._learn_from_sign(sign, trust_before, choice.interpretation_id)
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
        if self.god_id and self.shared_world and effect in {"heal", "ward", "lightning", "wound"}:
            self.shared_world.witness_sign(self, sign, effect in {"heal", "ward"})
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

    def _learn_from_sign(self, sign, trust_before, interpretation):
        world = self.world
        mind = self.minds["hero"]
        details = sign.details
        quest = next((QUESTS[quest.template].title for quest in (self.quest, self.side_quest, self.tavern_quest)
                      if quest and quest.status in ("accepted", "objective_complete")), None)
        if self.local_goal in SURFACE_QUESTS:
            quest = SURFACE_QUESTS[self.local_goal].title
        facts = {"seq": sign.seq, "kind": details["kind_of_sign"], "effect": details["effect"],
                 "hp_before": details.get("hp_before", world.hero.hp), "max_hp": world.hero.max_hp,
                 "interpretation": interpretation, "activity": details.get("activity_label"),
                 "goal": self.travel.purpose if self.travel else None, "quest": quest,
                 "ticks_until_dawn": world.night_ticks_left,
                 "recent_events": [event.kind for event in world.events[-8:] if event.seq < sign.seq],
                 "traits": asdict(mind.traits), "gender": self.hero_gender,
                 "trust_before": trust_before, "trust_after": mind.trust}
        lesson = authored_lesson(facts)
        episode = world.record("sign_lesson", "hero", sign_seq=sign.seq)
        self._apply_sign_lesson(sign, episode, facts, lesson)
        location = details.get("location") or self.location
        tags = (location, "divine_sign", details.get("_sign_activity") or "idle")
        mind.remember(episode.seq, "sign_lesson", tags, important=True)
        if self.submit_sign_analysis:
            future = self.submit_sign_analysis(facts, lesson)
            if future is not None:
                self.sign_analysis = (future, sign, episode, facts, lesson)

    def _apply_sign_lesson(self, sign, episode, facts, lesson, text=None, *, teacher=False):
        line, conclusion = text if text else authored_text(facts, lesson, seed=self.seed)
        line = match_hero_gender(line, self.hero_gender)
        if wakeup := sign.details.get("wakeup_line"):
            line = f"{wakeup} {line}"
        reconsidered = "source" in episode.details
        episode.details.update(lesson, source="jev" if teacher else "authored")
        speech = {"npc": "hero", "speaker": "Герой", "line": line}
        if text:
            speech["source"] = "deepseek"
        sign.details.update(conclusion=conclusion, reaction_tick=self.world.tick,
                            speech=speech)
        self.sign_rules[:] = [rule for rule in self.sign_rules if rule["expires"] > self.world.tick
                             and rule["sign_seq"] != sign.seq and rule["cause"] != lesson["cause"]]
        expires = sign.tick + DAY_CYCLE_TICKS
        if lesson["rule"] and self.world.tick < expires:
            self.sign_rules.append({**lesson["rule"], "cause": lesson["cause"], "expires": expires, "sign_seq": sign.seq})
        self.sign_rules[:] = self.sign_rules[-3:]
        if not reconsidered and facts.get("kind") == "positive":
            self.world.apply_life_status("sign_relief", "positive_sign")
        elif facts.get("kind") == "negative" and not lesson["fair"]:
            self.world.apply_life_status("sign_sting", "unfair_sign")
        elif reconsidered and facts.get("kind") == "negative":
            self.world.remove_status("faith", reason="reviewed", effects={"sign_sting"})

    def _collect_sign_analysis(self):
        if self.sign_analysis is None or not self.sign_analysis[0].done():
            return
        future, sign, episode, facts, fallback = self.sign_analysis
        self.sign_analysis = None
        sign.details["reaction_tick"] = self.world.tick
        if future.cancelled():
            return
        try:
            lesson, text, requests = future.result()
        except Exception:
            LOG.exception("Не удалось разобрать знак")
            return
        if lesson or text:
            self._apply_sign_lesson(sign, episode, facts, lesson or fallback, text, teacher=bool(lesson))
        episode.details["requests"] = requests

    def _recent_sign_speech(self):
        for sign in reversed(self.world._signs.values()):
            if self.sign_analysis and self.sign_analysis[1] is sign:
                continue
            speech = sign.details.get("speech")
            if speech and self.world.tick - sign.details.get("reaction_tick", sign.tick) < 12 / TICK_SECONDS:
                return {**speech, "seq": sign.seq}
        return None

    def sign_metrics(self):
        lessons = [event.details for event in self.world.events if event.kind == "sign_lesson"]
        return {"total": len(lessons), "causes": dict(Counter(lesson["cause"] for lesson in lessons)),
                "fair_share": sum(lesson["fair"] for lesson in lessons) / len(lessons) if lessons else 0,
                "rules_used": sum(bool(event.details.get("sign_lesson_bonus")) for event in self.world.events),
                "requests": dict(Counter(provider for lesson in lessons for provider in lesson.get("requests", ())))}

    def _combat_moveset(self):
        weapon = self._usable_weapon()
        if recipe := RECIPE_CATALOG.get(weapon):
            return recipe.moveset
        if ammunition_for(weapon):
            return "ranged"
        entry = CATALOG.get(weapon)
        return LEGACY_WEAPON_MOVESETS.get(entry.shape, "blunt") if entry else "blunt"

    def _round_movesets(self, fight):
        movesets = {"hero": self._combat_moveset()}
        for actor in fight.companions:
            campaign = self.solo_worlds.get(actor)
            if campaign is None and self.shared_world:
                if session := self.shared_world.players.get(actor):
                    campaign = session.campaign
            if campaign is not None:
                movesets[actor] = campaign._combat_moveset()
        return movesets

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
            equipment_entry = RECIPE_CATALOG.get(weapon) or CATALOG.get(weapon)
            shape = equipment_entry.shape if equipment_entry else weapon
            facts["role"] = self._adventurer_role(member)
            facts["own_health"] = companion.hp
            facts["own_max_health"] = companion.max_hp
            facts["potions"] = stock["potions"]
            facts["enemy_level"] = enemy.level
            facts["elite_skill"] = world.elite_skill()
            facts["can_finish"] = enemy.hp <= world.attack_damage(world.hero, enemy, "attack") + 3
            facts["resource"] = world.combat_resource(companion, member=member)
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
            costs = world.support_costs(member, companion, actions)
            facts["resource_costs"] = costs
            if resource := facts["resource"]:
                actions = tuple(action for action in actions if costs.get(action, 0) <= resource["current"])
            observation = self._observation(member, "party_combat", "protect_party", facts,
                                            actions, (self.location, visitor, facts["enemy_kind"], *team))
            prior = self.decide(observation)
            if prior in decision_options(observation):
                aid, source, row_id = self._learning_choose(observation, prior, combat_prior(observation, prior),
                                                           episode_id=episode_id, policy_kind="combat")
                self._record_choice(member, "party_combat", aid, source or "provider")
                action = aid.action_id
                if specialization in SPELLBOOKS and member not in fight.rear_line:
                    fight.rear_line.append(member)
                if action == "assist_attack":
                    if ammunition_for(weapon):
                        stock = self.adventurer_stock[member]
                        pet = stock.get("pet")
                        action = "assist_hunt" if pet else "assist_shoot"
                    elif shape in ("staff", "wand", "mage_staff") and "magic" in class_combat_abilities(companion):
                        action = "assist_spell"
                action = world.set_support_spell(member, companion, action, lessons=lessons)
                fight.assistance[member] = action
                if row_id is not None:
                    self._combat_learning[member] = PendingCombatDecision(row_id, round_token, action, False)
                if action == buff_action:
                    buff_available = False
        fight.pet_support = {stock["pet"]: stock["pet_rank"] for member, action in fight.assistance.items()
                             if action == "assist_hunt" and (stock := self.adventurer_stock[member]).get("pet")
                             and stock.get("pet_rank")}
        for member, action in fight.assistance.items():
            if action != "assist_heal":
                continue
            solo = self.solo_worlds.get(member)
            if solo is None and self.shared_world and (session := self.shared_world.players.get(member)):
                solo = session.campaign
            if solo and (healer := solo.world.hero).specialization == "class_healer":
                rank = skill_rank(healer.skill_experience.get("first_aid", 0))
                fight.healer_support[member] = 3 + healer.aptitudes.get("care", 0) // 3 + 2 * rank
        own_pet, rank = self._own_pet()
        if (world.hero.specialization in SPELLBOOKS and "hero" not in fight.rear_line
                and any(member not in fight.rear_line for member in fight.assistance)):
            fight.rear_line.append("hero")
        if own_pet and rank and world.actors[fight.enemy_id].kind != "training":
            fight.pet_support[own_pet] = max(rank, fight.pet_support.get(own_pet, 0))
        if world.local_night_ticks_left and enemy.kind != "training":
            if "hero" not in fight.choices and "flee" in world.combat_options("hero"):
                world.submit("hero", world.combat_token("hero"), "flee", now)
        participants = ("hero",) if enemy.kind == "training" else ("hero", fight.enemy_id)
        for actor_id in participants:
            if actor_id in fight.choices:
                continue
            if actor_id == "hero" and world.rage_active:
                world.submit("hero", world.combat_token("hero"), "attack", now)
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
                      and world.first_aid_health() > world.ability_guard(actor, "first_aid", incoming)):
                    original = ("first_aid",)
                elif "potion" in original and actor.hp * 5 <= actor.max_hp * 3:
                    if world.potion_health(actor) > incoming:
                        original = ("potion",)
                    elif actor.hp > incoming:
                        original = tuple(action for action in original if action != "potion")
                if (blocked_weapon and "flee" in original
                        and actor.hp <= self._retreat_hp() + self._fight_cost(enemy)):
                    original = ("flee",)
                elif (self._group_in_archives() and not world.local_night_ticks_left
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
                facts["resource_costs"] = world.resource_costs(options, incoming=incoming)
                if (ward := world.hero_spell("defend", incoming=incoming)) and "defend" in options:
                    facts["spell_ward"] = ward.power
                if actor.specialization == "class_mage" and fight.previous_actions.get(fight.enemy_id) == "defend":
                    facts["guarded_damage"] = {action: world.attack_damage(actor, enemy, action, True, guarding=True)
                                               for action in options if action in ATTACKS}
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
                variety = None
                available_attacks = facts["attack_damage"]
                if (choice.action_id in available_attacks and len(options) > 1 and not finishing
                        and not blocked_weapon and not self.retreating and not self.world.rage_active
                        and actor.hp > facts["reserve_hp"] + 2 * incoming
                        and (not fight.group_required or fight.assistance)):
                    candidates = combat_style_scores(replace(observation, actions=options))
                    if enemy.kind == "training" or facts["elite_skill"] or choice.action_id == facts["preferred_tactic"]:
                        candidates = {action: score for action, score in candidates.items() if action in ATTACKS}
                    if action := conserve_resource(facts, lessons):
                        candidates = {key: score for key, score in candidates.items()
                                      if key == action or not facts["resource_costs"].get(key)}
                    variety = (f"{self.seed}:{episode_id}:{fight.round_id}:{actor_id}", candidates)
                choice, learning_source, row_id = self._learning_choose(
                    observation, choice, scores, explore=probes, episode_id=episode_id, policy_kind="combat",
                    variety=variety)
                source = learning_source or source
            elif (choice.action_id == "attack" and "defend" in options and not finishing_round
                  and not facts["preferred_tactic"] and not facts["elite_skill"]
                  and facts["previous_action"] == "attack" and actor.hp * 2 > actor.max_hp
                  and facts["previous_damage_taken"] * 5 >= actor.max_hp):
                temperament = facts["temperament"]
                guard = {"presses_a_weak_opponent": -30, "protects_itself_under_pressure": -15,
                         "follows_openings": -23}[temperament]
                action = sample_action(observation, {"attack": 0, "defend": guard},
                                       f"{self.seed}:{episode_id}:{fight.round_id}:{actor_id}")
                if action != choice.action_id:
                    choice = next(option for option in decision_options(observation) if option.action_id == action)
                    source = "personality"
            self._record_choice(actor_id, "combat", choice, source)
            if world.submit(actor_id, world.combat_token(actor_id), choice.action_id, now):
                if (actor_id == "hero" and choice.action_id == "magic" and not finishing and not facts["elite_skill"]
                        and actor.hp > facts["reserve_hp"] + 2 * incoming):
                    mind = self.minds["hero"]
                    fight.spell_variety = (f"{self.seed}:{episode_id}:{fight.round_id}", mind.traits.bravery,
                                           mind.traits.curiosity, mind.outlook.prudence)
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
            if spent := details.get("resources_spent", {}).get(actor_id):
                extra["resource_spent"] = spent
            if spell := details.get("spellbook_casts", {}).get(actor_id):
                extra["spellbook_cast"] = spell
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
        fled = any(event.kind == "round_resolved" and "hero" in event.details.get("escaped", ()) for event in events)
        if self.location != "field" and (won or defeated or fled):
            record_battle(self.world, self.life_state, won=won, defeated=defeated, fled=fled)
        for actor_id, selections in self.combat_selections.items():
            policy = self.policies[actor_id]
            success = (won and not defeated) if actor_id == "hero" else (defeated and not won)
            for selection in selections:
                policy.complete(selection, success=success)
            policy.interrupt()
        self.combat_selections.clear()

    def _victory_act(self, kind):
        traits = self.minds["hero"].traits
        if kind in ELITE_SKILLS or traits.vanity >= 60:
            clip = "cheering_2"
        elif traits.greed >= 60:
            clip = "inspect_loot"
        else:
            previous = next((event.details["gesture"] for event in reversed(self.world.events)
                             if event.kind == "victory_act"), None)
            options = tuple(clip for clip in ("wiping_sweat", "victory_idle", "victory_idle_3")
                            if VICTORY_ACTS[clip][0] != previous)
            clip = Random(f"victory-act:{self.seed}:{self.world.encounters}").choice(options)
        gesture, name = VICTORY_ACTS[clip]
        return {"gesture": gesture, "clip": clip, "name": name}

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
                                    relations=dict.fromkeys(self.party, regard),
                                    courage_modifier=self.world.effect_modifier("courage"))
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
            if outcome in {"covered_hero", "treated_hero"}:
                self._promise_treat(member, encounter)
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
            event.details["location"] = self.location
            if self.location in ENCOUNTERS and (position := self._surface_post(self.location)):
                event.details["enemy_position"] = position
            choices = event.details["choices"]
            if kind != "training":
                self._observe_gear_rules(event, kind)
            if self.shared_world and not self.solo_adventurer:
                self.shared_world.apply_round(self, event)
            if kind != "training":
                learners = {"hero": world.hero, **{member: self.solo_worlds[member].world.hero
                                                    for member in event.details.get("assistance", {})
                                                    if member in self.solo_worlds}}
                damage = {**event.details["damage"], **event.details.get("companion_damage", {})}
                for actor_id, learner in learners.items():
                    action = choices.get(actor_id) or event.details["assistance"].get(actor_id)
                    remember_resource(self._mind(actor_id), f"resource:{self._shared_event_id(event)}", kind, action,
                                      event.details.get("resources_spent", {}).get(actor_id),
                                      resource_benefit(event.details, actor_id, enemy_id))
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
            if event.details.get("potion_used"):
                remove(self.backpack, "potion")
                world.record("potion_used", "hero", hp=world.hero.hp)
                self.minds["hero"].remember(event.seq, "ability", tags, direction="medicine", success=True)
            if choices["hero"] == "first_aid":
                healed = event.details.get("first_aid", 0)
                self._learn_skill(event, "first_aid", tags, success=bool(healed))
                if healed:
                    world.record("first_aid", "hero", healed=healed, care=world.care_visual())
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
                if hero_outcome == "escaped" and 20 * world.hero.hp <= world.hero.max_hp:
                    self._observe_item_omen()
                if self.shared_world and not self.solo_adventurer:
                    self.shared_world.outcome(self, event, hero_outcome)
                self.minds[enemy_id].remember(event.seq, enemy_outcome, ("hero",), important=kind == "boss")
                enemy_escaped = enemy_id in escaped
                clearance = self._accepted_clearance()
                if self.location not in UNDERGROUND:
                    self.occupancies[self.location] = "cleared" if enemy_escaped and clearance else "avoided"
                elif enemy_escaped and ("hero" not in escaped or clearance):
                    if kind == "mimic":
                        if self.location in self.chests:
                            self._leave_chest(self.chests[self.location])
                    else:
                        self._remove_room_enemy()
                if enemy_escaped and kind != "mimic":
                    self._complete_cleared_objectives()
                self.retreating = self.retreating or "hero" in escaped
                self._release_surface(defeated=enemy_escaped)
                if ("hero" in escaped and world.night_ticks_left
                        and self.location in ENCOUNTERS and self.location != "field"):
                    self._flee_surface(self.location, ARRIVALS[self.location], self.location)
        elif event.kind == "victory":
            if kind == "training" and event.details.get("rewards_suppressed"):
                self.world.location = "town"
                return
            self._learn_item_outcome(True, kind)
            if self.location in SURFACE_COMBAT:
                self.hunts_since_cellar = min(self.hunts_since_cellar + 1, SURFACE_HUNTS_BEFORE_CELLAR)
                self.hunts_since_delve = min(self.hunts_since_delve + 1, SURFACE_HUNTS_BEFORE_DELVE)
            enemy_stats = self._enemy_visual_stats(self.location, kind)
            spawn = self._surface_post(self.location) if self.location in ENCOUNTERS else None
            self._release_surface(defeated=True, rotate=True)
            act = self._victory_act(kind) if not self.solo_adventurer and world.hero.hp > 0 else None
            victory_tags = (*tags, act["name"]) if act else tags
            self._remember_combat_outcome(event, "victory", victory_tags, important=kind == "boss")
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
                    self.corpses[enemy_id].update(position=list(hunt[2]), level=level, hp=hp, attack=damage)
                elif self.ambush and self.ambush["site"] == self.location and "to" in self.ambush:
                    self.corpses[enemy_id]["position"] = list(self.ambush["to"])
                elif spawn:
                    self.corpses[enemy_id]["position"] = list(spawn)
            if rewarded:
                if not tamed and kind != "training":
                    self._reward_hidden_stash(event, base_gold=2)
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
                    world.change_gold(bounty, "combat")
                    world.record("hire_hunt_paid", "hero", gold=bounty, location=self.location)
            if kind != "mimic" and self.location != "forest":
                self._complete_cleared_objectives()
                if (self.quest and self.quest.template == self.location
                        and self.location not in CLEARANCE_QUESTS and self.location not in RECOVERY_QUESTS
                        and not self._room_remaining(self.location)):
                    self._complete_quest()
            if (kind == "seal_guard" and self.side_quest and self.side_quest.status == "accepted"):
                if rewarded:
                    self.world.record("quest_token", "hero", quest_id=self.side_quest.quest_id)
                self._complete_quest(self.side_quest)
            floor = FORTRESS_ROOMS.get(self.location)
            if floor and floor > self.fortress_progress and self.location in FORTRESS_GUARD_ROOMS:
                self.fortress_guard_damage.pop(self.location, None)
                self.fortress_progress = floor
                _, xp_multiplier, gold_multiplier = reward_multipliers(FORTRESS_FLOOR_BANDS[floor - 1][0], "fortress")
                reward = (self._party_reward(scale_reward(100 * floor, xp_multiplier),
                                             scale_reward(20 * floor, gold_multiplier), self.party) if rewarded
                          else {"xp": 0, "gold": 0})
                world.record("fortress_floor_cleared", "hero", floor=floor, **reward)
            if act:
                world.record("victory_act", "hero", encounter_id=world.encounters, enemy=enemy_id,
                             victory_seq=event.seq, **act)
        elif event.kind == "defeat":
            if kind != "training":
                self._learn_item_outcome(False, kind)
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

    def _reward_hidden_stash(self, event, *, base_gold):
        hero = self.world.hero
        if hero.specialization != "class_trickster" or hero.hp <= 0:
            return
        gold = base_gold + skill_rank(hero.skill_experience.get("hidden_stash", 0))
        if not self._learn_skill(event, "hidden_stash", (self.location,), success=True):
            return
        self.world.change_gold(gold, "exploration")
        self.world.record("hidden_stash", "hero", gold=gold, location=self.location,
                          source="chest" if event.kind == "chest_opened" else "victory")

    def _learn_skill(self, event, action, tags, *, success, actor_id="hero"):
        mind = self._mind(actor_id)
        event_id = f"skill:{self._shared_event_id(event)}:{action}"
        if event_id in mind._seen:
            return
        actor = self.world.hero if actor_id == "hero" else self.solo_worlds[actor_id].world.hero
        direction = PREFERRED_SKILLS.get(action)
        if action == "first_aid" and actor.specialization == "class_knight":
            direction = "magic"
        mind.remember(event_id, "ability", tags, direction=direction, success=success)
        if success:
            experience = actor.skill_experience.get(action, 0)
            actor.skill_experience[action] = min(MASTERY_THRESHOLDS[-1], experience + 1)
        return True

    def _learn_assistance(self, event, enemy_id, tags):
        for member, action in event.details.get("assistance", {}).items():
            if member not in self.solo_worlds:
                continue
            profile = CLASSES.get(self.solo_worlds[member].world.hero.specialization)
            if action == "assist_heal" and event.details.get("party_healing"):
                self._learn_skill(event, "first_aid", tags, success=True, actor_id=member)
            elif profile and ((action == "assist_spell" and profile.ability == "magic") or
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
        level = self.cellar_level if self.location in CELLAR_ROOMS and self.cellar_level else self.world.hero.level
        return min(CELLAR_MAX_LEVEL, max(CELLAR_MIN_LEVEL, level))

    def _travel_snapshot(self, travel):
        trip = asdict(travel) if travel else None
        if trip:
            leg = {travel.origin, travel.destination}
            trip["portal"] = leg in PORTALS
            if trip["portal"]:
                trip["portal_direction"] = ("exit" if travel.destination not in UNDERGROUND else
                                            "stairs" if leg <= UNDERGROUND else "enter")
            approach = trip.pop("approach")
            bed = trip.pop("tavern_bed")
            if leg == TAVERN_FLOORS:
                trip["path"], trip["heights"] = tavern_stair_route(travel.origin, bed)
            else:
                trip["path"] = () if trip["portal"] else approach or self._travel_path(travel.origin, travel.destination)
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
        compare_routes = destination != "old_cellar" and compare_routes and self._learning_ready()
        if (origin in SURFACE_PLACES and destination in SURFACE_PLACES and (hop != destination or compare_routes)
                and self._start_surface_journey(destination, compare_routes=compare_routes,
                                                fallback_direct=hop == destination)):
            return
        leg = {origin, hop}
        if ((origin == "old_cellar" and hop in CELLAR_ROOMS and not self._cellar_level_eligible())
                or (origin == "dungeon_entry" and leg == PORTAL and not self._archive_level_eligible())
                or (origin == "fortress_gate" and hop == "fortress_entry" and not self._fortress_can_enter())
                or (origin in ("fortress_watch", "fortress_foundry") and leg in PORTALS
                    and (self.fortress_progress < FORTRESS_ROOMS[origin]
                         or not self._fortress_floor_eligible(FORTRESS_ROOMS[hop])))):
            self.world.record("route_blocked", "hero", destination=hop)
            return
        if (origin, hop) in (("dungeon_entry", "dungeon_landing"), ("fortress_gate", "fortress_entry")) and (
                self._redirect_unready_delve(fortress=hop == "fortress_entry")):
            return
        bed = self.rest_bed if leg == TAVERN_FLOORS else None
        path = tavern_stair_route(origin, bed)[0] if bed is not None else self._travel_path(origin, hop)
        if not path:
            if self.route_selection:
                self.policies["hero"].complete(self.route_selection, success=False)
                self.route_selection = None
            self.world.record("route_blocked", "hero", destination=hop)
            return
        duration = 8
        # Preserve the simulation's travel times when the outdoor trail follows a longer road.
        timing_path = path if leg == TAVERN_FLOORS else self._travel_path(origin, hop, follow_roads=False) or path
        if leg not in PORTALS and (len(timing_path) > 2 or origin in GUILD_PLACES or hop in GUILD_PLACES or any(
                PLACES[place].zone in ("outdoors", "dungeon") for place in (origin, hop))):
            tracking = self._key_hunt() and all(PLACES[place].zone in ("outdoors", "guild") for place in leg)
            measured_path = path if tracking else timing_path
            length = sum(dist(a, b) for a, b in zip(measured_path, measured_path[1:]))
            speed = (2.25 if {origin, hop} == TAVERN_FLOORS else
                     FORTRESS_TRACKING_SPEED if tracking else 3.5 if origin in VISITS or hop in VISITS else 4.6)
            duration = max(duration, ceil(length / (speed * TICK_SECONDS)))
        if duration * TICK_SECONDS >= 12 and self._exposed_leg(origin, hop) and not self.retreating:
            self._use_tonic("trail_draught")
        weather_speed = self._weather_speed(origin, hop)
        duration = ceil(duration * self.world.travel_multiplier(weather_speed) / self._impulse_hunt_speed())
        departure = self._departure_details(destination)
        self.travel = Travel(origin, hop, self.world.tick, self.world.tick + duration,
                             reason="impulse_hunt" if self.possession.hunt_run else "",
                             purpose=departure.get("purpose", ""), tavern_bed=bed)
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
            "risk_posts": tuple(self._surface_post(site) for site in ENCOUNTERS if site != "field"),
            "tracking_speed": FORTRESS_TRACKING_SPEED if self._key_hunt() else None,
        }
        self.journey = shortcut = plan_journey(self.location, destination, **options)
        if (self.journey and compare_routes and self._learning_ready()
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
        hero = self.world.hero
        routes = {"explore": shortcut, "familiar_route": road}
        estimates = {
            action: {"destination": PLACES[route.goal].label,
                     "ticks": sum(ceil(leg.ticks / self._weather_speed(leg.origin, leg.destination))
                                  for leg in route.legs),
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
        if leg.ticks * TICK_SECONDS >= 12 and self._exposed_leg(leg.origin, leg.destination) and not self.retreating:
            self._use_tonic("trail_draught")
        weather_speed = self._weather_speed(leg.origin, leg.destination)
        duration = ceil(leg.ticks * world.travel_multiplier(weather_speed) / self._impulse_hunt_speed())
        tick = world.tick
        # Проход мимо места не порождает визит: подход к двери только у остановок и цели.
        approach = with_visits(leg.origin, leg.destination, leg.path)
        departure = self._departure_details(journey.goal)
        if reason := journey.reasons.get(leg.destination):
            departure["purpose"] = reason
        self.travel = Travel(leg.origin, leg.destination, tick, tick + duration, approach, journey=True,
                             reason="impulse_hunt" if self.possession.hunt_run else "",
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
                          start_tick=trip.start_tick,
                          **({"approach": [list(point) for point in trip.approach]} if trip.approach else {}),
                          **({"tavern_bed": trip.tavern_bed} if trip.tavern_bed is not None else {}))
        self._visit_festival()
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
                self.cellar_level = self._cellar_enemy_level()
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
        rng = Random(f"equipment-v2:{self.seed}:{self.delve_id}:{self.world.tick}:{self.location}")
        elite = source in ELITE_SKILLS
        script = GEAR_CONTENT["scripted"]
        first_finds = script["first_finds"]
        scripted = (not self.solo_adventurer and not elite and source not in (None, "chest", "mimic")
                    and self.scripted_finds < len(first_finds))
        starter = source == "training" and scripted and self.world.hero.level <= 2
        first_archive_find = not self.solo_adventurer and self.location in DUNGEON and not self.archive_find
        chance = .09 if source == "training" else self.world.balance.ordinary_gear_drop_percent / 100
        if source and (elite or source in ("chest", "mimic") or starter or rng.random() < chance):
            tier = min(5, level + int(elite and rng.randrange(4) == 0))
            origin = ("archive" if self.location in DUNGEON else "smith" if self.location in FORTRESS_ROOMS
                      else "quarry" if self.location in ("quarry", "quarry_upper")
                      else "tavern" if source == "training" else "forest")
            item = random_recipe(rng, origin, tier, slot=rng.choice(tuple(self.equipment)))
            rarity = roll_rarity(rng.randrange(RARITY_ROLLS), tier)
            if elite:
                minimum_quality = "purple" if source in ("boss", "overseer") else "blue"
                if RARITY_RANK[rarity] < RARITY_RANK[minimum_quality]:
                    rarity = minimum_quality
            elif source == "chest":
                minimum_quality = script["archive_min_rarity"] if first_archive_find else "green"
                if RARITY_RANK[rarity] < RARITY_RANK[minimum_quality]:
                    rarity = minimum_quality
            if first_archive_find and RARITY_RANK[rarity] >= RARITY_RANK[script["archive_min_rarity"]]:
                item = f'{script["archive_find"]}.{RECIPE_CATALOG[item].tier}'
                self.archive_find = True
                self.loot.setdefault(self.location, []).append({"item": item, "rarity": rarity})
            elif scripted:
                item = first_finds[self.scripted_finds]
                self.scripted_finds += 1
                self.loot.setdefault(self.location, []).append({"item": item, "rarity": script["rarity"], "scripted": True})
            else:
                items.append({"item": item, "rarity": rarity})
            hero = self.world.hero
            legendary_roll = Random(f"legendary:{self.seed}:{self.delve_id}:{self.world.tick}:{self.location}:{source}")
            boss = source in ("boss", "overseer", "fortress_castellan")
            chance = .15 if boss else .10 if source == "chest" else .05 if elite else 0.0
            guaranteed = source == "fortress_castellan" and self.location in FORTRESS_ROOMS
            if guaranteed or hero.level >= 50 and legendary_roll.random() < chance:
                prize = (random_set_item(legendary_roll, hero.specialization, prefer_class=True) if guaranteed
                         else legendary_gear(legendary_roll, hero.specialization, origin))
                items.append({"item": prize, "rarity": "gold"})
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
        if self.delve_level or self.cellar_level:
            site = ("old_cellar" if self.cellar_level else "fortress_gate"
                    if "fortress_gate" in self.occupancies else "dungeon_entry")
            self.world.record("delve_finished", "hero", delve_id=self.delve_id, site=site)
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
            self._disband_party()
        self.retreating = False
        self.at_town_since = self.world.tick
        self.pastime = None
        if self.local_goal and abandon_local_goal:
            self.local_goal = self.local_detour = None
            self.next_local_trip = self.world.hero.trips + 1

    def _disband_party(self):
        if not self.party:
            return
        for member in self.party:
            stock = self.adventurer_stock[member]
            if stock.get("pet"):
                stock["pet_expeditions"] = stock.get("pet_expeditions", 0) + 1
            end_hire(self, member, ADVENTURERS[member])
        self.world.record("party_disbanded", "hero")
        self.party.clear()

    def _local_quest_id(self, key):
        if key in self.festival_offers:
            return f"{key}:{self.festival_offers[key]}"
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
        area = "fortress" if key in FORTRESS_QUESTS else Campaign._reward_area(quest.destination)
        _, xp_multiplier, gold_multiplier = reward_multipliers(level, area)
        xp, gold = quest.xp, quest.gold
        if key in REPEATABLE_QUESTS and level >= ARCHIVE_MAX_LEVEL:
            xp, gold = 22 + level, 8 + level // 2
        return scale_reward(xp, xp_multiplier), scale_reward(gold, gold_multiplier)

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
            self.minds["hero"].remember(event.seq, step.finding, (key, step.place), important=True)
            for member in self.party:
                solo = self.solo_worlds.get(member)
                if solo is None or solo.world.hero.hp > 0:
                    self._mind(member).remember(self._shared_event_id(event), step.finding,
                                                (key, step.place, self._social_actor_id()), important=True)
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

    def _post_local_commission(self, preferred=()):
        level = self.world.hero.level
        outstanding = next((key for key in REPEATABLE_QUESTS
                            if self.local_quests.get(key) in ("available", "accepted", "objective_complete")), None)
        if outstanding and (self.local_quests[outstanding] != "available"
                            or self._matches_quest_level(self._local_quest_level(outstanding))):
            return True
        by_giver = {}
        for key in preferred or REPEATABLE_QUESTS:
            quest = REPEATABLE_QUESTS[key]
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

    def _beacon_host(self):
        return self.shared_world.host if self.shared_world else self._surface_host

    def _beacon_work(self):
        stage = self._beacon_host().beacon_stage
        for key in BEACON_STAGES[:stage]:
            self._retire_stale_local_quest(key)
        if stage == len(BEACON_STAGES) or not self.completed_quests:
            return None
        key = BEACON_STAGES[stage]
        quest = BEACON_STORY[key]
        if self.world.hero.level < quest.level:
            return None
        status = self.local_quests.get(key)
        if status not in ("accepted", "objective_complete") and not self._surface_host._npc_at_office(quest.giver, quest.office):
            return None
        if status is None:
            self._record_local_clue(key, level=self.world.hero.level)
        return key

    def _retire_stale_local_quest(self, key):
        if self.local_quests.get(key) in (None, "rewarded"):
            return
        del self.local_quests[key]
        self.local_evidence.pop(key, None)
        self.local_quest_levels.pop(key, None)
        self.local_quest_sources.pop(key, None)
        if self.local_goal == key:
            self.local_goal = self.local_detour = None

    def _local_work(self, now, *, safe_only=False):
        world, hero = self.world, self.world.hero
        adventurer = ADVENTURERS.get(self._surface_actor) if self.solo_adventurer else None
        commissions = adventurer.commissions if adventurer else ()
        festival_quests = self._festival_quests() if self.local_goal is None else FESTIVAL_QUESTS
        if self.local_goal in FESTIVAL_QUESTS and self.local_quests.get(self.local_goal) == "available":
            active = festival_at(self._surface_tick())
            if not active or self.local_goal != f"festival_{active.id}":
                self._retire_stale_local_quest(self.local_goal)
        safe = PLACES[self.location].zone in SAFE_ZONES
        key_hunt = not safe_only and self._fortress_level_eligible() and self._fortress_parts() < len(FORTRESS_QUESTS)
        can_start_beacon = not self.local_goal and safe and not safe_only and not key_hunt and not commissions
        beacon = self._beacon_work() if self.local_goal in BEACON_STORY or can_start_beacon else None
        if (self.local_goal not in BEACON_STORY and self.local_quests.get(self.local_goal) == "available"
                and not self._matches_quest_level(self._local_quest_level(self.local_goal))):
            self.local_goal = self.local_detour = None
        if not self.local_goal:
            commission_cooldown = False
            if not safe or (not key_hunt and not beacon and (not (self.completed_quests or commissions)
                                                            or self.occupancies.get("town_trial") == "pending")):
                return False
            if beacon:
                pool = {beacon: BEACON_STORY[beacon]}
            elif key_hunt:
                for key in FORTRESS_QUESTS:
                    if key not in self.local_quests:
                        self._record_local_clue(key, level=hero.level)
                    elif self.local_quests[key] == "available" and not self._matches_quest_level(self._local_quest_level(key)):
                        self.local_quest_levels[key] = hero.level
                pool = FORTRESS_QUESTS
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
                if not commission_cooldown and not self._post_local_commission(commissions):
                    return True
                pool = LOCAL_QUESTS | COAST_QUESTS | REPEATABLE_QUESTS | festival_quests
            candidates = {}
            for key, quest in pool.items():
                status = self.local_quests.get(key)
                level = self._local_quest_level(key)
                if status in (None, "rewarded") or (status == "available"
                        and (hero.level < quest.level or key not in BEACON_STORY and not self._matches_quest_level(level))):
                    continue
                if key in REPEATABLE_QUESTS and status == "available" and commission_cooldown:
                    continue
                if ((key in NPC_COMMISSIONS or key in BEACON_STORY) and status in ("available", "objective_complete")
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
                                   "outdoors": PLACES[destination].zone == "outdoors" or bool(quest.hunt_route),
                                   "combat_detour": bool(quest.combat_detour or quest.hunt_route),
                                   "new_lead": key not in REPEATABLE_QUESTS}
            if not candidates:
                return False
            # A detour can wait for a fresher hero, but a viable outing cannot be deferred forever.
            can_defer = (not safe_only and not key_hunt and not beacon and self.local_deferrals < 2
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
        if ((key in NPC_COMMISSIONS or key in BEACON_STORY) and status in ("available", "objective_complete")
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
                                            (self._social_actor_id(), key), important=True)
            self.minds["hero"].remember(event.seq, "accepted_local_quest", (quest.giver, key), important=True)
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
        if key in BEACON_STORY:
            if BEACON_STAGES.index(key) != self._beacon_host().beacon_stage:
                self._retire_stale_local_quest(key)
                return
            if self.local_quests.get(key) != "objective_complete" or self._next_local_evidence(key):
                return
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
        reward = self._party_reward(xp, gold, companions, source="quest")
        supplies = key == "quarry_log" and not hero.potions and add(self.backpack, "potion")
        if supplies:
            hero.potions += 1
        event = world.record("local_quest_reward", "hero", target=key, quest_id=quest_id, giver=quest.giver,
                             supplies=bool(supplies), **reward)
        tags = (self._social_actor_id(), key)
        giver = self._mind(quest.giver)
        giver.remember(self._shared_event_id(event), "rewarded_local_quest", tags, important=True)
        for step in quest.evidence:
            if step.place in self.local_evidence.get(key, ()):
                giver.remember(f"quest-evidence:{self._shared_event_id(event)}:{step.place}", step.finding,
                               (*tags, step.place), important=True)
        self.minds["hero"].remember(event.seq, "local_quest_reward", (quest.giver, key), important=True)
        if key in BEACON_STORY:
            self._advance_beacon_story(key)
        if key in REPEATABLE_QUESTS:
            self.commission_cursor += 1
            self._remember_commission(key)
            rng = Random(f"legendary-commission:{self.seed}:{quest_id}:{key}")
            if hero.level >= 50 and level >= 50 and rng.random() < .10:
                item = legendary_gear(rng, hero.specialization, "guild")
                self._equip_acquired_gear(item, "gold", acquisition="loot", event=event)
        elif key in FORTRESS_QUESTS and self._fortress_parts() == len(FORTRESS_QUESTS):
            world.record("fortress_key_assembled", "hero", destination="fortress_gate")
            world.apply_status(FORTRESS_KEY_EFFECT, FORTRESS_KEY_EFFECT, "hero")
        if self.local_goal == key:
            self.local_goal = None
        self.retreating = PLACES[self.location].zone not in SAFE_ZONES
        # Returning from an outdoor turn-in closes the current outing.
        self.next_local_trip = hero.trips + 2 + (self.retreating and key in REPEATABLE_QUESTS)

    def _advance_beacon_story(self, key):
        host = self._beacon_host()
        stage = BEACON_STAGES.index(key)
        if host.beacon_stage != stage:
            return
        host.beacon_stage += 1
        actor = self._social_actor_id()
        name = self._conversation_name(actor)
        details = {"target": key, "stage": host.beacon_stage, "completed": host.beacon_stage == len(BEACON_STAGES),
                   "participant_name": name, "finding": BEACON_STORY[key].evidence[0].finding}
        event_id = f"beacon:{stage}"
        witnesses = (actor, BEACON_STORY[key].giver, *self.party)
        if details["completed"]:
            witnesses = (actor, *NPCS, *ADVENTURERS)
        for participant in witnesses:
            self._mind(participant).remember(event_id, details["finding"], ("beacon", key), important=True)
        self.world.record("beacon_progress", actor, **details)
        if host is not self:
            host.world.record("beacon_progress", actor, **details)
        if self.shared_world:
            for session in self.shared_world.players.values():
                observer = session.campaign
                if observer is not self and observer is not host:
                    observer.world.record("beacon_progress", actor, **details)
                session.dirty = True

    def _consider_weather_shelter(self):
        if (PLACES[self.location].zone not in SAFE_ZONES or self.pastime or self.retreating or self.local_goal
                or any(quest and quest.status in ("accepted", "objective_complete")
                       for quest in (self.quest, self.side_quest, self.tavern_quest))):
            return False
        kind, since, next_tick = self._surface_weather()
        if kind != "storm" or self._weather_departure_considered == since:
            return False
        choice = self._decide_behavior("hero", "weather_departure", "choose_whether_to_travel",
                                       {"location": PLACES[self.location].label},
                                       ("pursue_quest", "take_break"), (self.location,))
        if choice is None:
            return True
        self._weather_departure_considered = since
        if choice.action_id == "pursue_quest":
            return False
        target = "guild_board" if self.location in GUILD_PLACES else "tavern"
        until = min(next_tick, self._surface_tick() + GAME_HOUR_TICKS)
        self.pastime = {"action": "weather_shelter", "target": target, "until": until}
        return self._run_pastime(self._behavior_now)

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
                   and (action != "tavern_meal" or hero.gold >= 3 + BUY_PRICE["potion"] and "food" not in world.status_effects)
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
        if action == "weather_shelter":
            if self._surface_tick() >= until:
                self.pastime = None
                return False
            if self.location != target:
                self._move(target)
            return True
        if target == "old_cellar" and action in HUNT_ACTIONS:
            if self.location in CELLAR_ROOMS:
                self._outside(now)
            elif not self._cellar_level_eligible():
                self.pastime = None
                return False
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
            drinking = world.status_effects.get("drink")
            if (hero.gold < TAVERN_DRINK_COST or world.tick < self.life_state.get("sober_until", 0)
                    or self._life_rule("hangover") and drinking and drinking.level == 2
                    or not world.drink_tavern_beer()):
                self.pastime = None
                return False
            world.change_gold(-TAVERN_DRINK_COST, "leisure")
            event = world.record(action, "hero", cost=TAVERN_DRINK_COST)
        elif action == "tavern_meal":
            if hero.gold < 3:
                self.pastime = None
                return False
            world.change_gold(-3, "leisure")
            world.apply_life_status("full", "tavern_meal")
            event = world.record(action, "hero", location="tavern", cost=3)
        elif action == "tavern_chat":
            partner = self._tavern_tablemate()
            if partner:
                activity["speaker_id"] = partner
            event = world.record(action, "hero", location="tavern", **({"speaker_id": partner} if partner else {}))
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

    def _tavern_tablemate(self):
        visitor = self._social_actor_id()
        candidates = {actor for actor in ADVENTURERS if self._speaker_nearby(actor)}
        if not candidates:
            return None
        last_seen = {}
        for thread in self._surface_host.conversations.values():
            if thread.location == "tavern" and visitor in thread.pair:
                last_seen.update((actor, thread.started_tick) for actor in thread.pair if actor in candidates)
        return min(candidates, key=lambda actor: (last_seen.get(actor, -1), actor))

    def _spend_guild_wait(self, now, destination):
        if self.pastime and self.pastime["action"] == "guild_chat" and self._run_pastime(now):
            return
        if any(partner == self._surface_actor for _, partner in self._guild_conversations()):
            return
        if self.location != destination:
            self._move(destination)
            return
        stock = self._surface_host.adventurer_stock[self._surface_actor]
        if destination == "guild_training":
            self.world.hero.gold = stock["gold"]
            if self._buy_spell_lesson():
                stock["gold"] = self.world.hero.gold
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
        if preferred := activity.get("preferred_partner"):
            partners = {action: member for action, member in partners.items() if member == preferred}
            if not partners:
                return None
        if not partners and "guild_server" not in busy | recent and self._speaker_nearby("guild_server"):
            partners["talk_host"] = "guild_server"
        if not partners:
            return None
        observation = self._observation("hero", "social_partner", "find_tablemate",
                                        {"interlocutors": partners}, tuple(partners), tuple(partners.values()))
        scores = prior_scores(observation)
        prior = choose(observation, scores=scores)
        choice, source, receipt = self._learning_choose(observation, prior, scores,
                                                        explore=tuple(partners), policy_kind="social")
        partner = partners[choice.action_id]
        if source:
            self._record_choice("hero", observation.situation, choice, source)

        reply_receipt = None
        refused = False
        if partner in ADVENTURERS:
            response = self._observation(partner, "social_reply", "answer_tablemate",
                                         {"interlocutor": visitor, "visitor": visitor,
                                          **self._chat_state(partner)},
                                         ("accept_chat", "decline_chat"), (visitor, self.location))
            scores = prior_scores(response)
            prior = choose(response, scores=scores)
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

    def _chat_state(self, actor):
        holder = self._life_actor(actor)
        if holder is None:
            return {"hp": 100, "max_hp": 100, "social_mood": 0, "social_fatigue": 0}
        world = holder.world
        effects = {active.effect_id for active in world.status_effects.values()}
        fatigue = 8 * bool({"sleepless", "battle_fatigue", "broken_sleep", "hangover"} & effects)
        return {"hp": world.hero.hp, "max_hp": world.hero.max_hp,
                "social_mood": world.effect_modifier("social"), "social_fatigue": fatigue}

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
            if not completed or activity.get("night"):
                self._night_leisure()["recent_contact"] = (partner, self._surface_tick() + TABLE_SCENE_TICKS)
            if completed and activity.get("night"):
                thread = self._surface_host.conversations.get((event.details if event else {}).get("_thread"))
                if (thread and min(changes) > 0 and self._conversation_actor(partner)
                        and not any(p["kind"] == "meet" and p["recipient"] == partner
                                    for _, p in self._pending_promises())):
                    start = self._surface_tick() // DAY_CYCLE_TICKS * DAY_CYCLE_TICKS
                    thread.promise("meet", visitor, partner, due=start + DAY_CYCLE_TICKS + DAYLIGHT_TICKS)
        if event:
            event.details["interaction"]["status"] = status
        outcome = {"seconds": max(0, self.world.tick - contact["started"]) * TICK_SECONDS}
        for receipt, change in zip(contact["receipts"], changes):
            extra = {"social": 1. if completed else -.25, "relationship_delta": change}
            self._learning_settle(receipt, outcome=outcome, extra=extra)
        self._learning_finish("pastime", extra={"social": 1. if completed else -.25, "relationship_delta": changes[0]})

    def _accepted_clearance(self):
        if self.location not in CLEARANCE_QUESTS:
            return ()
        return tuple(quest for quest in (self.quest, self.side_quest)
                     if quest and quest.status == "accepted" and quest.template == self.location)

    def _complete_cleared_objectives(self):
        if self.occupancies.get(self.location) == "cleared":
            for quest in self._accepted_clearance():
                self._complete_quest(quest)

    def _complete_quest(self, quest=None):
        quest = quest or self.quest
        if quest and quest.status == "accepted":
            if self._outleveled(quest.template):
                self._expire_quest(quest)
                return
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
        world.apply_life_status("prayer_calm", "prayer")
        event = world.record("prayer", "hero", location=self.location, prana=gain, healed=healed)
        if self.god_id:
            event.details["god_name"] = self.god_name
            if not self.first_named_prayer:
                self.first_named_prayer = True
                self.minds["hero"].remember(f"prayer:{event.seq}", "first_prayer",
                                            (f"god:{self.god_id}", "temple"), important=True)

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

    def _next_spell_lesson(self):
        hero = self.world.hero
        reserve = self.world.balance.tavern_rest_cost
        lesson = next((lesson for lesson in SPELL_LESSONS.get(hero.specialization, ())
                       if lesson.id not in hero.learned_spells and hero.gold >= lesson.cost + reserve
                       and hero.aptitudes.get("magic", 0) >= lesson.magic_required), None)
        if lesson is None and hero.specialization in SPELLBOOKS:
            last = hero.last_spell_lesson_tick
            budget = hero.gold - (2 * reserve + BUY_PRICE["potion"])
            if budget > 0 and (last is None or self.world.tick - last >= DAY_CYCLE_TICKS // 2):
                lesson = study_choice(hero, self.minds["hero"], budget, in_party=bool(self.party))
        return lesson if lesson and self._surface_host._npc_at_office("guild_instructor", "guild_training") else None

    def _buy_spell_lesson(self):
        world = self.world
        if (self.location != "guild_training" or self.travel or world.paused or world.combat
                or self.rest_until or world.recovery_end_tick):
            return False
        lesson = self._next_spell_lesson()
        if lesson is None:
            return False
        world.change_gold(-lesson.cost, "training")
        world.hero.learned_spells.append(lesson.id)
        event = world.record("spell_learned", "hero", spell=lesson.id, skill=lesson.name, cost=lesson.cost)
        self.minds["hero"].remember(f"spell:{self._shared_event_id(event)}", "spell_learned",
                                    ("guild_training", lesson.id), important=True)
        if lesson.id not in SPELL_CATALOGUE:
            self._queue_practice(lesson.action)
        else:
            world.hero.last_spell_lesson_tick = world.tick
        return True

    def _guild_target(self):
        hero = self.world.hero
        if self._own_pet_training_cost() is not None:
            return "guild_kennel"
        if (self._next_lesson() or sum(hero.aptitudes.values()) < hero.level
                or self._class_options() or self._respec_plan() or self._next_spell_lesson()):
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
        self.world.change_gold(-cost, "training")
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
        first_prayer = self.god_id and not self.first_named_prayer
        if (not (self._needs_prana() or first_prayer) or self.location == "temple"
                or ("prayer_skipped" in self.occupancies and not first_prayer)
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
        # Only learned attacks count. They share one cooldown and contribute once per fight.
        strongest = max((world.attack_damage(hero, enemy, action)
                         for action in class_combat_abilities(hero) if action in ATTACKS), default=attack)
        attack_bonus = max(0, strongest - attack)
        rounds = max(1, ceil((enemy.hp - attack_bonus) / attack))
        incoming = world.fatigue_damage_taken(world.hero_damage_taken(world.attack_damage(enemy, hero, "attack")))
        frailty = world.sign_modifier(world.sign_effects, "frailty")
        return rounds * incoming + min(2, rounds) * max(0, frailty)

    def _delve_readiness(self, *, fortress=False):
        hero = self.world.hero
        if fortress:
            floor = min(self.fortress_progress + 1, len(FORTRESS_FLOORS))
            level = self._expedition_level(fortress=True, floor=floor)
            rooms = (FORTRESS_FLOORS[floor - 1][1],)
        else:
            level = self._expedition_level()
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
            level, hp, damage = self._surface_stats(target, kind)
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
        threshold = 75 if self.solo_adventurer or self.world.local_night_ticks_left else 60
        return hero.hp * 100 < hero.max_hp * threshold

    def _town(self):
        hero = self.world.hero
        if self._seek_prayer():
            return
        if self.location == "tavern" and self._tavern_story():
            return
        if self.auction:
            if "id" not in self.auction:
                self.auction = None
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
        if self._needs_replacement() and self._smith():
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
            vocation = None if hero.specialization else starting_vocation(self.seed)
            if sum(hero.aptitudes.values()) < hero.level:
                hero.aptitudes = allocate_aptitudes(self.minds["hero"], hero.level, hero.aptitudes, vocation=vocation)
                world.record("aptitudes_allocated", "hero", aptitudes=hero.aptitudes)
            elif options := self._class_options():
                choice = self._select("hero", "class_choice", "specialize", {**hero.aptitudes, "vocation": vocation}, options)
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
            else:
                self._buy_spell_lesson()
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
        self.world.change_gold(-RESPEC_COST, "training")
        hero.last_respec_at = now
        hero.aptitudes = aptitudes.copy()
        hero.specialization = specialization
        self._stow_incompatible_gear()
        self._queue_practice()
        world.record("class_reset", "hero", previous=previous, action=specialization, cost=RESPEC_COST,
                     aptitudes=hero.aptitudes)
        return True

    def _queue_practice(self, ability=None):
        hero = self.world.hero
        ability = ability or CLASSES[hero.specialization].ability
        self.practice_ability = (ability if ability in class_combat_abilities(hero)
                                 and ability not in self.practiced_abilities else None)

    def _practice_new_ability(self):
        if self.practice_ability and self.practice_ability not in class_combat_abilities(self.world.hero):
            self.practice_ability = None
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
                     and not self._arena_reserved(member)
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
        self.world.change_gold(direction * price, "trade")
        stock["gold"] -= direction * price
        if action == "sell_to_peer":
            details = {"items": [{"item": stack.item, "rarity": item_rarity(stack.item, stack.rarity),
                                   "price": gear_price(stack)} for stack in items]}
        elif items:
            details = {"item": items[0].item, "rarity": items[0].rarity}
        else:
            details = {"item": "potion"}
        event = self.world.record("adventurer_trade", "hero", action=action, partner=ADVENTURERS[member].name,
                                  price=price, speaker_id=member, **details)
        for stack in items:
            self._item_episode(stack, "item_sold", event=event, source=member)
            self._forget_item(stack.uid)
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
            if not required:
                self.occupancies["party_checked"] = "checked"
                return False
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
        roles = {member: self._adventurer_role(member) for member in candidates}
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
        self.world.change_gold(-cost, "hiring")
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
        facts = {"role": self._adventurer_role(member), "target": target, "hire_fee": fee,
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

    def _shared_commissions(self):
        others = [session.campaign for session in self.shared_world.players.values()] if self.shared_world else []
        return [quest for actor in (*others, *self.solo_worlds.values()) if actor is not self
                for quest in (actor.quest, actor.side_quest)
                if quest and quest.status in {"available", "accepted", "objective_complete"}]

    def brief_world(self):
        active = sorted({quest.template for quest in self._shared_commissions() if quest.status == "accepted"})
        self.world.record("guild_briefing", "hero",
                          work_underway=[PLACES[site].label for site in active[:3]],
                          beacon_lit=self._beacon_host().beacon_stage == len(BEACON_STAGES))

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
            if self.god_id and not self.completed_quests:
                busy = {quest.template for quest in self._shared_commissions() if quest.status == "accepted"}
                available = [room for room in available if room not in busy] or available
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
            self.life_state["purpose_pending"] = True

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
        level = quest.level or definition.level
        _, multiplier, _ = reward_multipliers(level, Campaign._reward_area(quest.template))
        return scale_reward(definition.xp + 5 * max(0, level - definition.level), multiplier)

    def _quest_gold(self, quest):
        gold = 18 if quest is self.side_quest else self.world.balance.contract_base_gold + self.guild_rank
        definition = QUESTS[quest.template]
        boost = max(0, (quest.level or definition.level) - definition.level)
        if quest.template in DUNGEON:
            gold += definition.level * 2 + boost * 4
        _, _, multiplier = reward_multipliers(quest.level or definition.level, self._reward_area(quest.template))
        return scale_reward(gold, multiplier)

    def _expire_quest(self, quest):
        quest.status = "expired"
        if quest is self.side_quest:
            self.side_quest = None
        return self.world.record("quest_expired", "hero", quest_id=quest.quest_id, target=quest.template)

    def _reward_quest(self, quest):
        world = self.world
        if self._outleveled(quest.template):
            return self._expire_quest(quest)
        quest.status = "rewarded"
        self.completed_quests += 1
        self.quest_history.append(quest)
        self.quest_history = self.quest_history[-5:]
        reward = self._party_reward(self._quest_xp(quest), self._quest_gold(quest), quest.companions, source="quest")
        event = world.record("quest_reward", "hero", quest_id=quest.quest_id, target=quest.template,
                             location="guild_reception", **reward)
        self._mind("guild_registrar").remember(self._shared_event_id(event), "rewarded_quest",
                                              (self._surface_actor, "guild_reception"))
        return event

    def _party_reward(self, xp, gold, companions, *, source="combat"):
        reward = self.world.distribute_rewards(xp, gold, companions, source=source)
        self._credit_companions(reward, source=source)
        return reward

    def _credit_companions(self, reward, *, source="combat"):
        for member, share in reward.get("shares", {}).items():
            if self.shared_world and member not in ADVENTURERS:
                self.shared_world.credit(member, share, source)
                continue
            solo = self.solo_worlds.get(member)
            if solo:
                share["xp"] = solo.world.adjusted_xp(share["xp"])
            stock = self.adventurer_stock[member]
            stock["xp"] = stock.get("xp", 0) + share["xp"]
            stock["gold"] += share["gold"]
            level = self._adventurer_level(member)
            progress = stock.get("level_xp", 0) + share["xp"]
            while (threshold := next_level_xp(level)) is not None and progress >= threshold:
                progress -= threshold
                level += 1
            stock["level"], stock["level_xp"] = level, progress
            if solo:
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
                self.life_state["purpose_pending"] = True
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
        tavern_available = (night_left >= duration and hero.gold >= cost
                            and (hero.potions or hero.gold >= cost + BUY_PRICE["potion"]))
        host = self._surface_host
        physician_on_duty = host._npc_at_office("physician", RECOVERY_DESTINATION)
        if hero.gold >= HOSPITAL_TREATMENT_COST:
            if self.location == RECOVERY_DESTINATION:
                if physician_on_duty:
                    return self._treat_life()
                if not host.npc_jobs.get("physician") and self._npc_duty_event("physician", (self,)):
                    return True
            elif physician_on_duty and not tavern_available:
                self._move(RECOVERY_DESTINATION)
                return True
        if not tavern_available:
            if self.location != "temple" and ("prayer_skipped" not in self.occupancies or hero.hp * 5 <= hero.max_hp * 2):
                self._move("temple")
                return True
            return False
        return self._book_tavern_room()

    def _bed_guests(self):
        host = self._surface_host
        realm = host.shared_world
        players = (session.campaign for session in realm.players.values()) if realm else (host,)
        return (*players, *host.solo_worlds.values())

    def _recovering_at_hospital(self):
        world = self.world
        return (self.location == RECOVERY_DESTINATION and not self.travel and not world.combat
                and (world.tick < world.recovery_end_tick
                     or (0 < world.hero.hp * 4 <= world.hero.max_hp and world.tick < world.healing_ready_tick)))

    def _assign_hospital_bed(self):
        occupied = {guest.hospital_bed for guest in self._bed_guests() if guest._recovering_at_hospital()}
        free = [slot for slot in range(len(HOSPITAL_BEDS)) if slot not in occupied]
        if free:
            self.hospital_bed = Random(f"hospital-bed:{self.seed}:{self._social_actor_id()}:{self._surface_tick()}").choice(free)

    def _tavern_reservations(self):
        assigned, legacy = {}, []
        for guest in self._bed_guests():
            upstairs = guest.location == "tavern_upper" and not guest.travel
            sleeping = upstairs and guest.rest_until > guest.world.tick
            arriving = (guest.room_ready and guest.world.night_ticks_left
                        and (upstairs or guest.travel and guest.travel.destination == "tavern_upper"))
            if sleeping or (arriving and guest.rest_bed is not None):
                if guest.rest_bed is None:
                    legacy.append(guest)
                else:
                    assigned[guest] = guest.rest_bed
        taken = set(assigned.values())
        old_order = (TAVERN_LEGACY_BED, *(bed for bed in range(len(TAVERN_BED_X)) if bed != TAVERN_LEGACY_BED))
        assigned.update(zip(legacy, (bed for bed in old_order if bed not in taken)))
        return assigned

    def _sleeping_bed(self):
        if self.location == "tavern_upper" and not self.travel and self.rest_until > self.world.tick:
            return self.rest_bed if self.rest_bed is not None else self._tavern_reservations().get(self)
        return None

    def _book_tavern_room(self):
        world = self.world
        hero = world.hero
        if self.travel or self.rest_until:
            return False
        activity = self.pastime or {}
        requested = activity.get("sleep_seconds", 0) if activity.get("action") == "tavern_sleep" else 0
        duration = int(max(world.balance.tavern_rest_seconds, requested) / TICK_SECONDS)
        cost = world.balance.tavern_rest_cost
        if world.night_ticks_left < duration or hero.gold < cost:
            self.room_ready = False
            return False
        if self.location not in TAVERN_FLOORS:
            self._move("tavern")
            return self.travel is not None
        reservations = self._tavern_reservations()
        bed = reservations.get(self)
        leisure = self._night_leisure()
        if bed is None:
            free = [slot for slot in range(len(TAVERN_BED_X)) if slot not in reservations.values()]
            if not free:
                self.room_ready = False
                if self.location == "tavern_upper":
                    self._move("tavern")
                    return True
                if world.tick >= leisure.get("bed_retry_tick", 0):
                    leisure["bed_retry_tick"] = world.tick + int(16 / TICK_SECONDS)
                    world.record("tavern_full", "hero", location="tavern", text=NPC_LINES["tavern_full"][0])
                    return True
                return False
            choices = [slot for slot in free if slot != self.rest_bed] or free
            bed = Random(f"tavern-bed:{self.seed}:{self._social_actor_id()}:{self._surface_tick()}").choice(choices)
        if self.location != "tavern_upper":
            if self.location == "tavern" and not self.room_ready and self._npc_job("innkeeper") == "work":
                self.room_ready = True
                world.record("room_ready", "hero", location=self.location)
                return True
            self.room_ready = True
            self.rest_bed = bed
            self._move("tavern_upper")
            return self.travel is not None
        self.room_ready = False
        self.rest_bed = bed
        self.rest_paid = cost
        self.rest_duration = duration
        world.change_gold(-self.rest_paid, "rest")
        self.rest_until = world.tick + duration
        leisure["booked"] = True
        if self.pastime and self.pastime["action"] == "tavern_sleep":
            self.pastime = None
        self.world.record("rest_started", "hero", location=self.location, cost=self.rest_paid, bed=bed)
        return True

    def _check_rest(self):
        if self.world.tick >= self.rest_until:
            duration = self.rest_duration
            paid = self.rest_paid
            self.rest_until = self.rest_paid = self.rest_duration = 0
            if self.location == "tavern_upper" and paid:
                finish_rest(self.world, self.life_state, duration)
                healed = self.world.restore_health(self.world.hero, percent=15)
                self.world.record("rested", "hero", location=self.location, healed=healed)

    def _use_potion_when_wounded(self):
        hero = self.world.hero
        if 0 < hero.hp * 5 <= hero.max_hp * 2 and self._use_tonic("yarrow_extract"):
            return True
        if not 0 < hero.hp * 5 <= hero.max_hp * 3 or not self.world.drink_potion(hero):
            return False
        remove(self.backpack, "potion")
        self.world.record("potion_used", "hero", hp=hero.hp)
        return True

    def _use_tonic(self, item):
        world, hero = self.world, self.world.hero
        if not (hero.hp > 0 and not world.recovery_end_tick and world.can_restore_health(hero)
                and count(self.backpack, item)):
            return False
        healed = 0
        if item == "clear_head":
            if not world.remove_status("drink", reason=item, effects={"hangover"}):
                return False
        elif item == "yarrow_extract":
            healed = world.restore_health(hero, percent=15, potion=True)
            if not healed:
                return False
        elif item in TONIC_EFFECTS and "tonic" not in world.status_effects:
            world.apply_status("tonic", item, "hero")
        else:
            return False
        remove(self.backpack, item)
        if not healed:
            world.start_healing_cooldown()
        world.record("tonic_used", "hero", item=item, healed=healed, location=self.location)
        return True

    def _tonic_stock(self):
        if self.travel:
            return []
        return [{"item": item, "seller": tonic.vendor, "seller_name": npc_identity(tonic.vendor)["speaker_name"],
                 "price": self._shop_price(item), **describe_item(item)}
                for item, tonic in TONICS.items()
                if NPCS[tonic.vendor][1] == self.location
                and self._surface_host._npc_at_office(tonic.vendor, self.location)]

    def _buy_tonic(self):
        hero = self.world.hero
        if hero.level < 3 or hero.gold < 22 or sum(count(self.backpack, item) for item in TONICS) >= 2:
            return False
        drink = self.world.status_effects.get("drink")
        for offer in self._tonic_stock():
            item = offer["item"]
            if item == "clear_head" and (not drink or drink.effect_id not in {"drunk", "legless", "hangover"}):
                continue
            if (hero.gold < offer["price"] + max(15, hero.level)
                    or count(self.backpack, item) or not add(self.backpack, item)):
                continue
            self.world.change_gold(-offer["price"], "trade")
            self.world.record("tonic_bought", "hero", item=item, seller=offer["seller"],
                              price=offer["price"], location=self.location)
            return True
        return False

    def _unload_pack(self):
        if len(self.backpack) < SLOTS - 2:
            return False
        spares = self._spare_gear()
        smith_available = bool(spares) and self._surface_host._npc_at_office("blacksmith", "smithy")
        if self.location == "smithy" and smith_available and not self.auction:
            self._sell_spares(spares)
            return True
        if self._trade_trophies():
            return True
        if spares:
            can_list = market_is_open(self._surface_tick()) and not self.auction
            if can_list and smith_available:
                choice = self._decide_behavior("hero", "auction_list", "sell_spares",
                                               {"gold": self.world.hero.gold, "value": gear_price(spares[0])},
                                               ("list_market", "sell_gear"), ("market", "smithy"),
                                               local_actions=("list_market", "sell_gear"), record_prior=False)
                can_list = choice is not None and choice.action_id == "list_market"
            if can_list:
                if self.location == "market":
                    return self._run_auction()
                self._move("market")
                return True
            if smith_available and self.location != "smithy":
                self._move("smithy")
                return True
        return False

    def _spare_gear(self, *, include_keepsake=False):
        return [stack for stack in self.backpack if stack.item in GEAR and stack.durability != 0
                and (include_keepsake or stack.uid is None or stack.uid != self.keepsake_uid)]

    def _keep_as_memento(self, stack):
        if (self.keepsake_uid is not None or stack.uid not in self._worn_uids or self._affection().get(stack.uid, 0) < 15
                or self._wearable_gear(stack.item, stack.durability) or self._has_stronger_equipped_gear(stack)):
            return False
        self.keepsake_uid = stack.uid
        event = self.world.record("keepsake_set", "hero", item=stack.item, uid=stack.uid)
        self._item_episode(stack, "item_keepsake", event=event)
        return True

    def _has_stronger_equipped_gear(self, stack):
        slot = GEAR[stack.item]
        current = self.equipment[slot]
        if not current or not self._wearable_gear(current, self.durability[slot]):
            return False
        old = self._gear_rating(stack.item, stack.rarity, stack.durability, stack.property_ids)[0]
        new = self._gear_rating(current, self.equipment_rarity[slot], self.durability[slot],
                                self.equipment_properties.get(slot, ()))[0]
        return new > old

    def _release_outclassed_keepsake(self):
        if self.keepsake_uid is None:
            return
        keepsake = next((stack for stack in self.backpack if stack.uid == self.keepsake_uid and stack.item in GEAR),
                        None)
        if keepsake is None or self._has_stronger_equipped_gear(keepsake):
            self.keepsake_uid = None

    def _sell_spares(self, spares):
        spares = [stack for stack in spares if stack.uid != self.keepsake_uid or stack.uid is None]
        spares = [stack for stack in spares if not self._keep_as_memento(stack)]
        items = [{"item": stack.item, "rarity": item_rarity(stack.item, stack.rarity), "price": gear_price(stack)}
                 for stack in spares]
        if not items:
            return
        for stack in spares:
            take_equipment(self.backpack, stack)
        price = sum(row["price"] for row in items)
        hero = self.world.hero
        self.world.change_gold(price, "gear")
        event = self.world.record("smith_trade", "hero", action="sell_gear", items=items, price=price, gold=hero.gold)
        for stack in spares:
            self._item_episode(stack, "item_sold", event=event, source="blacksmith")
            self._forget_item(stack.uid)

    def _repair_gear(self, slots):
        hero = self.world.hero
        items = []
        for slot in slots:
            if not hero.gold:
                break
            missing, factor, full_cost = self._repair_quote(slot)
            cost = min(hero.gold, full_cost)
            restored = min(missing, int(cost * 2 / factor))
            scar_repair = self.durability[slot] * 4 < self._max_worn_durability(slot)
            self.world.change_gold(-cost, "gear")
            self._set_durability(slot, self.durability[slot] + restored)
            items.append({"item": self.equipment[slot], "rarity": self.equipment_rarity[slot],
                          "cost": cost, "restored": restored, "slot": slot, "scar_repair": scar_repair})
        event = self.world.record("gear_repaired", "hero", items=items,
                                  cost=sum(row["cost"] for row in items), restored=sum(row["restored"] for row in items))
        for row in items:
            if row["restored"]:
                self._item_episode(self._worn_stack(row["slot"]), "item_repaired", 1 + int(row["scar_repair"]),
                                   event=event, source="blacksmith")

    def _repair_quote(self, slot):
        missing = self._max_worn_durability(slot) - self.durability[slot]
        sturdy = any(prop["rule"] == "sturdy" for prop in self._worn_properties(slot))
        factor = 1 - RULE_VALUES["sturdy"]["repair_discount"] if sturdy else 1
        factor *= (100 + self.world.effect_modifier("price")) / 100
        return missing, factor, repair_price(missing, factor)

    def _shop_price(self, item):
        return round(shop_price(item) * (100 + self.world.effect_modifier("price")) / 100)

    def _can_buy_tavern_potion(self):
        world = self.world
        hero = world.hero
        return ("tavern_trade_skipped" not in self.occupancies and not hero.potions
                and hero.gold >= BUY_PRICE["potion"] + world.balance.tavern_rest_cost
                and can_add(self.backpack, "potion")
                and self._surface_host._npc_at_office("innkeeper", "tavern"))

    def _trade(self):
        hero = self.world.hero
        actions = []
        if self._trade_trophies():
            return True
        if "tavern_trade_skipped" in self.occupancies:
            return False
        if self.location == "market" and not hero.potions and self._buy_market_potion():
            return True
        surplus = min(hero.potions, count(self.backpack, "potion")) - 1
        if surplus > 0:
            if self.location == "market" and self._run_auction(item="potion", limit=surplus):
                return True
            actions.append("sell_potion")
        if self._can_buy_tavern_potion():
            actions.append("buy_potion")
        if not actions or not self._surface_host._npc_at_office("innkeeper", "tavern"):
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
            self.world.change_gold(price, "trade")
            details = {"quantity": surplus, "price": price}
        else:
            add(self.backpack, "potion")
            hero.potions += 1
            self.world.change_gold(-BUY_PRICE["potion"], "trade")
            details = {"price": BUY_PRICE["potion"]}
        event = self.world.record("trade", "hero", action=action, item="potion", gold=hero.gold, **details)
        self._mind("innkeeper").remember(self._shared_event_id(event), "trade", (self._surface_actor, "potion"))
        return True

    def _trade_trophies(self):
        quantity = count(self.backpack, "junk")
        if not quantity:
            return False
        can_list = not (self.auction or self.trophies_returned) and market_is_open(self._surface_tick())
        prefer_vendor = len(self.backpack) >= SLOTS - 2 or self.location == "smithy"
        if can_list and self.location == "market" and not prefer_vendor:
            if self._run_auction(item="junk"):
                return True
            can_list = False
        if (prefer_vendor or not can_list) and self._surface_host._npc_at_office("blacksmith", "smithy"):
            if self.location != "smithy":
                self._move("smithy")
                return self.travel is not None
            self._sell_trophies_to_smith(quantity)
            return True
        if not can_list:
            return False
        if self.location == "market":
            return self._run_auction(item="junk")
        self._move("market")
        return self.travel is not None

    def _sell_trophies_to_smith(self, quantity):
        price = quantity * SELL_PRICE["junk"]
        self.backpack[:] = [stack for stack in self.backpack if stack.item != "junk"]
        self.trophies_returned = False
        self.world.change_gold(price, "trade")
        self.world.record("smith_trade", "hero", action="sell", item="junk", quantity=quantity, price=price,
                          gold=self.world.hero.gold)

    def _buy_market_potion(self):
        market = self._surface_host.market_auction
        stock = market.trader_stock["herbalist"]
        price = self._shop_price("potion")
        hero = self.world.hero
        if (hero.gold < price or not count(stock, "potion") or not can_add(self.backpack, "potion")
                or not self._surface_host._npc_at_office("herbalist", "market")):
            return False
        choice = self._decide_behavior("hero", "trade", "prepare_trip",
                                       {"gold": hero.gold, "hp": hero.hp, "potions": hero.potions,
                                        "buy_price": price}, ("buy_potion", "keep_gold"), ("market",),
                                       local_actions=("buy_potion",), record_prior=False)
        if not choice or choice.action_id != "buy_potion":
            return False
        remove(stock, "potion")
        add(self.backpack, "potion")
        hero.potions += 1
        self.world.change_gold(-price, "trade")
        market.trader_gold["herbalist"] += price
        self.world.record("market_trade", "hero", action="buy_potion", seller="herbalist", item="potion",
                          quantity=1, price=price)
        return True

    def _smith_stock(self):
        hero = self.world.hero
        rng = Random(f"smith-v2:{self.seed}:{hero.trips}:{hero.level}")
        stock = {}
        for action, slot in SMITH_ACTIONS.items():
            available = [(origin, pairs) for origin in GEAR_CONTENT["town_origins"]
                         if (pairs := recipe_pool(origin, slot, hero.specialization))]
            if available:
                origin, pairs = rng.choice(available)
                stock[action] = random_recipe(rng, origin, hero.level, pairs=pairs)
        return stock

    def _smith_stock_snapshot(self):
        context = self._gear_display_context()
        return [dict(item=item, price=self._shop_price(item), rarity=item_rarity(item), **describe_item(item, context=context))
                for item in self._smith_stock().values()]

    def _smith_repair_visit(self):
        repaired = False
        for event in reversed(self.world.events):
            if event.kind in ("travel_started", "arrived"):
                break
            if event.kind in ("smith_trade", "gear_replaced", "tonic_bought"):
                return False
            repaired |= event.kind == "gear_repaired"
        return repaired

    def _smith(self):
        night = bool(self.world.night_ticks_left)
        if not self._surface_host._npc_at_office("blacksmith", "smithy"):
            return False
        if "smith_trade_skipped" in self.occupancies and not self._needs_replacement():
            return False
        hero = self.world.hero
        spares = self._spare_gear()
        worn = sorted((slot for slot, item in self.equipment.items()
                       if item and self.durability[slot] * 2 <= self._max_worn_durability(slot)),
                      key=lambda slot: self.durability[slot] / self._max_worn_durability(slot))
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
            if (hero.gold >= self._shop_price(item) + reserve + ammunition_price and self._is_upgrade(item)
                    and (previous is not None and can_add(self.backpack, previous)
                         or previous is None and slot not in REPLACEMENTS and hero.level >= 2)):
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
                              "cost": self._repair_quote(slot)[2]} for slot in worn],
            "upgrades": {action: {"item": item, "price": self._shop_price(item)}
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
            self.world.change_gold(-cost, "gear")
            self._equip_acquired_gear(item, acquisition="buy")
            self.world.record("gear_replaced", "hero", item=item, rarity=item_rarity(item), cost=cost)
        else:
            item = upgrades[action]
            price = self._shop_price(item)
            self.world.change_gold(-price, "gear")
            self._equip_acquired_gear(item, acquisition="buy")
            self.world.record("smith_trade", "hero", action=action, item=item,
                              rarity=item_rarity(item), gold=hero.gold, price=price)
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
        context = self._gear_display_context() if self._gear_context_cache is not None else None
        details = {slot: describe_item(item, self.equipment_rarity[slot], visual=True,
                                       context=context if self._slot_available(slot) and self._has_ammunition(item) else None,
                                       scars=self.equipment_scars.get(slot, ()), property_ids=self.equipment_properties.get(slot, ()))
                   for slot, item in self.equipment.items() if item}
        for slot, detail in details.items():
            detail["uid"] = self.equipment_uid.get(slot)
            detail.update(self._item_attachment(detail["uid"]))
            self._add_set_progress(detail)
        if ammo := ammunition_for(self.equipment["main_hand"]):
            details["main_hand"].update(ammunition=self._ammunition_entry(ammo), usable=self.ammunition[ammo] > 0)
        return details

    def _active_set_progress(self, *, omit=None):
        return set_progress(item for slot, item in self.equipment.items() if slot != omit
                            and self._slot_available(slot) and self._has_ammunition(item))

    def _add_set_progress(self, detail):
        if kit := detail.get("set"):
            kit["count"] = self._active_set_progress().get(kit["id"], 0)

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
                      and self._is_upgrade(stack.item, stack.rarity, stack.durability, stack.property_ids)
                      and self.world.hero.gold >= AMMUNITION[ammo].price]
        if candidates:
            best = max(candidates, key=lambda stack: self._gear_rating(stack.item, stack.rarity, stack.durability, stack.property_ids))
            return ammunition_for(best.item)
        return None

    def _restock_ammunition(self):
        ammo = self._ammunition_to_buy()
        if ammo is None:
            return False
        if self.location != "market":
            self._move("market")
            return self.travel is not None
        if not self._buy_ammunition(ammo, merchant="arrow_merchant"):
            return False
        self._equip_spare()
        return True

    def _buy_ammunition(self, ammo, *, journal=None, actor="hero", merchant=None):
        product = AMMUNITION[ammo]
        if self.world.hero.gold < product.price:
            return False
        self.world.change_gold(-product.price, "trade")
        self.ammunition[ammo] += product.pack_size
        if merchant:
            self._surface_host.market_auction.trader_gold[merchant] += product.price
        self._sync_equipment_bonuses()
        (journal or self.world).record("ammunition_bought", actor, item=ammo, price=product.price,
                                       quantity=product.pack_size, **({"seller": merchant} if merchant else {}))
        return True

    def _fire_ammunition(self):
        weapon = self._usable_weapon()
        ammo = ammunition_for(weapon)
        if ammo is None:
            return None
        self.ammunition[ammo] -= 1
        entry = RECIPE_CATALOG.get(weapon) or CATALOG[weapon]
        return {"weapon": weapon, "visual": entry.visual(), "item": ammo}

    def _after_shot(self, shot, *, journal=None, actor="hero"):
        if self._stow_empty_weapon(journal=journal, actor=actor):
            (journal or self.world).record("ammunition_empty", actor, item=shot["item"])

    def _stow_empty_weapon(self, *, journal=None, actor="hero"):
        weapon = self.equipment["main_hand"]
        if self._has_ammunition(weapon):
            return False
        if not can_add(self.backpack, weapon):
            self._sync_equipment_bonuses()
            return True
        self._pack_worn_item("main_hand")
        self.equipment["main_hand"] = None
        self.equipment_uid.pop("main_hand", None)
        self.equipment_scars.pop("main_hand", None)
        self.equipment_properties.pop("main_hand", None)
        self.equipment_rarity.pop("main_hand")
        self.durability["main_hand"] = 0
        self._sync_equipment_bonuses()
        (journal or self.world).record("ammunition_stowed", actor, weapon=weapon, item=ammunition_for(weapon))
        return False

    def _slot_available(self, slot):
        return slot != "off_hand" or not occupies_both_hands(self._usable_weapon())

    def _gear_rating(self, item, rarity, durability, property_ids=()):
        specialization = self.world.hero.specialization
        context = self._gear_display_context()
        score, quality = contextual_rating(item, rarity, specialization, context=context, property_ids=property_ids)
        off_hand = self.equipment["off_hand"]
        if off_hand and occupies_both_hands(item):
            score -= contextual_rating(off_hand, self.equipment_rarity["off_hand"], specialization,
                                       context=context, property_ids=self.equipment_properties.get("off_hand", ()))[0]
        score += self._gear_set_rating(item)
        return score, quality, max_durability(item, rarity, property_ids) if durability is None else durability

    def _gear_set_rating(self, item):
        recipe = RECIPE_CATALOG.get(item)
        if not recipe or not recipe.set_id:
            return 0
        count = self._active_set_progress(omit=recipe.slot).get(recipe.set_id, 0)
        return 1 if count in (1, 3, 5) else .5 if count else 0

    def _wearable_gear(self, item, durability):
        return ((durability is None or durability > 0) and self._slot_available(GEAR[item])
                and gear_allowed(item, self.world.hero.specialization) and self._has_ammunition(item))

    def _consider_gear(self, slot):
        current = self._worn_stack(slot) if self.equipment[slot] else None
        candidates = [stack for stack in self._spare_gear(include_keepsake=current is None)
                      if GEAR[stack.item] == slot and self._wearable_gear(stack.item, stack.durability)]
        if current and self._wearable_gear(current.item, current.durability):
            candidates.insert(0, current)
        if not candidates:
            return False

        affection = self._affection()
        taste = self._item_taste()
        selected = max(candidates, key=lambda stack: (
            *self._gear_rating(stack.item, stack.rarity, stack.durability, stack.property_ids),
            affection.get(stack.uid, 0), taste_score(taste, stack.item),
        ))

        if selected is not current:
            take_equipment(self.backpack, selected)
            self._equip_upgrade(selected.item, selected.durability, selected.rarity,
                                scars=selected.scars, uid=selected.uid, property_ids=selected.property_ids)
            self._record_gear_choice(self._worn_stack(slot), current)
        return selected is not current

    def _record_gear_choice(self, selected, alternative):
        specialization = self.world.hero.specialization
        description = describe_item(selected.item)
        if alternative and not gear_allowed(alternative.item, specialization):
            reason = "class_fit"
        elif alternative and not self._has_ammunition(alternative.item):
            reason = "ammunition"
        elif alternative and not self._wearable_gear(alternative.item, alternative.durability):
            reason = "usable"
        elif alternative is None:
            reason = "empty_slot"
        else:
            rating = self._gear_rating(selected.item, selected.rarity, selected.durability, selected.property_ids)
            other = self._gear_rating(alternative.item, alternative.rarity, alternative.durability, alternative.property_ids)
            base = contextual_rating(selected.item, selected.rarity, specialization)[0]
            other_base = contextual_rating(alternative.item, alternative.rarity, specialization)[0]
            if (rating[0] > other[0] and self._gear_set_rating(selected.item) > self._gear_set_rating(alternative.item)
                    and base <= other_base):
                reason = "set_bonus"
            elif selected.property_ids and rating[0] > other[0] and base <= other_base:
                reason = "rule_applies"
            elif rating[0] > other[0]:
                reason = "stronger"
            elif rating[1] > other[1]:
                reason = "quality"
            elif rating[2] > other[2]:
                reason = "condition"
            elif (self._affection().get(selected.uid, 0), taste_score(self._item_taste(), selected.item)) > (
                    self._affection().get(alternative.uid, 0), taste_score(self._item_taste(), alternative.item)):
                reason = "familiar"
            else:
                reason = "equal"
        progress = self._active_set_progress()
        event = self.world.record("gear_choice", "hero", slot=description["slot"], shape=description.get("shape"),
                                  item=selected.item, uid=selected.uid, rarity=selected.rarity, reason=reason,
                                  equipped=True, **({"set_progress": progress} if progress else {}))
        if (alternative and self._affection().get(alternative.uid, 0) >= 25
                and reason in {"stronger", "set_bonus", "rule_applies"}):
            self._item_episode(alternative, "item_replaced", event=event)

    def _equip_acquired_gear(self, item, rarity=None, *, acquisition=None, event=None):
        slot = GEAR[item]
        uid = None
        properties = roll_properties(item, rarity, seed=f"{self.seed}:{self.next_item_uid}")
        if self._add_pack_item(item, rarity=rarity, acquisition=acquisition, event=event, property_ids=properties):
            uid = self.backpack[-1].uid
            self._consider_gear(slot)
        elif self._has_ammunition(item) and self._is_upgrade(item, rarity, property_ids=properties):
            current = self._worn_stack(slot) if self.equipment[slot] else None
            uid = self._allocate_item_uid()
            self._record_item_acquisition(Stack(item, rarity=rarity, uid=uid, property_ids=properties), acquisition, event)
            self._equip_upgrade(item, rarity=rarity, uid=uid, property_ids=properties)
            self._record_gear_choice(self._worn_stack(slot), current)
        selected = uid is not None and self.equipment_uid.get(slot) == uid
        if acquisition == "loot" and event and not self.solo_adventurer:
            if selected:
                stack = self._worn_stack(slot)
                event.details.update(showcase=True, card=self._item_card(stack))
                self.item_journal_metrics["loot_showcase"] += 1
                self._set_reaction(event, "hero", ITEM_LINES["item_found"][0].format(
                    item=SPOKEN_ITEM_NAMES[stack.item].capitalize()))
            if discovery_seq := event.details.pop("_discovery_seq", None):
                discovery = self.world.events[discovery_seq - self.world.event_offset - 1]
                if not selected:
                    discovery.details["quiet_gear"] = True
            if event.kind == "loot" and not selected:
                event.details["quiet_gear"] = True
        return selected

    def _is_upgrade(self, item, rarity=None, durability=None, property_ids=()):
        if not self._slot_available(GEAR[item]) or not gear_allowed(item, self.world.hero.specialization) or durability == 0:
            return False
        slot = GEAR[item]
        equipped = self.equipment[slot]
        if equipped is None or not self._has_ammunition(equipped):
            return True
        return self._gear_rating(item, rarity, durability, property_ids) > self._gear_rating(
            equipped, self.equipment_rarity[slot], self.durability[slot], self.equipment_properties.get(slot, ()))

    def _stow_incompatible_gear(self):
        for slot, item in self.equipment.items():
            if item and not gear_allowed(item, self.world.hero.specialization):
                # A legacy save can have all eight pack slots occupied.
                self._pack_worn_item(slot)
                self.equipment[slot] = None
                self.equipment_uid.pop(slot, None)
                self.equipment_scars.pop(slot, None)
                self.equipment_properties.pop(slot, None)
                self.equipment_rarity.pop(slot)
                self.durability[slot] = 0
        self._sync_equipment_bonuses()

    def _allocate_item_uid(self):
        uid = self.next_item_uid
        self.next_item_uid += 1
        return uid

    def _restore_item_uids(self, saved_next, saved_equipment):
        assignments = [(uid, slot) for slot, uid in saved_equipment.items() if self.equipment.get(slot)]
        assignments.extend((stack.uid, stack) for stack in self.backpack if stack.item in GEAR)
        present = [uid for uid, _ in assignments if type(uid) is int and uid > 0]
        self.next_item_uid = max(max(present, default=0) + 1, saved_next or 1)
        self.equipment_uid = {}
        seen = set()
        for uid, target in assignments:
            if type(uid) is not int or uid <= 0 or uid in seen:
                uid = self._allocate_item_uid()
            seen.add(uid)
            if isinstance(target, str):
                self.equipment_uid[target] = uid
            else:
                target.uid = uid
        for slot, item in self.equipment.items():
            if item and slot not in self.equipment_uid:
                self.equipment_uid[slot] = self._allocate_item_uid()

    def _worn_stack(self, slot):
        return Stack(self.equipment[slot], durability=self.durability[slot], rarity=self.equipment_rarity[slot],
                     scars=self.equipment_scars.get(slot, ()),
                     uid=self.equipment_uid.get(slot) or self._allocate_item_uid(),
                     property_ids=self.equipment_properties.get(slot, ()))

    def _pack_worn_item(self, slot):
        stack = self._worn_stack(slot)
        self.backpack.append(stack)
        self._pack_gear_since[stack.uid] = self.world.tick

    def _affection(self):
        return self.affection.setdefault(self._surface_actor, {})

    def _item_taste(self):
        actor = self._surface_actor
        if actor not in self.taste:
            self.taste[actor] = initial_taste(self.minds["hero"])
        return self.taste[actor]

    def _item_attachment(self, uid):
        score = self.affection.get(self._surface_actor, {}).get(uid, 0)
        label = "любимая" if score >= 25 else "привычная" if score >= 15 else None
        keepsake = uid is not None and uid == self.keepsake_uid
        return {"affection": score, "attachment": label, "keepsake": keepsake,
                "omen": uid in self._item_omens}

    def _item_episode(self, stack, outcome, delta=0, *, event=None, source=None, reason=None, announce=True):
        uid = stack.uid
        if uid is None:
            return
        if delta:
            scores = self._affection()
            scores[uid] = max(-10, min(30, scores.get(uid, 0) + delta))
        if event is None:
            event = self.world.record(outcome, "hero", item=stack.item, uid=uid, location=self.location)
        recipe = RECIPE_CATALOG.get(stack.item)
        tags = [f"item:{stack.item}", self.location]
        if recipe:
            tags.extend((f"base:{recipe.base}", f"origin:{recipe.origin}", f"moveset:{recipe.moveset}"))
        if source:
            tags.append(source)
        mind = self.minds["hero"]
        memories = mind.recollections(tags, limit=12, related_only=True)
        old = next((memory for memory in memories if str(memory.event_id).startswith("item:")
                    and (f"item:{stack.item}" in memory.tags or source and source in memory.tags)), None)
        mind.remember(f"item:{event.seq}:{uid}:{outcome}", outcome, tags, important=outcome in IMPORTANT_ITEM_EVENTS)
        if not announce:
            return
        scene = item_scene(stack.item, stack.scars, gear_properties(stack.item, stack.rarity, stack.property_ids))
        scene.setdefault("name", ITEM_NAMES[stack.item])
        scene["short_name"] = SPOKEN_ITEM_NAMES[stack.item]
        lines = ITEM_LINES.get(reason or outcome, ())
        if lines and not self.solo_adventurer and not event.details.get("_reaction"):
            recent = [previous.details["_reaction"]["line"] for previous in self.world.events[-48:]
                      if previous.seq < event.seq and previous.details.get("item_scene")]
            name = scene["short_name"].capitalize()
            options = [line for raw in lines if not repeats_dialogue(line := raw.format(item=name), recent[-6:], name)]
            if not options:
                return
            ago = event.seq - int(old.event_id.split(":", 2)[1]) if old else None
            event.details["item_scene"] = {**scene, "outcome": outcome, "previous": old.outcome if old else None,
                                           "events_ago": ago, "options": options}
            self._set_reaction(event, "hero", options[event.seq % len(options)])

    def _forget_item(self, uid):
        if uid is None:
            return
        self._affection().pop(uid, None)
        self._worn_uids.discard(uid)
        self._item_omens.discard(uid)
        self._pack_gear_since.pop(uid, None)
        if uid == self.keepsake_uid:
            self.keepsake_uid = None

    def _pack_age(self, previous_tick):
        tick = self.world.tick
        if tick == previous_tick:
            return
        for stack in self.backpack:
            if stack.uid is not None:
                since = self._pack_gear_since.setdefault(stack.uid, previous_tick)
                days = (tick - since) // DAY_CYCLE_TICKS
                if days > 0:
                    scores = self._affection()
                    scores[stack.uid] = max(-10, scores.get(stack.uid, 0) - days)
                    self._pack_gear_since[stack.uid] = since + days * DAY_CYCLE_TICKS

    def _add_pack_item(self, item, durability=None, rarity=None, *, scars=(), acquisition=None, event=None,
                       new_scar=False, property_ids=()):
        if not can_add(self.backpack, item):
            return False
        uid = self._allocate_item_uid() if item in GEAR else None
        if uid is not None:
            property_ids = roll_properties(item, rarity, seed=f"{self.seed}:{uid}", keep=property_ids)
            if durability is not None:
                durability = min(durability, max_durability(item, rarity, property_ids))
        add(self.backpack, item, durability, rarity, scars=scars, uid=uid, property_ids=property_ids)
        if uid is not None:
            self._pack_gear_since[uid] = self.world.tick
            self._record_item_acquisition(self.backpack[-1], acquisition, event, new_scar=new_scar)
        return True

    def _record_item_acquisition(self, stack, acquisition, event, *, new_scar=False):
        if acquisition is not None:
            discovery = self._discover_item(stack)
            if acquisition == "loot" and event and discovery:
                event.details.update(new_silhouette=True, _discovery_seq=discovery.seq)
        if acquisition == "loot":
            bonus = max(-2, min(3, round(3 * taste_score(self._item_taste(), stack.item))))
            self._item_episode(stack, "item_found", 1 + bonus, event=event, announce=False)
        elif acquisition in {"card", "gift"}:
            self._item_episode(stack, "item_found", 2, event=event)
        if new_scar or acquisition == "gift" and stack.scars:
            self._item_episode(stack, "item_scarred", 3, event=event)

    def _observe_gear_rules(self, event, kind):
        encounter = event.details["encounter_id"]
        if encounter != self._gear_rule_encounter:
            self._gear_rule_encounter = encounter
            self._gear_rule_used.clear()
        action = event.details["choices"]["hero"]
        if event.details["escaped"]:
            return
        context = replace(self._gear_context(), enemy_kind=kind, guarding=action in ("defend", "flee"),
                          hp=event.details.get("hero_hp_before", self.world.hero.hp), max_hp=self.world.hero.max_hp)
        landed = any(actor != "hero" for actor in event.details["damage"])
        for slot, item in self.equipment.items():
            if not item or not self._wearable_gear(item, self.durability[slot]):
                continue
            for prop in self._worn_properties(slot):
                bonus = rule_bonus(prop, context)
                if (bonus["damage"] and action in ATTACKS and landed or bonus["armor"] and "hero" in event.details["damage"]
                        or bonus["bonus"] and action in property_skills(item) and (landed or action not in ATTACKS)
                        or bonus["healing"] and event.details.get("first_aid")
                        or action in ATTACKS and bonus.get(action) and landed
                        or (bonus.get("incoming") or context.guarding and bonus.get("guard"))
                        and "hero" in event.details["damage"]
                        or bonus.get("heal_low") and 2 * context.hp < context.max_hp
                        and (event.details.get("first_aid") or event.details.get("potion_used"))):
                    self._gear_rule_used.add(self.equipment_uid.get(slot))
                    break

    def _adjust_item_taste(self, item, delta):
        taste = self._item_taste()
        for key in taste_keys(item):
            taste[key] = round(max(-1, min(1, taste.get(key, 0) + delta)), 2)

    def _learn_item_outcome(self, won, enemy):
        for slot, item in self.equipment.items():
            if not item or not self._slot_available(slot):
                continue
            stack = self._worn_stack(slot)
            self._settle_item_choice(stack.uid, 1 if won else -1)
            self._adjust_item_taste(item, .02 if won else -.03)
            if won and stack.uid in self._gear_rule_used:
                self._item_episode(stack, "item_rule_helped", 3, source=enemy)
            elif not won:
                scores = self._affection()
                scores[stack.uid] = min(30, scores.get(stack.uid, 0) + 1)
        self._gear_rule_used.clear()

    def _settle_item_choice(self, uid, outcome):
        actor = self._learning_actor("hero")
        state = self._surface_host.learning.characters.get(actor)
        if state is not None:
            for row_id in tuple(state.pending):
                if state.rows[row_id].get("gear_uid") == uid:
                    self._learning_settle((actor, row_id), extra={"gear_outcome": outcome})

    def _observe_item_omen(self):
        for slot, item in self.equipment.items():
            if item and self._slot_available(slot):
                stack = self._worn_stack(slot)
                if stack.uid not in self._item_omens:
                    self._item_omens.add(stack.uid)
                    self._item_episode(stack, "item_omen", 5)

    def _equip_upgrade(self, item, durability=None, rarity=None, *, scars=(), uid=None, property_ids=()):
        slot = GEAR[item]
        if not self._slot_available(slot) or not gear_allowed(item, self.world.hero.specialization) or durability == 0:
            raise ValueError("equipment unavailable")
        if self.equipment[slot] is not None:
            self._pack_worn_item(slot)
        if uid is not None and uid == self.keepsake_uid:
            self.keepsake_uid = None
        self.equipment[slot] = item
        self.equipment_uid[slot] = uid or self._allocate_item_uid()
        self._pack_gear_since.pop(self.equipment_uid[slot], None)
        if scars:
            self.equipment_scars[slot] = tuple(scars)
        else:
            self.equipment_scars.pop(slot, None)
        self.equipment_rarity[slot] = item_rarity(item, rarity)
        self.equipment_properties[slot] = roll_properties(
            item, rarity, seed=f"{self.seed}:{self.equipment_uid[slot]}", keep=property_ids)
        capacity = self._max_worn_durability(slot)
        self.durability[slot] = capacity if durability is None else min(capacity, durability)
        self._release_outclassed_keepsake()
        self._sync_equipment_bonuses()
        event = self.world.record("equipped", "hero", slot=slot, item=item, rarity=self.equipment_rarity[slot],
                                  uid=self.equipment_uid[slot], property_ids=self.equipment_properties[slot])
        stack = self._worn_stack(slot)
        if stack.uid not in self._worn_uids:
            self._worn_uids.add(stack.uid)
            self._item_episode(stack, "item_equipped", 1, event=event)
            if RARITY_RANK[stack.rarity] >= RARITY_RANK["blue"]:
                self.world.apply_life_status("gear_pride", "rare_gear")

    def _gear_context(self, *, upcoming_tick=False):
        world = self.world
        phase = world.phase_clock.tick if world.phase_clock is not None else world.tick
        if upcoming_tick and world.phase_clock is None and not world.paused:
            phase += 1
        place = PLACES.get(self.location)
        in_party = bool(self.party or self.shared_world and (
            self.shared_actor_id in self.shared_world.expeditions or self.shared_world.following(self)))
        return RuleContext(
            on_quest=any(quest and quest.status == "accepted" for quest in (self.quest, self.side_quest)),
            location=self.location,
            destination=self.journey.goal if self.journey else self.travel.destination if self.travel else None,
            at_night=phase % DAY_CYCLE_TICKS >= DAYLIGHT_TICKS,
            zone=place.zone if place else None,
            in_party=in_party,
        )

    def _gear_display_context(self):
        world = self.world
        fight = world.combat
        enemy = world.actors[fight.enemy_id] if fight else None
        action = (fight.choices.get("hero") or fight.previous_actions.get("hero")) if fight else None
        return replace(self._gear_context(), enemy_kind=enemy.kind if enemy else None,
                       hp=world.hero.hp, max_hp=world.hero.max_hp, guarding=action in ("defend", "flee"))

    def _refresh_equipment_rules(self, *, upcoming_tick=False):
        if self._gear_context_cache is not None:
            context = self._gear_context(upcoming_tick=upcoming_tick)
            if context != self._gear_context_cache:
                self._sync_equipment_bonuses(context)

    def _sync_equipment_bonuses(self, context=None):
        hero = self.world.hero
        weapon = self._usable_weapon()
        hero.damage = equipment_stats(weapon, self.equipment_rarity.get("main_hand"))[0] if weapon else UNARMED_DAMAGE
        hero.armor = equipment_stats(self.equipment["outfit"], self.equipment_rarity.get("outfit"))[1]
        if self._slot_available("off_hand"):
            hero.armor += equipment_stats(self.equipment["off_hand"], self.equipment_rarity.get("off_hand"))[1]
        for slot in ("head", "back"):
            hero.armor += equipment_stats(self.equipment[slot], self.equipment_rarity.get(slot))[1]
        if any(self._worn_properties(slot) for slot in self.equipment):
            context = context or self._gear_context()
        self._gear_context_cache = context
        bonuses = {}
        vs_kind = {}
        affix_effects = Counter()
        guard = heal_low = 0
        for slot, item in self.equipment.items():
            if not item or (slot == "main_hand" and not weapon) or not self._slot_available(slot):
                continue
            skills = item_bonuses(item, self.equipment_rarity[slot])
            for prop in self._worn_properties(slot):
                effect = rule_bonus(prop, context)
                hero.damage += effect["damage"]
                hero.armor += effect["armor"]
                if effect["bonus"]:
                    for skill in property_skills(item):
                        skills[skill] = skills.get(skill, 0) + effect["bonus"]
                if prop["rule"] == "affix":
                    affix_effects.update({key: effect[key] for key in prop["effects"]
                                          if key != "armor" and key in effect})
                elif prop["rule"] == "vs_tag":
                    # Compile per enemy so a single item with overlapping tags contributes only once.
                    for kind in ENEMY_TAGS:
                        damage = rule_bonus(prop, replace(context, enemy_kind=kind))["damage"]
                        if damage:
                            vs_kind[kind] = vs_kind.get(kind, 0) + damage
                elif prop["rule"] == "when_guarding":
                    guard += rule_bonus(prop, replace(context, guarding=True))["armor"]
                elif prop["rule"] == "wounded_heal":
                    heal_low += rule_bonus(prop, replace(context, hp=1, max_hp=3))["healing"]
            for skill, bonus in skills.items():
                bonuses[skill] = min(8, bonuses.get(skill, 0) + bonus)
        set_skills, set_armor, set_effects = set_bonuses(self._active_set_progress())
        hero.armor += set_armor
        for skill, bonus in set_skills.items():
            bonuses[skill] = bonuses.get(skill, 0) + bonus
        beast = set_effects.pop("beast", 0)
        for kind, tags in ENEMY_TAGS.items():
            if beast and "beast" in tags:
                vs_kind[kind] = vs_kind.get(kind, 0) + beast
        hero.skill_bonuses = bonuses
        old_gear = self.world.gear
        affix_effects.update(set_effects)
        affix_effects.update(guard=guard, heal_low=heal_low)
        self.world.gear = GearModifiers(vs_kind, **affix_effects)
        if old_gear.regen and not self.world.gear.regen and not self.world.status_effects:
            self.world.regeneration_ready_tick = None

    def _worn_properties(self, slot):
        return gear_properties(self.equipment[slot], self.equipment_rarity.get(slot),
                               self.equipment_properties.get(slot, ()))

    def _max_worn_durability(self, slot):
        return max_durability(self.equipment[slot], self.equipment_rarity[slot],
                              self.equipment_properties.get(slot, ()))

    def _set_durability(self, slot, value):
        item = self.equipment[slot]
        rarity = self.equipment_rarity.get(slot)
        broken = self._worn_stack(slot) if item and value == 0 else None
        if value == 0:
            self.equipment[slot] = None
            self.equipment_uid.pop(slot, None)
            self.equipment_rarity.pop(slot, None)
            self.equipment_scars.pop(slot, None)
            self.equipment_properties.pop(slot, None)
        self.durability[slot] = value
        if broken:
            self._sync_equipment_bonuses()
            event = self.world.record("gear_broken", "hero", item=item, rarity=rarity)
            self._item_episode(broken, "item_broke", -3, event=event)
            self._adjust_item_taste(item, -.03)
            self._settle_item_choice(broken.uid, -1)
            self._forget_item(broken.uid)

    def _equip_spare(self):
        slots = dict.fromkeys(GEAR[stack.item] for stack in self._spare_gear(include_keepsake=True)
                              if (not self.equipment[GEAR[stack.item]]
                                  or stack.uid is None or stack.uid != self.keepsake_uid)
                              if self._has_ammunition(stack.item)
                              and self._is_upgrade(stack.item, stack.rarity, stack.durability, stack.property_ids))
        equipped = False
        for slot in slots:
            equipped |= self._consider_gear(slot)
        return equipped

    def _wear_gear(self, action, damage, *, fired=None):
        weapon = fired or self._usable_weapon()
        slots = []
        if weapon and (fired or (action in ATTACKS and any(actor != "hero" for actor in damage))):
            slots.append("main_hand")
        if "hero" in damage:
            if not occupies_both_hands(weapon):
                slots.append("off_hand")
            slots.extend(("outfit", "head", "back"))
            if self.world.tick % 2 == 0:
                slots.append("accessory")
        for slot in slots:
            if self.equipment[slot] and self._slot_available(slot) and self.durability[slot] > 0:
                wear = self.life_state.setdefault("wear", {})
                loss, wear[slot] = divmod(wear.get(slot, 0) + 100 + self.world.effect_modifier("wear"), 100)
                self._set_durability(slot, max(0, self.durability[slot] - loss))

    def _run_auction(self, *, item=None, limit=None):
        tick = self._surface_tick()
        if self.location != "market" or not market_is_open(tick) or self.auction and "id" in self.auction:
            return False
        if self.auction:
            self.auction = None
        stack = next((stack for stack in self.backpack if stack.item == (item or "junk")), None)
        if stack is None and item is None:
            stack = next(iter(self._spare_gear()), None)
        if stack is None:
            return False
        quantity = min(5 if len(self.backpack) >= SLOTS - 2 else 3, stack.quantity)
        if limit is not None:
            quantity = min(quantity, limit)
        market = self._surface_host.market_auction
        escrow = replace(stack, quantity=quantity)
        if escrow.item in GEAR and not escrow.property_ids:
            escrow.property_ids = roll_properties(escrow.item, escrow.rarity, seed=f"{self.seed}:auction:{market.next_id}")
        reserve = max(2, gear_price(escrow) if escrow.item in GEAR else quantity * SELL_PRICE[escrow.item])
        reserve = self._festival_reserve(reserve, tick)
        lot = market.submit(self._social_actor_id(), escrow, reserve, tick)
        if lot is None:
            return False
        if stack.quantity == quantity:
            take_equipment(self.backpack, stack)
        else:
            stack.quantity -= quantity
        if escrow.item == "potion":
            self.world.hero.potions = count(self.backpack, "potion")
        self.auction = lot.snapshot()
        self.world.record("auction_opened", "hero", lot=lot.id, item=stack.item, quantity=quantity, price=reserve)
        if not self.shared_world and self is self._surface_host:
            self._advance_market_auction()
        return True

    def _market_can_receive(self, stack):
        pack = [replace(old) for old in self.backpack]
        return all(add(pack, stack.item, stack.durability, stack.rarity) for _ in range(stack.quantity))

    def _market_wants(self, lot):
        stack = lot.stack
        if not self._available_to_talk() or not self._market_can_receive(stack):
            return 0
        if self.location != "market" and not (self.solo_adventurer and PLACES[self.location].zone in SAFE_ZONES):
            return 0
        gold = self.world.hero.gold
        if gold < lot.reserve:
            return 0
        budget = min(gold, lot.reserve + 3)
        if stack.item in GEAR:
            if not self._wearable_gear(stack.item, stack.durability):
                return 0
            slot = GEAR[stack.item]
            current = self.equipment[slot]
            score = self._gear_rating(stack.item, stack.rarity, stack.durability, stack.property_ids)[0]
            owned = self._gear_rating(current, self.equipment_rarity[slot], self.durability[slot],
                                      self.equipment_properties.get(slot, ()))[0] if current else 0
            if score <= owned:
                return 0
            budget = min(gold, lot.reserve + max(1, int((score - owned) * 2)))
        elif stack.item != "potion" or self.world.hero.potions:
            return 0
        choice = self._decide_behavior("hero", "auction_bid", "decide_market_bid",
                                       {"item": stack.item, "reserve": lot.reserve, "limit": budget,
                                        "gold": gold, "upgrade": stack.item in GEAR}, ("bid_market", "decline_market"),
                                       ("market", stack.item), local_actions=("bid_market", "decline_market"),
                                       record_prior=False)
        return budget if choice and choice.action_id == "bid_market" else 0

    def _market_offers(self, lot):
        market = self.market_auction
        for actor in TRADERS:
            if actor != lot.seller:
                rng = Random(f"auction-taste:{self.seed}:{lot.id}:{actor}")
                if lot.stack.item == "junk" or rng.randrange(4) == 0:
                    yield actor, min(market.trader_gold[actor], lot.reserve + 1 + rng.randrange(4))
        for villager in VILLAGERS:
            if self.npc_life.get(villager.id, {}).get("location") != "market":
                continue
            rng = Random(f"resident-market-taste:{self.seed}:{lot.id}:{villager.id}")
            if rng.randrange(5) == 0:
                yield villager.id, min(market.trader_gold[villager.id], lot.reserve + rng.randrange(3))
        players = (session.campaign for session in self.shared_world.players.values()) if self.shared_world else (self,)
        for campaign in (*players, *self.solo_worlds.values()):
            actor = campaign._social_actor_id()
            if actor != lot.seller and (limit := campaign._market_wants(lot)):
                yield actor, limit

    def _market_credit(self, actor, campaign, value):
        if actor in self.market_auction.trader_gold:
            self.market_auction.trader_gold[actor] += value
            return
        campaign.world.change_gold(value, "auction")
        if campaign.solo_adventurer and actor in self.adventurer_stock:
            self.adventurer_stock[actor]["gold"] = campaign.world.hero.gold
        elif self.shared_world and actor in self.shared_world.players:
            self.shared_world.players[actor].dirty = True
        elif self.shared_world and actor in self.shared_world.sleeping:
            self.shared_world.sleeping[actor].dirty = True

    def _market_actor(self, actor):
        if self.shared_world and actor in self.shared_world.sleeping:
            return self.shared_world.sleeping[actor].campaign
        return self._conversation_actor(actor)

    def _settle_market_lot(self, lot, buyer, price, fee):
        seller = self._market_actor(lot.seller)
        if not seller and lot.seller not in TRADERS:
            return False
        market = self.market_auction
        stack = lot.stack
        customer = self._market_actor(buyer)
        if buyer in market.trader_gold:
            if market.trader_gold[buyer] < price:
                return False
            stock = market.trader_stock[buyer]
            existing = next((row for row in stock if row.item == stack.item), None) if stack.item not in GEAR else None
            if existing:
                existing.quantity += stack.quantity
            else:
                stock.append(stack)
        elif (not customer or customer.world.hero.gold < price or not customer._market_can_receive(stack)):
            return False
        else:
            event = customer.world.record("auction_bought", "hero", lot=lot.id, item=stack.item,
                                          quantity=stack.quantity, price=price, seller=lot.seller, fee=fee)
            for _ in range(stack.quantity):
                customer._add_pack_item(stack.item, stack.durability, stack.rarity, scars=stack.scars,
                                        acquisition="auction", event=event, property_ids=stack.property_ids)
            if customer.solo_adventurer and stack.item in GEAR and customer._wearable_gear(stack.item, stack.durability):
                upgrade = customer.backpack[-1]
                take_equipment(customer.backpack, upgrade)
                customer._equip_upgrade(upgrade.item, upgrade.durability, upgrade.rarity,
                                        scars=upgrade.scars, uid=upgrade.uid, property_ids=upgrade.property_ids)
            if stack.item == "potion":
                customer.world.hero.potions = count(customer.backpack, "potion")
        self._market_credit(buyer, customer, -price)
        self._market_credit(lot.seller, seller, price - fee)
        if seller:
            seller.auction = None
            event = seller.world.record("auction_sold", "hero", lot=lot.id, item=stack.item,
                                        quantity=stack.quantity, buyer=buyer, price=price, fee=fee, gold=price - fee)
            if stack.uid is not None:
                seller._item_episode(stack, "item_sold", event=event, source=buyer)
                seller._forget_item(stack.uid)
        return True

    def _return_market_lot(self, lot):
        if lot.seller in TRADERS:
            self.market_auction.trader_stock[lot.seller].append(lot.stack)
            return True
        seller = self._market_actor(lot.seller)
        if not seller or not seller._market_can_receive(lot.stack):
            return False
        stack = lot.stack
        for _ in range(stack.quantity):
            add(seller.backpack, stack.item, stack.durability, stack.rarity, scars=stack.scars,
                uid=stack.uid, property_ids=stack.property_ids)
        if stack.item == "potion":
            seller.world.hero.potions = count(seller.backpack, "potion")
        if stack.item == "junk":
            seller.trophies_returned = True
        seller.auction = None
        if self.shared_world and lot.seller in self.shared_world.sleeping:
            self.shared_world.sleeping[lot.seller].dirty = True
        seller.world.record("auction_returned", "hero", lot=lot.id, item=stack.item, quantity=stack.quantity)
        return True

    def _advance_market_auction(self):
        market = self.market_auction
        tick = self._surface_tick()
        if (tick % DAY_CYCLE_TICKS in {4 * NPC_HOUR_TICKS, 8 * NPC_HOUR_TICKS, 12 * NPC_HOUR_TICKS,
                                      16 * NPC_HOUR_TICKS} and market.last_hour < tick // NPC_HOUR_TICKS
                and not any(lot.seller in TRADERS for lot in (*market.pending, *market.lots))):
            slot = tick // (4 * NPC_HOUR_TICKS) % len(TRADERS)
            rng = Random(f"auction-set:{self._weather_seed()}:{tick}")
            festival = festival_at(tick)
            if festival and festival.id == "fair":
                stack = Stack(rng.choice(fair_stock()), rarity="blue")
                if market.submit(TRADERS[slot], stack, self._festival_reserve(gear_price(stack), tick), tick):
                    market.advance(self._weather_seed(), tick, self._market_offers, self._settle_market_lot,
                                   self._return_market_lot)
                    return
            rare = rng.random() < .005
            item = random_set_item(rng, None) if rare else None
            stack = Stack(item, rarity="gold") if item else None
            posted = stack and market.submit(TRADERS[slot], stack, gear_price(stack), tick)
            for actor in (() if posted else (*TRADERS[slot:], *TRADERS[:slot])):
                stock = market.trader_stock[actor]
                if (stack := next((item for item in stock if item.item in GEAR), None)) and (
                        market.submit(actor, stack, gear_price(stack), tick)):
                    take_equipment(stock, stack)
                    break
        market.advance(self._weather_seed(), tick, self._market_offers, self._settle_market_lot,
                       self._return_market_lot)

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
        if ((self.location not in FORTRESS_ROOMS and self._outleveled(self.location))
                or (self.location == "dungeon_entry" and not self._archive_level_eligible())
                or (self.location == "fortress_gate" and not self._fortress_can_enter())):
            for quest in (self.quest, self.side_quest):
                if (quest and quest.status == "accepted" and (self._outleveled(quest.template)
                        or self.location == "dungeon_entry" and quest.template in DUNGEON)):
                    self._expire_quest(quest)
            self.retreating = True
            self._move("square")
            return
        if self.location in UNDERGROUND:
            self._complete_cleared_objectives()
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
            if self.fortress_progress >= floor and not self._fortress_floor_eligible(floor + 1):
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
            self._complete_cleared_objectives()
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
        if pool := SURFACE_POOLS.get(location):
            if (claim := self._surface_claim(location)) and (kind := claim.get("kind")):
                return kind
            if location == "forest":
                seed = self.shared_world.roster_seed if self.shared_world else self._surface_host.seed
                first = FOREST_ENEMIES[seed % len(FOREST_ENEMIES)]
                pool = (first, *(kind for kind in pool if kind != first))
            return pool[self._surface_generation(location) % len(pool)]
        if location in ROOM_POOLS or location in PACK_VARIANTS or location in FORTRESS_PACK_ROOMS:
            return self._pack_member(location, self.room_kills.get(location, 0))
        return HUNTING_GROUNDS[location].kind if location in HUNTING_GROUNDS else DANGERS.get(location)

    def _pack_member(self, location, index):
        # Expedition leaders and quest patrols retain their authored identities.
        if index == 0 and location == "fortress_slag":
            return "slag_hound"
        if index == 0 and location == "fortress_observatory":
            return "runestone_sentry"
        if index == 0 and location in FORTRESS_REGIONAL_GUARDS:
            return FORTRESS_REGIONAL_GUARDS[location]
        if location in FORTRESS_PACK_ROOMS and index == 2 and FORTRESS_ROOMS[location] == 3:
            return "furnace_keeper"
        if location in FORTRESS_PACK_ROOMS and index == 1:
            return "forge_sentinel" if FORTRESS_ROOMS[location] > 1 else "dwarf_guard"
        variants = PACK_VARIANTS.get(location, (DANGERS[location],))
        visit = self.cellar_visit_id if location in CELLAR_ROOMS else self.delve_id
        if visit > 1 and (pool := ROOM_POOLS.get(location)):
            return pool[(visit - 1 + index) % len(pool)]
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
            return 3 if FORTRESS_ROOMS[location] == 3 else 2
        if location not in PACKS:
            return int(location in DANGERS or location in HUNTING_GROUNDS)
        minimum, limit = PACKS[location]
        level = level if level is not None else self.delve_level or self.world.hero.level
        return min(limit, max(0, level - minimum + 1))

    def _room_remaining(self, location):
        if location == "old_cellar":
            return (0 if not self._cellar_level_eligible() or location in self.occupancies or self._surface_claim(location) else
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
            return self._surface_stats(location, kind)[0]
        if floor := FORTRESS_ROOMS.get(location):
            return self._expedition_level(fortress=True, floor=floor)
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

    def _hunt_eligible(self, kind, level, *, elite=False):
        hero = self.world.hero
        return (kind not in (None, "training") and abs(hero.level - level) <= 3
                and (not (elite or kind in ELITE_SKILLS) or 10 * hero.hp >= 7 * hero.max_hp))

    def _impulse_hunt_target(self):
        world = self.world
        if world.combat:
            enemy = world.actors[world.combat.enemy_id]
            return {"location": self.location, "kind": enemy.kind} if self._hunt_eligible(enemy.kind, enemy.level) else None
        choices = []
        _, point, _ = self.possession._view()
        if self.location in UNDERGROUND:
            plan = self._dungeon_plan()
            for place in plan.rooms:
                if not self._room_remaining(place):
                    continue
                kind = self._enemy_kind(place)
                if kind and self._hunt_eligible(kind, self._enemy_level(kind, location=place)):
                    if place == self.location or next_hop(self.location, place, plan) != self.location:
                        choices.append((dist(point, ARRIVALS[place]), place, kind))
        else:
            for place in ENCOUNTERS:
                position = self._surface_post(place)
                if not self._room_remaining(place):
                    continue
                kind = self._enemy_kind(place)
                level = self._enemy_visual_stats(place, kind)["level"]
                if self._hunt_eligible(kind, level):
                    choices.append((dist(point, position), place, kind))
            edges = unlocked_surface_edges(self.local_quests)
            for _, place, kind in sorted(choices):
                if place == self.location or plan_journey(self.location, place, extra_edges=edges):
                    return {"location": place, "kind": kind}
            return None
        if choices:
            _, place, kind = min(choices)
            return {"location": place, "kind": kind}
        return None

    def _impulse_hunt_speed(self):
        hunt = self.possession.hunt_run
        return hunt["speed"] if hunt else 1

    def _begin_impulse_hunt(self, target):
        world = self.world
        point = self.possession._view()[1] if self.travel and self.location not in UNDERGROUND else None
        if self.pastime and self.pastime.get("social_contact"):
            self._finish_social_contact(self.pastime, "interrupted")
        if thread := self._surface_host.conversations.get(self.active_conversation):
            self._close_thread(thread)
        if dialogue := self._conversation():
            self.finished_dialogue = dialogue["seq"]
        self.pastime = self.travel = self.journey = self.ambush = None
        if self.route_selection:
            self.policies["hero"].interrupt()
            self.route_selection = None
        self.retreating = False
        fear = target["kind"] in self.possession.hunt_fear
        if fear:
            self.minds["hero"].fear = min(100, self.minds["hero"].fear + 6)
        self.possession.hunt_run = {**target, "speed": 1.25 if fear else 1.5}
        if world.combat:
            world.start_rage()
        elif target["location"] != self.location:
            self._move(target["location"])
            if self.travel and point:
                trip = self.travel
                path = SURFACE.route(point, ARRIVALS[trip.destination])
                if path and len(path) >= 2:
                    speed = 4.6 * self._impulse_hunt_speed() * self._weather_speed(trip.origin, trip.destination)
                    length = sum(dist(a, b) for a, b in zip(path, path[1:]))
                    trip.approach = path
                    trip.end_tick = world.tick + max(2, ceil(length / (speed * TICK_SECONDS)))

    def _continue_impulse_hunt(self, now):
        hunt = self.possession.hunt_run
        if not hunt or self.world.combat:
            return False
        destination = hunt["location"]
        if self.ambush and self.location == self.ambush["site"]:
            destination = self.location
        if self.location == destination:
            kind = self._enemy_kind(destination)
            if self._room_remaining(destination) and kind and self._hunt_eligible(
                    kind, self._enemy_visual_stats(destination, kind)["level"]):
                self._start_combat(kind, now)
                if self.world.combat:
                    self.world.start_rage()
                    return True
        else:
            self._move(destination)
            if self.travel:
                return True
        self.possession.hunt_run = None
        return False

    def _finish_impulse_hunt(self, outcome):
        world = self.world
        rage = world.rage
        if not rage:
            return
        world.rage = self.possession.hunt_run = None
        kind = rage["enemy"]
        heavy = outcome == "defeat" or 5 * rage["damage_taken"] > 2 * world.hero.max_hp
        delta = -3 if heavy else 3 if outcome == "victory" else 0
        if heavy:
            self.possession.hunt_fear.add(kind)
        event = world.record("rage_outcome", "hero", enemy=kind, outcome=outcome, trust_change=delta,
                             rounds=rage["rounds"], received=rage["damage_taken"], encounter=rage["encounter_id"])
        self.minds["hero"].remember(f"rage:{event.seq}", "rage_" + outcome, (kind, self.location, "rage"),
                                    important=heavy, trust_change=delta)

    def _start_combat(self, kind, now, *, hunt=False):
        if self.location in ENCOUNTERS and not hunt:
            claim = self._surface_claim(self.location)
            if claim and claim.get("actor") != self._surface_claimant():
                return
        hero = self.world.hero
        if kind != "training" and (hunt or kind in ELITE_SKILLS or ENEMIES[kind][0] >= 4 * hero.damage):
            if hero.hp * 4 < hero.max_hp * 3 or kind in ELITE_SKILLS:
                if not self._use_tonic("bark_skin"):
                    self._use_tonic("ember_tonic")
            else:
                self._use_tonic("ember_tonic")
        if hunt:
            level, hp, damage = self._patrol_stats(kind)
            enemy_id = self.world.start_combat(kind, now, level=level, stats=(hp, damage),
                                               group_required=True, companions=self.party, bounty=18,
                                               reward_scale=self._combat_reward_scale(kind))
        elif self.location in UNDERGROUND:
            level = self._enemy_level(kind)
            slot = -1 if kind == "mimic" else self.room_kills.get(self.location, 0)
            enemy_id = self.world.start_combat(kind, now, level=level,
                                               stats=self._underground_stats(self.location, kind, level),
                                               group_required=kind in ELITE_SKILLS, room_slot=slot,
                                               reward_level_cap=self._dungeon_reward_cap(self.location),
                                               reward_scale=self._combat_reward_scale(kind),
                                               companions=self.party)
            if damage_taken := self.fortress_guard_damage.get(self.location):
                guard = self.world.actors[enemy_id]
                guard.hp = max(1, guard.max_hp - damage_taken)
        else:
            if self.location in SURFACE_COMBAT:
                level, hp, damage = self._surface_stats(self.location, kind)
                enemy_id = self.world.start_combat(kind, now, level=level, stats=(hp, damage), companions=self.party,
                                                   reward_scale=self._combat_reward_scale(kind))
            else:
                enemy_id = self.world.start_combat(kind, now, companions=self.party,
                                                   reward_scale=self._combat_reward_scale(kind))
            if self.location in ENCOUNTERS:
                claim = {"actor": self._surface_claimant(), "kind": kind,
                         "generation": self._surface_generation(self.location)}
                if self.location in SURFACE_COMBAT:
                    claim["stats"] = [level, hp, damage]
                self._surface_host.surface_claims[self.location] = claim
        if kind != "training" and enemy_id not in self.minds:
            self.minds[enemy_id] = Mind.from_seed(enemy_id, self.seed)
            self.policies[enemy_id] = DecisionPolicy(enemy_id, seed=self.seed)
        if (kind != "training" and enemy_id and self.first_named_prayer and self.minds["hero"].trust >= 65
                and self.occupancies.get("divine_invocation_trip") != hero.trips):
            self.occupancies["divine_invocation_trip"] = hero.trips
            self.world.record("divine_invocation", "hero", god_name=self.god_name, location=self.location)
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
        event = self.world.record("chest_opened", "hero", location=self.location)
        self._reward_hidden_stash(event, base_gold=3)
        supplies = CHEST_LOOT[self.location]
        find = self.world.effect_modifier("find") + self.world.gear.find
        roll = Random(f"chest-search:{self.seed}:{self.delve_id}:{self.location}").randrange(100)
        if (self.delve_level >= 5 and roll >= -find) or 0 <= roll < find:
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

    def _discard_for(self, item, rarity, upgrade, property_ids, *, allow_safe=False):
        if item not in GEAR or not allow_safe and PLACES[self.location].zone in SAFE_ZONES:
            return None
        if upgrade and self.keepsake_uid is not None:
            keepsake = next((index for index, stack in enumerate(self.backpack) if stack.uid == self.keepsake_uid), None)
            if keepsake is not None:
                return keepsake
        value = gear_price(Stack(item, rarity=rarity, property_ids=property_ids))
        significant = False
        if upgrade:
            slot = GEAR[item]
            equipped = self.equipment[slot]
            if equipped:
                old_score = self._gear_rating(equipped, self.equipment_rarity[slot], self.durability[slot],
                                              self.equipment_properties.get(slot, ()))[0]
                new_score = self._gear_rating(item, rarity, None, property_ids)[0]
                significant = new_score - old_score >= 1.5
        rare = RARITY_RANK[rarity] >= RARITY_RANK["blue"]
        if not significant and not rare:
            return None
        candidates = []
        for index, stack in enumerate(self.backpack):
            if stack.item == "potion" or stack.uid is not None and stack.uid == self.keepsake_uid:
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
        index = 0
        if self.pastime and self.pastime.get("dungeon_prep"):
            # Gather the supplies that prompted the hunt first.
            supplies = {"junk"} if self.world.hero.potions else {"junk", "potion"}
            index = next((position for position, drop in enumerate(items)
                          if (drop["item"] if isinstance(drop, dict) else drop) in supplies), 0)
        drop = items[index]
        item = drop["item"] if isinstance(drop, dict) else drop
        rarity = item_rarity(item, drop.get("rarity") if isinstance(drop, dict) else None)
        if item == "potion" and self.world.hero.potions:
            items.pop(index)
            return True
        properties = roll_properties(item, rarity, seed=f"{self.seed}:{self.next_item_uid}")
        upgrade = item in GEAR and self._has_ammunition(item) and self._is_upgrade(item, rarity, property_ids=properties)
        stowed = self.equipment[GEAR[item]] if upgrade else item
        discard = None
        if stowed is not None and not can_add(self.backpack, stowed):
            discard = self._discard_for(item, rarity, upgrade, properties)
            if discard is None:
                items.pop(index)
                return True
        essential = item in ("junk", "potion") or RARITY_RANK[rarity] >= RARITY_RANK["blue"]
        actions = ("take_loot",) if essential else ("take_loot", "leave_loot")
        choice = self._select("hero", "loot", "collect_supplies", {"item": item, "upgrade": upgrade},
                              actions, (self.location,))
        if not choice:
            return True
        items.pop(index)
        if choice.action_id == "take_loot":
            if discard is not None:
                stack = self.backpack.pop(discard)
                if stack.uid is not None and stack.uid == self.keepsake_uid:
                    price = gear_price(stack)
                    self.world.change_gold(price, "gear")
                    sold = self.world.record("keepsake_sold", "hero", item=stack.item, uid=stack.uid, price=price)
                    self._item_episode(stack, "item_sold", event=sold, reason="keepsake_sold")
                else:
                    self.world.record("loot_discarded", "hero", item=stack.item, quantity=stack.quantity,
                                      rarity=item_rarity(stack.item, stack.rarity), replacement=item,
                                      replacement_rarity=rarity)
                self._forget_item(stack.uid)
            scripted = isinstance(drop, dict) and drop.get("scripted")
            event = self.world.record("loot", "hero", item=item, rarity=rarity,
                                      **({"scripted": True} if scripted else {}))
            if item in GEAR:
                if self._equip_acquired_gear(item, rarity=rarity, acquisition="loot", event=event) and rarity == "purple":
                    self._observe_item_omen()
            else:
                self._add_pack_item(item)
                if item == "potion":
                    self.world.hero.potions += 1
        return True
