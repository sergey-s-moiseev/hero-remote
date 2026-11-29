import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from hero_remote.campaign import Campaign
from hero_remote.session import LEASE_SECONDS, SessionStore
from hero_remote.store import dump_campaign, load_campaign
from hero_remote.world import DAYLIGHT_TICKS, TICK_SECONDS


class PossessionTests(unittest.TestCase):
    def test_active_ticks_charge_sleep_and_exhaustion_applies_trust_penalty_once(self):
        campaign = Campaign(42)
        world = campaign.world
        campaign.location = "tavern_upper"
        campaign.rest_until = world.tick + 20
        world.set_paused(False, 0)
        campaign.possession.start("control", "tab")
        world.prana = 0.5
        campaign.advance(TICK_SECONDS)
        self.assertEqual(world.prana, 0.25)
        self.assertEqual(campaign.possession.rate(), 1)

        world.set_paused(True, TICK_SECONDS)
        campaign.advance(2 * TICK_SECONDS)
        self.assertEqual(world.prana, 0.25)
        world.set_paused(False, 2 * TICK_SECONDS)
        campaign.advance(3 * TICK_SECONDS)
        campaign.advance(4 * TICK_SECONDS)

        self.assertIsNone(campaign.possession.active)
        self.assertEqual(world.prana, 0)
        self.assertEqual(campaign.minds["hero"].trust, 45)
        self.assertEqual(campaign.rest_until, 20)
        self.assertEqual([event.details for event in world.events if event.kind == "possession_ended"],
                         [{"reason": "depleted", "trust_loss": 5}])

    def test_search_loot_and_attempt_survive_save_without_reopening_possession(self):
        campaign = Campaign(42)
        campaign.location = "field"
        world = campaign.world
        world.set_paused(False, 0)
        gold = world.hero.gold
        campaign.possession.start("first", "tab")
        with patch("hero_remote.possession.Random") as rng, patch.object(world.rng, "randint", return_value=5):
            rng.return_value.randrange.return_value = 0
            campaign.possession.suggest("look")
            campaign.possession.suggest("look")
            rng.assert_called_once()
        self.assertEqual(world.prana, 100)
        self.assertEqual(world.hero.gold, gold + 8)
        self.assertEqual(campaign.minds["hero"].trust, 40)

        loaded = load_campaign(dump_campaign(campaign))
        loaded.world.set_paused(False, 0)
        self.assertIsNone(loaded.possession.active)
        loaded.possession.start("second", "tab")
        with patch("hero_remote.possession.Random") as rng, patch.object(loaded.world.rng, "randint", return_value=15):
            loaded.possession.suggest("look")
            rng.assert_not_called()
        self.assertEqual(loaded.world.hero.gold, gold + 8)
        self.assertEqual(loaded.world.prana, 100)
        self.assertEqual(loaded.minds["hero"].trust, 25)

    def test_route_impulse_charges_trust_when_sent_and_keeps_its_cost_on_resolution(self):
        campaign = Campaign(42)
        world = campaign.world
        world.set_paused(False, 0)
        campaign.possession.start("control", "tab")
        world.prana = 0.5
        with patch.object(world.rng, "randint", return_value=5):
            campaign.possession.suggest("caution", "request")
        self.assertEqual(campaign.minds["hero"].trust, 45)
        self.assertEqual(campaign.possession.receipts["tab", "control", "request"]["trust_cost"], 5)
        with patch.object(world.rng, "randrange", return_value=0):
            self.assertEqual(campaign._choose_surface_route("shortcut", "road"), "road")
        self.assertEqual(world.prana, 0.5)
        self.assertEqual(campaign.minds["hero"].trust, 45)
        self.assertEqual(world.events[-1].details, {"impulse": "caution", "result": "accepted", "trust_cost": 5})

    def test_prayer_ejects_before_gain_without_penalty(self):
        campaign = Campaign(42)
        campaign.location = "temple"
        world = campaign.world
        world.set_paused(False, 0)
        campaign.possession.start("control", "tab")
        world.prana = 60
        campaign._pray()

        self.assertIsNone(campaign.possession.active)
        self.assertEqual(world.prana, 76)
        self.assertEqual(campaign.minds["hero"].trust, 50)
        self.assertEqual([event.kind for event in world.events if event.kind in ("possession_ended", "prayer")],
                         ["possession_ended", "prayer"])

    def test_hurry_is_charged_even_when_health_prevents_it(self):
        campaign = Campaign(42)
        world = campaign.world
        world.set_paused(False, 0)
        campaign.possession.start("control", "tab")
        world.prana = 4
        hero = world.hero
        hero.hp = hero.max_hp // 2
        with patch.object(world.rng, "randint", return_value=10):
            campaign.possession.suggest("hurry", "request")
        self.assertEqual(campaign.possession.receipts["tab", "control", "request"]["result"], "missed")
        self.assertEqual(world.prana, 4)
        self.assertEqual(campaign.minds["hero"].trust, 40)

    def test_multiple_impulses_replace_pending_request_and_expire_without_refund(self):
        campaign = Campaign(42)
        world = campaign.world
        world.set_paused(False, 0)
        campaign.possession.start("control", "tab")
        with patch.object(world.rng, "randint", side_effect=(5, 15)):
            campaign.possession.suggest("hurry", "first")
            campaign.possession.suggest("caution", "second")
        self.assertEqual(campaign.possession.receipts["tab", "control", "first"]["result"], "superseded")
        deadline = campaign.possession.active.expires_tick
        self.assertEqual(deadline - world.tick, 48)
        world.tick = deadline - 1
        campaign.possession.advance()
        self.assertTrue(campaign.possession.route_pending())
        world.tick += 1
        campaign.possession.advance()
        self.assertFalse(campaign.possession.route_pending())
        self.assertEqual(world.prana, 99)
        self.assertEqual(campaign.possession.receipts["tab", "control", "second"],
                         {"impulse": "caution", "result": "expired", "trust_cost": 15})
        self.assertEqual(campaign.minds["hero"].trust, 30)

    def test_rest_uses_the_normal_tavern_price_and_impulses_still_work_during_sleep(self):
        campaign = Campaign(42)
        campaign.location = "tavern_upper"
        world = campaign.world
        world.set_paused(False, 0)
        world.tick = DAYLIGHT_TICKS + 1
        world.hero.hp = world.hero.max_hp // 2
        world.hero.gold = 40
        campaign.possession.start("control", "tab")
        with patch.object(world.rng, "randint", return_value=5):
            campaign.possession.suggest("rest")
        with patch.object(world.rng, "randrange", return_value=0):
            self.assertTrue(campaign.possession.consider_rest())
        self.assertTrue(campaign.possession.sleeping())
        self.assertEqual(world.hero.gold, 40 - world.balance.tavern_rest_cost)
        with patch.object(world.rng, "randint", return_value=5):
            campaign.possession.suggest("rest", "asleep")
        self.assertEqual(world.prana, 100)
        self.assertEqual(campaign.minds["hero"].trust, 40)
        self.assertEqual(campaign.possession.receipts["tab", "control", "asleep"]["result"], "missed")

    def test_trust_below_fifteen_ejects_before_impulse_effect(self):
        campaign = Campaign(42)
        campaign.location = "field"
        campaign.minds["hero"].trust = 20
        world = campaign.world
        campaign.possession.start("control", "tab")
        with patch.object(world.rng, "randint", return_value=5):
            campaign.possession.suggest("look", "at-threshold")
            self.assertEqual(campaign.minds["hero"].trust, 15)
            self.assertIsNotNone(campaign.possession.active)
            campaign.possession.suggest("look", "ejected")
        self.assertEqual(campaign.minds["hero"].trust, 10)
        self.assertEqual(world.prana, 0)
        self.assertIsNone(campaign.possession.active)
        self.assertEqual(world.events[-1].details, {"reason": "low_trust", "trust_loss": 0})
        self.assertEqual(campaign.possession.receipts["tab", "control", "ejected"]["result"], "ejected")

    def test_entry_at_low_trust_immediately_ejects(self):
        campaign = Campaign(42)
        campaign.minds["hero"].trust = 14
        campaign.possession.start("control", "tab")
        self.assertIsNone(campaign.possession.active)
        self.assertEqual(campaign.world.prana, 0)
        self.assertEqual(campaign.minds["hero"].trust, 14)

    def test_only_the_controlling_tab_can_use_possession_and_losing_it_stops_burn(self):
        with TemporaryDirectory() as directory:
            now = 100.0
            store = SessionStore(Path(directory) / "worlds.sqlite", clock=lambda: now)
            self.addCleanup(store.close)
            owner = store.create("Тихомир", "male", 42)
            with self.assertRaises(ValueError):
                store.control_possession(owner, "unseen", "control", "start")
            store.heartbeat(owner, "first", 1, True)
            mode = store.control_possession(owner, "first", "control", "start")["possession"]
            self.assertTrue(mode["yours"])
            self.assertEqual(store.heartbeat(owner, "second", 1, True)["possession"],
                             {"active": True, "yours": False})
            with self.assertRaises(ValueError):
                store.control_possession(owner, "second", "control", "stop")
            with self.assertRaises(ValueError):
                store.control_possession(owner, "second", "other", "start")
            queued = store.control_possession(owner, "first", "control", "impulse", "caution", "request")
            repeated = store.control_possession(owner, "first", "control", "impulse", "caution", "request")
            self.assertEqual(queued["possession_receipt"], repeated["possession_receipt"])
            self.assertIsNone(store.intervene(owner, "positive", "new-sign")["intervention"])

            now += LEASE_SECONDS + TICK_SECONDS
            snapshot = store.heartbeat(owner, "second", 2, True)
            self.assertFalse(snapshot["possession"]["active"])
            self.assertEqual(snapshot["divine_trust"], 50 - queued["possession_receipt"]["trust_cost"])
            self.assertEqual([event["details"]["reason"] for event in snapshot["events"]
                              if event["kind"] == "possession_ended"], ["connection"])
            balance = snapshot["prana"]
            now += TICK_SECONDS
            self.assertEqual(store.heartbeat(owner, "second", 3, True)["prana"], balance)
            store.close()
