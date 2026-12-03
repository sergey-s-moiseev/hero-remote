"""Устойчивый учёт резервов и затрат провайдеров."""
import sqlite3
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from uuid import uuid4

from .routing import Charge, allowed


CAMPAIGN_RUNS = ("live-combat", "campaign-narrative", "campaign-behavior", "campaign-teacher", "campaign-impulse")
_CAMPAIGN_PLACEHOLDERS = ", ".join("?" for _ in CAMPAIGN_RUNS)
USAGE_PATH = Path(__file__).resolve().parents[1] / ".bench" / "usage.sqlite3"
_LEDGER_LOCK = 0x4865726F41494C


def _usage_totals():
    return {"cost_usd": Decimal(0), "reserved_usd": Decimal(0), "input_tokens": 0, "output_tokens": 0,
            "confirmed_requests": 0, "requests_without_tokens": 0, "unconfirmed_requests": 0}


def _add_usage(totals, amount, settled, inputs, outputs):
    if settled:
        totals["confirmed_requests"] += 1
        totals["cost_usd"] += Decimal(amount)
        totals["input_tokens"] += inputs or 0
        totals["output_tokens"] += outputs or 0
        totals["requests_without_tokens"] += int(inputs is None or outputs is None)
    else:
        totals["unconfirmed_requests"] += 1
        totals["reserved_usd"] += Decimal(amount)


def _show_usage(totals):
    return {**totals, "cost_usd": format(totals["cost_usd"], "f"),
            "reserved_usd": format(totals["reserved_usd"], "f")}


def _campaign_usage(rows):
    usage = {provider: _usage_totals() for provider in ("jev", "deepseek")}
    for provider, *details in rows:
        if provider in usage:
            _add_usage(usage[provider], *details)
    return {provider: _show_usage(totals) for provider, totals in usage.items()}


def campaign_usage(world_id, path=USAGE_PATH):
    if path.is_file():
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)) as db:
            columns = {row[1] for row in db.execute("PRAGMA table_info(charges)")}
            if columns:
                token_fields = "input_tokens, output_tokens" if {"input_tokens", "output_tokens"} <= columns else "NULL, NULL"
                rows = db.execute(
                    f"SELECT provider, amount, settled, {token_fields} FROM charges "
                    f"WHERE world=? AND run IN ({_CAMPAIGN_PLACEHOLDERS})",
                    (world_id, *CAMPAIGN_RUNS),
                )
                return _campaign_usage(rows)
    return _campaign_usage(())


def _usage_dates(now, days):
    today = (now or datetime.now(timezone.utc)).astimezone(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0)
    return today - timedelta(days=days - 1), today + timedelta(days=1)


def _daily_campaign_usage(rows, first, days):
    totals_by_date = {(first + timedelta(days=offset)).date().isoformat(): _usage_totals()
                      for offset in range(days)}
    for at, *details in rows:
        key = at.astimezone(timezone.utc).date().isoformat()
        _add_usage(totals_by_date[key], *details)
    return [{"date": date, **_show_usage(totals)} for date, totals in totals_by_date.items()]


def daily_campaign_usage(path=None, *, now=None, days=30):
    path = USAGE_PATH if path is None else Path(path)
    first, end = _usage_dates(now, days)
    if path.is_file():
        with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=2)) as db:
            columns = {row[1] for row in db.execute("PRAGMA table_info(charges)")}
            if columns:
                token_fields = "input_tokens, output_tokens" if {"input_tokens", "output_tokens"} <= columns else "NULL, NULL"
                rows = db.execute(
                    f"SELECT at, amount, settled, {token_fields} FROM charges "
                    f"WHERE at >= ? AND at < ? AND run IN ({_CAMPAIGN_PLACEHOLDERS})",
                    (first.timestamp(), end.timestamp(), *CAMPAIGN_RUNS),
                )
                return _daily_campaign_usage(((datetime.fromtimestamp(at, timezone.utc), *details)
                                              for at, *details in rows), first, days)
    return _daily_campaign_usage((), first, days)


def _run_limit(value):
    limit = Decimal(str(value))
    if not limit.is_finite() or limit <= 0:
        raise ValueError("Ожидается положительный лимит расходов")
    return limit


