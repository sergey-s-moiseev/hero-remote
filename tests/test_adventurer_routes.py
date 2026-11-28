import unittest

from hero_remote.campaign import ADVENTURERS, Campaign
from hero_remote.campaign_map import ARRIVALS, GUILD_INTERIOR
from hero_remote.solo_adventures import end_hire, independent_campaign, outing_snapshot


class AdventurerRoutesTest(unittest.TestCase):
    def test_every_guild_post_has_a_clear_route_to_the_board(self):
        campaign = Campaign(42)
        for member in ADVENTURERS:
            with self.subTest(member=member):
                entry = campaign._adventurer(member)
                path = entry["guild_path"]
                self.assertEqual(path[0], entry["guild_position"])
                self.assertEqual(path[-1], ARRIVALS["guild_board"])
                self.assertTrue(all(GUILD_INTERIOR.clear(a, b) for a, b in zip(path, path[1:])))

    def test_solo_snapshot_preserves_completed_and_active_route_corners(self):
        solo = Campaign(42, solo_adventurer=True)
        solo.location = "guild_board"
        solo._move("guild_reception")
        first = solo._travel_snapshot(solo.travel)
        solo.world.tick = solo.travel.end_tick
        solo._arrive()
        solo._move("guild_training")

        outing = outing_snapshot(solo)
        self.assertEqual(outing["completed"], [first])
        self.assertEqual(outing["travel"], solo._travel_snapshot(solo.travel))
        self.assertEqual(first["path"][-1], outing["travel"]["path"][0])

    def test_released_mercenary_returns_from_the_expedition_endpoint(self):
        campaign = Campaign(42)
        campaign.location = "tavern"
        end_hire(campaign, "party_lada", ADVENTURERS["party_lada"])

        outing = campaign._adventurer("party_lada")["outing"]
        self.assertEqual(outing["location"], campaign.location)
        self.assertEqual(outing["position"], ARRIVALS[campaign.location])
        self.assertNotIn("party_lada", campaign._group_candidates())

    def test_solo_mercenary_uses_hospital_instead_of_the_private_room(self):
        campaign = Campaign(42)
        solo = independent_campaign(campaign, "party_lada", ADVENTURERS["party_lada"])
        solo.location = "tavern"
        solo.world.hero.gold = 100
        solo.world.hero.hp = 35

        self.assertTrue(solo._rest())
        self.assertNotEqual(solo.travel.destination, "tavern_upper")
        self.assertFalse(solo.room_ready)
