import unittest

from hero_remote.decisions import Mind, Outlook, Traits, choose, validate_response


class DecisionTests(unittest.TestCase):
    def test_same_seed_is_reproducible_and_individual(self):
        self.assertEqual(Mind.from_seed("hero", 3).traits, Mind.from_seed("hero", 3).traits)
        self.assertNotEqual(Mind.from_seed("hero", 3).traits, Mind.from_seed("boss", 3).traits)

    def test_bounded_memory_prefers_relevant_important_observed_episodes(self):
        mind = Mind("hero")
        for i in range(35):
            mind.remember(i, "defeat", ("forest" if i == 18 else "elsewhere",), important=i < 25)
        obs = mind.observe("route", "explore", {}, ("explore",), ("forest",))
        self.assertEqual(len(mind.recent), 12)
        self.assertEqual(len(mind.important), 20)
        self.assertEqual(len(obs.memories), 5)
        self.assertEqual(obs.memories[0].event_id, 18)
        self.assertEqual((mind.fear, mind.confidence), (100, 0))
        mind.recover_in_town(60)
        self.assertEqual((mind.fear, mind.confidence), (50, 50))

    def test_belief_confirmation_contradiction_and_duplicate_delivery(self):
        mind = Mind("hero")
        for i in (1, 2, 3, 3):
            mind.remember(i, "negative_sign", ("chest",), interpretation_id="trial")
        self.assertEqual(mind.trust, 53)
        self.assertTrue(mind.beliefs["chest", "trial"].established)
        for i in (4, 5):
            mind.remember(i, "negative_sign", ("chest",), interpretation_id="call_to_change")
        self.assertFalse(mind.beliefs["chest", "trial"].established)
        for i in (6, 7, 8):
            mind.remember(i, "negative_sign", ("chest",), interpretation_id="trial")
        self.assertTrue(mind.beliefs["chest", "trial"].established)

    def test_provider_response_requires_exact_composite_option(self):
        mind = Mind("hero", Traits(stubbornness=95))
        obs = mind.observe("negative_sign", "loot", {}, ("persist", "reconsider"))
        expected = choose(obs)
        self.assertEqual(validate_response(obs, vars(expected)), expected)
        for invalid in ({"interpretation_id": "approval"}, {"action_id": "pray"},
                        {"reason_code": 7}, {"extra": 1}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                validate_response(obs, {**vars(expected), **invalid})
        with self.assertRaises(ValueError):
            validate_response(obs, "{")

    def test_shared_history_can_change_an_adventurers_hire_reply(self):
        mind = Mind("party_vara", outlook=Outlook("solidarity"))
        facts = {"hp": 50, "max_hp": 100, "hire_fee": 3, "gold": 100, "hero_level": 6, "level": 1}

        def reply():
            return choose(mind.observe("join_party", "decide_whether_to_join", facts,
                                       ("join_party", "decline_party"), ("hero", "boss_room"))).action_id

        self.assertEqual(reply(), "decline_party")
        for event_id in (1, 2, 2):
            mind.remember(event_id, "victory", ("hero", "boss_room"), relations={"hero": 10})
        self.assertEqual(mind.relationships["hero"], 70)
        self.assertEqual(reply(), "join_party")

    def test_chat_reply_uses_current_mood_and_shared_history(self):
        mind = Mind("party_lada", outlook=Outlook("independence", sociability=30))

        def reply(mood=0, fatigue=0):
            facts = {"visitor": "hero", "hp": 100, "max_hp": 100,
                     "social_mood": mood, "social_fatigue": fatigue}
            return choose(mind.observe("social_reply", "answer_tablemate", facts,
                                       ("accept_chat", "decline_chat"), ("hero",))).action_id

        self.assertEqual(reply(), "decline_chat")
        self.assertEqual(reply(mood=15), "accept_chat")
        mind.remember(1, "guild_chat", ("hero",), important=True, relations={"hero": 5})
        self.assertEqual(reply(), "accept_chat")
        self.assertEqual(reply(fatigue=8), "decline_chat")
