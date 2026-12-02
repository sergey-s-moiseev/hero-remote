"""Планировщик маршрутов: конечная цель, обязательные остановки, транзит."""
import json
import unittest
from math import dist

from hero_remote.campaign import ADVENTURERS, Campaign, Quest
from hero_remote.campaign_map import ARRIVALS, SURFACE, next_hop, plan_journey, travel_path
from hero_remote.solo_adventures import independent_campaign
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.terrain import BRIDGES, ENCOUNTERS
from hero_remote.world import TICK_SECONDS


def hop_chain(origin, goal):
    chain = [origin]
    while chain[-1] != goal:
        hop = next_hop(chain[-1], goal)
        if hop == chain[-1]:
            return None
        chain.append(hop)
    return chain


def before_metrics(origin, goal):
    """Прежний походный режим: каждый переход графа — отдельная остановка."""
    campaign = Campaign(42)
    chain = hop_chain(origin, goal)
    length = ticks = 0
    for a, b in zip(chain, chain[1:]):
        path = travel_path(a, b)
        campaign.location = a
        campaign._move(b)
        ticks += campaign.travel.end_tick - campaign.travel.start_tick
        length += sum(dist(p, q) for p, q in zip(path, path[1:]))
    return length, ticks, len(chain) - 2


def run_to_end(campaign, limit=600):
    tick = campaign.world.tick
    for _ in range(limit):
        if not campaign.travel and not campaign.journey and not campaign.world.combat:
            break
        tick += 1
        campaign.advance(tick * TICK_SECONDS)


