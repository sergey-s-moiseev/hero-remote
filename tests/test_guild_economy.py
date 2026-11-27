"""Campaign progression, divine intervention, and market accounting."""
import unittest

from hero_remote.campaign import Campaign, DANGERS, Quest
from hero_remote.campaign_map import DUNGEON, GUILD_PLACES
from hero_remote.inventory import Stack, count
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import HEALING_COOLDOWN_TICKS, TICK_SECONDS


class GuildEconomyTest(unittest.TestCase):
    def test_potion_purchase_preserves_a_nights_rest(self):
        for location, trade, price in (("guild_board", "_guild_trade", 7), ("tavern", "_trade", 10)):
            with self.subTest(location=location):
                campaign = Campaign(42)
                campaign.location = location
                campaign.backpack.clear()
                hero = campaign.world.hero
                hero.potions = 0
                hero.gold = price + 4

                self.assertFalse(getattr(campaign, trade)())
                hero.gold += 1
                self.assertTrue(getattr(campaign, trade)())

                self.assertEqual(hero.gold, 5)
                self.assertEqual(hero.potions, 1)
                self.assertEqual(count(campaign.backpack, "potion"), 1)

    def test_expedition_waits_for_healing_only_at_or_below_fifteen_percent(self):
        for location in ("square", "guild_gate"):
            with self.subTest(location=location):
                campaign = Campaign(42)
                campaign.location = location
                campaign.quest = Quest(1, "field", "accepted")
                world = campaign.world
                world.hero.guild_training = 1
                world.hero.gold = 0
                world.hero.hp = 15
                world.start_healing_cooldown()

                campaign.advance(TICK_SECONDS)
                self.assertIsNone(campaign.travel)
                world.hero.hp = 16
                campaign.advance(2 * TICK_SECONDS)

                self.assertEqual(campaign.travel.destination, "field")
                self.assertFalse(world.can_restore_health(world.hero))

    def test_guild_turns_in_contract_while_healing_is_unavailable(self):
        for prana, hp in ((50, 70), (20, 100), (20, 70)):
            with self.subTest(prana=prana, hp=hp):
                campaign = Campaign(42)
                campaign.quest = Quest(1, "field", "objective_complete")
                world = campaign.world
                world.hero.guild_training = 1
                world.hero.hp = hp
                world.prana = prana
                world.start_healing_cooldown()

                for tick in range(1, HEALING_COOLDOWN_TICKS):
                    campaign.advance(tick * TICK_SECONDS)
                    if campaign.quest.status == "rewarded":
                        break

                self.assertEqual(campaign.quest.status, "rewarded")
                self.assertEqual(world.hero.hp, hp)
                self.assertEqual(world.prana, prana)
                self.assertEqual([event.details["destination"] for event in world.events
                                  if event.kind == "travel_started"], ["guild_gate", "guild_reception"])

    def test_guild_leaves_for_the_field_after_declining_optional_services(self):
        campaign = Campaign(42)
        campaign.location = "guild_gate"
        campaign.quest = Quest(1, "field", "accepted")
        campaign.world.hero.guild_training = 1
        campaign.world.hero.potions = 0
        campaign.world.prana = 20
        campaign.backpack.clear()
        campaign.occupancies.update(dict.fromkeys(
            ("prayer_skipped", "guild_trade_skipped", "tavern_trade_skipped"), "checked"))

        campaign.advance(TICK_SECONDS)

        self.assertEqual(campaign.travel.destination, "field")

    def test_critically_wounded_hero_waits_before_paying_for_recovery(self):
        campaign = Campaign(42)
        campaign.location = "tavern_upper"
        world = campaign.world
        world.hero.hp = 15
        gold = world.hero.gold
        world.start_healing_cooldown()

        for tick in range(1, HEALING_COOLDOWN_TICKS):
            campaign.advance(tick * TICK_SECONDS)
        self.assertEqual((world.hero.hp, world.hero.gold), (15, gold))
        self.assertIsNone(campaign.travel)
        self.assertEqual(campaign.rest_until, 0)

        campaign.advance(HEALING_COOLDOWN_TICKS * TICK_SECONDS)
        self.assertGreater(campaign.rest_until, world.tick)
        self.assertEqual(world.hero.gold, gold - 5)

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
        self.assertEqual(57, campaign.world.hero.hp)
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
