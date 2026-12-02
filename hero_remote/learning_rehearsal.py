"""Сравнение допустимых первых ходов в независимых headless-ветках."""

from copy import deepcopy

from .learning import reward
from .world import ROUND_TICKS, TICK_SECONDS, World


def rehearse(world, *, rounds=3):
    """Исполняет каждый первый ход в копии сцены с одинаковым RNG."""
    if not world.combat or world.paused or rounds < 1:
        raise ValueError("Репетиция требует доступной боевой сцены")
    results = {}
    for first_action in world.combat_options("hero"):
        branch = deepcopy(world)
        hero = branch.hero
        initial_tick, initial_hp = branch.tick, hero.hp
        initial_gold, initial_potions = hero.gold, hero.potions
        first_event = len(branch.events)
        dealt = 0
        for index in range(rounds):
            fight = branch.combat
            if not fight:
                break
            now = fight.deadline - 2
            hero_action = first_action if index == 0 else "attack"
            branch.submit("hero", branch.combat_token("hero"), hero_action, now)
            if "attack" in branch.combat_options(fight.enemy_id):
                branch.submit(fight.enemy_id, branch.combat_token(fight.enemy_id), "attack", now)
            start = len(branch.events)
            for offset in range(1, ROUND_TICKS + 1):
                branch.advance(now + offset * TICK_SECONDS)
            dealt += sum(event.details["damage"].get(fight.enemy_id, 0)
                         for event in branch.events[start:] if event.kind == "round_resolved")
        events = branch.events[first_event:]
        outcome = {
            "hp": hero.hp - initial_hp, "gold": hero.gold - initial_gold,
            "potions": hero.potions - initial_potions, "seconds": (branch.tick - initial_tick) * TICK_SECONDS,
            "damage_dealt": dealt, "defeat": int(any(event.kind == "defeat" for event in events)),
            "escaped": int(any("hero" in event.details.get("escaped", ()) for event in events)),
        }
        results[first_action] = {**outcome, "reward": reward(outcome)}
    return results


def training_rehearsal(seeds):
    trials = []
    for seed in seeds:
        for kind, stats in (("training", (45, 0)), ("rat", (32, 3))):
            world = World(seed)
            world.hero.hp = 70
            world.hero.potions = 2
            world.start_combat(kind, stats=stats, reward_level_cap=0)
            trials.append({"seed": seed, "situation": kind, "actions": rehearse(world)})
    return trials
