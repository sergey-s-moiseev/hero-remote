import unittest

from hero_remote.campaign import ADVENTURERS, NPCS, Campaign
from hero_remote.flavor import ADVENTURER_REACTIONS, NPC_ENCOUNTERS
from hero_remote.narrative import NarrativeJournal
from hero_remote.solo_adventures import independent_campaign


class CastPersonalityTest(unittest.TestCase):
    def test_role_lines_cover_every_cast_member(self):
        self.assertEqual(NPC_ENCOUNTERS.keys(), NPCS.keys())
        self.assertEqual(ADVENTURER_REACTIONS.keys(), ADVENTURERS.keys())
        campaign = Campaign(42)
        for workplace in sorted({office for _, office, _ in NPCS.values()}):
            campaign.location = workplace
            residents = [actor for actor, (_, office, _) in NPCS.items() if office == workplace]
            heard = set()
            for actor in residents:
                campaign.npc_jobs[actor] = "work"
            for _ in residents:
                event = campaign.world.record("arrived", "hero", destination=workplace)
                campaign._cast_visit(event)
                heard.add(event.details["_reaction"]["actor"])
            self.assertEqual(heard, set(residents))

    def test_return_visit_uses_the_speakers_relevant_memory(self):
        campaign = Campaign(42)
        campaign.location = "ferry"
        campaign.minds["ferryman"].remember("reward", "local_quest_reward", ("hero", "ferry", "ford_sign"))
        campaign.minds["ferryman"].remember("other", "local_quest_reward", ("party_vara", "ferry", "quarry_log"))
        event = campaign.world.record("arrived", "hero", destination="ferry")
        campaign._cast_visit(event)
        self.assertEqual(NarrativeJournal().entry(event, "world")["speech"]["line"], NPC_ENCOUNTERS["ferryman"][2])
        self.assertIn("ford_sign", event.details["_reaction"]["context"]["memories"][0]["tags"])
        repeated = campaign.world.record("arrived", "hero", destination="ferry")
        campaign._cast_visit(repeated)
        self.assertNotIn("_reaction", repeated.details)

    def test_covered_ally_and_hard_victory_change_each_companion_differently(self):
        campaign = Campaign(42)
        vara, miron = "party_vara", "party_miron"
        campaign.party = [vara, miron]
        for member in campaign.party:
            independent_campaign(campaign, member, ADVENTURERS[member])
        campaign.world.hero.hp = 10
        campaign.world.encounters = 1
        tags = ("boss_room", "boss")
        round_event = campaign.world.record(
            "round_resolved", "hero", encounter_id=1, escaped=[], choices={"boss": "attack"},
            assistance={vara: "assist_guard", miron: "assist_attack"}, damage={"hero": 10},
        )
        campaign._remember_group_help(round_event, "boss", tags)
        campaign._remember_group_help(round_event, "boss", tags)
        victory = campaign.world.record("victory", "hero")
        campaign._remember_combat_outcome(victory, "victory", tags, important=True)
        self.assertEqual(campaign.minds["hero"].relationships, {vara: 58, miron: 56})
        self.assertEqual(campaign._mind(vara).relationships["hero"], 59)
        self.assertEqual(campaign._mind(miron).relationships["hero"], 51)
        self.assertIn("hard_won", campaign._mind(miron).important[-1].tags)


if __name__ == "__main__":
    unittest.main()
