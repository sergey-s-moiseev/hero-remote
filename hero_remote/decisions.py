"""Наблюдение персонажа и воспроизводимая локальная политика стенда."""
from __future__ import annotations

import json

from .progression import PAST_EXPERIENCE, PREFERRED_SKILLS, animal_affinity, aptitude_affinities
from collections import deque
from dataclasses import dataclass, field, fields
from random import Random
from re import findall
from types import MappingProxyType
from typing import Mapping

from .local_quests import SURFACE_QUESTS
from .sign_impact import decision_bias


def _bounded(value: int) -> int:
    return max(0, min(100, value))


@dataclass(frozen=True)
class Traits:
    bravery: int = 50
    greed: int = 50
    curiosity: int = 50
    vanity: int = 50
    stubbornness: int = 50

    def __post_init__(self):
        for item in fields(self):
            value = getattr(self, item.name)
            if type(value) is not int or value != _bounded(value):
                raise ValueError(f"Недопустимое значение черты {item.name}")


@dataclass(frozen=True)
class Episode:
    event_id: str | int
    outcome: str
    tags: tuple[str, ...]
    important: bool
    order: int


@dataclass(frozen=True)
class Belief:
    subject_tag: str
    interpretation_id: str
    supports: tuple[str | int, ...] = ()
    contradictions: tuple[str | int, ...] = ()
    established: bool = False


PRIORITIES = {
    "duty": "Ставит обязательства на первое место.",
    "solidarity": "Ценит взаимовыручку и людей, с которыми уже прошёл трудности.",
    "preparation": "Ценит подготовку и предпочитает заранее оставлять себе выход.",
    "discovery": "Ценит новые находки и возможность чему-то научиться.",
    "craft": "Ценит мастерство и бережное обращение с вещами.",
    "hospitality": "Ценит гостеприимство и замечает, когда кому-то нужна передышка.",
    "independence": "Ценит самостоятельность и возможность выбирать свой путь.",
}
BACKSTORY_THEMES = {
    "duty": ("duty", "oath", "vow", "obligation", "долг", "клятв", "обязан"),
    "solidarity": ("rescu", "protect", "together", "friend", "спас", "защит", "вместе", "друз", "товарищ"),
    "preparation": ("cautio", "prepar", "surviv", "suppl", "осторож", "подготов", "выжил", "запас"),
    "discovery": ("explor", "discover", "myster", "curio", "unknown", "research", "исслед", "открыт", "тайн", "неизвест"),
    "craft": ("craft", "blacksmith", "forge", "mend", "repair", "ремес", "кузн", "мастер", "чини", "чинит"),
    "hospitality": ("innkeep", "host", "guest", "tavern", "гостеприим", "постоял", "таверн", "гост"),
    "independence": ("freedom", "independ", "drifter", "свобод", "независ", "одиноч", "скитал"),
}


def backstory_priority(text: str) -> str | None:
    words = set(findall(r"[^\W\d_]+", text.casefold()))
    matches = {priority: sum(word.startswith(stems) for word in words)
               for priority, stems in BACKSTORY_THEMES.items()}
    best = max(matches.values())
    winners = [priority for priority, count in matches.items() if count == best]
    return winners[0] if best and len(winners) == 1 else None


CAST_PRIORITIES = {
    "clerk": "duty", "innkeeper": "hospitality", "caretaker": "solidarity", "physician": "preparation",
    "guard": "duty", "guild_registrar": "duty", "guild_instructor": "craft", "guild_ranker": "duty",
    "guild_pet_trainer": "craft", "blacksmith": "craft", "tavern_server": "hospitality",
    "guild_server": "hospitality", "ferryman": "preparation", "quarry_master": "craft",
    "harbor_master": "duty", "dockworker": "craft",
    "west_ranger": "preparation", "charcoal_burner": "craft", "forest_keeper": "discovery",
    "east_lookout": "duty", "party_taya": "discovery", "party_klim": "hospitality",
    "party_vara": "solidarity", "party_miron": "preparation", "party_lada": "independence",
    "party_neveya": "solidarity", "party_velmir": "discovery", "party_zlata": "duty",
}


