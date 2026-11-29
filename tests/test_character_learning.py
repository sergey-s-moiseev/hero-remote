import json
import unittest
from concurrent.futures import Future
from copy import deepcopy
from unittest.mock import patch

from hero_remote.campaign import Campaign, _trim_events
from hero_remote.decisions import choose, decision_options
from hero_remote.learning import CORPUS_LIMIT, FEATURE_NAMES, WARMUP_SECONDS, encode
from hero_remote.learning_rehearsal import rehearse
from hero_remote.learning_teacher import LESSON_INTERVAL_SECONDS, LessonResult, TeacherLabel
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import World


class CharacterLearningTest(unittest.TestCase):
    def test_social_observation_encodes_partner_and_received_help(self):
        campaign = Campaign(3)
        hero = campaign.minds["hero"]
        hero.remember("rescue", "received_help", ("party_klim",), relations={"party_klim": 12})
        actions = ("join_party", "decline_party")
        scores = dict.fromkeys(actions, 0)
        rows = {}
        for peer in ("party_klim", "party_vara"):
            obs = campaign._observation("hero", "join_party", "travel", {"interlocutor": peer}, actions, (peer,))
            rows[peer] = dict(zip(FEATURE_NAMES, encode(obs, scores, "join_party", {})["join_party"]))
        self.assertGreater(rows["party_klim"]["regard"], rows["party_vara"]["regard"])
        self.assertGreater(rows["party_klim"]["partner_help"], rows["party_vara"]["partner_help"])
        self.assertNotEqual(rows["party_klim"]["interlocutor"], rows["party_vara"]["interlocutor"])

    def test_rehearsal_runs_each_legal_action_without_affecting_the_live_world(self):
        world = World(19)
        world.hero.hp = 70
        world.hero.potions = 2
        world.start_combat("training", stats=(45, 0), reward_level_cap=0)
        expected = world.combat_options("hero")
        results = rehearse(world)
        self.assertEqual(tuple(results), expected)
        self.assertNotEqual(results["attack"]["reward"], results["defend"]["reward"])
        self.assertEqual(results["potion"]["potions"], -1)
        self.assertEqual(rehearse(world), results)
        self.assertEqual((world.tick, world.hero.hp, world.hero.potions, len(world.events)), (0, 70, 2, 1))

    def test_social_outcomes_change_the_learned_choice_after_reload(self):
        campaign = Campaign(42)
        participants = {"talk_klim": "party_klim", "talk_vara": "party_vara"}
        campaign.minds["hero"].remember("shared-rescue", "received_help", ("party_klim",),
                                        relations={"party_klim": 10})

        def observation(world):
            return world._observation("hero", "social_partner", "find_tablemate", {"interlocutors": participants},
                                      tuple(participants), tuple(participants.values()))

        obs = observation(campaign)
        options = {option.action_id: option for option in decision_options(obs)}
        scores = {"talk_klim": 49.9, "talk_vara": 50.}
        campaign.learning.enabled = False
        for index in range(32):
            action = "talk_klim" if index % 2 else "talk_vara"
            campaign.world.tick += 1
            _, _, receipt = campaign._learning_choose(obs, options[action], scores, policy_kind="social")
            campaign._learning_settle(receipt, outcome={"seconds": 1., "social": 1. if index % 2 else -1.})
        state = campaign.learning.for_actor("hero")
        state.seconds = WARMUP_SECONDS + 300
        state.update(enabled=True, submit=None, world_id="test", emit=lambda *_: None)

        restored = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        restored.learning.enabled = True
        chosen, source, _ = restored._learning_choose(observation(restored), options["talk_vara"],
                                                      scores, policy_kind="social")
        self.assertEqual((chosen.action_id, source), ("talk_klim", "student"))
        self.assertIsNone(restored.learning.for_actor("party_klim").model)

    def choose_training(self, campaign):
        observation = campaign._observation(
            "hero", "training", "practice", {}, ("strike", "magic"), ("town",)
        )
        return campaign._learning_choose(observation, choose(observation))

    def test_outcome_and_bounded_corpus_outlive_journal_and_save(self):
        campaign = Campaign(42)
        for _ in range(CORPUS_LIMIT + 2):
            _, _, row_id = self.choose_training(campaign)
            campaign.world.hero.gold += 1
            campaign.world.tick += 2
            campaign._learning_settle(row_id)
        _trim_events(campaign.world, 0)
        state = campaign.learning.characters["hero"]
        self.assertEqual(len(state.rows), CORPUS_LIMIT)
        self.assertEqual(next(iter(state.rows)), 3)
        self.assertEqual(state.rows[3]["outcome"]["gold"], 1)
        self.assertEqual(state.rows[3]["outcome"]["seconds"], .5)

        raw = json.loads(json.dumps(dump_campaign(campaign), allow_nan=False))
        rows = raw["learning"]["hero"]["rows"]
        rows[0]["action"] = "unknown_action"
        restored = load_campaign(raw).learning.characters["hero"]
        self.assertEqual(len(restored.rows), CORPUS_LIMIT - 1)
        self.assertEqual(restored.quarantine[-1]["action"], "unknown_action")
        self.assertEqual(restored.rows[4], state.rows[4])

    def test_unknown_feature_version_resets_model_without_using_corpus(self):
        campaign = Campaign(17)
        _, _, row_id = self.choose_training(campaign)
        campaign._learning_settle(row_id)
        raw = deepcopy(dump_campaign(campaign))
        raw["learning"]["hero"]["feature_version"] = -1
        restored = load_campaign(raw).learning.characters["hero"]
        self.assertFalse(restored.rows)
        self.assertIsNone(restored.model)
        self.assertEqual(restored.telemetry["feature_version_reset"], 1)

    def test_student_failure_falls_back_and_leaves_an_outcome(self):
        campaign = Campaign(17)
        state = campaign.learning.for_actor("hero")
        state.seconds = WARMUP_SECONDS
        prior, _, _ = self.choose_training(campaign)
        with (patch.object(state.model, "deltas", side_effect=ValueError("invalid weights")),
              self.assertLogs("hero_remote.learning", level="WARNING")):
            decision, source, row_id = self.choose_training(campaign)
        self.assertEqual(decision, prior)
        self.assertIsNone(source)
        self.assertEqual(state.telemetry["student_error"], 1)
        campaign._learning_settle(row_id)
        self.assertIsNotNone(state.rows[row_id[1]]["outcome"])

    def test_late_finishing_episode_reaches_following_lesson(self):
        campaign = Campaign(19)
        _, _, older = self.choose_training(campaign)
        _, _, newer = self.choose_training(campaign)
        campaign._learning_settle(newer)
        state = campaign.learning.for_actor("hero")
        seen = []

        def submit(world_id, actor_id, digest):
            seen.append(tuple(episode.episode_id for episode in digest))
            future = Future()
            labels = tuple(TeacherLabel(episode.episode_id, episode.prior_action, .9) for episode in digest)
            future.set_result(LessonResult(labels=labels, sent=True))
            return future

        for seconds in (LESSON_INTERVAL_SECONDS, LESSON_INTERVAL_SECONDS * 2):
            state.seconds = seconds
            state.update(enabled=True, submit=submit, world_id="test", emit=lambda *_: None)
            campaign._learning_settle(older)
        state.update(enabled=True, submit=submit, world_id="test", emit=lambda *_: None)
        self.assertEqual(seen, [(str(newer[1]),), (str(older[1]),)])
        self.assertEqual(state.telemetry["teacher_labels"], 2)
        self.assertEqual(state.telemetry["jev_calls"], 2)


if __name__ == "__main__":
    unittest.main()
