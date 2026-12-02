from datetime import UTC, datetime
from json import loads
from os import environ
from pathlib import Path
from secrets import token_urlsafe
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from hero_remote.accounts import Accounts
from hero_remote.campaign import Campaign
from hero_remote.game_server import create_app
from hero_remote.gods import limbo_deadline
from hero_remote.narrative import NarrativeJournal
from hero_remote.session import SessionNotFound, SessionStore, _owner_key
from hero_remote.store import dump_campaign, load_campaign
from test_server import asgi_request


def utc(year, month, day):
    return datetime(year, month, day, tzinfo=UTC).timestamp()


class GodOnboardingTest(TestCase):
    def test_stage_allowlist_adds_accounts_only_when_stage_otp_is_enabled(self):
        with TemporaryDirectory() as folder, patch.dict(environ, {"HERO_REMOTE_STAGE_TEST_EMAILS": " Player@Example.test "}):
            store = SessionStore(Path(folder) / "worlds")
            try:
                sent = {}
                stage = Accounts(store.account_db, b"t" * 32, sent.__setitem__, stage_test_otp=True)
                stage.request_code("player@example.test")
                self.assertNotIn("player@example.test", sent)
                regular = Accounts(store.account_db, b"t" * 32, sent.__setitem__)
                self.assertIsNone(regular.verify("player@example.test", "0000"))
                account, token = stage.verify("player@example.test", "0000")
                self.assertEqual(stage.lookup(token), account)
                self.assertIsNone(stage.verify("player@example.test", "0000"))
            finally:
                store.close()

    def test_stage_code_only_unlocks_the_designated_test_account_once(self):
        with TemporaryDirectory() as folder:
            store = SessionStore(Path(folder) / "worlds")
            sent = {}
            try:
                accounts = Accounts(store.account_db, b"t" * 32, sent.__setitem__, stage_test_otp=True)
                accounts.request_code("test@test.ru")
                accounts.request_code("other@example.test")
                self.assertNotIn("test@test.ru", sent)
                self.assertIsNone(accounts.verify("other@example.test", "0000"))
                self.assertIsNone(Accounts(store.account_db, b"t" * 32, sent.__setitem__)
                                  .verify("test@test.ru", "0000"))
                account, token = accounts.verify("test@test.ru", "0000")
                self.assertEqual(accounts.lookup(token), account)
                self.assertIsNone(accounts.verify("test@test.ru", "0000"))
            finally:
                store.close()

    def test_otp_is_single_use_and_equivalent_names_are_unique(self):
        with TemporaryDirectory() as folder, TemporaryDirectory() as second_folder:
            with_store = SessionStore(Path(folder) / "worlds")
            self.addCleanup(with_store.close)
            sent = {}
            accounts = Accounts(with_store.account_db, b"t" * 32, sent.__setitem__)
            app = create_app(Path(second_folder) / "worlds")
            app.state.accounts = accounts
            app.state.store = with_store
            app.state.journal = NarrativeJournal(None)
            app.state.submit_gazette = None

            def sign_in(email):
                status, _, _ = asgi_request(app, "POST", "/api/auth/otp", {"email": email})
                self.assertEqual(status, 204)
                body = {"email": email, "code": sent[email]}
                status, headers, account = asgi_request(app, "POST", "/api/auth/verify", body)
                self.assertEqual(status, 200)
                self.assertTrue(loads(account)["authenticated"])
                self.assertEqual(asgi_request(app, "POST", "/api/auth/verify", body)[0], 401)
                return [("cookie", headers["set-cookie"].split(";", 1)[0])]

            self.assertEqual(asgi_request(app, "GET", "/api/world", headers=[("cookie", f"hero_owner={token_urlsafe(32)}")])[0], 401)
            first = sign_in("first@example.test")
            self.assertEqual(asgi_request(app, "PUT", "/api/auth/god", {"name": "Écho"}, first)[0], 200)
            second = sign_in("second@example.test")
            self.assertEqual(asgi_request(app, "PUT", "/api/auth/god", {"name": "E\u0301CHO"}, second)[0], 409)
            for invalid in ({}, {"backstory": " \n\t "}):
                body = {"name": "Alex", "gender": "male", **invalid}
                self.assertEqual(asgi_request(app, "POST", "/api/world", body, first)[0], 422)
            status, headers, hero = asgi_request(app, "POST", "/api/world",
                                                {"name": "Alex", "gender": "male", "backstory": "From the coast."}, first)
            self.assertEqual(status, 200)
            self.assertNotIn("set-cookie", headers)
            self.assertEqual(loads(hero)["god_name"], "Écho")
            self.assertEqual(loads(hero)["backstory"], "From the coast.")
            self.assertEqual(loads(asgi_request(app, "GET", "/api/world", headers=first)[2])["name"], "Alex")
            self.assertEqual(asgi_request(app, "POST", "/api/auth/logout", headers=first)[0], 204)
            self.assertEqual(asgi_request(app, "GET", "/api/world", headers=first)[0], 401)
            with_store.close()

    def test_limbo_releases_slot_and_excludes_elapsed_time_from_age(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "worlds"
            mono = 0.0
            wall = utc(2026, 1, 31)
            store = SessionStore(path, clock=lambda: mono, wall_clock=lambda: wall)
            owner = store.create("Alex", "male", 42, owner_token=token_urlsafe(32),
                                 god_id="god-a", god_name="Echo", account_created_at=wall)
            session = store._sessions[_owner_key(owner)]
            actor = session.campaign.shared_actor_id
            mono = 1
            store.step_all()
            tick = session.campaign.world.tick
            self.assertGreater(tick, 0)
            self.assertEqual(limbo_deadline(wall), utc(2026, 4, 30))
            age_at_deadline = limbo_deadline(wall) - wall
            wall = limbo_deadline(wall)
            store.step_all()
            self.assertNotIn(actor, store._realm.players)
            self.assertEqual(session.campaign.world.tick, tick)
            with self.assertRaises(SessionNotFound):
                store.heartbeat(owner, "old-tab", 0, True)
            store.close()

            wall += 7200
            with_store = SessionStore(path, clock=lambda: mono, wall_clock=lambda: wall)
            try:
                hero = with_store.enter(owner)
                self.assertEqual(hero["name"], "Alex")
                self.assertEqual(hero["tick"], tick)
                self.assertEqual(hero["location"], "guild_gate")
                self.assertEqual(hero["god"]["age_seconds"], age_at_deadline)
                self.assertIn(actor, with_store._realm.players)
            finally:
                with_store.close()

    def test_named_prayer_survives_memory_rotation_and_reload(self):
        campaign = Campaign(42)
        campaign.god_id, campaign.god_name = "god-a", "Echo"
        campaign.location = "temple"
        campaign._pray(devotional=True)
        prayer = next(event for event in campaign.world.events if event.kind == "prayer")
        self.assertEqual(prayer.details["god_name"], "Echo")
        for index in range(40):
            campaign.minds["hero"].remember(f"routine:{index}", "travelled", ("square",), important=True)
        restored = load_campaign(dump_campaign(campaign))
        self.assertTrue(restored.first_named_prayer)
        memory, = restored.minds["hero"].recollections(("god:god-a",), related_only=True)
        self.assertEqual(memory.outcome, "first_prayer")

    def test_backstory_stays_in_hero_observations_after_memory_rotation(self):
        campaign = Campaign(42)
        story = "I learned my craft in a forge and mended tools for travelers."
        campaign.set_backstory(story)
        mind = campaign.minds["hero"]
        for index in range(mind.SEEN_LIMIT + 1):
            mind.remember(index, "travelled", ("square",), important=True)
        restored = load_campaign(dump_campaign(campaign))
        hero = restored._observation("hero", "route", "travel", {}, ("go_solo",), ())
        clerk = restored._observation("clerk", "route", "travel", {}, ("go_solo",), ())
        self.assertEqual(hero.backstory, story)
        self.assertEqual(hero.outlook.priority, "craft")
        self.assertEqual(clerk.backstory, "")
