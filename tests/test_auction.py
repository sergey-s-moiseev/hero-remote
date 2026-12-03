import json
from types import SimpleNamespace
import unittest

from hero_remote.auction import LOTS_PER_SESSION, LOT_TICKS, MarketAuction
from hero_remote.campaign import Campaign
from hero_remote.inventory import SLOTS, STACK_LIMIT, Stack, count
from hero_remote.npc_brain import HOUR_TICKS
from hero_remote.shared_world import SharedWorld
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import DAY_CYCLE_TICKS, DAYLIGHT_TICKS


class AuctionTest(unittest.TestCase):
    def test_three_lots_three_bidder_limits_and_deterministic_ties(self):
        def run():
            auction = MarketAuction()
            for _ in range(4):
                auction.submit("hero", Stack("junk"), 2, 1)
            offer = lambda lot: [("hero", 99), ("a", 5), ("b", 5), ("c", 4), ("d", 5)]
            purchased = []
            for tick in range(HOUR_TICKS, HOUR_TICKS + LOT_TICKS * LOTS_PER_SESSION + 1):
                auction.advance(43, tick, offer, lambda *args: purchased.append(args) or True, lambda lot: True)
                self.assertLessEqual(len(auction.bids), 3)
            self.assertEqual(len(purchased), 3)
            self.assertEqual(len(auction.pending), 1)
            self.assertEqual(auction.fee_gold, 3)
            return [row[1:] for row in purchased]

        self.assertEqual(run(), run())

    def test_goods_wait_in_escrow_overnight_and_are_returned_exactly_once(self):
        auction = MarketAuction()
        night = DAYLIGHT_TICKS + 4
        stack = Stack("fine_rolling_pin", 1, 7, "green", ("single_edge",), 118)
        self.assertIsNone(auction.submit("hero", stack, 2, night))
        lot = auction.submit("hero", stack, 2, DAYLIGHT_TICKS - 1)
        returned = []
        incoming = lambda lot: returned.append(lot) or True
        for tick in (night, DAY_CYCLE_TICKS):
            auction.advance(42, tick, lambda lot: (), lambda *args: False, incoming)
        encoded = json.loads(json.dumps(auction.dump()))
        restored = MarketAuction.load(encoded)
        for tick in (DAY_CYCLE_TICKS + LOT_TICKS, DAY_CYCLE_TICKS + LOT_TICKS + 1):
            restored.advance(42, tick, lambda lot: (), lambda *args: False, incoming)
        self.assertEqual(returned, [lot])
        self.assertEqual(restored.fee_gold, 0)

    def test_revalidated_buyer_limit_and_competitive_price(self):
        auction = MarketAuction()
        auction.submit("hero", Stack("junk", 2), 2, 0)
        purse = {"hero": 0, "silver": 4, "blue": 5}
        stock = {}

        def settle(lot, buyer, price, fee):
            if purse[buyer] < price:
                return False
            purse[buyer] -= price
            purse[lot.seller] += price - fee
            stock[buyer] = lot.stack
            return True

        bidders = lambda lot: (("blue", 5), ("silver", 4), ("over_budget", 1))
        auction.advance(42, 0, bidders, settle, lambda lot: False)
        self.assertEqual(auction.snapshot(11)["lot"]["price"], 4)
        result = auction.advance(42, LOT_TICKS, bidders, settle, lambda lot: False)
        self.assertEqual((result["buyer"], result["price"], result["fee"]), ("blue", 5, 1))
        self.assertEqual(purse["hero"], 4)
        self.assertEqual(stock["blue"].quantity, 2)
        self.assertEqual(sum(purse.values()) + auction.fee_gold, 9)

    def test_campaign_sale_survives_reload_with_conserved_gold_and_goods(self):
        campaign = Campaign(42)
        campaign.location = "market"
        campaign.backpack.append(Stack("junk", 2))
        market = campaign.market_auction
        before = campaign.world.hero.gold + sum(market.trader_gold.values())
        self.assertTrue(campaign._run_auction())
        campaign = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        market = campaign.market_auction
        self.assertEqual(count(campaign.backpack, "junk"), 0)
        campaign.world.tick = LOT_TICKS
        campaign._advance_market_auction()
        campaign._advance_market_auction()
        settlement = market.last_result
        self.assertEqual(settlement["state"], "sold")
        self.assertEqual(sum(count(stock, "junk") for stock in market.trader_stock.values()), 2)
        self.assertEqual(campaign.world.hero.gold + sum(market.trader_gold.values()) + market.fee_gold, before)
        self.assertEqual(sum(event.kind == "auction_sold" for event in campaign.world.events), 1)

    def test_standalone_adventurer_has_no_roster_account(self):
        campaign = Campaign(42, solo_adventurer=True)
        campaign.location = "market"
        campaign.backpack.append(Stack("junk"))
        self.assertTrue(campaign._run_auction())
        gold = campaign.world.hero.gold
        campaign.world.tick = LOT_TICKS
        campaign._advance_market_auction()
        self.assertGreater(campaign.world.hero.gold, gold)

    def test_unsold_trophies_go_to_the_smith_after_reload(self):
        campaign = Campaign(42)
        campaign.location = "market"
        campaign.world.tick = HOUR_TICKS
        campaign.backpack = [Stack("junk", 3), Stack("junk", 5), Stack("potion")]
        campaign._market_offers = lambda lot: ()
        gold = campaign.world.hero.gold

        self.assertTrue(campaign._trade())
        self.assertEqual(count(campaign.backpack, "junk"), 5)
        campaign.world.tick += LOT_TICKS
        campaign._advance_market_auction()
        self.assertEqual(campaign.market_auction.last_result["state"], "returned")
        saved = json.loads(json.dumps(dump_campaign(campaign)))
        self.assertTrue(load_campaign(saved).trophies_returned)
        del saved["trophies_returned"]
        campaign = load_campaign(saved)
        campaign.npc_jobs["blacksmith"] = "work"

        self.assertTrue(campaign._trade())
        self.assertEqual(campaign.travel.destination, "smithy")
        campaign.world.tick = campaign.travel.end_tick
        campaign._arrive()
        campaign.npc_jobs["blacksmith"] = "take_break"
        self.assertFalse(campaign._trade_trophies())
        self.assertEqual(count(campaign.backpack, "junk"), 8)
        self.assertEqual(campaign.world.hero.gold, gold)

        campaign.npc_jobs["blacksmith"] = "work"
        self.assertTrue(campaign._trade())
        self.assertFalse(campaign._trade_trophies())
        self.assertEqual(campaign.backpack, [Stack("potion")])
        self.assertEqual(campaign.world.hero.gold, gold + 16)
        sale, = (event for event in campaign.world.events if event.kind == "smith_trade")
        self.assertEqual((sale.details["item"], sale.details["quantity"], sale.details["price"]), ("junk", 8, 16))

    def test_full_pack_prefers_the_smith_with_an_open_auction_lot(self):
        campaign = Campaign(42)
        campaign.location = "market"
        campaign.npc_jobs["blacksmith"] = "work"
        campaign.backpack = [Stack("junk", STACK_LIMIT) for _ in range(SLOTS)]
        self.assertTrue(campaign._run_auction())
        lot = campaign.auction

        self.assertTrue(campaign._unload_pack())
        self.assertEqual(campaign.travel.destination, "smithy")
        campaign.world.tick = campaign.travel.end_tick
        campaign._arrive()
        gold = campaign.world.hero.gold
        self.assertTrue(campaign._unload_pack())
        self.assertEqual(campaign.backpack, [])
        self.assertEqual(campaign.world.hero.gold, gold + 70)
        self.assertIs(campaign.auction, lot)

    def test_shared_hero_bids_only_for_affordable_improvements(self):
        left, right = Campaign(42), Campaign(43)
        realm = SharedWorld()
        realm.host, realm.roster_seed = left, 42
        for actor, campaign in (("seller", left), ("buyer", right)):
            campaign.location = "market"
            campaign.shared_world, campaign.shared_actor_id = realm, actor
            realm.players[actor] = SimpleNamespace(campaign=campaign, name=actor, dirty=False)
        realm.bind()
        for actor in left.market_auction.trader_gold:
            left.market_auction.trader_gold[actor] = 0
        item = Stack("fine_outfit", durability=8, rarity="green")
        left.backpack.append(item)
        self.assertTrue(left._run_auction())
        self.assertIs(left.market_auction, right.market_auction)
        left._advance_market_auction()
        lot = left.market_auction.lots[0]
        self.assertGreaterEqual(right._market_wants(lot), lot.reserve)
        gold = left.world.hero.gold + right.world.hero.gold
        realm.phase.tick = LOT_TICKS
        left._advance_market_auction()
        self.assertEqual(left.market_auction.last_result["buyer"], "buyer")
        self.assertEqual(count(left.backpack, item.item), 0)
        self.assertEqual(count(right.backpack, item.item), 1)
        self.assertEqual(right.backpack[-1].durability, item.durability)
        self.assertEqual(left.world.hero.gold + right.world.hero.gold + left.market_auction.fee_gold, gold)
        self.assertEqual(right.world.events[-1].kind, "item_discovered" if "." in item.item else "auction_bought")
