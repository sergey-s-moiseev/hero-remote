"""Маршрут платного выбора и резервирование стоимости до отправки запроса."""
from collections import OrderedDict
from collections.abc import Iterable
from dataclasses import dataclass, replace
from decimal import Decimal
from queue import Empty, Queue
from threading import BoundedSemaphore, Lock, Thread
import time

from .decisions import Decision
from .policy import POLICY_RULES_VERSION
from .providers import PROMPT_VERSION, ProviderError


def _money(value):
    result = Decimal(str(value))
    if not result.is_finite() or result < 0:
        raise ValueError("Требуется конечная неотрицательная сумма")
    return result


@dataclass(frozen=True)
class Rate:
    input_per_million: Decimal
    output_per_million: Decimal

    def __post_init__(self):
        for key in ("input_per_million", "output_per_million"):
            object.__setattr__(self, key, _money(getattr(self, key)))

    def cost(self, inputs, outputs):
        if any(type(n) is not int or n < 0 for n in (inputs, outputs)):
            raise ValueError("Некорректный счётчик токенов")
        return (self.input_per_million * inputs + self.output_per_million * outputs) / 1_000_000


@dataclass(frozen=True)
class Charge:
    provider: str
    world_id: str
    amount: Decimal
    at: float
    role: str = "decision"


PROVIDER_TOTAL_LIMITS = {"jev": Decimal("5"), "deepseek": Decimal("10")}
PROVIDER_STOP_FRACTION = Decimal("0.95")


def allowed(entries: Iterable[Charge], provider, world_id, amount, now, exploratory,
            run_spent, run_limit_usd, role="decision", *, provider_spent=None, daily_provider_limit=None):
    daily_provider_limits = {"jev": Decimal(2), "deepseek": Decimal(3)}
    if (provider not in PROVIDER_TOTAL_LIMITS or role not in ("decision", "narrative")
            or amount + run_spent > run_limit_usd):
        return False
    decision = narrative = daily = account = total = Decimal(0)
    for entry in entries:
        if provider_spent is None and entry.provider == provider:
            total += entry.amount
        if entry.world_id == world_id and entry.at > now - 3600:
            if entry.role == "decision":
                decision += entry.amount
            else:
                narrative += entry.amount
        if entry.at // 86400 == now // 86400:
            daily += entry.amount
            if entry.provider == provider:
                account += entry.amount
    if (exploratory or role == "narrative") and decision >= Decimal("0.08"):
        return False
    within_hour = (narrative + amount <= Decimal("0.02") if role == "narrative"
                   else decision + amount <= Decimal("0.10"))
    if daily_provider_limit is not None:
        return within_hour and account + amount <= daily_provider_limit
    total = total if provider_spent is None else provider_spent
    stop_at = PROVIDER_TOTAL_LIMITS[provider] * PROVIDER_STOP_FRACTION
    return (within_hour and daily + amount <= 5 and account + amount <= daily_provider_limits[provider]
            and total < stop_at and total + amount <= stop_at)


class Budget:
    def __init__(self, run_limit_usd):
        self.run_limit_usd = _money(run_limit_usd)
        self._entries = []
        self._lock = Lock()

    @property
    def total_usd(self):
        with self._lock:
            return sum((entry.amount for entry in self._entries), Decimal(0))

    def offer(self, provider, world_id, amount, now, exploratory=False, *, role="decision"):
        amount = _money(amount)
        with self._lock:
            run_spent = sum((entry.amount for entry in self._entries), Decimal(0))
            if not allowed(self._entries, provider, world_id, amount, now, exploratory,
                           run_spent, self.run_limit_usd, role):
                return None
            reservation = len(self._entries)
            self._entries.append(Charge(provider, world_id, amount, now, role))
            return reservation

    def settle(self, reservation, actual_usd, *, input_tokens=None, output_tokens=None):
        with self._lock:
            self._entries[reservation] = replace(self._entries[reservation], amount=_money(actual_usd))


@dataclass(frozen=True)
class Attempt:
    provider: str
    model: str
    status: str
    input_tokens: int | None
    output_tokens: int | None
    reserved_usd: Decimal
    charged_usd: Decimal
    elapsed_ms: float
    requested_model: str
    returned_model: str | None
    prompt_version: str
    rules_version: str
    deadline_ms: float
    usage_confirmed: bool
    confidence: float | None


@dataclass(frozen=True)
class RouteResult:
    decision: Decision | None
    provider: str | None
    attempts: tuple[Attempt, ...]
    reason: str


