import json
import unittest
from collections import Counter
from dataclasses import asdict

from hero_remote.equipment import (CATALOG, GEAR_CONTENT, PROJECTILE_BASES, RECIPE_CATALOG, RECIPE_ORIGINS,
                                   RECIPE_PAIRS, STARTER_EQUIPMENT, ammunition_for, item_full_name, item_name,
                                   recipe_id)
from hero_remote.equipment_fit import catalog as fitting_catalog
from hero_remote.gear_rules import RuleContext
from hero_remote.inventory import (GEAR, ITEM_NAMES, OUTFIT_ARMOR, RARITY_RANK, SELL_PRICE, SHIELD_ARMOR, SLOTS,
                                   WEAPON_DAMAGE, Stack, add, can_add, describe_item, equipment_rating, gear_allowed,
                                   gear_price, max_durability, occupies_both_hands, shop_price)


class GearRecipesTest(unittest.TestCase):
    def test_every_pair_has_five_ranks_for_each_origin(self):
        self.assertEqual(len(RECIPE_PAIRS), 72)
        self.assertEqual(len(RECIPE_CATALOG), 3240)
        self.assertEqual(Counter(recipe.level for recipe in RECIPE_CATALOG.values()),
                         dict.fromkeys(range(1, 6), 72 * 9))
        assets = Counter(recipe.visual()["asset"] for recipe in RECIPE_CATALOG.values())
        self.assertEqual(assets, {pair.replace(".", "_"): 45 for pair in RECIPE_PAIRS})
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
                         {item for item, recipe in RECIPE_CATALOG.items() if recipe.origin == "smith"})
        self.assertTrue(set(STARTER_EQUIPMENT) <= set(choices))
