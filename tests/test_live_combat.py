from concurrent.futures import Future
from decimal import Decimal
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest

from hero_remote.campaign import Campaign
from hero_remote.decisions import Decision
from hero_remote.ledger import SQLiteBudget
from hero_remote.routing import RouteResult


class ControlledProvider:
    def __init__(self):
        self.calls = []

    def try_submit(self, world_id, observation, deadline):
        future = Future()
        future.set_running_or_notify_cancel()
        self.calls.append((observation.actor_id, deadline, future))
        return future


class LiveCombatTest(unittest.TestCase):
    def setUp(self):
        self.provider = ControlledProvider()
        self.campaign = Campaign(42)
        self.campaign.attach_combat_provider(self.provider, "test-world")
        self.campaign.location = "field"
        self.campaign.advance(0.25)
        self.world = self.campaign.world

    def test_round_waits_for_valid_background_choices(self):
        for tick in range(2, 8):
            self.campaign.advance(tick * .25)
        self.assertEqual(len(self.provider.calls), 2)
        self.assertEqual(self.world.hero.hp, 100)
        for _, _, future in self.provider.calls:
            future.set_result(RouteResult(Decision("attack", "fight"), "jev", (), "ok"))
        self.campaign.advance(2)
        self.assertEqual(self.world.hero.hp, 96)
        self.assertEqual(self.world.combat.round_id, 2)

    def test_pause_discards_old_results_and_never_reuses_them(self):
        self.campaign.advance(0.5)
        self.world.set_paused(True, .6)
        self.world.set_paused(False, 1.5)
        old_calls = list(self.provider.calls)
        for _, _, future in old_calls:
            future.set_result(RouteResult(Decision("attack", "fight"), "jev", (), "ok"))
        self.campaign.advance(1.75)
        self.assertEqual(len(self.provider.calls), 4)
        self.assertEqual(self.world.combat.choices, {})
        self.assertTrue(all(deadline == 4.5 for _, deadline, _ in self.provider.calls[2:]))
        for tick in range(8, 19):
            self.campaign.advance(tick * .25)
        resolved = [e for e in self.world.events if e.kind == "round_resolved"]
        self.assertEqual(len(resolved), 1)
        self.assertEqual(set(resolved[0].details["choices"].values()), {"defend"})

    def test_sign_discards_pending_choices_without_extending_round_deadline(self):
        self.campaign.advance(.5)
        old_calls = list(self.provider.calls)
        self.assertIsNotNone(self.campaign.intervene("positive", "help", .75))
        for _, _, future in old_calls:
            future.set_result(RouteResult(Decision("attack", "fight"), "jev", (), "ok"))
        self.campaign.advance(.75)
        self.assertEqual(self.world.combat.choices, {})
        self.assertEqual(len(self.provider.calls), 4)
        self.assertEqual({deadline for _, deadline, _ in self.provider.calls}, {3.25})

    def test_total_cap_survives_another_budget_instance(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "budget.sqlite3"
            one = SQLiteBudget("0.01", path, run_id="live-combat")
            one.offer("jev", "world", Decimal("0.009"), 0.0)
            two = SQLiteBudget("0.01", path, run_id="live-combat")
            self.assertIsNone(two.offer("jev", "world", Decimal("0.002"), 90000))
