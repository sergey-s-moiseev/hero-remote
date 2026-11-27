"""Контрольные ситуации локального стенда, независимые от платных API."""

from .decisions import Mind, Traits, choose
from .demo import simulate_combat
from .world import ROUND_TICKS, TICK_SECONDS, World


def _result(case_id, title, passed, **details):
    return {"id": case_id, "title": title, "passed": bool(passed), **details}


def _decision(mind, situation, goal, facts, actions, tags=()):
    observation = mind.observe(situation, goal, facts, tuple(actions), tags)
    decision = choose(observation)
    return observation, decision


def _pair(case_id, title, trait, situation, goal, facts, actions, expected):
    choices = []
    for value in (90, 10):
        mind = Mind(actor_id="hero", traits=Traits(**{trait: value}))
        _, choice = _decision(mind, situation, goal, facts, actions)
        choices.append(choice.action_id)
    return _result(case_id, title, choices == list(expected), trait=trait,
                   trait_values=[90, 10], actions=choices, expected=list(expected))


def _low_hp():
    return _pair("low_hp", "Низкое здоровье", "bravery", "combat", "survive",
                 {"hp": 20, "max_hp": 100, "enemy_hp": 30, "enemy_max_hp": 30,
                  "exit_available": True, "potions": 0},
                 ("attack", "flee"), ("attack", "flee"))


def _chest():
    return _pair("chest", "Сундук у опасной тропы", "greed", "chest", "loot",
                 {"hp": 100, "max_hp": 100}, ("open_chest", "bypass"),
                 ("open_chest", "bypass"))


def _route():
    return _pair("unfamiliar_route", "Незнакомый маршрут", "curiosity", "route",
                 "explore", {}, ("explore", "familiar_route"), ("explore", "familiar_route"))


def _defeat():
    mind = Mind(actor_id="hero", traits=Traits())
    facts = {"hp": 20, "max_hp": 100, "enemy_kind": "forest", "exit_available": True}
    actions = ("attack", "flee")
    _, before = _decision(mind, "combat", "survive", facts, actions, ("forest",))
    for event_id in ("forest-loss-1", "forest-loss-2", "forest-loss-2"):
        mind.remember(event_id, "defeat", ("forest",), important=True)
    obs, decision = _decision(mind, "combat", "survive", facts, actions, ("forest",))
    recalled = [item.event_id for item in obs.memories]
    passed = (obs.fear == 80 and obs.confidence == 30 and len(recalled) == 2
              and set(recalled) == {"forest-loss-1", "forest-loss-2"}
              and before.action_id == "attack" and decision.action_id == "flee")
    return _result("repeat_defeat", "Повторное поражение", passed, memories=recalled,
                   fear=obs.fear, confidence=obs.confidence, previous_action=before.action_id,
                   action=decision.action_id)


def _full_backpack(seed):
    # Все ячейки заняты максимально заполненными стопками хлама.
    backpack = (5,) * 8
    mind = Mind.from_seed("hero", seed)
    actions = ["leave_loot", "return_town"]
    if len(backpack) < 8 or any(stack < 5 for stack in backpack):
        actions.append("open_chest")
    _, choice = _decision(mind, "full_backpack", "loot", {"free_slots": 0}, actions)
    return _result("full_backpack", "Находка при полном рюкзаке",
                   choice.action_id in ("leave_loot", "return_town") and "open_chest" not in actions,
                   action=choice.action_id, available=actions, occupied_slots=len(backpack))


def _blocked_path(seed):
    # Выходы, замеченные героем на развилке; содержимое соседних локаций неизвестно.
    exits = {"explore": False, "familiar_route": True, "return_town": True}
    mind = Mind.from_seed("hero", seed)
    options = [action for action, traversable in exits.items() if traversable]
    obs, choice = _decision(mind, "blocked_path", "explore", {"exit_available": True}, options)
    return _result("blocked_path", "Обрушившаяся тропа", choice.action_id in options
                   and "explore" not in obs.actions, available=options, action=choice.action_id)


def _trade(seed):
    world = World(seed)
    mind = Mind.from_seed("hero", seed)
    junk = 1
    before = world.hero.gold
    _, choice = _decision(mind, "trade", "earn_gold", {"gold": before, "junk": junk},
                          ("sell", "keep_gold"))
    if choice.action_id == "sell":
        world.hero.gold += 3
        junk -= 1
    passed = ((choice.action_id == "sell" and junk == 0 and world.hero.gold == before + 3)
              or (choice.action_id == "keep_gold" and junk == 1 and world.hero.gold == before))
    return _result("trade", "Продажа хлама в городе", passed,
                   action=choice.action_id, gold_before=before, gold_after=world.hero.gold, junk=junk)


