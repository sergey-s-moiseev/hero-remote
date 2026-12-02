"""Read-only operations snapshot built while the session store is locked."""

from collections import Counter
from datetime import UTC, datetime, timedelta
from statistics import median

from .auction import is_open
from .campaign_map import PLACES
from .progression import CLASSES
from .world import TICK_SECONDS


ACTIVITY = {"victory": "victories", "defeat": "defeats",
            "quest_reward": "quests", "local_quest_reward": "quests"}
GOLD_EVENTS = {
    "victory": ("combat_rewards", "gold"),
    "quest_reward": ("quest_rewards", "gold"),
    "local_quest_reward": ("quest_rewards", "gold"),
    "arena_finished": ("arena_rewards", "gold"),
    "rest_started": ("rest_costs", "cost"),
    "defeat": ("defeat_losses", "lost_gold"),
}
RECENT_KINDS = ACTIVITY.keys() | {"arena_finished", "auction_sold", "auction_bought"}
TRACKED_KINDS = RECENT_KINDS | GOLD_EVENTS.keys()
SIMULATION_DELAY = 15
DAY_MS = 86_400_000


def overview(entries, sessions, realm, now, wall_now):
    today = datetime.fromtimestamp(wall_now, UTC).date()
    dates = [today - timedelta(days=offset) for offset in reversed(range(7))]
    days = {date.isoformat(): dict(date=date.isoformat(), victories=0, defeats=0, quests=0)
            for date in dates}
    start = int(datetime.combine(dates[0], datetime.min.time(), UTC).timestamp() * 1000)
    end = int(wall_now * 1000)
    shared = {"id": "shared", "kind": "shared", "tick": realm.phase.tick,
              "heroes": 0, "viewers": 0, "simulating": 0}
    shards = [shared]
    levels = Counter()
    gold_events = dict.fromkeys((field for field, _ in GOLD_EVENTS.values()), 0)
    recent = []
    wallets = []
    alerts = []
    outcomes = [Counter(), Counter()]
    for row in entries:
        key = row["id"]
        session = sessions.get(key)
        if session is None:
            row.update(status="unavailable")
            alerts.append(dict(kind="unavailable", hero_id=key))
            continue
        campaign = session.campaign
        world = campaign.world
        hero = world.hero
        sleeping = bool(session.god and session.god.limbo_started_at is not None)
        attached = getattr(campaign, "shared_world", None) is realm
        watching = not sleeping and any(tab.expires > now for tab in session.tabs.values())
        if attached:
            shard = shared
        else:
            shard = {"id": key, "kind": "demo" if row["demo"] else "isolated", "tick": world.tick,
                     "name": row["name"], "heroes": 0, "viewers": 0, "simulating": 0}
            shards.append(shard)
        shard["heroes"] += 1
        shard["viewers"] += int(watching)
        shard["simulating"] += int(not sleeping)
        location = getattr(campaign, "location", world.location)
        place = PLACES.get(location)
        hero_class = CLASSES.get(hero.specialization)
        row.update(shard=shard["id"], status="limbo" if sleeping else "watching" if watching else "active",
                   level=hero.level, gold=hero.gold, hp=hero.hp, max_hp=hero.max_hp,
                   location=place.label if place else location, class_name=hero_class.name if hero_class else None,
                   last_seen_at=session.last_seen_at, in_combat=not sleeping and bool(world.combat))
        if not sleeping:
            if now - session.next_tick >= SIMULATION_DELAY:
                alerts.append(dict(kind="simulation_lag", hero_id=key, seconds=int(now - session.next_tick)))
            elif (travel := getattr(campaign, "travel", None)) and (
                    overdue := (world.tick - travel.end_tick) * TICK_SECONDS) >= SIMULATION_DELAY:
                alerts.append(dict(kind="travel_lag", hero_id=key, seconds=int(overdue)))
        if not attached:
            continue
        levels[hero.level] += 1
        wallets.append(hero.gold)
        for event in world.events:
            stamp = event.occurred_at_ms
            if event.kind not in TRACKED_KINDS or event.actor_id != "hero" or stamp is None or not start <= stamp <= end:
                continue
            if event.kind in ACTIVITY:
                date = datetime.fromtimestamp(stamp / 1000, UTC).date().isoformat()
                days[date][ACTIVITY[event.kind]] += 1
            if event.kind in ("victory", "defeat") and (age := end - stamp) < 2 * DAY_MS:
                outcomes[age // DAY_MS][event.kind] += 1
            if event.kind in GOLD_EVENTS:
                field, detail = GOLD_EVENTS[event.kind]
                gold_events[field] += event.details.get(detail, 0)
            if event.kind in RECENT_KINDS:
                recent.append({"kind": event.kind, "at": stamp, "hero_id": key, "name": row["name"]})
    market = getattr(realm.host, "market_auction", None)
    current, previous = outcomes
    current_total, previous_total = sum(current.values()), sum(previous.values())
    if min(current_total, previous_total) >= 10:
        rate, baseline = current["defeat"] / current_total, previous["defeat"] / previous_total
        if rate - baseline >= .2:
            alerts.insert(0, dict(kind="defeat_spike", rate=round(rate * 100), baseline=round(baseline * 100),
                                  current_total=current_total, previous_total=previous_total))
    wallet_total = sum(wallets)
    wallets.sort(reverse=True)
    richest_count = (len(wallets) + 9) // 10
    wallet_summary = {"median": median(wallets) if wallets else None, "maximum": wallets[0] if wallets else None,
                      "top_count": richest_count,
                      "top_share": round(100 * sum(wallets[:richest_count]) / wallet_total) if wallet_total else None}
    return {"generated_at": wall_now, "shards": shards, "heroes": entries,
            "levels": dict(sorted(levels.items())), "days": list(days.values()),
            "alerts": alerts,
            "recent": sorted(recent, key=lambda event: event["at"], reverse=True)[:12],
            "economy": {"hero_gold": wallet_total, "wallets": wallet_summary,
                        "gold_events": gold_events, "market": None if market is None else {
                "trader_gold": sum(market.trader_gold.values()), "auction_fees": market.fee_gold,
                "auction_lots": len(market.pending) + len(market.lots),
                "auction_open": is_open(realm.phase.tick)}}}