class JourneyTest(unittest.TestCase):
    def test_charcoal_camp_to_port_is_a_single_transit_leg(self):
        journey = plan_journey("charcoal_camp", "trade_port")
        self.assertIsNotNone(journey)
        self.assertEqual(len(journey.legs), 1)
        leg = journey.legs[0]
        self.assertEqual((leg.origin, leg.destination), ("charcoal_camp", "trade_port"))
        self.assertEqual(journey.stops, ())
        self.assertIn("crossroads", journey.transit)
        self.assertIn("square", journey.transit)
        self.assertIn("smithy", journey.transit)
        self.assertEqual(leg.path[0], ARRIVALS["charcoal_camp"])
        self.assertEqual(leg.path[-1], ARRIVALS["trade_port"])
        self.assertTrue(all(SURFACE.clear(a, b) for a, b in zip(leg.path, leg.path[1:])))

    def test_forge_to_training_field_route(self):
        journey = plan_journey("smithy", "field")
        self.assertIsNotNone(journey)
        self.assertEqual(len(journey.legs), 1)
        self.assertEqual(journey.stops, ())
        self.assertIn("market", journey.transit)
        self.assertIn("square", journey.transit)
        leg = journey.legs[0]
        self.assertTrue(all(SURFACE.clear(a, b) for a, b in zip(leg.path, leg.path[1:])))

    def test_journey_improves_length_time_and_stops(self):
        for origin, goal in (("charcoal_camp", "trade_port"), ("smithy", "field")):
            with self.subTest(origin=origin, goal=goal):
                campaign = Campaign(42)
                campaign.location = origin
                campaign._travel_towards(goal)
                trip = campaign.travel
                self.assertTrue(trip.journey)
                old_length, old_ticks, old_stops = before_metrics(origin, goal)
                path = trip.approach
                self.assertLess(sum(dist(a, b) for a, b in zip(path, path[1:])), old_length)
                self.assertLess(trip.end_tick - trip.start_tick, old_ticks)
                self.assertGreater(old_stops, 0)
                self.assertEqual(trip.destination, goal)

    def test_river_crossing_happens_at_a_bridge(self):
        journey = plan_journey("creek", "forest")
        self.assertIsNotNone(journey)
        self.assertTrue(journey.crossings)
        for crossing in journey.crossings:
            self.assertFalse(SURFACE.river_blocked(crossing))
            self.assertLess(min(dist(crossing, bridge) for bridge in BRIDGES), 3.5)
        leg = journey.legs[0]
        self.assertTrue(all(SURFACE.clear(a, b) for a, b in zip(leg.path, leg.path[1:])))

    def test_detour_when_the_short_way_is_closed(self):
        direct = plan_journey("field", "creek")
        detour = plan_journey("field", "creek", blocked={"crossroads"})
        self.assertIsNotNone(detour)
        self.assertGreater(detour.length, direct.length)
        self.assertNotIn("crossroads", detour.transit)
        self.assertIn("forest", detour.transit)
        for leg in detour.legs:
            self.assertTrue(all(SURFACE.clear(a, b) for a, b in zip(leg.path, leg.path[1:])))
        # Закрытые обходы побережья вокруг единственной тропы не прокладываются.
        self.assertIsNone(plan_journey("smithy", "field", blocked={"market", "coast_road"}))

    def test_ambush_during_journey_cancels_it_and_resumes_after_the_fight(self):
        campaign = Campaign(42)
        campaign.location = "quarry_office"
        campaign._travel_towards("quarry_upper")
        self.assertTrue(campaign.travel.journey)
        intercepted = False
        for tick in range(1, 200):
            campaign.advance(tick * TICK_SECONDS)
            if any(event.kind == "surface_ambush" for event in campaign.world.events):
                intercepted = True
                break
        self.assertTrue(intercepted)
        self.assertIsNone(campaign.journey)

    def test_shortcut_preserves_shelter_near_an_enemy_post(self):
        origin, goal = "square", "river_stones"
        shortcut = plan_journey(origin, goal)
        guarded = plan_journey(origin, goal, risk_posts=(ENCOUNTERS["river_stones"],))
        self.assertLess(shortcut.length, guarded.length)
        self.assertGreater(shortcut.exposed, 0)
        self.assertEqual(guarded.exposed, 0)
        campaign = Campaign(42)
        campaign._travel_towards(goal)
        self.assertEqual(campaign.travel.approach, guarded.path)

    def test_retreat_leaves_the_ambush_site(self):
        campaign = Campaign(42)
        campaign.location = "birch_edge"
        campaign._move("crossroads")
        campaign.world.tick = 1
        campaign.retreating = True
        self.assertFalse(campaign._intercept_travel())
        campaign.retreating = False
        self.assertTrue(campaign._intercept_travel())
        self.assertEqual(campaign.ambush["site"], "birch_edge")

    def test_mid_journey_reload_continues_to_the_goal(self):
        campaign = Campaign(42)
        campaign.location = "charcoal_camp"
        campaign._travel_towards("trade_port", via={"smithy": "закупка"})
        self.assertEqual(campaign.travel.destination, "smithy")
        campaign.advance(TICK_SECONDS)
        campaign = load_campaign(json.loads(json.dumps(dump_campaign(campaign))))
        campaign.world.set_paused(False, campaign.world.tick * TICK_SECONDS)
        self.assertEqual(campaign.travel.destination, "smithy")
        self.assertEqual([leg.destination for leg in campaign.journey.legs], ["trade_port"])
        self.assertEqual(campaign.journey.path[0], ARRIVALS["charcoal_camp"])
        self.assertEqual(campaign.journey.path[-1], ARRIVALS["trade_port"])

        run_to_end(campaign)
        self.assertEqual(campaign.location, "trade_port")
        arrivals = [event.details["destination"] for event in campaign.world.events if event.kind == "arrived"]
        self.assertEqual(arrivals, ["smithy", "trade_port"])
        stops = [event.details for event in campaign.world.events if event.kind == "journey_stop"]
        self.assertEqual(stops, [{"location": "smithy", "goal": "trade_port", "reason": "закупка"}])
        self.assertEqual(sum(event.kind == "trip_started" for event in campaign.world.events), 1)

    def test_transit_places_leave_no_arrival_records(self):
        campaign = Campaign(42)
        campaign.location = "charcoal_camp"
        campaign._travel_towards("trade_port")
        run_to_end(campaign)
        self.assertEqual(campaign.location, "trade_port")
        arrivals = [event.details["destination"] for event in campaign.world.events if event.kind == "arrived"]
        self.assertEqual(arrivals, ["trade_port"])
        self.assertIsNone(campaign.journey)

    def test_return_from_the_cellar_entrance_skips_the_west_post(self):
        campaign = Campaign(42)
        campaign.location = "old_cellar"
        campaign.retreating = True
        campaign._move("square")

        self.assertEqual(campaign.travel.destination, "square")
        self.assertTrue(campaign.travel.journey)
        run_to_end(campaign)
        arrivals = [event.details["destination"] for event in campaign.world.events if event.kind == "arrived"]
        self.assertEqual(arrivals, ["square"])

    def test_departure_from_the_market_goes_straight_to_training(self):
        campaign = Campaign(42)
        campaign.location = "market"
        campaign.quest = Quest(1, "field", "accepted")
        hero = campaign.world.hero
        hero.guild_training, hero.gold, hero.aptitudes = 2, 0, {"brawn": 1}

        campaign._town()

        self.assertEqual(campaign.travel.destination, "field")
        self.assertTrue(campaign.travel.journey)

    def test_solo_adventurer_travels_by_journey(self):
        host = Campaign(42)
        solo = independent_campaign(host, "party_lada", ADVENTURERS["party_lada"])
        solo.location = "charcoal_camp"
        solo._travel_towards("cold_kiln")
        self.assertIsNotNone(solo.travel)
        self.assertTrue(solo.travel.journey)
        run_to_end(solo)
        self.assertEqual(solo.location, "cold_kiln")


if __name__ == "__main__":
    unittest.main()
