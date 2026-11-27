"""Фоновые решения Jev для городских смен и развилок маршрута."""
from concurrent.futures import Future
from dataclasses import dataclass

from .decisions import Decision, decision_options
from .live_combat import CombatProvider


@dataclass
class BehaviorRequest:
    token: tuple
    deadline: float
    future: Future | None
    choice: Decision | None = None
    reported: bool = False
    live: bool = False


class BehaviorChoices:
    def __init__(self, provider, world_id):
        self.provider = provider
        self.world_id = world_id
        self._requests = {}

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
            result = future.result().decision
        except Exception:
            return None
        return result if result in decision_options(observation) else None

    def prefetch_routine(self, token, observation, deadline):
        self._request((observation.actor_id, observation.situation), token, observation, deadline)

    def routine(self, token, observation, now):
        request = self._requests.pop((observation.actor_id, observation.situation), None)
        if request and request.token == token:
            return self._result(request, observation, now)
        return None

    def select(self, token, observation, now, fallback):
        key = (observation.actor_id, observation.situation)
        request = self._requests.get(key)
        if request is None or request.token != token:
            request = self._request(key, token, observation, now + 2.5)
        if request.choice is None:
            if request.future and now < request.deadline and not request.future.done():
                return None, None
            result = self._result(request, observation, now)
            request.choice = result if result else fallback()
            request.live = result is not None
        source = None if request.reported else ("jev" if request.live else "local")
        request.reported = True
        return request.choice, source


def configured_behavior(limit, key):
    from .ledger import SQLiteBudget
    from .probe import RATES
    from .providers import JevProvider
    from .routing import DecisionRouter

    budget = SQLiteBudget(limit, run_id="campaign-behavior")
    router = DecisionRouter(JevProvider(key), None, budget=budget, rates=RATES)
    return CombatProvider(router, workers=2)
