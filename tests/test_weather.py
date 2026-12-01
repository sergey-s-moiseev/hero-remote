import unittest
from dataclasses import asdict
from math import ceil
from random import Random
from types import SimpleNamespace
from unittest.mock import Mock, patch

from hero_remote.campaign import ADVENTURERS, Campaign
from hero_remote.decisions import prior_scores
from hero_remote.flavor import WEATHER_LINES
from hero_remote.narrative import NarrativeJournal, scene_for
from hero_remote.shared_world import SharedWorld
from hero_remote.solo_adventures import independent_campaign
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.weather import WEATHER_SLOT_TICKS, weather_for
from hero_remote.world import DAY_CYCLE_TICKS, TICK_SECONDS


class WeatherTest(unittest.TestCase):
    def test_first_slot_is_mild_and_lasts_four_game_hours(self):
        self.assertEqual(WEATHER_SLOT_TICKS * 6, DAY_CYCLE_TICKS)
        for seed in range(20):
            initial = weather_for(seed, 0)
            self.assertIn(initial[0], ("clear", "cloudy"))
            self.assertEqual(initial[1], 0)
            self.assertEqual(weather_for(seed, WEATHER_SLOT_TICKS - 1), initial)

    def test_random_access_matches_forward_weather_across_days(self):
        kinds = ("clear", "cloudy", "rain", "fog", "storm")
        weights = (45, 25, 18, 8, 4)
        for seed in (0, 42, 123):
            previous = None
            since = 0
            for index in range(60):
                day, slot = divmod(index, 6)
                rng = Random(f"weather:{seed}:{day}:{slot}")
                if index == 0:
                    expected = rng.choices(kinds[:2], weights[:2])[0]
                elif rng.random() < 0.60:
                    expected = previous
                else:
                    expected = rng.choices(kinds, weights)[0]
                tick = index * WEATHER_SLOT_TICKS
                if expected != previous:
                    since = tick
                kind, since_tick, next_tick = weather_for(seed, tick)
                self.assertEqual((kind, since_tick), (expected, since))
                self.assertEqual(weather_for(seed, next_tick - 1), (kind, since_tick, next_tick))
                following = weather_for(seed, next_tick)
                self.assertNotEqual(following[0], kind)
                self.assertEqual(following[1], next_tick)
                previous = expected

    def test_weather_far_from_world_creation_has_stable_boundaries(self):
        tick = 10**12
        weather = weather_for(42, tick)
        self.assertLessEqual(weather[1], tick)
        self.assertGreater(weather[2], tick)
        self.assertEqual(weather_for(42, weather[1]), weather)

    def test_surface_weather_is_shared_and_continues_while_indoors(self):
        realm = SharedWorld()
        first, second = Campaign(42), Campaign(1)
        realm.attach("first", SimpleNamespace(campaign=first))
        realm.attach("second", SimpleNamespace(campaign=second))
        realm.phase.tick = weather_for(42, 0)[2]
        expected = first.snapshot()["weather"]
        self.assertEqual(expected["kind"], "rain")
        self.assertEqual(second.snapshot()["weather"], expected)
        placement_seed = expected["placement_seed"]
        self.assertNotEqual(placement_seed, realm.roster_seed)
        member = next(iter(ADVENTURERS))
        solo = independent_campaign(first, member, ADVENTURERS[member])
        self.assertEqual(solo._surface_weather(), first._surface_weather())
        for location in ("tavern", "guild_board", "archive"):
            second.location = location
            indoor = second.snapshot()
            self.assertEqual(indoor["weather"],
                             dict(kind="none", since_tick=None, next_tick=None, placement_seed=placement_seed))
            self.assertEqual(indoor["surface_clock"]["weather"], expected["kind"])
            self.assertEqual(indoor["surface_clock"]["weather_since_tick"], expected["since_tick"])
        realm.phase.tick = expected["next_tick"]
        second.location = "square"
        self.assertEqual(second.snapshot()["weather"], first.snapshot()["weather"])
        self.assertEqual(second.snapshot()["weather"]["placement_seed"], placement_seed)
        self.assertNotEqual(second.snapshot()["weather"]["kind"], "rain")

    def test_weather_event_occurs_once_at_change_and_survives_reload(self):
        campaign = Campaign(42)
        transition = weather_for(campaign.seed, 0)[2]
        campaign.world.tick = transition - 1
        campaign.location = "archive"
        with patch("hero_remote.campaign.advance_outings"):
            campaign.advance(transition * TICK_SECONDS)
            campaign = load_campaign(dump_campaign(campaign))
            campaign.advance((transition + 1) * TICK_SECONDS)
        changes = [event for event in campaign.world.events if event.kind == "weather_changed"]
        self.assertEqual(len(changes), 1)
        self.assertEqual(changes[0].tick, transition)
        self.assertEqual(changes[0].details["weather"], "rain")

    def test_only_exposed_travel_is_slower_in_bad_weather(self):
        def travel_time(origin, destination, tick, *, planned=False):
            campaign = Campaign(42)
            campaign.location = origin
            campaign.world.tick = tick
            if planned:
                self.assertTrue(campaign._travel_towards(destination))
            else:
                campaign._move(destination)
            return campaign.travel.end_tick - tick

        for tick, speed in ((800, 0.85), (2400, 0.9), (5600, 0.7)):
            with self.subTest(tick=tick):
                for origin, destination, planned in (("square", "field", False), ("smithy", "field", True)):
                    clear = travel_time(origin, destination, 0, planned=planned)
                    self.assertEqual(travel_time(origin, destination, tick, planned=planned), ceil(clear / speed))
                for origin, destination in (("tavern", "tavern_upper"), ("guild_board", "guild_reception"),
                                            ("archive", "antechamber"), ("dungeon_landing", "dungeon_entry")):
                    self.assertEqual(travel_time(origin, destination, tick), travel_time(origin, destination, 0))

    def test_weather_biases_pastimes_but_not_combat_and_shelter_is_a_choice(self):
        campaign = Campaign(42)
        actions = ("hunt_creek", "guild_chat", "tavern_drink")
        facts = {"variation": dict.fromkeys(actions, 0)}

        def scores(situation, facts, actions):
            observation = campaign._observation("hero", situation, "test", facts, actions, ())
            return prior_scores(observation)

        clear = scores("pastime", facts, actions)
        combat = scores("combat", {}, ("attack", "defend"))
        campaign.world.tick = 800
        rain = scores("pastime", facts, actions)
        self.assertGreater(clear["hunt_creek"], rain["hunt_creek"])
        self.assertGreater(rain["guild_chat"], clear["guild_chat"])
        self.assertEqual(scores("combat", {}, ("attack", "defend")), combat)
        campaign.world.tick = 5600
        self.assertTrue(campaign._consider_weather_shelter())
        self.assertEqual(campaign.pastime["target"], "tavern")
        choice = next(event for event in campaign.world.events if event.kind == "decision")
        self.assertEqual((choice.kind, choice.details["action"], choice.details["weather"]),
                         ("decision", "take_break", "storm"))
        restored = load_campaign(dump_campaign(campaign))
        self.assertEqual(restored.pastime, campaign.pastime)
        self.assertEqual(restored._weather_departure_considered, campaign._weather_departure_considered)

    def test_remarks_reuse_motif_filter_and_keep_cooldown_after_reload(self):
        campaign = Campaign(42)
        campaign.world.tick = 1599
        earlier = campaign.world.record("earlier_reaction", "hero")
        campaign._set_reaction(earlier, "hero", "Отметил в дневнике: дождь идёт по расписанию, отчёт позже.")
        scene = campaign.world.record("arrived", "hero")
        campaign.location = "tavern"
        campaign._maybe_weather_remark((scene,))
        self.assertFalse(any(event.kind == "weather_remark" for event in campaign.world.events))
        campaign.location = "square"
        campaign._maybe_weather_remark((scene,))
        remark = campaign.world.events[-1]
        self.assertEqual(remark.kind, "weather_remark")
        self.assertEqual(remark.details["_reaction"]["line"], WEATHER_LINES["rain"][1])

        campaign = load_campaign(dump_campaign(campaign))
        campaign.world.tick = 1600
        campaign._maybe_weather_remark((scene,))
        self.assertEqual(sum(event.kind == "weather_remark" for event in campaign.world.events), 1)
        campaign.world.tick = 1699
        campaign._maybe_weather_remark((scene,))
        self.assertEqual(sum(event.kind == "weather_remark" for event in campaign.world.events), 2)
        campaign._maybe_weather_remark((scene,))
        self.assertEqual(sum(event.kind == "weather_remark" for event in campaign.world.events), 2)

    def test_narrator_sees_weather_and_forecast_keeps_authored_remark(self):
        campaign = Campaign(42)
        campaign.world.tick = 800
        scene_event = campaign.world.record("arrived", "hero")
        campaign._maybe_weather_remark((scene_event,))
        event = campaign.world.events[-1]
        provider, save_line = Mock(), Mock()
        provider.select.return_value = "Завтра будет гроза."
        journal = NarrativeJournal(provider, save_line=save_line)
        with patch("hero_remote.narrative.Thread") as worker:
            journal.reaction(asdict(event), "world", "Ый")
            call = worker.call_args.kwargs
            call["target"](*call["args"])
        scene, world_id, voice, _ = provider.select.call_args.args
        self.assertEqual(scene.fact, "Идёт дождь.")
        self.assertEqual(scene.lines, WEATHER_LINES["rain"])
        self.assertEqual((world_id, voice["weather"]), ("world", "rain"))
        self.assertEqual(scene_for(event), scene)
        save_line.assert_not_called()
        self.assertIn(journal.entry(event, "world")["speech"]["line"], WEATHER_LINES["rain"])
