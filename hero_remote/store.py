"""Кодеки сохранения игрового состояния MVP."""

from collections import deque
from dataclasses import asdict, astuple, replace

from .arena import ARENA_COOLDOWN_SECONDS, ArenaMatch
from .auction import MarketAuction
from .conversation import Conversation, retain
from .decisions import Belief, Decision, Episode, Mind, Outlook, Traits
from .policy import Context, DecisionPolicy, Habit, HabitKey, Selection
from .progression import CLASSES, MAX_HERO_LEVEL, allocate_aptitudes
from .status_effects import ActiveEffect, FORTRESS_KEY_EFFECT, LIFE_EFFECTS, PURPOSE_COOLDOWN_SECONDS
from .world import Actor, Combat, Event, RECOVERY_DESTINATION, SIGN_DAMAGE, TICK_SECONDS, World


SCHEMA_VERSION = 2
RULES_VERSION = "2026-11-30"
CATALOG_VERSION = 2


def _dump_journey(journey):
    if journey is None:
        return None
    return {"goal": journey.goal, "stops": list(journey.stops), "reasons": dict(journey.reasons),
            "transit": list(journey.transit), "length": journey.length, "ticks": journey.ticks,
            "path": [list(point) for point in journey.path],
            "exposed": journey.exposed, "crossings": [list(point) for point in journey.crossings],
            "legs": [{"origin": leg.origin, "destination": leg.destination,
                      "path": [list(point) for point in leg.path], "ticks": leg.ticks}
                     for leg in journey.legs]}


def _load_journey(data):
    if not data:
        return None
    from .campaign_map import Journey, JourneyLeg

    return Journey(data["goal"],
                   tuple(JourneyLeg(leg["origin"], leg["destination"],
                                    tuple(tuple(point) for point in leg["path"]), leg["ticks"])
                         for leg in data["legs"]),
                   tuple(data["stops"]), dict(data.get("reasons", {})),
                   tuple(data.get("transit", ())),
                   tuple(tuple(point) for point in data.get("path", ())),
                   data.get("length", 0.0), data.get("ticks", 0), data.get("exposed", 0.0),
                   tuple(tuple(point) for point in data.get("crossings", ())))

_WORLD_FIELDS = (
    "tick", "location", "encounters", "boss_rewarded", "prana", "sign_ready_tick",
    "recovery_end_tick", "_class_offer_trip",
)


def dump_world(world):
    combat = None
    if world.combat:
        combat = asdict(world.combat)
        # Время ожидания решений принадлежит только текущему процессу.
        del combat["deadline"]
        del combat["movesets"]
        del combat["spell_variety"]
        combat["choices"] = {}
        combat["assistance"] = {}
        combat["pet_support"] = {}
        combat["healer_support"] = {}
        combat["caster_support"] = {}
        combat["support_resource_costs"] = {}
    return {
        **{name: getattr(world, name) for name in _WORLD_FIELDS},
        "rng": world.rng.getstate(),
        "sign_effects": world.sign_effects,
        "status_effects": {slot: asdict(effect) for slot, effect in world.status_effects.items()},
        "healing_ready_tick": world.healing_ready_tick,
        "regeneration_ready_tick": world.regeneration_ready_tick,
        "actors": {key: asdict(actor) for key, actor in world.actors.items()},
        "events": [asdict(event) for event in world.events],
        "event_offset": world.event_offset,
        "combat": combat,
        "rage": world.rage,
        "pending_sign": world.pending_sign.seq if world.pending_sign else None,
    }


def _load_sign_effects(effects):
    return {name: dict(effect) if isinstance(effect, dict) else {"hits": effect, "modifier": SIGN_DAMAGE[name]}
            for name, effect in effects.items()}


def load_world(data):
    world = World()
    for name in _WORLD_FIELDS:
        setattr(world, name, data[name])
    _restore_rng(world.rng, data["rng"])
    world.sign_effects = _load_sign_effects(data.get("sign_effects", {}))
    world.status_effects = {slot: ActiveEffect(**effect) for slot, effect in data.get("status_effects", {}).items()
                            if effect["expires_tick"] is None or effect["expires_tick"] > world.tick}
    world.healing_ready_tick = data.get("healing_ready_tick", 0)
    world.regeneration_ready_tick = data.get("regeneration_ready_tick")
    world.actors = {key: Actor(**{name: value for name, value in actor.items() if name != "requested_spell"})
                    for key, actor in data["actors"].items()}
    world.hero = world.actors["hero"]
    if world.hero.specialization == "class_trickster" and "distract" in world.hero.skill_experience:
        world.hero.skill_experience = world.hero.skill_experience.copy()
        world.hero.skill_experience.setdefault("hidden_stash", world.hero.skill_experience["distract"])
        world.hero.distraction = 0
    if world.hero.level > MAX_HERO_LEVEL:
        hero = world.hero
        hero.level = MAX_HERO_LEVEL
        hero.xp = 0
    for actor in world.actors.values():
        if actor.kind == "training":
            actor.damage = 0
    world.events = [Event(**event) for event in data["events"]]
    world.event_offset = data.get("event_offset", 0)
    if data["combat"]:
        world.combat = Combat(**data["combat"], deadline=0)
        world.combat.sign_effects = _load_sign_effects(world.combat.sign_effects)
        world.combat.companions = tuple(world.combat.companions)
        if world.combat.reward_scale is not None:
            world.combat.reward_scale = tuple(world.combat.reward_scale)
        world.combat.revision += 1
        world.rage = data.get("rage")
    by_seq = {event.seq: event for event in world.events}
    if data["pending_sign"] is not None:
        world.pending_sign = by_seq[data["pending_sign"]]
    world._signs = {event.details["request_id"]: event for event in world.events if event.kind == "sign"}
    world.paused = True
    return world


