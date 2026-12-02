import json
import secrets
import sqlite3
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from hero_remote.balance import DEFAULT_BALANCE
from hero_remote.campaign import ADVENTURERS, Campaign
from hero_remote.decisions import Mind, choose
from hero_remote.policy import Context, DecisionPolicy
from hero_remote.session import (LEASE_SECONDS, MAX_SYNC_TICKS, MAX_TABS,
                                 IncompatibleClient, IncompatibleSave, SessionNotFound, SessionStore)
from hero_remote.solo_adventures import independent_campaign
from hero_remote.store import (dump_campaign, dump_mind, dump_policy, dump_world,
                               load_campaign, load_mind, load_policy, load_world)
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

    def test_possession_postcard_is_private_and_survives_storage(self):
        other = self.store.create("Мира", "female", 43)
        session = next(entry for entry in self.store._sessions.values() if entry.name == "Лада")
        event = session.campaign.world.record("possession_impulse", "hero", postcard={"location": "square"})
        self.assertFalse(self.store.save_postcard(other, event.seq, "another-owner"))
        self.assertTrue(self.store.save_postcard(self.owner, event.seq, "first-picture"))
        self.assertTrue(self.store.save_postcard(self.owner, event.seq, "retry"))
        row = self.store.journal_page(self.owner)["events"][0]
        self.assertEqual(row["details"]["postcard"]["asset"], f"/api/world/postcard/{event.seq}")
        self.assertNotIn("_postcard_image", row["details"])
        self.store.close()
        self.store = self.new_store()
        self.assertEqual(self.store.read_postcard(self.owner, event.seq), "first-picture")
        self.assertIsNone(self.store.read_postcard(other, event.seq))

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
        new_owner = restarted.create("Новый герой", "male", 42)
        session = next(session for session in restarted._sessions.values() if session.name == "Новый герой")
        self.assertEqual(session.campaign.world.hero.gold, 31)
        self.assertEqual(restarted.read(new_owner)["tick"], 0)

    def test_new_session_advances_without_any_tab_and_rejects_incompatible_client(self):
        self.now += 240
        for _ in range(3):  # догон ограничен MAX_SYNC_TICKS тиками за вызов
            state = self.store.read(self.owner)
        self.assertEqual((state["name"], state["tick"], state["paused"]), ("Лада", 960, False))
        with self.assertRaises(IncompatibleClient):
            self.store.heartbeat(self.owner, "one", 1, True, client_version=0)
        self.assertFalse(self.store.read(self.owner)["paused"])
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

    def test_closing_all_tabs_does_not_stop_the_world_and_stale_visibility_is_ignored(self):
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
        self.assertEqual((state["tick"], state["paused"]), (32, False))
        self.assertEqual(self.beat("two", 1)["revision"], state["revision"])
        self.assertFalse(self.beat("two", 3)["paused"])

    def test_scheduler_checkpoints_without_leases_and_restarts_without_client_or_downtime_replay(self):
        self.beat("one", 1)
        result = self.store.intervene(self.owner, "positive", "first")
        self.assertEqual(result["prana"], 75)
        self.now += 6
        self.store.step_all()
        with sqlite3.connect(self.path) as db:
            data, = db.execute("SELECT data FROM worlds").fetchone()
        self.assertEqual(json.loads(data)["state"]["tick"], 24)
        self.store.close()
        self.now += 300
        self.store = self.new_store()
        result = self.store.intervene(self.owner, "positive", "first")
        self.assertEqual((result["tick"], result["prana"], result["paused"]), (24, 75, False))
        self.assertEqual(result["intervention"]["seq"], 1)
        self.now += 1
        self.store.step_all()
        self.assertEqual(self.store.read(self.owner)["tick"], 28)
        self.assertEqual(self.beat("one", 2)["event_seq"], 1)

    def test_catch_up_is_limited_per_call_and_continues_from_next_tick(self):
        self.now += 300  # 1200 пропущенных тиков при TICK_SECONDS=0.25
        self.assertEqual(self.store.read(self.owner)["tick"], MAX_SYNC_TICKS)
        self.assertEqual(self.store.read(self.owner)["tick"], 2 * MAX_SYNC_TICKS)
        self.assertEqual(self.store.read(self.owner)["tick"], 1200)
        self.assertEqual(self.store.read(self.owner)["tick"], 1200)
        session = next(iter(self.store._sessions.values()))
        self.assertGreater(session.next_tick, self.now)

    def test_intervene_catches_up_fully_before_applying_command(self):
        self.now += 300
        result = self.store.intervene(self.owner, "positive", "boost")
        # Команда ложится на актуальное состояние: догон без лимита, но до строго
        # прошедшей границы тика (последний тик ещё не наступил).
        self.assertEqual((result["tick"], result["prana"]), (1199, 75))

    def test_journal_page_honors_event_offset_after_trimming(self):
        session = next(iter(self.store._sessions.values()))
        world = session.campaign.world
        for index in range(5):
            world.record("test_event", "hero", index=index)
        world.events = world.events[2:]
        world.event_offset += 2

        page = self.store.journal_page(self.owner)
        self.assertEqual([event["seq"] for event in page["events"]], [5, 4, 3])
        self.assertIsNone(page["before"])  # страница достигла начала буфера
        page = self.store.journal_page(self.owner, before=5)
        self.assertEqual([event["seq"] for event in page["events"]], [4, 3])
        page = self.store.journal_page(self.owner, before=4)
        self.assertEqual([event["seq"] for event in page["events"]], [3])
        for before in (2, 3):  # before на уже обрезанное событие — пустая страница
            page = self.store.journal_page(self.owner, before=before)
            self.assertEqual(page["events"], [])
            self.assertIsNone(page["before"])

        for index in range(70):
            world.record("test_event", "hero", index=index)
        page = self.store.journal_page(self.owner)
        self.assertEqual(len(page["events"]), 60)
        self.assertEqual(page["before"], page["events"][-1]["seq"])
        older = self.store.journal_page(self.owner, before=page["before"])
        self.assertEqual(older["events"][0]["seq"], page["before"] - 1)
        self.assertEqual(older["events"][-1]["seq"], 3)  # первое уцелевшее событие

    def test_tabs_are_capped_and_expired_leases_are_purged(self):
        session = next(iter(self.store._sessions.values()))
        for index in range(MAX_TABS + 2):
            self.beat(f"tab-{index}", 1)
        self.assertEqual(len(session.tabs), MAX_TABS)
        self.assertIn(f"tab-{MAX_TABS + 1}", session.tabs)
        self.assertNotIn("tab-0", session.tabs)
        self.assertNotIn("tab-1", session.tabs)
        self.now += LEASE_SECONDS + 1
        self.beat("fresh", 1)
        self.assertEqual(set(session.tabs), {"fresh"})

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
        mind.remember("1", "defeat", ("forest", "party_vara"), important=True, relations={"party_vara": -3})
        loaded = load_mind(json.loads(json.dumps(dump_mind(mind))))
        loaded.remember("1", "defeat")
        self.assertEqual(loaded, mind)

    def test_legacy_solo_mind_gets_the_named_companions_outlook(self):
        campaign = Campaign(42)
        member = "party_vara"
        solo = independent_campaign(campaign, member, ADVENTURERS[member])
        solo.minds["hero"].remember(1, "victory", ("forest",))
        solo.minds["ferryman"].remember(2, "gave_local_quest", ("hero", "ford_sign"), important=True)
        state = json.loads(json.dumps(dump_campaign(campaign)))
        del state["minds"]["hero"]["outlook"]
        legacy_mind = state["solo_worlds"][member]["minds"]["hero"]
        del legacy_mind["outlook"]
        del legacy_mind["relationships"]
        restored = load_campaign(state)
        loaded = restored._mind(member)
        self.assertEqual(loaded.outlook, campaign.minds[member].outlook)
        self.assertEqual(loaded.recent, solo.minds["hero"].recent)
        episode, = restored.minds["ferryman"].important
        self.assertEqual((episode.event_id, episode.tags), ("party_vara:2", (member, "ford_sign")))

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
            for seq in range(2, 80):
                now += 2
                saved = store.heartbeat(owner, "one", seq, True)
            self.assertGreater(saved["hero"]["trips"], 0)
            store.close()
            now += 600
            restarted = SessionStore(path, clock=lambda: now)
            actual = restarted.read(owner)
            self.assertFalse(actual["paused"])
            actual.pop("revision")
            saved.pop("revision")
            self.assertEqual(actual, saved)
            resumed = restarted.heartbeat(owner, "again", 1, True)
            self.assertFalse(resumed["paused"])
            self.assertEqual(resumed["tick"], saved["tick"])
            now += 0.25
            self.assertEqual(restarted.read(owner)["tick"], saved["tick"] + 1)

    def test_unobserved_campaign_advances_hero_and_mercenaries(self):
        with TemporaryDirectory() as folder:
            now = 100.0
            store = SessionStore(Path(folder) / "worlds.sqlite", clock=lambda: now)
            owner = store.create("Лада", "female", 42)
            now += 650
            for _ in range(7):  # 2600 тиков догоняются порциями по MAX_SYNC_TICKS
                store.step_all()
            snapshot = store.read(owner)
            self.assertGreater(snapshot["hero"]["level"], 1)
            self.assertTrue(any(member["earned_xp"] > 0 for member in snapshot["guild_adventurers"] + snapshot["party"]))
            store.close()
