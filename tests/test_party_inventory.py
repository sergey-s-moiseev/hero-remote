import json
import unittest

from hero_remote.campaign import Campaign
from hero_remote.inventory import Stack
from hero_remote.store import dump_campaign, load_campaign


class PartyInventoryTest(unittest.TestCase):
    def test_training_is_paid_once_per_trip_and_persists(self):
        campaign = Campaign()
        campaign.location = "guild_kennel"
        stock = campaign.adventurer_stock["party_lada"]
        stock["pet"] = "rat"
        campaign._train_pet()
        campaign._train_pet()
        self.assertEqual(campaign.world.hero.gold, 12)
        restored = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        self.assertEqual(restored._adventurer("party_lada")["pet_rank"], 1)
        self.assertIsNone(restored._pet_training_offer())
        restored.world.hero.trips += 1
        self.assertIsNone(restored._pet_training_offer())
        restored.world.hero.gold = 24
        restored._train_pet()
        self.assertEqual(restored._adventurer("party_lada")["pet_rank"], 2)
        self.assertEqual(restored.world.hero.gold, 8)

    def test_each_pet_skill_changes_the_appropriate_damage(self):
        def round_damage(pet=None, guarded=False):
            campaign = Campaign()
            world = campaign.world
            enemy = world.start_combat("training")
            fight = world.combat
            fight.choices.update({"hero": "attack", enemy: "defend" if guarded else "attack"})
            fight.assistance["party_lada"] = "assist_hunt"
            if pet:
                fight.pet_support[pet] = 2
            world._resolve_round(0)
            return world.events[-1].details["damage"], enemy

        normal, enemy = round_damage()
        rat, _ = round_damage("rat")
        boar, _ = round_damage("boar")
        blocked, _ = round_damage(guarded=True)
        bat, _ = round_damage("bat", guarded=True)
        self.assertEqual(rat[enemy], normal[enemy] + 2)
        self.assertEqual(boar["hero"], normal["hero"] - 2)
        self.assertEqual(bat[enemy], blocked[enemy] + 2)

    def test_full_pack_is_sold_in_town_and_potions_are_kept_in_expedition(self):
        campaign = Campaign()
        campaign.location = "smithy"
        campaign.backpack = [Stack("rolling_pin")] * 5 + [Stack("potion")]
        self.assertTrue(campaign._unload_pack())
        self.assertEqual(campaign.world.events[-1].details["action"], "sell_gear")
        self.assertEqual(len(campaign.backpack), 5)
        campaign.location = "archive"
        campaign.backpack = [Stack("potion")] * 7 + [Stack("junk")]
        campaign.loot["archive"] = [{"item": "long_sword.5.4", "rarity": "blue"}]
        self.assertTrue(campaign._collect_loot())
        self.assertEqual(campaign.equipment["main_hand"], "long_sword.5.4")
        self.assertEqual(sum(stack.item == "potion" for stack in campaign.backpack), 7)
