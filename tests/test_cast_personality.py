import unittest

from hero_remote.npc_brain import HOUR_TICKS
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
        campaign.world.tick = 4 * HOUR_TICKS  # 09:00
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

    def test_blacksmith_does_not_repeat_the_same_repairs_memory_on_another_trip(self):
        campaign = Campaign(42)
        campaign.location = "smithy"
        campaign.npc_jobs["blacksmith"] = "work"
        campaign.minds["blacksmith"].remember("repair-1", "gear_repaired", ("hero", "smithy"))
        first = campaign.world.record("arrived", "hero", destination="smithy")
        campaign._cast_visit(first)
        self.assertIn("_reaction", first.details)
        campaign.world.hero.trips += 1
        second = campaign.world.record("arrived", "hero", destination="smithy")
        campaign._cast_visit(second)
        self.assertNotIn("_reaction", second.details)

    def test_registrar_contract_context_keeps_only_memories_of_its_target(self):
        campaign = Campaign(42)
        campaign.location = "guild_reception"
        mind = campaign.minds["guild_registrar"]
        mind.remember("earlier", "quest_reward", ("hero", "guild_reception", "forest"))
        mind.remember("current", "quest_reward", ("hero", "guild_reception", "pump_room"))
        event = campaign.world.record("quest_available", "guild_registrar", target="pump_room")

        context = campaign._voice_context("guild_registrar", event)
        self.assertEqual(context["memories"], [
            {"outcome": "quest_reward", "tags": ["hero", "guild_reception", "pump_room"]},
        ])

    def test_coal_sack_reward_uses_the_same_contract_and_omits_unrelated_quirk(self):
        campaign = Campaign(42)
        campaign.world.tick = 4 * HOUR_TICKS  # 09:00
        campaign.location = "charcoal_camp"
        campaign.minds["charcoal_burner"].quirk = "spoon_collector"
        world = campaign.world
        accepted = world.record("local_quest_accepted", "charcoal_burner", target="charcoal_sacks", quest_id="sacks:1")
        reward = world.record("local_quest_reward", "charcoal_burner", target="charcoal_sacks", quest_id="sacks:1")
        context = campaign._voice_context("charcoal_burner", reward)
        self.assertIn("дно", context["quest"]["earlier_line"])
        self.assertIn("Дно целое", campaign._dialogue_line(reward)["line"])
        self.assertNotIn("quirk", campaign._voice_context("charcoal_burner", accepted))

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
