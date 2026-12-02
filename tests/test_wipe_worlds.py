import sqlite3
import unittest
from contextlib import closing, redirect_stdout
from dataclasses import replace
from io import StringIO
from pathlib import Path
from shutil import copy2
from tempfile import TemporaryDirectory
from unittest.mock import patch

from hero_remote.balance import DEFAULT_BALANCE
from hero_remote.session import SessionNotFound, SessionStore, _owner_key
from tools.wipe_worlds import main


class WipeWorldsTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "worlds.sqlite"
        self.backup = self.path.with_name("before-wipe.sqlite")
        self.store = SessionStore(self.path, clock=lambda: 0)
        self.addCleanup(self.store.close)
        self.balance = replace(DEFAULT_BALANCE, starting_gold=31)
        self.store.update_balance(self.balance)
        self.owner = self.store.create("Лада", "female", 42)

    def test_wipe_publishes_restorable_backup_and_clears_memory(self):
        second = self.store.create("Яр", "male", 7)
        session = self.store._sessions[_owner_key(self.owner)]
        session.campaign.world.hero.gold += 10
        session.dirty = True
        snapshots = {owner: self.store.read(owner) for owner in (self.owner, second)}
        snapshots[self.owner]["revision"] += 1
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE TABLE kept (value TEXT)")
            db.execute("INSERT INTO kept VALUES ('untouched')")

        self.assertEqual(self.store.wipe(self.backup), 2)
        self.assertEqual(self.backup.stat().st_mode & 0o777, 0o600)
        with closing(sqlite3.connect(self.backup)) as copy:
            self.assertEqual(copy.execute("PRAGMA journal_mode").fetchone(), ("delete",))
        self.assertEqual(self.store.list_heroes(), [])
        self.assertEqual(self.store.balance, self.balance)
        self.assertFalse(self.store._realm.players)
        with self.assertRaises(SessionNotFound):
            self.store.read(self.owner)
        self.store.close()

        restored_path = self.path.with_name("restored.sqlite")
        copy2(self.backup, restored_path)
        with closing(SessionStore(restored_path, clock=lambda: 0)) as restored:
            self.assertEqual(restored.balance, self.balance)
            for owner, expected in snapshots.items():
                self.assertEqual(restored.read(owner), expected)
        with closing(SessionStore(self.path, clock=lambda: 0)) as wiped:
            self.assertEqual(wiped.list_heroes(), [])
            self.assertEqual(wiped.balance, self.balance)
        with closing(sqlite3.connect(self.path)) as db:
            self.assertEqual(db.execute("SELECT value FROM kept").fetchone(), ("untouched",))

    def test_bad_backup_count_leaves_worlds_untouched(self):
        backup = self.store.backup

        def copy_without_worlds(path):
            with closing(sqlite3.connect(self.path, timeout=0)) as writer:
                with self.assertRaisesRegex(sqlite3.OperationalError, "database is locked"):
                    writer.execute("DELETE FROM worlds")
            backup(path)
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("DELETE FROM worlds")

        with patch.object(self.store, "backup", side_effect=copy_without_worlds):
            with self.assertRaisesRegex(ValueError, "В резервной копии 0 миров, ожидалось 1"):
                self.store.wipe(self.backup)
        self.assertFalse(self.backup.exists())
        self.assertEqual(len(self.store.list_heroes()), 1)
        self.assertEqual(self.store.read(self.owner)["hero"]["gold"], 31)

    def test_verified_backup_survives_rolled_back_deletion(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE TRIGGER keep_world BEFORE DELETE ON worlds BEGIN SELECT RAISE(IGNORE); END")
        with self.assertRaisesRegex(RuntimeError, "неожиданное число миров"):
            self.store.wipe(self.backup)
        self.assertEqual(len(self.store.list_heroes()), 1)
        with closing(sqlite3.connect(self.backup)) as copy:
            self.assertEqual(copy.execute("SELECT COUNT(*) FROM worlds").fetchone(), (1,))

    def test_command_picks_explicit_sqlite_and_refuses_an_existing_backup(self):
        self.store.close()
        self.backup.write_text("existing")
        with self.assertRaises(FileExistsError):
            with closing(SessionStore(self.path)) as store:
                store.wipe(self.backup)
        self.assertEqual(self.backup.read_text(), "existing")
        fresh = self.path.with_name("fresh.sqlite")
        output = StringIO()
        with patch.dict("os.environ", {"HERO_REMOTE_POSTGRES_DSN": "unused"}), redirect_stdout(output):
            main(["--sqlite", str(self.path), str(fresh)])
        self.assertIn("Удалено миров: 1. Осталось миров: 0.", output.getvalue())
        with closing(sqlite3.connect(fresh)) as copy, closing(sqlite3.connect(self.path)) as wiped:
            self.assertEqual(copy.execute("SELECT COUNT(*) FROM worlds").fetchone(), (1,))
            self.assertEqual(wiped.execute("SELECT COUNT(*) FROM worlds").fetchone(), (0,))
