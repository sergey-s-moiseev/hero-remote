"""Автономный поход от ратуши до подземелья."""
from dataclasses import asdict, dataclass, replace
from math import ceil, dist
from random import Random

from .campaign_map import (DUNGEON, GUILD_PLACES, NEIGHBORS, PLACES, PORTAL, SAFE_ZONES, SIGHT_DISTANCE,
                           TAVERN_FLOORS, VISITS, dungeon_plan, map_snapshot, next_hop, tavern_stair_route, travel_path, visible_path)
from .decisions import Mind, choose, decision_options
from .equipment import random_equipment
from .flavor import CLASS_NAMES, ENEMY_NAMES, NPC_LINES, REPEAT_QUEST_LINES, TAVERN_QUEST_LINES
from .inventory import (BUY_PRICE, GEAR, MAX_DURABILITY, OUTFIT_ARMOR, RARITY_RANK, RARITY_ROLLS, REPLACEMENTS,
                        SELL_PRICE, SHIELD_ARMOR, SLOTS, UNARMED_DAMAGE, WEAPON_DAMAGE, Stack, add, can_add,
                        count, describe_item, equipment_rating, gear_price, item_bonuses, item_rarity, remove,
                        roll_rarity, shop_price)
from .policy import Context, DecisionPolicy
from .terrain import ENCOUNTERS
from .world import DIRECTIONS, ELITE_SKILLS, ENEMIES, ENEMY_LEVELS, TICK_SECONDS, World


NPCS = {
    "clerk": ("Архивариус по пропавшим делам", "town_hall", "house_1"),
    "innkeeper": ("Трактирщица «Сначала оплатите»", "tavern", "house_2"),
    "caretaker": ("Смотритель небесной приёмной", "temple", "house_3"),
    "guard": ("Дозорная по подозрительным лицам", "town_hall", "house_4"),
    "guild_registrar": ("Регистратор подвигов", "guild_reception", "guild_reception"),
    "guild_instructor": ("Наставница прикладного выживания", "guild_training", "guild_training"),
    "guild_ranker": ("Комиссар по выслуге приключений", "guild_office", "guild_office"),
    "guild_pet_trainer": ("Дрессировщик хвостатых кадров", "guild_kennel", "guild_kennel"),
    "blacksmith": ("Кузнец гарантийного отдела", "smithy", "smithy"),
    "tavern_server": ("Мира · официантка", "tavern", "tavern"),
    "guild_server": ("Тимон · официант гильдии", "guild_board", "guild_board"),
}
@dataclass(frozen=True)
class Adventurer:
    name: str
    role: str
    profession: str
    gender: str
    position: tuple
    level_offset: int
    weapon: str
    outfit: str
    shield: str | None = None

    @property
    def equipment(self):
        return {"main_hand": self.weapon, "outfit": self.outfit, "off_hand": self.shield}


ADVENTURERS = {
    "party_taya": Adventurer("Тая", "damage", "Маг", "female", (57.08, 13.53), 0, "mage_staff", "mage_robe"),
    "party_klim": Adventurer("Клим", "healer", "Лекарь", "male", (58.62, 19.86), -1, "healer_staff", "healer_robe"),
    "party_vara": Adventurer("Варя", "tank", "Воин", "female", (62.13, 21.12), 1, "war_axe", "plate_armor", "steel_shield"),
    "party_miron": Adventurer("Мирон", "tank", "Паладин", "male", (63.9, 18.9), 0, "longsword", "paladin_plate", "steel_shield"),
    "party_lada": Adventurer("Лада", "damage", "Охотник", "female", (57.8, 17.4), 0, "hunting_bow", "leather_armor"),
}
TAVERN_SEATS = ((1.71, -1.18), (1.71, -2.33))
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


QUESTS = {
    "field": QuestDefinition("Испытательный срок для обоих", "Победить чучело на учебном поле", 1, 16),
    "forest": QuestDefinition("Претензия на лесной участок", "Победить противника на Лесной меже", 2, 20),
    "archive": QuestDefinition("Выписка о наличии выписки", "Забрать выписку в подземном архиве", 3, 24, 1),
    "boss_room": QuestDefinition("Начальство покидает кабинет", "Победить Начальника отдела непрохождения", 5, 55, 2, "legendary"),
    "records_vault": QuestDefinition("Учесть неучтённое", "Найти ведомость в хранилище бланков", 4, 29, 2),
    "reliquary": QuestDefinition("Печать ушла в самоволку", "Одолеть голема и забрать печать", 4, 38, 2, "epic"),
    "pantry": QuestDefinition("Кладовая полного отсутствия", "Забрать опись из кладовой", 3, 22, 1),
    "antechamber": QuestDefinition("Снять с дежурства посмертно", "Зачистить подземную караульную", 3, 27, 1),
    "cistern": QuestDefinition("Пить после кипячения и зачистки", "Зачистить подземную цистерну", 4, 29),
    "pump_room": QuestDefinition("Насос не входит в страховку", "Зачистить насосную", 5, 34),
    "overseer_room": QuestDefinition("Ревизия подлежит ревизии", "Победить Ревизора окончательной инстанции", 5, 52, 2, "legendary"),
    "warden_room": QuestDefinition("Контрольная течь", "Победить Ризничего по протечкам в затопленной часовне", 5, 46, 2, "epic"),
}
QUEST_ROTATION = ("field", "forest", "archive", "boss_room", "records_vault", "cistern",
                  "pantry", "antechamber", "pump_room", "warden_room", "overseer_room")
