import json
import os
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from hero_remote.game_server import create_app
from hero_remote.session import SessionStore, Tab, _owner_key
from test_server import asgi_request


class AdminOverviewTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.wall = datetime(2026, 12, 2, 12, tzinfo=UTC).timestamp()
        path = Path(directory.name) / "worlds.sqlite"
        self.path = path
        self.store = SessionStore(path, clock=lambda: 10, wall_clock=lambda: self.wall)
        self.addCleanup(self.store.close)
        with patch.dict(os.environ, {"HERO_REMOTE_ADMIN_PASSWORD": "secret", "HERO_REMOTE_DEMO_WORLDS": "1"}):
            os.environ.pop("HERO_REMOTE_ADMIN_PASSWORD_FILE", None)
            self.app = create_app(path)
        self.app.state.store = self.store

    def request(self, method, path, body=None, headers=(), authenticated=True):
        if authenticated:
            headers = (*headers, ("authorization", "Basic YWRtaW46c2VjcmV0"))
        status, meta, data = asgi_request(self.app, method, path, body, headers)
        return status, meta, json.loads(data)

    def test_overview_uses_current_shared_state_and_excludes_demo_from_aggregates(self):
        path = "/api/admin/overview"
        self.assertEqual(self.request("GET", path, authenticated=False)[0], 401)
        shared = self.store.create("Мирослава", "female", 1)
        demo = self.store.create("Яромира", "female", 2)
        shared_session = self.store._get(_owner_key(shared))
        self.store.prepare_fortress_demo(_owner_key(demo))
        demo_session = self.store._get(_owner_key(demo))
        shared_session.tabs["fresh"] = Tab(1, 11)
        demo_session.tabs["expired"] = Tab(1, 10)
        world = shared_session.campaign.world
        world.hero.gold = 37
        world.record("victory", "hero", gold=9)
        world.record("defeat", "hero", lost_gold=2)
        world.record("victory", "npc", gold=100)
        demo_session.campaign.world.record("victory", "hero", gold=100)
        self.wall -= 8 * 86400
        world.record("victory", "hero", gold=100)
        self.wall += 8 * 86400
        status, _, snapshot = self.request("GET", path)
        self.assertEqual(status, 200)
        self.assertEqual([(shard["kind"], shard["viewers"]) for shard in snapshot["shards"]],
                         [("shared", 1), ("demo", 0)])
        self.assertEqual(snapshot["economy"]["hero_gold"], 37)
        self.assertEqual(snapshot["economy"]["gold_events"]["combat_rewards"], 9)
        self.assertEqual(snapshot["economy"]["gold_events"]["defeat_losses"], 2)
        self.assertEqual(snapshot["days"][-1], {"date": "2026-12-02", "victories": 1, "defeats": 1, "quests": 0})
        self.assertEqual(len(snapshot["recent"]), 2)

    def test_balance_rejects_an_outdated_revision(self):
        path = "/api/admin/balance"
        _, first_headers, first = self.request("GET", path)
        updates = dict(first["values"], starting_gold=30)
        status, second_headers, _ = self.request("PUT", path, updates, (("if-match", first_headers["etag"]),))
        self.assertEqual(status, 200)
        self.assertNotEqual(second_headers["etag"], first_headers["etag"])
        self.assertEqual(self.request("PUT", path, first["values"], (("if-match", first_headers["etag"]),))[0], 412)
        self.assertEqual(self.store.balance.starting_gold, 30)

    def test_restore_snapshots_and_records_another_audit_entry(self):
        path = "/api/admin/balance"
        _, original_headers, initial = self.request("GET", path)
        new_values = dict(initial["values"], starting_gold=35, tavern_rest_cost=9)
        _, changed_headers, _ = self.request("PUT", path, new_values)
        _, _, history = self.request("GET", "/api/admin/audit")
        [entry] = history["entries"]
        self.assertEqual((entry["previous"], entry["current"]), (initial["values"], new_values))
        restore = path + f"/restore/{entry['id']}"
        self.assertEqual(self.request("POST", restore)[0], 428)
        self.assertEqual(self.request("POST", restore, headers=(("if-match", original_headers["etag"]),))[0], 412)
        status, _, restored = self.request("POST", restore, headers=(("if-match", changed_headers["etag"]),))
        self.assertEqual((status, restored), (200, initial["values"]))
        self.assertEqual(self.request("GET", "/api/admin/audit")[2]["entries"][0]["restored_from"], entry["id"])
        self.store.close()
        self.store = SessionStore(self.path)
        self.addCleanup(self.store.close)
        self.app.state.store = self.store
        self.assertEqual(self.request("GET", path)[2], initial)
        self.assertEqual(len(self.request("GET", "/api/admin/audit")[2]["entries"]), 2)

    def test_gold_checkpoint_is_atomic_and_history_survives_demo_and_deletion(self):
        key = _owner_key(self.store.create("Мирослава", "female", 1))
        session = self.store._get(key)
        session.campaign.world.change_gold(13, "quest")
        session.campaign.world.change_gold(-5, "rest")
        with sqlite3.connect(self.path) as db:
            db.execute("""CREATE TRIGGER fail_gold BEFORE INSERT ON admin_gold_flow
                          BEGIN SELECT RAISE(ABORT, 'temporary failure'); END""")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "temporary failure"):
            self.store._checkpoint()
        self.assertEqual(session.revision, 0)
        with sqlite3.connect(self.path) as db:
            db.execute("DROP TRIGGER fail_gold")
            self.assertEqual(db.execute("SELECT revision FROM worlds").fetchone(), (0,))
        self.store._checkpoint()
        self.store._checkpoint()
        session.campaign.world.change_gold(4, "combat")
        path = f"/api/admin/heroes/{key}"
        self.assertEqual(self.request("POST", path + "/demo/fortress", {"confirm": key})[0], 200)
        self.store._get(key).campaign.world.change_gold(500, "quest")
        self.assertEqual(self.request("DELETE", path)[0], 200)
        self.store.close()
        self.store = SessionStore(self.path, wall_clock=lambda: self.wall)
        self.addCleanup(self.store.close)
        self.app.state.store = self.store
        _, _, report = self.request("GET", "/api/admin/economy?days=7")
        self.assertEqual({row["source"]: (row["incoming"], row["outgoing"]) for row in report["rows"]},
                         {"starting": (20, 0), "quest": (13, 0), "rest": (0, 5), "combat": (4, 0)})
        self.assertEqual([entry["action"] for entry in self.request("GET", "/api/admin/audit")[2]["entries"]],
                         ["hero_deleted", "fortress_demo"])

    def test_alerts_include_lag_and_sustained_growth_in_defeat_rate(self):
        key = _owner_key(self.store.create("Мирослава", "female", 1))
        session = self.store._get(key)
        for _ in range(10):
            session.campaign.world.record("defeat", "hero")
        self.wall -= 86401
        for _ in range(10):
            session.campaign.world.record("victory", "hero")
        self.wall += 86401
        session.next_tick = -10
        alerts = self.request("GET", "/api/admin/overview")[2]["alerts"]
        self.assertEqual([(row["kind"], row.get("rate"), row.get("seconds")) for row in alerts],
                         [("defeat_spike", 100, None), ("simulation_lag", None, 20)])

    def test_balance_trial_compares_fresh_and_saved_heroes_without_writing(self):
        path = "/api/admin/balance"
        _, headers, initial = self.request("GET", path)
        headers = (("if-match", headers["etag"]),)
        current = initial["values"]
        draft = dict(current, starting_gold=65)
        trial = path + "/trial?seconds=30"
        self.assertEqual(self.request("POST", trial, draft, headers, authenticated=False)[0], 401)
        status, _, fresh = self.request("POST", trial, draft, headers)
        self.assertEqual(status, 200)
        self.assertEqual((fresh["current"]["initial_gold"], fresh["proposed"]["initial_gold"]), (20, 65))
        key = _owner_key(self.store.create("Мирослава", "female", 42))
        world = self.store._get(key).campaign.world
        before = (world.tick, world.hero.gold, len(world.events), world.rng.getstate())
        status, _, copied = self.request("POST", f"{trial}&hero_id={key}", draft, headers)
        self.assertEqual(status, 200)
        self.assertEqual(copied["hero"], "Мирослава")
        self.assertEqual(copied["current"], copied["proposed"])
        self.assertEqual((world.tick, world.hero.gold, len(world.events), world.rng.getstate()), before)
        self.assertEqual(self.request("GET", path)[2]["values"], current)
        self.assertEqual(self.request("GET", "/api/admin/audit")[2]["entries"], [])
        self.assertEqual(len(self.request("GET", "/api/admin/economy")[2]["rows"]), 1)

    def test_price_index_keeps_first_basket_and_tracks_changes_and_rollbacks(self):
        economy = "/api/admin/economy?days=7"
        path = "/api/admin/balance"
        self.assertEqual(self.request("GET", economy)[2]["prices"]["base"]["total"], 52)
        _, _, initial = self.request("GET", path)
        changed = dict(initial["values"], tavern_rest_cost=18)
        _, headers, _ = self.request("PUT", path, changed)
        self.request("PUT", path, dict(changed, starting_gold=80))
        prices = self.request("GET", economy)[2]["prices"]
        self.assertEqual([row["index"] for row in prices["changes"]], [125, 100])
        _, headers, _ = self.request("GET", path)
        status, _, _ = self.request("POST", path + "/restore/1", headers=(("if-match", headers["etag"]),))
        self.assertEqual(status, 200)
        prices = self.request("GET", economy)[2]["prices"]
        self.assertEqual([row["index"] for row in prices["changes"]], [100, 125, 100])
