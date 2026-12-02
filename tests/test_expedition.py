"""Regressions for expedition rewards, saved quests, companions and equipment."""
import json
import unittest
from collections import Counter

from hero_remote.campaign import ADVENTURERS, CORPSE_TICKS, Campaign, Quest, Travel
from hero_remote.campaign_map import DUNGEON
from hero_remote.decisions import Traits
from hero_remote.equipment import CATALOG, RECIPE_CATALOG
from hero_remote.inventory import MAX_DURABILITY, RARITY_RANK, RARITY_ROLLS, Stack, count, roll_rarity
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import DAYLIGHT_TICKS, ROUND_TICKS, TICK_SECONDS


def reload_campaign(campaign):
    return load_campaign(json.loads(json.dumps(dump_campaign(campaign))))


class ExpeditionTest(unittest.TestCase):
    def test_group_finishes_other_contract_and_clears_archives_in_same_delve(self):
        campaign = Campaign(42)
        campaign.party = ["party_klim"]
        campaign.quest = Quest(1, "cistern", "objective_complete", 9, companions=tuple(campaign.party))
        campaign.side_quest = Quest("dungeon_seal", "reliquary", "accepted", 9)
        campaign.delve_level, campaign.delve_id, campaign.layout_id = 5, 1, 1
        campaign.location = "cistern"
        campaign.occupancies["cistern"] = "cleared"
        world = campaign.world
        world.hero.level = 9
        world.hero.hp, world.hero.max_hp = 140, 140
        world.hero.specialization = "class_knight"
        campaign._equip_upgrade("long_sword.5.4", rarity="gold")
        campaign._equip_upgrade("full_plate.5.1", rarity="gold")
        world.hero.guild_training = 3
        world.hero.aptitudes["brawn"] = 9
        world.hero.potions = 0
        campaign.backpack.clear()
        campaign = reload_campaign(campaign)
        campaign.world.set_paused(False, 0)
        for tick in range(1, DAYLIGHT_TICKS):
            campaign.advance(tick * TICK_SECONDS)
            if campaign.travel and campaign.travel.destination == "dungeon_entry":
                break

        self.assertEqual(campaign.location, "dungeon_landing")
        self.assertIsNotNone(campaign.travel)
        self.assertEqual(campaign.travel.destination, "dungeon_entry")
        self.assertEqual(campaign.delve_id, 1)
        self.assertEqual(campaign.party, ["party_klim"])
        self.assertEqual(campaign.quest.status, "objective_complete")
        self.assertEqual(campaign.side_quest.status, "objective_complete")
        self.assertFalse(any(campaign._room_remaining(room) for room in DUNGEON))

    def test_group_retreats_when_next_archive_fight_is_too_costly(self):
        campaign = Campaign()
        campaign.party = ["party_klim"]
        campaign.quest = Quest(1, "cistern", "objective_complete")
        campaign.delve_level = 5
        campaign.location = "reliquary"
        hero = campaign.world.hero
        hero.hp = campaign._retreat_hp() + 1
        hero.potions = 0
        campaign.backpack.clear()

        campaign._outside(0)

        self.assertTrue(campaign.retreating)
        self.assertIsNone(campaign.world.combat)
        self.assertEqual(campaign.quest.status, "objective_complete")
        campaign._outside(0)
        self.assertIsNotNone(campaign.travel)

    def test_group_keeps_fighting_in_archives_at_night(self):
        campaign = Campaign()
        campaign.party = ["party_klim"]
        campaign.quest = Quest(1, "cistern", "objective_complete")
        campaign.side_quest = Quest("dungeon_seal", "reliquary", "accepted")
        campaign.delve_level = 5
        campaign.location = "reliquary"
        campaign.world.tick = DAYLIGHT_TICKS

        campaign.advance(TICK_SECONDS)

        self.assertFalse(campaign.retreating)
        self.assertIsNotNone(campaign.world.combat)
        self.assertIsNone(campaign.travel)
        self.assertEqual(campaign.side_quest.status, "accepted")

    def test_curious_hero_collects_supplies_and_rare_gear_with_room_in_pack(self):
        campaign = Campaign(42)
        campaign.minds["hero"].traits = Traits(curiosity=100, greed=0)
        campaign.backpack.clear()
        campaign.world.hero.potions = 0
        campaign.location = "forest"
        campaign.loot["forest"] = ["junk", "potion", {"item": "rolling_pin", "rarity": "blue"}]

        for _ in range(3):
            self.assertTrue(campaign._collect_loot())

        self.assertEqual(count(campaign.backpack, "junk"), 1)
        self.assertEqual(count(campaign.backpack, "potion"), 1)
        self.assertEqual(campaign.world.hero.potions, 1)
        self.assertEqual(campaign.equipment_rarity["main_hand"], "blue")

    def test_retreat_saves_potion_and_keeps_recovery_available(self):
        campaign = Campaign(42)
        campaign.location = "forest"
        campaign.retreating = True
        world = campaign.world
        world.hero.hp = 45

        campaign._outside(0)

        self.assertEqual(count(campaign.backpack, "potion"), 1)
        self.assertEqual(world.hero.hp, 45)
        self.assertTrue(world.can_restore_health(world.hero))
        self.assertEqual(campaign.travel.destination, "square")
        self.assertTrue(campaign.travel.journey)

    def test_chest_disguise_and_result_survive_reload(self):
        for seed, result in ((0, "open"), (3, "revealed")):
            with self.subTest(result=result):
                campaign = Campaign(seed)
                campaign.delve_id = 1
                campaign.world.hero.level = 5
                campaign.travel = Travel("archive", "pantry", 0, 1)
                campaign._arrive()
                campaign.occupancies["pantry"] = "cleared"
                self.assertEqual(campaign.snapshot()["chests"], [{"location": "pantry", "open": False}])
                self.assertFalse(campaign.loot)
                campaign = reload_campaign(campaign)
                campaign.world.set_paused(False, 0)
                campaign.world.tick = 6
                self.assertTrue(campaign._check_chest(1.5))
                self.assertEqual(campaign.snapshot()["chest_visit"]["phase"], "approach")
                self.assertFalse(campaign.loot)
                campaign = reload_campaign(campaign)
                campaign.world.set_paused(False, 1.5)
                campaign.world.tick = campaign.chests["pantry"]["approach_until"]
                self.assertTrue(campaign._check_chest(4))
                self.assertEqual(campaign.chests["pantry"]["state"], result)
                if result == "open":
                    self.assertIsNone(campaign.world.combat)
                    equipment, *supplies = campaign.loot["pantry"]
                    self.assertEqual(RECIPE_CATALOG[equipment["item"]].base, "door")
                    self.assertGreaterEqual(RARITY_RANK[equipment["rarity"]], RARITY_RANK["blue"])
                    self.assertEqual(supplies, ["junk", "potion"])
                else:
                    self.assertEqual(campaign.snapshot()["chests"], [])
                    self.assertTrue(campaign.world.combat.enemy_id.startswith("mimic-"))
                    self.assertFalse(campaign.loot)
                restored = reload_campaign(campaign)
                restored.world.tick += 20
                self.assertFalse(restored._check_chest(9))
                self.assertEqual(restored.loot, campaign.loot)

    def test_equipping_dropped_weapon_reserves_space_and_keeps_actual_condition(self):
        campaign = Campaign(42)
        campaign.location = "forest"
        campaign.backpack = [Stack("junk", 5) for _ in range(8)]
        campaign.durability["main_hand"] = 12
        uid = campaign.equipment_uid["main_hand"]
        weapon = "long_sword.3.0"
        campaign.loot["forest"] = [{"item": weapon, "rarity": "white"}, "junk"]
        self.assertTrue(campaign._collect_loot())
        self.assertEqual(campaign.equipment["main_hand"], weapon)
        self.assertEqual(campaign.world.hero.damage, 11)
        self.assertEqual(len(campaign.backpack), 8)
        self.assertEqual(campaign.backpack[-1], Stack("rolling_pin", durability=12, rarity="white", uid=uid))
        self.assertEqual([event.kind for event in campaign.world.events][-4:],
                         ["loot_discarded", "loot", "equipped", "gear_choice"])

    def test_chest_waits_until_room_is_clear_and_then_always_opens(self):
        campaign = Campaign()
        campaign.location = "pantry"
        campaign.delve_level = 4
        campaign.chests["pantry"] = {"state": "closed", "noticed_tick": 0}
        campaign.world.tick = 50
        self.assertFalse(campaign._check_chest(12.5))
        self.assertEqual(campaign.chests["pantry"]["state"], "closed")
        campaign.occupancies["pantry"] = "cleared"
        campaign.world.hero.hp = 10
        campaign.world.hero.potions = 0
        campaign.backpack.clear()
        campaign._outside(12.5)
        self.assertEqual(campaign.snapshot()["chest_visit"]["phase"], "approach")
        self.assertIsNone(campaign.travel)

    def test_companions_join_once_and_continue_after_save(self):
        campaign = Campaign(0)
        campaign.world.hero.trips = 3
        campaign.world.hero.gold = 60
        campaign.location = "guild_board"
        campaign.quest = Quest(1, "boss_room", "accepted")
        self.assertTrue(campaign._check_party())
        self.assertEqual(len(campaign.party), 2)
        campaign.location = "field"
        campaign._start_combat("training", 0)
        campaign._combat_choices(0)
        resumed = reload_campaign(campaign)
        self.assertEqual(resumed.party, campaign.party)
        self.assertFalse(resumed.world.combat.assistance)
        resumed.world.set_paused(False, 0)
        for tick in range(1, ROUND_TICKS + 1):
            resumed.advance(tick * TICK_SECONDS)
        combat = next(event for event in resumed.world.events if event.kind == "round_resolved")
        self.assertEqual(set(combat.details["assistance"]), set(resumed.party))
        resumed._finish_trip()
        self.assertFalse(resumed.party)
        self.assertEqual({member["id"] for member in resumed.snapshot()["guild_adventurers"]}, set(ADVENTURERS))

    def test_blacksmith_repairs_and_barter_transfers_items(self):
        campaign = Campaign(0)
        campaign.location = "smithy"
        campaign.durability["main_hand"] = 1
        campaign._wear_gear("attack", {"training-1": 4})
        campaign = reload_campaign(campaign)
        campaign.npc_jobs["blacksmith"] = "work"
        self.assertIsNone(campaign.equipment["main_hand"])
        self.assertEqual(count(campaign.backpack, "rolling_pin"), 0)
        self.assertEqual(campaign.world.hero.damage, 4)
        self.assertTrue(campaign._smith())
        self.assertEqual(campaign.durability["main_hand"], MAX_DURABILITY["main_hand"])
        self.assertEqual(campaign.world.hero.gold, 14)
        self.assertEqual(campaign.world.hero.damage, 8)
        campaign.durability["main_hand"] = 14
        self.assertTrue(campaign._smith())
        self.assertEqual(campaign.durability["main_hand"], MAX_DURABILITY["main_hand"])
        self.assertEqual(campaign.world.hero.gold, 5)

        campaign.location = "guild_board"
        campaign.backpack = [Stack("guard_outfit", durability=40)]
        campaign.world.hero.potions = 0
        self.assertTrue(campaign._guild_trade())
        resumed = reload_campaign(campaign)
        self.assertEqual(resumed.world.hero.gold, 5)
        self.assertEqual(resumed.world.hero.potions, count(resumed.backpack, "potion"))
        self.assertEqual(count(resumed.backpack, "guard_outfit"), 0)
        partner = resumed.adventurer_stock["party_taya"]
        self.assertEqual(partner["gear"]["outfit"]["item"], "guard_outfit")
        self.assertEqual(partner["potions"], 0)

    def test_armor_break_loses_bonus_and_uses_intact_spare_with_saved_condition(self):
        campaign = Campaign()
        campaign._equip_upgrade("guard_outfit")
        self.assertEqual(campaign.world.hero.armor, 5)
        campaign.backpack[0] = Stack("fine_outfit", durability=21)
        campaign.durability["outfit"] = 1
        campaign._wear_gear("defend", {"hero": 3})
        self.assertIsNone(campaign.equipment["outfit"])
        self.assertEqual(campaign.world.hero.armor, 1)
        self.assertEqual(count(campaign.backpack, "guard_outfit"), 0)
        self.assertTrue(campaign._equip_spare())
        self.assertEqual(campaign.equipment["outfit"], "fine_outfit")
        self.assertEqual(campaign.durability["outfit"], 21)
        self.assertEqual(campaign.world.hero.armor, 3)

    def test_rarity_odds_rise_with_enemy_level_and_skill_bonuses_follow_the_item(self):
        low = Counter(roll_rarity(roll, 1) for roll in range(RARITY_ROLLS))
        high = Counter(roll_rarity(roll, 5) for roll in range(RARITY_ROLLS))
        self.assertEqual(low["gold"], 2)
        self.assertEqual(high["gold"], 10)
        for rarity in ("green", "blue", "purple", "gold"):
            self.assertGreater(high[rarity], low[rarity])

        campaign = Campaign()
        campaign._equip_upgrade("rolling_pin", rarity="gold")
        restored = reload_campaign(campaign)
        restored.world.set_paused(False, 0)
        self.assertEqual(restored.snapshot()["equipment_rarity"]["main_hand"], "gold")
        world = restored.world
        target = world.start_combat("training")
        self.assertTrue(world.submit("hero", world.combat_token("hero"), "attack", 0))
        for tick in range(1, ROUND_TICKS + 1):
            world.advance(tick * TICK_SECONDS)
        self.assertEqual(world.status_effects["mood"].effect_id, "gear_pride")
        self.assertEqual(world.events[-1].details["damage"][target], 19)
        restored._set_durability("main_hand", 0)
        self.assertNotIn("attack", world.hero.skill_bonuses)

    def test_quest_tracker_distinguishes_active_and_rewarded(self):
        campaign = Campaign()
        campaign.world.hero.level = 5
        campaign.quest = Quest(4, "boss_room", "accepted", 5)
        campaign.side_quest = Quest("dungeon_seal", "reliquary", "accepted", 5)
        self.assertEqual(len(campaign.snapshot()["quests"]), 2)
        campaign._complete_quest(campaign.side_quest)
        self.assertEqual(campaign.side_quest.status, "accepted")
        campaign.party = ["party_klim"]
        campaign._complete_quest(campaign.side_quest)
        campaign._guild_quest()
        restored = reload_campaign(campaign)
        self.assertEqual([quest["status"] for quest in restored.snapshot()["quests"]], ["accepted", "rewarded"])
        self.assertEqual(restored.completed_quests, 1)
        self.assertEqual(restored.world.hero.xp, 64)
        self.assertEqual(restored.adventurer_stock["party_klim"]["xp"], 65)

    def test_quests_match_level_and_elites_require_a_balanced_group(self):
        campaign = Campaign()
        campaign.guild_rank = 2
        campaign.world.hero.level = 4
        campaign.quest = Quest(1, "field", "available")
        campaign._guild_quest()
        row = campaign.snapshot()["quest"]
        self.assertEqual(row["level"], 2)
        self.assertEqual(campaign.quest.template, "forest")
        campaign.world.hero.level = 5
        campaign.quest = Quest(2, "boss_room", "accepted")
        campaign.world.hero.gold = 60
        campaign.world.hero.specialization = "class_knight"
        campaign.location = "boss_room"
        campaign._outside(0)
        self.assertIsNone(campaign.world.combat)
        self.assertEqual(campaign.world.events[-1].kind, "group_required")
        campaign.location = "guild_board"
        campaign.retreating = False
        self.assertTrue(campaign._check_party())
        self.assertCountEqual(campaign.party, ["party_klim", "party_taya"])
        campaign.location = "boss_room"
        campaign._outside(0)
        self.assertEqual(campaign.snapshot()["combat"]["rarity"], "legendary")

    def test_defeated_mob_stays_at_encounter_until_active_time_passes(self):
        campaign = Campaign(42)
        campaign.location = "field"
        campaign._start_combat("training", 0)
        enemy_id = campaign.world.combat.enemy_id
        campaign.world.actors[enemy_id].hp = 1
        for tick in range(1, 20):
            campaign.advance(tick * TICK_SECONDS)
            if campaign.corpses:
                break
        corpse = campaign.snapshot()["corpses"][0]
        self.assertEqual(corpse["enemy_id"], enemy_id)
        self.assertEqual(corpse["location"], "field")
        self.assertEqual(corpse["expires_tick"] - campaign.world.tick, CORPSE_TICKS)
        campaign = reload_campaign(campaign)
        campaign.advance(50)
        self.assertEqual(len(campaign.snapshot()["corpses"]), 1)
        campaign.world.set_paused(False, 50)
        for tick in range(CORPSE_TICKS):
            campaign.advance(50 + tick * TICK_SECONDS)
        self.assertEqual(campaign.snapshot()["corpses"], [])


if __name__ == "__main__":
    unittest.main()
