from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from decimal import Decimal
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from hero_remote.ledger import SQLiteBudget, campaign_usage


class LedgerTest(unittest.TestCase):
    def test_campaign_usage_tracks_tokens_and_keeps_legacy_cost(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "usage.db"
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("""CREATE TABLE charges (id INTEGER PRIMARY KEY, run TEXT, provider TEXT,
                           world TEXT, amount TEXT, at REAL, settled INTEGER DEFAULT 0, role TEXT)""")
                db.execute("""INSERT INTO charges VALUES
                           (1, 'live-combat', 'jev', 'world', '0.001', 1, 1, 'decision')""")
            self.assertEqual(campaign_usage("world", path)["jev"]["requests_without_tokens"], 1)

            combat = SQLiteBudget("1", path, run_id="live-combat")
            reservation = combat.offer("jev", "world", Decimal("0.01"), 80000)
            combat.settle(reservation, Decimal("0.002"), input_tokens=123, output_tokens=4)
            combat.settle(reservation, Decimal("0.03"), input_tokens=999, output_tokens=999)
            combat.offer("jev", "other-world", Decimal("0.01"), 80000)
            SQLiteBudget("1", path, run_id="probe").offer("jev", "world", Decimal("0.01"), 80000)
            narrative = SQLiteBudget("1", path, run_id="campaign-narrative")
            narrative.offer("deepseek", "world", Decimal("0.01"), 80000, role="narrative")

            usage = campaign_usage("world", path)
            self.assertEqual(usage["jev"], {
                "input_tokens": 123, "output_tokens": 4, "cost_usd": "0.003", "confirmed_requests": 2,
                "requests_without_tokens": 1, "unconfirmed_requests": 0, "reserved_usd": "0",
            })
            self.assertEqual(usage["deepseek"]["unconfirmed_requests"], 1)
            self.assertEqual(usage["deepseek"]["reserved_usd"], "0.01")
            self.assertEqual(usage["deepseek"]["cost_usd"], "0")

    def test_concurrent_probes_share_hourly_limit_and_keep_unconfirmed_cost(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "usage.db"
            probes = [SQLiteBudget("0.10", path) for _ in range(2)]

            def reserve(probe):
                return probe.offer("jev", "bench", Decimal("0.08"), 80000, False)

            with ThreadPoolExecutor(2) as workers:
                reservations = list(workers.map(reserve, probes))
            self.assertEqual(sum(value is not None for value in reservations), 1)
            winner = next(i for i, value in enumerate(reservations) if value is not None)
            other = 1 - winner
            self.assertIsNone(reserve(SQLiteBudget("0.10", path)))
            probes[winner].settle(reservations[winner], Decimal("0.01"))
            self.assertIsNotNone(reserve(probes[other]))
            self.assertEqual(probes[winner].total_usd, Decimal("0.01"))