_MIND_FIELDS = ("actor_id", "quirk", "fear", "confidence", "trust", "preferences")


def dump_mind(mind):
    return {
        **{name: getattr(mind, name) for name in _MIND_FIELDS},
        "traits": asdict(mind.traits),
        "outlook": asdict(mind.outlook),
        "relationships": mind.relationships.copy(),
        "recent": [asdict(episode) for episode in mind.recent],
        "important": [asdict(episode) for episode in mind.important],
        "beliefs": [asdict(belief) for belief in mind.beliefs.values()],
        "seen": list(mind._seen.items()),
        "combat_lessons": {kind: sorted(lessons) for kind, lessons in mind.combat_lessons.items()},
        "long_term": [[asdict(episode), count] for episode, count in mind.long_term.values()],
    }


def _episode(row):
    return Episode(**{**row, "tags": tuple(row["tags"])})


def load_mind(data, *, seed=0, personality_id=None):
    outlook = (Outlook(**data["outlook"]) if "outlook" in data else
               Outlook.from_seed(personality_id or data["actor_id"], seed))
    mind = Mind(**{name: data[name] for name in _MIND_FIELDS}, traits=Traits(**data["traits"]),
                outlook=outlook, relationships=dict(data.get("relationships", {})))
    for name in ("recent", "important"):
        setattr(mind, name, deque(map(_episode, data[name]), maxlen=getattr(mind, name).maxlen))
    for row in data["beliefs"]:
        belief = Belief(**{**row, "supports": tuple(row["supports"]),
                           "contradictions": tuple(row["contradictions"])})
        mind.beliefs[(belief.subject_tag, belief.interpretation_id)] = belief
    mind._seen = dict(data["seen"])
    mind.combat_lessons = {kind: set(lessons) for kind, lessons in data.get("combat_lessons", {}).items()}
    for row, count in data.get("long_term", ()):
        memory = _episode(row)
        mind.long_term[(memory.outcome, tuple(sorted(set(memory.tags))))] = (memory, count)
    return mind


def _restore_rng(random, data):
    version, state, gauss = data
    random.setstate((version, tuple(state), gauss))


def load_selection(data):
    context = {**data["context"], "threats": tuple(data["context"]["threats"])}
    return Selection(Decision(**data["decision"]), data["source"], HabitKey(**data["key"]),
                     Context(**context))


def dump_policy(policy):
    return {
        "mode": policy.mode,
        "rng": policy._rng.getstate(),
        "plan": asdict(policy._plan) if policy._plan else None,
        "habits": [{"key": asdict(key), "decision": asdict(habit.decision), "threats": habit.threats,
                    "confirmations": sorted(habit.confirmations), "failures": habit.failures}
                   for key, habit in policy._habits.items()],
        "reconsidered": sorted(policy._reconsidered),
        "completed": [(episode, asdict(key)) for episode, key in
                      sorted(policy._completed, key=lambda entry: (entry[0], astuple(entry[1])))],
    }


def load_policy(actor_id, data):
    policy = DecisionPolicy(actor_id, mode=data["mode"])
    _restore_rng(policy._rng, data["rng"])
    if data["plan"]:
        policy._plan = load_selection(data["plan"])
    for row in data["habits"]:
        policy._habits[HabitKey(**row["key"])] = Habit(
            Decision(**row["decision"]), tuple(row["threats"]), set(row["confirmations"]), row["failures"]
        )
    policy._reconsidered = set(data["reconsidered"])
    policy._completed = {(episode, HabitKey(**key)) for episode, key in data["completed"]}
    return policy


_CAMPAIGN_FIELDS = (
    "location", "quest_cursor", "equipment", "occupancies", "loot", "delve_id",
    "rest_until", "rest_paid", "at_town_since", "combat_stall", "retreating",
)


