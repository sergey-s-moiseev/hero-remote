from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal
from os import environ
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from time import monotonic
import unittest
from uuid import uuid4

from hero_remote.ledger import LedgerError, PostgresLedger, SQLiteBudget, campaign_usage, daily_campaign_usage
from hero_remote.narrative import DeepSeekNarrator, Scene
from hero_remote.routing import Rate


class LedgerTest(unittest.TestCase):
    def test_configured_provider_caps_are_independent_and_reset_at_midnight(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "usage.db"
            midnight = datetime(2026, 11, 28, tzinfo=timezone.utc).timestamp()
            budgets = (
                ("jev", "campaign-teacher", "decision", Decimal("2.50")),
                ("deepseek", "campaign-narrative", "narrative", Decimal("5.00")),
            )
            for provider, run, role, limit in budgets:
                with self.subTest(provider=provider):
                    budget = SQLiteBudget(limit, path, run_id=run, daily_provider_cap=True)
                    with closing(sqlite3.connect(path)) as db, db:
                        db.executemany(
                            "INSERT INTO charges (run,provider,world,amount,at,role) VALUES (?,?,?,?,?,?)",
                            [(run, provider, "prior-world", "10", midnight - 86401, role),
                             ("another-run", provider, "same-day-world", str(limit - Decimal(".01")), midnight - 1, role)],
                        )
                    self.assertIsNotNone(budget.offer(provider, "first", Decimal(".01"), midnight - 1, role=role))
                    self.assertIsNone(budget.offer(provider, "second", Decimal(".01"), midnight - 1, role=role))
                    self.assertIsNotNone(budget.offer(provider, "second", Decimal(".01"), midnight, role=role))

    def test_daily_teacher_limit_survives_reopening_and_recovers_at_midnight(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "usage.db"
            limit = Decimal("0.01")
            midnight = datetime(2026, 11, 28, tzinfo=timezone.utc).timestamp()
            budget = SQLiteBudget(limit, path, run_id="campaign-teacher", daily=True)
            self.assertIsNotNone(budget.offer("jev", "first-world", limit, midnight - 1800))
            reopened = SQLiteBudget(limit, path, run_id="campaign-teacher", daily=True)
            self.assertIsNone(reopened.offer("jev", "second-world", limit, midnight - 1))
            self.assertIsNotNone(reopened.offer("jev", "second-world", limit, midnight))
            self.assertEqual(reopened.total_usd, 2 * limit)
            self.assertEqual(campaign_usage("second-world", path)["jev"]["reserved_usd"], "0.01")

    def test_cumulative_stop_counts_other_runs_and_unsettled_reservations(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "usage.db"
            combat = SQLiteBudget(5, path, run_id="live-combat")
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("INSERT INTO charges (run,provider,world,amount,at,settled,role) VALUES (?,?,?,?,?,?,?)",
                           ("campaign-behavior", "jev", "another-world", "4.74", 0, 1, "decision"))
            reserved = combat.offer("jev", "world", Decimal(".01"), 864000)
            self.assertIsNotNone(reserved)
            reopened = SQLiteBudget(5, path, run_id="campaign-behavior")
            self.assertIsNone(reopened.offer("jev", "world", Decimal(".005"), 864000))
            self.assertIsNotNone(reopened.offer("deepseek", "world", Decimal(".005"), 864000))
            combat.settle(reserved, Decimal(".001"))
            self.assertIsNotNone(reopened.offer("jev", "world", Decimal(".005"), 864000))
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

    def test_daily_usage_groups_all_game_worlds_by_utc_day(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "usage.db"
            day = datetime(2026, 11, 28, tzinfo=timezone.utc)
            boundary = day.timestamp()
            self.assertEqual(len(daily_campaign_usage(path, now=day)), 30)
            SQLiteBudget("1", path, run_id="live-combat")
            with closing(sqlite3.connect(path)) as db, db:
                db.executemany(
                    "INSERT INTO charges (run,provider,world,amount,at,settled,input_tokens,output_tokens) "
                    "VALUES (?,?,?,?,?,?,?,?)",
                    [
                        ("live-combat", "jev", "one", "0.002", boundary - 1, 1, 9, 4),
                        ("campaign-narrative", "deepseek", "two", "0.004", boundary, 1, 5, 2),
                        ("campaign-behavior", "jev", "three", "0.006", boundary, 1, None, None),
                        ("live-combat", "jev", "one", "0.008", boundary, 0, None, None),
                        ("probe", "jev", "one", "0.1", boundary, 1, 1000, 1000),
                    ],
                )
            empty, yesterday, today = daily_campaign_usage(path, now=day, days=3)
            self.assertEqual(empty["cost_usd"], "0")
            self.assertEqual((yesterday["date"], yesterday["cost_usd"]), ("2026-11-27", "0.002"))
            self.assertEqual(today, {
                "date": "2026-11-28", "cost_usd": "0.010", "reserved_usd": "0.008",
                "input_tokens": 5, "output_tokens": 2, "confirmed_requests": 2,
                "requests_without_tokens": 1, "unconfirmed_requests": 1,
            })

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

    def test_narrative_falls_back_when_a_reservation_cannot_be_recorded(self):
        class OfflineLedger:
            def offer(self, *args, **kwargs):
                raise LedgerError("Нет соединения с PostgreSQL")

        def transport(*args):
            self.fail("Запрос отправлен без резерва")

        narrator = DeepSeekNarrator("unused", rate=Rate("0.30", "1.20"), budget=OfflineLedger(), transport=transport)
        self.assertIsNone(narrator.select(Scene("Факт", ("Реплика",)), "world", "voice", monotonic() + 1))


_DSN = environ.get("HERO_REMOTE_TEST_POSTGRES_DSN")


@unittest.skipUnless(_DSN, "требуется тестовая база PostgreSQL")
class PostgresLedgerTest(unittest.TestCase):
    def setUp(self):
        import psycopg
        from psycopg.conninfo import make_conninfo
        from psycopg.sql import SQL, Identifier

        schema = f"ai_ledger_test_{uuid4().hex}"
        with psycopg.connect(_DSN) as db:
            db.execute(SQL("CREATE SCHEMA {}").format(Identifier(schema)))

        def clean_schema():
            with psycopg.connect(_DSN) as db:
                db.execute(SQL("DROP SCHEMA {} CASCADE").format(Identifier(schema)))

        self.addCleanup(clean_schema)
        self.dsn = make_conninfo(_DSN, options=f"-c search_path={schema}")

    def test_concurrent_runs_share_the_provider_stop_threshold(self):
        ledger = PostgresLedger(self.dsn)
        with ledger._transaction(write=True) as db:
            db.execute("INSERT INTO ai_charges (run, provider, world, amount, at, role) "
                       "VALUES ('history', 'deepseek', 'old-world', 9.49, '2026-11-27 12:00+00', 'narrative')")
        at = datetime(2026, 11, 28, 12, tzinfo=timezone.utc).timestamp()
        budgets = [ledger.budget(10), PostgresLedger(self.dsn).budget(10)]
        with ThreadPoolExecutor(2) as workers:
            results = list(workers.map(
                lambda budget: budget.offer("deepseek", "world", Decimal(".01"), at, role="narrative"), budgets))
        self.assertEqual(sum(result is not None for result in results), 1)
        self.assertIsNotNone(budgets[0].offer("jev", "world", Decimal(".01"), at))

    def test_daily_teacher_limit_recovers_at_midnight(self):
        ledger = PostgresLedger(self.dsn)
        limit = Decimal("0.01")
        midnight = datetime(2026, 11, 28, tzinfo=timezone.utc).timestamp()
        budget = ledger.budget(limit, run_id="campaign-teacher", daily=True)
        self.assertIsNotNone(budget.offer("jev", "first-world", limit, midnight - 1800))
        self.assertIsNone(budget.offer("jev", "second-world", limit, midnight - 1))
        self.assertIsNotNone(budget.offer("jev", "second-world", limit, midnight))
        self.assertEqual(budget.total_usd, 2 * limit)

    def test_concurrent_reservations_persist_and_keep_provider_usage(self):
        ledger = PostgresLedger(self.dsn)
        reopened = PostgresLedger(self.dsn)
        combat = ledger.budget("0.10", run_id="live-combat")
        behavior = reopened.budget("0.20", run_id="campaign-behavior")
        at = datetime(2026, 11, 28, 12, tzinfo=timezone.utc)
        now = at.timestamp()
        budgets = (combat, behavior)

        def reserve(budget):
            return budget.offer("jev", "world", Decimal("0.08"), now)

        with ThreadPoolExecutor(2) as workers:
            reservations = list(workers.map(reserve, budgets))
        (winner,) = [i for i, reservation in enumerate(reservations) if reservation is not None]
        narrative = reopened.budget("0.10", run_id="campaign-narrative")
        self.assertIsNone(narrative.offer("deepseek", "world", Decimal("0.01"), now, role="narrative"))
        self.assertEqual(reopened.campaign_usage("world")["jev"]["reserved_usd"], "0.08")

        settled = reopened.budget("0.10", run_id=budgets[winner].run_id)
        settled.settle(reservations[winner], Decimal("0.015"), input_tokens=123, output_tokens=2)
        budgets[winner].settle(reservations[winner], Decimal("0.5"))
        self.assertEqual(settled.total_usd, Decimal("0.015"))
        self.assertIsNone(settled.offer("jev", "different", Decimal("0.09"), now))
        self.assertEqual(reopened.campaign_usage("world")["jev"]["input_tokens"], 123)

        self.assertIsNotNone(narrative.offer("deepseek", "world", Decimal("0.02"), now, role="narrative"))
        self.assertIsNone(narrative.offer("deepseek", "world", Decimal("0.01"), now + 3599, role="narrative"))
        self.assertIsNotNone(narrative.offer("deepseek", "world", Decimal("0.01"), now + 3600, role="narrative"))
        self.assertIsNotNone(reopened.budget("0.01").offer("jev", "world", Decimal("0.005"), now))
        self.assertEqual(reopened.daily_campaign_usage(now=at, days=1), [{
            "date": "2026-11-28", "cost_usd": "0.015", "reserved_usd": "0.03", "input_tokens": 123,
            "output_tokens": 2, "confirmed_requests": 1, "requests_without_tokens": 0, "unconfirmed_requests": 2,
        }])
