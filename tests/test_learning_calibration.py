import unittest

from hero_remote.learning import FEATURE_NAMES, FEATURE_VERSION, PRIOR_VERSION
from hero_remote.learning_calibration import calibrate, np


@unittest.skipIf(np is None, "NumPy is unavailable")
class LearningCalibrationTests(unittest.TestCase):
    def test_legacy_fit_uses_decision_and_round_outcomes(self):
        events = []

        def add(kind, tick, **details):
            events.append({"kind": kind, "tick": tick, "actor_id": "hero", "details": details})

        for episode in range(10):
            action = "strike" if episode % 2 == 0 else "attack"
            alternatives = ["attack", "defend"] + (["strike"] if action == "strike" else [])
            for round_id in (1, 2):
                tick = episode * 10 + round_id * 2
                add("decision", tick, situation="combat", action=action)
                add("round_resolved", tick + 1, choices={"hero": action}, encounter_id=episode,
                    round_id=round_id, damage={"hero": episode, "enemy": 20}, escaped=[])
                add("combat_observation", tick + 1, encounter=episode, round=round_id, hp=70, enemy_hp=30,
                    local_action="defend", suggested_action="defend", options=alternatives)
        add("decision", 100, situation="loot", action="take_loot")
        result = calibrate({"events": events})
        self.assertEqual((result["train_decisions"], result["holdout_decisions"]), (16, 4))
        self.assertEqual(result["imitation"]["holdout_correct"], 4)
        self.assertEqual(result["uncalibrated_decisions"], 1)
        self.assertTrue(all(menu["degenerate"] for menu in result["coverage"]))
        self.assertTrue(all("defend" in menu["untested"] for menu in result["coverage"]))

    def test_corpus_fit_filters_situation_and_schema(self):
        vectors = {"attack": [1.0] * len(FEATURE_NAMES), "defend": [-1.0] * len(FEATURE_NAMES)}
        current = [
            {"episode_id": str(i), "tick": i, "situation": "combat", "action": "attack",
             "prior_action": "attack", "outcome": {"hp": -i, "seconds": 2.0}, "features": vectors,
             "feature_version": FEATURE_VERSION, "prior_version": PRIOR_VERSION}
            for i in range(10)
        ]
        rows = [*current, {**current[0], "feature_version": FEATURE_VERSION + 1},
                {**current[0], "situation": "training"}]
        result = calibrate({"state": {"learning": {"party_klim": {"rows": rows}}}}, "party_klim", "combat")
        self.assertEqual(result["feature_version"], FEATURE_VERSION)
        self.assertEqual(result["usable_decisions"], 10)
        self.assertEqual(result["selected_situation"], "combat")
        self.assertEqual(result["holdout_decisions"], 2)
        self.assertEqual(len(result["outcome"]["coefficients"]), len(FEATURE_NAMES))
