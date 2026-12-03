import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from hero_remote.campaign import _trim_events
from hero_remote.game_server import create_app
from hero_remote.inventory import count
from hero_remote.session import SessionBusy, SessionStore, _owner_key
from hero_remote.status_effects import FORTRESS_KEY_EFFECT
from hero_remote.world import DAY_CYCLE_TICKS, DAYLIGHT_TICKS, TICK_SECONDS
from test_server import asgi_request


class FortressDemoTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "worlds.sqlite"
        self.now = 0
        self.store = self.open_store()
        self.addCleanup(lambda: self.store.close())
        self.first = self.store.create("Ратибор", "male", 42)
        self.second = self.store.create("Мирослава", "female", 12)
        self.first_key, self.second_key = map(_owner_key, (self.first, self.second))
        self.path_api = f"/api/admin/heroes/{self.first_key}/demo/fortress"

    def open_store(self):
        return SessionStore(self.path, clock=lambda: self.now)

    def app(self, enabled):
        with patch.dict(os.environ, {"HERO_REMOTE_ADMIN_PASSWORD": "secret",
                                     "HERO_REMOTE_DEMO_WORLDS": str(int(enabled))}):
            os.environ.pop("HERO_REMOTE_ADMIN_PASSWORD_FILE", None)
            app = create_app()
        app.state.store = self.store
        return app

    def request(self, app, method, path, body=None, *, authenticated=True):
        headers = (("authorization", "Basic YWRtaW46c2VjcmV0"),) if authenticated else ()
        status, _, data = asgi_request(app, method, path, body, headers)
        return status, json.loads(data)

    def test_admin_gate_authentication_confirmation_and_repeat(self):
        payload = {"confirm": self.first_key}
        off = self.app(False)
        self.assertEqual(self.request(off, "POST", self.path_api, payload)[0], 404)
        self.assertFalse(self.request(off, "GET", "/api/admin/heroes")[1]["fortress_demo_enabled"])
        on = self.app(True)
        self.assertEqual(self.request(on, "POST", self.path_api, payload, authenticated=False)[0], 401)
        self.assertEqual(self.request(on, "POST", self.path_api, {"confirm": self.second_key})[0], 409)
        self.assertEqual(self.request(on, "POST", self.path_api, payload), (200, {"demo": True}))
        self.assertEqual(self.request(on, "POST", self.path_api, payload)[0], 409)
        listing = self.request(on, "GET", "/api/admin/heroes")[1]
        self.assertTrue(listing["fortress_demo_enabled"])
        self.assertEqual({row["id"]: row["demo"] for row in listing["heroes"]},
                         {self.first_key: True, self.second_key: False})
        self.assertEqual(self.request(on, "DELETE", f"/api/admin/heroes/{self.first_key}")[0], 200)
        self.assertEqual([row["id"] for row in self.store.list_heroes()], [self.second_key])

    def test_private_demo_crosses_the_regular_gate_and_clears_first_floor(self):
        original = self.store._get(self.first_key).campaign
        original.world.tick = DAYLIGHT_TICKS - 20
        original.world.record("before_demo", "hero")
        original._equip_upgrade("long_sword.5.4", rarity="gold")
        shared = self.store._get(self.second_key).campaign
        shared_roster = shared.adventurer_stock
        before = self.store.read(self.second)
        self.store.prepare_fortress_demo(self.first_key)
        session = self.store._get(self.first_key)
        demo = session.campaign
        hero = demo.world.hero
        self.assertEqual((hero.level, hero.xp, hero.hp, hero.gold, hero.potions),
                         (30, 0, hero.max_hp, 200, 10))
        self.assertEqual(demo.equipment["main_hand"], "long_sword.5.4")
        self.assertEqual(demo.equipment_rarity["main_hand"], "gold")
        self.assertEqual(count(demo.backpack, "potion"), 10)
        self.assertEqual(demo.location, "fortress_gate")
        self.assertEqual(demo.travel.destination, "fortress_entry")
        self.assertEqual(demo.world.tick % DAY_CYCLE_TICKS, 0)
        self.assertIsNone(demo.world.status_effects[FORTRESS_KEY_EFFECT].expires_tick)
        self.assertIsNone(demo.shared_world)
        self.assertIs(self.store._realm.host, shared)
        self.assertIs(shared.adventurer_stock, shared_roster)
        self.assertIsNot(demo.adventurer_stock, shared_roster)
        self.assertEqual(self.store.read(self.second)["hero"], before["hero"])
        self.assertEqual(self.store.read(self.second)["tick"], before["tick"])
        self.assertTrue(any(event.kind == "before_demo" for event in demo.world.events))
        feed = self.store.read(self.first)["feed"]
        self.assertEqual(next(row["text"] for row in feed if row["kind"] == "demo_world"),
                         "Демонстрационный мир: крепость открыта")

        for _ in range(600):
            self.now += TICK_SECONDS
            self.store.step_all()
            if demo.fortress_progress:
                break
        self.assertEqual(demo.fortress_progress, 1)
        self.assertTrue(any(event.kind == "delve_started" and event.details.get("site") == "fortress"
                            for event in demo.world.events))

        _trim_events(demo.world, 1)
        self.assertFalse(any(event.kind == "demo_world" for event in demo.world.events))
        session.dirty = True
        self.store.close()
        self.store = self.open_store()
        self.assertTrue(self.store._get(self.first_key).fortress_demo)
        self.assertIsNone(self.store._get(self.first_key).campaign.shared_world)
        self.assertIs(self.store._realm.host, self.store._get(self.second_key).campaign)
        with self.assertRaisesRegex(ValueError, "уже"):
            self.store.prepare_fortress_demo(self.first_key)

    def test_failed_save_does_not_convert_either_campaign(self):
        first = self.store._get(self.first_key)
        second = self.store._get(self.second_key)
        write = self.store._write_save

        def fail_successor(db, key, session, **options):
            if key == self.second_key:
                raise SessionBusy("test write conflict")
            return write(db, key, session, **options)

        with patch.object(self.store, "_write_save", side_effect=fail_successor):
            with self.assertRaises(SessionBusy):
                self.store.prepare_fortress_demo(self.first_key)
        self.assertIs(self.store._realm.host, first.campaign)
        self.assertFalse(first.fortress_demo)
        self.assertFalse(second.fortress_demo)
        self.assertEqual(first.campaign.world.hero.level, 1)
        self.store.close()
        self.store = self.open_store()
        self.assertFalse(any(row["demo"] for row in self.store.list_heroes()))

    def test_active_shared_party_is_left_intact(self):
        first = self.store._get(self.first_key).campaign
        first.party = ["party_vara"]
        with self.assertRaisesRegex(ValueError, "совместную"):
            self.store.prepare_fortress_demo(self.first_key)
        self.assertEqual(first.party, ["party_vara"])
        self.assertIs(self.store._realm.hired_by("party_vara"), first)
