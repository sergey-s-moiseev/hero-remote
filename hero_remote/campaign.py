"""Автономный поход от ратуши до подземелья."""
from dataclasses import asdict, dataclass
from math import ceil, dist
from random import Random

from .campaign_map import DUNGEON, GUILD_PLACES, NEIGHBORS, PLACES, SAFE_ZONES, VISITS, map_snapshot, next_hop, travel_path
from .decisions import Mind, choose, decision_options
from .inventory import (BUY_PRICE, GEAR, MAX_DURABILITY, OUTFIT_ARMOR, RARITY_BONUS, RARITY_ROLLS, REPLACEMENTS,
                        SELL_PRICE, SKILLS_BY_SLOT, SLOTS, UNARMED_DAMAGE, WEAPON_DAMAGE, Stack, add, can_add,
                        count, equipment_rating, gear_price, item_rarity, remove, roll_rarity)
from .policy import Context, DecisionPolicy
from .terrain import ENCOUNTERS
from .world import DIRECTIONS, ENEMY_LEVELS, TICK_SECONDS, World


NPCS = {
    "clerk": ("Архивариус", "town_hall", "house_1"),
    "innkeeper": ("Трактирщица", "tavern", "house_2"),
    "caretaker": ("Смотритель", "temple", "house_3"),
    "guard": ("Дозорная", "town_hall", "house_4"),
    "guild_registrar": ("Распорядитель поручений", "guild_reception", "guild_reception"),
    "guild_instructor": ("Наставница", "guild_training", "guild_training"),
    "guild_ranker": ("Распорядитель рангов", "guild_office", "guild_office"),
    "blacksmith": ("Кузнец", "smithy", "smithy"),
}
ADVENTURERS = {
    "party_taya": ("Тая", "Урон", "damage", (57.08, 13.53)),
    "party_klim": ("Клим", "Лекарь", "healer", (58.62, 19.86)),
    "party_vara": ("Варя", "Танк", "tank", (62.13, 21.12)),
}


@dataclass(frozen=True)
class QuestDefinition:
    title: str
    objective: str
    level: int
    xp: int
    rank: int = 0
    rarity: str = "common"


QUESTS = {
    "field": QuestDefinition("Проверка на учебном поле", "Победить учебное чучело на поле", 1, 16),
    "forest": QuestDefinition("Расчистить лесную межу", "Победить противника на Лесной меже", 2, 20),
    "archive": QuestDefinition("Забрать выписку из архива", "Забрать выписку в архиве подземелья", 3, 24, 1),
    "boss_room": QuestDefinition("Одолеть начальника подземелья", "Победить начальника смены", 5, 55, 2, "legendary"),
    "records_vault": QuestDefinition("Найти ведомость в хранилище", "Найти ведомость в Хранилище бланков", 4, 29, 2),
    "reliquary": QuestDefinition("Пропавшая печать", "Одолеть печатного голема и забрать печать", 4, 38, 2, "epic"),
    "cistern": QuestDefinition("Очистить цистерну", "Победить пещерного нетопыря", 4, 29),
    "pump_room": QuestDefinition("Освободить насосную", "Победить крысу-трубогрыза", 5, 34),
}
QUEST_ROTATION = ("field", "forest", "archive", "boss_room", "records_vault")
FALLBACK_QUESTS = ("cistern", "pump_room")
LESSONS = ((1, "Основы удара"), (2, "Защитная стойка"), (3, "Походная медицина"))
RANKS = ((0, "Новичок"), (1, "Бронза"), (3, "Серебро"), (6, "Золото"))
PRAYER_TICKS = 8
PRAYER_GAIN = 32
BOSS_DAMAGE = 9
DIALOGUE_EVENTS = {
    "quest_available": "guild_registrar", "quest_accepted": "guild_registrar", "quest_reward": "guild_registrar",
    "guild_training": "guild_instructor", "class_decision": "guild_instructor", "guild_rank": "guild_ranker",
    "trade": "innkeeper", "rest_started": "innkeeper", "smith_trade": "blacksmith", "gear_repaired": "blacksmith",
    "gear_replaced": "blacksmith",
    "party_formed": "guild_registrar",
}
DIALOGUE_TICKS = 7
DANGERS = {"field": "training", "forest": "forest", "antechamber": "dungeon", "boss_room": "boss",
           "cistern": "bat", "pump_room": "rat", "reliquary": "seal_guard"}
