"""Продолжение тактики и накопление личного опыта."""
from collections import OrderedDict
from dataclasses import dataclass
from random import Random

from .decisions import Decision, Observation, decision_options


MODES = ("fresh", "plans", "habits")
# Единственная точка правды для версии правил принятия решений
# (не путать с store.RULES_VERSION — версией формата сейвов).
POLICY_RULES_VERSION = "2026-11-27.5"
REPEATABLE = frozenset(("attack", "explore", "familiar_route", "sell", "return_town"))
MILESTONES = frozenset(("class_choice", "positive_sign", "negative_sign", "first_boss"))


@dataclass(frozen=True)
class Context:
    episode_id: str
    target_type: str
    target_id: str
    risk: str
    threats: tuple[str, ...] = ()
    rules_version: str = POLICY_RULES_VERSION
    equipment_version: str = "starter"
    safe: bool = False
    force_new: bool = False


@dataclass(frozen=True)
class HabitKey:
    situation: str
    target_type: str
    risk: str
    hp_band: int
    has_exit: bool
    has_potion: bool
    goal: str
    rules_version: str
    equipment_version: str

    @classmethod
    def from_observation(cls, observation, context):
        facts = observation.facts
        hp = facts.get("hp", 100)
        max_hp = facts.get("max_hp", 100)
        hp_band = int(hp * 100 > 25 * max_hp) + int(hp * 100 > 60 * max_hp)
        return cls(observation.situation, context.target_type, context.risk, hp_band,
                   bool(facts.get("exit_available")), bool(facts.get("potions")),
                   observation.goal, context.rules_version, context.equipment_version)


@dataclass(frozen=True)
class Selection:
    decision: Decision
    source: str
    key: HabitKey
    context: Context


@dataclass
class Habit:
    decision: Decision
    threats: tuple[str, ...]
    confirmations: set[str]
    failures: int = 0


class DecisionPolicy:
    def __init__(self, actor_id, *, mode="habits", seed=0):
        if mode not in MODES:
            raise ValueError("Неизвестный режим принятия решений")
        self.actor_id = actor_id
        self.mode = mode
        self._rng = Random(f"{seed}:{actor_id}:policy")
        self._plan: Selection | None = None
        self._habits: OrderedDict[HabitKey, Habit] = OrderedDict()
        self._reconsidered: set[str] = set()
        self._completed: set[tuple[str, HabitKey]] = set()

    def select(self, observation: Observation, context: Context, provider) -> Selection | None:
        if observation.actor_id != self.actor_id:
            raise ValueError("Политика принадлежит другому персонажу")
        allowed = decision_options(observation)
        key = HabitKey.from_observation(observation, context)
        force_new = context.force_new or observation.situation in MILESTONES
        plan = self._plan
        self._plan = None
        if (self.mode != "fresh" and not force_new and plan and plan.key == key
                and plan.context == context and plan.decision in allowed):
            selected = Selection(plan.decision, "plan", key, context)
            self._plan = selected
            return selected
        habit = self._habits.get(key)
        if (self.mode == "habits" and not force_new and habit and len(habit.confirmations) >= 3
                and habit.threats == context.threats and habit.decision in allowed):
            reconsider = False
            if context.safe and context.episode_id not in self._reconsidered:
                self._reconsidered.add(context.episode_id)
                traits = observation.traits
                probability = max(.02, min(.08, .02 + .0006 * traits.curiosity
                                           - .0002 * traits.stubbornness))
                reconsider = self._rng.random() < probability
            if not reconsider:
                self._habits.move_to_end(key)
                return self._start(habit.decision, "habit", key, context)
        decision = provider(observation)
        if decision is None:
            return None
        if decision not in allowed:
            raise ValueError("Решение не входит в каталог предложения")
        return self._start(decision, "provider", key, context)

    def _start(self, decision, source, key, context):
        selection = Selection(decision, source, key, context)
        if self.mode != "fresh" and decision.action_id in REPEATABLE:
            self._plan = selection
        return selection

    def interrupt(self, *, target_type=None):
        """Сбрасывает план. Связанный знак сбрасывает привычки указанной цели."""
        self._plan = None
        if target_type is not None:
            for key in list(self._habits):
                if key.target_type == target_type:
                    del self._habits[key]

    def reset_provider(self):
        self.interrupt()
        self._habits.clear()

    def complete(self, selection: Selection, *, success: bool):
        """Принимает результат исходной цели один раз для эпизода и ситуации."""
        receipt = (selection.context.episode_id, selection.key)
        if self.mode != "habits" or receipt in self._completed or selection.source == "plan":
            return
        self._completed.add(receipt)
        if selection.decision.action_id not in REPEATABLE or selection.context.force_new:
            return
        habit = self._habits.get(selection.key)
        if habit and (habit.decision != selection.decision or habit.threats != selection.context.threats):
            if selection.source == "provider" and success:
                habit = None
            else:
                return
        if habit is None:
            if selection.source != "provider" or not success:
                return
            habit = self._habits[selection.key] = Habit(selection.decision, selection.context.threats, set())
        if success:
            habit.failures = 0
            if selection.source == "provider" and len(habit.confirmations) < 3:
                habit.confirmations.add(selection.context.episode_id)
        else:
            habit.failures += 1
            if habit.failures >= 2:
                del self._habits[selection.key]
                return
        self._habits.move_to_end(selection.key)
        if len(self._habits) > 10:
            self._habits.popitem(last=False)
