from concurrent.futures import Future
from decimal import Decimal
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest

from hero_remote.campaign import Campaign
from hero_remote.decisions import Decision, Mind, choose
from hero_remote.behavior import BehaviorChoices
from hero_remote.ledger import SQLiteBudget
from hero_remote.routing import RouteResult
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import TICK_SECONDS


class ControlledProvider:
    def __init__(self):
        self.calls = []

    def try_submit(self, world_id, observation, deadline):
        future = Future()
        future.set_running_or_notify_cancel()
        self.calls.append((observation, deadline, future))
        return future


class LiveCombatTest(unittest.TestCase):
    def setUp(self):
        self.provider = ControlledProvider()
        self.campaign = Campaign(42)
        self.campaign.attach_combat_provider(self.provider, "test-world")
        self.campaign.location = "field"
        self.campaign.advance(0.25)
        self.world = self.campaign.world

    def test_local_round_finishes_before_background_choice(self):
        for tick in range(2, 8):
            self.campaign.advance(tick * .25)
        self.assertEqual(len(self.provider.calls), 1)
        self.assertEqual(self.world.hero.hp, 100)
        self.assertEqual(self.world.combat.round_id, 2)
        self.provider.calls[0][2].set_result(RouteResult(Decision("defend", "safety"), "jev", (), "ok"))
        self.campaign.advance(2)
        observed = next(event.details for event in self.world.events if event.kind == "combat_observation")
        self.assertIn(observed["local_action"], ("attack", "strike", "magic"))
        self.assertEqual(observed["suggested_action"], "defend")
        self.assertEqual(observed["round"], 1)

    def test_training_offers_no_escape_and_only_the_hero_chooses(self):
        self.campaign._combat_choices(0.5)
        [(observation, _, _)] = self.provider.calls
        self.assertEqual(observation.actor_id, "hero")
        self.assertNotIn("flee", observation.actions)
        self.assertFalse(observation.facts["exit_available"])
        self.assertNotIn(self.world.combat.enemy_id, self.campaign.minds)
        self.assertNotIn(self.world.combat.enemy_id, self.campaign.policies)

    def test_loading_an_old_training_round_discards_the_dummy_personality(self):
        enemy = self.world.combat.enemy_id
        state = dump_campaign(self.campaign)
        state["minds"][enemy] = {**state["minds"]["hero"], "actor_id": enemy}
        state["combat_selections"][enemy] = []
        state["world"]["actors"][enemy]["damage"] = 5

        restored = load_campaign(state)

        self.assertNotIn(enemy, restored.minds)
        self.assertNotIn(enemy, restored.policies)
        self.assertNotIn(enemy, restored.combat_selections)
        self.assertEqual(restored.snapshot()["combat"]["attack"], 0)

    def test_pause_preserves_the_original_revision_for_comparison(self):
        self.campaign.advance(0.5)
        self.world.set_paused(True, .6)
        self.world.set_paused(False, 1.5)
        old_calls = list(self.provider.calls)
        for _, _, future in old_calls:
            future.set_result(RouteResult(Decision("attack", "fight"), "jev", (), "ok"))
        self.campaign.advance(1.75)
        self.assertEqual(len(self.provider.calls), 2)
        self.assertIn(self.world.combat.choices["hero"], ("attack", "strike", "magic"))
        self.assertEqual(self.provider.calls[-1][1], 4.5)
        for tick in range(8, 19):
            self.campaign.advance(tick * .25)
        resolved = [e for e in self.world.events if e.kind == "round_resolved"]
        self.assertTrue(resolved)
        self.assertEqual(resolved[0].details["choices"]["training-1"], "idle")
        observation = next(event.details for event in self.world.events if event.kind == "combat_observation")
        self.assertLess(observation["revision"], self.world.combat.revision)

    def test_sign_discards_pending_choices_without_extending_round_deadline(self):
        self.campaign.advance(.5)
        old_calls = list(self.provider.calls)
        self.assertIsNotNone(self.campaign.intervene("positive", "help", .75))
        for _, _, future in old_calls:
            future.set_result(RouteResult(Decision("attack", "fight"), "jev", (), "ok"))
        self.campaign.advance(.75)
        self.assertIn(self.world.combat.choices["hero"], ("attack", "strike", "magic"))
        self.assertEqual(len(self.provider.calls), 2)
        self.assertEqual({deadline for _, deadline, _ in self.provider.calls}, {3.25})

    def test_familiar_round_stays_local_across_reload_until_risk_changes(self):
        self.campaign._combat_choices(.5)
        observer = self.campaign._combat_observer
        original, _, future = self.provider.calls[0]
        _, key, action = observer._sample
        future.set_result(RouteResult(Decision("defend", "safety"), "jev", (), "ok"))
        for tick in range(2, 8):
            self.campaign.advance(tick * TICK_SECONDS)
        self.assertEqual(self.campaign.combat_patterns[key], (1, 1))
        self.campaign.combat_patterns[key] = (3, 3)
        restored = load_campaign(dump_campaign(self.campaign))
        provider = ControlledProvider()
        restored.attach_combat_provider(provider, "test-world")
        restored.world.combat = None
        restored.world.set_paused(False, 3)
        restored._start_combat("training", 3)
        restored._combat_choices(3)
        self.assertEqual(restored.world.combat.choices["hero"], action)
        self.assertFalse(provider.calls)
        restored.world.combat.choices.clear()
        restored.world.hero.hp = 65
        restored._combat_choices(3.25)
        self.assertEqual(len(provider.calls), 1)
        self.assertLess(provider.calls[0][0].facts["hp"], original.facts["hp"])

    def test_total_cap_survives_another_budget_instance(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "budget.sqlite3"
            one = SQLiteBudget("0.01", path, run_id="live-combat")
            one.offer("jev", "world", Decimal("0.009"), 0.0)
            two = SQLiteBudget("0.01", path, run_id="live-combat")
            self.assertIsNone(two.offer("jev", "world", Decimal("0.002"), 90000))

    def test_familiar_peaceful_choice_skips_jev_until_observations_change(self):
        provider = ControlledProvider()
        history = {}
        behavior = BehaviorChoices(provider, "test-world", history)
        mind = Mind("hero")
        observation = mind.observe("routine", "manage_duties", {"visitor_present": False},
                                   ("work", "take_break"))
        local = choose(observation)
        for episode in (1, 2, 3):
            self.assertEqual(behavior.select((episode,), observation, 10 * episode, local, episode), (None, None))
            provider.calls[-1][2].set_result(RouteResult(local, "jev", (), "ok"))
            self.assertEqual(behavior.select((episode,), observation, 10 * episode + .25, local, episode), (local, "jev"))

        reopened = BehaviorChoices(provider, "test-world", history.copy())
        self.assertEqual(reopened.select((4,), observation, 40, local, 4), (local, "local"))
        self.assertEqual(len(provider.calls), 3)
        new = mind.observe("routine", "manage_duties", {"visitor_present": True}, observation.actions)
        self.assertEqual(reopened.select((5,), new, 41, choose(new), 5), (None, None))
        self.assertEqual(len(provider.calls), 4)
