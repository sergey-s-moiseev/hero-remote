"""Связь событий симуляции с эпизодами ленты и дневника."""
from dataclasses import asdict
from itertools import islice

from .campaign_map import PLACES
from .flavor import ENEMY_NAMES
from .world import TICK_SECONDS


QUEST_EVENTS = frozenset((
    "quest_available", "quest_accepted", "quest_objective", "quest_reward", "quest_expired", "quest_token",
    "local_goal_chosen", "local_quest_clue", "local_quest_accepted", "local_quest_evidence",
    "local_quest_objective", "local_quest_reward",
))
SMITH_EVENTS = frozenset(("smith_trade", "gear_repaired", "gear_replaced", "ammunition_bought"))
BATTLE_EVENTS = frozenset(("encounter_started", "round_resolved", "victory", "defeat", "combat_lesson",
                           "combat_practice", "loot_roll", "adventurer_solo_practice"))
ARENA_EVENTS = frozenset(("arena_called", "arena_round", "arena_finished", "arena_cancelled", "arena_transferred"))
FEED_EVENTS = frozenset((
    "quest_accepted", "quest_objective", "quest_reward", "quest_expired", "local_goal_chosen", "local_quest_accepted", "local_quest_evidence",
    "local_quest_objective", "local_quest_reward", "journey_stop", "surface_ambush", "surface_escape",
    "victory", "defeat", "combat_lesson", "combat_practice", "adventurer_solo_practice",
    "arena_finished", "arena_cancelled",
    "gear_choice", "gear_broken", "gear_repaired", "gear_replaced",
    "sign", "hospital_treatment", "auction_sold", "auction_bought", "auction_returned", "market_trade",
    "hire_hunt_started", "delve_started", "smith_trade", "spell_learned",
    "possession_ended", "possession_impulse", "learning_rule", "shared_meeting",
    "shared_expedition_started", "shared_expedition_outcome", "shared_expedition_ended",
    "weather_remark", "demo_world", "life_response", "tavern_meal", "beacon_progress", "tonic_used",
))
BATTLE_BOUNDARIES = (BATTLE_EVENTS - {"combat_lesson", "combat_practice", "adventurer_solo_practice", "loot_roll"}
                    | {"travel_started", "arrived", "chest_opened"})


PARTY_ASSEMBLIES = frozenset(("party_formed", "shared_expedition_started"))


def recent_party_interactions(events):
    indices = (index for index in range(len(events) - 1, -1, -1) if events[index].kind in PARTY_ASSEMBLIES)
    return [journal_event(events, index) for index in islice(indices, 3)]


def party_episode(events, index):
    event = events[index]
    if event.kind not in PARTY_ASSEMBLIES:
        return []
    indices = [index]
    for later in range(index + 1, len(events)):
        candidate = events[later]
        if event.kind == "party_formed":
            if candidate.kind == "party_disbanded":
                indices.append(later)
                break
            if candidate.kind == "party_formed":
                break
        elif (candidate.kind in {"shared_expedition_outcome", "shared_expedition_ended"}
              and candidate.details.get("interaction") == event.details["interaction"]):
            indices.append(later)
    return [journal_event(events, offset) for offset in reversed(indices)]


def _previous(events, index, kinds):
    for previous in range(index - 1, -1, -1):
        event = events[previous]
        if event.kind in kinds:
            return event
    return None


def episode_ref(events, index):
    event = events[index]
    kind, details, seq = event.kind, event.details, event.seq
    scope = "world" if kind.startswith("adventurer_solo_") or kind in {"npc_routine", "beacon_progress"} else "hero"
    category, key = "event", f"event:{seq}"
    if (quest_id := details.get("quest_id")) is not None and (
            kind in QUEST_EVENTS or kind in ("travel_started", "adventurer_solo_accepted", "adventurer_solo_reward")):
        category = "quest"
        key = f"solo:{event.actor_id}:{quest_id}" if scope == "world" else f"quest:{quest_id}"
    elif kind in ARENA_EVENTS and details.get("match_id") is not None:
        category, key = "battle", f"arena:{details['match_id']}"
    elif kind in BATTLE_EVENTS or kind in ("loot", "hidden_stash", "potion_used", "tonic_used"):
        encounter = details.get("encounter_id")
        if encounter is None:
            boundary = _previous(events, index, BATTLE_BOUNDARIES)
            if boundary and boundary.kind in BATTLE_EVENTS:
                if kind in ("victory", "defeat") and boundary.tick != event.tick:
                    boundary = None
                if boundary:
                    encounter = boundary.details.get("encounter_id")
                    if encounter is None and boundary.kind in ("victory", "defeat"):
                        round_event = _previous(events, index, {"round_resolved", "travel_started", "arrived"})
                        if round_event and round_event.kind == "round_resolved" and round_event.tick == boundary.tick:
                            encounter = round_event.details.get("encounter_id")
        if encounter is not None or kind in BATTLE_EVENTS:
            category = "battle"
            key = f"battle:{encounter if encounter is not None else seq}"
            if scope == "world":
                key = f"solo:{event.actor_id}:{key}"
        elif kind in ("loot", "hidden_stash") and boundary and boundary.kind == "chest_opened":
            category, key = "chest", f"chest:{boundary.seq}"
    elif kind == "chest_opened":
        category, key = "chest", f"chest:{seq}"
    elif kind in SMITH_EVENTS or (kind in ("travel_started", "arrived") and details.get("destination") == "smithy"):
        category = "smith"
        if kind == "travel_started":
            key = f"smith:{seq}"
        else:
            departure = _previous(events, index, {"travel_started", "defeat"})
            key = f"smith:{departure.seq}" if departure and departure.details.get("destination") == "smithy" else f"smith:{seq}"
    elif kind in ("auction_opened", "auction_bid", "auction_sold", "auction_bought", "auction_returned"):
        category = "auction"
        opening = event if kind == "auction_opened" else _previous(events, index, {"auction_opened", "auction_sold"})
        key = f"auction:{opening.seq}" if opening and opening.kind == "auction_opened" else f"auction:{seq}"
        if "lot" in details:
            key = f"auction:lot:{details['lot']}"
    elif kind in ("party_formed", "party_disbanded"):
        assembly = event if kind == "party_formed" else _previous(events, index, {"party_formed"})
        category, key = "trip", f"party:{(assembly or event).seq}"
    elif kind.startswith("shared_expedition_"):
        category, key = "trip", details["interaction"]
    elif kind == "beacon_progress":
        category, key = "quest", "story:beacon"
    elif kind in ("conversation_ended", "conversation_promise"):
        category, key = "conversation", details["thread"]["id"] if kind == "conversation_ended" else details["thread"]
    elif kind in ("trip_started", "trip_finished"):
        category = "trip"
        key = f"trip:{details.get('trip', details.get('trips', seq))}"
    elif kind in ("sign_interpreted", "sign_lesson", "rest_interrupted") and details.get("sign_seq") is not None:
        key = f"event:{details['sign_seq']}"

    feed = _in_feed(event)
    detail = kind in ("round_resolved", "arena_round", "travel_started", "arrived", "loot", "loot_roll", "hidden_stash",
                      "auction_bid", "party_disbanded")
    return {"id": key, "category": category, "scope": scope, "feed": feed, "detail": detail}


