"""Persistent audit entries and daily player-wallet movements."""

import json
from datetime import UTC, datetime, timedelta

from .inventory import ITEM_NAMES, repair_price, shop_price


AUDIT_TABLE = """CREATE TABLE IF NOT EXISTS admin_audit (
    id BIGINT PRIMARY KEY, occurred_at BIGINT NOT NULL,
    action TEXT NOT NULL, data TEXT NOT NULL)"""
GOLD_TABLE = """CREATE TABLE IF NOT EXISTS admin_gold_flow (
    day TEXT NOT NULL, source TEXT NOT NULL, incoming BIGINT NOT NULL, outgoing BIGINT NOT NULL,
    PRIMARY KEY (day, source))"""
PRICES_TABLE = """CREATE TABLE IF NOT EXISTS admin_price_samples (
    id BIGINT PRIMARY KEY, occurred_at BIGINT NOT NULL, data TEXT NOT NULL)"""
REFERENCE_GEAR = "forge_robe.padded.smith.3"


def audit(db, at, action, **data):
    db.execute("INSERT INTO admin_audit SELECT COALESCE(MAX(id), 0) + 1, ?, ?, ? FROM admin_audit",
               (int(at * 1000), action, json.dumps(data, ensure_ascii=False)))


def audit_entries(db, before=None):
    query = "SELECT id,occurred_at,action,data FROM admin_audit"
    rows = db.execute(query + " ORDER BY id DESC LIMIT 51") if before is None else db.execute(
        query + " WHERE id < ? ORDER BY id DESC LIMIT 51", (before,))
    entries = [{"id": key, "at": at, "action": action, **json.loads(data)} for key, at, action, data in rows]
    return {"entries": entries[:50], "before": entries[49]["id"] if len(entries) > 50 else None}


def utc_day(now):
    return datetime.fromtimestamp(now, UTC).date()


def write_gold(db, changes):
    for (day, source, inbound), amount in changes.items():
        db.execute("""INSERT INTO admin_gold_flow VALUES (?, ?, ?, ?)
                      ON CONFLICT (day, source) DO UPDATE SET
                      incoming=admin_gold_flow.incoming + excluded.incoming,
                      outgoing=admin_gold_flow.outgoing + excluded.outgoing""",
                   (day, source, amount if inbound else 0, 0 if inbound else amount))


def gold_report(db, now, limit):
    today = utc_day(now)
    since = today - timedelta(days=limit - 1)
    rows = db.execute("""SELECT day,source,incoming,outgoing FROM admin_gold_flow
                         WHERE day BETWEEN ? AND ? ORDER BY day,source""", (since.isoformat(), today.isoformat()))
    first, = db.execute("SELECT MIN(day) FROM admin_gold_flow").fetchone()
    return {"first_day": first, "from": since.isoformat(), "through": today.isoformat(),
            "prices": price_index(db, int(datetime.combine(since, datetime.min.time(), UTC).timestamp() * 1000)),
            "rows": [{"date": date, "source": source, "incoming": incoming, "outgoing": outgoing}
                     for date, source, incoming, outgoing in rows]}


def record_prices(db, now, balance):
    basket = {"potion": shop_price("potion"), "repair": repair_price(20),
              "gear": shop_price(REFERENCE_GEAR), "rest": balance.tavern_rest_cost}
    row = db.execute("SELECT id,data FROM admin_price_samples ORDER BY id DESC LIMIT 1").fetchone()
    if row is None or json.loads(row[1]) != basket:
        db.execute("INSERT INTO admin_price_samples VALUES (?, ?, ?)",
                   (1 if row is None else row[0] + 1, int(now * 1000), json.dumps(basket)))


def price_index(db, since):
    first = db.execute("SELECT occurred_at,data FROM admin_price_samples ORDER BY id LIMIT 1").fetchone()
    if first is None:
        return None
    base_total = sum(json.loads(first[1]).values())

    def sample(row):
        at, data = row
        basket = json.loads(data)
        total = sum(basket.values())
        return {"at": at, "basket": basket, "total": total, "index": round(total * 100 / base_total, 2)}

    recent = db.execute("""SELECT occurred_at,data FROM admin_price_samples WHERE occurred_at>=?
                           ORDER BY id DESC LIMIT 30""", (since,)).fetchall()
    latest = recent[0] if recent else db.execute(
        "SELECT occurred_at,data FROM admin_price_samples ORDER BY id DESC LIMIT 1").fetchone()
    return {"gear_name": ITEM_NAMES[REFERENCE_GEAR], "base": sample(first), "latest": sample(latest),
            "changes": [sample(row) for row in recent]}
