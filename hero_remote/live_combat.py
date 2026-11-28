"""Фоновое сравнение боевой тактики с предложениями Jev."""
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
import json
from threading import BoundedSemaphore
from uuid import uuid4

from .decisions import Observation, decision_options
from .patterns import confirm, is_familiar


class CombatProvider:
    """Общий executor. Отправка ограничена числом свободных рабочих потоков."""

    def __init__(self, router, workers=4, *, exploratory=False):
        self.router = router
        self.exploratory = exploratory
        self._slots = BoundedSemaphore(workers)
        self._executor = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="combat")

    def try_submit(self, world_id, observation, deadline):
        if not self._slots.acquire(blocking=False):
            return None
        try:
            future = self._executor.submit(self.router.decide, observation, uuid4().hex,
                                           world_id=world_id, deadline=deadline, exploratory=self.exploratory)
        except RuntimeError:
            self._slots.release()
            return None
        future.add_done_callback(lambda _: self._slots.release())
        return future

    def close(self):
        self._executor.shutdown(wait=False, cancel_futures=True)


@dataclass
class PendingObservation:
    token: tuple
    future: Future
    observation: Observation
    local_action: str


class CombatObserver:
    """Один запрос на мир. Ответ относится к исходному снимку раунда."""

    def __init__(self, provider, world_id, patterns):
        self.provider = provider
        self.world_id = world_id
        self.patterns = patterns
        self._pending = None
        self._sample = None

    def observe(self, world, observation, equipment, local_action, now):
        deadline = world.combat.deadline
        if now >= deadline or len(observation.actions) < 2:
            return
        facts = observation.facts
        health = 100 * facts["hp"] // facts["max_hp"]
        foe_health = 100 * facts["enemy_hp"] // facts["enemy_max_hp"]
        pattern = json.dumps((facts["enemy_kind"], facts["specialization"], equipment,
                              (health > 30) + (health > 65), (foe_health > 30) + (foe_health > 65),
                              facts["opponent_previous_action"], facts["elite_skill"], facts["opening"],
                              (facts["hp"] > facts["incoming_damage"] * 2) + (facts["hp"] > facts["incoming_damage"]),
                              facts["covered"], facts["combat_lessons"], observation.actions, local_action),
                             separators=(",", ":"))
        token = world.combat_token(observation.actor_id)
        self._sample = (token, pattern, local_action)
        if self._pending is not None or is_familiar(self.patterns, pattern):
            return
        future = self.provider.try_submit(self.world_id, observation, deadline)
        if future is not None:
            self._pending = PendingObservation(token, future, observation, local_action)

    def complete(self, event, hero_hp):
        sample, self._sample = self._sample, None
        if sample is None:
            return
        token, pattern, action = sample
        details = event.details
        if token[:2] != (details["encounter_id"], details["round_id"]) or action != details["choices"]["hero"]:
            return
        if not hero_hp:
            self.patterns.pop(pattern, None)
            return
        attack_hit = action in ("attack", "strike", "magic") and any(
            target != "hero" and damage for target, damage in details["damage"].items())
        guarded = action == "defend" and (
            details["elite_skill"] == "quake" or "attack" in
            (move for actor, move in details["choices"].items() if actor != "hero"))
        escaped = action == "flee" and "hero" in details["escaped"]
        healed = action == "first_aid" and details.get("first_aid")
        if not (attack_hit or guarded or escaped or healed):
            return
        confirm(self.patterns, pattern, token[0])

    def collect(self, world):
        current = self._pending
        if current is None or not current.future.done():
            return
        self._pending = None
        token = current.token
        observation = current.observation
        if current.future.cancelled():
            result, status = None, "cancelled"
        else:
            try:
                result = current.future.result()
                status = result.reason
            except Exception:
                result, status = None, "provider_error"
        decision = result.decision if result else None
        if decision and decision not in decision_options(observation):
            decision, status = None, "invalid_observation"
        world.record("combat_observation", observation.actor_id, provider=result.provider if result else None,
                     status=status, encounter=token[0], round=token[1], revision=token[2],
                     enemy=observation.facts["enemy_kind"], hp=observation.facts["hp"],
                     enemy_hp=observation.facts["enemy_hp"], options=observation.actions,
                     local_action=current.local_action, suggested_action=decision.action_id if decision else None,
                     attempts=[{"provider": attempt.provider, "model": attempt.model,
                                "status": attempt.status, "ms": attempt.elapsed_ms,
                                "charged_usd": str(attempt.charged_usd)} for attempt in result.attempts] if result else [])


def configured_provider(limit, *, ledger_path=None, budget=None):
    """Композиция платного маршрута, только по заданному оператором лимиту."""
    from .credentials import load_credential
    from .ledger import SQLiteBudget
    from .probe import PROVIDERS, RATES
    from .routing import DecisionRouter

    if budget is None:
        budget = SQLiteBudget(limit, ledger_path, run_id="live-combat")
    key = load_credential("jev")
    if key:
        router = DecisionRouter(PROVIDERS["jev"](key), None, budget=budget, rates=RATES)
        return CombatProvider(router, exploratory=True)