def _in_feed(event):
    return (not quiet_gear_event(event.kind, event.details) and (event.kind in FEED_EVENTS
            or event.kind == "round_resolved" and bool(event.details.get("escaped"))
            or event.kind == "hunt_started" and event.details.get("reason") not in (None, "free_hunt")))


def quiet_gear_event(kind, details):
    return details.get("quiet_gear", False) or kind == "gear_choice" and details.get("equipped") is False


def _arrival_has_reply(events, index):
    arrival = events[index]
    reaction = arrival.details.get("_reaction")
    if arrival.kind != "arrived" or not reaction or not reaction.get("location"):
        return False
    for position in range(index + 1, len(events)):
        event = events[position]
        if event.tick - arrival.tick >= 12 / TICK_SECONDS or event.kind in ("travel_started", "arrived"):
            break
        speech = event.details.get("speech")
        if speech and speech.get("npc") == reaction["actor"] and speech.get("location") == reaction["location"]:
            return True
    return False


def journal_event(events, index, episode=None):
    event = events[index]
    episode = episode or episode_ref(events, index)
    row = asdict(event)
    if _arrival_has_reply(events, index):
        row["details"].pop("_reaction", None)
        row["details"].pop("_generated_speech", None)
        row["details"]["_silent_arrival"] = True
    if row["details"].pop("_postcard_image", None):
        row["details"]["postcard"]["asset"] = f"/api/world/postcard/{event.seq}"
    row["episode"] = episode
    if event.kind in ("encounter_started", "round_resolved", "victory"):
        enemy = (event.actor_id if event.kind == "encounter_started" else event.details.get("enemy")
                 or next((actor for actor in event.details.get("choices", {}) if actor != "hero"), ""))
        row["opponent_name"] = ENEMY_NAMES.get(enemy.split("-", 1)[0])
    if event.kind == "demo_world":
        row["text"] = event.details["text"]
    if event.kind == "travel_started" and episode["category"] in ("quest", "smith"):
        origin = PLACES.get(event.details.get("origin"))
        destination = PLACES.get(event.details.get("destination"))
        if origin and destination:
            reason = event.details.get("purpose")
            row["route_text"] = f"{origin.label} → {destination.label}" + (f" · {reason}." if reason else ".")
    return row


def recent_feed(events, limit=5):
    chosen = {}
    loot = {}
    for index in range(len(events) - 1, max(-1, len(events) - 601), -1):
        event = events[index]
        if event.details.get("quiet_gear"):
            continue
        if event.kind not in ("loot", "chest_opened") and not _in_feed(event):
            continue
        episode = episode_ref(events, index)
        key = episode["id"]
        if event.kind == "loot":
            item = (event.details.get("item"), event.details.get("rarity"))
            items = loot.setdefault(key, {})
            items[item] = items.get(item, 0) + event.details.get("quantity", 1)
        if key not in chosen and len(chosen) < limit and (
                episode["feed"] or event.kind == "loot" and episode["category"] == "event"
                or event.kind == "chest_opened" and key in loot):
            chosen[key] = journal_event(events, index, episode)
            if len(chosen) == limit:
                break
    for key, row in chosen.items():
        if key in loot and row["kind"] != "loot":
            row["loot_summary"] = [{"item": item, "rarity": rarity, "quantity": quantity}
                                   for (item, rarity), quantity in loot[key].items()]
    return list(chosen.values())
