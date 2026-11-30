"""Triggers and decision features for ordinary life effects."""
from .status_effects import MAX_LEARNING_BONUS
from .world import TICK_SECONDS

COUNTERACTIONS = {
    "soaked": ("seek_shelter", 80), "storm_fear": ("seek_shelter", 80), "fog_blind": ("take_road", 40),
    "drunk": ("sober_up", 60), "legless": ("sober_up", 90), "hangover": ("get_treated", 50),
    "wounded": ("get_treated", 70), "battle_fatigue": ("rest", 60), "sleepless": ("sleep", 90),
    "dungeon_chill": ("surface_break", 40), "quarrel": ("make_peace", 50), "card_loss": ("no_cards", 70),
    "idle": ("take_quest", 60), "broken_sleep": ("rest", 40),
}
VOICE_LINES = {
    "drunk": "Стол качается. Или это я?",
    "legless": "Пожалуй, пора посидеть… Нет, прилечь.",
    "hangover": "Утро пришло. Голова не согласна.",
    "quarrel": "Можно было сказать спокойнее.",
    "inspired": "Вот теперь хочется взяться за дело.",
    "sign_sting": "Не за это же, в самом деле.",
}
RESPONSE_LINES = {
    "seek_shelter": "Промокну насквозь. Пережду под крышей.",
    "take_road": "В тумане лучше держаться дороги.",
    "sober_up": "На сегодня хватит. Пора прийти в себя.",
    "get_treated": "Пусть лекарь посмотрит.",
    "rest": "Пора передохнуть.", "sleep": "Надо наконец выспаться.",
    "surface_break": "Поднимусь наверх, пока совсем не продрогну.",
    "make_peace": "Надо поговорить и помириться.",
    "no_cards": "Сегодня к картам больше не сяду.", "take_quest": "Поищу поручение в гильдии.",
}
LIFE_REVIEWS = {
    "hangover": ("Перебрал с элем.", "Две кружки — достаточно. Третья только портит утро."),
    "soaked": ("Слишком долго был под дождём.", "Когда дождь не стихает, лучше переждать под крышей."),
    "wounded": ("Не поберёг себя в бою.", "В следующий раз лучше отступить до серьёзной раны."),
    "card_loss": ("Поставил вещь в карты.", "Вещи в карты больше ставить не стоит."),
    "quarrel": ("Разговор вышел резким.", "Стоит выслушать товарища и не спешить с ответом."),
}


def counter_weight(weight, urgent):
    return weight / 2 if urgent else weight


def advance_environment(world, state, *, underground, exposed, weather):
    wet = exposed and weather in ("rain", "storm")
    for live, slot, effect_id, key, seconds, clear_seconds in (
        (wet, "weather", "soaked", "wet_since", 60, 120),
        (underground, "journey", "dungeon_chill", "dungeon_since", 120, 60),
    ):
        active = world.status_effects.get(slot)
        applied = active and active.effect_id == effect_id
        if live:
            since = state.setdefault(key, world.tick)
            if applied and active.expires_tick is not None:
                world.set_status_timer(slot, None)
            elif not applied and world.tick - since >= int(seconds / TICK_SECONDS):
                world.apply_life_status(effect_id, key)
        else:
            state.pop(key, None)
            if applied and active.expires_tick is None and (slot != "weather" or not exposed):
                world.set_status_timer(slot, clear_seconds)
    present = world.status_effects.get("weather")
    if present and present.effect_id == "soaked":
        return
    weather_effect = {"storm": "storm_fear", "fog": "fog_blind", "clear": "sunny"}.get(weather) if exposed else None
    if weather_effect == "sunny" and world.night_ticks_left:
        weather_effect = None
    if weather_effect and (not present or present.effect_id != weather_effect):
        world.apply_life_status(weather_effect, weather)
    elif not weather_effect:
        world.remove_status("weather", reason="no_exposure")


def record_battle(world, state, *, won, defeated, fled):
    state["fights"] = state.get("fights", 0) + 1
    state["wins"] = state.get("wins", 0) + 1 if won else 0
    active = world.status_effects.get("fight")
    if fled:
        world.remove_status("fight", reason="retreat", effects={"on_a_roll"})
    if defeated or (won or fled) and world.hero.hp * 4 < world.hero.max_hp:
        world.apply_life_status("wounded", "defeat" if defeated else "low_health")
    elif active and active.effect_id == "wounded":
        return
    elif state["fights"] >= 6:
        if not active or active.effect_id != "battle_fatigue":
            world.apply_life_status("battle_fatigue", "many_fights")
    elif state["wins"] >= 3:
        world.apply_life_status("on_a_roll", "wins")
    elif won and world.hero.hp * 10 < world.hero.max_hp * 3:
        world.apply_life_status("adrenaline", "close_victory")


def finish_rest(world, state, duration_ticks):
    state["slept"] = True
    state["missed_nights"] = 0
    state["fights"] = 0
    world.remove_status("fight", reason="rest", effects={"battle_fatigue"})
    world.remove_status("sleep", reason="slept", effects={"sleepless", "broken_sleep"})
    if duration_ticks >= int(60 / TICK_SECONDS):
        world.apply_life_status("rested", "tavern_sleep")


def update_nights(world, state):
    night = bool(world.night_ticks_left)
    if state.get("night") == night:
        return
    if night:
        state["slept"] = False
    elif state.get("night") and not state.get("slept"):
        state["missed_nights"] = state.get("missed_nights", 0) + 1
        if state["missed_nights"] == 2:
            world.apply_life_status("sleepless", "no_sleep")
    state["night"] = night


def learning_weight(bonus):
    return max(.25, 1 + min(MAX_LEARNING_BONUS, bonus) / 100)
