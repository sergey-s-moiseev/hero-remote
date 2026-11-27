import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from hero_remote.session import SessionStore


_DSN = os.environ.get("HERO_REMOTE_TEST_POSTGRES_DSN")


@unittest.skipUnless(_DSN, "требуется тестовая база PostgreSQL")
class PostgresSessionTest(unittest.TestCase):
    def test_owner_restart_sign_and_portable_backup(self):
        now = 100.0
        store = SessionStore(postgres_dsn=_DSN, clock=lambda: now)
        self.addCleanup(store.close)
        with self.assertRaisesRegex(RuntimeError, "Симуляция.*уже запущена"):
            SessionStore(postgres_dsn=_DSN)
        owner = store.create("Ладислава", "female", 42)
        self.assertTrue(store.read(owner)["paused"])
        store.heartbeat(owner, "one", 1, True)
        result = store.intervene(owner, "positive", "sign-1")
        self.assertEqual(result["prana"], 75)
        now += 7
        snapshot = store.read(owner)
        self.assertEqual((snapshot["tick"], snapshot["paused"]), (20, True))
        store.close()

        now += 600
        restarted = SessionStore(postgres_dsn=_DSN, clock=lambda: now)
        self.addCleanup(restarted.close)
        self.assertEqual(restarted.read(owner), snapshot)
        repeated = restarted.intervene(owner, "positive", "sign-1")
        self.assertEqual(repeated["prana"], snapshot["prana"])
        self.assertEqual(repeated["intervention"], result["intervention"])
        with TemporaryDirectory() as directory:
            file = Path(directory) / "backup.sqlite"
            restarted.backup(file)
            self.assertEqual(SessionStore(file, clock=lambda: now).read(owner), snapshot)
