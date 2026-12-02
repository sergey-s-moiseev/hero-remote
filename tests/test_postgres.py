import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from hero_remote.balance import Balance
from hero_remote.session import SessionStore


_DSN = os.environ.get("HERO_REMOTE_TEST_POSTGRES_DSN")


@unittest.skipUnless(_DSN, "требуется тестовая база PostgreSQL")
class PostgresSessionTest(unittest.TestCase):
    def test_import_keeps_owner_revision_and_balance(self):
        with TemporaryDirectory() as directory:
            file = Path(directory) / "source.sqlite"
            source = SessionStore(file)
            balance = Balance(starting_gold=37, healing_cooldown_seconds=17)
            source.update_balance(balance)
            owner = source.create("Лада", "female", 42)
            snapshot = source.read(owner)

            store = SessionStore(postgres_dsn=_DSN)
            try:
                self.assertEqual(store.import_sqlite(file), 1)
                self.assertEqual(store.import_sqlite(file), 0)
                self.assertEqual(store.read(owner), snapshot)
            finally:
                store.close()

            restored = SessionStore(postgres_dsn=_DSN)
            try:
                self.assertEqual(restored.balance, balance)
                self.assertEqual(restored.read(owner)["hero"]["gold"], 37)
            finally:
                restored.close()

    def test_owner_restart_sign_and_portable_backup(self):
        now = 100.0
        store = SessionStore(postgres_dsn=_DSN, clock=lambda: now)
        self.addCleanup(store.close)
        with self.assertRaisesRegex(RuntimeError, "Симуляция.*уже запущена"):
            SessionStore(postgres_dsn=_DSN)
        owner = store.create("Ладислава", "female", 42)
        self.assertFalse(store.read(owner)["paused"])
        store.heartbeat(owner, "one", 1, True)
        result = store.intervene(owner, "positive", "sign-1")
        self.assertEqual(result["prana"], 75)
        now += 7
        snapshot = store.read(owner)
        self.assertEqual((snapshot["tick"], snapshot["paused"]), (28, False))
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