class DecisionRouter:
    SEEN_LIMIT = 4096  # максимум запомненных (world_id, decision_id) для дедупликации

    def __init__(self, jev, deepseek, *, budget, rates, monotonic=time.monotonic, wall_time=time.time,
                 deepseek_budget=None, deepseek_situations=None):
        self.providers = {"jev": jev, "deepseek": deepseek}
        self.budget = budget
        self.deepseek_budget = deepseek_budget if deepseek_budget is not None else budget
        self.deepseek_situations = deepseek_situations
        self.rates = dict(rates)
        self.monotonic = monotonic
        self.wall_time = wall_time
        self._lock = Lock()
        self._slots = BoundedSemaphore(4)
        # FIFO-окно дедупликации (world_id, decision_id): сверх лимита старые
        # записи вытесняются, и повтор такого id перестаёт считаться дублем.
        self._seen = OrderedDict()
        self._pending = set()
        self._jev_failures = 0
        self._open_until = 0.0
        self._probing = False

    def decide(self, observation, decision_id, *, world_id="bench", deadline=None, exploratory=False):
        start = self.monotonic()
        deadline = start + 3 if deadline is None else min(deadline, start + 3)
        key = (world_id, decision_id)
        actor = (world_id, observation.actor_id)
        with self._lock:
            if key in self._seen or actor in self._pending:
                return RouteResult(None, None, (), "duplicate_or_pending")
            self._seen[key] = None
            if len(self._seen) > self.SEEN_LIMIT:
                self._seen.popitem(last=False)
            self._pending.add(actor)
            probe = bool(self._open_until and start >= self._open_until and not self._probing)
            if probe:
                self._probing = True
            names = ("deepseek",) if self._open_until and not probe else ("jev", "deepseek")
        try:
            return self._route(observation, decision_id, world_id, deadline, exploratory, names)
        finally:
            with self._lock:
                self._pending.remove(actor)
                if probe:
                    self._probing = False

    def _call(self, adapter, obs, decision_id, deadline):
        # Socket timeouts alone do not bound DNS, or a response arriving in small chunks.
        response = Queue(maxsize=1)

        def worker():
            try:
                remaining = deadline - self.monotonic()
                if remaining <= 0:
                    response.put((None, None))
                else:
                    response.put((adapter.decide(obs, decision_id, remaining), None))
            except Exception as error:
                response.put((None, error))
            finally:
                self._slots.release()

        thread = Thread(target=worker, daemon=True)
        try:
            thread.start()
        except RuntimeError:
            self._slots.release()
            raise
        try:
            return response.get(timeout=max(0, deadline - self.monotonic()))
        except Empty:
            return None, None

    def _route(self, obs, decision_id, world_id, deadline, exploratory, names):
        attempts = []
        reason = "unavailable"
        for name in names:
            adapter = self.providers[name]
            if adapter is None:
                continue
            if (name == "deepseek" and self.deepseek_situations is not None
                    and obs.situation not in self.deepseek_situations):
                continue
            if name not in self.rates:
                reason = "unknown_rate"
                break
            start = self.monotonic()
            if start >= deadline:
                reason = "deadline"
                break
            rate = self.rates[name]
            bound = adapter.input_bound(obs, decision_id)
            reserve = rate.cost(bound, adapter.max_output_tokens)
            if not self._slots.acquire(blocking=False):
                reason = "busy"
                break
            try:
                budget = self.deepseek_budget if name == "deepseek" else self.budget
                reservation = budget.offer(name, world_id, reserve, self.wall_time(), exploratory)
            except Exception:
                self._slots.release()
                raise
            if reservation is None:
                self._slots.release()
                reason = "budget"
                continue
            result, error = self._call(adapter, obs, decision_id, deadline)
            if error and not isinstance(error, ProviderError):
                raise error
            end = self.monotonic()
            usage = error if error is not None else result
            inputs = getattr(usage, "input_tokens", None)
            outputs = getattr(usage, "output_tokens", None)
            charged = reserve
            if inputs is not None and (outputs is not None or rate.output_per_million == 0):
                charged = rate.cost(inputs, outputs or 0)
                budget.settle(reservation, charged, input_tokens=inputs, output_tokens=outputs)
            if end >= deadline or (result is None and error is None):
                reason = "deadline"
            elif error:
                reason = error.code
            else:
                reason = "ok"
            returned_model = getattr(result, "model", None)
            attempts.append(Attempt(
                provider=name, model=returned_model or adapter.model, status=reason,
                input_tokens=inputs, output_tokens=outputs, reserved_usd=reserve,
                charged_usd=charged, elapsed_ms=(end - start) * 1000,
                requested_model=adapter.model, returned_model=returned_model,
                prompt_version=PROMPT_VERSION, rules_version=POLICY_RULES_VERSION,
                deadline_ms=(deadline - start) * 1000,
                usage_confirmed=inputs is not None and (outputs is not None or rate.output_per_million == 0),
                confidence=getattr(result, "confidence", None),
            ))
            if name == "jev":
                with self._lock:
                    if reason == "ok":
                        self._jev_failures = 0
                        self._open_until = 0
                    else:
                        self._jev_failures += 1
                        if self._jev_failures >= 3:
                            self._open_until = end + 60
            if reason == "ok":
                return RouteResult(result.decision, name, tuple(attempts), reason)
            if reason == "deadline":
                break
        return RouteResult(None, None, tuple(attempts), reason)
