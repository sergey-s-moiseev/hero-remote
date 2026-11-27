"""Campaign progression, divine intervention, and market accounting."""
import unittest

from hero_remote.campaign import Campaign, DANGERS
from hero_remote.campaign_map import DUNGEON, GUILD_PLACES
from hero_remote.inventory import Stack, count
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import TICK_SECONDS


class GuildEconomyTest(unittest.TestCase):
    def test_guild_is_safe_and_trains_before_the_first_contract(self):
        campaign = Campaign(42)
        self.assertFalse(GUILD_PLACES & (DUNGEON | DANGERS.keys()))
        for tick in range(1, 700):
            campaign.advance(tick * TICK_SECONDS)
        events = campaign.world.events
        training = next(event for event in events if event.kind == "guild_training")
        accepted = next(event for event in events if event.kind == "quest_accepted")
        self.assertLess(training.seq, accepted.seq)
        self.assertEqual(accepted.details["location"], "guild_reception")
        self.assertEqual({npc["location"] for npc in campaign.snapshot()["npcs"] if npc["id"].startswith("guild_")},
                         {"guild_reception", "guild_training", "guild_office", "guild_kennel", "guild_board"})

    def test_sign_works_mid_route_and_prana_only_returns_at_the_temple(self):
        campaign = Campaign(42)
        campaign._move("guild_gate")
        trip = campaign.travel
        self.assertIsNotNone(campaign.intervene("positive", "while-walking", 0))
        self.assertIs(campaign.travel, trip)
        self.assertEqual(75, campaign.world.prana)
        for tick in range(1, 21):
            campaign.advance(tick * TICK_SECONDS)
        self.assertEqual(75, campaign.world.prana)

        campaign.travel = None
        campaign.location = "temple"
        campaign.world.prana = 10
        campaign.advance(21 * TICK_SECONDS)
        self.assertEqual(42, campaign.world.prana)
        self.assertTrue(campaign.snapshot()["praying"])
        self.assertEqual("prayer", campaign.world.events[-1].kind)

    def test_low_health_uses_a_potion_and_auction_pays_once_across_save(self):
        campaign = Campaign(42)
        campaign.location = "forest"
        campaign.world.hero.hp = 53
        campaign._outside(0)
        self.assertEqual(78, campaign.world.hero.hp)
        self.assertEqual(0, count(campaign.backpack, "potion"))
        self.assertEqual(0, campaign.world.hero.potions)

        campaign.location = "market"
        campaign.backpack.append(Stack("junk", 2))
        campaign._run_auction()
        campaign = load_campaign(dump_campaign(campaign))
        campaign.world.tick += 4
        campaign._run_auction()
        lot = campaign.auction.copy()
        campaign.world.tick = lot["end_tick"]
        gold = campaign.world.hero.gold
        campaign._run_auction()
        campaign._run_auction()
        self.assertEqual(campaign.world.hero.gold - gold, lot["price"])
        self.assertEqual(0, count(campaign.backpack, "junk"))
        self.assertEqual(1, sum(event.kind == "auction_sold" for event in campaign.world.events))
