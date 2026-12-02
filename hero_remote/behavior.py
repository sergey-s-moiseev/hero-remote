"""Фоновые решения Jev для городских смен и развилок маршрута."""
from concurrent.futures import Future
from dataclasses import dataclass
import json

from .decisions import Decision, decision_options
from .live_combat import CombatProvider
from .patterns import confirm, is_familiar


@dataclass
class BehaviorRequest:
    token: tuple
    deadline: float
    future: Future | None
    choice: Decision | None = None
    reported: bool = False
    source: str = "local"


class BehaviorChoices:
    def __init__(self, provider, world_id, patterns):
        self.provider = provider
        self.world_id = world_id
        self.patterns = patterns
        self._requests = {}

    @staticmethod
    def _pattern(observation, local):
        facts = dict(observation.facts)
        if "shift" in facts:
            facts["shift"] %= 3
        if "hp" in facts and "max_hp" in facts:
            health = 100 * facts.pop("hp") // facts.pop("max_hp")
            facts["health_band"] = (health > 30) + (health > 65)
        beliefs = [(belief.subject_tag, belief.interpretation_id, belief.established) for belief in observation.beliefs]
        signals = sorted({(memory.outcome, memory.tags[:1]) for memory in observation.memories
                          if memory.outcome in ("ambushed", "negative_sign", "positive_sign")
                          and set(observation.tags).intersection(memory.tags)})
        return json.dumps((observation.actor_id, observation.situation, observation.goal, observation.tags,
                           observation.actions, observation.outlook.priority, facts, beliefs, signals, local.action_id),
                          sort_keys=True, ensure_ascii=False, separators=(",", ":"))

    def _learn(self, pattern, episode, decision, local):
        if decision == local:
            confirm(self.patterns, pattern, episode)
        elif decision:
            self.patterns.pop(pattern, None)

    def discard(self, actor_id):
        for key in tuple(self._requests):
            if key[0] == actor_id:
                request = self._requests.pop(key)
                if request.future:
                    request.future.cancel()

    def _request(self, key, token, observation, deadline):
        previous = self._requests.get(key)
        if previous and previous.future:
            previous.future.cancel()
        future = self.provider.try_submit(self.world_id, observation, deadline)
        request = BehaviorRequest(token, deadline, future)
        self._requests[key] = request
        return request

    @staticmethod
    def _result(request, observation, now):
        future = request.future
        if future is None or now >= request.deadline or not future.done():
            return None
        try:
            result = future.result()
        except Exception:
            return None
        return result if result.decision in decision_options(observation) else None

    def prefetch_routine(self, token, observation, deadline, local):
        pattern = self._pattern(observation, local)
        if not is_familiar(self.patterns, pattern):
            self._request((observation.actor_id, observation.situation), (token, pattern), observation, deadline)

    def routine(self, token, observation, now, local):
        request = self._requests.pop((observation.actor_id, observation.situation), None)
        pattern = self._pattern(observation, local)
        if request and request.token == (token, pattern):
            result = self._result(request, observation, now)
            decision = result.decision if result else None
            self._learn(pattern, observation.facts["shift"], decision, local)
            return decision
        return None

    def select(self, token, observation, now, local, episode):
        pattern = self._pattern(observation, local)
        if is_familiar(self.patterns, pattern):
            return local, "local"
        token = (token, pattern)
        key = (observation.actor_id, observation.situation)
        request = self._requests.get(key)
        if request is None or request.token != token:
            request = self._request(key, token, observation, now + 2.5)
        if request.choice is None:
            if request.future and now < request.deadline and not request.future.done():
                return None, None
            result = self._result(request, observation, now)
            decision = result.decision if result else None
            self._learn(pattern, episode, decision, local)
            request.choice = decision or local
            request.source = result.provider if result else "local"
        source = None if request.reported else request.source
        request.reported = True
        return request.choice, source


def configured_behavior(limit, key, *, budget=None, deepseek_key=None, deepseek_budget=None):
    from .ledger import SQLiteBudget
    from .probe import RATES
    from .providers import DeepSeekProvider, JevProvider
    from .routing import DecisionRouter

    if budget is None:
        budget = SQLiteBudget(limit, run_id="campaign-behavior")
    router = DecisionRouter(JevProvider(key) if key else None, DeepSeekProvider(deepseek_key) if deepseek_key else None,
                            budget=budget, rates=RATES, deepseek_budget=deepseek_budget,
                            deepseek_situations={"commission"})
    return CombatProvider(router, workers=2)
