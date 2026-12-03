"""Регрессии сквозного прохождения на уровне симуляции."""
import unittest
from unittest import mock

from hero_remote.npc_brain import HOUR_TICKS
from hero_remote.campaign import (ADVENTURERS, DANGERS, SURFACE_COMBAT, SURFACE_HUNTS_BEFORE_CELLAR,
                                  SURFACE_HUNTS_BEFORE_DELVE, Campaign, Quest, Travel)
from hero_remote.campaign_map import (CELLAR_ROOMS, EDGES, FORTRESS_PORTALS, SURFACE, UNDERGROUND,
                                      cellar_plan, dungeon_plan, fortress_plan, travel_path, unlocked_surface_edges)
from hero_remote.decisions import Traits
from hero_remote.inventory import Stack, add, count
from hero_remote.local_quests import LOCAL_QUESTS
from hero_remote.solo_adventures import independent_campaign
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.terrain import HUNTING_GROUNDS
from hero_remote.world import DAYLIGHT_TICKS, TICK_SECONDS


class CampaignTest(unittest.TestCase):
    def test_unprepared_hero_farms_a_safe_surface_enemy_without_abandoning_the_contract(self):
        campaign = Campaign(42)
        world = campaign.world
        campaign.quest = Quest(7, "antechamber", "accepted", 5)
        world.hero.level = 7
        world.hero.max_hp = 130
        world.hero.hp = 30
        world.hero.gold = 0
        world.hero.potions = 0
        campaign.backpack.clear()
        world.start_healing_cooldown()
        campaign._equip_upgrade("gambeson.2.0")
        campaign._depart()

        self.assertIn(campaign.pastime["target"], HUNTING_GROUNDS)
        self.assertEqual(campaign.quest.status, "accepted")
        for tick in range(1, 240):
            campaign.advance(tick * TICK_SECONDS)
            if count(campaign.backpack, "potion") and count(campaign.backpack, "junk"):
                break

        self.assertGreater(count(campaign.backpack, "potion"), 0)
        self.assertGreater(count(campaign.backpack, "junk"), 0)
        self.assertFalse(any(event.kind == "delve_started" for event in world.events))

    def test_dungeon_gate_rechecks_equipment_and_supplies_before_committing_the_portal(self):
        campaign = Campaign(42)
        campaign.location = "dungeon_entry"
        campaign.quest = Quest(7, "antechamber", "accepted", 5)
        campaign.world.hero.level = 7
        campaign._equip_upgrade("wood_axe.5.0")
        campaign._set_durability("outfit", 4)
        campaign._move("dungeon_landing")
        self.assertNotEqual(campaign.travel.destination, "dungeon_landing")
        hunt = next(event for event in campaign.world.events if event.kind == "hunt_started")
        self.assertIn("equipment", hunt.details["needs"])

        campaign.travel = None
        campaign.pastime = None
        campaign._set_durability("outfit", 40)
        campaign._move("dungeon_landing")
        self.assertEqual(campaign.travel.destination, "dungeon_landing")

    def test_healthy_hero_without_potion_reroutes_at_crossroads(self):
        campaign = Campaign(42)
        campaign.location = "crossroads"
        campaign.quest = Quest(7, "antechamber", "accepted", 5)
        campaign.world.hero.level = 5
        campaign.world.hero.potions = 0
        campaign.backpack.clear()
        campaign.advance(TICK_SECONDS)
        self.assertIn(campaign.pastime["target"], HUNTING_GROUNDS)
        hunt = next(event for event in campaign.world.events if event.kind == "hunt_started")
        self.assertEqual(hunt.details["needs"], ["potion"])

    def test_unready_hero_completes_safe_civic_work_before_retrying_dungeon(self):
        campaign = Campaign(42)
        world = campaign.world
        world.tick = 4 * HOUR_TICKS  # 09:00
        campaign.quest = Quest(7, "antechamber", "accepted", 5)
        campaign.completed_quests = 3
        campaign.local_quests = dict.fromkeys(("ford_sign", "quarry_log", "ferry_manifest", "market_weights"), "rewarded")
        campaign.local_quests["quarry_markers"] = "available"
        campaign.next_local_trip = 100
        world.hero.level, world.hero.max_hp, world.hero.hp = 7, 130, 30
        world.hero.potions = 0
        campaign.backpack.clear()
        campaign.surface_claims.update({target: {"respawn": world.tick + DAYLIGHT_TICKS} for target in SURFACE_COMBAT})
        campaign._depart()
        self.assertEqual(campaign.local_goal, "quarry_markers")

        for tick in range(1, 1200):
            campaign.advance(tick * TICK_SECONDS)
            if campaign.local_quests["quarry_markers"] == "rewarded":
                break
        self.assertEqual(campaign.local_quests["quarry_markers"], "rewarded")
        self.assertEqual(campaign.quest.status, "accepted")
        self.assertFalse(any(event.kind in ("encounter_started", "delve_started") for event in world.events))

    def test_wounded_hero_and_mercenaries_choose_different_hunting_grounds(self):
        campaign = Campaign(42)
        actors = [campaign, *(independent_campaign(campaign, member, ADVENTURERS[member])
                              for member in tuple(ADVENTURERS)[:len(HUNTING_GROUNDS) - 1])]
        for actor in actors:
            actor.location = "square"
            actor.world.hero.hp = 38
            actor.world.hero.gold = actor.world.hero.potions = 0
            actor.backpack.clear()
        targets = set()
        for actor in actors:
            actor.advance(TICK_SECONDS)
            target = actor.pastime["target"]
            self.assertEqual(actor.pastime["action"], "hunt_supplies")
            self.assertNotIn(target, targets)
            targets.add(target)

    def test_new_hunting_grounds_appear_on_the_map_and_use_passable_routes(self):
        campaign = Campaign(42)
        encounter_kinds = {row["location"]: row["kind"] for row in campaign.snapshot()["encounters"]}
        self.assertEqual(len({ground.kind for ground in HUNTING_GROUNDS.values()}), len(HUNTING_GROUNDS))
        for target, ground in HUNTING_GROUNDS.items():
            with self.subTest(target=target):
                if target == "old_cellar":
                    self.assertNotIn(target, encounter_kinds)
                else:
                    self.assertEqual(encounter_kinds[target], ground.kind)
                route = travel_path(ground.access, target)
                self.assertTrue(route)
                self.assertTrue(all(SURFACE.clear(a, b) for a, b in zip(route, route[1:])))
                if target != "old_cellar":
                    self.assertTrue(SURFACE.clear(ground.arrival, ground.encounter))
                self.assertLess(ground.hp, campaign._underground_stats("antechamber", "dungeon", 3)[0])

    def test_surface_then_cellar_and_rare_delve_for_hero_and_mercenary(self):
        for independent in (False, True):
            with self.subTest(independent=independent):
                host = Campaign(42)
                member = "party_lada"
                actor = independent_campaign(host, member, ADVENTURERS[member]) if independent else host
                actor.location = "square"
                actor.world.hero.level = 7
                actor.world.hero.hp = actor.world.hero.max_hp = 180
                actor.world.hero.specialization = None
                actor._equip_upgrade("wood_axe.5.0")
                actor._equip_upgrade("gambeson.5.0")
                actor.quest = Quest(7, "antechamber", "accepted", 5)
                if not count(actor.backpack, "potion"):
                    add(actor.backpack, "potion")
                actor.world.hero.potions = 1
                self.assertEqual(actor._delve_readiness(), [])
                actor._depart()
                self.assertIn(actor.pastime["target"], SURFACE_COMBAT)
                self.assertNotEqual(actor.pastime["target"], "old_cellar")
                actor.travel = actor.pastime = None

                actor.hunts_since_cellar = SURFACE_HUNTS_BEFORE_CELLAR
                actor.hunts_since_delve = SURFACE_HUNTS_BEFORE_DELVE - 1
                actor._depart()
                self.assertEqual(actor.pastime["target"], "old_cellar")
                actor.location = "old_cellar"
                actor.travel = Travel("old_cellar", CELLAR_ROOMS[0], 0, 8)
                actor._arrive()
                self.assertEqual(actor.hunts_since_cellar, 0)
                self.assertFalse(actor._major_delve_due())

                actor.location = "square"
                actor.travel = actor.pastime = None
                actor.hunts_since_delve += 1
                restored = load_campaign(dump_campaign(host))
                actor = restored.solo_worlds[member] if independent else restored
                self.assertTrue(actor._major_delve_due())
                actor._depart()
                self.assertIsNone(actor.pastime)
                self.assertEqual(actor.travel.destination, "crossroads")
                actor.location = "dungeon_entry"
                actor.travel = Travel("dungeon_entry", "dungeon_landing", 0, 8)
                actor._arrive()
                self.assertFalse(actor._major_delve_due())

    def test_cellar_hunt_descends_fights_scaled_enemies_and_returns(self):
        campaign = Campaign(42)
        campaign.location = "west_post"
        campaign.world.hero.level = 8
        campaign.world.hero.hp = campaign.world.hero.max_hp = 180
        campaign._equip_upgrade("wood_axe.5.0")
        campaign._equip_upgrade("gambeson.5.0")
        campaign.pastime = {"action": "hunt_old_cellar", "target": "old_cellar", "until": 0}
        expected = campaign._cellar_plan()
        seen = set()
        levels = {}
        for tick in range(1, 900):
            campaign.advance(tick * TICK_SECONDS)
            if campaign.location in CELLAR_ROOMS:
                snapshot = campaign.snapshot()
                seen.add(campaign.location)
                self.assertEqual(snapshot["known_map"]["dungeon"]["biome"], "cellar")
                if combat := snapshot["combat"]:
                    levels[combat["enemy_id"].split("-")[0]] = combat["level"]
            if campaign.location == "square" and campaign.travel is None:
                break
        self.assertEqual(seen, set(expected.rooms))
        self.assertEqual(levels, {"rat": 8, "bat": 8, "crawler": 8, "sporeling": 8})
        self.assertEqual(campaign.location, "square")
        self.assertEqual(sum(event.kind == "victory" for event in campaign.world.events), len(expected.rooms) - 1)
        self.assertFalse(any(event.kind == "delve_started" for event in campaign.world.events))

    def test_cellar_layout_varies_and_survives_mid_corridor_reload(self):
        plans = [cellar_plan(42, visit) for visit in range(1, 11)]
        self.assertEqual({len(plan.rooms) - 1 for plan in plans}, {2, 3, 4})
        self.assertGreater(len({tuple(plan.centers.values()) for plan in plans}), 3)
        campaign = Campaign(42)
        campaign.location = "old_cellar"
        campaign.world.hero.level = 8
        campaign._move(CELLAR_ROOMS[0])
        campaign._arrive()
        campaign._move("cellar_store")
        march = campaign._travel_snapshot(campaign.travel)
        restored = load_campaign(dump_campaign(campaign))
        self.assertEqual(restored._dungeon_plan(), plans[0])
        self.assertEqual(restored._travel_snapshot(restored.travel), march)
        restored.world.hero.level += 1
        self.assertEqual(restored.snapshot()["delve_level"], 8)

    def test_surface_level_is_shared_by_hero_and_adventurers(self):
        host = Campaign(42)
        host.world.hero.level = 9
        for member, level in zip(ADVENTURERS, (1, 3, 4, 6, 10, 6, 7, 8)):
            host.adventurer_stock[member]["level"] = level
        solo = independent_campaign(host, "party_lada", ADVENTURERS["party_lada"])
        solo.location = "creek"
        self.assertEqual(host._surface_level(), 6)
        self.assertEqual(solo._surface_level(), 6)
        self.assertEqual(host._enemy_visual_stats("field", "training")["level"], 1)
        preview = host._enemy_visual_stats("creek", "rat")
        solo._start_combat("rat", 0)
        enemy = solo.world.actors[solo.world.combat.enemy_id]
        self.assertEqual((enemy.level, enemy.max_hp, enemy.damage), (preview["level"], preview["hp"], preview["attack"]))
        host.world.hero.level += 6
        self.assertEqual(host._enemy_visual_stats("creek", "rat"), preview)
        self.assertEqual(host._enemy_visual_stats("quarry", "fungus")["level"], 7)

    def test_supply_hunt_prefers_surface_and_rotates_to_a_safe_cellar(self):
        campaign = Campaign(17)
        campaign.location = "west_post"
        campaign.world.hero.level = 3
        campaign.world.hero.hp = campaign._retreat_hp() + campaign._surface_fight_cost("old_cellar", "bat") + 3
        campaign.occupancies["meadow_burrows"] = "cleared"

        for prefer_cellar in (False, False, False, True, False):
            self.assertTrue(campaign._start_supply_hunt(["health"]))
            self.assertEqual(campaign.pastime["target"] == "old_cellar", prefer_cellar)
            campaign.travel = None

    def test_supply_hunt_uses_cellar_as_fallback_only_with_enough_hp(self):
        campaign = Campaign(17)
        campaign.location = "west_post"
        campaign.world.hero.level = 3
        campaign.occupancies.update({target: "cleared" for target in SURFACE_COMBAT if target != "old_cellar"})
        cost = campaign._surface_fight_cost("old_cellar", "bat")
        campaign.world.hero.hp = campaign._retreat_hp() + cost + 2

        self.assertFalse(campaign._start_supply_hunt(["health"]))
        campaign.world.hero.hp += 1
        self.assertTrue(campaign._start_supply_hunt(["health"]))
        self.assertEqual(campaign.pastime["target"], "old_cellar")

    def test_critical_hero_uses_potion_at_tavern_after_visible_healing_cooldown(self):
        campaign = Campaign()
        world = campaign.world
        world.hero.max_hp = 130
        world.hero.hp = 18
        world.hero.gold = 10
        world.healing_ready_tick = 2
        campaign.location = "tavern"
        campaign.advance(TICK_SECONDS)
        self.assertEqual(world.hero.potions, 1)
        self.assertEqual(world.hero.hp, 18)
        self.assertEqual(campaign.snapshot()["healing_cooldown"], 1)
        campaign.advance(2 * TICK_SECONDS)
        self.assertGreater(world.hero.hp, 18)
        self.assertEqual(world.hero.potions, 0)
        self.assertEqual(count(campaign.backpack, "potion"), 0)

    def test_wounded_hero_can_start_regular_and_boss_fights_above_fifteen_percent(self):
        for location in ("field", "boss_room"):
            for hp in (15, 16):
                with self.subTest(location=location, hp=hp):
                    campaign = Campaign(42)
                    campaign.location = location
                    if location == "boss_room":
                        campaign.party = ["party_klim"]
                        campaign.minds["hero"].traits = Traits(bravery=100)
                    world = campaign.world
                    world.hero.hp = hp
                    world.start_healing_cooldown()

                    campaign.advance(TICK_SECONDS)

                    self.assertEqual(world.combat is not None, hp == 16)
                    self.assertEqual(campaign.retreating, hp == 15)

    def test_autonomous_first_quest_and_boss(self):
        campaign = Campaign(42)
        # Сохраняем всю историю до первого поручения и победы над начальником архива.
        with mock.patch("hero_remote.campaign.HISTORY_LIMIT", 1_000_000):
            for tick in range(1, 100_001):
                campaign.advance(tick * TICK_SECONDS)
        world = campaign.world
        events = world.events
        first_reward = next(event for event in events if event.kind == "quest_reward")
        self.assertEqual(first_reward.details["quest_id"], 1)
        self.assertTrue(world.hero.specialization)
        legendary_contracts = {"boss_room": "boss", "overseer_room": "overseer"}
        legendary_reward = next((event for event in events if event.kind == "quest_reward"
                                 and event.details["target"] in legendary_contracts), None)
        self.assertIsNotNone(legendary_reward)
        enemy = legendary_contracts[legendary_reward.details["target"]]
        self.assertTrue(any(event.kind == "victory" and event.details["enemy"].split("-", 1)[0] == enemy
                            and event.seq < legendary_reward.seq for event in events))
        self.assertGreater(campaign.delve_id, 1)
        sources = {e.details["source"] for e in events if e.kind == "decision"}
        self.assertTrue({"provider", "plan"}.issubset(sources))
        self.assertEqual(count(campaign.backpack, "potion"), world.hero.potions)
        surface_edges = {frozenset(edge) for edge in (*EDGES, *FORTRESS_PORTALS)}
        surface_edges.update(frozenset(quest.unlock) for quest in LOCAL_QUESTS.values() if quest.unlock)
        plan = dungeon_plan()
        cellar = cellar_plan()
        cellar_visits = 0
        for event in events:
            if event.kind == "delve_started":
                generator = fortress_plan if event.details.get("site") == "fortress" else dungeon_plan
                plan = generator(campaign.seed, event.details["delve_id"])
            elif event.kind == "local_quest_reward":
                surface_edges.update(map(frozenset, unlocked_surface_edges({event.details["target"]: "rewarded"})))
            elif event.kind == "arrived":
                if approach := event.details.get("approach"):
                    self.assertTrue(all(SURFACE.clear(a, b) for a, b in zip(approach, approach[1:])))
                    continue
                origin, destination = event.details["origin"], event.details["destination"]
                if (origin, destination) == ("old_cellar", "cellar_steps"):
                    cellar_visits += 1
                    cellar = cellar_plan(campaign.seed, cellar_visits)
                edge = frozenset((origin, destination))
                layout = cellar if edge <= set(CELLAR_ROOMS) else plan
                valid = surface_edges | ({frozenset(path) for path in layout.paths} if edge <= UNDERGROUND else set())
                self.assertIn(edge, valid)

    def test_snapshot_keeps_unknown_dungeon_rooms_and_entities_hidden(self):
        campaign = Campaign(42)
        snapshot = campaign.snapshot()
        self.assertIsNone(snapshot["combat"])
        dungeon = [node["id"] for node in snapshot["known_map"]["nodes"]
                   if node["zone"] == "dungeon"]
        self.assertEqual(dungeon, ["dungeon_entry"])

    def test_autonomous_routes_can_take_or_bypass_the_guard_room(self):
        for attempted, branch in ((True, ("maintenance", "boss_room")),
                                  (False, ("antechamber", "boss_room"))):
            with self.subTest(attempted=attempted):
                campaign = Campaign(1)
                campaign.location = "archive"
                campaign.delve_id = 1
                campaign.delve_level = campaign.world.hero.level = 5
                campaign.world.location = "training"
                campaign.quest = Quest(1, "boss_room", "accepted", 5)
                campaign.boss_attempted = attempted
                campaign.occupancies.update(dict.fromkeys(DANGERS, "cleared"))
                campaign.chests.update({room: {"state": "open"} for room in ("pantry", "records_vault", "cistern")})

                for tick in range(1, 150):
                    campaign.advance(tick * TICK_SECONDS)
                    if campaign.location == "boss_room":
                        break
                legs = {(event.details["origin"], event.details["destination"])
                        for event in campaign.world.events if event.kind == "arrived"}
                self.assertIn(branch, legs)
                if attempted:
                    self.assertIn(("exit_passage", "records_vault"), legs)
                    self.assertNotIn(("antechamber", "boss_room"), legs)

    def test_refund_on_lightning_applies_once(self):
        campaign = Campaign(1)
        campaign.location = "tavern_upper"
        world = campaign.world
        world.tick = DAYLIGHT_TICKS
        world.hero.hp = 40
        # A paid rest can leave the hero with no gold. Lightning is then the only effect.
        world.hero.gold = 5
        campaign.advance(0.25)
        self.assertEqual(world.hero.gold, 0)
        event = campaign.intervene("negative", "same-sign", 0.25)
        self.assertEqual(event, campaign.intervene("negative", "same-sign", 0.25))
        self.assertEqual(world.hero.gold, 5)
        self.assertEqual(world.prana, 75)
        self.assertEqual(campaign.rest_until, 0)
        campaign.advance(0.5)
        self.assertIsNone(world.pending_sign)
        self.assertEqual(len([e for e in world.events if e.kind == "rest_interrupted"]), 1)

    def test_safe_finishing_hit_takes_priority_over_fleeing(self):
        campaign = Campaign(42)
        campaign.location = "forest"
        world = campaign.world
        world.hero.hp = 45
        campaign._start_combat("fungus", 0)
        world.actors[world.combat.enemy_id].hp = 2
        campaign._combat_choices(0)
        self.assertIn(world.combat.choices["hero"], ("attack", "strike", "magic"))

    def test_group_leaves_for_its_contract_without_visiting_training(self):
        campaign = Campaign(42)
        campaign.location = "guild_gate"
        campaign.quest = Quest(2, "forest", "accepted")
        campaign.world.hero.guild_training = 1
        campaign.party = ["party_klim"]
        campaign._guild()
        self.assertEqual(campaign.travel.destination, "crossroads")
        campaign._arrive()
        campaign._outside(0)
        self.assertIsNone(campaign.world.combat)
        self.assertIn(campaign.travel.destination, ("forest", "creek"))

    def test_new_class_ability_gets_one_solo_practice_trip_between_contracts(self):
        campaign = Campaign(42)
        campaign.location = "guild_gate"
        campaign.quest = Quest(1, "field", "rewarded")
        hero = campaign.world.hero
        hero.guild_training = 1
        hero.specialization = "class_mage"
        hero.learned_spells = ["household_spell"]
        campaign._queue_practice()
        self.assertEqual(campaign.practice_ability, "magic")
        self.assertTrue(campaign._practice_new_ability())
        self.assertEqual(campaign.travel.destination, "field")
        for tick in range(1, 260):
            campaign.advance(tick * TICK_SECONDS)
        practices = [event.details["action"] for event in campaign.world.events if event.kind == "ability_practiced"]
        self.assertEqual(practices, ["magic"])
        campaign._queue_practice()
        self.assertIsNone(campaign.practice_ability)

    def test_full_backpack_rejects_extra_items(self):
        backpack = [Stack("junk", 5) for _ in range(8)]
        self.assertFalse(add(backpack, "junk"))
        self.assertFalse(add(backpack, "potion"))
        self.assertEqual(count(backpack, "junk"), 40)
