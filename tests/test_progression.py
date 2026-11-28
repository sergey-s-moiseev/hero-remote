import json
import unittest

from hero_remote.campaign import Campaign
from hero_remote.decisions import Traits, decision_options
from hero_remote.flavor import PEER_TRADE_LINES
from hero_remote.inventory import Stack, gear_allowed
from hero_remote.progression import RESPEC_COST, RESPEC_SECONDS
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import ROUND_TICKS, TICK_SECONDS


def copy_save(campaign):
    return json.loads(json.dumps(dump_campaign(campaign)))


class ProgressionTest(unittest.TestCase):
    def test_backpack_replaces_worn_gear_with_best_compatible_copy(self):
        campaign = Campaign()
        campaign.world.hero.specialization = "class_knight"
        campaign.durability["main_hand"] = 19
        campaign.backpack = [
            Stack("long_sword.3.4", durability=8, rarity="white"),
            Stack("long_sword.3.4", durability=17, rarity="blue"),
            Stack("wand.5.4", rarity="gold"),
            Stack("full_plate.5.4", durability=0, rarity="gold"),
            Stack("mail.2.0", durability=25),
            Stack("potion"),
            Stack("junk"),
            Stack("junk"),
        ]
        campaign.advance(TICK_SECONDS)

        self.assertEqual(campaign.equipment["main_hand"], "long_sword.3.4")
        self.assertEqual(campaign.equipment_rarity["main_hand"], "blue")
        self.assertEqual(campaign.durability["main_hand"], 17)
        self.assertEqual(campaign.equipment["outfit"], "mail.2.0")
        self.assertIn(Stack("long_sword.3.4", durability=8, rarity="white"), campaign.backpack)
        self.assertIn(Stack("rolling_pin", durability=19, rarity="white"), campaign.backpack)
        self.assertEqual(len(campaign.backpack), 8)
        self.assertFalse(campaign._equip_spare())

    def test_guild_assigns_level_points_and_class_grants_only_its_ability(self):
        campaign = Campaign()
        world = campaign.world
        hero = world.hero
        campaign.location = "guild_training"
        campaign.minds["hero"].preferences = {"medicine": 100}
        hero.aptitudes = {"care": 1}
        world.award_xp(120)
        self.assertEqual(hero.level, 3)
        campaign.advance(TICK_SECONDS)
        self.assertEqual(hero.aptitudes["care"], 3)
        campaign.advance(2 * TICK_SECONDS)
        self.assertEqual(hero.specialization, "class_healer")
        hero.hp = 65
        enemy = world.start_combat("training", now=1)
        self.assertIn("first_aid", world.combat_options("hero"))
        for incompatible in ("strike", "magic", "distract"):
            self.assertNotIn(incompatible, world.combat_options("hero"))
        self.assertTrue(world.submit("hero", world.combat_token("hero"), "first_aid", 1))
        self.assertTrue(world.submit(enemy, world.combat_token(enemy), "defend", 1))
        for tick in range(1, ROUND_TICKS + 1):
            world.advance(1 + tick * TICK_SECONDS)
        self.assertEqual(hero.hp, 73)
        self.assertEqual(hero.potions, 1)
        self.assertNotIn("first_aid", world.combat_options("hero"))

    def test_autonomous_guild_reset_and_24_hour_limit_survive_save(self):
        campaign = Campaign()
        campaign.location = "guild_training"
        campaign.world.event_clock = lambda: 10_000
        hero = campaign.world.hero
        hero.gold = 90
        hero.level = 3
        hero.aptitudes = {"brawn": 3}
        hero.specialization = "class_knight"
        campaign._equip_upgrade("long_sword.3.4", durability=11, rarity="blue")
        campaign.backpack = [Stack("staff.3.3", durability=21), Stack("rolling_pin")]
        mind = campaign.minds["hero"]
        mind.traits = Traits(bravery=40, curiosity=40, greed=0)
        mind.preferences = {"medicine": 100}
        campaign.advance(TICK_SECONDS)

        self.assertEqual(hero.specialization, "class_healer")
        self.assertEqual(hero.aptitudes["care"], 3)
        self.assertEqual(hero.gold, 90 - RESPEC_COST)
        self.assertEqual(campaign.world.events[-1].kind, "class_reset")
        self.assertIn(Stack("long_sword.3.4", durability=11, rarity="blue"), campaign.backpack)
        restored = load_campaign(copy_save(campaign))
        restored.world.set_paused(False, 0)
        restored._equip_spare()
        self.assertEqual(restored.equipment["main_hand"], "staff.3.3")
        self.assertTrue(all(gear_allowed(item, "class_healer") for item in restored._smith_stock().values()))
        restored.world.event_clock = lambda: 10_000 + RESPEC_SECONDS - 1
        self.assertFalse(restored._reset_class({"magic": 3}, "class_mage"))
        self.assertEqual(restored.world.hero.gold, 90 - RESPEC_COST)
        restored.world.event_clock = lambda: 10_000 + RESPEC_SECONDS
        self.assertTrue(restored._reset_class({"magic": 3}, "class_mage"))
        self.assertEqual(restored.world.hero.gold, 90 - 2 * RESPEC_COST)

    def test_legacy_class_save_keeps_incompatible_gear_even_with_full_pack(self):
        campaign = Campaign()
        campaign._equip_upgrade("tower_shield.3.1", durability=12, rarity="green")
        campaign.backpack = [Stack("junk")] * 8
        data = copy_save(campaign)
        hero_data = data["world"]["actors"]["hero"]
        hero_data.pop("aptitudes")
        hero_data.update(specialization="class_mage", level=3)
        restored = load_campaign(data)

        self.assertEqual(restored.world.hero.aptitudes, {"magic": 3})
        self.assertIsNone(restored.equipment["off_hand"])
        self.assertEqual(restored.world.hero.armor, 0)
        self.assertIn(Stack("tower_shield.3.1", durability=12, rarity="green"), restored.backpack)
        self.assertFalse(restored.snapshot()["inventory"][-1]["wearable"])

    def test_trade_speech_follows_the_partner_side_of_each_deal(self):
        for action in PEER_TRADE_LINES:
            with self.subTest(action=action):
                campaign = Campaign()
                campaign.location = "guild_board"
                campaign.backpack = [Stack("guard_outfit", durability=40)]
                campaign.world.hero.potions = 0

                def decide(observation):
                    expected = action if observation.actor_id == "hero" else "accept_trade"
                    return next(option for option in decision_options(observation) if option.action_id == expected)

                campaign.decide = decide
                self.assertTrue(campaign._guild_trade())
                event = campaign.world.events[-1]
                speech = campaign.snapshot()["conversation"]
                self.assertEqual(event.details["action"], action)
                self.assertEqual(speech["npc"], event.details["speaker_id"])
                self.assertIn(speech["line"], PEER_TRADE_LINES[action])
