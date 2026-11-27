import json
import unittest
from collections import Counter
from random import Random

from hero_remote.campaign import Campaign
from hero_remote.equipment import CATALOG, FAMILIES, random_equipment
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
        for item in ("bow.4.2", "tower_shield.4.1", "full_plate.4.1", "amulet.4.3"):
            campaign._equip_upgrade(item)
        snapshot = campaign.snapshot()
        self.assertEqual(snapshot["hero"]["damage"], CATALOG["bow.4.2"].damage)
        self.assertEqual(snapshot["hero"]["armor"], 6)
        self.assertEqual(snapshot["hero"]["skill_bonuses"]["magic"], 2)
        self.assertTrue(snapshot["equipment_details"]["main_hand"]["visual"]["ranged"])
        restored = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        self.assertEqual(restored.snapshot()["equipment_details"], snapshot["equipment_details"])
        self.assertEqual(restored.world.hero.skill_bonuses, campaign.world.hero.skill_bonuses)

    def test_legendary_boss_and_smith_supply_different_slots(self):
        campaign = Campaign(42)
        campaign.location = "boss_room"
        campaign._drop_loot(("junk",), 5, source="boss")
        drop = campaign.loot["boss_room"][0]
        self.assertIn(CATALOG[drop["item"]].level, (4, 5))
        self.assertGreaterEqual(RARITY_RANK[drop["rarity"]], RARITY_RANK["purple"])

        campaign.location = "smithy"
        stock = campaign.snapshot()["smith_stock"]
        self.assertEqual(len({item["slot"] for item in stock}), 4)
        self.assertEqual(stock, campaign.snapshot()["smith_stock"])
        campaign.world.hero.trips += 1
        self.assertNotEqual(stock, campaign.snapshot()["smith_stock"])
