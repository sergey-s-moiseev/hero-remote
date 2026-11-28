"""Durable reservations shared by local probe processes."""
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from .routing import Charge, allowed


CAMPAIGN_RUNS = ("live-combat", "campaign-narrative", "campaign-behavior")
USAGE_PATH = Path(__file__).resolve().parents[1] / ".bench" / "usage.sqlite3"


def campaign_usage(world_id, path=USAGE_PATH):
    usage = {
        provider: {"input_tokens": 0, "output_tokens": 0, "cost_usd": Decimal(0),
                   "confirmed_requests": 0, "requests_without_tokens": 0,
                   "unconfirmed_requests": 0, "reserved_usd": Decimal(0)}
        for provider in ("jev", "deepseek")
    }
    if path.is_file():
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)) as db:
            columns = {row[1] for row in db.execute("PRAGMA table_info(charges)")}
            if columns:
                token_fields = "input_tokens, output_tokens" if {"input_tokens", "output_tokens"} <= columns else "NULL, NULL"
                rows = db.execute(
                    f"SELECT provider, amount, settled, {token_fields} FROM charges "
                    "WHERE world=? AND run IN (?, ?, ?)",
                    (world_id, *CAMPAIGN_RUNS),
                )
                for provider, amount, settled, inputs, outputs in rows:
                    totals = usage.get(provider)
                    if totals is None:
                        continue
                    if settled:
                        totals["confirmed_requests"] += 1
                        totals["cost_usd"] += Decimal(amount)
                        totals["input_tokens"] += inputs or 0
                        totals["output_tokens"] += outputs or 0
                        totals["requests_without_tokens"] += int(inputs is None or outputs is None)
                    else:
                        totals["unconfirmed_requests"] += 1
                        totals["reserved_usd"] += Decimal(amount)
    for totals in usage.values():
        for field in ("cost_usd", "reserved_usd"):
            totals[field] = format(totals[field], "f")
    return usage


def daily_campaign_usage(path=None, *, now=None, days=30):
    path = USAGE_PATH if path is None else Path(path)
    today = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0)
    first = today - timedelta(days=days - 1)
    days_by_date = {
        (first + timedelta(days=offset)).date().isoformat(): {
            "cost_usd": Decimal(0), "reserved_usd": Decimal(0), "input_tokens": 0, "output_tokens": 0,
            "confirmed_requests": 0, "requests_without_tokens": 0, "unconfirmed_requests": 0,
        }
        for offset in range(days)
    }
    if path.is_file():
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)) as db:
            columns = {row[1] for row in db.execute("PRAGMA table_info(charges)")}
            if columns:
                token_fields = "input_tokens, output_tokens" if {"input_tokens", "output_tokens"} <= columns else "NULL, NULL"
                rows = db.execute(
                    f"SELECT at, amount, settled, {token_fields} FROM charges "
                    "WHERE at >= ? AND at < ? AND run IN (?, ?, ?)",
                    (first.timestamp(), (today + timedelta(days=1)).timestamp(), *CAMPAIGN_RUNS),
                )
                for at, amount, settled, inputs, outputs in rows:
                    day = days_by_date[datetime.fromtimestamp(at, timezone.utc).date().isoformat()]
                    if settled:
                        day["cost_usd"] += Decimal(amount)
                        day["confirmed_requests"] += 1
                        day["input_tokens"] += inputs or 0
                        day["output_tokens"] += outputs or 0
                        day["requests_without_tokens"] += int(inputs is None or outputs is None)
                    else:
                        day["reserved_usd"] += Decimal(amount)
                        day["unconfirmed_requests"] += 1
    return [{"date": date, **totals, "cost_usd": format(totals["cost_usd"], "f"),
             "reserved_usd": format(totals["reserved_usd"], "f")} for date, totals in days_by_date.items()]


class SQLiteBudget:
    def __init__(self, run_limit_usd, path=None, *, run_id=None):
        self.run_limit_usd = Decimal(str(run_limit_usd))
        if not self.run_limit_usd.is_finite() or self.run_limit_usd <= 0:
            raise ValueError("Ожидается положительный лимит расходов")
        self.run_id = run_id if run_id is not None else uuid4().hex
        self.path = Path(path) if path else USAGE_PATH
        self.path.parent.mkdir(exist_ok=True, parents=True)
        with self._transaction() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS charges (
                id INTEGER PRIMARY KEY, run TEXT NOT NULL, provider TEXT NOT NULL,
                world TEXT NOT NULL, amount TEXT NOT NULL, at REAL NOT NULL,
                settled INTEGER NOT NULL DEFAULT 0,
                role TEXT NOT NULL DEFAULT 'decision',
                input_tokens INTEGER, output_tokens INTEGER)""")
            columns = {row[1] for row in db.execute("PRAGMA table_info(charges)")}
            if "role" not in columns:
                db.execute("ALTER TABLE charges ADD COLUMN role TEXT NOT NULL DEFAULT 'decision'")
            for field in ("input_tokens", "output_tokens"):
                if field not in columns:
                    db.execute(f"ALTER TABLE charges ADD COLUMN {field} INTEGER")
            db.execute("CREATE INDEX IF NOT EXISTS charges_at ON charges(at)")
            db.execute("CREATE INDEX IF NOT EXISTS charges_run ON charges(run)")
            db.execute("CREATE INDEX IF NOT EXISTS charges_world_run ON charges(world, run)")

    @contextmanager
    def _transaction(self):
        with closing(sqlite3.connect(self.path, timeout=2)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            yield db

    def _run_total(self, db):
        rows = db.execute("SELECT amount FROM charges WHERE run=?", (self.run_id,))
        return sum((Decimal(amount) for amount, in rows), Decimal(0))

    @property
    def total_usd(self):
        with self._transaction() as db:
            return self._run_total(db)

    def offer(self, provider, world_id, amount, now, exploratory=False, *, role="decision"):
        with self._transaction() as db:
            rows = db.execute(
                "SELECT provider, world, amount, at, role FROM charges WHERE at >= ?",
                (min(now - 3600, (now // 86400) * 86400),),
            )
            entries = [Charge(p, w, Decimal(cost), at, r) for p, w, cost, at, r in rows]
            if not allowed(entries, provider, world_id, amount, now, exploratory,
                           self._run_total(db), self.run_limit_usd, role):
                return None
            cursor = db.execute(
                "INSERT INTO charges (run,provider,world,amount,at,role) VALUES (?,?,?,?,?,?)",
                (self.run_id, provider, world_id, str(amount), now, role),
            )
            return cursor.lastrowid

    def settle(self, reservation_id, actual_usd, *, input_tokens=None, output_tokens=None):
        with self._transaction() as db:
            db.execute(
                "UPDATE charges SET amount=?, settled=1, input_tokens=?, output_tokens=? "
                "WHERE id=? AND run=? AND settled=0",
                (str(actual_usd), input_tokens, output_tokens, reservation_id, self.run_id),
            )
