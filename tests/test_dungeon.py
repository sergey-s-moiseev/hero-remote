import json
import unittest
from unittest.mock import patch

from hero_remote.campaign import ADVENTURERS, CELLAR_COMBAT, DANGERS, Campaign, Quest
from hero_remote.campaign_map import DUNGEON, dungeon_plan, next_hop
from hero_remote.progression import CLASS_NAMES
from hero_remote.solo_adventures import independent_campaign
from hero_remote.terrain import _segment_distance
from hero_remote.store import dump_campaign, load_campaign


class DungeonTest(unittest.TestCase):
    def test_cellar_is_more_dangerous_but_below_archive_entry_guard(self):
        campaign = Campaign(42)
        rat = campaign._enemy_visual_stats("cellar_store", "rat")
        self.assertEqual((rat["level"], rat["hp"], rat["attack"]), (3, 22, 2))

        for level in (1, 3, 4, 8, 18, 30):
            campaign.world.hero.level = level
            campaign.delve_level = campaign._expedition_level()
            guard = campaign._enemy_visual_stats("antechamber", "dungeon")
            for room in CELLAR_COMBAT:
                with self.subTest(level=level, room=room):
                    enemy = campaign._enemy_visual_stats(room, DANGERS[room])
                    self.assertEqual(enemy["level"], min(8, max(3, level)))
                    self.assertLess(enemy["hp"], guard["hp"])
                    self.assertLess(enemy["attack"], guard["attack"])
                    self.assertFalse(enemy["elite"])

    def test_portal_locks_group_level_and_packs_across_save(self):
        campaign = Campaign()
        campaign.world.hero.level = 5
        campaign.party = ["party_vara"]
        campaign.adventurer_stock["party_vara"]["level"] = 6
        campaign.location = "dungeon_entry"
        self.assertEqual(campaign._pack_size("antechamber"), 3)
        campaign._move("dungeon_landing")
        surface = campaign.snapshot()
        self.assertIsNone(surface["delve_level"])
        self.assertTrue(surface["travel"]["portal"])
        self.assertFalse(surface["travel"]["path"])
        self.assertFalse(surface["known_map"]["dungeon"]["tiles"])

        campaign._arrive()
        self.assertEqual(campaign.delve_level, 6)
        self.assertEqual(campaign._pack_size("antechamber"), 4)
        campaign.location = "antechamber"
        campaign._remove_room_enemy()
        campaign.world.hero.level = 7
        resumed = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))

        self.assertEqual(resumed.delve_level, 6)
        self.assertEqual(resumed._room_members("antechamber"), ["crawler", "dungeon", "crawler"])
        self.assertEqual(resumed._enemy_level("crawler"), 6)
        resumed._finish_trip()
        self.assertEqual(resumed._room_remaining("antechamber"), 4)

    def test_clearance_objectives_count_every_enemy_that_flees(self):
        for room in ("antechamber", "cistern", "pump_room", "forest"):
            with self.subTest(room=room):
                campaign = Campaign(3)
                campaign.location = room
                campaign.world.hero.level = 5 if room != "forest" else 2
                campaign.delve_level = 6
                quest = Quest(1, room, "accepted")
                if room == "pump_room":
                    campaign.side_quest = quest
                else:
                    campaign.quest = quest
                world = campaign.world
                before = world.hero.xp, world.hero.gold
                enemies = campaign._room_remaining(room)
                self.assertGreater(enemies, 0)
                for remaining in reversed(range(enemies)):
                    campaign._start_combat(campaign._enemy_kind(room), 0)
                    enemy = world.combat.enemy_id
                    world.combat.choices.update({"hero": "defend", enemy: "flee"})
                    with patch.object(world.rng, "random", return_value=0.0):
                        world._resolve_round(1)
                    event = world.events[-1]
                    self.assertEqual(event.details["escaped"], [enemy])
                    campaign._apply_combat_event(event, enemy)
                    self.assertEqual(campaign._room_remaining(room), remaining)
                    self.assertEqual(quest.status, "accepted" if remaining else "objective_complete")
                self.assertEqual((world.hero.xp, world.hero.gold), before)
                self.assertFalse(campaign.corpses)
                self.assertEqual(sum(event.kind == "quest_objective" for event in world.events), 1)

    def test_hero_retreat_does_not_clear_the_pump_room(self):
        campaign = Campaign(3)
        campaign.location = "pump_room"
        campaign.world.hero.level = 6
        campaign.quest = Quest(1, "pump_room", "accepted")
        remaining = campaign._room_remaining("pump_room")
        campaign._start_combat(campaign._enemy_kind("pump_room"), 0)
        world = campaign.world
        enemy = world.combat.enemy_id
        world.combat.choices.update({"hero": "flee", enemy: "defend"})
        with patch.object(world.rng, "random", return_value=0.0):
            world._resolve_round(1)
        campaign._apply_combat_event(world.events[-1], enemy)
        self.assertEqual(campaign.quest.status, "accepted")
        self.assertEqual(campaign._room_remaining("pump_room"), remaining)

    def test_enemy_fleeing_an_unrelated_forest_hunt_does_not_complete_clearance(self):
        campaign = Campaign(3)
        campaign.location = "forest"
        campaign.world.hero.level = 2
        campaign.quest = Quest(1, "field", "accepted")
        campaign._start_combat(campaign._enemy_kind("forest"), 0)
        world = campaign.world
        enemy = world.combat.enemy_id
        world.combat.choices.update({"hero": "defend", enemy: "flee"})
        with patch.object(world.rng, "random", return_value=0.0):
            world._resolve_round(1)
        campaign._apply_combat_event(world.events[-1], enemy)
        self.assertEqual(campaign.occupancies["forest"], "avoided")
        self.assertEqual(campaign.quest.status, "accepted")

    def test_previously_cleared_room_completes_accepted_objective_on_resume(self):
        campaign = Campaign(3)
        campaign.location = "pump_room"
        campaign.world.hero.level = 6
        campaign.delve_level = 6
        campaign.quest = Quest(1, "pump_room", "accepted")
        for _ in range(campaign._room_remaining("pump_room")):
            campaign._remove_room_enemy()
        restored = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        restored._outside(1)
        self.assertEqual(restored.quest.status, "objective_complete")
        self.assertIsNone(restored.world.combat)

    def test_archives_scale_elites_and_bosses_to_the_solo_level(self):
        campaign = Campaign()
        campaign.world.hero.level = 18
        campaign.location = "archive"
        common = campaign._enemy_visual_stats("archive", "crawler")
        boss = campaign._enemy_visual_stats("boss_room", "boss")
        self.assertEqual(common["level"], 18)
        self.assertEqual(boss["level"], 18)
        self.assertTrue(common["elite"])
        self.assertTrue(boss["elite"])
        self.assertGreater(boss["hp"], common["hp"] * 2)
        self.assertGreater(boss["attack"], common["attack"])
        self.assertFalse(campaign._enemy_visual_stats("cellar_store", "rat")["elite"])
        campaign._start_combat("crawler", 0)
        snapshot = campaign.snapshot()
        self.assertTrue(snapshot["combat"]["elite"])
        self.assertFalse(campaign.world.combat.group_required)

    def test_legendary_ward_blocks_solo_damage_and_guard_softens_quake(self):
        campaign = Campaign()
        campaign.location = "boss_room"
        campaign._start_combat("boss", 0)
        world = campaign.world
        boss = world.actors["boss"]
        full_hp = boss.hp
        world.combat.round_id = 4
        world.combat.choices.update(hero="attack", boss="defend")
        world._resolve_round(0)
        self.assertEqual(boss.hp, full_hp)
        self.assertEqual(world.events[-1].details["elite_skill"], "quake")
        solo_damage = world.events[-1].details["damage"]["hero"]

        world.combat.round_id = 8
        world.combat.assistance["party_vara"] = "assist_guard"
        world.combat.choices.update(hero="attack", boss="defend")
        world._resolve_round(0)
        self.assertLess(boss.hp, full_hp)
        self.assertLess(world.events[-1].details["damage"]["hero"], solo_damage)

    def test_hunter_can_interrupt_healing_with_a_shot(self):
        campaign = Campaign()
        campaign.location = "warden_room"
        campaign._start_combat("warden", 0)
        world = campaign.world
        fight = world.combat
        warden = world.actors[fight.enemy_id]
        warden.hp = 40
        fight.round_id = 3
        world._resolve_round(0)
        self.assertGreater(warden.hp, 40)
        self.assertEqual(world.events[-1].details["elite_skill"], "mend")
        before = warden.hp
        fight.round_id = 6
        fight.assistance["party_lada"] = "assist_shoot"
        world._resolve_round(0)
        self.assertLess(warden.hp, before)
        self.assertEqual(world.events[-1].details["elite_skill"], "mend_interrupted")

    def test_hunter_pet_and_class_loadouts_persist(self):
        campaign = Campaign()
        campaign.party = ["party_lada"]
        loadouts = (
            ("party_lada", "class_trickster", "main_hand", "bow.ranged.forest.2"),
            ("party_klim", "class_healer", "outfit", "robe.cloth.hospital.2"),
            ("party_vara", "class_knight", "off_hand", "shield.guard.smith.2"),
            ("party_miron", "class_knight", "main_hand", "sword.slash.guild.2"),
        )
        for member, specialization, _, item in loadouts:
            solo = independent_campaign(campaign, member, ADVENTURERS[member])
            solo.world.hero.specialization = specialization
            solo._equip_upgrade(item)
        self.assertFalse(campaign._tame_enemy("dungeon"))
        self.assertTrue(campaign._tame_enemy("bat"))
        self.assertFalse(campaign._tame_enemy("rat"))
        restored = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        snapshot = restored.snapshot()
        hunter, = snapshot["party"]
        self.assertEqual(hunter["pet"], "bat")
        roster = {row["id"]: row for row in [*snapshot["guild_adventurers"], hunter]}
        for member, specialization, slot, item in loadouts:
            self.assertEqual(roster[member]["equipment"][slot], item)
            self.assertEqual(roster[member]["class"], CLASS_NAMES[specialization])

    def test_pack_is_visible_before_combat_and_slots_stay_fixed(self):
        campaign = Campaign(3)
        campaign.world.hero.level = 5
        campaign.location = "dungeon_entry"
        campaign._move("dungeon_landing")
        campaign._arrive()
        campaign._move("archive")
        start = campaign.snapshot()
        self.assertNotIn("archive", {node["id"] for node in start["known_map"]["nodes"]})
        self.assertFalse(start["room_encounters"])
        self.assertTrue(start["known_map"]["dungeon"]["openings"])

        campaign.world.tick = campaign.travel.end_tick - 3
        campaign._explore_dungeon()
        seen = campaign.snapshot()
        self.assertIsNone(seen["combat"])
        pack, = seen["room_encounters"]
        self.assertEqual(pack["location"], "archive")
        self.assertEqual(pack["first_slot"], 0)
        self.assertGreater(pack["count"], 1)
        campaign._arrive()
        campaign._remove_room_enemy()
        pack, = campaign.snapshot()["room_encounters"]
        self.assertEqual(pack["first_slot"], 1)
        self.assertEqual(pack["members"], ["dungeon"])

    def test_each_delve_changes_plan_and_clears_the_fog(self):
        campaign = Campaign(42)
        campaign.world.hero.level = 5
        campaign.location = "dungeon_entry"
        campaign._move("dungeon_landing")
        campaign._arrive()
        first_plan = campaign._dungeon_plan()
        campaign._discover_room("archive")
        resumed = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        self.assertEqual(resumed._dungeon_plan(), first_plan)
        self.assertEqual(resumed.known_rooms, {"dungeon_landing", "archive"})
        campaign._finish_trip()
        campaign.location = "dungeon_entry"
        campaign._move("dungeon_landing")
        campaign._arrive()
        self.assertNotEqual(campaign._dungeon_plan().paths, first_plan.paths)
        self.assertEqual(campaign.known_rooms, {"dungeon_landing"})


    def test_generated_contract_rooms_are_connected_and_props_clear_the_routes(self):
        for delve_id in range(1, 21):
            plan = dungeon_plan(42, delve_id)
            for room in DUNGEON - {"dungeon_landing"}:
                self.assertIn(next_hop(room, "dungeon_landing", plan), plan.neighbors[room])
            for (origin, destination), path in plan.paths.items():
                self.assertEqual(path[0], plan.centers[origin])
                self.assertEqual(path[-1], plan.centers[destination])
                for a, b in zip(path, path[1:]):
                    self.assertTrue(a[0] == b[0] or a[1] == b[1])
                    for fixtures in plan.fixtures.values():
                        for fixture in fixtures:
                            self.assertGreater(_segment_distance(fixture, a, b), 1.45)
