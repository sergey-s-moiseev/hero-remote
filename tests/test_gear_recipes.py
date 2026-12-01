import json
import unittest
from collections import Counter
from dataclasses import asdict
from random import Random
from unittest.mock import patch

from hero_remote.campaign import Campaign, FORTRESS_ROOMS
from hero_remote.equipment import (CATALOG, GEAR_CONTENT, GEAR_SETS, PROJECTILE_BASES, RECIPE_CATALOG, RECIPE_ORIGINS,
                                   RECIPE_PAIRS, STARTER_EQUIPMENT, ammunition_for, item_full_name, item_name,
                                   random_set_item, recipe_id)
from hero_remote.equipment_fit import catalog as fitting_catalog, normalize
from hero_remote.gear_rules import RuleContext
from hero_remote.inventory import (GEAR, ITEM_NAMES, OUTFIT_ARMOR, RARITY_RANK, SELL_PRICE, SHIELD_ARMOR, SLOTS,
                                   WEAPON_DAMAGE, Stack, add, can_add, describe_item, equipment_rating, gear_allowed,
                                   gear_price, item_rarity, max_durability, occupies_both_hands, shop_price)
from hero_remote.store import dump_campaign, load_campaign


class GearRecipesTest(unittest.TestCase):
    def test_ordinary_pairs_span_all_origins_and_sets_have_one_legendary_rank(self):
        self.assertEqual(len(RECIPE_PAIRS), 278)
        self.assertEqual(len(RECIPE_CATALOG), 248 * 45 + 30)
        self.assertEqual(Counter(recipe.slot for item, recipe in RECIPE_CATALOG.items()
                                 if item.endswith(".guild.1")),
                         {"main_hand": 72, "off_hand": 44, "outfit": 46, "accessory": 48, "head": 22, "back": 16})
        assets = Counter(recipe.visual()["asset"] for recipe in RECIPE_CATALOG.values())
        self.assertEqual(assets, {pair.replace(".", "_"): 1 if row.get("set") else 45
                                  for pair, row in RECIPE_PAIRS.items()})
        self.assertEqual(set(STARTER_EQUIPMENT), {"rolling_pin", "pot_lid", "starter_outfit"})
        self.assertTrue(RECIPE_CATALOG.keys().isdisjoint(STARTER_EQUIPMENT))
        self.assertTrue(RECIPE_CATALOG.keys().isdisjoint(CATALOG))
        self.assertEqual(len(CATALOG), 1000)

    def test_recipe_fields_are_derived_from_conversion_and_tier(self):
        sword = RECIPE_CATALOG[recipe_id("sword", "slash", "guild", 2)]
        self.assertEqual((sword.damage, sword.armor, sword.bonus, sword.skill, sword.sell_price),
                         (10, 0, 0, "strike", 7))
        self.assertEqual((sword.domain, sword.rule, sword.tags), ("war", "on_quest", ()))
        self.assertEqual(sword.caption, RECIPE_PAIRS["sword.slash"]["caption"])
        self.assertIn("class_hunter", sword.classes)
        fine_sword = RECIPE_CATALOG["sword.slash.guild.4"]
        self.assertEqual((fine_sword.bonus, fine_sword.skill, fine_sword.sell_price), (1, "strike", 11))
        door = RECIPE_CATALOG["door.guard.archive.3"]
        self.assertEqual((door.damage, door.armor, door.slot), (0, 3, "off_hand"))
        self.assertEqual(door.tags, ("undead", "construct", "bureaucrat"))
        accessory = RECIPE_CATALOG["medallion.trinket.temple.5"]
        self.assertEqual((accessory.damage, accessory.armor, accessory.bonus), (0, 0, 1))

    def test_visual_routing_and_fit_metadata(self):
        bow, crossbow, sling = (RECIPE_CATALOG[f"{name}.ranged.forest.1"] for name in ("bow", "crossbow", "sling"))
        self.assertEqual((bow.ammo, crossbow.ammo, sling.ammo), ("arrow", "bolt", "sling_stone"))
        self.assertEqual((bow.grip, crossbow.grip, sling.grip), ("bow", "upright", "shaft"))
        self.assertTrue(bow.two_handed and crossbow.two_handed)
        self.assertFalse(sling.two_handed)
        outfit = RECIPE_CATALOG["robe.cloth.hospital.2"].visual()
        self.assertEqual((outfit["style"], outfit["moveset"], outfit["grip"]), ("robe_cloth", "wear", None))
        outfit_rank_1 = RECIPE_CATALOG["robe.cloth.hospital.1"].visual()
        self.assertNotEqual(outfit["color"], outfit_rank_1["color"])
        self.assertNotEqual(outfit["accent"], outfit_rank_1["accent"])
        access = RECIPE_CATALOG["medallion.trinket.temple.5"].visual()
        self.assertEqual((access["wear"], access["fastener"], access["rune"]), ("neck", "iron", True))
        door = RECIPE_CATALOG["door.guard.archive.3"].visual()
        self.assertEqual((door["guard"], door["moveset"], door["stamp"]),
                         (True, "guard", tuple(RECIPE_ORIGINS).index("archive")))
        self.assertEqual(len(PROJECTILE_BASES), 10)
        self.assertTrue(set(GEAR_CONTENT["scripted"]["first_finds"]) <= RECIPE_CATALOG.keys())

    def test_names_use_authored_cases_and_preserve_origin_and_scars_order(self):
        item = "door.guard.archive.3"
        self.assertEqual(item_name(item), "Щит «Запасной выход»")
        row = RECIPE_PAIRS["door.guard"]
        self.assertEqual(row["noun"]["nom"], "щит")
        for case in ("gen", "dat", "acc", "ins", "pre"):
            self.assertEqual(item_name(item, case), f'{row["noun"][case]} «{row["title"]}»')
        self.assertEqual(item_full_name(item, ("semen_patch", "fang_mark"), "ins"),
                         "щитом «Запасной выход» из архива с заплаткой Семёна со следом клыка")
        self.assertEqual(item_full_name("rolling_pin", ("fang_mark",)),
                         "Скалка семейного убеждения со следом клыка")

    def test_same_inventory_apis_hold_recipe_metadata_and_rating(self):
        sword = "sword.slash.guild.4"
        self.assertEqual((GEAR[sword], ITEM_NAMES[sword], WEAPON_DAMAGE[sword], SELL_PRICE[sword]),
                         ("main_hand", item_name(sword), 12, 11))
        self.assertEqual((SHIELD_ARMOR["door.guard.archive.3"], OUTFIT_ARMOR["robe.cloth.hospital.2"]), (3, 1))
        row = describe_item(sword, "blue", visual=True, context=RuleContext(on_quest=True), property_ids=("guild", "smith"))
        self.assertEqual(row["bonuses"], {"strike": 3})
        self.assertEqual((row["origin"], row["origin_name"]), ("guild", "Гильдия"))
        self.assertEqual([(prop["id"], prop["active"]) for prop in row["special_properties"]],
                         [("on_quest", True), ("sturdy", True)])
        self.assertEqual(row["visual"]["asset"], "sword_slash")
        self.assertEqual(row["visual"]["conversion"], "slash")
        self.assertEqual(row["visual"]["length"], next(base["length"] for base in GEAR_CONTENT["bases"]
                                                      if base["id"] == "sword"))
        self.assertFalse(describe_item(sword, "green", context=RuleContext(), property_ids=("guild",))["special_properties"][0]["active"])
        self.assertEqual(equipment_rating(sword, "blue", "class_knight"), (15.5, RARITY_RANK["blue"]))
        self.assertEqual(equipment_rating(sword, "blue", "class_hunter"), (14, RARITY_RANK["blue"]))
        self.assertEqual(shop_price(sword), 33)

    def test_recipe_classes_and_ammunition(self):
        staff = "staff.cast.guild.2"
        self.assertTrue(gear_allowed(staff, "class_mage"))
        self.assertFalse(gear_allowed(staff, "class_hunter"))
        self.assertTrue(gear_allowed("rolling_pin", "class_hunter"))
        self.assertTrue(gear_allowed("medallion.trinket.temple.5", "class_mage"))
        for recipe, ammo, both_hands in (
                ("bow.ranged.forest.2", "arrow", True), ("crossbow.ranged.guild.2", "bolt", True),
                ("sling.ranged.quarry.2", "sling_stone", False), ("scythe.polearm.forest.2", None, True)):
            with self.subTest(recipe=recipe):
                self.assertEqual(ammunition_for(recipe), ammo)
                self.assertEqual(occupies_both_hands(recipe), both_hands)
        self.assertEqual(ammunition_for("bow.3.0"), "arrow")
        self.assertTrue(occupies_both_hands("bow.3.0"))

    def test_recipe_durability_prices_and_scars_are_per_instance(self):
        item = "sword.slash.smith.3"
        self.assertEqual(max_durability(item, "green", ("smith",)), 48)
        self.assertEqual(max_durability(item, "white"), 32)
        self.assertEqual(max_durability("sword.slash.guild.3"), 32)
        for other, expected in (("door.guard.smith.3", 60), ("robe.cloth.smith.3", 60),
                                ("medallion.trinket.smith.3", 72), ("pot_lid", 40)):
            self.assertEqual(max_durability(other, "green", ("smith",)) if other != "pot_lid"
                             else max_durability(other), expected)
        self.assertTrue(describe_item(item, "green", property_ids=("smith",))["special_properties"][0]["active"])
        scars = ("fang_mark", "fang_mark", "semen_patch", "bone_scratch", "mug_ring")
        backpack = []
        self.assertTrue(add(backpack, item, 24, "blue", scars=scars, property_ids=("smith", "guild")))
        self.assertTrue(add(backpack, item))
        first, second = backpack
        self.assertEqual(first.scars, ("fang_mark", "semen_patch", "bone_scratch"))
        self.assertEqual(second.scars, ())
        self.assertEqual(gear_price(first), 6)
        self.assertEqual(gear_price(first), gear_price(Stack(item, durability=24, rarity="blue", property_ids=("smith", "guild"))))
        self.assertEqual(gear_price(second), 9)
        self.assertEqual(Stack(**json.loads(json.dumps(asdict(first)))), first)
        self.assertEqual(Stack(**{"item": "junk"}).scars, ())
        backpack.extend([Stack("junk") for _ in range(SLOTS - len(backpack))])
        self.assertFalse(can_add(backpack, item))
        self.assertFalse(add(backpack, item))
        self.assertTrue(add(backpack, "junk"))

    def test_fitting_room_offers_recipes_at_every_rank_and_keeps_the_starters(self):
        choices = [piece["id"] for families in fitting_catalog().values() for family in families
                   for piece in family["items"]]
        self.assertEqual(set(choices) & set(RECIPE_CATALOG),
                         {item for item, recipe in RECIPE_CATALOG.items() if recipe.origin == "smith" or recipe.set_id})
        self.assertTrue(set(STARTER_EQUIPMENT) <= set(choices))

    def test_wearable_slots_support_older_saves_smith_stock_and_fitting(self):
        campaign = Campaign(3)
        saved = json.loads(json.dumps(dump_campaign(campaign)))
        for slot in ("head", "back"):
            saved["equipment"].pop(slot)
            saved["durability"].pop(slot)
        saved["world"]["actors"]["hero"].update(level=61, xp=43)
        restored = load_campaign(saved)
        self.assertEqual((restored.world.hero.level, restored.world.hero.xp), (60, 0))
        self.assertIsNone(restored.equipment["head"])
        self.assertIsNone(restored.equipment["back"])
        stock = restored._smith_stock()
        self.assertEqual(GEAR[stock["upgrade_head"]], "head")
        self.assertEqual(GEAR[stock["upgrade_back"]], "back")
        self.assertFalse(any(RECIPE_CATALOG[item].set_id for item in stock.values()))
        fit = {"version": 1, "entries": {
            "male/head/kastryulya/kastryulya_helm": {"offset": [0, .02, 0]},
            "female/back/skatert/skatert_cloak": {"offset": [0, 0, -.02]},
        }}
        self.assertEqual(normalize(fit)["entries"].keys(), fit["entries"].keys())

    def test_fortress_set_bonus_drops_and_leaves_with_removed_item(self):
        campaign = Campaign(19)
        hero = campaign.world.hero
        hero.specialization = "class_knight"
        campaign.location = next(iter(FORTRESS_ROOMS))
        campaign._drop_loot((), 45, source="fortress_castellan")
        drops = campaign.loot[campaign.location]
        self.assertTrue(any(RECIPE_CATALOG[row["item"]].set_id == "parade" and row["rarity"] == "gold"
                            for row in drops))
        self.assertEqual(RECIPE_CATALOG[random_set_item(Random(27), hero.specialization,
                                                        prefer_class=True)].set_id, "parade")
        campaign._stow_incompatible_gear()
        for pair in GEAR_SETS["parade"]["pairs"]:
            item = f"{pair}.guild.5"
            self.assertEqual(item_rarity(item, "white"), "gold")
            campaign._equip_upgrade(item, rarity="gold")
        self.assertEqual(campaign._equipped_details()["head"]["set"]["count"], 6)
        self.assertEqual(campaign.world.gear.incoming, 1)
        self.assertEqual(campaign.world.hero_damage_taken(4), 3)
        campaign._set_durability("head", 0)
        self.assertEqual(campaign._equipped_details()["back"]["set"]["count"], 5)
        self.assertEqual(campaign.world.gear.incoming, 0)
        self.assertEqual(campaign.world.hero_damage_taken(4), 4)

    def test_high_level_legendary_drop_is_available_only_after_hero_level_fifty(self):
        campaign = Campaign(8)
        campaign.location = "boss_room"
        campaign.archive_find = True
        with patch("hero_remote.campaign.legendary_gear", return_value="sword.slash.archive.5") as roll:
            for _ in range(40):
                campaign.world.tick += 1
                campaign._drop_loot((), 55, source="boss")
            roll.assert_not_called()
            campaign.world.hero.level = 50
            for _ in range(40):
                campaign.world.tick += 1
                campaign._drop_loot((), 55, source="boss")
            roll.assert_called()
