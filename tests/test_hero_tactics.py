import unittest

from hero_remote.campaign import Campaign
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import TICK_SECONDS


def guarded_round(campaign):
    world = campaign.world
    fight = world.combat
    round_id = fight.round_id
    enemy = fight.enemy_id
    now = world.tick * TICK_SECONDS
    assert world.submit(enemy, world.combat_token(enemy), "defend", now)
    while world.combat and fight.round_id == round_id:
        campaign.advance((world.tick + 1) * TICK_SECONDS)
    return next(event.details for event in reversed(world.events) if event.kind == "round_resolved")


class HeroTacticsTest(unittest.TestCase):
    def test_guard_lesson_leads_to_a_feint_and_a_follow_up_hit_after_reload(self):
        campaign = Campaign(42)
        campaign.location = "forest"
        campaign.world.hero.specialization = "class_trickster"
        campaign._start_combat("forest", 0)
        first = guarded_round(campaign)
        self.assertEqual(first["choices"]["hero"], "attack")
        self.assertEqual(campaign.minds["hero"].combat_lessons["forest"], {"guard"})

        second = guarded_round(campaign)
        self.assertEqual(second["choices"]["hero"], "distract")

        restored = load_campaign(dump_campaign(campaign))
        restored.world.set_paused(False, restored.world.tick * TICK_SECONDS)
        third = guarded_round(restored)
        self.assertEqual(restored.minds["hero"].combat_lessons["forest"], {"guard"})
        self.assertEqual(third["choices"]["hero"], "attack")
        self.assertTrue(third["opening_exploited"])
        self.assertGreater(third["damage"]["forest-1"], first["damage"]["forest-1"])

    def test_companion_takes_a_lesson_back_to_solo_campaign_after_reload(self):
        campaign = Campaign(42)
        campaign.location = "forest"
        member = "party_miron"
        campaign.party = [member]
        campaign._start_combat("forest", 0)
        guarded_round(campaign)

        restored = load_campaign(dump_campaign(campaign))
        memory = restored.solo_worlds[member].minds["hero"].combat_lessons
        self.assertEqual(memory["forest"], {"guard"})
        self.assertIs(restored.minds[member].combat_lessons, memory)
