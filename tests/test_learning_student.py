import json
import unittest
from dataclasses import replace
from unittest.mock import patch

from hero_remote import learning_student
from hero_remote.learning_student import MAX_DELTA, StudentPolicy, TrainingSample


FEATURES = {"attack": (0.0, -1.0, 0.3), "defend": (0.0, 1.0, 0.3)}


@unittest.skipIf(learning_student.np is None, "NumPy is unavailable")
class StudentPolicyTests(unittest.TestCase):
    def student(self, actor_id="hero"):
        return StudentPolicy(actor_id, feature_version=1)

    def sample(self, tick, **kwargs):
        return replace(TrainingSample(str(tick), tick, FEATURES, "attack", None, actor_id="hero"), **kwargs)

    def test_cold_start_returns_exactly_zero(self):
        student = self.student()
        scores = {"attack": -0.0, "defend": 0.123456789}
        self.assertEqual(student.deltas(FEATURES), dict.fromkeys(scores, 0.0))

    def test_training_is_deterministic_bounded_and_reduces_loss(self):
        samples = [self.sample(i, action="defend", outcome=0.8, teacher_action="defend", confidence=0.95)
                   for i in range(12)]
        first, second = self.student(), self.student()
        result = first.train(samples)
        second.train(reversed(samples))
        self.assertLess(result.final_loss, 0.5 * result.initial_loss)
        self.assertEqual(first.to_dict(), second.to_dict())
        self.assertGreater(first.deltas(FEATURES)["defend"], first.deltas(FEATURES)["attack"])
        self.assertLessEqual(max(map(abs, first.deltas({"attack": (1e20, -1e20, 0.3)}).values())),
                             MAX_DELTA)
        loaded = StudentPolicy.from_dict("hero", json.loads(json.dumps(first.to_dict())), feature_version=1)
        self.assertEqual(loaded.deltas(FEATURES), first.deltas(FEATURES))
        self.assertEqual(self.student("mercenary").deltas(FEATURES), dict.fromkeys(FEATURES, 0.0))

    def test_version_actor_and_weight_validation(self):
        student = self.student()
        student.train([self.sample(0, outcome=1.0)])
        snapshot = student.to_dict()
        with self.assertRaises(ValueError):
            StudentPolicy.from_dict("mercenary", snapshot, feature_version=1)
        with self.assertRaises(ValueError):
            StudentPolicy.from_dict("hero", snapshot, feature_version=2)
        with self.assertRaises(ValueError):
            student.train([self.sample(0, outcome=1.0, actor_id="mercenary")])
        self.assertEqual(snapshot, student.to_dict())
        snapshot["weights"]["incoming"][0][0] = float("nan")
        with self.assertRaises(ValueError):
            StudentPolicy.from_dict("hero", snapshot, feature_version=1)

    def test_multiple_continuous_outcomes_can_overrule_teacher(self):
        student = self.student()
        teaching = self.sample(0, teacher_action="defend", confidence=1.0)
        student.train([teaching])
        self.assertGreater(student.deltas(FEATURES)["defend"], student.deltas(FEATURES)["attack"])
        experience = [self.sample(i, outcome=0.7) for i in range(1, 16)]
        experience += [self.sample(i, action="defend", outcome=-0.7) for i in range(16, 31)]
        student.train([teaching, *experience])
        self.assertGreater(student.deltas(FEATURES)["attack"], student.deltas(FEATURES)["defend"])

    def test_two_distinct_consecutive_worse_outcomes_remove_rule_signal(self):
        name = "Засученный рукав помогает выстоять."
        teaching = self.sample(0, outcome=0.0, teacher_action="defend", confidence=1.0, rule=name, scope="combat")
        failure = self.sample(1, action="defend", outcome=-0.5, applied_rule=name, scope="combat")
        good = replace(failure, episode_id="2", tick=2, outcome=0.1)
        another_failure = replace(failure, episode_id="3", tick=3)
        last_failure = replace(failure, episode_id="4", tick=4)
        student = self.student()
        student.train([teaching, failure])
        self.assertEqual(student.active_rules, (name,))
        self.assertEqual(student.matching_rule(FEATURES, "defend", scope="combat"), name)
        saved = json.loads(json.dumps(student.to_dict()))
        student = StudentPolicy.from_dict("hero", saved, feature_version=1)
        self.assertEqual(student.train([teaching, failure, good, another_failure]).faded_rules, ())
        self.assertEqual(student.train([teaching, failure, good, another_failure, last_failure]).faded_rules,
                         (name,))
        self.assertEqual(student.active_rules, ())
        self.assertIsNone(student.matching_rule(FEATURES, "defend", scope="combat"))
        outcome_only = self.student()
        outcome_only.train([replace(teaching, teacher_action=None), failure, good, another_failure, last_failure])
        self.assertEqual(outcome_only.deltas(FEATURES), student.deltas(FEATURES))
        self.assertEqual(student.train([teaching, failure, good, another_failure, last_failure]).faded_rules, ())


class StudentAvailabilityTests(unittest.TestCase):
    def test_missing_numpy_signals_fallback(self):
        with patch.object(learning_student, "np", None), self.assertRaisesRegex(RuntimeError, "NumPy"):
            StudentPolicy.from_dict("hero", None, feature_version=1)