def dump_campaign(campaign, *, include_roster=True):
    if include_roster:
        private_minds = campaign.minds
    else:
        from .campaign import ADVENTURERS, NPCS

        private_minds = {key: mind for key, mind in campaign.minds.items() if key not in NPCS and key not in ADVENTURERS}
    return {
        **{name: getattr(campaign, name) for name in _CAMPAIGN_FIELDS},
        "seed": campaign.seed,
        "hero_gender": campaign.hero_gender,
        "solo_adventurer": campaign.solo_adventurer,
        "active_conversation": campaign.active_conversation,
        "dialogue_rotation": campaign.dialogue_rotation.copy(),
        **({"solo_worlds": {member: dump_campaign(solo) for member, solo in campaign.solo_worlds.items()},
            "surface_claims": campaign.surface_claims, "npc_injuries": campaign.npc_injuries,
            "npc_life": campaign.npc_life,
            "beacon_stage": campaign.beacon_stage,
            "honor_board": campaign.honor_board.dump(),
            "conversations": [thread.dump() for thread in campaign.conversations.values()],
            "market_auction": campaign.market_auction.dump(),
            "adventurer_stock": campaign.adventurer_stock} if include_roster else {}),
        "ambush": campaign.ambush,
        "festival_treat_day": campaign.festival_treat_day,
        "festival_offers": campaign.festival_offers,
        "appearance": campaign.appearance.copy(),
        "god_id": campaign.god_id,
        "god_name": campaign.god_name,
        "backstory": campaign.backstory,
        "first_named_prayer": campaign.first_named_prayer,
        "guild_rotation": campaign.guild_rotation,
        "sign_wait_until": campaign.sign_wait_until,
        "sign_rules": campaign.sign_rules,
        "rest_duration": campaign.rest_duration,
        "rest_bed": campaign.rest_bed,
        "hospital_bed": campaign.hospital_bed,
        "life_state": campaign.life_state,
        "guild_rank": campaign.guild_rank, "completed_quests": campaign.completed_quests,
        "auction": campaign.auction, "prayer_until": campaign.prayer_until,
        "trophies_returned": campaign.trophies_returned,
        "searched_caches": sorted(campaign.possession.searched),
        "possession_memory": {
            "day": campaign.possession.search_day, "hunt": campaign.possession.hunt_run,
            "fear": sorted(campaign.possession.hunt_fear), "luck": campaign.possession.day_luck,
            "rest_sites": sorted(campaign.possession.rest_sites), "tracks": sorted(campaign.possession.tracks),
            "refusals": {impulse: list(ticks) for impulse, ticks in campaign.possession.refusals.items()},
            "receipts": [[*key, receipt] for key, receipt in campaign.possession.receipts.items()],
            "metrics": campaign.possession.metrics,
        },
        "watched_ticks": campaign.watched_ticks, "reflected_sign": campaign.reflected_sign,
        "low_prana_ticks": campaign.low_prana_ticks,
        "practice_ability": campaign.practice_ability,
        "pastime": campaign.pastime, "pastime_history": campaign.pastime_history,
        "weather_departure_considered": campaign._weather_departure_considered,
        "weather_remark_tick": campaign._weather_remark_tick,
        "scripted_finds": campaign.scripted_finds,
        "archive_find": campaign.archive_find,
        "equipment_scars": campaign.equipment_scars,
        "equipment_properties": campaign.equipment_properties,
        "equipment_uid": campaign.equipment_uid,
        "arena_duel": asdict(campaign.arena_duel) if campaign.arena_duel else None,
        "arena_charge": campaign.arena_charge,
        "arena_ready_at": campaign.arena_ready_at,
        "arena_receipts": {request: asdict(event) for request, event in campaign.arena_receipts.items()},
        "arena_metrics": campaign.arena_metrics,
        "next_item_uid": campaign.next_item_uid,
        "affection": campaign.affection,
        "taste": campaign.taste,
        "keepsake_uid": campaign.keepsake_uid,
        "worn_item_uids": sorted(campaign._worn_uids),
        "item_omens": sorted(campaign._item_omens),
        "pack_gear_since": campaign._pack_gear_since,
        "item_rule_combat": [campaign._gear_rule_encounter, sorted(uid for uid in campaign._gear_rule_used if uid)],
        "discovered": campaign.discovered,
        "item_journal_metrics": campaign.item_journal_metrics,
        "night_leisure": campaign.night_leisure,
        "hunts_since_cellar": campaign.hunts_since_cellar,
        "cellar_visit_id": campaign.cellar_visit_id,
        "cellar_level": campaign.cellar_level,
        "hunts_since_delve": campaign.hunts_since_delve,
        "next_pastime_trip": campaign.next_pastime_trip,
        "local_quests": campaign.local_quests.copy(),
        "local_evidence": {key: list(evidence) for key, evidence in campaign.local_evidence.items()},
        "local_quest_sources": campaign.local_quest_sources.copy(),
        "local_quest_levels": campaign.local_quest_levels.copy(),
        "local_goal": campaign.local_goal,
        "local_detour": campaign.local_detour,
        "next_local_trip": campaign.next_local_trip,
        "local_deferrals": campaign.local_deferrals,
        "commission_cursor": campaign.commission_cursor, "commission_history": campaign.commission_history.copy(),
        "fortress_progress": campaign.fortress_progress,
        "fortress_hunt_kills": campaign.fortress_hunt_kills.copy(),
        "fortress_room_kills": campaign.fortress_room_kills.copy(),
        "fortress_guard_damage": campaign.fortress_guard_damage.copy(),
        "chests": campaign.chests,
        "delve_level": campaign.delve_level,
        "room_kills": campaign.room_kills,
        "corpses": campaign.corpses,
        "world": dump_world(campaign.world),
        "minds": {key: dump_mind(mind) for key, mind in private_minds.items()},
        "learning": {key: state.to_dict() for key, state in campaign.learning.characters.items()
                     if include_roster or key == "hero"},
        "travel": asdict(campaign.travel) if campaign.travel else None,
        "journey": _dump_journey(campaign.journey),
        "quest": asdict(campaign.quest) if campaign.quest else None,
        "room_ready": campaign.room_ready,
        "tavern_quest": asdict(campaign.tavern_quest) if campaign.tavern_quest else None,
        "side_quest": asdict(campaign.side_quest) if campaign.side_quest else None,
        "party": campaign.party,
        "durability": campaign.durability,
        "equipment_rarity": campaign.equipment_rarity,
        "quest_history": [asdict(quest) for quest in campaign.quest_history],
        "backpack": [asdict(stack) for stack in campaign.backpack],
        "ammunition": campaign.ammunition.copy(),
        "known_rooms": sorted(campaign.known_rooms),
        "known_corridors": sorted(campaign.known_corridors),
        "layout_id": campaign.layout_id,
        "policies": {key: dump_policy(policy) for key, policy in campaign.policies.items()},
        "combat_selections": {key: [asdict(selection) for selection in selections]
                              for key, selections in campaign.combat_selections.items()},
        "route_selection": asdict(campaign.route_selection) if campaign.route_selection else None,
        "practiced_abilities": sorted(campaign.practiced_abilities),
        "boss_attempted": campaign.boss_attempted,
    }


