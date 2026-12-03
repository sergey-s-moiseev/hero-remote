import json
import unittest
from collections import Counter

from hero_remote.campaign import ADVENTURERS, Campaign
from hero_remote.decisions import decision_options
from hero_remote.hero_tactics import PendingCombatDecision
from hero_remote.solo_adventures import independent_campaign
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import TICK_SECONDS


class SocialLearningTest(unittest.TestCase):
    def setUp(self):
        self.campaign = Campaign(42)
        self.campaign.learning.enabled = False
        self.klim = self.solo("party_klim")
        self.lada = self.solo("party_lada")

    def solo(self, member):
        return independent_campaign(self.campaign, member, ADVENTURERS[member])

    @staticmethod
    def start_chat(campaign):
        campaign.pastime = {"action": "guild_chat", "target": "guild_board", "until": 0}
        campaign._run_pastime(0)
        return campaign.pastime.get("speaker_id") if campaign.pastime else None

    def test_familiar_tablemates_are_favored_and_other_partners_still_get_chosen(self):
        campaign = self.campaign
        campaign.learning.enabled = True
        campaign.learning.epsilon = 0
        partners = {"talk_klim": "party_klim", "talk_vara": "party_vara"}
        campaign.minds["hero"].relationships["party_klim"] = 65
        observation = campaign._observation("hero", "social_partner", "find_tablemate",
                                             {"interlocutors": partners}, partners, partners.values())
        choices = Counter()
        for _ in range(80):
            prior = decision_options(observation)[0]
            decision, _, receipt = campaign._learning_choose(observation, prior, policy_kind="social")
            choices[decision.action_id] += 1
            campaign._learning_settle(receipt, outcome={"social": 1})
        self.assertGreater(choices["talk_klim"], 2 * choices["talk_vara"])
        self.assertGreater(choices["talk_vara"], 0)

    def test_completed_conversation_changes_both_memories_and_a_later_choice(self):
        self.assertEqual(self.start_chat(self.klim), "party_vara")
        self.klim._finish_social_contact(self.klim.pastime, "interrupted")
        self.klim.pastime = None
        self.assertEqual(self.start_chat(self.lada), "party_klim")

        # The same active scene settles after the save has been restored.
        restored = load_campaign(json.loads(json.dumps(dump_campaign(self.campaign))))
        restored.learning.enabled = False
        lada, klim = (restored.solo_worlds[member] for member in ("party_lada", "party_klim"))
        lada.world.tick = lada.pastime["until"]
        self.assertFalse(lada._run_pastime(lada.world.tick * TICK_SECONDS))
        left = lada.minds["hero"].important[-1]
        right = klim.minds["hero"].important[-1]
        self.assertEqual(left.event_id, right.event_id)
        self.assertEqual(left.outcome, "guild_chat")
        self.assertEqual(lada.minds["hero"].relationships["party_klim"], 51)
        self.assertEqual(klim.minds["hero"].relationships["party_lada"], 51)
        self.assertIs(restored.minds["party_klim"], klim.minds["hero"])
        left_rows = restored.learning.characters["party_lada"].rows
        right_rows = restored.learning.characters["party_klim"].rows
        self.assertTrue(any(row["outcome"]["social"] == 1 for row in left_rows.values() if row["outcome"]))
        self.assertTrue(any(row["outcome"]["social"] == 1 for row in right_rows.values() if row["outcome"]))
        self.assertEqual(self.start_chat(klim), "party_lada")

    def test_travelling_and_hired_adventurers_are_not_remote_tablemates(self):
        self.assertTrue(self.lada._speaker_nearby("party_klim"))
        self.klim._move("guild_reception")
        self.assertFalse(self.lada._speaker_nearby("party_klim"))
        self.klim.travel = None
        self.campaign.location = "forest"
        self.campaign.party = ["party_klim"]
        self.assertFalse(self.lada._speaker_nearby("party_klim"))
        self.assertNotEqual(self.start_chat(self.lada), "party_klim")

    def test_departing_partner_interrupts_contact_without_relationship_credit(self):
        self.assertEqual(self.start_chat(self.lada), "party_klim")
        self.klim.location = "smithy"
        self.lada.advance(TICK_SECONDS)
        self.assertNotIn("party_klim", self.lada.minds["hero"].relationships)
        chat = next(event for event in self.lada.world.events if event.kind == "guild_chat")
        self.assertEqual(chat.details["interaction"]["status"], "interrupted")

    def test_tablemate_cannot_be_in_two_ongoing_conversations(self):
        self.campaign.location = "guild_board"
        self.assertEqual(self.start_chat(self.campaign), "party_klim")
        self.assertEqual(self.start_chat(self.lada), "party_vara")
        self.assertIsNone(self.start_chat(self.klim))

    def test_party_victory_relates_teammates_in_addition_to_hero(self):
        self.campaign.party = ["party_klim", "party_lada"]
        event = self.campaign.world.record("victory", "hero")
        self.campaign._remember_combat_outcome(event, "victory", ("forest", "boar"), important=True)
        self.assertEqual(self.klim.minds["hero"].relationships, {"hero": 56, "party_lada": 53})
        self.assertEqual(self.lada.minds["hero"].relationships, {"hero": 56, "party_klim": 53})
        self.assertEqual(self.klim.minds["hero"].important[-1].event_id,
                         self.lada.minds["hero"].important[-1].event_id)

    def test_measured_healing_and_guard_credit_reaches_each_assistant(self):
        campaign = self.campaign
        campaign.location = "forest"
        campaign.party = ["party_klim", "party_lada"]
        campaign.world.hero.hp = 70
        campaign._start_combat("boar", 0)
        fight = campaign.world.combat
        actions = {"party_klim": "assist_heal", "party_lada": "assist_guard"}
        fight.assistance.update(actions)
        fight.choices.update(hero="attack", **{fight.enemy_id: "attack"})
        token = (fight.encounter_id, fight.round_id, fight.revision)
        for actor, action in actions.items():
            obs = campaign._observation(actor, "party_combat", "protect_party", {}, (action,), ("hero",))
            _, _, receipt = campaign._learning_choose(obs, decision_options(obs)[0], policy_kind="combat")
            campaign._combat_learning[actor] = PendingCombatDecision(receipt, token, action, False)
        start = len(campaign.world.events)
        campaign.world._resolve_round(0)
        campaign._settle_combat_round(fight, campaign.world.events[start:])
        for actor, field in (("party_klim", "ally_healing"), ("party_lada", "ally_damage_prevented")):
            outcome = next(iter(campaign.learning.characters[actor].rows.values()))["outcome"]
            self.assertGreater(outcome[field], 0)


if __name__ == "__main__":
    unittest.main()
