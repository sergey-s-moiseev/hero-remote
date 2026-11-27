"""Surface routes and forest encounter presentation use the same map."""
import unittest

from hero_remote.campaign import Campaign
from hero_remote.campaign_map import ARRIVALS, DUNGEON, DUNGEON_INTERIOR, EDGES, GUILD_INTERIOR, GUILD_PLACES, POSITIONS, SURFACE, VISITS, open_route, travel_path
from hero_remote.terrain import ENCOUNTERS, STREET_LOOPS
from hero_remote.world import TICK_SECONDS


class TerrainTest(unittest.TestCase):
    def test_surface_paths_clear_the_rendered_obstacles(self):
        for origin, destination in EDGES:
            stops = {origin, destination}
            terrain = (DUNGEON_INTERIOR if stops <= DUNGEON else
                       GUILD_INTERIOR if stops <= GUILD_PLACES else SURFACE)
            with self.subTest(origin=origin, destination=destination):
                path = travel_path(origin, destination)
                self.assertEqual((path[0], path[-1]), (ARRIVALS[origin], ARRIVALS[destination]))
                self.assertEqual(path, travel_path(destination, origin)[::-1])
                outdoors = open_route(origin, destination)
                self.assertTrue(all(terrain.clear(a, b) for a, b in zip(outdoors, outdoors[1:])))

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
        campaign.location = "field"
        campaign._move("forest")
        trip = campaign.snapshot()["travel"]
        self.assertFalse(SURFACE.clear(POSITIONS["field"], POSITIONS["forest"]))
        self.assertGreater(len(trip["path"]), 2)
        self.assertEqual(trip["path"], travel_path("field", "forest"))
        self.assertTrue(SURFACE.clear(POSITIONS["forest"], ENCOUNTERS["forest"]))

        for tick in range(1, trip["end_tick"] + 2):
            campaign.advance(tick * TICK_SECONDS)
        snapshot = campaign.snapshot()
        self.assertEqual(snapshot["location"], "forest")
        self.assertTrue(snapshot["combat"]["enemy_id"].startswith("forest-"))
        self.assertIn({"location": "forest", "position": ENCOUNTERS["forest"], "kind": "forest"},
                      snapshot["encounters"])
