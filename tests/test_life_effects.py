import unittest
from concurrent.futures import Future
from types import SimpleNamespace
from unittest.mock import patch

from hero_remote.campaign import Campaign, Quest
from hero_remote.life_effects import advance_environment, counter_weight, learning_weight, record_battle
from hero_remote.status_effects import LIFE_EFFECTS
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import DAYLIGHT_TICKS, RECOVERY_DESTINATION, TICK_SECONDS, World


class LifeEffectsTest(unittest.TestCase):
    def test_quest_purpose_expires_and_requires_a_new_quest_after_cooldown(self):
        campaign = Campaign(42)
        campaign.location = "guild_reception"

        def accept(quest_id):
            campaign.quest = Quest(quest_id, "field", "available", 1)
            with patch.object(campaign, "_decide_behavior", return_value=SimpleNamespace(action_id="accept_quest")):
                campaign._accept_quest(campaign.quest)
            campaign._advance_life()

        accept(1)
        world = campaign.world
        self.assertEqual(world.effect_modifier("courage"), 5)
        self.assertEqual(world.effect_modifier("learning"), 0)
        self.assertEqual(world.effect_modifier("find"), 0)
        expires = world.status_effects["mood"].expires_tick
        self.assertEqual(expires - world.tick, 60 / TICK_SECONDS)

        world.tick = expires
        world._tick_status_effects()
        campaign = load_campaign(dump_campaign(campaign))
        world = campaign.world
        accept(2)
        self.assertNotIn("mood", world.status_effects)
        world.tick = int(300 / TICK_SECONDS)
        campaign._advance_life()
        self.assertNotIn("mood", world.status_effects)
        accept(3)
        self.assertEqual(world.status_effects["mood"].effect_id, "purpose")

    def test_old_permanent_purpose_is_removed_during_load(self):
        campaign = Campaign(42)
        campaign.quest = Quest(1, "field", "accepted", 1)
        campaign.world.apply_life_status("purpose", "guild_quest")
        saved = dump_campaign(campaign)
        saved["world"]["status_effects"]["mood"]["expires_tick"] = None
        saved["world"]["tick"] = int(120 / TICK_SECONDS)
        restored = load_campaign(saved)
        self.assertNotIn("mood", restored.world.status_effects)
        restored._advance_life()
        self.assertNotIn("mood", restored.world.status_effects)

    def test_three_beers_then_hangover_persists_across_save(self):
        campaign = Campaign(42)
        world = campaign.world
        for expected, level in (("tipsy", 1), ("drunk", 2), ("legless", 3)):
            self.assertTrue(world.drink_tavern_beer())
            self.assertEqual(world.status_effects["drink"].effect_id, expected)
            self.assertEqual(world.status_effects["drink"].level, level)
        self.assertFalse(world.drink_tavern_beer())
        self.assertEqual(world.effect_modifier("learning"), -40)
        self.assertEqual(world.effect_modifier("magic"), -2)
        campaign = load_campaign(dump_campaign(campaign))
        world = campaign.world
        world.tick = world.status_effects["drink"].expires_tick - 1
        world.set_paused(False, 0)
        world.advance(1)
        self.assertEqual(world.status_effects["drink"].effect_id, "hangover")
        self.assertEqual(world.effect_modifier("healing"), -20)
        self.assertTrue(any(event.kind == "status_removed" for event in world.events))

    def test_paid_sleep_at_least_one_minute_and_wakeup_from_positive_sign(self):
        campaign = Campaign(42)
        campaign.location = "tavern_upper"
        world = campaign.world
        world.tick = DAYLIGHT_TICKS
        world.apply_life_status("sleepless", "no_sleep")
        self.assertTrue(campaign._consider_life_response(0))
        self.assertEqual(campaign.rest_until - world.tick, 60 / TICK_SECONDS)
        world.tick = campaign.rest_until
        campaign._check_rest()
        self.assertEqual(world.effect_modifier("learning"), 25)
        self.assertEqual(world.status_effects["sleep"].effect_id, "rested")

        world.tick = DAYLIGHT_TICKS
        self.assertTrue(campaign._book_tavern_room())
        sign = campaign.intervene("positive", "wake", 0)
        self.assertIn("wakeup_line", sign.details)
        self.assertEqual(world.status_effects["sleep"].effect_id, "broken_sleep")
        self.assertEqual(world.effect_modifier("learning"), -15)
        self.assertIn("broken_sleep", campaign.minds["hero"].recent[-1].tags)

    def test_soaked_after_a_minute_then_shelter_starts_drying(self):
        campaign = Campaign(42)
        campaign.location = "square"
        world = campaign.world
        def rain():
            advance_environment(world, campaign.life_state, underground=False, exposed=True, weather="rain")
        rain()
        world.tick = int(60 / TICK_SECONDS) - 1
        rain()
        self.assertNotIn("weather", world.status_effects)
        world.tick += 1
        rain()
        self.assertEqual(world.status_effects["weather"].effect_id, "soaked")
        self.assertEqual(world.effect_modifier("travel_time"), 10)
        with patch.object(campaign, "_surface_weather", return_value=("rain", 0, world.tick + 100)):
            self.assertTrue(campaign._consider_life_response(0))
        self.assertEqual(campaign.pastime["action"], "weather_shelter")
        advance_environment(world, campaign.life_state, underground=False, exposed=False, weather="none")
        self.assertEqual(world.status_effects["weather"].expires_tick, world.tick + int(120 / TICK_SECONDS))

    def test_hospital_removes_hangover_without_requiring_a_wound(self):
        campaign = Campaign(42)
        campaign.location = RECOVERY_DESTINATION
        world = campaign.world
        world.hero.hp = world.hero.max_hp
        world.hero.gold = 50
        world.apply_life_status("hangover", "after_drinking")
        with patch.object(campaign, "_npc_at_office", return_value=True):
            self.assertTrue(campaign._consider_life_response(0))
        self.assertNotIn("drink", world.status_effects)
        self.assertEqual(world.status_effects["fight"].effect_id, "treated")

    def test_timed_and_event_only_statuses_and_modifiers_stack(self):
        world = World(42)
        state = {}
        for _ in range(3):
            record_battle(world, state, won=True, defeated=False, fled=False)
        self.assertEqual(world.status_effects["fight"].effect_id, "on_a_roll")
        self.assertEqual(world.effect_modifier("damage"), 1)
        record_battle(world, state, won=False, defeated=False, fled=True)
        self.assertNotIn("fight", world.status_effects)
        world.apply_life_status("sleepless", "no_sleep")
        world.apply_life_status("full", "tavern_meal")
        world.tick = 10_000
        world.advance(0)
        self.assertEqual(world.status_effects["sleep"].effect_id, "sleepless")
        self.assertNotIn("food", world.status_effects)
        self.assertEqual(world.effect_modifier("learning"), -30)

    def test_atlas_contract_and_urgency_and_learning_limits(self):
        self.assertEqual(len(LIFE_EFFECTS), 30)
        campaign = Campaign(42)
        campaign.world.apply_life_status("tipsy", "tavern_drink")
        row = next(status for status in campaign.snapshot()["status_effects"] if status["id"] == "tipsy")
        self.assertEqual((row["tone"], row["level"], row["atlas_index"]), ("buff", 1, 0))
        self.assertEqual(counter_weight(80, True), 40)
        self.assertEqual(learning_weight(25), 1.25)
        self.assertEqual(learning_weight(-800), .25)
        self.assertEqual(learning_weight(800), 1.25)

    def test_life_review_reuses_the_bounded_review_path(self):
        campaign = Campaign(42)
        future = Future()
        with patch.object(campaign, "submit_sign_analysis", return_value=future) as submit:
            campaign.world.apply_life_status("hangover", "after_drinking")
            campaign.world.remove_status("drink", reason="hospital")
            campaign.world.tick += 1
            campaign.world.apply_life_status("hangover", "after_drinking")
            submit.assert_called_once()
            self.assertEqual(submit.call_args.args[0]["review_type"], "life")
        self.assertTrue(campaign._life_rule("hangover"))
        future.set_result(({"rule": False}, None, ["jev"]))
        campaign._collect_life_analysis()
        self.assertFalse(campaign._life_rule("hangover"))
