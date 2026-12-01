import json
import unittest
from collections import Counter
from random import Random

from hero_remote.campaign import Campaign
from hero_remote.equipment import CATALOG, FAMILIES, RECIPE_CATALOG, random_equipment
from hero_remote.inventory import RARITY_RANK
from hero_remote.store import dump_campaign, load_campaign


class EquipmentCatalogTest(unittest.TestCase):
    def test_catalog_has_forty_families_and_a_thousand_stable_items(self):
        self.assertEqual(len(FAMILIES), 40)
        self.assertEqual(len(CATALOG), 1000)
        self.assertEqual(len({item.name for item in CATALOG.values()}), 1000)
        self.assertEqual(Counter(item.level for item in CATALOG.values()), dict.fromkeys(range(1, 6), 200))
        rng = Random(12)
        for _ in range(30):
            item = random_equipment(rng, 3, slots=("off_hand",), minimum=2)
            self.assertEqual(CATALOG[item].slot, "off_hand")
            self.assertIn(CATALOG[item].level, (2, 3))

    def test_four_slots_and_stats_survive_save(self):
        campaign = Campaign()
        campaign.ammunition["sling_stone"] = 6
        for item in ("sling.4.2", "tower_shield.4.1", "full_plate.4.1", "amulet.4.3"):
            campaign._equip_upgrade(item)
        snapshot = campaign.snapshot()
        self.assertEqual(snapshot["hero"]["damage"], CATALOG["sling.4.2"].damage)
        self.assertEqual(snapshot["hero"]["armor"], 6)
        self.assertEqual(snapshot["hero"]["skill_bonuses"]["magic"], 2)
        self.assertTrue(snapshot["equipment_details"]["main_hand"]["visual"]["ranged"])
        restored = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        self.assertEqual(restored.snapshot()["equipment_details"], snapshot["equipment_details"])
        self.assertEqual(restored.world.hero.skill_bonuses, campaign.world.hero.skill_bonuses)

    def test_two_handed_weapon_stows_shield_disables_its_stats_and_preserves_it_on_load(self):
        campaign = Campaign()
        shield = "tower_shield.4.1"
        campaign._equip_upgrade(shield, durability=14, rarity="green")
        campaign._equip_upgrade("great_axe.4.0")
        self.assertFalse(campaign._is_upgrade("tower_shield.5.1", "gold"))
        with self.assertRaises(ValueError):
            campaign._equip_upgrade("tower_shield.5.1")
        saved = dump_campaign(campaign)
        saved["world"]["actors"]["hero"]["armor"] = 3
        restored = load_campaign(json.loads(json.dumps(saved)))
        self.assertEqual(restored.world.hero.armor, 0)
        self.assertNotIn("defend", restored.world.hero.skill_bonuses)
        restored._wear_gear("defend", {"hero": 4})
        self.assertEqual(restored.durability["off_hand"], 14)
        restored._set_durability("main_hand", 0)
        self.assertEqual(restored.equipment["off_hand"], shield)
        self.assertEqual(restored.world.hero.armor, CATALOG[shield].armor + 1)
        self.assertEqual(restored.world.hero.skill_bonuses["defend"], 2)

    def test_legendary_boss_and_smith_supply_different_slots(self):
        campaign = Campaign(42)
        campaign.location = "boss_room"
        campaign._drop_loot(("junk",), 5, source="boss")
        drop = campaign.loot["boss_room"][0]
        self.assertIn(RECIPE_CATALOG[drop["item"]].level, (4, 5))
        self.assertGreaterEqual(RARITY_RANK[drop["rarity"]], RARITY_RANK["purple"])

        campaign.location = "smithy"
        stock = campaign.snapshot()["smith_stock"]
        self.assertEqual({item["slot"] for item in stock},
                         {"main_hand", "off_hand", "outfit", "accessory", "head", "back"})
        self.assertEqual(stock, campaign.snapshot()["smith_stock"])
        campaign.world.hero.trips += 1
        self.assertNotEqual(stock, campaign.snapshot()["smith_stock"])
