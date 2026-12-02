import json
import unittest

from hero_remote.scenarios import run_suite


class ScenarioSuiteTest(unittest.TestCase):
    def test_all_control_cases_pass_across_replays(self):
        expected_ids = {
            "ordinary_combat", "low_hp", "chest", "full_backpack", "repeat_defeat",
            "unfamiliar_route", "blocked_path", "trade", "positive_sign",
            "negative_sign", "class_choice", "repeat_boss",
        }
        for seed in (1, 7, 42):
            with self.subTest(seed=seed):
                results = run_suite(seed)
                self.assertEqual(len(expected_ids), len(results))
                self.assertEqual(expected_ids, {row["id"] for row in results})
                self.assertEqual([], [row for row in results if not row["passed"]])
                self.assertEqual(json.dumps(results), json.dumps(run_suite(seed)))
