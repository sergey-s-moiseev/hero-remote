import json
import secrets
import sqlite3
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from hero_remote.balance import DEFAULT_BALANCE
from hero_remote.decisions import Mind, choose
from hero_remote.policy import Context, DecisionPolicy
from hero_remote.session import IncompatibleClient, IncompatibleSave, SessionNotFound, SessionStore
from hero_remote.store import dump_mind, dump_policy, dump_world, load_mind, load_policy, load_world
from hero_remote.world import World


class Bench:
    def __init__(self, seed):
        self.world = World(seed)

    def advance(self, now):
        self.world.advance(now)

    def intervene(self, kind, request_id, now):
        return self.world.intervene(kind, request_id, now)

    def snapshot(self):
        return {"tick": self.world.tick, "prana": self.world.prana}


def reload_bench(state):
    bench = Bench(0)
    bench.world = load_world(state)
    return bench


class SessionTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "worlds.sqlite"
        self.now = 100.0
        self.wall_now = 1_800_000_000.0
        self.store = self.new_store()
        self.owner = self.store.create(" Лада ", "female", 42)

    def new_store(self):
        return SessionStore(self.path, clock=lambda: self.now, wall_clock=lambda: self.wall_now,
                            create=Bench, restore=reload_bench,
                            dump=lambda campaign: dump_world(campaign.world))

    def beat(self, tab, seq, visible=True):
        return self.store.heartbeat(self.owner, tab, seq, visible)

    def test_admin_lists_and_deletes_an_active_hero_without_affecting_other_worlds(self):
        other = self.store.create("Лада", "female", 43)
        self.beat("visible", 1)
        active_id = next(key for key, session in self.store._sessions.items() if session.next_tick is not None)
        listing = self.store.list_heroes()
        self.assertEqual(len(listing), 2)
        self.assertTrue(all(row["name"] == "Лада" for row in listing))
        self.assertNotIn(self.owner, [row["id"] for row in listing])

        self.store.delete_hero(active_id)
        with self.assertRaises(SessionNotFound):
            self.beat("visible", 2)
        self.store.step_all()
        restarted = self.new_store()
        self.assertEqual(len(restarted.list_heroes()), 1)
        self.assertEqual(restarted.read(other)["name"], "Лада")
        with self.assertRaises(SessionNotFound):
            restarted.read(self.owner)
        self.assertNotEqual(restarted.create("Забава", "female", 42, owner=self.owner), self.owner)

    def test_balance_survives_restart_and_updates_loaded_worlds(self):
        session = next(iter(self.store._sessions.values()))
        world = session.campaign.world
        world.start_healing_cooldown()
        previous_ready_tick = world.healing_ready_tick
        balance = replace(DEFAULT_BALANCE, starting_gold=31, healing_cooldown_seconds=11)

        self.store.update_balance(balance)

        self.assertEqual(world.balance, balance)
        self.assertEqual(world.healing_ready_tick, previous_ready_tick)
        self.assertEqual(world.hero.gold, DEFAULT_BALANCE.starting_gold)
        world.start_healing_cooldown()
        self.assertEqual(world.healing_ready_tick, 44)
        restarted = self.new_store()
        self.assertEqual(restarted.balance, balance)
        restarted.create("Новый герой", "male", 42)
        new_world = next(iter(restarted._sessions.values())).campaign.world
        self.assertEqual(new_world.hero.gold, 31)

    def test_new_session_waits_and_ignores_incompatible_client(self):
        self.now += 240
        state = self.store.read(self.owner)
        self.assertEqual((state["name"], state["tick"], state["paused"]), ("Лада", 0, True))
        with self.assertRaises(IncompatibleClient):
            self.store.heartbeat(self.owner, "one", 1, True, client_version=0)
        self.assertTrue(self.store.read(self.owner)["paused"])
        self.assertEqual(self.store.create("Другой", "male", owner=self.owner), self.owner)
        with self.assertRaises(SessionNotFound):
            self.store.read(secrets.token_urlsafe(32))

    def test_event_clock_survives_reload_in_feed_and_journal(self):
        self.beat("one", 1)
        self.store.intervene(self.owner, "positive", "first")
        self.assertEqual(self.store.read(self.owner)["events"][-1]["occurred_at_ms"], int(self.wall_now * 1000))
        timestamp = int(self.wall_now * 1000)
        self.wall_now += 60
        self.store = self.new_store()
        self.assertEqual(self.store.journal_page(self.owner)["events"][0]["occurred_at_ms"], timestamp)

    def test_two_tabs_grace_and_stale_visibility(self):
        self.beat("one", 1)
        self.beat("two", 1)
        self.now += 1
        self.beat("one", 2, False)
        self.now += 1
        self.assertFalse(self.beat("two", 2, False)["paused"])
        self.now += 4
        self.assertFalse(self.beat("one", 1)["paused"])
        self.now += 2
        state = self.store.read(self.owner)
        self.assertEqual((state["tick"], state["paused"]), (28, True))
        self.assertTrue(self.beat("two", 1)["paused"])
        self.assertFalse(self.beat("two", 3)["paused"])

    def test_expired_lease_has_no_grace_and_restart_keeps_progress(self):
        self.beat("one", 1)
        result = self.store.intervene(self.owner, "positive", "first")
        self.assertEqual(result["prana"], 75)
        self.now += 6
        self.assertEqual(self.store.read(self.owner)["tick"], 20)
        self.now += 300
        self.store = self.new_store()
        result = self.store.intervene(self.owner, "positive", "first")
        self.assertEqual((result["tick"], result["prana"], result["paused"]), (20, 75, True))
        self.assertEqual(result["intervention"]["seq"], 1)
        self.assertEqual(self.beat("one", 2)["event_seq"], 1)

    def test_catalog_mismatch_refuses_old_save_and_backup_keeps_it(self):
        with sqlite3.connect(self.path) as db:
            payload, = db.execute("SELECT data FROM worlds").fetchone()
            envelope = json.loads(payload)
            envelope["catalog"] = -1
            db.execute("UPDATE worlds SET data=?", (json.dumps(envelope),))
        backup = self.path.with_name("backup.sqlite")
        self.store.backup(backup)
        self.assertTrue(backup.is_file())
        with self.assertRaises(IncompatibleSave):
            self.new_store().read(self.owner)


