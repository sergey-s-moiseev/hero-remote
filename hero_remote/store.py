"""Кодеки сохранения игрового состояния MVP."""

from collections import deque
from dataclasses import asdict, astuple

from .decisions import Belief, Decision, Episode, Mind, Traits
from .policy import Context, DecisionPolicy, Habit, HabitKey, Selection
from .world import Actor, Combat, Event, World


SCHEMA_VERSION = 1
RULES_VERSION = "2026-11-27"
CATALOG_VERSION = 1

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
        combat["choices"] = {}
        combat["assistance"] = {}
    return {
        **{name: getattr(world, name) for name in _WORLD_FIELDS},
        "rng": world.rng.getstate(),
        "actors": {key: asdict(actor) for key, actor in world.actors.items()},
        "events": [asdict(event) for event in world.events],
        "combat": combat,
        "pending_sign": world.pending_sign.seq if world.pending_sign else None,
    }


def load_world(data):
    world = World()
    for name in _WORLD_FIELDS:
        setattr(world, name, data[name])
    _restore_rng(world.rng, data["rng"])
    world.actors = {key: Actor(**actor) for key, actor in data["actors"].items()}
    world.hero = world.actors["hero"]
    world.events = [Event(**event) for event in data["events"]]
    if data["combat"]:
        world.combat = Combat(**data["combat"], deadline=0)
        world.combat.revision += 1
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
        "recent": [asdict(episode) for episode in mind.recent],
        "important": [asdict(episode) for episode in mind.important],
        "beliefs": [asdict(belief) for belief in mind.beliefs.values()],
        "seen": list(mind._seen.items()),
    }


def _episode(row):
    return Episode(**{**row, "tags": tuple(row["tags"])})


def load_mind(data):
    mind = Mind(**{name: data[name] for name in _MIND_FIELDS}, traits=Traits(**data["traits"]))
    for name in ("recent", "important"):
        setattr(mind, name, deque(map(_episode, data[name]), maxlen=getattr(mind, name).maxlen))
    for row in data["beliefs"]:
        belief = Belief(**{**row, "supports": tuple(row["supports"]),
                           "contradictions": tuple(row["contradictions"])})
        mind.beliefs[(belief.subject_tag, belief.interpretation_id)] = belief
    mind._seen = dict(data["seen"])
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
    "rest_until", "rest_paid", "at_town_since", "combat_stall", "npc_jobs", "retreating",
)


def dump_campaign(campaign):
    return {
        **{name: getattr(campaign, name) for name in _CAMPAIGN_FIELDS},
        "seed": campaign.seed,
        "model_combat": campaign.model_combat,
        "guild_rank": campaign.guild_rank, "completed_quests": campaign.completed_quests,
        "auction": campaign.auction, "prayer_until": campaign.prayer_until,
        "chests": campaign.chests,
        "corpses": campaign.corpses,
        "world": dump_world(campaign.world),
        "minds": {key: dump_mind(mind) for key, mind in campaign.minds.items()},
        "travel": asdict(campaign.travel) if campaign.travel else None,
        "quest": asdict(campaign.quest) if campaign.quest else None,
        "side_quest": asdict(campaign.side_quest) if campaign.side_quest else None,
        "party": campaign.party,
        "adventurer_stock": campaign.adventurer_stock,
        "durability": campaign.durability,
        "equipment_rarity": campaign.equipment_rarity,
        "quest_history": [asdict(quest) for quest in campaign.quest_history],
        "backpack": [asdict(stack) for stack in campaign.backpack],
        "known_rooms": sorted(campaign.known_rooms),
        "policies": {key: dump_policy(policy) for key, policy in campaign.policies.items()},
        "combat_selections": {key: [asdict(selection) for selection in selections]
                              for key, selections in campaign.combat_selections.items()},
        "route_selection": asdict(campaign.route_selection) if campaign.route_selection else None,
    }


def load_campaign(data):
    from .campaign import Campaign, Quest, Travel
    from .inventory import Stack, item_rarity

    campaign = Campaign(data["seed"])
    initial_jobs = campaign.npc_jobs.copy()
    for name in _CAMPAIGN_FIELDS:
        setattr(campaign, name, data[name])
    campaign.model_combat = data.get("model_combat", False)
    campaign.world = load_world(data["world"])
    campaign.minds.update({key: load_mind(mind) for key, mind in data["minds"].items()})
    campaign.npc_jobs = {**initial_jobs, **campaign.npc_jobs}
    campaign.guild_rank = data.get("guild_rank", 0)
    campaign.completed_quests = data.get("completed_quests",
                                        sum(event.kind == "quest_reward" for event in campaign.world.events))
    campaign.auction = data.get("auction")
    campaign.chests = data.get("chests", {})
    campaign.corpses = data.get("corpses", {})
    campaign.prayer_until = data.get("prayer_until", 0)
    campaign.travel = Travel(**data["travel"]) if data["travel"] else None
    campaign.quest = Quest(**data["quest"]) if data["quest"] else None
    campaign.side_quest = Quest(**data["side_quest"]) if data.get("side_quest") else None
    campaign.party = list(data.get("party", []))
    campaign.adventurer_stock.update(data.get("adventurer_stock", {}))
    campaign.durability.update(data.get("durability", {}))
    for slot, durability in campaign.durability.items():
        if durability == 0:
            campaign.equipment[slot] = None
    rarities = data.get("equipment_rarity", {})
    campaign.equipment_rarity = {slot: item_rarity(item, rarities.get(slot))
                                 for slot, item in campaign.equipment.items() if item}
    campaign._sync_skill_bonuses()
    if "quest_history" in data:
        campaign.quest_history = [Quest(**quest) for quest in data["quest_history"]]
    else:
        targets = {event.details["quest_id"]: event.details["target"] for event in campaign.world.events
                   if event.kind == "quest_available"}
        rewards = [event.details["quest_id"] for event in campaign.world.events
                   if event.kind == "quest_reward" and event.details["quest_id"] in targets]
        campaign.quest_history = [Quest(quest_id, targets[quest_id], "rewarded") for quest_id in rewards[-5:]]
    campaign.backpack = [Stack(**stack) for stack in data["backpack"] if stack.get("durability") != 0]
    campaign.known_rooms = set(data["known_rooms"])
    stored_policies = data.get("policies", {})
    campaign.policies = {key: load_policy(key, stored_policies[key]) if key in stored_policies
                         else DecisionPolicy(key, seed=campaign.seed) for key in campaign.minds}
    campaign.combat_selections = {
        key: [load_selection(selection) for selection in selections]
        for key, selections in data.get("combat_selections", {}).items()
    }
    if data.get("route_selection"):
        campaign.route_selection = load_selection(data["route_selection"])
    return campaign