def load_campaign(data, *, personality_id=None, personality_seed=None):
    from .campaign import ADVENTURERS, NPCS, Campaign, Quest, Travel
    from .campaign_map import (ARRIVALS, CELLAR_ROOMS, FORTRESS_PORTALS, NEIGHBORS, SURFACE,
                               SURFACE_PLACES, UNDERGROUND, unlocked_surface_edges)
    from .local_quests import BEACON_STAGES, CIVIC_QUESTS, FORTRESS_QUESTS, HUNT_PACK_SIZE
    from .flavor import PEER_TRADE_LINES
    from .inventory import GEAR, Stack, item_rarity, max_durability, roll_properties
    from .solo_adventures import next_outing_tick
    from .seasons import HonorBoard
    from .world import ELITE_SKILLS, ENEMY_LEVELS

    campaign = Campaign(data["seed"], solo_adventurer=data.get("solo_adventurer", False))
    campaign.hero_gender = data.get("hero_gender", "male")
    campaign.god_id = data.get("god_id")
    campaign.god_name = data.get("god_name")
    campaign.first_named_prayer = data.get("first_named_prayer", False)
    saved_appearance = data.get("appearance", {})
    if saved_appearance:
        campaign.appearance = saved_appearance.copy()
    campaign.practice_ability = data.get("practice_ability")
    campaign.pastime = data.get("pastime")
    campaign._weather_departure_considered = data.get("weather_departure_considered")
    campaign._weather_remark_tick = data.get("weather_remark_tick")
    campaign.scripted_finds = data.get("scripted_finds", 0)
    campaign.archive_find = data.get("archive_find", False)
    campaign.equipment_scars = {slot: tuple(marks) for slot, marks in data.get("equipment_scars", {}).items()}
    if campaign.pastime and campaign.pastime["action"] == "guild_chat" and campaign.pastime["target"] == "guild_reception":
        campaign.pastime = {**campaign.pastime, "target": "guild_board"}
    campaign.pastime_history = data.get("pastime_history", [])
    campaign.night_leisure = data.get("night_leisure", {}).copy()
    campaign.hunts_since_cellar = data.get("hunts_since_cellar", 0)
    campaign.hunts_since_delve = data.get("hunts_since_delve", 0)
    campaign.next_pastime_trip = data.get("next_pastime_trip", campaign.next_pastime_trip)
    campaign.local_quests = data.get("local_quests", {}).copy()
    campaign.local_evidence = {key: list(evidence) for key, evidence in data.get("local_evidence", {}).items()}
    campaign.local_quest_sources = data.get("local_quest_sources", {}).copy()
    campaign.local_quest_levels = data.get("local_quest_levels", {}).copy()
    campaign.beacon_stage = min(len(BEACON_STAGES), max(0, int(data.get("beacon_stage", 0))))
    campaign.honor_board = HonorBoard.load(data.get("honor_board", {}))
    campaign.festival_treat_day = data.get("festival_treat_day", -1)
    campaign.festival_offers = data.get("festival_offers", {}).copy()
    campaign.fortress_progress = data.get("fortress_progress", 0)
    campaign.fortress_hunt_kills = data.get("fortress_hunt_kills", {}).copy()
    campaign.fortress_room_kills = data.get("fortress_room_kills", {}).copy()
    campaign.fortress_guard_damage = data.get("fortress_guard_damage", {}).copy()
    for key, quest in FORTRESS_QUESTS.items():
        target = len(quest.hunt_route) * HUNT_PACK_SIZE
        if campaign.local_quests.get(key) == "rewarded":
            campaign.fortress_hunt_kills[key] = target
        elif (campaign.local_quests.get(key) == "objective_complete"
              and campaign.fortress_hunt_kills.get(key, 0) < target):
            campaign.local_quests[key] = "accepted"
    campaign.local_goal = data.get("local_goal")
    campaign.local_detour = data.get("local_detour")
    campaign.next_local_trip = data.get("next_local_trip", 0)
    campaign.local_deferrals = data.get("local_deferrals", 0)
    campaign.commission_cursor = data.get("commission_cursor", data.get("civic_cursor", 0))
    campaign.commission_history = list(data.get("commission_history", ()))
    for name in _CAMPAIGN_FIELDS:
        if name == "equipment":
            campaign.equipment.update(data[name])
        else:
            setattr(campaign, name, data[name])
    if campaign.location == "temple" and not campaign.rest_paid:
        campaign.rest_until = 0
    campaign.guild_rotation = data.get("guild_rotation", campaign.quest_cursor)
    campaign.sign_wait_until = data.get("sign_wait_until", 0)
    campaign.sign_rules = data.get("sign_rules", [])
    campaign.rest_duration = data.get("rest_duration", 0)
    campaign.rest_bed = data.get("rest_bed")
    campaign.hospital_bed = data.get("hospital_bed")
    campaign.life_state = dict(data.get("life_state", {}))
    campaign.world = load_world(data["world"])
    campaign.world.underground = campaign.location in UNDERGROUND
    campaign.world.season_event = campaign._record_season_event
    mood = campaign.world.status_effects.get("mood")
    if mood and mood.effect_id == "purpose" and mood.expires_tick is None:
        expires = mood.granted_tick + int(LIFE_EFFECTS["purpose"].seconds / TICK_SECONDS)
        if expires > campaign.world.tick:
            campaign.world.status_effects["mood"] = replace(mood, expires_tick=expires)
        else:
            del campaign.world.status_effects["mood"]
        campaign.life_state.setdefault(
            "purpose_ready_tick", mood.granted_tick + int(PURPOSE_COOLDOWN_SECONDS / TICK_SECONDS))
    campaign.world.life_event = campaign._remember_life_event
    campaign.learning.load(data.get("learning", {}), ("hero", *ADVENTURERS),
                           roster_seed=data.get("shared_roster_seed"))
    if campaign._fortress_parts() == len(FORTRESS_QUESTS):
        campaign.world.apply_status(FORTRESS_KEY_EFFECT, FORTRESS_KEY_EFFECT, "hero")
    if (fight := campaign.world.combat) and fight.reward_level_cap != 0:
        fight.reward_level_cap = campaign._dungeon_reward_cap(campaign.location)
        if "reward_scale" not in data["world"]["combat"]:
            fight.reward_scale = campaign._combat_reward_scale(campaign.world.actors[fight.enemy_id].kind)
    if campaign.location == "temple" and campaign.world.recovery_end_tick:
        campaign.location = RECOVERY_DESTINATION
    campaign.room_ready = data.get("room_ready", False)
    for event in campaign.world.events:
        speech = event.details.get("speech")
        if speech and speech.get("npc") in NPCS:
            speech = event.details["speech"] = {**speech, "speaker": NPCS[speech["npc"]][0]}
        if event.kind == "adventurer_trade" and speech:
            lines = PEER_TRADE_LINES[event.details["action"]]
            if speech["line"] not in lines:
                event.details["speech"] = {**speech, "line": lines[0]}
    campaign.minds.update({
        key: load_mind(mind, seed=personality_seed if key == "hero" and personality_seed is not None else campaign.seed,
                       personality_id=personality_id if key == "hero" else None)
        for key, mind in data["minds"].items()
        if not key.startswith("training-")
    })
    campaign.minds["hero"].backstory = data.get("backstory", "")
    hero = campaign.world.hero
    campaign.world.award_xp(0)
    if not hero.aptitudes:
        profile = CLASSES.get(hero.specialization)
        hero.aptitudes = ({profile.aptitude: hero.level} if profile else
                          allocate_aptitudes(campaign.minds["hero"], hero.level))
    campaign.guild_rank = data.get("guild_rank", 0)
    campaign.completed_quests = data.get("completed_quests",
                                        sum(event.kind == "quest_reward" for event in campaign.world.events))
    campaign.auction = data.get("auction")
    if "trophies_returned" in data:
        campaign.trophies_returned = data["trophies_returned"]
    else:
        last_trophy_trade = next((event.kind for event in reversed(campaign.world.events)
                                  if event.details.get("item") == "junk"
                                  and event.kind in ("auction_returned", "auction_sold", "smith_trade")), None)
        campaign.trophies_returned = last_trophy_trade == "auction_returned"
    campaign.chests = {room: (dict(chest, state="closed") if chest["state"] == "bypassed" else chest)
                       for room, chest in data.get("chests", {}).items()}
    campaign.delve_level = data.get("delve_level", campaign.world.hero.level if "dungeon_entry" in campaign.occupancies else 0)
    campaign.room_kills = data.get("room_kills", {})
    campaign.corpses = data.get("corpses", {})
    campaign.prayer_until = data.get("prayer_until", 0)
    campaign.possession.searched = set(data.get("searched_caches", ()))
    influences = data.get("possession_memory", {})
    campaign.possession.search_day = influences.get("day")
    campaign.possession.hunt_run = influences.get("hunt")
    campaign.possession.hunt_fear = set(influences.get("fear", ()))
    campaign.possession.day_luck = influences.get("luck")
    campaign.possession.rest_sites = set(influences.get("rest_sites", ()))
    campaign.possession.tracks = set(influences.get("tracks", ()))
    campaign.possession.metrics = influences.get("metrics", {})
    campaign.possession.restore_receipts(influences.get("receipts", ()))
    for impulse, ticks in influences.get("refusals", {}).items():
        if impulse in campaign.possession.refusals:
            campaign.possession.refusals[impulse].extend(ticks)
    campaign.watched_ticks = data.get("watched_ticks", 0)
    campaign.low_prana_ticks = data.get("low_prana_ticks", 0)
    campaign.reflected_sign = data.get("reflected_sign", 0)
    # Старые сейвы без новых полей: состояние восстанавливаем сканом полной истории.
    if "practiced_abilities" in data:
        campaign.practiced_abilities = set(data["practiced_abilities"])
    else:
        campaign.practiced_abilities = {event.details["action"] for event in campaign.world.events
                                        if event.kind == "ability_practiced"}
    if "boss_attempted" in data:
        campaign.boss_attempted = data["boss_attempted"]
    else:
        campaign.boss_attempted = any(event.kind == "encounter_started" and event.actor_id == "boss"
                                      for event in campaign.world.events)
    campaign.ambush = data.get("ambush")
    campaign.npc_injuries = data.get("npc_injuries", {}).copy()
    campaign.npc_life = data.get("npc_life", {}).copy()
    campaign.active_conversation = data.get("active_conversation")
    campaign.dialogue_rotation = data.get("dialogue_rotation", {}).copy()
    for row in data.get("conversations", ()):
        retain(campaign.conversations, Conversation(**row))
    campaign.market_auction = MarketAuction.load(data.get("market_auction", {}))
    campaign.journey = _load_journey(data.get("journey"))
    travel = data["travel"]
    campaign.travel = (Travel(**{**travel, "approach": tuple(tuple(point) for point in travel.get("approach", ()))})
                       if travel else None)
    campaign.layout_id = data.get("layout_id", 0)
    campaign.cellar_visit_id = data.get("cellar_visit_id", 0)
    campaign.cellar_level = data.get("cellar_level", 1 if campaign.location in CELLAR_ROOMS else 0)
    if campaign.travel:
        trip = campaign.travel
        origin, destination = trip.origin, trip.destination
        neighbors = campaign._dungeon_plan().neighbors.get(origin, NEIGHBORS[origin])
        edge = {origin, destination}
        unlocked = any(set(route) == edge for route in (*unlocked_surface_edges(campaign.local_quests),
                                                        FORTRESS_PORTALS[0]))
        ambush_target = (campaign.ambush.get("destination") if campaign.ambush.get("fleeing")
                         else campaign.ambush.get("site")) if campaign.ambush else None
        ambush_approach = trip.approach and destination == ambush_target
        if trip.journey:
            path = trip.approach
            valid = (edge <= SURFACE_PLACES and len(path) >= 2 and tuple(path[0]) == ARRIVALS[origin]
                     and tuple(path[-1]) == ARRIVALS[destination]
                     and all(SURFACE.clear(a, b) for a, b in zip(path, path[1:])))
        else:
            valid = destination in neighbors or unlocked or ambush_approach
        if not valid:
            campaign.travel = None
            campaign.journey = None
    if "delve_level" not in data and campaign.world.combat:
        fight = campaign.world.combat
        enemy = campaign.world.actors[fight.enemy_id]
        enemy.level = ENEMY_LEVELS[enemy.kind]
        fight.group_required = enemy.kind in ELITE_SKILLS
    campaign.quest = Quest(**data["quest"]) if data["quest"] else None
    campaign.side_quest = Quest(**data["side_quest"]) if data.get("side_quest") else None
    campaign.tavern_quest = Quest(**data["tavern_quest"]) if data.get("tavern_quest") else None
    campaign.party = list(data.get("party", []))
    if campaign.world.combat and "companions" not in data["world"]["combat"]:
        campaign.world.combat.companions = tuple(campaign.party)
    saved_stock = data.get("adventurer_stock", {})
    for member in ADVENTURERS:
        previous = saved_stock.get(member, {})
        stock = campaign.adventurer_stock[member]
        if "level" not in previous and (solo := data.get("solo_worlds", {}).get(member)):
            actor = solo["world"]["actors"]["hero"]
            stock.update(level=actor["level"], level_xp=actor["xp"], gold=actor["gold"], potions=actor["potions"])
        stock.update(previous)
        if stock["level"] > MAX_HERO_LEVEL:
            stock["level"] = MAX_HERO_LEVEL
            stock["level_xp"] = 0
        if "next_outing_tick" not in previous:
            stock["next_outing_tick"] = next_outing_tick(campaign.seed, member, campaign.world.tick)
    campaign.durability.update(data.get("durability", {}))
    for slot, durability in campaign.durability.items():
        if durability == 0:
            campaign.equipment[slot] = None
    rarities = data.get("equipment_rarity", {})
    campaign.equipment_rarity = {slot: item_rarity(item, rarities.get(slot))
                                 for slot, item in campaign.equipment.items() if item}
    if "quest_history" in data:
        campaign.quest_history = [Quest(**quest) for quest in data["quest_history"]]
    else:
        targets = {event.details["quest_id"]: event.details["target"] for event in campaign.world.events
                   if event.kind == "quest_available"}
        rewards = [event.details["quest_id"] for event in campaign.world.events
                   if event.kind == "quest_reward" and event.details["quest_id"] in targets]
        campaign.quest_history = [Quest(quest_id, targets[quest_id], "rewarded") for quest_id in rewards[-5:]]
    if "commission_history" not in data and campaign.commission_cursor:
        previous = next((quest.template for quest in reversed(campaign.quest_history)
                         if quest.template in CIVIC_QUESTS), None)
        if previous is None:
            previous = next((key for key in CIVIC_QUESTS if campaign.local_quests.get(key) == "rewarded"), None)
        if previous:
            campaign._remember_commission(previous)
    campaign.backpack = [Stack(**stack) for stack in data["backpack"]
                         if stack.get("durability") != 0 and stack.get("quantity", 1) > 0]
    campaign._restore_item_uids(data.get("next_item_uid"), data.get("equipment_uid", {}))
    saved_properties = data.get("equipment_properties", {})
    # Reconstruct missing rolls from older saves with the pool they originally used.
    for slot, rarity in campaign.equipment_rarity.items():
        item = campaign.equipment[slot]
        campaign.equipment_properties[slot] = roll_properties(
            item, rarity, seed=f"{campaign.seed}:{campaign.equipment_uid[slot]}", keep=saved_properties.get(slot, ()),
            legacy=True)
        campaign.durability[slot] = min(campaign.durability[slot], campaign._max_worn_durability(slot))
    for stack in campaign.backpack:
        if stack.item in GEAR:
            stack.property_ids = roll_properties(stack.item, stack.rarity, seed=f"{campaign.seed}:{stack.uid}",
                                                   keep=stack.property_ids, legacy=True)
            if stack.durability is not None:
                stack.durability = min(stack.durability, max_durability(stack.item, stack.rarity, stack.property_ids))
    campaign.arena_charge = data.get("arena_charge")
    if "arena_ready_at" in data:
        campaign.arena_ready_at = data["arena_ready_at"]
    else:
        campaign.arena_ready_at = next(
            (event.occurred_at_ms / 1000 + ARENA_COOLDOWN_SECONDS for event in reversed(campaign.world.events)
             if event.kind == "arena_finished" and event.occurred_at_ms is not None), 0)
    if arena := data.get("arena_duel"):
        try:
            campaign.arena_duel = ArenaMatch(**arena)
        except (KeyError, TypeError, ValueError):
            campaign._cancel_arena(arena.get("id", "arena:recovery"))
    old_calls = {event.seq: event for event in campaign.world.events if event.kind == "arena_called"}
    campaign.arena_receipts = {request: old_calls.get(event["seq"]) or Event(**event)
                               for request, event in data.get("arena_receipts", {}).items()}
    campaign.arena_metrics.update(data.get("arena_metrics", {}))
    campaign.affection = {actor: {int(uid): score for uid, score in scores.items()}
                          for actor, scores in data.get("affection", {}).items()}
    campaign.taste = data.get("taste", {})
    campaign.keepsake_uid = data.get("keepsake_uid")
    campaign._worn_uids = set(data.get("worn_item_uids", campaign.equipment_uid.values()))
    campaign._item_omens = set(data.get("item_omens", ()))
    campaign._pack_gear_since = {int(uid): tick for uid, tick in data.get("pack_gear_since", {}).items()}
    encounter, item_uids = data.get("item_rule_combat", (0, ()))
    campaign._gear_rule_encounter = encounter
    campaign._gear_rule_used = set(item_uids)
    campaign.discovered = data.get("discovered", {})
    metrics = data.get("item_journal_metrics", {})
    for key in campaign.item_journal_metrics:
        if key in metrics:
            campaign.item_journal_metrics[key] = metrics[key]
    campaign.ammunition.update({kind: data.get("ammunition", {}).get(kind, 0) for kind in campaign.ammunition})
    campaign._stow_incompatible_gear()
    campaign.known_rooms = set(data["known_rooms"]) & UNDERGROUND
    if "known_corridors" in data:
        campaign.known_corridors = {tuple(edge) for edge in data["known_corridors"]}
    elif campaign.delve_level:
        paths = campaign._dungeon_plan().paths
        campaign.known_rooms.clear()
        for event in reversed(campaign.world.events):
            if event.kind == "delve_started":
                break
            if event.kind == "arrived" and event.details["destination"] in UNDERGROUND:
                edge = event.details["origin"], event.details["destination"]
                campaign.known_rooms.update(set(edge) & UNDERGROUND)
                if edge in paths or edge[::-1] in paths:
                    campaign.known_corridors.add(edge if edge in paths else edge[::-1])
        if campaign.location in UNDERGROUND:
            campaign.known_rooms.add(campaign.location)
    else:
        campaign.known_rooms.clear()
    stored_policies = data.get("policies", {})
    campaign.policies = {key: load_policy(key, stored_policies[key]) if key in stored_policies
                         else DecisionPolicy(key, seed=campaign.seed) for key in campaign.minds}
    campaign.combat_selections = {
        key: [load_selection(selection) for selection in selections]
        for key, selections in data.get("combat_selections", {}).items()
        if not key.startswith("training-")
    }
    if data.get("model_combat"):
        for policy in campaign.policies.values():
            policy.reset_provider()
        campaign.combat_selections.clear()
    if data.get("route_selection") and not data.get("model_combat") and (campaign.travel or not data["travel"]):
        campaign.route_selection = load_selection(data["route_selection"])
    campaign.solo_worlds = {
        member: load_campaign(solo, personality_id=member, personality_seed=campaign.seed)
        for member, solo in data.get("solo_worlds", {}).items()
    }
    campaign.surface_claims = data.get("surface_claims", {}).copy()
    if campaign.world.combat and "surface_claims" not in data:
        from .terrain import ENCOUNTERS

        if campaign.location in ENCOUNTERS:
            enemy = campaign.world.actors[campaign.world.combat.enemy_id]
            campaign.surface_claims[campaign.location] = {"actor": "hero", "kind": enemy.kind}
    for member, solo in campaign.solo_worlds.items():
        solo._surface_host, solo._surface_actor = campaign, member
        solo.world.phase_clock = campaign.world
        solo._refresh_equipment_rules()
        solo.minds["hero"].actor_id = member
        campaign.minds[member] = solo.minds["hero"]
        if "outlook" not in data["minds"]["hero"]:
            for actor_id in NPCS:
                old_mind = solo.minds[actor_id]
                episodes = {episode.event_id: episode for episode in (*old_mind.recent, *old_mind.important)}
                for episode in sorted(episodes.values(), key=lambda item: item.order):
                    tags = tuple(member if tag == "hero" else tag for tag in episode.tags)
                    campaign.minds[actor_id].remember(f"{member}:{episode.event_id}", episode.outcome,
                                                      tags, important=episode.important)
    for site, claim in campaign.surface_claims.items():
        actor_id = claim.get("actor")
        if not actor_id or "stats" in claim:
            continue
        holder = campaign if actor_id == "hero" else campaign.solo_worlds.get(actor_id)
        if holder and holder.location == site and holder.world.combat:
            enemy = holder.world.actors[holder.world.combat.enemy_id]
            claim["stats"] = [enemy.level, enemy.max_hp, enemy.damage]
    campaign._release_outclassed_keepsake()
    if pending := data.get("hesitation"):
        slot = pending.get("slot")
        if slot in campaign.equipment:
            campaign._consider_gear(slot)
    return campaign
