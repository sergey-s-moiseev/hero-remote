"""Необязательные фоновые решения для уже открытого боевого раунда."""
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from threading import BoundedSemaphore
from uuid import uuid4

from .decisions import decision_options


class CombatProvider:
    """Общий executor. Отправка ограничена числом свободных рабочих потоков."""

    def __init__(self, router, workers=4):
        self.router = router
        self._slots = BoundedSemaphore(workers)
        self._executor = ThreadPoolExecutor(max_workers=workers, thread_name_prefix="combat")

    def try_submit(self, world_id, observation, deadline):
        if not self._slots.acquire(blocking=False):
            return None
        try:
            future = self._executor.submit(self.router.decide, observation, uuid4().hex,
                                           world_id=world_id, deadline=deadline)
        except RuntimeError:
            self._slots.release()
            return None
        future.add_done_callback(lambda _: self._slots.release())
        return future

    def close(self):
        self._executor.shutdown(wait=False, cancel_futures=True)


@dataclass
class PendingChoice:
    token: tuple
    future: Future
    reported: bool = False


class CombatChoices:
    """Один незавершённый запрос на участника, результаты привязаны к снимку."""

    def __init__(self, provider, world_id):
        self.provider = provider
        self.world_id = world_id
        self._pending = {}

    def decide(self, world, observation, now):
        participant = observation.actor_id
        token = world.combat_token(participant)
        deadline = world.combat.deadline
        if now >= deadline:
            return None
        current = self._pending.get(participant)
        if current and current.token != token:
            if not current.future.done() and not current.future.cancel():
                return None
            current = None
        if current is None:
            future = self.provider.try_submit(self.world_id, observation, deadline)
            if future is not None:
                self._pending[participant] = PendingChoice(token, future)
            return None
        if not current.future.done():
            return None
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
        if not current.reported:
            current.reported = True
            world.record("provider_decision", participant, provider=result.provider if result else None,
                         status=status, encounter=token[0], round=token[1],
                         attempts=[{"provider": attempt.provider, "model": attempt.model,
                                    "status": attempt.status, "input_tokens": attempt.input_tokens,
                                    "output_tokens": attempt.output_tokens, "ms": attempt.elapsed_ms,
                                    "reserved_usd": str(attempt.reserved_usd),
                                    "charged_usd": str(attempt.charged_usd),
                                    "usage_confirmed": attempt.usage_confirmed}
                                   for attempt in result.attempts] if result else [])
        return decision

    def prune(self, hero_id, enemy_id=None):
        for participant in list(self._pending):
            if participant not in (hero_id, enemy_id) and self._pending[participant].future.done():
                del self._pending[participant]


def configured_provider(limit, *, ledger_path=None):
    """Композиция платного маршрута, только по заданному оператором лимиту."""
    from .credentials import load_credentials
    from .ledger import SQLiteBudget
    from .probe import PROVIDERS, RATES
    from .routing import DecisionRouter

    budget = SQLiteBudget(limit, ledger_path, run_id="live-combat")
    credentials = load_credentials()
    if not credentials:
        raise ValueError("Для боевых решений требуется ключ Jev или DeepSeek")
    adapters = {name: PROVIDERS[name](key) for name, key in credentials.items()}
    return CombatProvider(DecisionRouter(adapters.get("jev"), adapters.get("deepseek"),
                                         budget=budget, rates=RATES))
