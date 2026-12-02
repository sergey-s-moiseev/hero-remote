import unittest
from itertools import combinations
from math import dist
from types import SimpleNamespace

from hero_remote.campaign import ADVENTURERS, Campaign
from hero_remote.campaign_map import ARRIVALS, GUILD_INTERIOR, SURFACE
from hero_remote.solo_adventures import end_hire, independent_campaign, outing_snapshot
from hero_remote.shared_world import SharedWorld
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import TICK_SECONDS


class AdventurerRoutesTest(unittest.TestCase):
    def test_veterans_walk_and_complete_personal_commissions_before_the_hero_can_hire_them(self):
        campaign = Campaign(42)
        veterans = {member: profile for member, profile in ADVENTURERS.items() if profile.commissions}
        destinations, rewards = set(), {}
        for tick in range(1, 4_500):
            campaign.advance(tick * TICK_SECONDS)
            for member in veterans:
                solo = campaign.solo_worlds.get(member)
                if solo and solo.travel and solo.travel.destination not in (
                        "guild_board", "guild_reception", "guild_training", "guild_office"):
                    destinations.add(member)
            for event in campaign.world.events[-12:]:
                if (event.kind == "adventurer_solo_reward" and event.actor_id in veterans
                        and event.details["target"] in veterans[event.actor_id].commissions):
                    rewards.setdefault(event.actor_id, event)
            if veterans.keys() == rewards.keys():
                break

        self.assertEqual(destinations, veterans.keys())
        self.assertEqual(rewards.keys(), veterans.keys())
        self.assertLess(campaign.world.hero.level, 15)
        self.assertFalse(veterans.keys() & set(campaign._group_candidates()))
        for member, reward in rewards.items():
            solo = campaign.solo_worlds[member]
            self.assertGreater(reward.details["gold"], 0)
            self.assertEqual(campaign.adventurer_stock[member]["gold"], solo.world.hero.gold)
            self.assertTrue(any(quest.quest_id == reward.details["quest_id"] for quest in solo.quest_history))

    def test_every_guild_post_has_a_clear_route_to_the_board(self):
        campaign = Campaign(42)
        for member in ADVENTURERS:
            with self.subTest(member=member):
                entry = campaign._adventurer(member)
                path = entry["guild_path"]
                self.assertEqual(path[0], entry["guild_position"])
                self.assertEqual(path[-1], ARRIVALS["guild_board"])
                self.assertTrue(all(GUILD_INTERIOR.clear(a, b) for a, b in zip(path, path[1:])))

    def test_stationary_adventurers_use_spaced_walkable_standing_positions(self):
        campaign = Campaign(42)
        solo_worlds = {member: independent_campaign(campaign, member, adventurer)
                       for member, adventurer in ADVENTURERS.items()}
        board_positions = []
        for location, terrain in (("guild_board", GUILD_INTERIOR), ("guild_reception", GUILD_INTERIOR),
                                  ("square", SURFACE), ("market", SURFACE), ("tavern", None)):
            with self.subTest(location=location):
                arrival = ARRIVALS[location]
                positions = []
                for member, solo in solo_worlds.items():
                    solo.location = location
                    outing = campaign._adventurer(member)["outing"]
                    self.assertEqual(outing["position"], arrival)
                    positions.append(outing["standing_position"])

                self.assertTrue(all(dist(arrival, point) >= 1.20 for point in positions))
                self.assertTrue(all(dist(a, b) >= 1.20 for a, b in combinations(positions, 2)))
                if terrain:
                    self.assertTrue(all(terrain.clear(arrival, point) for point in positions))
                if location == "guild_board":
                    board_positions = positions
                elif location == "guild_reception":
                    self.assertTrue(all(dist(a, b) >= 1.20 for a in positions for b in board_positions))
                elif location == "market":
                    self.assertTrue(all(dist(a, b) >= 2 for a, b in combinations(positions, 2)))

    def test_remote_party_members_use_distinct_market_stops(self):
        viewer, leader = Campaign(42), Campaign(43)
        leader.location = viewer.location = "market"
        realm = SharedWorld()
        for owner, campaign in (("viewer", viewer), ("leader", leader)):
            realm.attach(owner, SimpleNamespace(campaign=campaign))
        leader.party = ["party_taya", "party_vara"]
        positions = [viewer._adventurer(member)["outing"]["standing_position"] for member in leader.party]
        self.assertGreaterEqual(dist(*positions), 2)
        self.assertTrue(all(SURFACE.clear(ARRIVALS["market"], point) for point in positions))

    def test_standing_approaches_keep_the_same_solo_route_and_travel_ticks(self):
        campaign = Campaign(42)
        member = "party_taya"
        solo = independent_campaign(campaign, member, ADVENTURERS[member])
        start = campaign._adventurer(member)["outing"]["standing_position"]
        solo._move("guild_reception")
        canonical = solo._travel_snapshot(solo.travel)
        outgoing = campaign._adventurer(member)["outing"]
        self.assertIsNone(outgoing["standing_position"])
        self.assertEqual(outgoing["travel"]["standing_start"], start)
        self.assertEqual(canonical, {key: outgoing["travel"][key] for key in canonical})

        solo.world.tick = solo.travel.end_tick
        solo._arrive()
        arrived = campaign._adventurer(member)["outing"]
        self.assertEqual(arrived["completed"], [outgoing["travel"]])
        self.assertEqual(arrived["standing_position"], outgoing["travel"]["standing_end"])

    def test_taya_walks_and_chats_before_taking_a_contract_after_reload(self):
        campaign = Campaign(0)
        member = "party_taya"
        due = campaign.adventurer_stock[member]["next_outing_tick"]
        for tick in range(1, due):
            campaign.advance(tick * TICK_SECONDS)

        solo = campaign.solo_worlds[member]
        self.assertTrue(any(event.kind == "arrived" and event.details["destination"] != "guild_board"
                            for event in solo.world.events))
        self.assertTrue(any(event.kind == "guild_chat" and event.details["interaction"]["status"] == "completed"
                            for event in solo.world.events))
        self.assertTrue(campaign._adventurer(member)["guild_waiting"])
        self.assertIsNone(solo.quest)

        campaign = load_campaign(dump_campaign(campaign))
        campaign.world.set_paused(False, (due - 1) * TICK_SECONDS)
        for tick in range(due, due + 120):
            campaign.advance(tick * TICK_SECONDS)
        self.assertTrue(any(event.kind == "adventurer_solo_accepted" and event.actor_id == member
                            for event in campaign.world.events))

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
