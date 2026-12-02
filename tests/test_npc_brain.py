import json
import unittest

from hero_remote.campaign import NPCS, Campaign
from hero_remote.campaign_map import ARRIVALS, GUILD_PLACES, PLACES, VISITS
from hero_remote.npc_brain import (
    BREAK_TICKS,
    HOUR_TICKS,
    ON_CALL,
    PATROL_ROUTES,
    RESIDENT_STOPS,
    TAVERN_STAFF,
    VILLAGERS,
    Needs,
    Npc,
    RoutineContext,
    advance_needs,
    advance_routine,
    decide,
    destination,
    villager_look,
)
from hero_remote.world import DAWN_HOUR, DAY_CYCLE_TICKS
from hero_remote.store import dump_campaign, load_campaign


def at_hour(hour, day=0, minute=0, **kwargs):
    tick = day * DAY_CYCLE_TICKS + (hour - DAWN_HOUR) * HOUR_TICKS + minute * HOUR_TICKS // 60
    return RoutineContext(43, tick, **kwargs)


class NpcRoutineTests(unittest.TestCase):
    def test_lookout_waits_on_duty_for_a_known_quest_recipient(self):
        campaign = Campaign(42)
        campaign.world.tick = at_hour(19).tick
        campaign.location = "east_post"
        campaign.local_goal = "beacon_oil"
        campaign.local_quests["beacon_oil"] = "objective_complete"
        lookout = campaign._npc_profile("east_lookout")
        self.assertFalse(campaign._npc_waits_for_quest(lookout.id, lookout.work, [campaign]))
        campaign.minds[lookout.id].remember(1, "gave_local_quest", ("hero", "beacon_oil"), important=True)
        self.assertTrue(campaign._npc_waits_for_quest(lookout.id, lookout.work, [campaign]))
        self.assertEqual(decide(lookout, at_hour(19, quest_visit=True)), "work")
        self.assertNotEqual(decide(lookout, at_hour(22, quest_visit=True)), "work")

    def test_regular_day_has_meal_walk_work_and_sleep(self):
        npc = Npc("clerk", "town_hall", "house_1")
        self.assertEqual(decide(npc, at_hour(7, minute=25)), "meal")
        walk = at_hour(7, minute=50)
        self.assertEqual(decide(npc, walk), "walk")
        self.assertEqual(destination(npc, walk, "walk"), "town_hall")
        self.assertEqual(decide(npc, at_hour(8)), "work")
        self.assertEqual(decide(npc, at_hour(23)), "sleep")
        self.assertEqual(decide(npc, at_hour(6, day=1)), "sleep")

    def test_weather_changes_one_break_destination_and_visitors_keep_workers_at_post(self):
        npc = Npc("blacksmith", "smithy", "house_1")
        midday = range(at_hour(12).tick, at_hour(16).tick)
        breaks = [tick for tick in midday if decide(npc, RoutineContext(43, tick)) == "break"]
        self.assertEqual(len(breaks), BREAK_TICKS)
        self.assertEqual(breaks, list(range(breaks[0], breaks[0] + BREAK_TICKS)))
        tick = breaks[0]
        self.assertEqual(decide(npc, RoutineContext(43, tick, visitor=True)), "work")
        self.assertEqual(destination(npc, RoutineContext(43, tick), "break"), "square")
        for weather in ("rain", "fog", "storm"):
            context = RoutineContext(43, tick, weather=weather)
            self.assertEqual(decide(npc, context), "break")
            self.assertEqual(destination(npc, context, "break"), "house_1")

    def test_seeded_tavern_evenings_respect_traits_and_needs(self):
        clerk = Npc("clerk", "town_hall", "house_1")
        quiet = Npc("clerk", "town_hall", "house_1", sociability=49)
        evenings = [at_hour(19, day=day) for day in range(7)]
        visits = [context.day for context in evenings if decide(clerk, context) == "tavern"]
        self.assertEqual(len(visits), 3)
        self.assertEqual(visits, [context.day for context in evenings if decide(clerk, context) == "tavern"])
        self.assertTrue(all(decide(quiet, context) == "home" for context in evenings))
        for day in visits:
            self.assertEqual(decide(clerk, at_hour(19, day=day, needs=Needs(sociability=10))), "home")
            self.assertEqual(decide(clerk, at_hour(19, day=day, needs=Needs(fatigue=65))), "home")
            self.assertEqual(decide(quiet, at_hour(19, day=day, needs=Needs(sociability=80))), "tavern")

    def test_service_and_on_call_have_different_evening_obligations(self):
        for actor in TAVERN_STAFF:
            npc = Npc(actor, "tavern", "house_1")
            for hour in range(24):
                with self.subTest(actor=actor, hour=hour):
                    context = at_hour(hour, needs=Needs(fatigue=100))
                    self.assertEqual(decide(npc, context), "work")
        for actor in ON_CALL:
            npc = Npc(actor, "hospital", "house_1")
            self.assertEqual(decide(npc, at_hour(23)), "sleep")
            self.assertEqual(decide(npc, at_hour(23, duty_event=True)), "work")

    def test_tavern_and_guild_staff_return_to_their_posts_from_old_saved_routines(self):
        campaign = Campaign(42)
        campaign.world.tick = at_hour(2).tick
        for actor, work in (("innkeeper", "tavern"), ("tavern_server", "tavern"), ("guild_server", "guild_board")):
            campaign.npc_life[actor] = {"activity": "sleep", "location": "house_2", "transition": None,
                                        "needs": {"fatigue": 100, "sociability": 50}, "hour": 20}
            self.assertTrue(campaign._npc_at_office(actor, work))
        campaign._advance_npc_life()
        for actor in TAVERN_STAFF:
            self.assertEqual(campaign.npc_life[actor]["activity"], "work")
            self.assertIsNone(campaign.npc_life[actor]["transition"])

    def test_patrol_rotates_without_switching_at_midnight_or_dawn(self):
        guards = [Npc(actor, route[0], route[0]) for actor, route in PATROL_ROUTES.items()]
        duty = []
        for day in range(3):
            evening = at_hour(23, day=day)
            expected = [guard.id for guard in guards if decide(guard, evening) == "patrol"]
            self.assertEqual(len(expected), 1)
            duty.extend(expected)
            for hour in (0, 5, 6):
                context = at_hour(hour, day=day + 1)
                self.assertEqual([guard.id for guard in guards if decide(guard, context) == "patrol"], expected)
            self.assertTrue(all(decide(guard, at_hour(7, day=day + 1)) == "work" for guard in guards))
            patrol = next(guard for guard in guards if guard.id == expected[0])
            self.assertIn(destination(patrol, evening, "patrol"), PLACES)
        self.assertEqual(duty, list(PATROL_ROUTES))

    def test_fatigue_forces_sleep_and_needs_follow_activity(self):
        npc = Npc("clerk", "town_hall", "house_1")
        needs = advance_needs(Needs(89, 49), "work")
        self.assertEqual(needs, Needs(90, 50))
        self.assertEqual(decide(npc, at_hour(11, needs=needs)), "sleep")
        self.assertEqual(advance_needs(Needs(19, 50), "sleep", hours=8), Needs(0, 50))
        self.assertEqual(advance_needs(Needs(20, 20), "tavern", hours=2), Needs(22, 14))


