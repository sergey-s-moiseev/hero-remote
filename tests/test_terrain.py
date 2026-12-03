"""Surface routes and forest encounter presentation use the same map."""
import json
from itertools import combinations
from math import cos, hypot, sin
import unittest
from unittest.mock import patch

from hero_remote.campaign import ADVENTURERS, Campaign, FORTRESS_MIN_LEVEL, NIGHT_ESCAPE_SPEED, NIGHT_NOTICE_RADIUS
from hero_remote.decisions import Decision
from hero_remote.solo_adventures import independent_campaign
from hero_remote.campaign_map import ARRIVALS, DUNGEON, EDGES, GUILD_INTERIOR, GUILD_PLACES, PORTALS, TAVERN_FLOORS, UNDERGROUND, POSITIONS, SURFACE, VISITS, dungeon_layout, open_route, travel_path
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.terrain import Box, ENCOUNTERS, HOSTILE_POST_BUFFER, ROOM_CAPACITY, ROADS, STREET_LOOPS, TOWN_BUILDINGS, _near_line
from hero_remote.world import DAYLIGHT_TICKS, TICK_SECONDS


class TerrainTest(unittest.TestCase):
    def test_hero_and_mercenary_can_choose_shore_stones_for_ordinary_hunting(self):
        for independent in (False, True):
            with self.subTest(independent=independent):
                host = Campaign(42)
                actor = independent_campaign(host, "party_lada", ADVENTURERS["party_lada"]) if independent else host
                actor.location = "square"
                actor.completed_quests = 1
                actor.next_pastime_trip = 0
                action = "hunt_river_stones"
                with patch.object(actor, "_decide_behavior", return_value=Decision(action, "hunt")) as decide:
                    self.assertTrue(actor._consider_pastime())
                offered = decide.call_args.args[4]
                self.assertIn(action, offered)
                self.assertIn("hunt_creek", offered)
                self.assertEqual(actor.pastime["target"], "river_stones")
                self.assertIsNotNone(actor.travel)

    def test_surface_paths_clear_the_rendered_obstacles(self):
        for origin, destination in EDGES:
            stops = {origin, destination}
            if stops in PORTALS or stops == TAVERN_FLOORS or stops <= UNDERGROUND:
                continue
            terrain = GUILD_INTERIOR if stops <= GUILD_PLACES else SURFACE
            with self.subTest(origin=origin, destination=destination):
                path = travel_path(origin, destination)
                self.assertEqual((path[0], path[-1]), (ARRIVALS[origin], ARRIVALS[destination]))
                self.assertEqual(path, travel_path(destination, origin)[::-1])
                outdoors = open_route(origin, destination)
                self.assertTrue(all(terrain.clear(a, b) for a, b in zip(outdoors, outdoors[1:])))

    def test_hero_follows_the_rendered_road_between_crossroads_and_guild(self):
        path = travel_path("crossroads", "guild_gate")
        self.assertGreater(len(path), 10)
        for a, b in zip(path[1:-2], path[2:-1]):
            midpoint = tuple((x + y) / 2 for x, y in zip(a, b))
            self.assertTrue(any(_near_line(midpoint, road, 0.65) for road in ROADS), midpoint)

        campaign = Campaign(42)
        campaign.location = "crossroads"
        campaign._move("guild_gate")
        self.assertEqual(campaign.snapshot()["travel"]["path"], path)

    def test_underground_routes_are_on_the_shared_paving(self):
        tiles = set(dungeon_layout(DUNGEON)["tiles"])
        for origin, destination in EDGES:
            if {origin, destination} <= DUNGEON:
                path = travel_path(origin, destination)
                self.assertEqual(path, travel_path(destination, origin)[::-1])
                for (ax, ay), (bx, by) in zip(path, path[1:]):
                    self.assertTrue(ax == bx or ay == by)
                    for x in range(min(ax, bx), max(ax, bx) + 1):
                        for y in range(min(ay, by), max(ay, by) + 1):
                            self.assertIn((x, y), tiles)

    def test_neutral_routes_stay_outside_and_named_npcs_have_posts(self):
        paths = SURFACE.layout["street_loops"]
        self.assertEqual(paths.keys(), STREET_LOOPS.keys())
        for path in paths.values():
            self.assertEqual(path[0], path[-1])
            self.assertTrue(all(SURFACE.clear(a, b) for a, b in zip(path, path[1:])))
        campaign = Campaign(42)
        for job in ("work", "take_break"):
            for npc in campaign.npc_jobs:
                campaign.npc_jobs[npc] = job
            outdoor_posts = {"sea_pier", "trade_port", "west_post", "charcoal_camp", "forest_camp", "east_post", "market"}
            self.assertTrue(all(npc["location"] in VISITS or npc["location"] in GUILD_PLACES
                                or npc["location"] in outdoor_posts for npc in campaign.snapshot()["npcs"]))

    def test_town_buildings_keep_clear_walkable_streets_and_publish_capacity(self):
        bounds = {}
        for name, (width, depth, yaw) in TOWN_BUILDINGS.items():
            x, z = POSITIONS[name]
            corners = [(x + dx * cos(yaw) + dz * sin(yaw), z - dx * sin(yaw) + dz * cos(yaw))
                       for dx in (-width / 2, width / 2) for dz in (-0.63 - depth, -0.63)]
            bounds[name] = tuple(extreme(corner[axis] for corner in corners)
                                 for axis in (0, 1) for extreme in (min, max))
        for first, second in combinations(bounds, 2):
            left, right, north, south = bounds[first]
            other_left, other_right, other_north, other_south = bounds[second]
            gap = hypot(max(0, other_left - right, left - other_right),
                        max(0, other_north - south, north - other_south))
            self.assertGreaterEqual(gap, 4.0, (first, second))
        self.assertEqual(ROOM_CAPACITY["tavern"], (30, 10))
        self.assertEqual(SURFACE.layout["room_capacity"], ROOM_CAPACITY)
        self.assertTrue(travel_path("guild_gate", "arena"))

    def test_tree_canopies_clear_rotated_town_buildings(self):
        terrain = SURFACE.layout
        trees = [(x, z, 2.05) for x, z in terrain["town_trees"]]
        trees.extend((x, z, 1.65 * (0.68 + radius))
                     for x, z, radius, kind in terrain["scenery"] if kind in {"tree", "pine"})
        self.assertTrue(terrain["town_trees"])
        self.assertEqual(len(terrain["town_building_footprints"]), len(TOWN_BUILDINGS))
        for name, (width, depth, yaw) in TOWN_BUILDINGS.items():
            center_x, center_z = POSITIONS[name]
            for x, z, reach in trees:
                local_x = (x - center_x) * cos(yaw) - (z - center_z) * sin(yaw)
                local_z = (x - center_x) * sin(yaw) + (z - center_z) * cos(yaw)
                # Compare against the rendered walls and the floor behind the front door.
                space = hypot(max(0, abs(local_x) - width / 2), max(0, -0.63 - depth - local_z, local_z + 0.63))
                self.assertGreaterEqual(space, reach, (name, x, z))

    def test_hospital_veranda_and_watch_post_keep_separate_footprints(self):
        terrain = SURFACE.layout
        hospital = POSITIONS["hospital"]
        wall = next(Box(*box) for box in terrain["town_building_footprints"] if box[:2] == hospital)
        veranda = next(Box(*box) for box in terrain["scenery_footprints"] if box[:2] == hospital)
        self.assertEqual(veranda.clearance((-3.3, 8.0)), 0)
        self.assertGreater(wall.clearance((-3.3, 8.0)), 1.0)
        for point in [(-8.8, 7.1), (-6.4, 7.1)]:
            self.assertNotIn(point, terrain["town_trees"])
            self.assertLess(veranda.clearance(point), 1.8)
        scenery = {(x, z) for x, z, _, _ in terrain["scenery"]}
        self.assertFalse({(-0.33, 13.21), (0.34, 15.38), (-7.2, 16.06)} & scenery)
        _, x, z, yaw, _ = next(row for row in terrain["landmarks"] if row[0] == "watch-post")
        # Eastmost roof corner. The footprint is measured at the authored yaw.
        roof_x = x + 1.245 * abs(cos(yaw)) + 0.864 * abs(sin(yaw))
        self.assertLess(roof_x, hospital[0] - 4.5)

    def test_great_sea_blocks_shortcuts_but_the_pier_is_walkable(self):
        campaign = Campaign(42)
        surface = campaign.snapshot()["known_map"]["terrain"]
        self.assertEqual(surface["coast"]["label"], "Великое море")
        shore = surface["coast"]["line"]
        self.assertEqual((shore[0][1], shore[-1][1]), (surface["bounds"][1], surface["bounds"][3]))
        pier = POSITIONS["sea_pier"]
        self.assertTrue(SURFACE.clear(POSITIONS["coast_road"], pier))
        self.assertFalse(SURFACE.clear(pier, (-30.0, 0.5)))
        self.assertFalse(SURFACE.clear(pier, POSITIONS["trade_port"]))
        path = SURFACE.route(pier, POSITIONS["trade_port"])
        self.assertGreater(len(path), 2)
        self.assertTrue(all(SURFACE.clear(a, b) for a, b in zip(path, path[1:])))

    def test_forest_trip_detours_to_a_crossing_and_meets_the_offroad_mob(self):
        campaign = Campaign(42)
        campaign.location = "crossroads"
        campaign._move("forest")
        trip = campaign.snapshot()["travel"]
        self.assertFalse(SURFACE.clear(POSITIONS["crossroads"], POSITIONS["forest"]))
        self.assertGreater(len(trip["path"]), 2)
        self.assertEqual(trip["path"], travel_path("crossroads", "forest"))
        self.assertTrue(SURFACE.clear(POSITIONS["forest"], ENCOUNTERS["forest"]))

        for tick in range(1, trip["end_tick"] + 2):
            campaign.advance(tick * TICK_SECONDS)
        snapshot = campaign.snapshot()
        self.assertEqual(snapshot["location"], "forest")
        self.assertTrue(snapshot["combat"]["enemy_id"].startswith("forest-"))
        enemy = next(row for row in snapshot["encounters"] if row["location"] == "forest")
        self.assertEqual((enemy["position"], enemy["kind"]), (ENCOUNTERS["forest"], "forest"))
        self.assertGreater(enemy["attack"], 0)

    def test_hostile_spawns_keep_clear_of_the_road_shoulders(self):
        for location, post in ENCOUNTERS.items():
            with self.subTest(location=location):
                self.assertFalse(any(_near_line(post, road, HOSTILE_POST_BUFFER) for road in ROADS))
                self.assertFalse(SURFACE.sheltered(post))
                self.assertTrue(SURFACE.clear(POSITIONS[location], post))

    def test_hero_and_mercenary_can_clear_an_ambush_and_resume_their_route(self):
        for solo in (False, True):
            with self.subTest(solo=solo):
                campaign = Campaign(42, solo_adventurer=solo)
                campaign.location = "quarry_office"
                campaign._move("quarry_upper")
                restored = False
                for tick in range(1, 150):
                    campaign.advance(tick * TICK_SECONDS)
                    if campaign.travel and campaign.travel.approach and not restored:
                        campaign = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
                        self.assertTrue(campaign.travel.approach)
                        campaign.world.set_paused(False, tick * TICK_SECONDS)
                        restored = True
                    if campaign.location == "quarry_upper":
                        break
                self.assertTrue(restored)
                self.assertEqual(campaign.location, "quarry_upper")
                self.assertTrue(any(event.kind == "victory" and event.details["enemy"].startswith("fungus-")
                                    for event in campaign.world.events))

    def test_mobs_do_not_notice_targets_in_shelter_even_at_night(self):
        campaign = Campaign(42)
        campaign.world.tick = DAYLIGHT_TICKS
        road = SURFACE.road_refuge(ENCOUNTERS["quarry"])
        self.assertIsNotNone(road)
        for point in (road, ARRIVALS["square"], ARRIVALS["guild_gate"]):
            self.assertTrue(SURFACE.sheltered(point))
            self.assertIsNone(campaign._nearby_enemy(point, radius=NIGHT_NOTICE_RADIUS))

    def test_night_ambush_prioritizes_a_fast_retreat_and_survives_reload(self):
        campaign = Campaign(42)
        campaign.location = "quarry_office"
        campaign.world.tick = DAYLIGHT_TICKS
        campaign._move("quarry_upper")
        for tick in range(DAYLIGHT_TICKS + 1, campaign.travel.end_tick + 1):
            campaign.world.tick = tick
            if campaign._intercept_travel():
                break
        self.assertIsNone(campaign.world.combat)
        self.assertEqual(campaign.travel.reason, "night_escape")
        self.assertIn(campaign.travel.destination, ("square", "guild_gate"))
        self.assertFalse(SURFACE.sheltered(campaign.travel.approach[0]))
        self.assertTrue(SURFACE.sheltered(campaign.travel.approach[-1]))
        self.assertTrue(all(SURFACE.clear(a, b) for a, b in zip(campaign.travel.approach, campaign.travel.approach[1:])))
        pursuit = campaign.snapshot()["pursuit"]
        self.assertTrue(SURFACE.hostile_clear(pursuit["from"], pursuit["to"]))
        self.assertLess(pursuit["until"], campaign.travel.end_tick)
        self.assertGreater(NIGHT_ESCAPE_SPEED, 4.6)

        campaign = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        self.assertEqual(campaign.travel.reason, "night_escape")
        campaign.world.set_paused(False, campaign.world.tick * TICK_SECONDS)
        campaign.world.tick = pursuit["until"] + 1
        self.assertIsNone(campaign.snapshot()["pursuit"])
        destination = campaign.travel.destination
        campaign._arrive()
        self.assertEqual(campaign.location, destination)
        self.assertIsNone(campaign.ambush)
        self.assertFalse(campaign.retreating)

    def test_hero_immediately_chooses_escape_in_night_combat(self):
        campaign = Campaign()
        campaign.location = "quarry"
        campaign.world.tick = DAYLIGHT_TICKS
        campaign._start_combat("fungus", 0)
        campaign._combat_choices(0)
        self.assertEqual(campaign.world.combat.choices["hero"], "flee")

    def test_exposed_civilian_is_injured_and_moves_to_the_hospital(self):
        campaign = Campaign(42)
        campaign.world.hero.level = FORTRESS_MIN_LEVEL
        campaign.world.tick = DAYLIGHT_TICKS // 3
        campaign._attack_exposed_civilians()
        forester = next(row for row in campaign.snapshot()["npcs"] if row["id"] == "forest_keeper")
        self.assertNotIn("injury", forester)
        self.assertEqual(forester["location"], "forest_camp")
        # Park the forest lair at its old spot beside the camp to expose the forester.
        with patch.dict(ENCOUNTERS, {"forest": (45.7, -12.7)}):
            campaign._attack_exposed_civilians()
        attacked = next(row for row in campaign.snapshot()["npcs"] if row["id"] == "forest_keeper")
        self.assertEqual(attacked["location"], "forest_camp")
        self.assertGreater(attacked["injury"]["damage"], 0)
        campaign.world.tick = attacked["injury"]["flee"]
        escaped = next(row for row in campaign.snapshot()["npcs"] if row["id"] == "forest_keeper")
        self.assertEqual(escaped["location"], "hospital")
