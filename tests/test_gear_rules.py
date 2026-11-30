import unittest
from copy import deepcopy
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import patch

from hero_remote.campaign import Campaign, Quest
from hero_remote.enemy_tags import ENEMY_TAGS, TAG_NAMES
from hero_remote.gear_rules import RULE_VALUES, RuleContext, rule_bonus
from hero_remote.shared_world import SharedWorld
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import DAYLIGHT_TICKS, ENEMIES, Actor


class GearRulesTest(unittest.TestCase):
    def test_tags_cover_every_enemy_and_define_both_cases(self):
        self.assertEqual(set(ENEMY_TAGS), set(ENEMIES))
        self.assertTrue(all(tags and set(tags) <= TAG_NAMES.keys() for tags in ENEMY_TAGS.values()))
        self.assertTrue(all(set(names) == {"nom", "gen"} and all(names.values()) for names in TAG_NAMES.values()))
        self.assertEqual(ENEMY_TAGS["dungeon"][0], "undead")

    def test_contextual_rules_apply_to_each_slots_stats(self):
        empty = dict(damage=0, armor=0, bonus=0, healing=0)
        cases = (
            ("on_quest", "main_hand", RuleContext(on_quest=True), {"damage": 1, "bonus": 1}),
            ("in_place", "off_hand", RuleContext(location="sea_pier"), {"armor": 2, "bonus": 2}),
            ("in_place", "outfit", RuleContext(destination="trade_port"), {"armor": 2, "bonus": 2}),
            ("at_night", "accessory", RuleContext(at_night=True), {"bonus": 1}),
        )
        for rule, slot, context, expected in cases:
            with self.subTest(rule=rule, slot=slot, context=context):
                item = dict(slot=slot, rule=rule)
                self.assertEqual(rule_bonus(item, context), {**empty, **expected})
                self.assertEqual(rule_bonus(item, RuleContext()), empty)
        self.assertEqual(rule_bonus({"slot": "main_hand"}, RuleContext(on_quest=True)), empty)

    def test_target_tags_match_a_rule_once(self):
        shield = {"slot": "off_hand", "rule": "vs_tag", "tags": ("undead", "construct", "bureaucrat")}
        for enemy_kind, damage in (("dungeon", 2), ("seal_guard", 2), ("boar", 0), (None, 0)):
            with self.subTest(enemy_kind=enemy_kind):
                self.assertEqual(rule_bonus(shield, RuleContext(enemy_kind=enemy_kind)),
                                 dict(damage=damage, armor=0, bonus=0, healing=0))

    def test_guard_and_healing_are_conditional_and_sturdy_is_passive(self):
        guard = {"slot": "off_hand", "rule": "when_guarding"}
        robe = {"slot": "outfit", "rule": "wounded_heal"}
        sturdy = {"slot": "outfit", "rule": "sturdy"}
        empty = dict(damage=0, armor=0, bonus=0, healing=0)
        wounded = RuleContext(hp=49, max_hp=100)
        self.assertEqual(rule_bonus(guard, RuleContext(guarding=True)), {**empty, "armor": 2})
        self.assertEqual(rule_bonus(guard, wounded), empty)
        self.assertEqual(rule_bonus(robe, wounded), {**empty, "healing": 2})
        self.assertEqual(rule_bonus(robe, replace(wounded, hp=50)), empty)
        self.assertEqual(rule_bonus(sturdy, wounded), empty)
        self.assertEqual(RULE_VALUES["sturdy"], {"durability_multiplier": 1.5, "repair_discount": 0.25})

    def test_campaign_updates_quest_and_port_bonuses_with_context(self):
        campaign = Campaign(42)
        campaign._equip_upgrade("sword.slash.guild.2", rarity="green", property_ids=("guild",))
        campaign._equip_upgrade("door.guard.port.1", rarity="green", property_ids=("port",))
        self.assertEqual((campaign.world.hero.damage, campaign.world.hero.armor), (11, 2))
        campaign.quest = Quest("test", "field", "accepted", 1)
        campaign._move("trade_port")
        self.assertTrue(campaign.travel)
        campaign.world.paused = True
        campaign.advance(0)
        hero = campaign.world.hero
        self.assertEqual((hero.damage, hero.armor), (12, 4))
        self.assertEqual(hero.skill_bonuses, {"strike": 2, "defend": 3})
        rows = campaign.snapshot()["equipment_details"]
        self.assertTrue(rows["main_hand"]["special_properties"][0]["active"])
        self.assertTrue(rows["off_hand"]["special_properties"][0]["active"])

        campaign.quest.status = "rewarded"
        campaign.journey = campaign.travel = None
        campaign.advance(0)
        self.assertEqual((hero.damage, hero.armor, hero.skill_bonuses), (11, 2, {"strike": 1, "defend": 1}))

    def test_shared_phase_restore_refreshes_night_rule(self):
        campaign = Campaign(42)
        campaign._equip_upgrade("sword.slash.tavern.1", rarity="green", property_ids=("tavern",))
        restored = load_campaign(dump_campaign(campaign))
        self.assertEqual(restored.world.hero.damage, 10)
        realm = SharedWorld()
        realm.attach("owner", SimpleNamespace(campaign=restored),
                     saved={"roster": True, "tick": DAYLIGHT_TICKS})
        realm.bind()
        self.assertEqual(restored.world.hero.damage, 11)
        self.assertTrue(restored.snapshot()["equipment_details"]["main_hand"]["special_properties"][0]["active"])

    def test_round_applies_target_bonus_once_per_item_and_guard_on_failed_escape(self):
        campaign = Campaign(42)
        campaign._equip_upgrade("door.guard.archive.3", rarity="green", property_ids=("archive",))
        campaign._equip_upgrade("medallion.trinket.temple.1", rarity="green", property_ids=("temple",))
        world = campaign.world
        hero = world.hero
        self.assertEqual(world.gear.vs_kind["seal_guard"], 2)
        enemy = Actor("test", "seal_guard", 100, 100, 18)
        beast = replace(enemy, kind="boar")
        self.assertEqual(world.attack_damage(hero, enemy, "attack") - world.attack_damage(hero, beast, "attack"), 2)
        campaign._equip_upgrade("robe.cloth.archive.1", rarity="green", property_ids=("archive",))
        self.assertEqual(world.gear.vs_kind["seal_guard"], 4)
        self.assertEqual(deepcopy(world).gear, world.gear)
        self.assertNotIn("gear", dump_campaign(campaign)["world"])
        self.assertEqual(load_campaign(dump_campaign(campaign)).world.gear, world.gear)

        enemy_id = world.start_combat("dungeon", stats=(100, 18))
        fight = world.combat
        enemy = world.actors[enemy_id]
        for action in ("defend", "flee"):
            with self.subTest(action=action):
                damage_without_gear_guard = world.attack_damage(enemy, hero, "attack", defending=action == "defend")
                fight.choices = {"hero": action, enemy.actor_id: "attack"}
                with patch.object(world.rng, "random", return_value=.99):
                    world._resolve_round(0)
                event = next(event for event in reversed(world.events) if event.kind == "round_resolved")
                self.assertEqual(event.details["damage"]["hero"], damage_without_gear_guard - 2)

    def test_low_health_gear_extends_healing_but_never_creates_it(self):
        campaign = Campaign(42)
        campaign._equip_upgrade("robe.cloth.hospital.1", rarity="green", property_ids=("hospital",))
        world = campaign.world
        hero = world.hero
        hero.hp = 50
        self.assertEqual(world.potion_health(hero), 5)
        hero.hp = 49
        self.assertEqual(world.restore_health(hero, amount=0), 0)
        self.assertTrue(world.drink_potion(hero))
        self.assertEqual(hero.hp, 56)

    def test_ledger_quality_controls_actual_armor_and_random_properties(self):
        item = "ledger.heavy.archive.3"
        rarities = ("gray", "white", "green", "blue", "purple", "gold")
        campaign = Campaign(42)
        campaign.backpack.clear()
        for rarity in rarities:
            self.assertTrue(campaign._add_pack_item(item, rarity=rarity))
        rows = campaign.snapshot()["inventory"]
        self.assertEqual([len(row["special_properties"]) for row in rows], [0, 0, 1, 2, 3, 4])
        self.assertEqual([row["armor"] for row in rows], [3, 4, 5, 6, 7, 9])
        self.assertTrue(all(len({prop["id"] for prop in row["special_properties"]}) == len(row["special_properties"])
                            for row in rows))
        self.assertTrue(campaign._add_pack_item(item, rarity="gold"))
        self.assertNotEqual(campaign.backpack[-1].property_ids, campaign.backpack[-2].property_ids)
        restored = load_campaign(dump_campaign(campaign))
        self.assertEqual(restored.backpack, campaign.backpack)
        saved_properties = {stack.uid: stack.property_ids for stack in restored.backpack}
        restored._consider_gear("outfit")
        worn = restored._worn_stack("outfit")
        self.assertEqual(worn.property_ids, saved_properties[worn.uid])

        campaign._equip_upgrade(item, rarity="white", property_ids=("archive",))
        self.assertEqual(campaign._equipped_details()["outfit"]["special_properties"], [])
        self.assertEqual(campaign.world.hero.armor, 5)
        self.assertFalse(campaign.world.gear.vs_kind)
        campaign._equip_upgrade(item, rarity="blue", property_ids=("archive", "temple"))
        self.assertEqual(campaign.world.hero.armor, 7)
        self.assertEqual((campaign.world.gear.vs_kind["seal_guard"], campaign.world.gear.guard), (2, 2))

    def test_stowed_shield_stops_its_rule_and_card_reports_inactive(self):
        campaign = Campaign(42)
        campaign._equip_upgrade("door.guard.archive.3", rarity="green", property_ids=("archive",))
        world = campaign.world
        world.start_combat("dungeon")
        self.assertTrue(campaign._equipped_details()["off_hand"]["special_properties"][0]["active"])
        campaign._equip_upgrade("scythe.polearm.forest.1")
        self.assertFalse(campaign._equipped_details()["off_hand"]["special_properties"][0]["active"])
        self.assertNotIn("dungeon", world.gear.vs_kind)

    def test_sturdy_repair_quotes_match_full_and_partial_repairs(self):
        campaign = Campaign(42)
        campaign._equip_upgrade("sword.slash.smith.1", rarity="green", property_ids=("smith",))
        campaign._set_durability("main_hand", 18)
        self.assertEqual(campaign.snapshot()["durability"]["main_hand"], {"current": 18, "max": 48})
        hero = campaign.world.hero
        hero.gold = 20
        self.assertEqual(campaign._repair_quote("main_hand")[2], 12)
        campaign._repair_gear(["main_hand"])
        self.assertEqual((hero.gold, campaign.durability["main_hand"]), (8, 48))
        campaign._set_durability("main_hand", 18)
        hero.gold = 2
        campaign._repair_gear(["main_hand"])
        self.assertEqual((hero.gold, campaign.durability["main_hand"]), (0, 23))
        campaign._set_durability("main_hand", 44)
        campaign.minds["hero"].trust = 100
        self.assertIn("mend_gear", campaign._sign_effects("positive"))
        self.assertEqual(campaign._apply_sign_effect("mend_gear")["amount"], 4)
        self.assertEqual(campaign.durability["main_hand"], 48)