class VillagePopulationTests(unittest.TestCase):
    def test_ten_reproducible_unnamed_residents(self):
        self.assertEqual([npc.id for npc in VILLAGERS], [f"villager_{number}" for number in range(1, 11)])
        looks = [villager_look(43, npc) for npc in VILLAGERS]
        self.assertEqual(looks, [villager_look(43, npc) for npc in VILLAGERS])
        self.assertNotEqual(looks, [villager_look(44, npc) for npc in VILLAGERS])
        self.assertTrue(all("appearance" in look and "name" not in look for look in looks))

    def test_residents_walk_between_places_and_half_visit_tavern(self):
        for npc in VILLAGERS:
            stops = {destination(npc, at_hour(hour), "break") for hour in range(8, 18)}
            self.assertEqual(stops, set(RESIDENT_STOPS))
            self.assertTrue(all(place in PLACES for place in stops))
        for day in range(7):
            context = at_hour(20, day=day)
            self.assertEqual(sum(decide(npc, context) == "tavern" for npc in VILLAGERS), 5)
            for npc in VILLAGERS:
                night = at_hour(23, day=day)
                self.assertEqual(decide(npc, night), "sleep")
                self.assertEqual(destination(npc, night, "sleep"), npc.home)


class CampaignNpcMotionTests(unittest.TestCase):
    def test_every_named_npc_has_a_route_from_work_to_inside_a_house(self):
        for actor, (_, work, home) in NPCS.items():
            with self.subTest(actor=actor):
                self.assertIn(home, {"house_1", "house_2", "house_3", "house_4"})
                self.assertNotEqual(work, home)
                context = at_hour(23)
                npc = Npc(actor, work, home)
                state = advance_routine(npc, context, None, activity="work")
                transition = advance_routine(npc, context, state, activity="sleep")["transition"]
                path = tuple(tuple(point) for point in transition["path"])
                self.assertEqual(path[-len(VISITS[home]):], VISITS[home])
                if work in GUILD_PLACES:
                    self.assertIn(ARRIVALS["guild_gate"], path)

    def test_outdoor_worker_walks_home_before_sleep_and_leaves_in_the_morning(self):
        campaign = Campaign(43)
        world = campaign.world
        world.tick = at_hour(23).tick
        campaign.npc_life["ferryman"] = {"activity": "work", "location": "ferry", "transition": None,
                                         "needs": {"fatigue": 0, "sociability": 50}, "hour": world.tick // HOUR_TICKS}
        campaign._advance_npc_life()
        node = campaign._npc_present("ferryman")
        route = node["transition"]
        self.assertEqual((node["routine"], route["from"], route["to"]), ("walk", "ferry", "house_3"))
        self.assertEqual(tuple(route["target"]), ARRIVALS["house_3"])
        restored = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        restored.world.tick = route["end_tick"] - 1
        self.assertEqual(restored._npc_present("ferryman")["routine"], "walk")
        restored.world.tick += 1
        sleeper = restored._npc_present("ferryman")
        self.assertEqual((sleeper["routine"], sleeper["location"]), ("sleep", "house_3"))
        restored.world.tick = at_hour(8, day=1).tick
        restored._advance_npc_life()
        departure = restored._npc_present("ferryman")
        self.assertEqual((departure["routine"], departure["transition"]["from"], departure["transition"]["to"]),
                         ("walk", "house_3", "ferry"))

    def test_old_save_with_outdoor_sleeper_keeps_them_standing_until_the_route_begins(self):
        campaign = Campaign(43)
        campaign.world.tick = at_hour(23).tick
        campaign.npc_life["dockworker"] = {"activity": "sleep", "location": "sea_pier", "transition": None,
                                           "needs": {"fatigue": 10, "sociability": 50},
                                           "hour": campaign.world.tick // HOUR_TICKS}
        restored = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        self.assertEqual(restored._npc_present("dockworker")["routine"], "idle")
        restored._advance_npc_life()
        node = restored._npc_present("dockworker")
        self.assertEqual((node["routine"], node["transition"]["from"], node["transition"]["to"]),
                         ("walk", "sea_pier", "house_2"))

    def test_on_call_worker_leaves_the_house_without_teleporting(self):
        campaign = Campaign(43)
        campaign.world.tick = at_hour(23).tick
        campaign._advance_npc_life()
        self.assertEqual(campaign._npc_present("physician")["location"], "house_3")
        campaign.location = "hospital"
        campaign.world.hero.hp = 40
        self.assertFalse(campaign._npc_at_office("physician", "hospital"))
        self.assertTrue(campaign._rest())
        self.assertIsNone(campaign.travel)
        self.assertEqual(campaign.world.hero.hp, 40)
        campaign.world.tick += 1
        campaign._advance_npc_life()
        node = campaign._npc_present("physician")
        self.assertEqual((node["routine"], node["transition"]["from"], node["transition"]["to"]),
                         ("walk", "house_3", "hospital"))
        campaign.world.tick = node["transition"]["end_tick"]
        campaign._advance_npc_life()
        self.assertTrue(campaign._npc_at_office("physician", "hospital"))
        self.assertTrue(campaign._rest())
        self.assertGreater(campaign.world.hero.hp, 40)

    def test_workplace_unavailable_during_a_persisted_transition(self):
        campaign = Campaign(43)
        start, finish = at_hour(7, minute=20), at_hour(7, minute=35)
        campaign.world.tick = start.tick
        campaign._advance_npc_life()
        self.assertEqual(campaign._npc_present("clerk")["location"], "house_1")

        campaign.world.tick = finish.tick
        campaign._advance_npc_life()
        moving = campaign._npc_present("clerk")
        self.assertEqual(moving["routine"], "walk")
        self.assertIsNone(moving["location"])
        self.assertFalse(campaign._npc_at_office("clerk", "town_hall"))
        self.assertEqual((moving["transition"]["from"], moving["transition"]["to"]), ("house_1", "town_hall"))
        self.assertGreater(len(moving["transition"]["path"]), 1)

        restored = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        restored.world.tick = moving["transition"]["end_tick"] - 1
        self.assertFalse(restored._npc_at_office("clerk", "town_hall"))
        restored.world.tick = at_hour(8).tick
        restored._advance_npc_life()
        self.assertTrue(restored._npc_at_office("clerk", "town_hall"))

    def test_routine_updates_without_a_provider_and_population_is_bounded(self):
        campaign = Campaign(43)

        def unexpected(_observation):
            self.fail("routine must not query the decision provider")

        campaign.decide = unexpected
        campaign.world.tick = at_hour(19).tick
        campaign._advance_npc_life()
        snapshot = campaign.snapshot()
        self.assertEqual(len(snapshot["npcs"]), 25)
        self.assertEqual(len(snapshot["extras"]), 10)
        self.assertEqual(sum(extra["routine"] == "tavern" for extra in snapshot["extras"]), 5)
        self.assertLess(len(json.dumps((snapshot["npcs"], snapshot["extras"]))), 32_000)