class SaveCodecTests(unittest.TestCase):
    def test_world_rng_and_round_tokens_resume(self):
        world = World(7)
        world.start_combat(now=100)
        token = world.combat_token("hero")
        world.submit("hero", token, "attack", 100)
        loaded = load_world(json.loads(json.dumps(dump_world(world))))
        self.assertEqual(loaded.rng.getstate(), world.rng.getstate())
        self.assertTrue(loaded.paused)
        self.assertEqual(loaded.combat.choices, {})
        loaded.set_paused(False, 500)
        self.assertFalse(loaded.submit("hero", token, "attack", 500))
        self.assertTrue(loaded.submit("hero", loaded.combat_token("hero"), "attack", 500))

    def test_mind_preserves_typed_episode_ids_and_beliefs(self):
        mind = Mind.from_seed("hero", 42)
        mind.remember(1, "negative_sign", ("chest",), interpretation_id="trial")
        mind.remember("1", "defeat", ("forest",), important=True)
        loaded = load_mind(json.loads(json.dumps(dump_mind(mind))))
        loaded.remember("1", "defeat")
        self.assertEqual(loaded, mind)

    def test_policy_preserves_confirmed_habits_and_reuses_saved_plan(self):
        observable = Mind.from_seed("hero", 42).observe(
            "combat", "win", {"hp": 100}, ("attack",)
        )
        policy = DecisionPolicy("hero", seed=42)
        for index in range(3):
            context = Context(str(index), "training", f"enemy-{index}", "normal")
            result = policy.select(observable, context, choose)
            policy.complete(result, success=True)
        context = Context("3", "training", "enemy-3", "normal")
        self.assertEqual(policy.select(observable, context, choose).source, "habit")
        data = json.loads(json.dumps(dump_policy(policy)))
        loaded = load_policy("hero", data)
        self.assertEqual(json.loads(json.dumps(dump_policy(loaded))), data)
        self.assertEqual(loaded.select(observable, context, choose).source, "plan")


class CampaignSaveTest(unittest.TestCase):
    def test_created_appearance_survives_restart(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "worlds.sqlite"
            appearance = dict.fromkeys(("torso", "arms", "legs", "head", "hair", "face", "skin"), 0)
            with_model = {**appearance, "model": "meshy", "hair": 8, "hair_color": 2}
            store = SessionStore(path)
            owners = [store.create("Прокоп", "male", 42, appearance=parts)
                      for parts in (appearance, with_model)]
            store.close()
            restarted = SessionStore(path)
            self.addCleanup(restarted.close)
            self.assertEqual([restarted.read(owner)["appearance"] for owner in owners],
                             [appearance, with_model])

    def test_live_campaign_restarts_at_saved_world_revision(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "worlds.sqlite"
            now = 100.0
            store = SessionStore(path, clock=lambda: now)
            owner = store.create("Света", "female", 42)
            saved = store.heartbeat(owner, "one", 1, True)
            for seq in range(2, 60):
                now += 2
                saved = store.heartbeat(owner, "one", seq, True)
            self.assertGreater(saved["hero"]["trips"], 0)
            now += 600
            restarted = SessionStore(path, clock=lambda: now)
            actual = restarted.read(owner)
            self.assertTrue(actual.pop("paused"))
            saved.pop("paused")
            self.assertEqual(actual, saved)
            resumed = restarted.heartbeat(owner, "again", 1, True)
            self.assertFalse(resumed["paused"])
            self.assertEqual(resumed["tick"], saved["tick"])
            now += 0.25
            self.assertEqual(restarted.read(owner)["tick"], saved["tick"] + 1)
