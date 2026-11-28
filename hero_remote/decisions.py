"""Наблюдение персонажа и воспроизводимая локальная политика стенда."""
from __future__ import annotations

import json
from collections import deque
from dataclasses import dataclass, field, fields
from random import Random
from types import MappingProxyType
from typing import Mapping

from .local_quests import SURFACE_QUESTS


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
    _seen: dict = field(default_factory=dict, repr=False)

    @classmethod
    def from_seed(cls, actor_id: str, seed: int) -> Mind:
        rng = Random(f"{seed}:{actor_id}")
        traits = Traits(*(rng.randint(0, 100) for _ in fields(Traits)))
        return cls(actor_id, traits, rng.choice(("spoon_collector", "map_collector")))

    def remember(self, event_id, outcome, tags=(), *, important=False,
                 direction=None, success=None, interpretation_id=None, trust_change=None):
        """Принимает только события, наблюдавшиеся этим персонажем."""
        if event_id in self._seen:
            return
        if interpretation_id is not None and interpretation_id not in SIGN_OPTIONS.get(outcome, {}).values():
            raise ValueError("Толкование несовместимо с наблюдаемым знаком")
        self._seen[event_id] = len(self._seen) + 1
        episode = Episode(event_id, outcome, tuple(tags), important, len(self._seen))
        self.recent.append(episode)
        if important:
            self.important.append(episode)
        if outcome == "defeat":
            self.fear = _bounded(self.fear + 15)
            self.confidence = _bounded(self.confidence - 10)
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
            last_doubt = self._seen[contradictions[-1]] if contradictions else 0
            last_support = self._seen[supports[-1]] if supports else 0
            established = previous.established
            if len(supports) >= 3 and self._seen[supports[-3]] > last_doubt:
                established = True
            if len(contradictions) >= 2 and self._seen[contradictions[-2]] > last_support:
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

    def observe(self, situation, goal, facts, actions, tags=()) -> Observation:
        actions = tuple(actions)
        if not actions or len(set(actions)) != len(actions) or any(a not in CATALOG for a in actions):
            raise ValueError("Требуется непустой набор различных допустимых действий каталога")
        context = set(tags) | {goal, situation}
        episodes = {e.event_id: e for e in (*self.recent, *self.important)}
        memories = sorted(episodes.values(), key=lambda e: (
            len(context.intersection(e.tags)), e.important, e.order
        ), reverse=True)[:5]
        beliefs = tuple(b for b in self.beliefs.values() if b.subject_tag in context)
        return Observation(self.actor_id, situation, goal, MappingProxyType(dict(facts)), actions,
                           self.traits, self.quirk, self.fear, self.confidence, self.trust,
                           MappingProxyType(self.preferences.copy()), tuple(memories), beliefs, tuple(tags))


@dataclass(frozen=True)
class Decision:
    action_id: str
    reason_code: str
    interpretation_id: str | None = None


CATALOG = {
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
    "keep_gold": "save", "pray": "faith", "persist": "continue", "reconsider": "reassess",
    "skip_prayer": "continue", "defer_quest": "decline",
    "hunt_forest": "hunt", "hunt_creek": "hunt", "hunt_quarry": "hunt",
    "tavern_drink": "unwind", "guild_chat": "socialize", "pursue_quest": "progress",
    "rest_tavern": "recover", "rest_temple": "recover", "accept_quest": "progress",
    "take_loot": "loot", "upgrade_weapon": "prepare", "upgrade_outfit": "prepare",
    "upgrade_offhand": "prepare", "upgrade_accessory": "prepare",
    "work": "duty", "take_break": "recover",
    "class_knight": "melee", "class_mage": "magic", "class_trickster": "cunning",
    "class_healer": "medicine", "defer_class": "explore",
    **dict.fromkeys(SURFACE_QUESTS, "discover"),
}

SIGN_OPTIONS = {
    "positive_sign": {"persist": "approval", "reconsider": "unclear", "pray": "approval"},
    "negative_sign": {"persist": "trial", "reconsider": "call_to_change", "pray": "unclear"},
}
SIGN_TRUST = {"approval": 1, "trial": 1, "call_to_change": -1, "unclear": 0}


