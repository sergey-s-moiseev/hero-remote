import json
import unittest
from unittest.mock import patch

from hero_remote.campaign import ADVENTURERS, Campaign, Quest
from hero_remote.equipment import RECIPE_CATALOG
from hero_remote.gear_rules import RuleContext
from hero_remote.inventory import SLOTS, Stack, acceptable, contextual_rating, gear_allowed, gear_price
from hero_remote.narrative import scene_for, template
from hero_remote.solo_adventures import independent_campaign
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import DAY_CYCLE_TICKS, DAYLIGHT_TICKS, TICK_SECONDS


class GearAttachmentTest(unittest.TestCase):
    def test_hero_replaces_favorite_wings_with_more_than_twice_the_rating(self):
        campaign = Campaign(19)
        wings = "krylya.cloak.forest.5"
        upgrade = "skatert.cloak.port.4"
        campaign._equip_upgrade(wings, rarity="green")
        uid = campaign.equipment_uid["back"]
        campaign._affection()[uid] = 30
        score = campaign._gear_rating(wings, "green", campaign.durability["back"])[0]
        self.assertGreater(campaign._gear_rating(upgrade, "purple", None)[0], 2 * score)

        self.assertTrue(campaign._equip_acquired_gear(upgrade, rarity="purple", acquisition="loot"))
        self.assertEqual(campaign.equipment["back"], upgrade)
        self.assertIn(uid, {stack.uid for stack in campaign.backpack})
        event = next(row for row in reversed(campaign.world.events) if row.kind == "gear_choice")
        self.assertEqual(event.details["reason"], "stronger")
        self.assertEqual(event.details["item_scene"]["outcome"], "item_replaced")

        campaign = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        [old] = campaign._spare_gear()
        gold = campaign.world.hero.gold
        campaign._sell_spares([old])
        self.assertFalse(any(stack.uid == uid for stack in campaign.backpack))
        self.assertIsNone(campaign.keepsake_uid)
        self.assertEqual(campaign.world.hero.gold, gold + gear_price(old))

    def test_stronger_cloak_clears_sale_protection_on_current_and_legacy_keepsakes(self):
        for legacy in (False, True):
            with self.subTest(legacy=legacy):
                campaign = Campaign(19)
                campaign._add_pack_item("krylya.cloak.forest.5", rarity="green")
                old = campaign.backpack[-1]
                campaign._worn_uids.add(old.uid)
                campaign._affection()[old.uid] = 30
                campaign.keepsake_uid = old.uid
                self.assertTrue(campaign._equip_acquired_gear("skatert.cloak.port.4", rarity="purple"))
                if legacy:
                    saved = dump_campaign(campaign)
                    saved["keepsake_uid"] = old.uid
                    campaign = load_campaign(json.loads(json.dumps(saved)))

                self.assertIsNone(campaign.keepsake_uid)
                [old] = campaign._spare_gear()
                self.assertFalse(campaign._inventory_entry(old)["keepsake"])
                campaign._sell_spares([old])
                self.assertFalse(any(stack.uid == old.uid for stack in campaign.backpack))
                self.assertIsNone(campaign.keepsake_uid)

    def test_equip_wings_from_pack_while_waiting_in_guild(self):
        wings = "krylya.cloak.forest.5"
        for keepsake in (False, True):
            with self.subTest(keepsake=keepsake):
                host = Campaign(19)
                campaign = independent_campaign(host, "party_vara", ADVENTURERS["party_vara"])
                campaign._add_pack_item(wings, durability=29, rarity="green", scars=("semen_patch",))
                uid = campaign.backpack[-1].uid
                if keepsake:
                    campaign.keepsake_uid = uid
                    self.assertNotIn(campaign.backpack[-1], campaign._spare_gear())
                restored = load_campaign(json.loads(json.dumps(dump_campaign(host))))
                campaign = restored.solo_worlds["party_vara"]
                campaign.world.set_paused(False, 0)
                campaign.advance(TICK_SECONDS, guild_wait_target="guild_board")
                self.assertEqual(campaign.equipment["back"], wings)
                self.assertEqual(campaign.equipment_uid["back"], uid)
                self.assertEqual(campaign.durability["back"], 29)
                self.assertEqual(campaign.equipment_scars["back"], ("semen_patch",))
                self.assertIsNone(campaign.keepsake_uid)
                self.assertFalse(any(stack.item == wings for stack in campaign.backpack))

    def recipe(self, rule, slot):
        return next(item for item, recipe in RECIPE_CATALOG.items() if recipe.rule == rule and recipe.slot == slot)

    def test_contextual_rating_and_inclusive_band(self):
        item = self.recipe("on_quest", "main_hand")
        base, quality = contextual_rating(item, "blue")
        self.assertEqual(contextual_rating(item, "blue", context=RuleContext(on_quest=True), property_ids=("guild", "smith")),
                         (base + 1.5, quality))
        self.assertEqual(acceptable({7: 25, 3: 23, 1: 22.5, 4: 25}), (4, 7, 3))
        self.assertEqual(acceptable({2: 4, 1: 3}), (2, 1))

    def test_gear_has_stable_uids_across_replacement_and_save(self):
        campaign = Campaign(19, solo_adventurer=True)
        starter_uid = campaign.equipment_uid["outfit"]
        campaign._equip_upgrade("fine_outfit")
        equipped_uid = campaign.equipment_uid["outfit"]
        self.assertGreater(equipped_uid, starter_uid)
        starter = next(stack for stack in campaign.backpack if stack.item == "starter_outfit")
        self.assertEqual(starter.uid, starter_uid)
        campaign._apply_sign_effect("gift_gear")
        gift_uid = campaign.backpack[-1].uid
        self.assertGreater(gift_uid, equipped_uid)
        data = json.loads(json.dumps(dump_campaign(campaign)))
        reloaded = load_campaign(data)
        self.assertEqual(reloaded.equipment_uid, campaign.equipment_uid)
        self.assertEqual(reloaded.backpack, campaign.backpack)
        self.assertEqual(reloaded.next_item_uid, campaign.next_item_uid)

        for key in ("next_item_uid", "equipment_uid"):
            del data[key]
        for stack in data["backpack"]:
            del stack["uid"]
        legacy = load_campaign(data)
        uids = list(legacy.equipment_uid.values()) + [stack.uid for stack in legacy.backpack if stack.uid]
        self.assertEqual(len(set(uids)), 5)
        self.assertGreater(legacy.next_item_uid, max(uids))

    def test_higher_rating_outweighs_attachment_without_provider_call(self):
        campaign = Campaign(19, solo_adventurer=True)
        item = self.recipe("on_quest", "outfit")
        campaign._equip_upgrade(item)
        current_uid = campaign.equipment_uid["outfit"]
        campaign.affection["hero"][current_uid] = 30
        campaign._add_pack_item(item, rarity="green")
        backup = campaign.backpack[-1]

        with patch.object(campaign, "decide") as decide:
            self.assertTrue(campaign._consider_gear("outfit"))
            decide.assert_not_called()
        self.assertEqual(campaign.equipment_uid["outfit"], backup.uid)
        self.assertEqual(campaign.world.events[-1].details["reason"], "stronger")
        self.assertFalse(campaign._consider_gear("outfit"))

    def test_active_item_bonus_can_make_the_hero_switch(self):
        campaign = Campaign(19)
        campaign.location = "forest"
        daytime = "wet_towel.cloth.guild.1"
        nighttime = "wet_towel.cloth.tavern.1"
        campaign._equip_upgrade(daytime, rarity="green", property_ids=("guild",))
        campaign._add_pack_item(nighttime, rarity="green", property_ids=("tavern",))
        self.assertFalse(campaign._consider_gear("outfit"))
        campaign.world.tick = DAYLIGHT_TICKS
        self.assertTrue(campaign._equip_spare())
        self.assertEqual(campaign.equipment["outfit"], nighttime)
        self.assertEqual(campaign.world.events[-1].details["reason"], "rule_applies")

    def test_taste_starts_affection_a_full_day_in_pack_decays_and_omens_do_not_repeat(self):
        campaign = Campaign(19)
        item = self.recipe("on_quest", "outfit")
        recipe = RECIPE_CATALOG[item]
        campaign.taste["hero"] = {recipe.origin: 1}
        campaign.world.tick = DAY_CYCLE_TICKS - 3
        campaign._add_pack_item(item, acquisition="loot")
        stack = campaign.backpack[-1]
        self.assertEqual(campaign.affection["hero"][stack.uid], 4)
        start = campaign.world.tick
        campaign.world.tick = start + DAY_CYCLE_TICKS - 1
        campaign._pack_age(start)
        self.assertEqual(campaign.affection["hero"][stack.uid], 4)
        campaign.world.tick += 1
        campaign._pack_age(campaign.world.tick - 1)
        self.assertEqual(campaign.affection["hero"][stack.uid], 3)

        campaign._observe_item_omen()
        campaign._observe_item_omen()
        self.assertEqual(len([event for event in campaign.world.events if event.kind == "item_omen"]), 3)
        reloaded = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        self.assertEqual(reloaded.affection, campaign.affection)
        self.assertEqual(reloaded.taste, campaign.taste)
        self.assertEqual(reloaded._item_omens, campaign._item_omens)

    def test_keepsake_leaves_only_one_and_is_sold_to_make_room_for_an_upgrade(self):
        campaign = Campaign(19)
        campaign.world.hero.specialization = "class_knight"
        campaign._equip_upgrade("long_sword.5.4")
        campaign._equip_upgrade("full_plate.5.4")
        weapon_uid = campaign.equipment_uid["main_hand"]
        armor_uid = campaign.equipment_uid["outfit"]
        campaign._affection().update({weapon_uid: 27, armor_uid: 16})
        campaign.world.hero.specialization = "class_mage"
        campaign._stow_incompatible_gear()
        keepsake = next(stack for stack in campaign.backpack if stack.uid == weapon_uid)
        campaign._sell_spares(campaign._spare_gear())
        self.assertEqual(campaign.keepsake_uid, weapon_uid)
        self.assertTrue(campaign._inventory_entry(keepsake)["keepsake"])
        self.assertNotIn(armor_uid, campaign.affection["hero"])
        self.assertEqual(campaign._spare_gear(), [])
        campaign = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        campaign.backpack.extend(Stack("junk", quantity=5) for _ in range(SLOTS - len(campaign.backpack)))
        campaign.location = "forest"
        item = max((key for key, recipe in RECIPE_CATALOG.items() if recipe.slot == "main_hand" and recipe.ammo is None
                    and not recipe.two_handed and gear_allowed(key, "class_mage")),
                   key=lambda key: contextual_rating(key, "gold"))
        campaign._set_durability("main_hand", 0)
        campaign._equip_upgrade("rolling_pin")
        campaign.loot["forest"] = [{"item": item, "rarity": "gold"}]
        gold_before = campaign.world.hero.gold
        self.assertTrue(campaign._collect_loot())
        self.assertIsNone(campaign.keepsake_uid)
        self.assertEqual(campaign.world.hero.gold, gold_before + gear_price(keepsake))
        sold = next(event for event in campaign.world.events if event.kind == "keepsake_sold")
        self.assertIn("продан", template(sold).casefold())

    def test_winning_with_an_active_rule_updates_taste_affection_and_memory(self):
        campaign = Campaign(19)
        item = self.recipe("on_quest", "main_hand")
        campaign._equip_upgrade(item, rarity="green", property_ids=("guild",))
        uid = campaign.equipment_uid["main_hand"]
        campaign.quest = Quest(1, "forest", "accepted")
        event = campaign.world.record("round_resolved", "hero", encounter_id=1, escaped=[],
                                      choices={"hero": "attack"}, damage={"forest-1": 1})
        campaign._observe_gear_rules(event, "forest")
        before = campaign._item_taste().get(RECIPE_CATALOG[item].origin, 0)
        campaign._learn_item_outcome(True, "forest")
        self.assertEqual(campaign.affection["hero"][uid], 4)
        self.assertAlmostEqual(campaign._item_taste()[RECIPE_CATALOG[item].origin], before + .02)
        self.assertTrue(any(memory.outcome == "item_rule_helped" and "forest" in memory.tags
                            for memory in campaign.minds["hero"].important))
        scene = scene_for(campaign.world.events[-1])
        self.assertTrue(scene.curated)
        self.assertIn("выигранном бою", scene.fact)
