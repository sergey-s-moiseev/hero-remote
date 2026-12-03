"""Compare two balances using the regular simulation on detached copies."""

import json
from collections import Counter
from types import SimpleNamespace

from .campaign import Campaign
from .inventory import GEAR
from .shared_world import SharedWorld, public_actor
from .store import load_campaign
from .world import TICK_SECONDS


def compare_balances(state, current, proposed, seconds, captured_at):
    def run(balance):
        if state is None:
            campaign = Campaign(42)
            campaign.world.hero.gold = balance.starting_gold
            key, phase, seed = "0" * 64, 0, campaign.seed
        else:
            key, phase, seed, payload = state
            campaign = load_campaign(json.loads(payload))
            # Claims owned by omitted players end in the copy.
            actor = public_actor(key)
            campaign.surface_claims = {site: claim for site, claim in campaign.surface_claims.items()
                                       if "actor" not in claim or claim["actor"] in (actor, "hero")}
        world = campaign.world
        hero = world.hero
        world.balance = balance
        world.set_paused(False, 0)
        realm = SharedWorld(arena_pair_heroes=False)
        realm.attach(key, SimpleNamespace(campaign=campaign, god=None),
                     saved={"tick": phase, "roster_seed": seed})
        realm.bind()
        gold_before = hero.gold
        min_hp = 100 * hero.hp // hero.max_hp
        seq = world.event_offset + len(world.events)
        clock = 0.0
        world.event_clock = lambda: captured_at + clock
        for tick in range(1, round(seconds / TICK_SECONDS) + 1):
            clock = tick * TICK_SECONDS
            realm.phase.tick += 1
            campaign.advance(clock)
            realm.interact()
            min_hp = min(min_hp, 100 * hero.hp // hero.max_hp)
        events = [event for event in world.events if event.seq > seq and event.actor_id == "hero"]
        counts = Counter(event.kind for event in events)
        return {"initial_gold": gold_before, "final_gold": hero.gold, "gold_change": hero.gold - gold_before,
                "level": hero.level, "min_hp_percent": min_hp, "victories": counts["victory"],
                "defeats": counts["defeat"], "quests": counts["quest_reward"] + counts["local_quest_reward"],
                "gear": sum(event.kind == "loot" and event.details.get("item") in GEAR for event in events)}

    return {"seconds": seconds, "current": run(current), "proposed": run(proposed)}
