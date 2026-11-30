import unittest
from concurrent.futures import Future
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from hero_remote.campaign import Campaign, Quest
from hero_remote.decisions import Decision
from hero_remote.possession import look_chance
from hero_remote.possession_scenes import select_inspection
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

    def test_search_charges_only_prana_and_is_seeded_once_a_day_after_reload(self):
        campaign = Campaign(42)
        campaign.location = "field"
        world = campaign.world
        gold = world.hero.gold
        campaign.possession.start("first", "tab")
        accept = Decision("impulse_accept", "accept")
        with patch("hero_remote.possession.Random") as rng, patch.object(campaign, "_decide_impulse", return_value=accept):
            rng.return_value.randrange.return_value = 0
            rng.return_value.randint.return_value = 12
            campaign.possession.suggest("look", "first")
            campaign.possession.suggest("look", "second")
            rng.assert_called_once()
        self.assertEqual(world.prana, 90)
        self.assertEqual(world.hero.gold, gold + 12)
        self.assertEqual(campaign.minds["hero"].trust, 52)

        loaded = load_campaign(dump_campaign(campaign))
        loaded.world.set_paused(False, 0)
        self.assertIsNone(loaded.possession.active)
        loaded.possession.start("second", "tab")
        with patch("hero_remote.possession.Random") as rng, patch.object(loaded, "_decide_impulse", return_value=accept):
            loaded.possession.suggest("look", "third")
            rng.assert_not_called()
        self.assertEqual(loaded.world.hero.gold, gold + 12)
        self.assertEqual(loaded.world.prana, 85)
        self.assertEqual(loaded.minds["hero"].trust, 52)
        self.assertEqual(look_chance(100, "rain"), 30)
        self.assertEqual(look_chance(100, "fog"), 30)
        self.assertLessEqual(look_chance(100, "clear"), 70)

    def test_inspection_selects_closest_object_ahead_and_is_free_when_empty(self):
        objects = [{"id": "behind", "position": (-.8, 0)}, {"id": "nearest", "position": (1, 0)},
                   {"id": "further", "position": (2, 0)}]
        self.assertEqual(select_inspection(objects, (0, 0), (1, 0))["id"], "nearest")
        campaign = Campaign(42)
        campaign.location = "forest"
        campaign.possession.start("control", "tab")
        state = campaign.possession.snapshot("tab")["impulses"]["inspect"]
        self.assertEqual(state["state"], "unavailable")
        campaign.possession.suggest("inspect", "request")
        receipt = campaign.possession.receipts["tab", "control", "request"]
        self.assertEqual(receipt["reason"], "Тут и смотреть не на что")
        self.assertEqual(receipt["prana_cost"], 0)
        self.assertEqual(campaign.world.prana, 100)
        self.assertEqual(campaign.minds["hero"].trust, 50)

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

    def test_refused_impulse_is_free_and_fourth_request_is_busy(self):
        campaign = Campaign(42)
        campaign.possession.start("control", "tab")
        refusal = Decision("impulse_principle", "principle")
        with patch.object(campaign, "_decide_impulse", return_value=refusal) as decide:
            for request in ("one", "two", "three", "four"):
                campaign.possession.suggest("look", request)
            self.assertEqual(decide.call_count, 3)
        self.assertEqual(campaign.possession.snapshot("tab")["impulses"]["look"]["state"], "busy")
        self.assertEqual(campaign.possession.receipts["tab", "control", "three"]["result"], "refused")
        self.assertEqual(campaign.possession.receipts["tab", "control", "four"]["result"], "busy")
        self.assertEqual(campaign.world.prana, 100)
        self.assertEqual(campaign.minds["hero"].trust, 50)

    def test_unwind_reacts_by_place_and_replay_preserves_outcome(self):
        campaign = Campaign(42)
        campaign.location = "creek"
        campaign.possession.start("control", "tab")
        with patch.object(campaign, "_decide_impulse", return_value=Decision("impulse_accept", "accept")):
            campaign.possession.suggest("unwind", "same")
            repeated = campaign.possession.suggest("unwind", "same")
        self.assertEqual(repeated["activity"], "skip_stone")
        self.assertIn(repeated["hops"], range(3, 6))
        self.assertEqual(campaign.world.prana, 94)
        self.assertEqual(campaign.minds["hero"].trust, 52)
        self.assertEqual(sum(event.kind == "possession_impulse" for event in campaign.world.events), 1)

    def test_sleep_keeps_original_room_cost_and_blocks_impulses(self):
        campaign = Campaign(42)
        campaign.location = "tavern_upper"
        world = campaign.world
        world.tick = DAYLIGHT_TICKS + 1
        world.hero.hp = world.hero.max_hp // 2
        world.hero.gold = 40
        campaign.possession.start("control", "tab")
        self.assertTrue(campaign._rest())
        self.assertTrue(campaign.possession.sleeping())
        self.assertEqual(world.hero.gold, 40 - world.balance.tavern_rest_cost)
        campaign.possession.suggest("look", "asleep")
        self.assertEqual(world.prana, 100)
        self.assertEqual(campaign.minds["hero"].trust, 50)
        self.assertEqual(campaign.possession.receipts["tab", "control", "asleep"]["result"], "unavailable")

    def test_hunt_ejects_immediately_preserves_quest_and_only_attacks_during_rage(self):
        campaign = Campaign(42)
        campaign.location = "forest"
        quest = campaign.quest = Quest(1, "forest", "accepted")
        campaign._start_combat("forest", 0)
        world = campaign.world
        enemy = world.actors[world.combat.enemy_id]
        base = world.attack_damage(world.hero, enemy, "attack")
        incoming = world.hero_damage_taken(9)
        campaign.possession.start("control", "tab")
        with patch.object(campaign, "_decide_impulse") as decide:
            campaign.possession.suggest("hunt", "now")
            decide.assert_not_called()
        self.assertIsNone(campaign.possession.active)
        self.assertEqual(world.prana, 92)
        self.assertIs(campaign.quest, quest)
        self.assertEqual(world.rage["until_tick"], world.tick + 20)
        self.assertEqual(world.attack_damage(world.hero, enemy, "attack"), base + 10)
        self.assertEqual(world.hero_damage_taken(9), incoming + 5)
        self.assertEqual(world.combat_options("hero"), ("attack",))
        self.assertFalse(world.submit("hero", world.combat_token("hero"), "defend", 0))
        self.assertEqual(world.events[-1].details, {"reason": "hunt", "trust_loss": 0})
        world.tick = world.rage["until_tick"]
        self.assertIn("defend", world.combat_options("hero"))
        campaign._finish_impulse_hunt("victory")
        self.assertEqual(campaign.minds["hero"].trust, 53)
        self.assertEqual(world.events[-1].kind, "rage_outcome")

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
            queued = store.control_possession(owner, "first", "control", "impulse", "look", "request")
            repeated = store.control_possession(owner, "first", "control", "impulse", "look", "request")
            self.assertEqual(queued["possession_receipt"], repeated["possession_receipt"])
            self.assertIsNone(store.intervene(owner, "positive", "new-sign")["intervention"])

            now += LEASE_SECONDS + TICK_SECONDS
            snapshot = store.heartbeat(owner, "second", 2, True)
            self.assertFalse(snapshot["possession"]["active"])
            self.assertEqual(snapshot["divine_trust"], 50 + queued["possession_receipt"].get("trust_change", 0))
            self.assertEqual([event["details"]["reason"] for event in snapshot["events"]
                              if event["kind"] == "possession_ended"], ["connection"])
            balance = snapshot["prana"]
            now += TICK_SECONDS
            self.assertEqual(store.heartbeat(owner, "second", 3, True)["prana"], balance)
            store.close()

    def test_async_provider_decision_is_charged_once_and_replayed_after_restart(self):
        with TemporaryDirectory() as directory:
            db = Path(directory) / "worlds.sqlite"
            time = [100.0]
            response = Future()
            with patch("hero_remote.possession.Random") as rng:
                rng.return_value.randrange.return_value = 100
                submitted = []

                def enqueue(world_id, observation, decision_id):
                    submitted.append((world_id, observation, decision_id))
                    return response

                with closing(SessionStore(db, clock=lambda: time[0], submit_impulse=enqueue)) as store:
                    owner = store.create("Тихомир", "male", 42)
                    store.heartbeat(owner, "tab", 1, True)
                    store.control_possession(owner, "tab", "control", "start")
                    pending = store.control_possession(owner, "tab", "control", "impulse", "look", "request")
                    self.assertEqual(pending["possession_receipt"]["result"], "pending")
                    self.assertEqual(pending["prana"], 100)
                    self.assertEqual(pending["possession"]["impulses"]["look"]["state"], "busy")
                    repeated = store.control_possession(owner, "tab", "control", "impulse", "look", "request")
                    self.assertEqual(repeated["possession_receipt"], pending["possession_receipt"])
                    self.assertEqual(len(submitted), 1)
                    self.assertEqual(submitted[0][1].facts["impulse"], "look")
                    response.set_result(SimpleNamespace(decision=Decision("impulse_accept", "accept"), provider="jev"))
                    time[0] += TICK_SECONDS * 2
                    store.step_all()
                    final = store.control_possession(owner, "tab", "control", "impulse", "look", "request")
                    self.assertEqual(final["possession_receipt"]["prana_cost"], 5)
                    self.assertEqual(sum(event["kind"] == "possession_impulse" for event in final["events"]), 1)
                    decision, = [event for event in final["events"] if event["kind"] == "decision"
                                 and event["details"]["situation"] == "impulse"]
                    self.assertEqual(decision["details"]["source"], "jev")
                with closing(SessionStore(db, clock=lambda: time[0], submit_impulse=enqueue)) as reopened:
                    replay = reopened.control_possession(owner, "tab", "control", "impulse", "look", "request")
                    self.assertEqual(replay["possession_receipt"], final["possession_receipt"])
                    self.assertEqual(replay["prana"], final["prana"])
                self.assertEqual(len(submitted), 1)

    def test_provider_timeout_applies_the_latched_local_choice(self):
        campaign = Campaign(42)
        future = Future()
        campaign.possession.submit_impulse = lambda *_: future
        campaign.possession.start("control", "tab")
        with patch.object(campaign.world.rng, "randrange", return_value=99):
            campaign.possession.suggest("look", "request")
        campaign.world.tick = campaign.possession._pending.until_tick
        campaign.possession._poll_pending()
        self.assertTrue(future.cancelled())
        receipt = campaign.possession.receipts["tab", "control", "request"]
        self.assertEqual(receipt["result"], "refused")
        self.assertEqual(campaign.world.prana, 100)

    def test_late_provider_acceptance_is_free_after_the_scene_changes(self):
        campaign = Campaign(42)
        campaign.location = "creek"
        future = Future()
        campaign.possession.submit_impulse = lambda *_: future
        campaign.possession.start("control", "tab")
        campaign.possession.suggest("unwind", "request")
        campaign.location = "forest"
        future.set_result(SimpleNamespace(decision=Decision("impulse_accept", "accept"), provider="jev"))
        campaign.possession._poll_pending()
        receipt = campaign.possession.receipts["tab", "control", "request"]
        self.assertEqual((receipt["result"], receipt["prana_cost"], campaign.world.prana), ("unavailable", 0, 100))
        self.assertEqual(campaign.minds["hero"].trust, 50)

    def test_pending_provider_receipt_restarts_as_free_interruption(self):
        campaign = Campaign(42)
        future = Future()
        campaign.possession.submit_impulse = lambda *_: future
        campaign.possession.start("control", "tab")
        campaign.possession.suggest("look", "request")
        saved = dump_campaign(campaign)
        reopened = load_campaign(saved)
        self.assertIsNone(reopened.possession.active)
        receipt = reopened.possession.receipts["tab", "control", "request"]
        self.assertEqual((receipt["result"], receipt["prana_cost"], reopened.world.prana), ("unavailable", 0, 100))
        reopened_again = load_campaign(dump_campaign(reopened))
        self.assertEqual(reopened_again.possession.receipts["tab", "control", "request"], receipt)
        self.assertEqual(sum(event.kind == "possession_impulse" for event in reopened_again.world.events), 1)
