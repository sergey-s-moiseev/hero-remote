import json
import unittest

from hero_remote.campaign import Campaign, Quest
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import TICK_SECONDS


class TavernTest(unittest.TestCase):
    def test_paid_rest_starts_upstairs_and_recovers_health(self):
        campaign = Campaign()
        campaign.location = "tavern"
        hero = campaign.world.hero
        hero.hp = 40
        campaign.advance(TICK_SECONDS)
        travel = campaign.snapshot()["travel"]
        self.assertEqual(travel["destination"], "tavern_upper")
        self.assertEqual(travel["heights"][0], 0)
        self.assertGreater(travel["heights"][-1], 2)
        self.assertEqual(hero.gold, 20)
        for tick in range(2, travel["end_tick"] + 2):
            campaign.advance(tick * TICK_SECONDS)
        self.assertEqual(campaign.location, "tavern_upper")
        self.assertEqual(hero.gold, 15)
        for tick in range(campaign.world.tick + 1, campaign.rest_until + 1):
            campaign.advance(tick * TICK_SECONDS)
        self.assertEqual(hero.hp, hero.max_hp)

    def test_common_room_can_offer_contract_or_scuffle(self):
        outcomes = set()
        for seed in range(24):
            campaign = Campaign(seed)
            campaign.location = "tavern"
            hp = campaign.world.hero.hp
            if campaign._tavern_story():
                event = campaign.world.events[-1]
                outcomes.add(event.kind)
                self.assertEqual(event.details["location"], "tavern")
                if event.kind == "tavern_scuffle":
                    self.assertLess(campaign.world.hero.hp, hp)
                elif event.kind == "quest_accepted":
                    self.assertEqual(campaign.quest.status, "accepted")
                self.assertFalse(campaign._tavern_story())
        self.assertEqual(outcomes, {"quest_accepted", "tavern_scuffle"})


    def test_tavern_contract_waits_for_current_contract_and_survives_save(self):
        for seed in range(24):
            campaign = Campaign(seed)
            campaign.location = "tavern"
            campaign.world.hero.level = 5
            campaign.guild_rank = 2
            campaign.quest = Quest(1, "boss_room", "accepted", 5)
            campaign.quest_cursor = 1
            campaign._tavern_story()
            if campaign.tavern_quest:
                break
        self.assertIsNotNone(campaign.tavern_quest)
        saved = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        self.assertEqual(saved.quest.template, "boss_room")
        pending = saved.tavern_quest
        saved.quest.status = "rewarded"
        saved._guild_quest()
        self.assertEqual(saved.quest, pending)
        self.assertIsNone(saved.tavern_quest)
