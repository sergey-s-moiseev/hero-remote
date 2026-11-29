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
        with patch("hero_remote.possession.Random") as rng:
            rng.return_value.randrange.return_value = 0
            campaign.possession.suggest("look")
        self.assertEqual(world.prana, 95)
        self.assertEqual(world.hero.gold, gold + 8)
        with self.assertRaises(ValueError):
            campaign.possession.suggest("look")
        self.assertEqual(world.prana, 95)

        loaded = load_campaign(dump_campaign(campaign))
        loaded.world.set_paused(False, 0)
        self.assertIsNone(loaded.possession.active)
        loaded.possession.start("second", "tab")
        with patch("hero_remote.possession.Random") as rng:
            loaded.possession.suggest("look")
            rng.assert_not_called()
        self.assertEqual(loaded.world.hero.gold, gold + 8)
        self.assertEqual(loaded.world.prana, 90)

    def test_route_impulse_charges_only_when_considered(self):
        campaign = Campaign(42)
        world = campaign.world
        world.set_paused(False, 0)
        campaign.possession.start("control", "tab")
        campaign.possession.suggest("caution")
        self.assertEqual(world.prana, 100)
        with patch.object(world.rng, "randrange", return_value=0):
            self.assertEqual(campaign._choose_surface_route("shortcut", "road"), "road")
        self.assertEqual(world.prana, 96)
        self.assertEqual(world.events[-1].details, {"impulse": "caution", "result": "accepted", "cost": 4})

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

    def test_hurry_is_free_when_health_drops_and_prana_must_survive_payment(self):
        campaign = Campaign(42)
        world = campaign.world
        world.set_paused(False, 0)
        campaign.possession.start("control", "tab")
        world.prana = 4
        with self.assertRaisesRegex(ValueError, "больше 4"):
            campaign.possession.suggest("hurry")
        world.prana = 20
        hero = world.hero
        hero.hp = hero.max_hp // 2
        with self.assertRaisesRegex(ValueError, "75%"):
            campaign.possession.suggest("hurry")
        hero.hp = hero.max_hp
        campaign.possession.suggest("hurry", "request")
        hero.hp = hero.max_hp // 2
        self.assertIsNone(campaign.possession.choose_route("shortcut", "road"))
        self.assertEqual(world.prana, 20)
        self.assertEqual(campaign.possession.receipts["tab", "control", "request"]["result"], "expired")

    def test_pending_impulse_expires_at_twelve_seconds_without_payment(self):
        campaign = Campaign(42)
        world = campaign.world
        world.set_paused(False, 0)
        campaign.possession.start("control", "tab")
        campaign.possession.suggest("caution", "request")
        deadline = campaign.possession.active.expires_tick
        self.assertEqual(deadline - world.tick, 48)
        world.tick = deadline - 1
        campaign.possession.advance()
        self.assertTrue(campaign.possession.route_pending())
        world.tick += 1
        campaign.possession.advance()
        self.assertFalse(campaign.possession.route_pending())
        self.assertEqual(world.prana, 99)
        self.assertEqual(campaign.possession.receipts["tab", "control", "request"]["cost"], 0)

    def test_rest_uses_the_normal_tavern_price_and_pays_for_one_impulse(self):
        campaign = Campaign(42)
        campaign.location = "tavern_upper"
        world = campaign.world
        world.set_paused(False, 0)
        world.tick = DAYLIGHT_TICKS + 1
        world.hero.hp = world.hero.max_hp // 2
        world.hero.gold = 40
        campaign.possession.start("control", "tab")
        campaign.possession.suggest("rest")
        with patch.object(world.rng, "randrange", return_value=0):
            self.assertTrue(campaign.possession.consider_rest())
        self.assertTrue(campaign.possession.sleeping())
        self.assertEqual(world.hero.gold, 40 - world.balance.tavern_rest_cost)
        self.assertEqual(world.prana, 95)
        self.assertFalse(campaign.possession.consider_rest())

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
            self.assertEqual(snapshot["divine_trust"], 50)
            self.assertEqual([event["details"]["reason"] for event in snapshot["events"]
                              if event["kind"] == "possession_ended"], ["connection"])
            balance = snapshot["prana"]
            now += TICK_SECONDS
            self.assertEqual(store.heartbeat(owner, "second", 3, True)["prana"], balance)
            store.close()
