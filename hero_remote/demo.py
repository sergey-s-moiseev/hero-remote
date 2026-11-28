"""Автономный учебный бой с виртуальными часами."""
from .decisions import Mind, choose
from .policy import Context
from .world import TICK_SECONDS, World


def simulate_combat(seed, *, hero_mind=None, hero_policy=None, episode_id="training", kind="training"):
    world = World(seed)
    enemy_id = world.start_combat(kind)
    minds = {
        actor_id: Mind.from_seed(actor_id, seed)
        for actor_id in ("hero", enemy_id)
        if world.combat_options(actor_id)
    }
    if hero_mind is not None:
        minds["hero"] = hero_mind
    context = Context(episode_id, kind, enemy_id, "low", threats=(kind,))
    hero_selections = {}
    journal = []
    blocked_until = {actor_id: {} for actor_id in minds}
    stalled = {actor_id: {} for actor_id in minds}
    snapshot_hp = {}
    actions = {}
    # Ограничение стенда делает отсутствие прогресса видимым при тестировании.
    while world.combat and world.tick < 2400:
        for actor_id, mind in minds.items():
            if actor_id in world.combat.choices:
                continue
            facts = world.combat_facts(actor_id)
            snapshot_hp[actor_id] = facts["hp"]
            options = tuple(action for action in world.combat_options(actor_id)
                            if blocked_until[actor_id].get(action, 0) <= world.tick)
            observation = mind.observe("combat", "survive", facts, options, (facts["enemy_kind"],))
            source = "provider"
            if actor_id == "hero" and hero_policy is not None:
                selection = hero_policy.select(observation, context, choose)
                hero_selections.setdefault(selection.key, selection)
                decision, source = selection.decision, selection.source
            else:
                decision = choose(observation)
            if not world.submit(actor_id, world.combat_token(actor_id), decision.action_id,
                                world.tick * TICK_SECONDS):
                raise ValueError(f"Недопустимое решение участника {actor_id}")
            actions[actor_id] = decision.action_id
            journal.append(dict(round=world.combat.round_id, actor_id=actor_id,
                                action_id=decision.action_id, reason_code=decision.reason_code,
                                hp=facts["hp"], enemy_hp=facts["enemy_hp"], source=source))
        round_id = world.combat.round_id
        world.advance((world.tick + 1) * TICK_SECONDS)
        if world.combat and world.combat.round_id != round_id:
            if any(world.actors[key].hp != hp for key, hp in snapshot_hp.items()):
                for history in stalled.values():
                    history.clear()
            else:
                for actor_id, action in actions.items():
                    history = stalled[actor_id].get(action, [])
                    ticks = [tick for tick in history if world.tick - tick <= 60 / TICK_SECONDS]
                    ticks.append(world.tick)
                    if len(ticks) >= 3:
                        blocked_until[actor_id][action] = world.tick + int(30 / TICK_SECONDS)
                        world.record("action_blocked", actor_id, action=action,
                                     until_tick=blocked_until[actor_id][action])
                        if actor_id == "hero" and hero_policy is not None:
                            hero_policy.interrupt()
                        ticks.clear()
                    stalled[actor_id][action] = ticks
    if hero_policy is not None:
        victory = any(event.kind == "victory" for event in world.events)
        for selection in hero_selections.values():
            hero_policy.complete(selection, success=victory)
        hero_policy.interrupt()
    return world, journal
