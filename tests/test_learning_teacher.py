import unittest
from dataclasses import replace
from unittest.mock import Mock

from hero_remote.learning_teacher import (
    DIGEST_LIMIT, JEV_REQUEST_INPUT_LIMIT, LESSON_INTERVAL_SECONDS, JevTeacher,
    ScriptedTeacher, TeacherEpisode, lesson_digest, lesson_due,
)
from hero_remote.providers import JevProvider, ProviderError
from hero_remote.routing import Budget, Rate


RATE = Rate("0.042", "0")


def combat(episode_id, **kwargs):
    return replace(TeacherEpisode(episode_id, "combat", ("attack", "defend"), "attack",
                                  "attack", {"hp_ratio": .55}, {"reward": .1},
                                  facts={"incoming_damage": 21}, goal="survive"), **kwargs)


def choice(action, confidence=.9):
    return {"type": "choice", "choice": action, "confidence": confidence}


def response(answers):
    return {"answers": answers, "model": JevProvider.model,
            "usage": {"input_tokens": 600, "output_tokens": 80}}


class TeacherTests(unittest.TestCase):
    def test_active_cadence_and_hard_episode_digest(self):
        self.assertFalse(lesson_due(240 + LESSON_INTERVAL_SECONDS - .25, 240))
        self.assertTrue(lesson_due(240 + LESSON_INTERVAL_SECONDS, 240))
        episodes = [combat(f"usual-{idx}") for idx in range(20)]
        episodes += [combat("divine", divine=True), combat("disagreement", action="defend"),
                     combat("defeat", outcome={"reward": -1, "defeat": True}),
                     combat("new", situation="practice"),
                     combat("unknown-action", actions=("attack", "invalid"))]
        digest = lesson_digest(episodes, seen_situations={"combat"})
        self.assertEqual(len(digest), DIGEST_LIMIT)
        self.assertEqual([episode.episode_id for episode in digest[:4]],
                         ["defeat", "divine", "disagreement", "new"])

    def test_scripted_teacher_uses_observed_rewards_per_situation(self):
        episodes = (combat("attack"), combat("defend", action="defend", outcome=.5),
                    combat("guard", situation="guard"))
        result = ScriptedTeacher().teach("world", "hero", episodes)
        self.assertEqual([label.action for label in result.labels], ["defend", "defend", "attack"])
        self.assertFalse(result.sent)
        self.assertEqual(result, ScriptedTeacher().teach("world", "hero", episodes))

    def test_single_request_validates_each_label_and_resolves_one_rule(self):
        post = Mock(return_value=response({"e0": choice("defend"), "e1": choice("flee"),
                                           "e2": choice("attack", True), "rule": choice("r0")}))
        budget = Budget("0.50")
        teacher = JevTeacher("test-key", budget=budget, rate=RATE, transport=post)
        result = teacher.teach("world", "hero", (combat("a"), combat("b"), combat("c")))
        post.assert_called_once()
        self.assertEqual(set(post.call_args.args[2]["questions"]), {"e0", "e1", "e2", "rule"})
        self.assertEqual(result.status, "partial")
        self.assertEqual(result.rejected, 2)
        self.assertEqual(len(result.labels), 1)
        self.assertEqual(result.labels[0].episode_id, "a")
        self.assertEqual(result.labels[0].action, "defend")
        self.assertIn("прикрыться", result.labels[0].rule)
        self.assertEqual(result.cost_usd, RATE.cost(600, 80))
        self.assertEqual(budget.total_usd, result.cost_usd)

    def test_rule_must_match_validated_action(self):
        teacher = JevTeacher("test-key", budget=Budget("0.50"), rate=RATE, transport=Mock(
            return_value=response({"e0": choice("attack"), "rule": choice("r0")})))
        result = teacher.teach("world", "hero", (combat("a"),))
        self.assertEqual(result.status, "partial")
        self.assertEqual(result.rejected, 1)
        self.assertEqual(result.labels[0].action, "attack")
        self.assertIsNone(result.labels[0].rule)

    def test_failed_request_keeps_reservation_and_budget_blocks_next(self):
        reserved = RATE.cost(JEV_REQUEST_INPUT_LIMIT, 0)
        budget = Budget(reserved)
        post = Mock(side_effect=ProviderError("invalid_response"))
        teacher = JevTeacher("test-key", budget=budget, rate=RATE, transport=post)
        result = teacher.teach("world", "hero", (combat("a"),))
        self.assertEqual(result.status, "invalid_response")
        self.assertTrue(result.sent)
        self.assertEqual(result.cost_usd, reserved)
        self.assertEqual(budget.total_usd, reserved)
        self.assertEqual(teacher.teach("world", "hero", (combat("b"),)).status, "budget")
        post.assert_called_once()

    def test_mixed_feature_versions_are_rejected_before_reservation(self):
        budget = Mock()
        post = Mock()
        teacher = JevTeacher("test-key", budget=budget, rate=RATE, transport=post)
        result = teacher.teach("world", "hero", (combat("a"), combat("b", feature_version=2)))
        self.assertEqual(result.status, "invalid_digest")
        budget.offer.assert_not_called()
        post.assert_not_called()

    def test_valid_metering_is_recorded_even_when_all_labels_are_invalid(self):
        post = Mock(return_value=response({"e0": choice("attack", float("nan")),
                                           "rule": choice("no_rule")}))
        teacher = JevTeacher("test-key", budget=Budget("0.50"), rate=RATE, transport=post)
        result = teacher.teach("world", "hero", (combat("a"),))
        self.assertEqual(result.status, "invalid_response")
        self.assertEqual(result.rejected, 1)
        self.assertEqual(result.labels, ())
        self.assertEqual(result.cost_usd, RATE.cost(600, 80))
