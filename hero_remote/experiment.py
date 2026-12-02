"""Локальное сравнение трёх режимов на одинаковых учебных боях."""
from collections import Counter
from dataclasses import fields
import json
from statistics import median

from .decisions import Mind, Traits
from .demo import simulate_combat
from .policy import DecisionPolicy, MODES
from .world import TICK_SECONDS


def run_experiment(seeds=range(10), episodes=12):
    seeds = tuple(seeds)
    profiles = tuple(item.name for item in fields(Traits))
    modes = {}
    for mode in MODES:
        duration = []
        opponent_calls = 0
        actions, outcomes, sources = Counter(), Counter(), Counter()
        for profile in profiles:
            for seed in seeds:
                policy = DecisionPolicy("hero", mode=mode, seed=seed)
                for index in range(episodes):
                    mind = Mind("hero", traits=Traits(**{profile: 90}))
                    world, journal = simulate_combat(
                        seed * episodes + index, hero_mind=mind, hero_policy=policy,
                        episode_id=f"training:{index}",
                    )
                    if world.combat:
                        outcome = "unfinished"
                    elif any(event.kind == "victory" for event in world.events):
                        outcome = "victory"
                    elif any(event.kind == "defeat" for event in world.events):
                        outcome = "defeat"
                    else:
                        outcome = "escape"
                    outcomes[outcome] += 1
                    if outcome != "unfinished":
                        duration.append(world.tick * TICK_SECONDS)
                    for row in journal:
                        if row["actor_id"] == "hero":
                            actions[row["action_id"]] += 1
                            sources[row["source"]] += 1
                        else:
                            opponent_calls += 1
        modes[mode] = {
            "source_counts_hero": dict(sources), "actions_hero": dict(actions),
            "source_calls_total": sources["provider"] + opponent_calls,
            "outcomes": dict(outcomes), "median_completed_seconds": median(duration) if duration else None,
        }
    baseline = modes["fresh"]
    fresh = baseline["source_counts_hero"].get("provider", 0)
    for metrics in modes.values():
        current = metrics["source_counts_hero"].get("provider", 0)
        metrics["hero_provider_call_reduction_factor"] = round(fresh / current, 3) if current else None
        total = metrics["source_calls_total"]
        metrics["total_provider_call_reduction_factor"] = (
            round(baseline["source_calls_total"] / total, 3) if total else None
        )
    return {
        "scope": "local_training_combat", "profiles": list(profiles), "seeds": list(seeds),
        "episodes_per_seed_and_profile": episodes, "paid_requests": 0, "modes": modes,
    }


if __name__ == "__main__":
    print(json.dumps(run_experiment(), ensure_ascii=False, indent=2))