def decision_options(observation: Observation) -> tuple[Decision, ...]:
    interpretations = SIGN_OPTIONS.get(observation.situation)
    return tuple(
        Decision(action, CATALOG[action], interpretations[action] if interpretations else None)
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


def choose(observation: Observation) -> Decision:
    """Фиксированная эталонная политика для офлайн-проверок контракта."""
    o = observation
    t = o.traits
    facts = o.facts
    hp = facts.get("hp", 100) / max(1, facts.get("max_hp", 100))
    context = set(o.tags) | {o.situation, o.goal}
    related = [m for m in o.memories if context.intersection(m.tags)]
    losses = sum(m.outcome == "defeat" for m in related)
    courage = t.bravery + (o.confidence - o.fear) / 3 - 5 * losses
    warning = sum(m.outcome == "negative_sign" for m in related)
    reward = t.greed + (10 if o.quirk == "spoon_collector" and "spoon" in context else 0)
    curiosity = t.curiosity + (10 if o.quirk == "map_collector" and "map" in context else 0)
    scores = {
        "attack": courage + (30 if hp > .25 else 0),
        "strike": courage + o.preferences.get("melee", 50) - 52,
        "magic": curiosity + o.preferences.get("magic", 50) - 54,
        "distract": (100 - courage) / 2,
        "defend": 20 + (o.fear - 50) / 4,
        "potion": (1 - hp) * 65, "first_aid": (1 - hp) * 105, "flee": (1 - hp) * (100 - courage),
        "open_chest": reward, "bypass": 55 + 5 * losses, "return_town": 65,
        "leave_loot": curiosity, "explore": curiosity, "familiar_route": 55 + 5 * losses,
        "sell": 35 + reward / 2, "sell_potion": 93, "sell_gear": 94, "keep_gold": 20 + reward / 3,
        "repair_gear": 88, "replace_gear": 96,
        "buy_potion": 45 + (1 - hp) * 20, "pray": o.trust / 2,
        "rest_tavern": 75 - reward / 4, "rest_temple": 52 + reward / 6,
        "accept_quest": 70, "take_loot": 105 if facts.get("upgrade") else 70 + reward / 5,
        "upgrade_weapon": 80 + t.bravery / 5, "upgrade_outfit": 90 - t.bravery / 5,
        "upgrade_offhand": 86 - t.bravery / 6, "upgrade_accessory": 84,
        "work": 65 - t.curiosity / 5,
        "form_party": 41 + t.curiosity / 4 + 7 * facts.get("candidates", 0) + (8 if facts.get("boss_contract") else 0),
        "go_solo": 51 + t.bravery / 4,
        "recruit_one": 42 + t.curiosity / 4,
        "join_party": 65 + t.curiosity / 5, "decline_party": 35 + t.stubbornness / 5,
        "skip_prayer": 20, "defer_quest": 25,
        "hunt_forest": 30 + (courage + curiosity) / 5,
        "hunt_creek": 30 + curiosity / 3,
        "hunt_quarry": 30 + courage / 3,
        "tavern_drink": 45 + (o.fear - t.greed) / 5,
        "guild_chat": 35 + t.vanity / 4 + o.trust / 8,
        "pursue_quest": 40 + t.stubbornness / 5,
        "assist_attack": 52 + t.bravery / 3 + (10 if facts.get("role") == "damage" else 0),
        "assist_guard": 52 + (1 - hp) * 40 + (15 if facts.get("role") == "tank" else 0),
        "assist_heal": 68 + (1 - hp) * 50,
        "assist_bless": 100, "assist_focus": 100,
        "barter_gear": 100, "sell_to_peer": 79, "buy_from_peer": 84,
        "accept_trade": 72 + reward / 8, "decline_trade": 45,
        "take_break": 25 + t.vanity / 5 + (20 if facts.get("shift", 0) % 3 == 2 else 0),
        "class_knight": t.bravery / 3 + o.preferences.get("melee", 50),
        "class_mage": curiosity / 3 + o.preferences.get("magic", 50),
        "class_trickster": (100 - courage) / 3 + o.preferences.get("cunning", 50),
        "class_healer": (100 - t.greed) / 3 + o.preferences.get("medicine", 50),
        "defer_class": t.stubbornness / 2,
        "persist": t.stubbornness + (30 if o.situation == "positive_sign" else -10),
        "reconsider": 50 + 10 * warning,
    }
    if o.situation == "pastime":
        for action, variation in facts["variation"].items():
            scores[action] += variation
    if o.situation == "route":
        for action, interest in facts.get("route_interest", {}).items():
            scores[action] += interest
    if o.situation in SIGN_OPTIONS and "reaction_roll" in facts:
        scores["persist"] += (o.confidence - o.fear + o.trust - 50) / 5 + facts["reaction_roll"]
        scores["reconsider"] += (1 - hp) * 18
    if o.situation == "outing":
        for action, target in facts["local_goals"].items():
            approach = (t.bravery / 8 if target["combat_detour"]
                        else t.bravery / 15 + max(0, curiosity - t.bravery - 15) / 3)
            scores[action] = (49 + curiosity / 3 + approach
                              + t.greed * target["gold"] / 100 - target["distance"] / 6
                              + (8 if target.get("new_lead") else 0)
                              + {"available": 0, "accepted": 8, "objective_complete": 25}[target["status"]])
    if o.situation == "training":
        scores["strike"] = t.bravery
        scores["magic"] = curiosity
        scores["distract"] = (t.curiosity + (100 - t.bravery)) / 2
        scores["first_aid"] = 100 - t.greed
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
        scores["join_party"] += reward - 2 * risk - 48 * (1 - hp)
    if facts.get("enemy_kind") == "boss":
        if facts.get("max_hp", 0) - facts.get("hp", 0) >= 25:
            scores["potion"] += 55
        scores["strike"] += 35
        scores["magic"] += 28
    choices = decision_options(o)
    if not choices:
        raise ValueError("Нет допустимой реакции на знак")
    return max(choices, key=lambda choice: (scores[choice.action_id], choice.action_id))