def _sign(seed, kind):
    world = World(seed)
    mind = Mind.from_seed("hero", seed)
    if kind == "negative":
        world.hero.gold = 0
        world.hero.hp = 5
    case_id = kind + "_sign"
    event = world.intervene(kind, case_id, 0)
    applied = (world.hero.hp, world.hero.gold, world.prana)
    expected = (100, 25, 75) if kind == "positive" else (1, 0, 75)
    title = "Положительный знак" if kind == "positive" else "Отрицательный знак"
    if not event:
        return _result(case_id, title, False, effect="отклонён")
    _, choice = _decision(mind, case_id, "loot", {"hp": world.hero.hp, "max_hp": 100},
                          ("reconsider", "persist"), ("chest",))
    interpreted = world.interpret(choice.interpretation_id, event.seq)
    mind.remember(event.seq, case_id, ("chest",), important=True,
                  interpretation_id=choice.interpretation_id)
    expected_trust = 52 if kind == "positive" else 48
    if choice.interpretation_id == "trial":
        expected_trust = 51
    repeated = world.intervene(kind, case_id, 0)
    final = (world.hero.hp, world.hero.gold, world.prana)
    passed = (interpreted and world.pending_sign is None and repeated == event
              and expected == applied == final and mind.trust == expected_trust)
    return _result(case_id, title, passed, action=choice.action_id,
                   effect=event.details["effect"], interpretation=choice.interpretation_id,
                   hp=world.hero.hp, gold=world.hero.gold, prana=world.prana, trust=mind.trust)


def _class_choice(seed):
    world = World(seed)
    before = world.class_options()
    world.hero.trips = 3
    actions = world.class_options()
    # Дважды отложив выбор, герой должен выбрать одно из трёх направлений.
    for _ in range(2):
        if not world.select_class("defer_class") or world.class_options():
            return _result("class_choice", "Выбор специализации", False)
        world.location = "training"
        world.return_to_town()
    required = world.class_options()
    mind = Mind.from_seed("hero", seed)
    _, choice = _decision(mind, "class_choice", "specialize", {}, required)
    selected = world.select_class(choice.action_id)
    classes = {"class_knight", "class_mage", "class_trickster"}
    passed = (not before and set(actions) == classes | {"defer_class"}
              and set(required) == classes and selected and not world.class_options())
    return _result("class_choice", "Выбор специализации", passed,
                   available=list(required), action=choice.action_id)


def _repeat_boss(seed):
    world = World(seed)
    encounters = []
    boss_ids = []
    observed_hp = []
    for _ in range(2):
        now = world.tick * TICK_SECONDS
        boss_id = world.start_combat("boss", now)
        boss_ids.append(boss_id)
        encounters.append(world.combat.encounter_id)
        boss = world.actors[boss_id]
        observed_hp.append(boss.hp)
        # Фикстура последнего раунда позволяет проверить две победы и единственную награду.
        boss.hp = 1
        for actor_id in ("hero", boss_id):
            world.submit(actor_id, world.combat_token(actor_id), "attack", now)
        for _tick in range(ROUND_TICKS):
            world.advance((world.tick + 1) * TICK_SECONDS)
        if world.combat:
            return _result("repeat_boss", "Возвращение босса", False, encounters=encounters)
        world.return_to_town()
    rewards = [event.details["gold"] for event in world.events if event.kind == "victory"]
    passed = (rewards == [50, 0] and world.hero.gold == 70 and boss_ids[0] == boss_ids[1]
              and encounters[0] != encounters[1] and observed_hp == [140, 140])
    return _result("repeat_boss", "Возвращение босса", passed, actors=boss_ids,
                   encounters=encounters, spawn_hp=observed_hp, rewards=rewards)


def run_suite(seed=1):
    world, choices = simulate_combat(seed)
    actors = {step["actor_id"] for step in choices}
    resolved = [event for event in world.events if event.kind == "round_resolved"]
    battle = _result("ordinary_combat", "Обычный бой", bool(resolved) and world.combat is None
                     and "hero" in actors and len(actors) == 2,
                     rounds=len(resolved), decisions=choices, hero_hp=world.hero.hp)
    return [
        battle, _low_hp(), _chest(), _full_backpack(seed), _defeat(), _route(),
        _blocked_path(seed), _trade(seed), _sign(seed, "positive"), _sign(seed, "negative"),
        _class_choice(seed), _repeat_boss(seed),
    ]