class SQLiteBudget:
    def __init__(self, run_limit_usd, path=None, *, run_id=None, daily=False, daily_provider_cap=False):
        self.run_limit_usd = _run_limit(run_limit_usd)
        self.run_id = run_id if run_id is not None else uuid4().hex
        self.daily = daily or daily_provider_cap
        self.daily_provider_limit = self.run_limit_usd if daily_provider_cap else None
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
            db.execute("CREATE INDEX IF NOT EXISTS charges_provider ON charges(provider)")
            db.execute("CREATE INDEX IF NOT EXISTS charges_world_run ON charges(world, run)")

    @contextmanager
    def _transaction(self):
        with closing(sqlite3.connect(self.path, timeout=2)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            yield db

    def _run_total(self, db, day_start=None):
        if day_start is None:
            rows = db.execute("SELECT amount FROM charges WHERE run=?", (self.run_id,))
        else:
            rows = db.execute("SELECT amount FROM charges WHERE run=? AND at>=? AND at<?",
                              (self.run_id, day_start, day_start + 86400))
        return sum((Decimal(amount) for amount, in rows), Decimal(0))

    @property
    def total_usd(self):
        with self._transaction() as db:
            return self._run_total(db)

    def offer(self, provider, world_id, amount, now, exploratory=False, *, role="decision"):
        day_start = (now // 86400) * 86400
        with self._transaction() as db:
            rows = db.execute(
                "SELECT provider, world, amount, at, role FROM charges WHERE at >= ?",
                (min(now - 3600, day_start),),
            )
            entries = [Charge(p, w, Decimal(cost), at, r) for p, w, cost, at, r in rows]
            provider_total = sum((Decimal(cost) for cost, in db.execute(
                "SELECT amount FROM charges WHERE provider=?", (provider,))), Decimal(0))
            run_spent = self._run_total(db, day_start if self.daily else None)
            if not allowed(entries, provider, world_id, amount, now, exploratory,
                           run_spent, self.run_limit_usd, role, provider_spent=provider_total,
                           daily_provider_limit=self.daily_provider_limit):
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


class LedgerError(RuntimeError):
    """Учёт недоступен. Внешний запрос без резерва отправлять нельзя."""


class PostgresLedger:
    def __init__(self, dsn):
        try:
            import psycopg
        except ImportError:
            raise RuntimeError("Установите зависимости из requirements-postgres.txt") from None
        self._driver = psycopg
        self._dsn = dsn
        with self._transaction(write=True) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS ai_charges (
                id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                run TEXT NOT NULL,
                provider TEXT NOT NULL CHECK (provider IN ('jev', 'deepseek')),
                world TEXT NOT NULL,
                amount NUMERIC NOT NULL CHECK (amount >= 0 AND amount < 'Infinity'::numeric),
                at TIMESTAMPTZ NOT NULL,
                settled BOOLEAN NOT NULL DEFAULT FALSE,
                role TEXT NOT NULL CHECK (role IN ('decision', 'narrative')),
                input_tokens BIGINT CHECK (input_tokens >= 0),
                output_tokens BIGINT CHECK (output_tokens >= 0))""")
            db.execute("CREATE INDEX IF NOT EXISTS ai_charges_at ON ai_charges(at)")
            db.execute("CREATE INDEX IF NOT EXISTS ai_charges_run ON ai_charges(run)")
            db.execute("CREATE INDEX IF NOT EXISTS ai_charges_provider ON ai_charges(provider)")
            db.execute("CREATE INDEX IF NOT EXISTS ai_charges_world_run ON ai_charges(world, run)")

    @contextmanager
    def _transaction(self, *, write=False):
        try:
            with self._driver.connect(self._dsn, connect_timeout=3) as db:
                if write:
                    db.execute("SET TRANSACTION ISOLATION LEVEL READ COMMITTED")
                    db.execute("SET LOCAL lock_timeout = '2s'")
                    db.execute("SELECT pg_advisory_xact_lock(%s)", (_LEDGER_LOCK,))
                yield db
        except self._driver.Error:
            raise LedgerError("Не удалось обновить журнал расходов PostgreSQL") from None

    def budget(self, run_limit_usd, *, run_id=None, daily=False, daily_provider_cap=False):
        return PostgresBudget(self, run_limit_usd, run_id=run_id, daily=daily,
                              daily_provider_cap=daily_provider_cap)

    def campaign_usage(self, world_id):
        with self._transaction() as db:
            rows = db.execute(
                "SELECT provider, amount, settled, input_tokens, output_tokens FROM ai_charges "
                "WHERE world=%s AND run=ANY(%s)", (world_id, list(CAMPAIGN_RUNS)),
            )
            return _campaign_usage(rows)

    def daily_campaign_usage(self, *, now=None, days=30):
        first, end = _usage_dates(now, days)
        with self._transaction() as db:
            rows = db.execute(
                "SELECT at, amount, settled, input_tokens, output_tokens FROM ai_charges "
                "WHERE at >= %s AND at < %s AND run=ANY(%s)", (first, end, list(CAMPAIGN_RUNS)),
            )
            return _daily_campaign_usage(rows, first, days)


class PostgresBudget:
    def __init__(self, ledger, run_limit_usd, *, run_id=None, daily=False, daily_provider_cap=False):
        self._ledger = ledger
        self.run_limit_usd = _run_limit(run_limit_usd)
        self.run_id = uuid4().hex if run_id is None else run_id
        self.daily = daily or daily_provider_cap
        self.daily_provider_limit = self.run_limit_usd if daily_provider_cap else None

    def _run_total(self, db, day_start=None):
        if day_start is None:
            row = db.execute("SELECT COALESCE(SUM(amount), 0) FROM ai_charges WHERE run=%s", (self.run_id,))
        else:
            row = db.execute(
                "SELECT COALESCE(SUM(amount), 0) FROM ai_charges WHERE run=%s AND at>=%s AND at<%s",
                (self.run_id, day_start, day_start + timedelta(days=1)),
            )
        (total,) = row.fetchone()
        return total

    @property
    def total_usd(self):
        with self._ledger._transaction() as db:
            return self._run_total(db)

    def offer(self, provider, world_id, amount, now, exploratory=False, *, role="decision"):
        day_start = datetime.fromtimestamp((now // 86400) * 86400, timezone.utc)
        since = min(datetime.fromtimestamp(now - 3600, timezone.utc), day_start)
        with self._ledger._transaction(write=True) as db:
            rows = db.execute(
                "SELECT provider, world, amount, at, role FROM ai_charges WHERE at >= %s", (since,),
            )
            entries = (Charge(p, w, cost, at.timestamp(), r) for p, w, cost, at, r in rows)
            (provider_total,) = db.execute(
                "SELECT COALESCE(SUM(amount), 0) FROM ai_charges WHERE provider=%s", (provider,),
            ).fetchone()
            run_spent = self._run_total(db, day_start if self.daily else None)
            if not allowed(entries, provider, world_id, amount, now, exploratory, run_spent,
                           self.run_limit_usd, role, provider_spent=provider_total,
                           daily_provider_limit=self.daily_provider_limit):
                return None
            (reservation_id,) = db.execute(
                "INSERT INTO ai_charges (run, provider, world, amount, at, role) VALUES (%s, %s, %s, %s, %s, %s) "
                "RETURNING id",
                (self.run_id, provider, world_id, amount, datetime.fromtimestamp(now, timezone.utc), role),
            ).fetchone()
            return reservation_id

    def settle(self, reservation_id, actual_usd, *, input_tokens=None, output_tokens=None):
        with self._ledger._transaction(write=True) as db:
            db.execute(
                "UPDATE ai_charges SET amount=%s, settled=TRUE, input_tokens=%s, output_tokens=%s "
                "WHERE id=%s AND run=%s AND NOT settled",
                (actual_usd, input_tokens, output_tokens, reservation_id, self.run_id),
            )


def configured_probe_budget(limit):
    from .postgres import configured_dsn

    dsn = configured_dsn()
    return PostgresLedger(dsn).budget(limit) if dsn else SQLiteBudget(limit)
