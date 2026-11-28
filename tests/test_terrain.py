"""Surface routes and forest encounter presentation use the same map."""
import unittest

from hero_remote.campaign import Campaign
from hero_remote.campaign_map import ARRIVALS, DUNGEON, EDGES, GUILD_INTERIOR, GUILD_PLACES, PORTAL, TAVERN_FLOORS, POSITIONS, SURFACE, VISITS, dungeon_layout, open_route, travel_path
from hero_remote.terrain import ENCOUNTERS, ROADS, STREET_LOOPS, _near_line
from hero_remote.world import TICK_SECONDS


class TerrainTest(unittest.TestCase):
    def test_surface_paths_clear_the_rendered_obstacles(self):
        for origin, destination in EDGES:
            stops = {origin, destination}
            if stops in (PORTAL, TAVERN_FLOORS) or stops <= DUNGEON:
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

    def test_neutral_routes_stay_outside_and_named_npcs_have_indoor_posts(self):
        paths = SURFACE.layout["street_loops"]
        self.assertEqual(paths.keys(), STREET_LOOPS.keys())
        for path in paths.values():
            self.assertEqual(path[0], path[-1])
            self.assertTrue(all(SURFACE.clear(a, b) for a, b in zip(path, path[1:])))
        campaign = Campaign(42)
        for job in ("work", "take_break"):
            for npc in campaign.npc_jobs:
                campaign.npc_jobs[npc] = job
            self.assertTrue(all(npc["location"] in VISITS or npc["location"] in GUILD_PLACES for npc in campaign.snapshot()["npcs"]))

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
        self.assertIn({"location": "forest", "position": ENCOUNTERS["forest"], "kind": "forest"},
                      snapshot["encounters"])