RECOVERY_QUESTS = frozenset(("archive", "pantry", "records_vault"))
LESSONS = ((1, "Удар по предмету спора"), (2, "Самооборона по инструкции"), (3, "Доврачебное зельеварение"))
RANKS = ((0, "Вне штата"), (1, "Стажёр с печатью"), (3, "Штатный герой"), (6, "Ветеран отчётности"))
PRAYER_TICKS = 8
PRAYER_GAIN = 32
PEER_POTION_PRICE = 7
BOSS_DAMAGE = 9
HUNT_LOCATIONS = {"hunt_forest": "forest", "hunt_creek": "creek", "hunt_quarry": "quarry"}
PASTIME_LOCATIONS = {**HUNT_LOCATIONS, "tavern_drink": "tavern", "guild_chat": "guild_board"}
TAVERN_DRINK_COST = 2
TABLE_SCENE_TICKS = 24
DIALOGUE_EVENTS = {
    "quest_available": "guild_registrar", "quest_accepted": "guild_registrar", "quest_reward": "guild_registrar",
    "guild_training": "guild_instructor", "class_decision": "guild_instructor", "guild_rank": "guild_ranker",
    "trade": "innkeeper", "rest_started": "innkeeper", "smith_trade": "blacksmith", "gear_repaired": "blacksmith",
    "gear_replaced": "blacksmith", "prayer": "caretaker",
    "tavern_drink": "tavern_server",
}
DIALOGUE_MAX_TICKS = ceil(30 / TICK_SECONDS)
NPC_SHIFT_TICKS = 120
DANGERS = {"field": "training", "forest": "forest", "creek": "rat", "quarry": "fungus",
           "antechamber": "dungeon", "boss_room": "boss",
           "cistern": "bat", "pump_room": "rat", "reliquary": "seal_guard", "warden_room": "warden", "overseer_room": "overseer",
           "archive": "sporeling", "pantry": "rat", "records_vault": "crawler", "maintenance": "crawler",
           "exit_passage": "bat"}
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
TRIAL_TAGS = {"strike": "melee", "magic": "magic", "distract": "cunning"}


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