@dataclass(frozen=True)
class Outlook:
    priority: str = "duty"
    sociability: int = 50
    prudence: int = 50

    def __post_init__(self):
        if self.priority not in PRIORITIES:
            raise ValueError("Неизвестный жизненный приоритет")
        for value in (self.sociability, self.prudence):
            if type(value) is not int or value != _bounded(value):
                raise ValueError("Недопустимое значение темперамента")

    @classmethod
    def from_seed(cls, actor_id, seed):
        rng = Random(f"outlook:{seed}:{actor_id}")
        priority = CAST_PRIORITIES.get(actor_id) or rng.choice(tuple(PRIORITIES))
        return cls(priority, rng.randrange(25, 76), rng.randrange(25, 76))


@dataclass(frozen=True)
class Observation:
    actor_id: str
    situation: str
    goal: str
    facts: Mapping
    actions: tuple[str, ...]
    traits: Traits
    quirk: str
    fear: int
    confidence: int
    trust: int
    preferences: Mapping[str, int]
    memories: tuple[Episode, ...]
    beliefs: tuple[Belief, ...]
    tags: tuple[str, ...]
    outlook: Outlook = field(default_factory=Outlook)
    relationships: Mapping[str, int] = field(default_factory=dict)
    backstory: str = ""


@dataclass
class Mind:
    actor_id: str
    traits: Traits = field(default_factory=Traits)
    quirk: str = "spoon_collector"
    fear: int = 50
    confidence: int = 50
    trust: int = 50
    preferences: dict[str, int] = field(default_factory=dict)
    recent: deque = field(default_factory=lambda: deque(maxlen=12))
    important: deque = field(default_factory=lambda: deque(maxlen=20))
    beliefs: dict = field(default_factory=dict)
    outlook: Outlook = field(default_factory=Outlook)
    relationships: dict[str, int] = field(default_factory=dict)
    _seen: dict = field(default_factory=dict, repr=False)
    combat_lessons: dict[str, set[str]] = field(default_factory=dict)
    long_term: dict = field(default_factory=dict)
    backstory: str = ""

    SEEN_LIMIT = 4096  # максимум запомненных событий; самые старые вытесняются

    @property
    def _next_order(self) -> int:
        # Счётчик монотонен и не зависит от вытеснения; после загрузки сейва
        # (store подставляет _seen напрямую) восстанавливается из данных.
        counter = self.__dict__.get("_order_counter")
        if counter is None:
            counter = max(self._seen.values(), default=0) + 1
            self.__dict__["_order_counter"] = counter
        return counter

    @classmethod
    def from_seed(cls, actor_id: str, seed: int) -> Mind:
        rng = Random(f"{seed}:{actor_id}")
        traits = Traits(*(rng.randint(0, 100) for _ in fields(Traits)))
        return cls(actor_id, traits, rng.choice(("spoon_collector", "map_collector")),
                   preferences=dict(PAST_EXPERIENCE.get(actor_id, {})),
                   outlook=Outlook.from_seed(actor_id, seed))

    def remember(self, event_id, outcome, tags=(), *, important=False,
                 direction=None, success=None, interpretation_id=None, trust_change=None, relations=None,
                 courage_modifier=0):
        """Принимает только события, наблюдавшиеся этим персонажем."""
        durable = important and (relations or outcome.startswith(("joint_", "divine_")) or outcome == "first_prayer")
        if event_id in self._seen or (
            durable and any(old.event_id == event_id for old, _ in self.long_term.values())
        ):
            return
        if interpretation_id is not None and interpretation_id not in SIGN_OPTIONS.get(outcome, {}).values():
            raise ValueError("Толкование несовместимо с наблюдаемым знаком")
        order = self._next_order
        self.__dict__["_order_counter"] = order + 1
        self._seen[event_id] = order
        if len(self._seen) > self.SEEN_LIMIT:
            # dict упорядочен по вставке: вытесняем самое старое событие.
            del self._seen[next(iter(self._seen))]
        episode = Episode(event_id, outcome, tuple(tags), important, order)
        self.recent.append(episode)
        if important:
            self.important.append(episode)
        if durable:
            key = (outcome, tuple(sorted(set(tags))))
            first, count = self.long_term.get(key, (episode, 0))
            self.long_term[key] = (first, count + 1)
        for actor_id, change in (relations or {}).items():
            self.relationships[actor_id] = _bounded(self.relationships.get(actor_id, 50) + change)
        if outcome == "defeat":
            self.fear = _bounded(self.fear + max(0, 15 - courage_modifier // 5))
            self.confidence = _bounded(self.confidence - 10)
        elif outcome == "ambushed":
            self.fear = _bounded(self.fear + max(0, 10 - courage_modifier // 5))
        elif outcome == "victory":
            self.fear = _bounded(self.fear - 5)
            self.confidence = _bounded(self.confidence + 5)
        if direction is not None and success is not None:
            change = 2 if success else -1
            self.preferences[direction] = _bounded(self.preferences.get(direction, 50) + change)
        if outcome in ("positive_sign", "negative_sign") and interpretation_id is not None:
            self._record_belief(episode, interpretation_id)
            if trust_change is None:
                trust_change = SIGN_TRUST[interpretation_id]
        self.trust = _bounded(self.trust + (trust_change or 0))

    def _record_belief(self, episode, interpretation_id):
        # Первый тег обозначает наблюдаемый предмет знака (например, сундук).
        subject = episode.tags[0] if episode.tags else "divine_sign"
        key = (subject, interpretation_id)
        self.beliefs.setdefault(key, Belief(subject, interpretation_id))
        for (tag, meaning), previous in tuple(self.beliefs.items()):
            if tag != subject:
                continue
            supports = previous.supports
            contradictions = previous.contradictions
            if meaning == interpretation_id:
                supports += (episode.event_id,)
            else:
                contradictions += (episode.event_id,)
            # После смены мнения нужны новые подтверждения.
            # Вытесненные из _seen события считаются древними (порядок 0).
            last_doubt = self._seen.get(contradictions[-1], 0) if contradictions else 0
            last_support = self._seen.get(supports[-1], 0) if supports else 0
            established = previous.established
            if len(supports) >= 3 and self._seen.get(supports[-3], 0) > last_doubt:
                established = True
            if len(contradictions) >= 2 and self._seen.get(contradictions[-2], 0) > last_support:
                established = False
            self.beliefs[(tag, meaning)] = Belief(tag, meaning, supports, contradictions, established)

    def recover_in_town(self, intervals: int = 1):
        """Один интервал соответствует десяти завершённым активным секундам."""
        if intervals < 0:
            raise ValueError("Отрицательная длительность восстановления")
        for field_name in ("fear", "confidence"):
            value = getattr(self, field_name)
            delta = max(-intervals, min(intervals, 50 - value))
            setattr(self, field_name, value + delta)

    def recollections(self, tags, *, limit=5, related_only=False):
        context = set(tags)
        episodes = {e.event_id: e for e in (*self.recent, *self.important)}
        episodes.update((episode.event_id, episode) for episode, _ in self.long_term.values()
                        if context.intersection(episode.tags))
        return tuple(sorted(
            (e for e in episodes.values() if not related_only or context.intersection(e.tags)),
            key=lambda e: (len(context.intersection(e.tags)), e.important, e.order),
            reverse=True,
        )[:limit])

    def god_regard(self, deity):
        return sum(min(3, count) * (1 if episode.outcome == "divine_help_witnessed" else -1)
                   for episode, count in self.long_term.values()
                   if deity in episode.tags
                   and episode.outcome in {"divine_help_witnessed", "divine_harm_witnessed"})

    def observe(self, situation, goal, facts, actions, tags=()) -> Observation:
        actions = tuple(actions)
        allowed = {row["action"] for row in facts["candidates"]} if situation == "gear_choice" else ACTION_CATALOG
        if not actions or len(set(actions)) != len(actions) or any(a not in allowed for a in actions):
            raise ValueError("Требуется непустой набор различных допустимых действий каталога")
        context = set(tags) | {goal, situation}
        memories = self.recollections(context)
        beliefs = tuple(b for b in self.beliefs.values() if b.subject_tag in context)
        return Observation(self.actor_id, situation, goal, MappingProxyType(dict(facts)), actions,
                           self.traits, self.quirk, self.fear, self.confidence, self.trust,
                           MappingProxyType(self.preferences.copy()), memories, beliefs, tuple(tags), self.outlook,
                           MappingProxyType({actor: score for actor, score in self.relationships.items()
                                             if actor in context}), self.backstory)


@dataclass(frozen=True)
class Decision:
    action_id: str
    reason_code: str
    interpretation_id: str | None = None


def gear_action(action):
    if not isinstance(action, str):
        return None
    if action == "keep":
        return action
    base, _, uid = action.partition(":")
    if base == "equip" and uid.isascii() and uid.isdecimal() and not uid.startswith("0"):
        return base
    return None


ACTION_CATALOG = {
    "impulse_accept": "accept", "impulse_busy": "busy", "impulse_tired": "tired",
    "impulse_no_mood": "no_mood", "impulse_principle": "principle",
    "attack": "fight", "strike": "melee", "magic": "magic", "distract": "cunning",
    "defend": "safety", "flee": "escape", "potion": "heal", "first_aid": "heal",
    "open_chest": "loot", "bypass": "safety", "return_town": "regroup", "leave_loot": "travel",
    "explore": "discover", "familiar_route": "safety", "sell": "profit", "sell_potion": "profit", "buy_potion": "prepare",
    "sell_gear": "profit", "repair_gear": "prepare", "replace_gear": "prepare",
    "form_party": "prepare", "go_solo": "travel",
    "recruit_one": "prepare", "join_party": "prepare", "decline_party": "decline",
    "assist_attack": "fight", "assist_guard": "safety", "assist_heal": "heal",
    "assist_bless": "prepare", "assist_focus": "prepare",
    "barter_gear": "prepare", "sell_to_peer": "profit", "buy_from_peer": "prepare",
    "accept_trade": "profit", "decline_trade": "save",
    "bid_market": "prepare", "decline_market": "save", "list_market": "profit",
    "keep_gold": "save", "pray": "faith", "persist": "continue", "reconsider": "reassess",
    "skip_prayer": "continue", "defer_quest": "decline",
    "hunt_forest": "hunt", "hunt_creek": "hunt", "hunt_quarry": "hunt",
    "hunt_meadow_burrows": "hunt", "hunt_old_cellar": "hunt", "hunt_fallow_orchard": "hunt",
    "hunt_birch_edge": "hunt", "hunt_river_stones": "hunt",
    "tavern_drink": "unwind", "tavern_meal": "recover", "guild_chat": "socialize", "pursue_quest": "progress",
    "talk_klim": "socialize", "talk_vara": "socialize", "talk_taya": "socialize",
    "talk_lada": "socialize", "talk_miron": "socialize", "talk_host": "socialize",
    "accept_chat": "socialize", "decline_chat": "decline",
    "cards_gold": "profit", "cards_trophy": "unwind", "cards_gear": "risk",
    "rest_tavern": "recover", "rest_temple": "recover", "accept_quest": "progress",
    "take_loot": "loot", "upgrade_weapon": "prepare", "upgrade_outfit": "prepare",
    "seek_shelter": "safety", "take_road": "safety", "sober_up": "recover", "get_treated": "heal",
    "rest": "recover", "sleep": "recover", "surface_break": "safety", "make_peace": "socialize",
    "no_cards": "safety", "take_quest": "progress",
    "upgrade_offhand": "prepare", "upgrade_accessory": "prepare",
    "upgrade_head": "prepare", "upgrade_back": "prepare",
    "work": "duty", "take_break": "recover",
    "class_knight": "melee", "class_mage": "magic", "class_trickster": "cunning",
    "class_healer": "medicine", "class_hunter": "hunt", "defer_class": "explore",
    "tame_animal": "care", "leave_animal": "travel",
    **dict.fromkeys(SURFACE_QUESTS, "discover"),
    **dict.fromkeys((f"commission_{index}" for index in range(12)), "duty"),
}

SIGN_OPTIONS = {
    "positive_sign": {"persist": "approval", "reconsider": "unclear", "pray": "approval"},
    "negative_sign": {"persist": "trial", "reconsider": "call_to_change", "pray": "unclear"},
}
SIGN_TRUST = {"approval": 1, "trial": 1, "call_to_change": -1, "unclear": 0}
_OUTING_WEATHER_BIAS = {"clear": 6, "rain": -6, "fog": -4, "storm": -12}
_SOCIAL_WEATHER_BIAS = {"rain": 8, "fog": 4, "storm": 16}
_CHAT_PRIORITIES = {"hospitality": 4, "solidarity": 2, "independence": -3}


def decision_options(observation: Observation) -> tuple[Decision, ...]:
    if observation.situation == "gear_choice":
        reasons = {row["action"]: row["reason"] for row in observation.facts["candidates"]}
        return tuple(Decision(action, reasons[action]) for action in observation.actions)
    interpretations = SIGN_OPTIONS.get(observation.situation)
    return tuple(
        Decision(action, ACTION_CATALOG[action], interpretations[action] if interpretations else None)
        for action in observation.actions
        if interpretations is None or action in interpretations
    )


def validate_response(observation: Observation, response: dict | str) -> Decision:
    """Проверяет нормализованный ответ против конкретного предложения мира."""
    if isinstance(response, str):
        response = json.loads(response)
    expected = {"action_id", "reason_code"}
    if observation.situation in SIGN_OPTIONS:
        expected.add("interpretation_id")
    if not isinstance(response, dict) or set(response) != expected:
        raise ValueError("Ответ содержит лишние или пропущенные поля")
    if any(type(value) is not str for value in response.values()):
        raise ValueError("Идентификаторы ответа должны быть строками")
    choice = Decision(**response)
    if choice not in decision_options(observation):
        raise ValueError("Действие, мотив или толкование отсутствует в предложении")
    return choice


def prior_scores(observation: Observation) -> dict[str, float]:
    """Оценки линейной политики в исходной шкале."""
    o = observation
    if o.situation == "impulse":
        preferred = o.facts["local_impulse_action"]
        return {action: 100 if action == preferred else 0 for action in o.actions}
    if o.situation == "gear_choice":
        return {row["action"]: row.get("preference", row["rating"]) for row in o.facts["candidates"]}
    if o.situation == "commission":
        return {action: -index * 10 for index, action in enumerate(o.actions)}
    if o.situation == "life_response":
        return {action: o.facts["response_weights"].get(action, o.facts.get("continue_score", 30))
                for action in o.actions}
    if o.situation == "social_partner":
        partners = o.facts["interlocutors"]
        return {action: o.relationships.get(partners[action], 50) + .01 * (len(o.actions) - index)
                for index, action in enumerate(o.actions)}
    if o.situation == "social_reply":
        facts = o.facts
        regard = o.relationships.get(facts.get("visitor"), 50)
        if "social_mood" in facts:
            hp = facts["hp"] / max(1, facts["max_hp"])
            shared_chat = any(memory.outcome == "guild_chat" and facts.get("visitor") in memory.tags
                              for memory in o.memories)
            acceptance = (65 + (regard - 50) * .45 + (o.outlook.sociability - 50) * .3
                          + (o.confidence - o.fear) * .12 + facts["social_mood"] * .55
                          - (1 - hp) * 20 - facts["social_fatigue"]
                          + 4 * shared_chat + _CHAT_PRIORITIES.get(o.outlook.priority, 0))
        else:
            acceptance = 40 + regard / 2 + o.outlook.sociability / 5
        scores = {"accept_chat": acceptance, "decline_chat": 57}
        return {action: scores[action] for action in o.actions}
    t = o.traits
    facts = o.facts
    hp = facts.get("hp", 100) / max(1, facts.get("max_hp", 100))
    context = set(o.tags) | {o.situation, o.goal}
    related = [m for m in o.memories if context.intersection(m.tags)]
    losses = sum(m.outcome == "defeat" for m in related)
    courage = t.bravery + (o.confidence - o.fear) / 3 - 5 * losses + facts.get("courage_modifier", 0)
    warning = sum(m.outcome == "negative_sign" for m in related)
    reward = t.greed + (10 if o.quirk == "spoon_collector" and "spoon" in context else 0)
    curiosity = t.curiosity + (10 if o.quirk == "map_collector" and "map" in context else 0)
    outlook = o.outlook
    prudence = (outlook.prudence - 50) / 5
    sociability = (outlook.sociability - 50) / 5
    regard = o.relationships.get(facts.get("visitor", "hero"), 50) - 50
    aptitudes = aptitude_affinities(o, vocation=facts.get("vocation"))
    animals = animal_affinity(o)
    scores = {
        "attack": courage + (30 if hp > .25 else 0),
        "strike": courage + o.preferences.get("melee", 50) - 52,
        "magic": curiosity + o.preferences.get("magic", 50) - 54,
        "distract": (100 - courage) / 2,
        "defend": 20 + (o.fear - 50) / 4 + prudence,
        "potion": (1 - hp) * 65, "first_aid": (1 - hp) * 105,
        "flee": (1 - hp) * (100 - courage + 2 * prudence),
        "open_chest": reward, "bypass": 55 + 5 * losses, "return_town": 65,
        "leave_loot": curiosity, "explore": curiosity, "familiar_route": 55 + 5 * losses,
        "sell": 35 + reward / 2, "sell_potion": 93, "sell_gear": 94, "keep_gold": 20 + reward / 3,
        "repair_gear": 88, "replace_gear": 96,
        "buy_potion": 45 + (1 - hp) * 20, "pray": o.trust / 2,
        "rest_tavern": 75 - reward / 4, "rest_temple": 52 + reward / 6,
        "accept_quest": 70, "take_loot": 105 if facts.get("upgrade") else 70 + reward / 5,
        "upgrade_weapon": 80 + t.bravery / 5, "upgrade_outfit": 90 - t.bravery / 5,
        "upgrade_offhand": 86 - t.bravery / 6, "upgrade_accessory": 84,
        "upgrade_head": 83, "upgrade_back": 82,
        "work": 65 - t.curiosity / 5,
        "form_party": 41 + t.curiosity / 4 + 7 * facts.get("candidates", 0) + (8 if facts.get("boss_contract") else 0),
        "go_solo": 51 + t.bravery / 4,
        "recruit_one": 42 + t.curiosity / 4,
        "join_party": 65 + t.curiosity / 5, "decline_party": 35 + t.stubbornness / 5,
        "skip_prayer": 20, "defer_quest": 25,
        "hunt_forest": 30 + (courage + curiosity) / 5,
        "hunt_creek": 30 + curiosity / 3,
        "hunt_quarry": 30 + courage / 3,
        "hunt_meadow_burrows": 34 + curiosity / 4,
        "hunt_old_cellar": 28 + (courage + curiosity) / 5,
        "hunt_fallow_orchard": 30 + (courage + curiosity) / 5,
        "hunt_birch_edge": 31 + curiosity / 3,
        "hunt_river_stones": 32 + curiosity / 3,
        "cards_gold": 35 + reward / 4,
        "cards_trophy": 38 + curiosity / 5,
        "cards_gear": 29 + courage / 4,
        "tavern_drink": 45 + (o.fear - t.greed) / 5,
        "guild_chat": 35 + t.vanity / 4 + o.trust / 8 + sociability,
        "pursue_quest": 40 + t.stubbornness / 5,
        "assist_attack": 52 + t.bravery / 3 + (10 if facts.get("role") == "damage" else 0),
        "assist_guard": 52 + (1 - hp) * 40 + (15 if facts.get("role") == "tank" else 0),
        "assist_heal": 68 + (1 - hp) * 50,
        "assist_bless": 100, "assist_focus": 100,
        "barter_gear": 100, "sell_to_peer": 79, "buy_from_peer": 84,
        "accept_trade": 72 + reward / 8, "decline_trade": 45,
        "bid_market": 55 + min(15, facts.get("gold", 0) - facts.get("limit", 0)),
        "decline_market": 57 + t.greed / 15,
        "list_market": 78 + curiosity / 5 + min(12, facts.get("value", 0)) - (12 if not facts.get("gold") else 0),
        "take_break": 25 + t.vanity / 5 + (20 if facts.get("shift", 0) % 3 == 2 else 0),
        "class_knight": aptitudes["brawn"],
        "class_mage": aptitudes["magic"] + (curiosity - t.curiosity) / 3,
        "class_trickster": aptitudes["agility"] + (t.bravery - courage) / 3,
        "class_healer": aptitudes["care"],
        "class_hunter": aptitudes["agility"] + (animals - 50) / 2,
        "tame_animal": animals,
        "leave_animal": 62,
        "defer_class": t.stubbornness / 2,
        "persist": t.stubbornness + (30 if o.situation == "positive_sign" else -10),
        "reconsider": 50 + 10 * warning,
    }
    if outlook.priority == "solidarity":
        scores["assist_guard"] += 6 + regard / 8
        scores["join_party"] += regard / 4
    elif outlook.priority == "preparation":
        scores["assist_guard"] += max(0, prudence)
        scores["decline_party"] += 8 * (1 - hp)
    elif outlook.priority == "independence":
        scores["go_solo"] += 6
    elif outlook.priority == "hospitality":
        scores["assist_heal"] += 6
        scores["guild_chat"] += 5
    elif outlook.priority == "craft":
        scores["repair_gear"] += 6
    if o.situation == "routine":
        if facts.get("visitor_present"):
            scores["work"] += max(0, regard) / 5
        scores["take_break"] += (o.fear - 50) / 5
    if o.situation == "party_combat" and outlook.priority == "preparation":
        own_hp = facts.get("own_health", 100) / max(1, facts.get("own_max_health", 100))
        scores["assist_guard"] += (1 - own_hp) * 12
    if o.situation == "party_combat" and outlook.priority == "discovery":
        enemy = facts.get("enemy_kind")
        remembered = next((m for m in related if enemy in m.tags and m.outcome in ("victory", "defeat")), None)
        if remembered:
            action = "assist_attack" if remembered.outcome == "victory" else "assist_guard"
            scores[action] += 8
    if o.situation == "pastime":
        weather = facts.get("weather")
        social = _SOCIAL_WEATHER_BIAS.get(weather, 0)
        scores["tavern_drink"] += social
        scores["guild_chat"] += social
        for action, variation in facts["variation"].items():
            scores[action] = scores.get(action, 40 + curiosity / 5) + variation
            if ACTION_CATALOG.get(action) == "hunt":
                scores[action] += _OUTING_WEATHER_BIAS.get(weather, 0)
    if o.situation == "weather_departure":
        scores["take_break"] = 62 + prudence - (courage - 50) / 3
    if o.situation == "route":
        for action, interest in facts.get("route_interest", {}).items():
            scores[action] += interest
        for action, destination in facts.get("route_destinations", {}).items():
            danger = any(destination in memory.tags and memory.outcome in ("defeat", "escaped", "ambushed")
                         for memory in related)
            if danger:
                scores[action] -= 8 + max(0, prudence)
    if o.situation in SIGN_OPTIONS and "reaction_roll" in facts:
        scores["persist"] += (o.confidence - o.fear + o.trust - 50) / 5 + facts["reaction_roll"]
        scores["reconsider"] += (1 - hp) * 18
    if o.situation == "outing":
        weather = facts.get("weather")
        for action, target in facts["local_goals"].items():
            approach = (t.bravery / 8 if target["combat_detour"]
                        else t.bravery / 15 + max(0, curiosity - t.bravery - 15) / 3)
            scores[action] = (49 + curiosity / 3 + approach
                              + t.greed * target["gold"] / 100 - target["distance"] / 6
                              + (8 if target.get("new_lead") else 0)
                              + {"available": 0, "accepted": 8, "objective_complete": 25}[target["status"]])
            if target["combat_detour"]:
                scores[action] -= prudence * (2 - hp)
            if target["status"] == "available" and target.get("outdoors"):
                scores[action] += _OUTING_WEATHER_BIAS.get(weather, 0)
            if outlook.priority == "discovery" and target.get("new_lead"):
                scores[action] += 5
            if outlook.priority == "duty" and target["status"] != "available":
                scores[action] += 5
            giver = target.get("giver")
            if giver:
                if any(giver in episode.tags and episode.outcome == "local_quest_reward" for episode in related):
                    scores[action] += min(5, max(0, o.relationships.get(giver, 50) - 50) / 5)
                if target["status"] != "available" and any(
                        episode.important and action in episode.tags for episode in related):
                    scores[action] += 4
    if o.situation == "training":
        scores["strike"] = t.bravery
        scores["magic"] = curiosity
        scores["distract"] = (t.curiosity + (100 - t.bravery)) / 2
        scores["first_aid"] = 100 - t.greed
        for action, preference in PREFERRED_SKILLS.items():
            scores[action] += (o.preferences.get(preference, 50) - 50) / 2
    if o.situation == "guild_cards":
        scores[facts["preferred_stake"]] += 18
        if facts.get("festival") == "cards":
            scores[facts["preferred_stake"]] += 8
    if o.situation == "auction_bid" and facts.get("festival") == "fair":
        scores["bid_market"] += 5
    if facts.get("out_of_ammunition"):
        scores["flee"] += 28
    if facts.get("supply_chest"):
        scores["open_chest"] += 28 if hp >= 0.5 else -25
    if facts.get("elite_skill") == "quake":
        scores["assist_guard"] += 35
    elif facts.get("elite_skill") == "mend":
        scores["assist_attack"] += 35
    if o.situation == "boss_encounter":
        scores["attack"] += 13 * facts.get("companions", 0) + max(0, hp - 0.5) * 20
    if o.situation == "form_party" and not facts.get("group_required"):
        for action, cost in facts.get("cost_per_action", {}).items():
            scores[action] -= 80 * cost / max(1, facts["gold"])
    if o.situation == "join_party" and "hire_fee" in facts:
        reward = min(20, 50 * facts["hire_fee"] / (facts["gold"] + 1))
        # A large level gap still matters, but cannot make paid parties impossible to recruit.
        risk = min(12, max(0, facts["hero_level"] - facts["level"]))
        scores["join_party"] += reward - 2 * risk - 48 * (1 - hp) + sociability + regard / 2
        if "god_regard" in facts:
            scores["join_party"] += max(-45, min(45, facts["god_regard"] * 12))
        scores["decline_party"] += prudence + 4 * losses
        target = facts.get("target")
        experience = next((m for m in related if target in m.tags and m.outcome in ("victory", "defeat", "escaped")), None)
        if outlook.priority == "discovery" and target and experience is None:
            scores["join_party"] += 7
        elif outlook.priority == "hospitality" and facts.get("hero_hp", 100) * 4 < facts.get("hero_max_hp", 100) * 3:
            score = "join_party" if facts.get("own_supplies") and hp >= .75 else "decline_party"
            scores[score] += 8
        elif outlook.priority == "preparation" and experience and "hard_won" in experience.tags:
            if not facts.get("hero_supplies"):
                scores["decline_party"] += 22
        elif outlook.priority == "independence" and facts.get("has_own_plan"):
            scores["decline_party"] += 20
    if o.situation == "guild_trade":
        scores["accept_trade"] += regard / 3
    if o.situation == "auction_bid" and facts.get("upgrade"):
        scores["bid_market"] += 15
    if o.situation == "auction_list" and facts.get("immediate"):
        scores["sell"] = 70 + outlook.prudence / 3 + (10 if not facts.get("gold") else 0)
    if facts.get("enemy_kind") == "boss":
        if facts.get("max_hp", 0) - facts.get("hp", 0) >= 25:
            scores["potion"] += 55
        scores["strike"] += 35
        scores["magic"] += 28
    choices = decision_options(o)
    if not choices:
        raise ValueError("Нет допустимой реакции на знак")
    # Действия без специальной оценки (например, локальные квесты вне своей
    # ситуации) получают умеренный скор любопытства, чтобы выбор не падал.
    for action in o.actions:
        scores.setdefault(action, 40 + curiosity / 5)
    if o.situation == "pastime":
        gap = facts.get("honor_gap", 0)
        if "tavern_meal" in scores:
            scores["tavern_meal"] += 5 * (facts.get("festival") == "harvest") + 4 * (gap < 0)
        if gap < 0:
            scores["tavern_drink"] += 4
        if 0 < gap <= 3:
            scores["pursue_quest"] += 7
    if o.situation in {"route", "surface_route"}:
        shift = facts.get("courage_modifier", 0) / 2
        if "explore" in scores:
            scores["explore"] += shift
        if "familiar_route" in scores:
            scores["familiar_route"] -= shift
    for action, bonus in decision_bias(o.situation, facts).items():
        if action in scores:
            scores[action] += bonus
    return {choice.action_id: scores[choice.action_id] for choice in choices}


def choose(observation: Observation, *, scores=None) -> Decision:
    if scores is None:
        scores = prior_scores(observation)
    if observation.situation == "gear_choice":
        return max(decision_options(observation), key=lambda choice: scores[choice.action_id])
    return max(decision_options(observation), key=lambda choice: (scores[choice.action_id], choice.action_id))
