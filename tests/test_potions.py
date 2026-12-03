import unittest

from hero_remote.campaign import NPCS, Campaign
from hero_remote.inventory import add, count
from hero_remote.potions import TONICS
from hero_remote.store import dump_campaign, load_campaign


class PotionTests(unittest.TestCase):
    def test_five_merchants_offer_brews_and_bought_stock_survives_a_save(self):
        for item, tonic in TONICS.items():
            with self.subTest(item=item):
                campaign = Campaign()
                campaign.world.hero.gold = 50
                campaign.world.hero.level = 3
                campaign.location = NPCS[tonic.vendor][1]
                campaign.npc_jobs[tonic.vendor] = "work"
                if item == "clear_head":
                    campaign.world.apply_status("drink", "hangover", "hero")
                offer = next(offer for offer in campaign.snapshot()["tonic_stock"] if offer["item"] == item)
                self.assertEqual((offer["price"], offer["seller"]), (tonic.price, tonic.vendor))
                # Both sellers can be at the market. Select the one under test.
                for other in TONICS.values():
                    if other.vendor != tonic.vendor:
                        campaign.npc_jobs[other.vendor] = "take_break"
                self.assertTrue(campaign._buy_tonic())
                restored = load_campaign(dump_campaign(campaign))
                self.assertEqual(count(restored.backpack, item), 1)
                self.assertEqual(restored.world.hero.gold, 50 - tonic.price)

    def test_last_bottle_disappears_while_other_stacks_show_cooldown(self):
        for item in ("potion", "yarrow_extract"):
            with self.subTest(item=item):
                campaign = Campaign()
                world = campaign.world
                if item != "potion":
                    add(campaign.backpack, item)
                world.hero.hp = 30
                self.assertTrue(campaign._use_potion_when_wounded())
                snapshot = campaign.snapshot()
                self.assertGreater(snapshot["healing_cooldown"], 0)
                self.assertNotIn(item, [stack["item"] for stack in snapshot["inventory"]])
                self.assertFalse(campaign._use_potion_when_wounded())

        campaign = Campaign()
        add(campaign.backpack, "potion")
        campaign.world.hero.potions += 1
        campaign.world.hero.hp = 30
        self.assertTrue(campaign._use_potion_when_wounded())
        stack = next(row for row in campaign.snapshot()["inventory"] if row["item"] == "potion")
        self.assertEqual((stack["quantity"], stack["cooldown"]), (1, "healing"))

    def test_timed_effects_and_hangover_cure_share_existing_recovery_clock(self):
        for item, stat, expected in (("bark_skin", "incoming", -2), ("ember_tonic", "damage", 2),
                                     ("trail_draught", "travel_time", -18)):
            with self.subTest(item=item):
                campaign = Campaign()
                add(campaign.backpack, item)
                add(campaign.backpack, "clear_head")
                self.assertTrue(campaign._use_tonic(item))
                world = campaign.world
                self.assertEqual(world.effect_modifier(stat), expected)
                world.apply_status("drink", "hangover", "hero")
                self.assertFalse(campaign._use_tonic("clear_head"))
                world.tick = world.healing_ready_tick
                self.assertTrue(campaign._use_tonic("clear_head"))
                self.assertNotIn("drink", world.status_effects)

    def test_round_updates_the_backpack_only_after_potion_was_used(self):
        campaign = Campaign()
        world = campaign.world
        world.hero.hp = 35
        enemy = world.start_combat("forest", 0)
        world.combat.choices.update(hero="potion", **{enemy: "defend"})
        world._resolve_round(0)
        round_event = next(event for event in world.events if event.kind == "round_resolved")
        campaign._apply_combat_event(round_event, enemy)
        self.assertTrue(round_event.details["potion_used"])
        self.assertEqual(count(campaign.backpack, "potion"), 0)
