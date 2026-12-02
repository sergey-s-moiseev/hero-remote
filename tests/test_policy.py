from dataclasses import replace
import unittest

from hero_remote.decisions import Mind, choose
from hero_remote.experiment import run_experiment
from hero_remote.policy import Context, DecisionPolicy


class DecisionPolicyTest(unittest.TestCase):
    def setUp(self):
        self.policy = DecisionPolicy("hero")
        self.mind = Mind("hero")
        self.observation = self.mind.observe("combat", "survive",
                                            {"hp": 100, "max_hp": 100}, ("attack", "defend"))
        self.context = Context("e1", "training", "enemy-1", "low", threats=("enemy",))

    def select(self, episode_id="e1", **changes):
        context = replace(self.context, episode_id=episode_id, **changes)
        return self.policy.select(self.observation, context, choose)

    def train(self):
        for episode_id in ("e1", "e2", "e3"):
            result = self.select(episode_id)
            self.assertEqual(result.source, "provider")
            self.policy.complete(result, success=True)

    def test_plan_rechecks_hp_and_threats(self):
        self.assertEqual(self.select().source, "provider")
        self.assertEqual(self.select().source, "plan")
        self.assertEqual(self.select(threats=("enemy", "unexpected")).source, "provider")
        self.observation = self.mind.observe("combat", "survive",
                                            {"hp": 20, "max_hp": 100}, ("attack", "defend"))
        self.assertEqual(self.select(threats=("enemy", "unexpected")).source, "provider")

    def test_habit_requires_distinct_provider_episodes_and_stops_after_two_failures(self):
        self.train()
        for episode_id in ("e4", "e5"):
            result = self.select(episode_id)
            self.assertEqual(result.source, "habit")
            self.policy.complete(result, success=False)
            self.policy.complete(result, success=False)
        self.assertEqual(self.select("e6").source, "provider")

    def test_sign_and_equipment_change_invalidate_reuse(self):
        self.train()
        self.assertEqual(self.select("e4", equipment_version="upgraded").source, "provider")
        self.assertEqual(self.select("e5", force_new=True).source, "provider")
        self.policy.interrupt(target_type="training")
        self.assertEqual(self.select("e6").source, "provider")

    def test_repeatable_experiment_runs_each_mode(self):
        report = run_experiment(seeds=(1,), episodes=5)
        self.assertEqual(report, run_experiment(seeds=(1,), episodes=5))
        for metrics in report["modes"].values():
            self.assertEqual(sum(metrics["outcomes"].values()), 25)
        self.assertGreater(report["modes"]["plans"]["source_counts_hero"]["plan"], 0)
        self.assertEqual(report["paid_requests"], 0)