class Campaign:
    def __init__(self, seed=0):
        self.seed = seed
        self.world = World(seed)
        self.minds = {actor_id: Mind.from_seed(actor_id, seed) for actor_id in ("hero", *NPCS, *ADVENTURERS)}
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
        self.party = []
        self.adventurer_stock = {member: {"gold": 14, "potions": 1, "gear": {}} for member in ADVENTURERS}
        self.quest_cursor = 0
        self.guild_rotation = 0
        self.sign_wait_until = 0
        self.guild_rank = 0
        self.completed_quests = 0
        self.auction = None
        self.prayer_until = 0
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
        self.at_town_since = 0
        self.pastime = None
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

    def snapshot(self):
        world = self.world
        fight = world.combat
        combat = None
        if fight:
            enemy = world.actors[fight.enemy_id]
            combat = {"enemy_id": fight.enemy_id, "enemy_hp": enemy.hp,
                      "enemy_max_hp": enemy.max_hp, "round_id": fight.round_id,
                      "level": enemy.level, "elite_skill": world.elite_skill(), "slot": fight.room_slot}
            if self.location in RARE_ROOMS:
                combat.update(rarity=QUESTS[self.location].rarity)
        trip = asdict(self.travel) if self.travel else None
        if trip:
            trip["portal"] = {self.travel.origin, self.travel.destination} == PORTAL
            trip["path"] = () if trip["portal"] else self._travel_path(self.travel.origin, self.travel.destination)
            if {trip["origin"], trip["destination"]} == TAVERN_FLOORS:
                _, trip["heights"] = tavern_stair_route(trip["origin"])
        plan = self._dungeon_plan()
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
                "encounters": [{"location": location, "position": position, "kind": self._enemy_kind(location)}
                               for location, position in ENCOUNTERS.items()
                               if location not in self.occupancies],
                "room_encounters": [{"location": location, "count": self._room_remaining(location),
                                     "members": self._room_members(location),
                                     "first_slot": self.room_kills.get(location, 0)}
                                    for location in DANGERS
                                    if location in self.known_rooms
                                    and self._room_remaining(location)],
                "rare_enemies": [{"location": room, "kind": DANGERS[room],
                                  "level": self._enemy_level(DANGERS[room]), "rarity": QUESTS[room].rarity}
                                 for room in RARE_ROOMS if room in self.known_rooms
                                 and "dungeon_entry" in self.occupancies and room not in self.occupancies],
                "chest_visit": self._chest_visit(),
                "chests": [{"location": location, "open": chest["state"] == "open"}
                           for location, chest in self.chests.items() if chest["state"] != "revealed"],
                "corpses": [dict(corpse, enemy_id=enemy_id, position=ENCOUNTERS.get(corpse["location"]))
                            for enemy_id, corpse in self.corpses.items()],
                "hero": asdict(world.hero), "hero_class": CLASS_NAMES.get(world.hero.specialization),
                "enemy_names": ENEMY_NAMES, "prana": world.prana,
                "quest": self._quest_snapshot(self.quest) if self.quest else None,
                "quests": self._quest_log(),
                "party": [self._adventurer(member) for member in self.party],
                "guild_adventurers": [dict(self._adventurer(member), looking_for_group=member in self._group_candidates())
                                      for member in ADVENTURERS if member not in self.party],
                "tavern_guests": self._tavern_guests(),
                "known_map": map_snapshot(self.known_rooms, plan, self.known_corridors, lead), "combat": combat,
                "npcs": [{"id": actor_id, "label": label, "job": self.npc_jobs[actor_id],
                          "location": self._npc_location(actor_id, shop, home)}
                         for actor_id, (label, shop, home) in NPCS.items()],
                "inventory": [self._inventory_entry(stack) for stack in self.backpack],
                "inventory_capacity": SLOTS,
                "equipment": self.equipment.copy(),
                "equipment_details": {slot: describe_item(item, self.equipment_rarity[slot], visual=True)
                                      for slot, item in self.equipment.items() if item},
                "smith_stock": self._smith_stock_snapshot() if self.location == "smithy" else [],
                "sign_pending": world.pending_sign is not None,
                "sign_effects": {**world.sign_effects, **(fight.sign_effects if fight else {})},
                "sign_wait_until": self.sign_wait_until,
                "durability": {slot: {"current": value, "max": MAX_DURABILITY[slot]}
                               for slot, value in self.durability.items() if self.equipment[slot]},
                "equipment_rarity": self.equipment_rarity.copy(),
                "sign_ready_tick": world.sign_ready_tick, "rest_until": self.rest_until,
                "recovery_end_tick": world.recovery_end_tick, "healing_ready_tick": world.healing_ready_tick,
                "delve_id": self.delve_id,
                "delve_level": self.delve_level if self.location in DUNGEON else None}

    def _quest_snapshot(self, quest):
        definition = QUESTS[quest.template]
        return dict(asdict(quest), title=definition.title, objective=definition.objective,
                    level=quest.level or definition.level, xp=self._quest_xp(quest), rarity=definition.rarity,
                    group_required=definition.rarity != "common")

    def _quest_log(self):
        entries = [quest for quest in (self.quest, self.side_quest, self.tavern_quest)
                   if quest and quest.status != "rewarded"]
        return [self._quest_snapshot(quest) for quest in (*entries, *reversed(self.quest_history))]

    @staticmethod
    def _inventory_entry(stack):
        rarity = item_rarity(stack.item, stack.rarity)
        return dict(asdict(stack), rarity=rarity, **describe_item(stack.item, rarity))

    def _adventurer(self, member):
        adventurer = ADVENTURERS[member]
        stock = self.adventurer_stock[member]
        pet = stock.get("pet")
        return {"id": member, "name": adventurer.name, "role": ROLE_LABELS[adventurer.role],
                "class": adventurer.profession, "gender": adventurer.gender, "level": self._adventurer_level(member),
                "guild_position": adventurer.position, "equipment": adventurer.equipment,
                "pet": pet, "pet_skill": PET_SKILLS.get(pet), "pet_rank": stock.get("pet_rank", 0)}

    def _adventurer_level(self, member):
        offset = ADVENTURERS[member].level_offset
        return min(5, max(1, self.world.hero.level + offset))

    def _expedition_level(self):
        levels = [self.world.hero.level, *(self._adventurer_level(member) for member in self.party)]
        return ceil((sum(levels) / len(levels) * 3 + max(levels)) / 4)

    def _tavern_guests(self):
        guests = tuple(member for member in ADVENTURERS if member not in self.party)
        rotation = (self.seed + self.world.tick // 240) % len(guests)
        return [dict(self._adventurer(member), seat=seat) for member, seat in
                zip(guests[rotation:] + guests[:rotation], TAVERN_SEATS)]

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
            if event.kind not in NPC_LINES:
                continue
            if event.kind == "rest_started" and not self.rest_until:
                return None
            speech = event.details["speech"] if "speech" in event.details else self._dialogue_line(event)
            if not speech or speech["location"] != self.location:
                return None
            reading_ticks = ceil(max(3.5, 1.25 + len(speech["line"]) / 16) / TICK_SECONDS)
            if event.seq in self.playing_dialogues or (age < reading_ticks and event.seq != self.finished_dialogue):
                return {**speech, "seq": event.seq}
            return None
        return None

    def _dialogue_line(self, event):
        npc = DIALOGUE_EVENTS.get(event.kind)
        lines = NPC_LINES[event.kind]
        if event.kind in ("guild_chat", "party_formed", "adventurer_trade"):
            if self.location != "guild_board":
                return None
            npc = event.details.get("speaker_id")
            if not npc:
                npc = self.party[0] if event.kind == "party_formed" and self.party else "guild_server"
        elif event.kind == "quest_accepted" and event.details.get("location") == "tavern":
            npc = "innkeeper"
            lines = TAVERN_QUEST_LINES
        elif event.kind == "quest_reward" and sum(q.template == event.details.get("target")
                                                  for q in self.quest_history) > 1:
            lines = REPEAT_QUEST_LINES
        if npc in NPCS:
            speaker, workplace, _ = NPCS[npc]
            if event.kind == "rest_started":
                workplace = "tavern_upper"
            if self.location != workplace or self.npc_jobs[npc] != "work":
                return None
        elif npc in ADVENTURERS:
            speaker = ADVENTURERS[npc].name
        else:
            return None
        rng = Random(f"dialogue-v1:{self.seed}:{npc}:{event.seq}")
        return {"npc": npc, "location": self.location, "speaker": speaker, "line": rng.choice(lines)}

    def intervene(self, kind, request_id, now):
        world = self.world
        previous = world.pending_sign
        event = world.intervene(kind, request_id, now, extra_effects=self._sign_effects(kind),
                                location=self.location, allow_healing=not self.rest_until)
        if event and event is not previous and event is world.pending_sign:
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
        worn = [slot for slot, item in self.equipment.items() if item]
        names = []
        if kind == "positive":
            if any(MAX_DURABILITY[slot] - self.durability[slot] >= 4 for slot in worn):
                names.append("mend_gear")
            if hero.potions == 0 and can_add(self.backpack, "potion"):
                names.append("supply_potion")
            if len(self.backpack) < SLOTS:
                names.append("gift_gear")
            if hero.level < 5:
                names.append("boon_xp")
            if "ward" not in world.sign_effects and (fight or self.location in DUNGEON):
                names.append("ward")
            if fight and "foe_exposed" not in fight.sign_effects:
                names.append("foe_exposed")
        else:
            if any(self.durability[slot] > 4 for slot in worn):
                names.append("wear_gear")
            if hero.potions > 0 and count(self.backpack, "potion"):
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
        if effect in ("ward", "frailty"):
            world.sign_effects[effect] = 2
            return {"hits": 2}
        if effect in ("foe_exposed", "foe_barrier"):
            world.combat.sign_effects[effect] = 2
            return {"hits": 2, "enemy_id": world.combat.enemy_id}
        if effect in ("mend_gear", "wear_gear"):
            repairing = effect == "mend_gear"
            slots = [slot for slot, item in self.equipment.items() if item and (
                     MAX_DURABILITY[slot] - self.durability[slot] >= 4 if repairing else self.durability[slot] > 4)]
            slot = min(slots, key=lambda key: self.durability[key] / MAX_DURABILITY[key])
            before = self.durability[slot]
            value = min(MAX_DURABILITY[slot], before + 7 + hero.level) if repairing else max(1, before - 3 - hero.level)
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
            world.award_xp(8)
            return {"amount": 8}
        duration = 18 + 2 * hero.level
        self.sign_wait_until = world.tick + duration
        return {"duration_ticks": duration}

    def decide(self, observation):
        return choose(observation)

    def _observation(self, actor_id, situation, goal, facts, actions, tags):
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
        for event in events[previous:]:
            if event.kind in NPC_LINES:
                event.details["speech"] = self._dialogue_line(event)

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
        if conversation or world.combat or world.recovery_end_tick:
            return
        if self.location == "temple" and not self.travel and not self.rest_until:
            if world.tick < self.prayer_until:
                return
            hero = world.hero
            critical = hero.hp * 5 <= hero.max_hp * 2
            wounded = hero.hp * 4 < hero.max_hp * 3
            wants_prayer = critical or (world.prana <= 25 or wounded) and "prayer_skipped" not in self.occupancies
            if wants_prayer and world.can_restore_health(hero):
                if self._behavior and not critical and "prayer_chosen" not in self.occupancies:
                    choice = self._decide_behavior("hero", "temple_prayer", "decide_whether_to_pray",
                                                   {"prana": world.prana, "hp": hero.hp, "max_hp": hero.max_hp},
                                                   ("pray", "skip_prayer"), ("temple",), local_actions=("pray",))
                    if choice is None:
                        return
                    if choice.action_id == "skip_prayer":
                        self.occupancies["prayer_skipped"] = "checked"
                    else:
                        self.occupancies["prayer_chosen"] = "checked"
                if critical or "prayer_skipped" not in self.occupancies:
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
        if PLACES[self.location].zone in SAFE_ZONES and self._too_wounded_for_expedition():
            if not world.can_restore_health(world.hero) or self._rest():
                return
        if self._equip_spare():
            return
        if self.pastime and self._run_pastime(now):
            return
        if self._consider_pastime():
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
        choice = self._select("hero", kind, "survive", {"hp": world.hero.hp, "max_hp": world.hero.max_hp,
                                                       "effect": sign.details["effect"]}, options, tags)
        if not choice or not world.interpret(choice.interpretation_id, sign.seq):
            return
        self.minds["hero"].remember(sign.seq, kind, tags, important=True, interpretation_id=choice.interpretation_id)
        if choice.action_id == "reconsider":
            self.combat_stall.clear()
            self.retreating = PLACES[self.location].zone not in SAFE_ZONES and world.hero.hp * 2 < world.hero.max_hp
        elif choice.action_id == "pray":
            self._pray()

    def _combat_choices(self, now):
        world = self.world
        fight = world.combat
        for member in self.party:
            if member in fight.assistance or now >= fight.deadline:
                continue
            facts = world.combat_facts("hero")
            adventurer = ADVENTURERS[member]
            facts["role"] = adventurer.role
            facts["elite_skill"] = world.elite_skill()
            actions = ("assist_attack", "assist_guard")
            if facts["role"] == "healer" and facts["hp"] < facts["max_hp"] and world.can_restore_health(world.hero):
                actions += ("assist_heal",)
            aid = self._select(member, "party_combat", "protect_party", facts,
                               actions, (self.location,))
            if aid:
                action = aid.action_id
                if action == "assist_attack":
                    if adventurer.weapon == "hunting_bow":
                        stock = self.adventurer_stock[member]
                        pet = stock.get("pet")
                        action = "assist_hunt" if pet else "assist_shoot"
                        if pet and stock.get("pet_rank"):
                            fight.pet_support[pet] = stock["pet_rank"]
                    elif adventurer.weapon == "mage_staff":
                        action = "assist_spell"
                fight.assistance[member] = action
        for actor_id in ("hero", fight.enemy_id):
            if actor_id in fight.choices:
                continue
            original = world.combat_options(actor_id)
            actor = world.actors[actor_id]
            finishing = ()
            if actor_id == "hero":
                enemy = world.actors[fight.enemy_id]
                incoming = max((world.attack_damage(enemy, actor, action) for action in
                                world.combat_options(fight.enemy_id) if action in ("attack", "strike", "magic")),
                               default=0)
                if world.elite_skill() == "quake":
                    incoming += 8 + enemy.level
                if incoming and "frailty" in world.sign_effects:
                    incoming += 3
                if actor.hp > incoming and (not fight.group_required or fight.assistance):
                    barrier = 4 if "foe_barrier" in fight.sign_effects else 0
                    finishing = tuple(action for action in original if action in ("attack", "strike", "magic")
                                      and max(1, world.attack_damage(actor, enemy, action) - barrier) >= enemy.hp)
                if finishing:
                    original = finishing
                elif "potion" in original and actor.hp * 5 <= actor.max_hp * 3:
                    if world.potion_health(actor) > incoming:
                        original = ("potion",)
                    elif actor.hp > incoming:
                        original = tuple(action for action in original if action != "potion")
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
            if choices["hero"] == "potion":
                remove(self.backpack, "potion")
                world.record("potion_used", "hero", hp=world.hero.hp)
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
                if self.location not in DUNGEON:
                    self.occupancies[self.location] = "avoided"
                elif "hero" not in escaped:
                    if kind == "mimic" and self.location in self.chests:
                        self._leave_chest(self.chests[self.location])
                    elif kind != "mimic":
                        self._remove_room_enemy()
                self.retreating = self.retreating or "hero" in escaped
        elif event.kind == "victory":
            self.minds["hero"].remember(event.seq, "victory", tags, important=kind == "boss")
            self.minds[enemy_id].remember(event.seq, "defeat", ("hero",), important=kind == "boss")
            if self.location in DUNGEON:
                if kind != "mimic":
                    self._remove_room_enemy()
            else:
                self.occupancies[self.location] = "cleared"
            if kind == "mimic" and self.location in self.chests:
                self._leave_chest(self.chests[self.location])
            tamed = self._tame_enemy(kind)
            for member in self.party:
                stock = self.adventurer_stock[member]
                if stock.get("pet"):
                    stock["gold"] += 1
            if not tamed:
                self.corpses[enemy_id] = {"location": self.location, "kind": kind,
                                          "expires_tick": event.tick + CORPSE_TICKS}
                if self.location in DUNGEON:
                    slot = -1 if kind == "mimic" else self.room_kills.get(self.location, 1) - 1
                    self.corpses[enemy_id]["slot"] = slot
            level = event.details["level"]
            supplies = ("junk",) * (1 + int(self.location in DUNGEON and level >= 5))
            if (self.location in DUNGEON and kind != "mimic" and not self._room_remaining(self.location)
                    and (self._pack_size(self.location) >= 2 or self.location in RARE_ROOMS)):
                supplies += ("potion",)
            if tamed:
                supplies = tuple(item for item in supplies if item == "potion")
            self._drop_loot(supplies, level, source=None if tamed else kind)
            if self.location == "forest" and not world.hero.potions and world.hero.trips % 3 == 2:
                self.loot[self.location].append("potion")
            if (self.quest and self.quest.template == self.location and self.location != "forest"
                    and self.location not in RECOVERY_QUESTS and kind != "mimic"
                    and not self._room_remaining(self.location)):
                self._complete_quest()
            if (kind == "seal_guard" and self.side_quest and self.side_quest.status == "accepted"):
                self.world.record("quest_token", "hero", quest_id=self.side_quest.quest_id)
                self._complete_quest(self.side_quest)
        elif event.kind == "defeat":
            self.minds["hero"].remember(event.seq, "defeat", tags, important=True)
            self.minds[enemy_id].remember(event.seq, "victory", ("hero",), important=kind == "boss")
            self.location = "temple"
            self._finish_trip()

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
        return dungeon_plan(self.seed, self.layout_id)

    def _travel_path(self, origin, destination):
        if {origin, destination} <= DUNGEON:
            return self._dungeon_plan().path(origin, destination)
        return travel_path(origin, destination)

    def _walking_underground(self):
        return self.travel is not None and {self.travel.origin, self.travel.destination} <= DUNGEON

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
        origin = self.location
        hop = next_hop(origin, destination, self._dungeon_plan())
        if hop == origin:
            return
        path = self._travel_path(origin, hop)
        if not path:
            if self.route_selection:
                self.policies["hero"].complete(self.route_selection, success=False)
                self.route_selection = None
            self.world.record("route_blocked", "hero", destination=hop)
            return
        duration = 8
        if {origin, hop} != PORTAL and (len(path) > 2 or origin in GUILD_PLACES or hop in GUILD_PLACES or any(
                PLACES[place].zone in ("outdoors", "dungeon") for place in (origin, hop))):
            length = sum(dist(a, b) for a, b in zip(path, path[1:]))
            speed = (2.25 if {origin, hop} == TAVERN_FLOORS else
                     3.5 if origin in VISITS or hop in VISITS else 4.6)
            duration = max(duration, ceil(length / (speed * TICK_SECONDS)))
        self.travel = Travel(origin, hop, self.world.tick, self.world.tick + duration)
        self.world.record("travel_started", "hero", origin=origin, destination=hop)
        if self._walking_underground():
            self._explore_dungeon()

    def _arrive(self):
        trip = self.travel
        self.travel = None
        self.location = trip.destination
        self.world.record("arrived", "hero", origin=trip.origin, destination=self.location)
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
        if self.location in DUNGEON:
            if not self.delve_level:
                self.occupancies["dungeon_entry"] = "entered"
                self.delve_id += 1
                self.layout_id = self.delve_id
                self.known_rooms.clear()
                self.known_corridors.clear()
                self.delve_level = self._expedition_level()
                self.world.record("delve_started", "hero", delve_id=self.delve_id, level=self.delve_level)
            if trip.origin in DUNGEON:
                paths = self._dungeon_plan().paths
                edge = (trip.origin, trip.destination)
                self.known_corridors.add(edge if edge in paths else edge[::-1])
            self._discover_room(self.location)
        if self.location in CHEST_LOOT and self.location not in self.chests and (
                self.location not in ("pantry", "records_vault") or self.location not in self.occupancies):
            self.chests[self.location] = {"state": "closed", "noticed_tick": self.world.tick}

    def _drop_loot(self, supplies, level, *, source):
        items = self.loot.setdefault(self.location, [])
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

    def _finish_trip(self):
        if "dungeon_entry" in self.occupancies:
            self.world.record("delve_finished", "hero", delve_id=self.delve_id)
        self.occupancies.clear()
        self.room_kills.clear()
        self.delve_level = 0
        self.layout_id = 0
        self.known_rooms.clear()
        self.known_corridors.clear()
        self.corpses = {enemy: body for enemy, body in self.corpses.items() if body["location"] not in DUNGEON}
        self.loot.clear()
        self.chests.clear()
        if self.party:
            for member in self.party:
                stock = self.adventurer_stock[member]
                if stock.get("pet"):
                    stock["pet_expeditions"] = stock.get("pet_expeditions", 0) + 1
            self.world.record("party_disbanded", "hero")
            self.party.clear()
        self.retreating = False
        self.at_town_since = self.world.tick
        self.pastime = None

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
            "destinations": {action: PLACES[PASTIME_LOCATIONS[action]].label
                             for action in actions if action in PASTIME_LOCATIONS},
        }, actions, ("town", "guild_board", "forest"))
        if choice is None:
            return True
        action = choice.action_id
        self.next_pastime_trip = hero.trips + rng.randint(2, 4)
        if action == "pursue_quest":
            return False
        target = PASTIME_LOCATIONS[action]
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
        if action in HUNT_LOCATIONS:
            self._outside(now)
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
            self.world.record("quest_objective", "hero", quest_id=quest.quest_id, target=quest.template)

    def _pray(self):
        world = self.world
        hero = world.hero
        if (self.location != "temple" or self.travel or world.combat or world.recovery_end_tick
                or not world.can_restore_health(hero)
                or (world.prana >= 100 and hero.hp >= hero.max_hp)
                or world.tick < self.prayer_until):
            return
        gain = min(100 - world.prana, PRAYER_GAIN)
        world.prana += gain
        self.prayer_until = world.tick + PRAYER_TICKS
        healed = world.restore_health(hero, percent=10)
        if not healed:
            world.start_healing_cooldown()
        world.record("prayer", "hero", location=self.location, prana=gain, healed=healed)

    def _train_companion_pets(self):
        for member, stock in self.adventurer_stock.items():
            pet = stock.get("pet")
            rank = stock.get("pet_rank", 0)
            expedition = stock.get("pet_expeditions", 0)
            if (member in self.party or pet not in PET_SKILLS or rank >= len(PET_COSTS)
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

    def _guild_target(self):
        hero = self.world.hero
        if (hero.guild_training < len(LESSONS) and hero.level >= LESSONS[hero.guild_training][0]
                or self.world.class_options()):
            return "guild_training"
        if self.guild_rank + 1 < len(RANKS) and self.completed_quests >= RANKS[self.guild_rank + 1][0]:
            return "guild_office"
        if (not self.quest or self.quest.status != "accepted"
                or self.side_quest and self.side_quest.status == "objective_complete"):
            return "guild_reception"
        return None

    def _seek_prayer(self):
        world = self.world
        if (world.prana > 25 or self.location == "temple" or "prayer_skipped" in self.occupancies
                or not world.can_restore_health(world.hero)):
            return False
        self._move("temple")
        return True

    def _too_wounded_for_expedition(self):
        hero = self.world.hero
        return hero.hp * 100 <= hero.max_hp * self.world.balance.min_expedition_hp_percent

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
        if hero.hp * 4 < hero.max_hp * 3 and self._rest():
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
        self._move("field")

    def _guild(self):
        world = self.world
        hero = world.hero
        if self._seek_prayer() or (hero.hp * 4 < hero.max_hp * 3 and self._rest()):
            return
        if self._unload_pack():
            return
        if self._needs_replacement():
            self._move("smithy")
            return
        if self.occupancies.get("town_trial") == "pending":
            self._trial()
            return
        target = self._guild_target()
        if target and self.location != target:
            self._move(target)
        elif target == "guild_training":
            options = world.class_options()
            if options:
                choice = self._select("hero", "class_choice", "specialize", {}, options)
                if choice:
                    world.select_class(choice.action_id)
            else:
                _, lesson = LESSONS[hero.guild_training]
                hero.guild_training += 1
                world.award_xp(8)
                world.record("guild_training", "hero", skill=lesson, xp=8)
                if hero.guild_training == 1:
                    self.occupancies["town_trial"] = "pending"
        elif target == "guild_office":
            self.guild_rank += 1
            world.record("guild_rank", "hero", rank=RANKS[self.guild_rank][1])
        elif target == "guild_reception":
            self._guild_quest()
        else:
            if self._guild_trade() or self._check_party():
                return
            self._move("tavern" if self._can_buy_tavern_potion() else "field")

    def _group_candidates(self):
        candidates = tuple(ADVENTURERS)
        rotation = (self.seed + self.world.hero.trips) % len(candidates)
        count = len(candidates) if self._requires_party() else (
            (self.seed + self.world.hero.trips) % (len(candidates) + 1))
        return (candidates[rotation:] + candidates[:rotation])[:count]

    def _requires_party(self):
        return any(quest and quest.status == "accepted" and QUESTS[quest.template].rarity != "common"
                   for quest in (self.quest, self.side_quest))

    def _guild_trade(self):
        if "guild_trade_skipped" in self.occupancies:
            return False
        hero = self.world.hero
        can_restock = not hero.potions and can_add(self.backpack, "potion")
        offers = {}
        for member, stock in self.adventurer_stock.items():
            if member in self.party or f"traded:{member}" in self.occupancies:
                continue
            spare = next((stack for stack in self.backpack
                          if stack.item in GEAR and GEAR[stack.item] not in stock["gear"]), None)
            if spare:
                price = gear_price(spare)
                if can_restock and stock["potions"] and price >= 5:
                    offers.setdefault("barter_gear", (member, spare, 0))
                if stock["gold"] >= price:
                    offers.setdefault("sell_to_peer", (member, spare, price))
            if (can_restock and stock["potions"]
                    and hero.gold >= PEER_POTION_PRICE + self.world.balance.tavern_rest_cost):
                offers.setdefault("buy_from_peer", (member, None, PEER_POTION_PRICE))
        if not offers:
            return False
        if self.location != "guild_board":
            self._move("guild_board")
            return True
        actions = tuple(offers)
        choice = self._decide_behavior("hero", "guild_trade", "prepare_trip", {
            "gold": hero.gold,
            "offers": {action: {"partner": member, "item": spare.item if spare else "potion", "price": price}
                       for action, (member, spare, price) in offers.items()},
        }, (*actions, "keep_gold"), local_actions=actions)
        if not choice:
            return True
        action = choice.action_id
        if action == "keep_gold":
            self.occupancies["guild_trade_skipped"] = "checked"
            return False
        member, spare, price = offers[action]
        stock = self.adventurer_stock[member]
        accepted = self._decide_behavior(member, "guild_trade", "prepare_trip", {
            "price": price, "gold": stock["gold"], "potions": stock["potions"],
            "hero_offer": action, "item": spare.item if spare else "potion",
        }, ("accept_trade", "decline_trade"))
        if accepted is None:
            return True
        self.occupancies[f"traded:{member}"] = "checked"
        if accepted.action_id != "accept_trade":
            return False
        if spare:
            stock["gear"][GEAR[spare.item]] = asdict(spare)
            remove(self.backpack, spare.item)
        if action in ("barter_gear", "buy_from_peer"):
            stock["potions"] -= 1
            add(self.backpack, "potion")
            hero.potions += 1
        direction = 1 if action == "sell_to_peer" else -1
        hero.gold += direction * price
        stock["gold"] -= direction * price
        self.world.record("adventurer_trade", "hero", action=action, partner=ADVENTURERS[member].name,
                          item=spare.item if spare else "potion", rarity=spare.rarity if spare else None,
                          price=price, speaker_id=member)
        return True

    def _check_party(self):
        if not self._can_check_party():
            return False
        candidates = self._group_candidates()
        if self.location != "guild_board":
            self._move("guild_board")
            return True
        required = self._requires_party()
        local = ("form_party",) if required else ("form_party", "go_solo")
        actions = (*local, "recruit_one") if len(candidates) > 1 else local
        choice = self._decide_behavior("hero", "form_party", "prepare_trip", {
            "candidates": len(candidates), "roles": [ADVENTURERS[member].role for member in candidates],
            "boss_contract": self.quest.template == "boss_room", "target": self.quest.template,
            "companions_per_action": {"form_party": min(2, len(candidates)), "recruit_one": 1, "go_solo": 0},
        }, actions, ("guild_board",), local_actions=local, scope=self.quest.quest_id)
        if choice is None:
            return True
        if choice.action_id == "go_solo":
            self.occupancies["party_checked"] = "checked"
            return False
        hero_role = "tank" if self.world.hero.specialization == "class_knight" else "damage"
        preferred = ("healer", "damage" if hero_role == "tank" else "tank")
        limit = 1 if choice.action_id == "recruit_one" else 2
        if required:
            members = [next(member for member in candidates if ADVENTURERS[member].role == role)
                       for role in preferred[:limit]]
        else:
            ranked = sorted(candidates, key=lambda member: ADVENTURERS[member].role == hero_role)
            members = []
            for member in ranked:
                if self._behavior:
                    reply = self._decide_behavior(member, "join_party", "decide_whether_to_join",
                                                  {"role": ADVENTURERS[member].role, "target": self.quest.template,
                                                   "hero_level": self.world.hero.level, "party_size": limit + 1},
                                                  ("join_party", "decline_party"), ("guild_board",),
                                                  local_actions=("join_party",), scope=self.quest.quest_id)
                    if reply is None:
                        return True
                    if reply.action_id == "decline_party":
                        continue
                members.append(member)
                if len(members) == limit:
                    break
        self.occupancies["party_checked"] = "checked"
        if not members:
            return False
        self.party = members
        self.world.record("party_formed", "hero", members=[ADVENTURERS[member].name for member in self.party],
                          speaker_id=members[0])
        return True

    def _can_check_party(self):
        return (self.quest is not None and self.quest.status == "accepted" and self.quest.template in DUNGEON
                and ("party_checked" not in self.occupancies or self._requires_party() and not self.party)
                and bool(self._group_candidates()))

    def _guild_quest(self):
        world = self.world
        if self.side_quest and self.side_quest.status == "objective_complete":
            self._reward_quest(self.side_quest, gold=18)
        elif self.quest and self.quest.status == "objective_complete":
            self._reward_quest(self.quest, gold=world.balance.contract_base_gold + self.guild_rank)
        elif self.tavern_quest and (not self.quest or self.quest.status != "accepted"):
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
        if self.guild_rank < definition.rank:
            return False
        return level >= definition.level if target in DUNGEON else abs(level - definition.level) <= 1

    @staticmethod
    def _quest_xp(quest):
        definition = QUESTS[quest.template]
        return definition.xp + 5 * max(0, (quest.level or definition.level) - definition.level)

    def _reward_quest(self, quest, *, gold):
        world = self.world
        definition = QUESTS[quest.template]
        boost = max(0, (quest.level or definition.level) - definition.level)
        if quest.template in DUNGEON:
            gold += definition.level * 2 + boost * 4
        xp = self._quest_xp(quest)
        quest.status = "rewarded"
        self.completed_quests += 1
        self.quest_history.append(quest)
        self.quest_history = self.quest_history[-5:]
        world.hero.gold += gold
        world.award_xp(xp)
        event = world.record("quest_reward", "hero", quest_id=quest.quest_id, target=quest.template,
                             gold=gold, xp=xp, location="guild_reception")
        self.minds["guild_registrar"].remember(event.seq, "rewarded_quest", ("hero", "guild_reception"))

    def _trial(self):
        world = self.world
        mind = self.minds["hero"]
        self.occupancies["town_trial"] = "offered"
        unfamiliar = tuple(action for action in DIRECTIONS if TRIAL_TAGS[action] not in mind.preferences)
        choice = self._select("hero", "training", "practice", {}, unfamiliar + ("familiar_route",), ("town",))
        if not choice:
            return
        if choice.action_id in DIRECTIONS:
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
        if not world.can_restore_health(hero):
            return False
        cost = world.balance.tavern_rest_cost
        tavern_affordable = hero.gold >= cost and (hero.potions or hero.gold >= cost + BUY_PRICE["potion"])
        if not tavern_affordable:
            if self.location != "temple" and ("prayer_skipped" not in self.occupancies or hero.hp * 5 <= hero.max_hp * 2):
                self._move("temple")
                return True
            return False
        if self.location != "tavern_upper":
            self._move("tavern_upper")
            return True
        self.rest_paid = cost
        hero.gold -= self.rest_paid
        self.rest_until = world.tick + int(world.balance.tavern_rest_seconds / TICK_SECONDS)
        self.world.record("rest_started", "hero", location=self.location, cost=self.rest_paid)
        return True

    def _check_rest(self):
        if self.world.tick >= self.rest_until:
            self.rest_until = self.rest_paid = 0
            if self.location == "tavern_upper":
                healed = self.world.restore_health(self.world.hero, percent=15)
                self.world.record("rested", "hero", location=self.location, healed=healed)

    def _unload_pack(self):
        if len(self.backpack) < SLOTS - 2:
            return False
        spare = next((stack for stack in self.backpack if stack.item in GEAR), None)
        if self.location == "smithy" and spare and not self.auction:
            self._sell_spare(spare)
            return True
        if count(self.backpack, "junk"):
            if self.location == "market":
                self._run_auction()
            else:
                self._move("market")
            return True
        if spare:
            self._move("smithy")
            return True
        return False

    def _sell_spare(self, spare):
        self.world.hero.gold += gear_price(spare)
        remove(self.backpack, spare.item)
        self.world.record("smith_trade", "hero", action="sell_gear", item=spare.item,
                          rarity=item_rarity(spare.item, spare.rarity), gold=self.world.hero.gold)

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
        if hero.potions > 1:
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
        }, (*actions, "keep_gold"), ("tavern",), local_actions=actions)
        if not choice:
            return True
        action = choice.action_id
        if action == "keep_gold":
            self.occupancies["tavern_trade_skipped"] = "checked"
            return False
        if action == "sell_potion":
            remove(self.backpack, "potion")
            hero.potions -= 1
            hero.gold += SELL_PRICE["potion"]
            item = "potion"
        else:
            add(self.backpack, "potion")
            hero.potions += 1
            hero.gold -= BUY_PRICE["potion"]
            item = "potion"
        event = self.world.record("trade", "hero", action=action, item=item, gold=hero.gold)
        self.minds["innkeeper"].remember(event.seq, "trade", ("hero", item))
        return True

    def _smith_stock(self):
        hero = self.world.hero
        rng = Random(f"smith-v1:{self.seed}:{hero.trips}:{hero.level}")
        return {action: random_equipment(rng, hero.level, slots=(slot,), minimum=max(1, hero.level - 1))
                for action, slot in SMITH_ACTIONS.items()}

    def _smith_stock_snapshot(self):
        return [dict(item=item, price=shop_price(item), **describe_item(item))
                for item in self._smith_stock().values()]

    def _smith(self):
        if "smith_trade_skipped" in self.occupancies and not self._needs_replacement():
            return False
        hero = self.world.hero
        spare = next((stack for stack in self.backpack if stack.item in GEAR), None)
        worn = min((slot for slot in self.durability if self.equipment[slot]),
                   key=lambda slot: self.durability[slot] / MAX_DURABILITY[slot], default=None)
        actions = []
        if spare:
            actions.append("sell_gear")
        if worn and hero.gold and self.durability[worn] * 2 <= MAX_DURABILITY[worn]:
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
            "gold": hero.gold, "sell_item": spare.item if spare else None,
            "repair_item": self.equipment[worn] if worn else None,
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
            missing = MAX_DURABILITY[worn] - self.durability[worn]
            cost = min(hero.gold, ceil(missing / 2))
            restored = min(missing, cost * 2)
            hero.gold -= cost
            self._set_durability(worn, self.durability[worn] + restored)
            self.world.record("gear_repaired", "hero", item=self.equipment[worn],
                              rarity=self.equipment_rarity[worn], cost=cost, restored=restored)
        elif action == "replace_gear":
            item, price = REPLACEMENTS[replacement_slot]
            cost = min(hero.gold, price)
            hero.gold -= cost
            self._equip_upgrade(item)
            self.world.record("gear_replaced", "hero", item=item, rarity=self.equipment_rarity[replacement_slot], cost=cost)
        else:
            if action == "sell_gear":
                self._sell_spare(spare)
                return True
            else:
                item = upgrades[action]
                self._equip_upgrade(item)
                hero.gold -= shop_price(item)
            self.world.record("smith_trade", "hero", action=action, item=item,
                              rarity=self.equipment_rarity[GEAR[item]], gold=hero.gold)
        return True

    def _needs_replacement(self):
        return any(self.equipment[slot] is None for slot in REPLACEMENTS)

    def _is_upgrade(self, item, rarity=None):
        slot = GEAR[item]
        equipped = self.equipment[slot]
        if equipped is None:
            return True
        return equipment_rating(item, item_rarity(item, rarity)) > equipment_rating(equipped, self.equipment_rarity[slot])

    def _equip_upgrade(self, item, durability=None, rarity=None):
        slot = GEAR[item]
        previous = self.equipment[slot]
        bonus_before = self._gear_bonus(slot)
        if previous is not None:
            add(self.backpack, previous, self.durability[slot], self.equipment_rarity[slot])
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
        for index, stack in enumerate(self.backpack):
            slot = GEAR.get(stack.item)
            if slot and self.equipment[slot] is None and stack.durability != 0:
                self.backpack.pop(index)
                self._equip_upgrade(stack.item, stack.durability, stack.rarity)
                return True
        return False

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
        if not self._room_remaining(self.location) and self._check_chest(now):
            return
        if self.retreating or self._too_wounded_for_expedition():
            self.retreating = True
            self._move("square")
            return
        if self._collect_loot() or self.retreating:
            return
        kind = self._enemy_kind(self.location)
        hunting = self.pastime and self.pastime["target"] == self.location and self.pastime["action"] in HUNT_LOCATIONS
        passing_field = self.location == "field" and self.quest and self.quest.status == "accepted" and self.quest.template != "field"
        if (kind and self._room_remaining(self.location) and not passing_field
                and (self.location not in ("creek", "quarry") or hunting)):
            if self.location in RARE_ROOMS and not self.party:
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
            if hero.hp * 5 <= hero.max_hp * 3 and hero.potions and world.drink_potion(hero):
                remove(self.backpack, "potion")
                world.record("potion_used", "hero", hp=hero.hp)
                return
            self._start_combat(kind, now)
            return
        if hunting and self.location != "forest":
            self.retreating = True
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
            if self.quest and self.quest.template == "field":
                self._move("square")
            elif self.quest and self.quest.template == "forest":
                self._choose_route("creek", "forest", f"trip-{hero.trips}")
            else:
                self._choose_route("quarry", "dungeon_entry", f"trip-{hero.trips}")
        elif self.location == "creek":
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
            return FOREST_ENEMIES[(self.seed + self.world.hero.trips) % len(FOREST_ENEMIES)]
        if location in PACK_VARIANTS:
            return self._pack_member(location, self.room_kills.get(location, 0))
        return DANGERS.get(location)

    def _pack_member(self, location, index):
        variants = PACK_VARIANTS.get(location, (DANGERS[location],))
        return variants[index % len(variants)]

    def _room_members(self, location):
        first = self.room_kills.get(location, 0)
        return [self._pack_member(location, first + index) for index in range(self._room_remaining(location))]

    def _pack_size(self, location):
        if location not in PACKS:
            return int(location in DANGERS)
        minimum, limit = PACKS[location]
        level = self.delve_level or self.world.hero.level
        return min(limit, max(0, level - minimum + 1))

    def _room_remaining(self, location):
        if location in self.occupancies:
            return 0
        return max(0, self._pack_size(location) - self.room_kills.get(location, 0))

    def _remove_room_enemy(self):
        self.room_kills[self.location] = self.room_kills.get(self.location, 0) + 1
        if not self._room_remaining(self.location):
            self.occupancies[self.location] = "cleared"

    def _enemy_level(self, kind):
        level = self.delve_level or self._expedition_level()
        return max(ENEMY_LEVELS[kind], level) if kind in ELITE_SKILLS else level

    def _start_combat(self, kind, now):
        if self.location in DUNGEON:
            level = self._enemy_level(kind)
            hp, damage = ENEMIES[kind]
            if kind == "boss":
                damage = BOSS_DAMAGE
            if kind not in ELITE_SKILLS and kind != "mimic":
                # Packs fight in sequence, so individual enemies have less health.
                hp = hp * 3 // 5
                damage = max(4, damage - 3)
            growth = level - ENEMY_LEVELS[kind]
            slot = -1 if kind == "mimic" else self.room_kills.get(self.location, 0)
            enemy_id = self.world.start_combat(kind, now, level=level,
                                               stats=(max(12, hp + 4 * growth), max(3, damage + growth)),
                                               group_required=kind in ELITE_SKILLS, room_slot=slot)
        else:
            enemy_id = self.world.start_combat(kind, now)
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
        if Random(f"{self.seed}:{self.delve_id}:{self.location}").randrange(4) == 0:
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
        goal = f"{self.location}:{direct}"
        context = Context(episode, self.location, goal, "safe",
                          safe=True, equipment_version=self._equipment_version("hero"))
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
                old_score, _ = equipment_rating(equipped, self.equipment_rarity[slot])
                new_score, _ = equipment_rating(item, rarity)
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