RARE_ROOMS = ("boss_room", "reliquary")
FOREST_ENEMIES = ("forest", "boar", "fungus")
CHEST_LOOT = {"pantry": ("junk",), "records_vault": ("junk", "junk"), "cistern": ("potion", "junk")}
CHEST_NOTICE_TICKS = 6
CORPSE_TICKS = 40
ENEMY_GEAR = {"field": "pot_lid", "forest": "ironbound_rolling_pin", "antechamber": "guard_outfit",
              "boss_room": "guard_outfit", "reliquary": "guard_outfit", "pump_room": "ironbound_rolling_pin",
              "cistern": "pot_lid"}
DUNGEON_PATHS = {
    "dungeon_entry": "archive",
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


class Campaign:
    def __init__(self, seed=0):
        self.seed = seed
        self.world = World(seed)
        self.minds = {actor_id: Mind.from_seed(actor_id, seed) for actor_id in ("hero", *NPCS, *ADVENTURERS)}
        self.policies = {actor_id: DecisionPolicy(actor_id, seed=seed) for actor_id in self.minds}
        self.combat_selections = {}
        self._live_combat = None
        self.model_combat = False
        self.route_selection = None
        self.location = "square"
        self.travel = None
        self.quest = None
        self.side_quest = None
        self.quest_history = []
        self.party = []
        self.adventurer_stock = {member: {"gold": 14, "potions": 1, "gear": {}} for member in ADVENTURERS}
        self.quest_cursor = 0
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
        self.occupancies = {}
        self.loot = {}
        self.chests = {}
        self.corpses = {}
        self.delve_id = 0
        self.rest_until = 0
        self.rest_paid = 0
        self.at_town_since = 0
        self.combat_stall = {}
        self.npc_jobs = {actor_id: "work" for actor_id in NPCS}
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

    def snapshot(self):
        world = self.world
        fight = world.combat
        combat = None
        if fight:
            enemy = world.actors[fight.enemy_id]
            combat = {"enemy_id": fight.enemy_id, "enemy_hp": enemy.hp,
                      "enemy_max_hp": enemy.max_hp, "round_id": fight.round_id,
                      "level": ENEMY_LEVELS[enemy.kind]}
            if self.location in RARE_ROOMS:
                combat.update(rarity=QUESTS[self.location].rarity, level=QUESTS[self.location].level)
        trip = asdict(self.travel) if self.travel else None
        if trip:
            trip["path"] = travel_path(self.travel.origin, self.travel.destination)
        return {"tick": world.tick, "location": self.location,
                "travel": trip, "conversation": self._conversation(),
                "guild_rank": RANKS[self.guild_rank][1],
                "guild_skills": [name for _, name in LESSONS[:world.hero.guild_training]],
                "auction": self.auction, "praying": world.tick < self.prayer_until,
                "encounters": [{"location": location, "position": position, "kind": self._enemy_kind(location)}
                               for location, position in ENCOUNTERS.items()
                               if location not in self.occupancies],
                "room_encounters": [{"location": location, "kind": kind} for location, kind in DANGERS.items()
                                    if f"encounter_seen:{location}" in self.occupancies
                                    and location not in self.occupancies],
                "rare_enemies": [{"location": room, "kind": DANGERS[room],
                                  "level": QUESTS[room].level, "rarity": QUESTS[room].rarity}
                                 for room in RARE_ROOMS if room in self.known_rooms
                                 and "dungeon_entry" in self.occupancies and room not in self.occupancies],
                "chests": [{"location": location, "open": chest["state"] == "open"}
                           for location, chest in self.chests.items() if chest["state"] != "revealed"],
                "corpses": [dict(corpse, enemy_id=enemy_id, position=ENCOUNTERS.get(corpse["location"]))
                            for enemy_id, corpse in self.corpses.items()],
                "hero": asdict(world.hero), "prana": world.prana,
                "quest": self._quest_snapshot(self.quest) if self.quest else None,
                "quests": self._quest_log(),
                "party": [self._adventurer(member) for member in self.party],
                "guild_adventurers": [dict(self._adventurer(member), looking_for_group=member in self._group_candidates())
                                      for member in ADVENTURERS if member not in self.party],
                "known_map": map_snapshot(self.known_rooms), "combat": combat,
                "npcs": [{"id": actor_id, "label": label, "job": self.npc_jobs[actor_id],
                          "location": shop if self.npc_jobs[actor_id] == "work" else home}
                         for actor_id, (label, shop, home) in NPCS.items()],
                "inventory": [self._inventory_entry(stack) for stack in self.backpack],
                "inventory_capacity": SLOTS,
                "equipment": self.equipment.copy(), "sign_pending": world.pending_sign is not None,
                "durability": {slot: {"current": value, "max": MAX_DURABILITY[slot]}
                               for slot, value in self.durability.items() if self.equipment[slot]},
                "equipment_rarity": self.equipment_rarity.copy(),
                "sign_ready_tick": world.sign_ready_tick, "rest_until": self.rest_until,
                "recovery_end_tick": world.recovery_end_tick,
                "delve_id": self.delve_id}

    @staticmethod
    def _quest_snapshot(quest):
        definition = QUESTS[quest.template]
        return dict(asdict(quest), title=definition.title, objective=definition.objective,
                    level=definition.level, xp=definition.xp, rarity=definition.rarity,
                    group_required=definition.rarity != "common")

    def _quest_log(self):
        entries = [quest for quest in (self.quest, self.side_quest)
                   if quest and quest.status != "rewarded"]
        return [self._quest_snapshot(quest) for quest in (*entries, *reversed(self.quest_history))]

    @staticmethod
    def _inventory_entry(stack):
        rarity = item_rarity(stack.item, stack.rarity)
        return dict(asdict(stack), rarity=rarity, slot=GEAR.get(stack.item),
                    skill_bonus=RARITY_BONUS[rarity] if stack.item in GEAR else 0)

    def _adventurer(self, member):
        name, role, _, guild_position = ADVENTURERS[member]
        return {"id": member, "name": name, "role": role,
                "guild_position": guild_position,
                "equipment": {slot: gear["item"] for slot, gear in self.adventurer_stock[member]["gear"].items()}}

    def _conversation(self):
        for event in reversed(self.world.events[-12:]):
            if self.world.tick >= event.tick + DIALOGUE_TICKS:
                break
            npc = DIALOGUE_EVENTS.get(event.kind)
            if npc and self.location == NPCS[npc][1] and self.npc_jobs[npc] == "work":
                return {"npc": npc, "seq": event.seq, "location": self.location}
        return None

    def intervene(self, kind, request_id, now):
        world = self.world
        previous = world.pending_sign
        event = world.intervene(kind, request_id, now)
        if event and event is not previous and event is world.pending_sign:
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

    def _policy_select(self, actor_id, situation, goal, facts, actions, context, tags, *, now=None):
        observation = self._observation(actor_id, situation, goal, facts, actions, tags)
        provider = self.decide
        if self._live_combat and situation == "combat":
            provider = lambda obs: self._live_combat.decide(self.world, obs, now)
        selection = self.policies[actor_id].select(observation, context, provider)
        if selection:
            self._record_choice(actor_id, situation, selection.decision, selection.source)
        return selection

    def _equipment_version(self, actor_id):
        if actor_id != "hero":
            return "creature"
        return "/".join(f"{item}:{self.equipment_rarity[slot]}" if item else "-"
                        for slot, item in sorted(self.equipment.items()))

    def advance(self, now):
        world = self.world
        if world.paused:
            return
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
        if world.tick % 120 == 0:
            self._npc_routines()
        if PLACES[self.location].zone in SAFE_ZONES and (world.tick - self.at_town_since) % 40 == 0:
            self.minds["hero"].recover_in_town()
        if world.combat:
            return
        if self.location == "temple" and not self.travel and not self.rest_until:
            if world.tick < self.prayer_until:
                return
            if world.prana <= 25:
                self._pray()
                return
        if world.recovery_end_tick:
            return
        if self.travel:
            if world.tick >= self.travel.end_tick:
                self._arrive()
            return
        if self.rest_until:
            self._check_rest()
            return
        if fight:
            return
        if self._equip_spare():
            return
        if self.location in GUILD_PLACES:
            self._guild()
        elif PLACES[self.location].zone == "town":
            self._town()
        else:
            self._outside(now)

    def _npc_routines(self):
        for actor_id, (_, shop, home) in NPCS.items():
            if shop == home:
                continue
            choice = self._select(actor_id, "routine", "manage_duties",
                                  {"previous_job": self.npc_jobs[actor_id], "shift": self.world.tick // 120,
                                   "place": shop}, ("work", "take_break"), ("town",))
            if choice and choice.action_id != self.npc_jobs[actor_id]:
                self.npc_jobs[actor_id] = choice.action_id
                self.world.record("npc_routine", actor_id, job=choice.action_id)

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
            facts["role"] = ADVENTURERS[member][2]
            actions = ("assist_attack", "assist_guard")
            if facts["role"] == "healer" and facts["hp"] < facts["max_hp"]:
                actions += ("assist_heal",)
            aid = self._select(member, "party_combat", "protect_party", facts,
                               actions, (self.location,))
            if aid:
                fight.assistance[member] = aid.action_id
        for actor_id in ("hero", fight.enemy_id):
            if actor_id in fight.choices:
                continue
            original = world.combat_options(actor_id)
            actor = world.actors[actor_id]
            if actor_id == "hero" and "potion" in original and actor.hp * 5 <= actor.max_hp * 3:
                enemy = world.actors[fight.enemy_id]
                damage = actor.damage + actor.guild_training + actor.skill_bonuses.get("attack", 0) - enemy.armor
                if enemy.hp > max(1, damage) or actor.hp <= enemy.damage:
                    original = ("potion",)
            options = tuple(action for action in original
                            if self.combat_stall.get(f"{actor_id}:{action}", 0) < 3)
            facts = world.combat_facts(actor_id)
            enemy_kind = facts["enemy_kind"]
            opponent = fight.enemy_id if actor_id == "hero" else "hero"
            risk = "finishing" if facts["enemy_hp"] <= world.actors[actor_id].damage else "threat"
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
            if event.details["damage"] or "potion" in choices.values() or event.details["escaped"]:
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
                self.occupancies[self.location] = "avoided"
                self.retreating = self.retreating or "hero" in escaped
        elif event.kind == "victory":
            self.minds["hero"].remember(event.seq, "victory", tags, important=kind == "boss")
            self.minds[enemy_id].remember(event.seq, "defeat", ("hero",), important=kind == "boss")
            self.occupancies[self.location] = "cleared"
            self.corpses[enemy_id] = {"location": self.location, "kind": kind,
                                      "expires_tick": event.tick + CORPSE_TICKS}
            gear = "guard_outfit" if kind == "mimic" else ENEMY_GEAR.get(self.location)
            self._drop_loot(("junk",), gear, ENEMY_LEVELS[kind])
            if self.location == "forest" and not world.hero.potions and world.hero.trips % 3 == 2:
                self.loot[self.location].append("potion")
            if (self.quest and self.quest.template == self.location
                    and self.location in ("field", "boss_room", *FALLBACK_QUESTS)):
                self._complete_quest()
            if (kind == "seal_guard" and self.side_quest and self.side_quest.status == "accepted"):
                self.world.record("quest_token", "hero", quest_id=self.side_quest.quest_id)
                self._complete_quest(self.side_quest)
        elif event.kind == "defeat":
            self.minds["hero"].remember(event.seq, "defeat", tags, important=True)
            self.minds[enemy_id].remember(event.seq, "victory", ("hero",), important=kind == "boss")
            self.location = "temple"
            self._finish_trip()

    def _move(self, destination):
        origin = self.location
        hop = next_hop(origin, destination)
        if hop == origin:
            return
        path = travel_path(origin, hop)
        if not path:
            if self.route_selection:
                self.policies["hero"].complete(self.route_selection, success=False)
                self.route_selection = None
            self.world.record("route_blocked", "hero", destination=hop)
            return
        duration = 8
        if len(path) > 2 or origin in GUILD_PLACES or hop in GUILD_PLACES or any(
                PLACES[place].zone == "outdoors" for place in (origin, hop)):
            length = sum(dist(a, b) for a, b in zip(path, path[1:]))
            speed = 3.5 if origin in VISITS or hop in VISITS else 4.6
            duration = max(duration, ceil(length / (speed * TICK_SECONDS)))
        self.travel = Travel(origin, hop, self.world.tick, self.world.tick + duration)
        self.world.record("travel_started", "hero", origin=origin, destination=hop)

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
            if self.location == "dungeon_entry" and self.location not in self.occupancies:
                self.occupancies[self.location] = "entered"
                self.delve_id += 1
                self.world.record("delve_started", "hero", delve_id=self.delve_id)
            if self.location not in self.known_rooms:
                self.known_rooms.add(self.location)
                self.world.record("room_discovered", "hero", room=self.location)
            if self.location in DANGERS:
                self.occupancies[f"encounter_seen:{self.location}"] = "seen"
        if self.location in CHEST_LOOT and self.location not in self.chests and (
                self.location not in ("pantry", "records_vault") or self.location not in self.occupancies):
            self.chests[self.location] = {"state": "closed", "noticed_tick": self.world.tick}

    def _drop_loot(self, supplies, gear, level):
        items = self.loot.setdefault(self.location, [])
        if gear:
            roll = Random(f"gear:{self.seed}:{self.delve_id}:{self.world.tick}:{self.location}").randrange(RARITY_ROLLS)
            rarity = roll_rarity(roll, level)
            resale_drop = (self.seed + self.world.hero.trips) % 4 == 0
            if RARITY_BONUS[rarity] or self._is_upgrade(gear, rarity) or resale_drop:
                items.append({"item": gear, "rarity": rarity})
        items.extend(supplies)

    def _finish_trip(self):
        if "dungeon_entry" in self.occupancies:
            self.world.record("delve_finished", "hero", delve_id=self.delve_id)
        self.occupancies.clear()
        self.loot.clear()
        self.chests.clear()
        if self.party:
            self.world.record("party_disbanded", "hero")
            self.party.clear()
        self.retreating = False
        self.at_town_since = self.world.tick

    def _complete_quest(self, quest=None):
        quest = quest or self.quest
        if quest and quest.status == "accepted":
            if QUESTS[quest.template].rarity != "common" and not self.party:
                return
            quest.status = "objective_complete"
            self.world.record("quest_objective", "hero", quest_id=quest.quest_id)

    def _pray(self):
        world = self.world
        if (self.location != "temple" or self.travel or world.combat or world.prana >= 100
                or world.tick < self.prayer_until):
            return
        gain = min(100 - world.prana, PRAYER_GAIN)
        world.prana += gain
        self.prayer_until = world.tick + PRAYER_TICKS
        world.record("prayer", "hero", location=self.location, prana=gain)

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

    def _town(self):
        if self._conversation():
            return
        world = self.world
        hero = world.hero
        if world.prana <= 25 and self.location != "temple":
            self._move("temple")
            return
        if self.auction:
            if self.location != "market":
                self._move("market")
            else:
                self._run_auction()
            return
        if hero.hp * 4 < hero.max_hp * 3:
            self._rest()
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
        if self._conversation():
            return
        world = self.world
        hero = world.hero
        if world.prana <= 25 or hero.hp * 4 < hero.max_hp * 3:
            self._move("temple" if world.prana <= 25 else "tavern")
            return
        if self._needs_replacement():
            self._move("smithy")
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
                    self._trial()
        elif target == "guild_office":
            self.guild_rank += 1
            world.record("guild_rank", "hero", rank=RANKS[self.guild_rank][1])
        elif target == "guild_reception":
            self._guild_quest()
        else:
            if self._guild_trade() or self._check_party():
                return
            self._move("tavern" if hero.potions == 0 and hero.gold >= BUY_PRICE["potion"] else "field")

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
            if can_restock and stock["potions"] and hero.gold >= 7:
                offers.setdefault("buy_from_peer", (member, None, 7))
        if not offers:
            return False
        if self.location != "guild_board":
            self._move("guild_board")
            return True
        choice = self._select("hero", "guild_trade", "prepare_trip", {"gold": hero.gold}, offers.keys())
        if not choice:
            return False
        action = choice.action_id
        member, spare, price = offers[action]
        self.occupancies[f"traded:{member}"] = "checked"
        accepted = self._select(member, "guild_trade", "prepare_trip", {"price": price}, ("accept_trade", "decline_trade"))
        if not accepted or accepted.action_id != "accept_trade":
            return False
        stock = self.adventurer_stock[member]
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
        self.world.record("adventurer_trade", "hero", action=action, partner=ADVENTURERS[member][0],
                          item=spare.item if spare else "potion", price=price)
        return True

    def _check_party(self):
        if self.location == "guild_board" and self.party:
            recent = self.world.events[-6:]
            return any(event.kind == "party_formed" and self.world.tick - event.tick < DIALOGUE_TICKS
                       for event in recent)
        if not self._can_check_party():
            return False
        candidates = self._group_candidates()
        if self.location != "guild_board":
            self._move("guild_board")
            return True
        actions = ("form_party",) if self._requires_party() else ("form_party", "go_solo")
        choice = self._select("hero", "form_party", "prepare_trip",
                              {"candidates": len(candidates), "boss_contract": self.quest.template == "boss_room"},
                              actions, ("guild_board",))
        if choice is None:
            return True
        self.occupancies["party_checked"] = "checked"
        if choice.action_id != "form_party":
            return False
        hero_role = "tank" if self.world.hero.specialization == "class_knight" else "damage"
        self.party = sorted(candidates, key=lambda member: ADVENTURERS[member][2] == hero_role)[:2]
        self.world.record("party_formed", "hero", members=[ADVENTURERS[member][0] for member in self.party])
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
            self._reward_quest(self.quest, gold=8 + self.guild_rank)
        elif not self.quest or self.quest.status != "available" or not self._quest_eligible(self.quest.template):
            available = [room for room in QUEST_ROTATION if self._quest_eligible(room)]
            if not available:
                available = [room for room in FALLBACK_QUESTS if self._quest_eligible(room)]
            target = available[self.quest_cursor % len(available)]
            self.quest_cursor += 1
            self.quest = Quest(self.quest_cursor, target, "available")
            world.record("quest_available", "guild_registrar", quest_id=self.quest.quest_id, target=target)
        else:
            target = self.quest.template
            if target in ("boss_room", "records_vault") and self.side_quest is None and self._quest_eligible("reliquary"):
                self.side_quest = Quest("dungeon_seal", "reliquary", "available")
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
        if self._select("hero", "quest", "prepare_trip", {"target": target}, ("accept_quest",)):
            quest.status = "accepted"
            self.world.record("quest_accepted", "hero", quest_id=quest.quest_id, target=target,
                              location="guild_reception")

    def _quest_eligible(self, target):
        definition = QUESTS[target]
        return self.guild_rank >= definition.rank and abs(self.world.hero.level - definition.level) <= 1

    def _reward_quest(self, quest, *, gold):
        world = self.world
        xp = QUESTS[quest.template].xp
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
        unfamiliar = tuple(action for action in DIRECTIONS if TRIAL_TAGS[action] not in mind.preferences)
        choice = self._select("hero", "training", "practice", {}, unfamiliar + ("familiar_route",), ("town",))
        if not choice:
            return
        self.occupancies["town_trial"] = "offered"
        if choice.action_id in DIRECTIONS:
            event = world.record("trial", "hero", action=choice.action_id, location=self.location, success=True)
            mind.remember(event.seq, "trial", ("town",), direction=TRIAL_TAGS[choice.action_id], success=True)

    def _rest(self):
        hero = self.world.hero
        tavern_affordable = hero.gold >= 5 and (hero.potions or hero.gold >= 5 + BUY_PRICE["potion"])
        actions = ("rest_tavern", "rest_temple") if tavern_affordable else ("rest_temple",)
        choice = self._select("hero", "rest", "recover", {"gold": hero.gold}, actions)
        if not choice:
            return
        destination = choice.action_id.removeprefix("rest_")
        if self.location != destination:
            self._move(destination)
            return
        self.rest_paid = 5 if destination == "tavern" else 0
        hero.gold -= self.rest_paid
        duration = 120 if self.rest_paid else 240
        self.rest_until = self.world.tick + duration
        self.world.record("rest_started", "hero", location=destination, cost=self.rest_paid)

    def _check_rest(self):
        if self.world.tick >= self.rest_until:
            self.world.hero.hp = self.world.hero.max_hp
            self.rest_until = self.rest_paid = 0
            self.world.record("rested", "hero", location=self.location)

    def _trade(self):
        hero = self.world.hero
        actions = []
        if count(self.backpack, "junk"):
            if self.location != "market":
                self._move("market")
            else:
                self._run_auction()
            return True
        if hero.potions > 1:
            actions.append("sell_potion")
        if hero.gold >= BUY_PRICE["potion"] and not hero.potions and can_add(self.backpack, "potion"):
            actions.append("buy_potion")
        if not actions:
            return False
        if self.location != "tavern":
            self._move("tavern")
            return True
        choice = self._select("hero", "trade", "prepare_trip", {"gold": hero.gold, "hp": hero.hp}, actions)
        if not choice:
            return False
        action = choice.action_id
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

    def _smith(self):
        hero = self.world.hero
        spare = next((stack for stack in self.backpack if stack.item in GEAR), None)
        worn = min((slot for slot in self.durability if self.equipment[slot]),
                   key=lambda slot: self.durability[slot] / MAX_DURABILITY[slot], default=None)
        actions = []
        if spare:
            actions.append("sell_gear")
        if worn and hero.gold and self.durability[worn] * 2 <= MAX_DURABILITY[worn]:
            actions.append("repair_gear")
        upgrades = {"upgrade_weapon": "fine_rolling_pin", "upgrade_outfit": "fine_outfit"}
        for action, item in upgrades.items():
            slot = GEAR[item]
            previous = self.equipment[slot]
            if (hero.gold >= BUY_PRICE[item] and self._is_upgrade(item)
                    and (previous is None or can_add(self.backpack, previous))):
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
        choice = self._select("hero", "smith", "prepare_trip", {"gold": hero.gold}, actions)
        if not choice:
            return False
        action = choice.action_id
        if action == "repair_gear":
            missing = MAX_DURABILITY[worn] - self.durability[worn]
            cost = min(hero.gold, ceil(missing / 2))
            restored = min(missing, cost * 2)
            hero.gold -= cost
            self._set_durability(worn, self.durability[worn] + restored)
            self.world.record("gear_repaired", "hero", item=self.equipment[worn], cost=cost, restored=restored)
        elif action == "replace_gear":
            item, price = REPLACEMENTS[replacement_slot]
            cost = min(hero.gold, price)
            hero.gold -= cost
            self._equip_upgrade(item)
            self.world.record("gear_replaced", "hero", item=item, cost=cost)
        else:
            if action == "sell_gear":
                item = spare.item
                hero.gold += gear_price(spare)
                remove(self.backpack, item)
            else:
                item = upgrades[action]
                self._equip_upgrade(item)
                hero.gold -= BUY_PRICE[item]
            self.world.record("smith_trade", "hero", action=action, item=item, gold=hero.gold)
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
        self.world.hero.skill_bonuses = {skill: RARITY_BONUS[self.equipment_rarity[slot]]
                                        for slot, skills in SKILLS_BY_SLOT.items()
                                        if self.equipment[slot] and RARITY_BONUS[self.equipment_rarity[slot]]
                                        for skill in skills}

    def _gear_bonus(self, slot):
        item = self.equipment[slot]
        if slot == "main_hand":
            return WEAPON_DAMAGE[item] if item is not None else UNARMED_DAMAGE
        if item is None:
            return 0
        return OUTFIT_ARMOR[item] if slot == "outfit" else 1

    def _apply_bonus_delta(self, slot, previous_bonus):
        delta = self._gear_bonus(slot) - previous_bonus
        if slot == "main_hand":
            self.world.hero.damage += delta
        else:
            self.world.hero.armor += delta

    def _set_durability(self, slot, value):
        previous_bonus = self._gear_bonus(slot)
        item = self.equipment[slot]
        if value == 0:
            self.equipment[slot] = None
            self.equipment_rarity.pop(slot, None)
        self.durability[slot] = value
        self._apply_bonus_delta(slot, previous_bonus)
        if value == 0 and item:
            self._sync_skill_bonuses()
            self.world.record("gear_broken", "hero", item=item)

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
        if action in ("attack", "strike") and any(actor != "hero" for actor in damage):
            slots.append("main_hand")
        if "hero" in damage:
            slots.extend(("off_hand", "outfit"))
        for slot in slots:
            if self.equipment[slot] and self.durability[slot] > 0:
                self._set_durability(slot, self.durability[slot] - 1)

    def _run_auction(self):
        world = self.world
        if self.auction is None:
            quantity = min(3, count(self.backpack, "junk"))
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
        if hero.hp * 5 <= hero.max_hp * 3 and hero.potions and world.drink_potion(hero):
            remove(self.backpack, "potion")
            world.record("potion_used", "hero", hp=hero.hp)
            return
        if self.retreating or hero.hp * 4 <= hero.max_hp:
            self.retreating = True
            self._move("square")
            return
        kind = self._enemy_kind(self.location)
        if kind and self.location not in self.occupancies:
            if self.location in RARE_ROOMS and not self.party:
                world.record("group_required", "hero", location=self.location)
                self.retreating = True
                return
            if kind == "boss":
                actions = ("attack", "return_town") if hero.hp * 2 >= hero.max_hp else ("return_town",)
                choice = self._select("hero", "boss_encounter", "survive",
                                      {"hp": hero.hp, "max_hp": hero.max_hp, "companions": len(self.party)}, actions)
                if not choice:
                    return
                if choice.action_id == "return_town":
                    self.retreating = True
                    return
            self._start_combat(kind, now)
            return
        if self._check_chest(now):
            return
        if self._collect_loot() or self.retreating:
            return
        if (self.quest and self.quest.status == "objective_complete"
                and self.location in DUNGEON and self.quest.template in ("boss_room", "records_vault", *FALLBACK_QUESTS)):
            if (self.side_quest and self.side_quest.status == "accepted"
                    and "reliquary" not in self.occupancies and hero.hp * 3 >= hero.max_hp * 2):
                self._move("reliquary")
            else:
                self.retreating = True
            return
        if self.quest and self.quest.template in ("records_vault", *FALLBACK_QUESTS) and self.location in DUNGEON:
            if self.location == "records_vault" and self.quest.template == self.location:
                self._complete_quest()
            else:
                self._move(self.quest.template)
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
            if self.quest and self.quest.template == "archive" and self.quest.status == "accepted":
                world.record("quest_token", "hero", quest_id=self.quest.quest_id)
                self._complete_quest()
                if not hero.specialization:
                    self.retreating = True
                    return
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
        return DANGERS.get(location)

    def _start_combat(self, kind, now):
        enemy_id = self.world.start_combat(kind, now)
        if kind == "boss":
            self.world.actors[enemy_id].damage = BOSS_DAMAGE
        if enemy_id not in self.minds:
            self.minds[enemy_id] = Mind.from_seed(enemy_id, self.seed)
            self.policies[enemy_id] = DecisionPolicy(enemy_id, seed=self.seed)
        self.combat_stall.clear()

    def _check_chest(self, now):
        chest = self.chests.get(self.location)
        if chest is None or chest["state"] != "closed":
            return False
        if self.world.tick < chest["noticed_tick"] + CHEST_NOTICE_TICKS:
            return True
        hero = self.world.hero
        facts = {"supply_chest": True, "hp": hero.hp, "max_hp": hero.max_hp}
        choice = self._select("hero", "chest", "collect_supplies", facts,
                              ("open_chest", "bypass"), (self.location,))
        if choice is None:
            return True
        if choice.action_id == "bypass":
            chest["state"] = "bypassed"
            self.world.record("chest_bypassed", "hero", location=self.location)
        elif Random(f"{self.seed}:{self.delve_id}:{self.location}").randrange(4) == 0:
            chest["state"] = "revealed"
            self.world.record("mimic_revealed", "hero", location=self.location)
            self._start_combat("mimic", now)
        else:
            chest["state"] = "open"
            self.world.record("chest_opened", "hero", location=self.location)
            gear = "guard_outfit" if self.location == "records_vault" else None
            self._drop_loot(CHEST_LOOT[self.location], gear, level=4)
        return True

    def _needs_boss_detour(self):
        return (self.quest is not None and self.quest.template == "boss_room"
                and not self.world.boss_rewarded
                and any(event.kind == "encounter_started" and event.actor_id == "boss"
                        for event in reversed(self.world.events)))

    def _choose_route(self, sidetrack, direct, episode):
        hero = self.world.hero
        facts = {"visible_exits": len(NEIGHBORS[self.location]), "exit_available": True,
                 "hp": hero.hp, "max_hp": hero.max_hp, "potions": hero.potions}
        goal = f"{self.location}:{direct}"
        context = Context(episode, self.location, goal, "safe",
                          safe=True, equipment_version=self._equipment_version("hero"))
        self.route_selection = self._policy_select("hero", "route", "explore", facts,
                                                   ("explore", "familiar_route"), context, (self.location,))
        if self.route_selection:
            self._move(sidetrack if self.route_selection.decision.action_id == "explore" else direct)

    def _collect_loot(self):
        items = self.loot.get(self.location)
        if not items or f"loot_skipped:{self.location}" in self.occupancies:
            return False
        drop = items[0]
        item = drop["item"] if isinstance(drop, dict) else drop
        rarity = item_rarity(item, drop.get("rarity") if isinstance(drop, dict) else None)
        if item == "potion" and self.world.hero.potions:
            items.pop(0)
            return True
        upgrade = item in GEAR and self._is_upgrade(item, rarity)
        stowed = self.equipment[GEAR[item]] if upgrade else item
        can_take = stowed is None or can_add(self.backpack, stowed)
        actions = ("take_loot", "leave_loot") if can_take else ("leave_loot", "return_town")
        choice = self._select("hero", "loot", "collect_supplies", {"item": item, "upgrade": upgrade},
                              actions, (self.location,))
        if not choice:
            return True
        if choice.action_id == "take_loot":
            items.pop(0)
            self.world.record("loot", "hero", item=item, rarity=rarity)
            if upgrade:
                self._equip_upgrade(item, rarity=rarity)
            else:
                add(self.backpack, item, rarity=rarity if item in GEAR else None)
                if item == "potion":
                    self.world.hero.potions += 1
        else:
            self.occupancies[f"loot_skipped:{self.location}"] = "skipped"
            if choice.action_id == "return_town":
                self.retreating = True
            return False
        return True
