from decimal import Decimal
from threading import Event
from types import SimpleNamespace
import unittest

from hero_remote.decisions import Decision
from hero_remote.providers import ProviderError
from hero_remote.routing import Budget, DecisionRouter, Rate


class Provider:
    model = "test-model"
    max_output_tokens = 100

    def __init__(self, effect=None):
        self.calls = []
        self.effect = effect

    def input_bound(self, observation, decision_id):
        return 1000

    def decide(self, observation, decision_id, timeout):
        self.calls.append(timeout)
        if self.effect:
            self.effect()
        return SimpleNamespace(model="test-model-1", input_tokens=400, output_tokens=50,
                               decision=Decision("defend", "safety"), confidence=0.01)


def fail():
    raise ProviderError("http_error")


class RoutingTest(unittest.TestCase):
    def setUp(self):
        self.time = 100.0
        self.budget = Budget("0.10")
        self.jev = Provider()
        self.backup = Provider()
        self.obs = SimpleNamespace(actor_id="hero")
        self.router = DecisionRouter(
            self.jev, self.backup, budget=self.budget,
            rates={"jev": Rate("0.042", "0"), "deepseek": Rate("0.30", "1.20")},
            monotonic=lambda: self.time, wall_time=lambda: self.time,
        )

    def test_success_settles_usage_and_low_confidence_spends_once(self):
        result = self.router.decide(self.obs, "one")
        self.assertEqual(result.provider, "jev")
        self.assertEqual(result.attempts[0].charged_usd, Decimal("0.0000168"))
        self.assertEqual(self.budget.total_usd, result.attempts[0].charged_usd)
        self.assertFalse(self.backup.calls)
        self.assertIsNone(self.router.decide(self.obs, "one").decision)
        self.assertEqual(len(self.jev.calls), 1)

    def test_technical_failure_uses_remaining_deadline_then_opens_circuit(self):
        def fail_slowly():
            self.time += 1
            fail()

        self.jev.effect = fail_slowly
        for index in range(4):
            self.assertEqual(self.router.decide(self.obs, index).provider, "deepseek")
        self.assertEqual(len(self.jev.calls), 3)
        self.assertEqual(self.backup.calls, [2, 2, 2, 3])
        self.time += 60
        self.jev.effect = None
        self.assertEqual(self.router.decide(self.obs, "probe").provider, "jev")

    def test_commission_can_use_deepseek_budget_when_jev_budget_is_exhausted(self):
        self.budget.run_limit_usd = Decimal("0")
        self.router.deepseek_budget = Budget("0.10")
        self.router.deepseek_situations = {"commission"}
        self.obs.situation = "commission"
        self.assertEqual(self.router.decide(self.obs, "commission").provider, "deepseek")
        self.assertEqual(self.budget.total_usd, Decimal("0"))
        self.assertGreater(self.router.deepseek_budget.total_usd, 0)
        self.obs.situation = "routine"
        self.assertIsNone(self.router.decide(self.obs, "routine").decision)
        self.assertEqual(len(self.backup.calls), 1)

    def test_late_success_settles_usage_but_does_not_apply(self):
        self.jev.effect = lambda: setattr(self, "time", self.time + 3)
        result = self.router.decide(self.obs, "late")
        self.assertIsNone(result.decision)
        self.assertEqual(result.reason, "deadline")
        self.assertFalse(self.backup.calls)
        self.assertEqual(self.budget.total_usd, Decimal("0.0000168"))

    def test_transport_stall_returns_by_deadline_and_retains_reservation(self):
        import time
        release = Event()
        self.router.monotonic = time.monotonic
        self.jev.effect = lambda: release.wait(5)
        try:
            result = self.router.decide(self.obs, "stall", deadline=time.monotonic() + 0.05)
            self.assertEqual(result.reason, "deadline")
            self.assertEqual(self.budget.total_usd, Decimal("0.000042"))
            self.assertFalse(self.backup.calls)
        finally:
            release.set()

    def test_two_attempts_cannot_overspend_shared_cap(self):
        self.budget.run_limit_usd = Decimal("0.0001")
        self.jev.effect = fail
        result = self.router.decide(self.obs, "affordable-primary")
        self.assertIsNone(result.decision)
        self.assertEqual(result.reason, "budget")
        self.assertFalse(self.backup.calls)
        self.assertEqual(self.budget.total_usd, Decimal("0.000042"))

    def test_unknown_rate_blocks_paid_requests(self):
        self.router.rates.clear()
        result = self.router.decide(self.obs, "no-price")
        self.assertEqual(result.reason, "unknown_rate")
        self.assertFalse(self.jev.calls or self.backup.calls)


class BudgetTest(unittest.TestCase):
    def test_each_provider_stops_at_its_own_cumulative_threshold(self):
        budget = Budget(20)
        for provider, whole_tenths, first_day in (("jev", 47, 0), ("deepseek", 95, 102)):
            for day in range(whole_tenths):
                self.assertIsNotNone(budget.offer(provider, day, Decimal(".10"), (first_day + day) * 86400))
            if provider == "jev":
                self.assertIsNotNone(budget.offer(provider, "last", Decimal(".05"), 100 * 86400))
            self.assertIsNone(budget.offer(provider, "again", Decimal(".001"), (first_day + 101) * 86400))

    def test_rolling_hour_crosses_utc_midnight(self):
        budget = Budget(10)
        self.assertIsNotNone(budget.offer("jev", "world", Decimal(".08"), 86399))
        self.assertIsNone(budget.offer("deepseek", "world", Decimal(".01"), 86400, True))
        self.assertIsNone(budget.offer("deepseek", "world", Decimal(".021"), 86400))
        self.assertIsNotNone(budget.offer("deepseek", "world", Decimal(".02"), 86400))
        self.assertIsNotNone(budget.offer("jev", "world", Decimal(".08"), 89999))

    def test_per_account_cap_rolls_over_at_utc_midnight(self):
        budget = Budget(10)
        for index in range(20):
            self.assertIsNotNone(budget.offer("jev", index, Decimal(".10"), 86399))
        self.assertIsNone(budget.offer("jev", "new", Decimal(".01"), 86399))
        self.assertIsNotNone(budget.offer("jev", "new", Decimal(".01"), 86400))
