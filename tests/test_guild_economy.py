"""Campaign progression, divine intervention, and market accounting."""
import unittest

from hero_remote.npc_brain import HOUR_TICKS
from hero_remote.campaign import Campaign, DANGERS, Quest
from hero_remote.campaign_map import DUNGEON, GUILD_PLACES
from hero_remote.inventory import SLOTS, Stack, count, gear_price
from hero_remote.narrative import journal_items, template
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import DAYLIGHT_TICKS, HEALING_COOLDOWN_TICKS, TICK_SECONDS


class GuildEconomyTest(unittest.TestCase):
    def test_potion_purchase_preserves_a_nights_rest(self):
        for location, trade, price in (("guild_board", "_guild_trade", 7), ("tavern", "_trade", 10)):
            with self.subTest(location=location):
                campaign = Campaign(42)
                campaign.location = location
                campaign.world.tick = DAYLIGHT_TICKS
                if location == "tavern":
                    campaign.npc_jobs["innkeeper"] = "work"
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

    def test_daytime_shop_services_skip_absent_vendors_and_recheck_on_arrival(self):
        tavern = Campaign(42)
        tavern.world.tick = 4 * HOUR_TICKS
        tavern.world.hero.potions = 0
        tavern.backpack.clear()
        tavern.npc_jobs["innkeeper"] = "take_break"
        self.assertFalse(tavern._trade())
        self.assertIsNone(tavern.travel)
        tavern.npc_jobs["innkeeper"] = "work"
        self.assertTrue(tavern._trade())
        self.assertEqual(tavern.travel.destination, "tavern")
        tavern.world.tick = tavern.travel.end_tick
        tavern._arrive()
        tavern.npc_jobs["innkeeper"] = "take_break"
        gold = tavern.world.hero.gold
        self.assertFalse(tavern._trade())
        self.assertEqual((tavern.world.hero.gold, tavern.world.hero.potions), (gold, 0))
        self.assertFalse(any(event.kind == "trade" for event in tavern.world.events))
        tavern.npc_jobs["innkeeper"] = "work"
        self.assertTrue(tavern._trade())
        self.assertEqual(tavern.snapshot()["conversation"]["npc"], "innkeeper")

        smithy = Campaign(42)
        smithy.world.tick = 4 * HOUR_TICKS
        smithy.durability["outfit"] = 1
        smithy.npc_jobs["blacksmith"] = "take_break"
        self.assertFalse(smithy._smith())
        self.assertIsNone(smithy.travel)
        smithy.npc_jobs["blacksmith"] = "work"
        self.assertTrue(smithy._smith())
        self.assertEqual(smithy.travel.destination, "smithy")
        smithy.world.tick = smithy.travel.end_tick
        smithy._arrive()
        smithy.npc_jobs["blacksmith"] = "take_break"
        gold = smithy.world.hero.gold
        self.assertFalse(smithy._smith())
        self.assertEqual((smithy.world.hero.gold, smithy.durability["outfit"]), (gold, 1))
        self.assertFalse(any(event.kind == "gear_repaired" for event in smithy.world.events))
        smithy._move("square")
        smithy.world.tick = smithy.travel.end_tick
        smithy._arrive()
        self.assertFalse(smithy._smith())
        self.assertIsNone(smithy.travel)
        smithy.npc_jobs["blacksmith"] = "work"
        self.assertTrue(smithy._smith())
        smithy.world.tick = smithy.travel.end_tick
        smithy._arrive()
        self.assertTrue(smithy._smith())
        self.assertEqual(smithy.snapshot()["conversation"]["npc"], "blacksmith")

    def test_smith_repairs_multiple_items_in_one_conversation_with_limited_gold(self):
        campaign = Campaign()
        campaign.world.tick = 4 * HOUR_TICKS  # 09:00
        campaign.location = "smithy"
        campaign.quest = Quest(1, "field", "accepted")
        campaign.world.hero.guild_training = 1
        campaign.durability.update(main_hand=12, off_hand=19, outfit=27)
        hero = campaign.world.hero
        hero.gold = 13
        campaign.advance(TICK_SECONDS)

        repairs = [event for event in campaign.world.events if event.kind == "gear_repaired"]
        event, = repairs
        self.assertEqual(event.details["cost"], 13)
        self.assertEqual(event.details["restored"], 26)
        self.assertEqual([row["restored"] for row in event.details["items"]], [20, 6])
        self.assertEqual((hero.gold, campaign.durability["off_hand"], campaign.durability["outfit"]), (0, 25, 27))
        self.assertEqual(campaign.snapshot()["conversation"]["seq"], event.seq)
        self.assertEqual(len(journal_items(event)), 2)
        self.assertIn("Золото −13", template(event))

    def test_bulk_potion_sale_keeps_one_potion_and_records_one_trade(self):
        campaign = Campaign()
        campaign.world.tick = 4 * HOUR_TICKS  # 09:00
        campaign.location = "tavern"
        campaign.quest = Quest(1, "field", "accepted")
        campaign.world.hero.guild_training = 1
        campaign.occupancies["tavern_story"] = "heard"
        campaign.backpack = [Stack("potion", 4), Stack("potion", 2)]
        hero = campaign.world.hero
        hero.potions = 6
        campaign.advance(TICK_SECONDS)

        event, = [event for event in campaign.world.events if event.kind == "trade"]
        self.assertEqual(event.details["quantity"], 5)
        self.assertEqual(hero.gold, 35)
        self.assertEqual(hero.potions, 1)
        self.assertEqual(count(campaign.backpack, "potion"), 1)
        self.assertEqual(campaign.snapshot()["conversation"]["seq"], event.seq)

    def test_peer_buyout_obeys_budget_and_does_not_buy_duplicate_slots(self):
        campaign = Campaign()
        campaign.location = "guild_board"
        first = Stack("fine_rolling_pin", durability=10, rarity="green")
        second = Stack("pot_lid")
        duplicate = Stack("rolling_pin")
        costly = Stack("guard_outfit", rarity="gold")
        campaign.backpack = [first, second, duplicate, costly]
        expected_price = gear_price(first) + gear_price(second)
        stock = campaign.adventurer_stock["party_taya"]
        stock["gold"] = expected_price

        self.assertTrue(campaign._guild_trade())
        event, = [event for event in campaign.world.events if event.kind == "adventurer_trade"]
        self.assertEqual(event.details["price"], expected_price)
        self.assertEqual([row["item"] for row in event.details["items"]], [first.item, second.item])
        self.assertEqual(set(stock["gear"]), {"main_hand", "off_hand"})
        self.assertEqual(campaign.backpack, [duplicate, costly])
        self.assertEqual(stock["gold"], 0)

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

    def test_first_guild_visit_turns_in_both_contracts_with_a_full_backpack(self):
        campaign = Campaign(42)
        campaign.location = "guild_gate"
        campaign.quest = Quest(18, "warden_room", "objective_complete", 9)
        campaign.side_quest = Quest("dungeon_seal", "reliquary", "objective_complete", 9)
        campaign.backpack = [Stack("junk", 5) for _ in range(SLOTS)]
        hero = campaign.world.hero
        hero.level = 9
        gold, xp = hero.gold, hero.xp

        campaign.advance(TICK_SECONDS)
        self.assertEqual(campaign.travel.destination, "guild_reception")
        arrival = campaign.travel.end_tick
        for tick in range(2, arrival + 2):
            campaign.advance(tick * TICK_SECONDS)

        rewards = [event for event in campaign.world.events if event.kind == "quest_reward"]
        self.assertEqual([event.details["target"] for event in rewards], ["reliquary", "warden_room"])
        self.assertEqual({event.tick for event in rewards}, {arrival + 1})
        self.assertEqual(hero.gold, gold + sum(event.details["gold"] for event in rewards))
        self.assertEqual(hero.xp, xp + sum(event.details["xp"] for event in rewards))
        self.assertEqual(len(campaign.backpack), SLOTS)
        self.assertEqual([quest["status"] for quest in campaign.snapshot()["quests"]], ["rewarded", "rewarded"])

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
        world.tick = DAYLIGHT_TICKS
        world.hero.hp = 15
        gold = world.hero.gold
        world.start_healing_cooldown()

        for tick in range(1, HEALING_COOLDOWN_TICKS):
            campaign.advance(tick * TICK_SECONDS)
        self.assertGreater(world.hero.hp, 15)
        self.assertEqual(world.hero.gold, gold)
        self.assertEqual(campaign.rest_until, 0)

        for tick in range(HEALING_COOLDOWN_TICKS, HEALING_COOLDOWN_TICKS + 120):
            campaign.advance(tick * TICK_SECONDS)
            if campaign.rest_until:
                break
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
        campaign.minds["hero"].trust = 100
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
        lot = campaign.snapshot()["market_auction"]["lot"]
        campaign.world.tick = lot["end_tick"]
        gold = campaign.world.hero.gold
        campaign._advance_market_auction()
        campaign._advance_market_auction()
        result = campaign.snapshot()["market_auction"]["last_result"]
        self.assertEqual(campaign.world.hero.gold - gold, result["price"] - result["fee"])
        self.assertEqual(0, count(campaign.backpack, "junk"))
        self.assertEqual(1, sum(event.kind == "auction_sold" for event in campaign.world.events))
