"""Ночные партии и единственная передача ставки через сохранение."""
import json
import unittest
from unittest.mock import patch

from hero_remote.campaign import ADVENTURERS, Campaign
from hero_remote.guild_cards import ACTION, BOARD, DURATION, GOLD_STAKE, start_game
from hero_remote.inventory import add, count
from hero_remote.narrative import scene_for
from hero_remote.solo_adventures import independent_campaign
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import DAY_CYCLE_TICKS, DAYLIGHT_TICKS


class GuildCardsTest(unittest.TestCase):
    def setUp(self):
        self.host = Campaign(42)
        self.host.world.tick = DAYLIGHT_TICKS + 8
        self.host.location = BOARD
        self.opponent = self.adventurer("party_miron")

    def adventurer(self, member):
        opponent = independent_campaign(self.host, member, ADVENTURERS[member])
        self.host.adventurer_stock[member]["night_social"] = True
        return opponent

    def event(self):
        return [event for event in self.host.world.events if event.kind == ACTION][-1]

    def test_night_leisure_plays_once_and_settles_gold_through_reload(self):
        self.host.world.hero.gold = self.opponent.world.hero.gold = 30
        with patch("hero_remote.guild_cards.Random.sample", return_value=[(2, 1), (14, 0)]):
            self.host._spend_night(0)
        event = self.event()
        self.assertEqual(event.details["winner"], "party_miron")
        self.assertEqual(self.host.world.hero.gold, 30 - GOLD_STAKE)
        self.assertEqual(self.opponent.world.hero.gold, 30 + GOLD_STAKE)
        self.assertEqual(self.host.adventurer_stock["party_miron"]["gold"], 30 + GOLD_STAKE)
        self.assertEqual(self.host.pastime["table"], self.opponent.pastime["table"])
        self.assertEqual([self.host.pastime["seat"], self.opponent.pastime["seat"]], [0, 1])
        self.assertIn("Т♠", scene_for(event).fact)

        restored = load_campaign(json.loads(json.dumps(dump_campaign(self.host))))
        restored.world.tick += DURATION
        self.assertFalse(start_game(restored))
        self.assertEqual(restored.world.hero.gold, 30 - GOLD_STAKE)
        self.assertEqual(restored.solo_worlds["party_miron"].world.hero.gold, 30 + GOLD_STAKE)

    def test_gear_keeps_durability_and_rarity(self):
        self.host.world.hero.gold = self.opponent.world.hero.gold = 0
        self.host.backpack.clear()
        self.opponent.backpack.clear()
        add(self.host.backpack, "gambeson.1.0", durability=21, rarity="green", property_ids=("guild",))
        add(self.opponent.backpack, "gambeson.1.0", durability=17, rarity="green", property_ids=("temple",))
        with patch("hero_remote.guild_cards.Random.sample", return_value=[(14, 1), (2, 0)]):
            self.assertTrue(start_game(self.host))
        self.assertEqual(self.event().details["gear"][1]["durability"], 17)
        self.assertEqual([(stack.durability, stack.rarity) for stack in self.host.backpack],
                         [(21, "green"), (17, "green")])
        self.assertEqual(self.host.backpack[-1].property_ids, ("temple",))
        self.assertFalse(self.opponent.backpack)

    def test_mercenaries_can_draw_and_trade_a_trophy_without_the_hero(self):
        third = self.adventurer("party_klim")
        self.host.location = "square"
        self.opponent.world.hero.gold = third.world.hero.gold = 0
        for player in (self.opponent, third):
            add(player.backpack, "junk")
        with patch("hero_remote.guild_cards.Random.sample", return_value=[(12, 1), (12, 2)]):
            self.assertTrue(start_game(self.opponent))
        self.assertIsNone(self.event().details["winner"])
        self.assertEqual([count(player.backpack, "junk") for player in (self.opponent, third)], [1, 1])

        self.host.world.tick += DAY_CYCLE_TICKS
        for player in (self.opponent, third):
            player.world.tick += DURATION
        with patch("hero_remote.guild_cards.Random.sample", return_value=[(3, 1), (9, 2)]):
            self.assertTrue(start_game(self.opponent))
        self.assertEqual([count(player.backpack, "junk") for player in (self.opponent, third)], [0, 2])

    def test_mercenaries_leave_one_opponent_for_a_planned_hero_visit(self):
        self.host.seed = 43
        self.host.location = "square"
        third = self.adventurer("party_klim")
        for player in (self.host, self.opponent, third):
            player.world.hero.gold = 30
        self.assertFalse(start_game(self.opponent))
        self.assertFalse(start_game(third))

        self.host._spend_night(0)
        self.assertEqual(self.host.pastime["target"], BOARD)
        self.assertIsNotNone(self.host.travel)
        self.host.world.tick = DAY_CYCLE_TICKS - DURATION * 2
        self.assertFalse(start_game(third))
        self.host.location = BOARD
        self.host.travel = None
        self.assertTrue(start_game(self.host))
        self.assertEqual(self.event().details["actors"], ["hero", "party_miron"])

    def test_reserves_time_and_presence_at_same_table(self):
        reserve = self.host.world.balance.tavern_rest_cost
        self.host.backpack.clear()
        self.host.world.hero.gold = self.opponent.world.hero.gold = reserve
        self.assertFalse(start_game(self.host))
        self.host.world.hero.gold = self.opponent.world.hero.gold = reserve + GOLD_STAKE
        self.opponent.location = "guild_reception"
        self.assertFalse(start_game(self.host))
        self.opponent.location = BOARD
        for tick in (DAYLIGHT_TICKS - 1, DAY_CYCLE_TICKS - DURATION + 1):
            self.host.world.tick = tick
            self.assertFalse(start_game(self.host))
