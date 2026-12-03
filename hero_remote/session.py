"""Гостевые миры, серверные тики и учёт наблюдения."""

import hashlib
import json
import math
import os
import secrets
import sqlite3
import time
import unicodedata
from collections import Counter
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass, field
from functools import partial
from logging import getLogger
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock, RLock

from .admin_history import (AUDIT_TABLE, GOLD_TABLE, PRICES_TABLE, audit, audit_entries, gold_report,
                            record_prices, utc_day, write_gold)
from .balance import Balance, DEFAULT_BALANCE
from .gods import GodPresence
from .digest import AbsenceArchive, build_digest
from .journal import journal_event, party_episode, recent_feed, recent_party_interactions
from .narrative import saved_generated_speech, valid_generated_line
from .possession import IMPULSES
from .shared_world import SharedWorld
from .store import CATALOG_VERSION, RULES_VERSION, SCHEMA_VERSION, dump_campaign, load_campaign
from .world import TICK_SECONDS


CLIENT_VERSION = 127
ANIMATION_DEFAULT = "mixamo"
LEASE_SECONDS = 5.0
# Максимум тиков догона за один вызов _sync (100 с симуляции при TICK_SECONDS=0.25):
# один отставший мир не должен блокировать общий замок на десятки тысяч тиков.
MAX_SYNC_TICKS = 400
# Максимум вкладок на сессию: новая вкладка вытесняет самую старую по аренде.
MAX_TABS = 8
SAVE_INTERVAL = 5.0
TRUST_DECAY_SECONDS = 24 * 60 * 60
LOG = getLogger(__name__)
_WORLD_TABLE = """CREATE TABLE IF NOT EXISTS worlds (
    owner TEXT PRIMARY KEY, name TEXT NOT NULL, gender TEXT NOT NULL,
    revision BIGINT NOT NULL, data TEXT NOT NULL)"""
_BALANCE_TABLE = """CREATE TABLE IF NOT EXISTS game_balance (
    id INTEGER PRIMARY KEY CHECK (id = 1), data TEXT NOT NULL)"""


class SessionNotFound(KeyError):
    pass


class IncompatibleSave(ValueError):
    pass


class IncompatibleClient(ValueError):
    pass


class SessionBusy(RuntimeError):
    pass


@dataclass
class Tab:
    seq: int
    expires: float
    dialogue_seq: int | None = None


@dataclass
class Session:
    name: str
    gender: str
    campaign: object
    next_tick: float
    save_at: float
    revision: int = 0
    tabs: dict[str, Tab] = field(default_factory=dict)
    last_activity_at: float | None = None
    last_seen_at: float | None = None
    dirty: bool = False
    shared_meta: dict | None = None
    fortress_demo: bool = False
    absence: AbsenceArchive = field(default_factory=AbsenceArchive)
    god: GodPresence | None = None
    gold_changes: Counter = field(default_factory=Counter)

    def __post_init__(self):
        self.campaign.world.archive_events = self.archive_events
        self.campaign.world.gold_changed = self.record_gold

    def record_gold(self, source, amount):
        if amount and getattr(self.campaign, "shared_world", None) is not None:
            day = utc_day(self.campaign.world.event_clock()).isoformat()
            self.gold_changes[day, source, amount > 0] += abs(amount)
            self.dirty = True

    def archive_events(self, events):
        self.absence.collect(events, self.last_seen_at)

    def digest(self, now):
        return build_digest(self.campaign.world.events, self.last_seen_at, now,
                            name=self.name, gender=self.gender,
                            hero_actor_id=getattr(self.campaign, "shared_actor_id", None) or "hero",
                            archive=self.absence)

    def mark_seen(self, now):
        self.last_activity_at = self.last_seen_at = now
        self.absence = AbsenceArchive()


def _default_campaign(seed):
    from .campaign import Campaign

    return Campaign(seed)


def validate_name(name):
    if not isinstance(name, str):
        raise ValueError("Имя должно быть строкой")
    name = unicodedata.normalize("NFC", name.strip())
    count = sum(not unicodedata.category(char).startswith("M") for char in name)
    if (not 2 <= count <= 24 or len(name) > 120
            or any(char in "<>" or unicodedata.category(char).startswith("C") for char in name)):
        raise ValueError("Имя должно содержать от 2 до 24 видимых символов без управляющих знаков и разметки")
    return name


def _owner_key(owner):
    if not isinstance(owner, str) or len(owner) != 43 or not owner.isascii():
        raise SessionNotFound("Гостевой мир не найден")
    return hashlib.sha256(owner.encode()).hexdigest()


def _envelope(session, dump, *, shared_roster=None):
    campaign = session.campaign
    realm = getattr(campaign, "shared_world", None)
    host = (not realm or realm.is_host(campaign)) if shared_roster is None else shared_roster
    state = dump(campaign, include_roster=host) if dump is dump_campaign else dump(campaign)
    envelope = {"schema": SCHEMA_VERSION, "rules": RULES_VERSION, "catalog": CATALOG_VERSION,
                "state": state, "last_activity_at": session.last_activity_at, "last_seen_at": session.last_seen_at}
    if session.absence.counts or session.absence.highlights:
        envelope["absence"] = session.absence.dump()
    if session.fortress_demo:
        envelope["fortress_demo"] = True
    if session.god:
        envelope["god"] = asdict(session.god)
    if realm:
        actor = campaign.shared_actor_id
        envelope["shared"] = {"tick": realm.phase.tick, "roster": host, "roster_seed": realm.roster_seed}
        if host:
            state["shared_roster_seed"] = realm.roster_seed
            if realm.visitor_positions:
                envelope["shared"]["visitor_positions"] = realm.visitor_positions
        if expedition := realm.expeditions.get(actor):
            envelope["shared"]["expedition"] = asdict(expedition)
    return json.dumps(envelope, ensure_ascii=False, allow_nan=False)


class SessionStore:
    """Серверный мир с отдельным состоянием каждого героя."""

    def __init__(self, path=None, *, postgres_dsn=None, clock=time.monotonic, wall_clock=time.time,
                 create=_default_campaign, restore=load_campaign, dump=dump_campaign,
                 submit_teacher=None, submit_sign_analysis=None, submit_impulse=None):
        self.path = None
        self._postgres = None
        if postgres_dsn:
            from .postgres import PostgresStorage

            self._postgres = PostgresStorage(postgres_dsn)
        else:
            self.path = Path(path)
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self.clock = clock
        self.wall_clock = wall_clock
        self._submit_teacher = submit_teacher
        self._submit_sign_analysis = submit_sign_analysis
        self._submit_impulse = submit_impulse
        self._create = create
        self._restore = restore
        self._dump = dump
        self._lock = RLock()
        self._trial_slot = Lock()
        self._sessions: dict[str, Session | None] = {}
        self._closed = False
        self._realm = SharedWorld(arena_pair_heroes=os.environ.get("HERO_REMOTE_ARENA_PAIR_HEROES", "1") != "0")
        try:
            with self._db() as db:
                if not self._postgres:
                    db.execute("PRAGMA journal_mode=WAL")
                db.execute(_WORLD_TABLE)
                db.execute(_BALANCE_TABLE)
                db.execute(AUDIT_TABLE)
                db.execute(GOLD_TABLE)
                db.execute(PRICES_TABLE)
                row = db.execute("SELECT data FROM game_balance WHERE id=1").fetchone()
                self.balance = Balance(**json.loads(row[0])) if row else DEFAULT_BALANCE
                record_prices(db, self.wall_clock(), self.balance)
                worlds = db.execute("SELECT owner,name,gender,revision,data FROM worlds ORDER BY owner").fetchall()
            now = self.clock()
            for key, *row in worlds:
                try:
                    session = self._sessions[key] = self._restore_session(key, row, now)
                    if not session.fortress_demo:
                        self._realm.attach(key, session, saved=session.shared_meta)
                except IncompatibleSave:
                    LOG.warning("Несовместимое сохранение пропущено планировщиком")
            self._realm.bind()
            self._expire_limbo()
        except BaseException:
            if self._postgres:
                self._postgres.close()
            raise

    def close(self):
        with self._lock:
            if self._closed:
                return
            self._closed = True
            try:
                self._checkpoint()
            finally:
                if self._postgres:
                    self._postgres.close()

    def _checkpoint(self):
        dirty = [(key, session) for key, session in self._sessions.items() if session and session.dirty]
        if dirty:
            self._save_many(dirty)

    @contextmanager
    def _db(self):
        if self._postgres:
            with self._postgres.transaction() as db:
                yield db
        else:
            with closing(sqlite3.connect(self.path, timeout=2)) as db, db:
                yield db

    @contextmanager
    def account_db(self):
        with self._lock, self._db() as db:
            yield db

    def check_database(self):
        with self._lock, self._db() as db:
            db.execute("SELECT 1").fetchone()

    def list_heroes(self):
        with self._lock, self._db() as db:
            rows = db.execute("SELECT owner,name,gender FROM worlds ORDER BY name,owner").fetchall()
            result = []
            for key, name, gender in rows:
                session = self._sessions.get(key)
                demo = session.fortress_demo if session else False
                if session is None:
                    row = db.execute("SELECT data FROM worlds WHERE owner=?", (key,)).fetchone()
                    if row is None:
                        continue
                    try:
                        demo = json.loads(row[0]).get("fortress_demo") is True
                    except (ValueError, TypeError, AttributeError):
                        pass
                result.append({"id": key, "name": name, "gender": gender, "demo": demo})
            return result

    def admin_overview(self):
        from .admin_overview import overview

        with self._lock:
            return overview(self.list_heroes(), self._sessions, self._realm, self.clock(), self.wall_clock())

    def admin_audit(self, before):
        with self._lock, self._db() as db:
            return audit_entries(db, before)

    def admin_gold(self, days):
        with self._lock, self._db() as db:
            return gold_report(db, self.wall_clock(), days)

    def trial_balance(self, proposed, seconds, hero_id, expected_revision):
        from .admin_trial import compare_balances

        if not self._trial_slot.acquire(blocking=False):
            raise SessionBusy("Другой пробный прогон ещё выполняется")
        try:
            with self._lock:
                current = self.balance
                if current.revision != expected_revision:
                    return None
                captured_at = self.wall_clock()
                state, name = None, None
                if hero_id is not None:
                    session = self._sessions.get(hero_id)
                    if session is None:
                        raise SessionNotFound(hero_id)
                    campaign = session.campaign
                    realm = self._realm
                    if (getattr(campaign, "shared_world", None) is not realm
                            or campaign.shared_actor_id not in realm.players):
                        raise ValueError("Для прогона выберите активного героя общего мира")
                    if campaign.possession.active or campaign.arena_duel or realm.expedition_snapshot(campaign):
                        raise ValueError("Герой занят во вселении, на арене или в совместной вылазке")
                    data = dump_campaign(campaign)
                    data["shared_roster_seed"] = realm.roster_seed
                    state = (hero_id, realm.phase.tick, realm.roster_seed, json.dumps(data, allow_nan=False))
                    name = session.name
            return {**compare_balances(state, current, proposed, seconds, captured_at),
                    "hero": name, "captured_at": captured_at}
        finally:
            self._trial_slot.release()

    def prepare_fortress_demo(self, key, *, audited=False):
        with self._lock:
            source = self._get(key)
            campaign = source.campaign
            if source.fortress_demo:
                raise ValueError("Герой уже находится в демо-мире")
            if source.god and source.god.limbo_started_at is not None:
                raise ValueError("Герой должен вернуться из лимба перед запуском демо")
            if not self._realm.compatible(campaign) or campaign.world.combat or campaign.possession.active:
                raise ValueError("Завершите бой или вселение перед запуском демо")
            realm = campaign.shared_world
            if realm and (campaign.party or campaign.ambush or realm.expedition_snapshot(campaign)
                          or any(claim.get("actor") == campaign.shared_actor_id
                                 for claim in campaign.surface_claims.values())):
                raise ValueError("Завершите совместную вылазку или найм спутников перед запуском демо")

            # Prepare and write a detached copy first. A failed preparation or write
            # leaves the source campaign and the shared roster intact.
            row = (source.name, source.gender, source.revision, _envelope(source, self._dump))
            demo = self._restore_session(key, row, self.clock())
            demo.shared_meta = None
            demo.fortress_demo = True
            demo.tabs = source.tabs
            demo.campaign.prepare_fortress_demo()
            was_host = realm and realm.is_host(campaign)
            successor = next((item for item in realm.players.values() if item is not source), None) if was_host else None
            with self._db() as db:
                self._write_save(db, key, demo)
                write_gold(db, source.gold_changes)
                if audited:
                    audit(db, self.wall_clock(), "fortress_demo", hero_id=key, name=source.name)
                if successor:
                    successor_key = next(owner for owner, item in self._sessions.items() if item is successor)
                    self._write_save(db, successor_key, successor, shared_roster=True)
            if realm:
                realm.players.pop(campaign.shared_actor_id)
                if was_host:
                    realm.host = successor.campaign if successor else None
                    realm.bind()
            if successor:
                self._mark_saved(successor)
            self._mark_saved(demo)
            self._sessions[key] = demo

    def delete_hero(self, key, *, audited=False):
        with self._lock:
            saved = []
            with self._db() as db:
                row = db.execute("DELETE FROM worlds WHERE owner=? RETURNING name", (key,)).fetchone()
                if row is None:
                    raise SessionNotFound("Гостевой мир не найден")
                if session := self._sessions.get(key):
                    write_gold(db, session.gold_changes)
                if audited:
                    audit(db, self.wall_clock(), "hero_deleted", hero_id=key, name=row[0])
                remaining_host = self._realm.detach(key)
                if remaining_host:
                    for owner, session in self._sessions.items():
                        if owner != key and session is not None and session.dirty:
                            self._write_save(db, owner, session)
                            saved.append(session)
            self._sessions.pop(key, None)
            for session in saved:
                self._mark_saved(session)

    def update_balance(self, balance, *, expected_revision=None, restored_from=None):
        with self._lock:
            if expected_revision is not None and self.balance.revision != expected_revision:
                return False
            if balance == self.balance:
                return True
            with self._db() as db:
                db.execute("INSERT INTO game_balance VALUES (1, ?) ON CONFLICT (id) DO UPDATE SET data=excluded.data",
                           (json.dumps(asdict(balance)),))
                action = "balance_restored" if restored_from is not None else "balance_updated"
                audit(db, self.wall_clock(), action, previous=asdict(self.balance), current=asdict(balance),
                      restored_from=restored_from)
                record_prices(db, self.wall_clock(), balance)
            self.balance = balance
            for session in self._sessions.values():
                if session is not None:
                    session.campaign.world.balance = balance
            return True

    def restore_balance(self, entry_id, expected_revision):
        with self._lock:
            with self._db() as db:
                row = db.execute("SELECT data FROM admin_audit WHERE id=? AND action IN (?, ?)",
                                 (entry_id, "balance_updated", "balance_restored")).fetchone()
            if row is None:
                raise KeyError(entry_id)
            balance = Balance(**json.loads(row[0])["previous"])
            return balance if self.update_balance(balance, expected_revision=expected_revision,
                                                   restored_from=entry_id) else None

    def create(self, name, gender, seed=None, *, owner=None, appearance=None, owner_token=None,
               god_id=None, god_name=None, account_created_at=None, backstory=""):
        with self._lock:
            self._expire_limbo()
            if owner := owner_token or owner:
                try:
                    self._get(_owner_key(owner))
                except SessionNotFound:
                    pass
                else:
                    return owner
            name = validate_name(name)
            if gender not in ("male", "female"):
                raise ValueError("Выберите мужской или женский пол героя")
            token = owner_token or secrets.token_urlsafe(32)
            key = _owner_key(token)
            campaign = self._create(secrets.randbits(63) if seed is None else seed)
            campaign.hero_gender = gender
            if self._realm.compatible(campaign):
                campaign.god_id, campaign.god_name = god_id, god_name
                for stock in campaign.adventurer_stock.values():
                    stock["gold"] = self.balance.starting_gold
                if backstory:
                    campaign.set_backstory(backstory)
            if appearance is not None:
                campaign.appearance = appearance.copy()
            campaign.world.balance = self.balance
            campaign.world.hero.gold += self.balance.starting_gold - DEFAULT_BALANCE.starting_gold
            campaign.world.event_clock = self.wall_clock
            if hasattr(campaign, "learning"):
                campaign.learning.submit = self._submit_teacher
                campaign.learning.world_id = key
            if self._submit_sign_analysis and hasattr(campaign, "submit_sign_analysis"):
                campaign.submit_sign_analysis = partial(self._submit_sign_analysis, key)
            if self._submit_impulse and hasattr(campaign, "possession"):
                campaign.possession.submit_impulse = partial(self._submit_impulse, key)
            now = self.clock()
            next_tick = now + TICK_SECONDS
            if self._realm.players and self._realm.compatible(campaign):
                self._sync_shared(now)
                next_tick = min(item.next_tick for item in self._realm.players.values())
            wall_now = self.wall_clock()
            session = Session(name, gender, campaign, next_tick, now + SAVE_INTERVAL,
                              last_activity_at=wall_now, last_seen_at=wall_now)
            if god_id and god_name:
                session.god = GodPresence(god_id, god_name, account_created_at, wall_now)
            self._realm.attach(key, session)
            self._realm.bind()
            if session.god:
                campaign.brief_world()
            with self._db() as db:
                db.execute("INSERT INTO worlds VALUES (?, ?, ?, ?, ?)",
                           (key, name, gender, session.revision, _envelope(session, self._dump)))
                if getattr(campaign, "shared_world", None) is self._realm and campaign.world.hero.gold:
                    write_gold(db, {(utc_day(wall_now).isoformat(), "starting", True): campaign.world.hero.gold})
                inactive_hosts = [(other_key, other) for other_key, other in self._sessions.items()
                                  if other and other.dirty and other.god and other.god.limbo_started_at is not None]
                for other_key, other in inactive_hosts:
                    self._write_save(db, other_key, other)
            for _, other in inactive_hosts:
                self._mark_saved(other)
            self._sessions[key] = session
            return token

    def has_hero(self, owner):
        with self._lock:
            try:
                self._get(_owner_key(owner))
            except SessionNotFound:
                return False
            return True

    def enter(self, owner):
        with self._lock:
            key = _owner_key(owner)
            session = self._get(key)
            self._expire_limbo()
            if session.god:
                returning = session.god.limbo_started_at is not None
                session.god = session.god.enter(self.wall_clock())
                session.dirty = True
                if returning:
                    session.next_tick = self.clock() + TICK_SECONDS
                if returning and not session.fortress_demo:
                    session.next_tick = min((other.next_tick for other in self._realm.players.values()),
                                            default=self.clock() + TICK_SECONDS)
                    self._realm.attach(key, session)
                    self._realm.bind()
                    session.campaign.world.record("limbo_returned", "hero", location=session.campaign.location)
                    session.campaign.brief_world()
                self._save(key, session)
            return self.read(owner)

    def _expire_limbo(self):
        wall = self.wall_clock()
        changed = False
        for key, session in self._sessions.items():
            if not session or not session.god:
                continue
            presence = session.god.expire(wall)
            if presence.limbo_started_at is None:
                continue
            campaign = session.campaign
            actor = getattr(campaign, "shared_actor_id", None)
            resident = actor in self._realm.players
            if presence is not session.god:
                if match := campaign.arena_duel:
                    for participant in match.players:
                        if peer := self._realm.players.get(participant):
                            peer.campaign._cancel_arena(match.id)
                            peer.dirty = True
                campaign._interrupt_for_arena(reason="unavailable")
                campaign.location = "guild_gate"
                campaign.world.location = "town"
                campaign.world.record("limbo_entered", "hero")
                session.god = presence
                session.tabs.clear()
                session.dirty = True
                changed = True
            if resident:
                self._realm.detach(key, sleeping=True)
                changed = True
        if changed:
            self._checkpoint()

    def _get(self, key):
        session = self._sessions.get(key)
        if session is None:
            with self._db() as db:
                row = db.execute("SELECT name,gender,revision,data FROM worlds WHERE owner=?", (key,)).fetchone()
            if row is None:
                raise SessionNotFound("Гостевой мир не найден")
            session = self._sessions[key] = self._restore_session(key, row, self.clock())
            if not session.fortress_demo:
                if self._realm.players and self._realm.compatible(session.campaign):
                    session.next_tick = min(other.next_tick for other in self._realm.players.values())
                self._realm.attach(key, session, saved=session.shared_meta)
                self._realm.bind()
        return session

    def _restore_session(self, key, row, now):
        name, gender, revision, data = row
        try:
            envelope = json.loads(data)
            versions = (envelope["schema"], envelope["rules"], envelope["catalog"])
            if versions != (SCHEMA_VERSION, RULES_VERSION, CATALOG_VERSION):
                raise IncompatibleSave("Версия мира требует миграции сохранения")
            state = envelope["state"]
            campaign = self._restore(state)
            campaign.hero_gender = gender
            campaign.world.balance = self.balance
            if self._realm.compatible(campaign):
                initialized = state.get("adventurer_stock", {}).keys() | state.get("solo_worlds", {}).keys()
                for member in campaign.adventurer_stock.keys() - initialized:
                    campaign.adventurer_stock[member]["gold"] = self.balance.starting_gold
            campaign.world.event_clock = self.wall_clock
            if hasattr(campaign, "learning"):
                campaign.learning.submit = self._submit_teacher
                campaign.learning.world_id = key
            if self._submit_sign_analysis and hasattr(campaign, "submit_sign_analysis"):
                campaign.submit_sign_analysis = partial(self._submit_sign_analysis, key)
            if self._submit_impulse and hasattr(campaign, "possession"):
                campaign.possession.submit_impulse = partial(self._submit_impulse, key)
            campaign.world.set_paused(False, now)
        except (KeyError, ValueError, TypeError, IndexError, OverflowError) as error:
            if isinstance(error, IncompatibleSave):
                raise
            raise IncompatibleSave("Сохранение несовместимо или повреждено") from None
        restart_receipts = envelope["state"].get("possession_memory", {}).get("receipts", ())
        recovered_impulse = any(receipt.get("result") == "pending" for _, _, _, receipt in restart_receipts)
        return Session(name, gender, campaign, now + TICK_SECONDS, now + SAVE_INTERVAL, revision, dirty=recovered_impulse,
                       last_activity_at=envelope.get("last_activity_at"), shared_meta=envelope.get("shared"),
                       last_seen_at=envelope.get("last_seen_at", envelope.get("last_activity_at")),
                       fortress_demo=envelope.get("fortress_demo") is True, absence=AbsenceArchive(envelope.get("absence")),
                       god=GodPresence(**envelope["god"]) if envelope.get("god") else None)

    def _write_save(self, db, key, session, *, shared_roster=None):
        cursor = db.execute("UPDATE worlds SET revision=revision+1,data=? WHERE owner=? AND revision=?",
                            (_envelope(session, self._dump, shared_roster=shared_roster), key, session.revision))
        if cursor.rowcount != 1:
            raise SessionBusy("Мир уже обновился в другом процессе")
        write_gold(db, session.gold_changes)

    def _mark_saved(self, session):
        session.revision += 1
        session.dirty = False
        session.gold_changes.clear()
        session.save_at = self.clock() + SAVE_INTERVAL

    def _save_many(self, items):
        with self._db() as db:
            for key, session in items:
                self._write_save(db, key, session)
        for _, session in items:
            self._mark_saved(session)

    def _save(self, key, session):
        realm = getattr(session.campaign, "shared_world", None)
        if realm is None:
            self._save_many([(key, session)])
            return
        items = [(other_key, other) for other_key, other in self._sessions.items()
                 if other is not None and (other is session or other.dirty)
                 and getattr(other.campaign, "shared_world", None) is realm]
        self._save_many(items)

    def _sync(self, key, session, now, *, before_command=False):
        self._expire_limbo()
        if session.god and session.god.limbo_started_at is not None:
            raise SessionNotFound("Enter the game to wake your hero")
        if getattr(session.campaign, "shared_world", None):
            self._sync_shared(now, before_command=before_command)
        else:
            self._advance_sessions(((key, session),), now, before_command=before_command)

    def _sync_shared(self, now, *, before_command=False):
        items = tuple((key, session) for key, session in self._sessions.items()
                      if session is not None and getattr(session.campaign, "shared_world", None)
                      and not (session.god and session.god.limbo_started_at is not None))
        self._advance_sessions(items, now, realm=self._realm, before_command=before_command)

    def _advance_sessions(self, items, now, *, realm=None, before_command=False):
        if not items:
            return
        upper_tick = math.nextafter(now, -math.inf) if before_command else now
        control = {id(session): self._prepare_sync(session, now) for _, session in items}
        sessions = [session for _, session in items]
        remaining = None if before_command else MAX_SYNC_TICKS
        while remaining is None or remaining > 0:
            tick = min(session.next_tick for session in sessions)
            if tick > upper_tick:
                break
            if realm:
                realm.phase.tick += 1
            for session in (realm.ordered() if realm else sessions):
                if session.next_tick == tick:
                    self._advance_session(session, control[id(session)])
            if realm:
                realm.interact()
            if remaining is not None:
                remaining -= 1
        due = []
        for key, session in items:
            changed = self._finish_sync(session, control[id(session)], now)
            if changed or (session.dirty and now >= session.save_at):
                due.append((key, session))
        if due:
            if realm:
                # One checkpoint for every dirty participant in a shared interaction.
                due = [(key, session) for key, session in items if session.dirty or (key, session) in due]
                due.extend((key, session) for key, session in self._sessions.items()
                           if session and session.dirty and session.god and session.god.limbo_started_at is not None)
            self._save_many(due)

    @staticmethod
    def _prepare_sync(session, now):
        campaign = session.campaign
        possession = getattr(campaign, "possession", None)
        controlled = possession.active if possession else None
        controlled_tab = session.tabs.get(controlled.tab_id) if controlled else None
        if hasattr(campaign, "playing_dialogues"):
            campaign.playing_dialogues = frozenset(
                tab.dialogue_seq for tab in session.tabs.values()
                if tab.expires > now and tab.dialogue_seq is not None
            )
        return (possession, controlled, controlled_tab.expires if controlled_tab else 0.,
                controlled.pending if controlled else None,
                max((tab.expires for tab in session.tabs.values()), default=0.))

    @staticmethod
    def _advance_session(session, control):
        possession, controlled, possession_until, _, observed_until = control
        if controlled and session.next_tick >= possession_until:
            possession.stop("connection")
        observe_player = getattr(session.campaign, "observe_player", None)
        if observe_player is not None and session.next_tick < observed_until:
            observe_player()
        session.campaign.advance(session.next_tick)
        session.next_tick += TICK_SECONDS
        session.dirty = True

    def _finish_sync(self, session, control, now):
        possession, controlled, possession_until, pending_impulse, observed_until = control
        if controlled and now >= possession_until and session.next_tick >= possession_until:
            possession.stop("connection")
        neglect_player = getattr(session.campaign, "neglect_player", None)
        if neglect_player is not None:
            wall_now = self.wall_clock()
            if session.last_activity_at is None:
                session.last_activity_at = wall_now
                session.dirty = True
            elif now >= observed_until:
                days = int((wall_now - session.last_activity_at) // TRUST_DECAY_SECONDS)
                if days > 0:
                    session.last_activity_at += days * TRUST_DECAY_SECONDS
                    session.dirty = True
                    neglect_player(days)
        return controlled and (not possession.active or controlled.pending != pending_impulse)

    def _snapshot(self, session, tab_id=None):
        campaign = session.campaign
        events = campaign.world.events
        possession = getattr(campaign, "possession", None)
        realm = getattr(campaign, "shared_world", None)
        snapshot = campaign.snapshot()
        if realm:
            visible = realm.public_presence(campaign)
            snapshot["shared_actors"] = visible
            realm.place_visitors(campaign, snapshot)
            snapshot["phase_tick"] = realm.phase.tick
            snapshot["shared_expedition"] = realm.expedition_snapshot(campaign)
            snapshot["audible_speakers"].extend(actor["id"] for actor in visible if realm.can_meet(campaign, actor["id"]))
        if session.god:
            snapshot["god"] = session.god.public(self.wall_clock())
        return {**snapshot, "name": session.name, "gender": session.gender,
                "possession": possession.snapshot(tab_id) if possession else None,
                "paused": campaign.world.paused, "schema_version": SCHEMA_VERSION,
                "client_version": CLIENT_VERSION, "revision": session.revision,
                "event_seq": events[-1].seq if events else 0,
                "events": [journal_event(events, index) for index in range(max(0, len(events) - 30), len(events))],
                "party_interactions": recent_party_interactions(events),
                "feed": recent_feed(events)}

    def read(self, owner):
        with self._lock:
            key = _owner_key(owner)
            session = self._get(key)
            self._sync(key, session, self.clock())
            snapshot = self._snapshot(session)
            if digest := session.digest(self.wall_clock()):
                snapshot["digest"] = digest
            return snapshot

    def invite_expedition(self, owner, partner_id):
        with self._lock:
            key = _owner_key(owner)
            session = self._get(key)
            self._sync(key, session, self.clock(), before_command=True)
            partner = self._realm.players.get(partner_id)
            if not partner or not self._realm.invite(session.campaign, partner.campaign):
                raise ValueError("Для похода оба героя должны находиться рядом и согласиться")
            self._save(key, session)
            return self._snapshot(session)

    def honor_participant(self, owner, actor, *, previous):
        from .campaign import ADVENTURERS
        from .seasons import honor_participant

        with self._lock:
            session = self._get(_owner_key(owner))
            return honor_participant(session.campaign, ADVENTURERS, actor, previous=previous)

    def journal_page(self, owner, before=None, *, party=None):
        with self._lock:
            session = self._get(_owner_key(owner))
            events = session.campaign.world.events
            offset = session.campaign.world.event_offset
            if party is not None:
                index = party - offset - 1
                rows = party_episode(events, index) if 0 <= index < len(events) else []
                return {"name": session.name, "events": rows, "before": None}
            # Индекс события с seq == N равен N - offset - 1; before, указывающий
            # на уже обрезанное событие, даёт пустую страницу без исключений.
            end = len(events) if before is None else max(0, min(len(events), before - offset - 1))
            start = max(0, end - 60)
            return {"name": session.name, "events": [journal_event(events, index)
                                                     for index in range(end - 1, start - 1, -1)],
                    "before": events[start].seq if start else None}

    def _postcard_event(self, session, seq):
        world = session.campaign.world
        index = seq - world.event_offset - 1
        if 0 <= index < len(world.events):
            event = world.events[index]
            if (event.seq == seq and event.kind == "possession_impulse"
                    and isinstance(event.details.get("postcard"), dict)):
                return event
        return None

    def save_postcard(self, owner, seq, image):
        with self._lock:
            key = _owner_key(owner)
            session = self._get(key)
            event = self._postcard_event(session, seq)
            if event is None:
                return False
            if "_postcard_image" not in event.details:
                event.details["_postcard_image"] = image
                self._save(key, session)
            return True

    def read_postcard(self, owner, seq):
        with self._lock:
            session = self._get(_owner_key(owner))
            event = self._postcard_event(session, seq)
            return event.details.get("_postcard_image") if event else None

    def save_generated_line(self, world_id, seq, npc, speaker, line):
        with self._lock:
            if self._closed:
                return
            try:
                session = self._get(world_id)
            except SessionNotFound:
                return
            world = session.campaign.world
            index = seq - world.event_offset - 1
            if not 0 <= index < len(world.events):
                return
            event = world.events[index]
            if event.seq != seq:
                return
            if npc:
                if saved_generated_speech(event) or not valid_generated_line(line, npc, event.kind):
                    return
                campaign = session.campaign
                host = campaign._surface_host
                if thread := host.conversations.get(event.details.get("_thread")):
                    if not thread.refine(event.details.get("_thread_turn", seq), line):
                        return
                    if campaign.shared_world and host is not campaign:
                        campaign.shared_world.players[host.shared_actor_id].dirty = True
                event.details["_generated_speech"] = {"npc": npc, "speaker": speaker, "line": line,
                                                       "source": "deepseek"}
            else:
                if "_selected_narration" in event.details:
                    return
                event.details["_selected_narration"] = line
            self._save(world_id, session)

    def heartbeat(self, owner, tab_id, seq, visible_ready, *, client_version=CLIENT_VERSION,
                  dialogue_seq=None, dialogue_finished_seq=None):
        if type(client_version) is not int or client_version != CLIENT_VERSION:
            raise IncompatibleClient("Обновите клиент игры")
        if (not isinstance(tab_id, str) or not 1 <= len(tab_id) <= 64 or not tab_id.isascii()
                or type(seq) is not int or seq < 0 or type(visible_ready) is not bool
                or any(value is not None and (type(value) is not int or value < 1)
                       for value in (dialogue_seq, dialogue_finished_seq))):
            raise ValueError("Некорректный сигнал вкладки")
        with self._lock:
            key = _owner_key(owner)
            session = self._get(key)
            now = self.clock()
            self._sync(key, session, now)
            previous = session.tabs.get(tab_id)
            if previous is not None and seq <= previous.seq:
                return self._snapshot(session, tab_id)
            digest = None
            if visible_ready:
                wall_now = self.wall_clock()
                digest = session.digest(wall_now)
                session.mark_seen(wall_now)
                session.dirty = True
                if not any(tab.expires > now for tab in session.tabs.values()):
                    self._save(key, session)
            snapshot = self._snapshot(session, tab_id)
            if digest:
                snapshot["digest"] = digest
            conversation = snapshot.get("conversation")
            active_seq = conversation["seq"] if visible_ready and conversation else None
            if dialogue_seq != active_seq:
                dialogue_seq = None
            if active_seq is not None and active_seq == dialogue_finished_seq:
                session.campaign.finished_dialogue = active_seq
            # Протухшие аренды больше ни на что не влияют и убираются здесь же;
            # вкладки без видимости (expires == 0.0) хранят seq и чистятся лимитом.
            session.tabs = {tid: tab for tid, tab in session.tabs.items()
                            if tab.expires > now or tab.expires == 0.0 or tid == tab_id}
            if tab_id not in session.tabs and len(session.tabs) >= MAX_TABS:
                # Вытесняем самую старую по аренде: легитимный клиент с новой
                # вкладкой не должен ломаться из-за накопленных забытых.
                stalest = min(session.tabs, key=lambda tid: session.tabs[tid].expires)
                del session.tabs[stalest]
            session.tabs[tab_id] = Tab(seq, now + LEASE_SECONDS if visible_ready else 0.0, dialogue_seq)
            possession = getattr(session.campaign, "possession", None)
            controlled = possession.active if possession else None
            if controlled and (controlled.tab_id not in session.tabs or controlled.tab_id == tab_id and not visible_ready):
                possession.stop("connection")
                self._save(key, session)
                updated = self._snapshot(session, tab_id)
                if digest:
                    updated["digest"] = digest
                return updated
            if (not visible_ready and previous is not None and previous.expires > now
                    and not any(tab.expires > now for tab in session.tabs.values()) and session.dirty):
                self._save(key, session)
            return snapshot

    def intervene(self, owner, kind, request_id):
        if (kind not in ("positive", "negative") or not isinstance(request_id, str)
                or not 1 <= len(request_id) <= 64 or not request_id.isascii()):
            raise ValueError("Некорректное вмешательство")
        with self._lock:
            key = _owner_key(owner)
            session = self._get(key)
            now = self.clock()
            self._sync(key, session, now, before_command=True)
            campaign = session.campaign
            event_count = len(campaign.world.events)
            effect = campaign.intervene(kind, request_id, now)
            if len(campaign.world.events) != event_count:
                session.mark_seen(self.wall_clock())
                self._save(key, session)
            receipt = asdict(effect) if effect else None
            if receipt:
                for key in ("_sign_activity", "conclusion", "reaction_tick", "speech"):
                    receipt["details"].pop(key, None)
            return {**self._snapshot(session), "intervention": receipt}

    def call_arena(self, owner, request_id):
        if not isinstance(request_id, str) or not 1 <= len(request_id) <= 64 or not request_id.isascii():
            raise ValueError("Некорректный вызов арены")
        with self._lock:
            key = _owner_key(owner)
            session = self._get(key)
            self._sync(key, session, self.clock(), before_command=True)
            campaign = session.campaign
            repeated = request_id in campaign.arena_receipts
            effect = campaign.call_arena(request_id, session.name)
            if effect and not repeated:
                session.mark_seen(self.wall_clock())
                self._save(key, session)
            return {**self._snapshot(session), "arena_call": asdict(effect) if effect else None}

    def control_possession(self, owner, tab_id, control_id, action, impulse=None, request_id=None):
        if (any(not isinstance(value, str) or not 1 <= len(value) <= 64 or not value.isascii()
                for value in (tab_id, control_id))
                or action not in ("start", "stop", "impulse")
                or (impulse not in IMPULSES if action == "impulse" else impulse is not None)
                or (request_id is not None and (action != "impulse" or not isinstance(request_id, str)
                                                or not 1 <= len(request_id) <= 64 or not request_id.isascii()))):
            raise ValueError("Некорректная команда вселения")
        with self._lock:
            key = _owner_key(owner)
            session = self._get(key)
            now = self.clock()
            self._sync(key, session, now, before_command=True)
            possession = session.campaign.possession
            receipt_key = (tab_id, control_id, request_id)
            receipt = possession.receipts.get(receipt_key)
            if receipt is not None:
                if receipt["impulse"] != impulse:
                    raise ValueError("Этот идентификатор уже использован для другого импульса")
                return {**self._snapshot(session, tab_id), "possession_receipt": receipt.copy()}
            if action == "start":
                tab = session.tabs.get(tab_id)
                if tab is None or tab.expires <= now:
                    raise ValueError("Вселиться можно из активной вкладки")
                possession.start(control_id, tab_id)
            else:
                current = possession.active
                if not current or (current.control_id, current.tab_id) != (control_id, tab_id):
                    raise ValueError("Вселение завершилось или открыто в другой вкладке")
                if action == "stop":
                    possession.stop("voluntary")
                else:
                    possession.suggest(impulse, request_id)
            self._save(key, session)
            snapshot = self._snapshot(session, tab_id)
            if request_id is not None:
                snapshot["possession_receipt"] = possession.receipts[receipt_key].copy()
            return snapshot

    def step_all(self):
        with self._lock:
            if self._closed:
                return
            now = self.clock()
            try:
                self._expire_limbo()
                self._sync_shared(now)
            except Exception:
                LOG.exception("Не удалось продвинуть общий мир")
            for key in tuple(self._sessions):
                try:
                    session = self._get(key)
                    if session.god and session.god.limbo_started_at is not None:
                        continue
                    if getattr(session.campaign, "shared_world", None) is None:
                        self._sync(key, session, now)
                except (IncompatibleSave, SessionNotFound):
                    self._sessions.pop(key, None)
                    LOG.warning("Недоступное сохранение пропущено планировщиком")
                except Exception:
                    self._sessions[key] = None
                    LOG.exception("Не удалось продвинуть мир")

    def learning_metrics(self):
        with self._lock:
            results = []
            for session in self._sessions.values():
                if session is None or not hasattr(session.campaign, "learning"):
                    continue
                campaign = session.campaign
                metrics = campaign.learning.metrics()
                metrics["signs"] = campaign.sign_metrics()
                if campaign.shared_world and not self._realm.is_host(campaign):
                    hero = metrics["characters"].get("hero")
                    metrics["characters"] = {"hero": hero} if hero else {}
                    calls = hero.get("jev_calls", 0) if hero else 0
                    seconds = metrics["active_seconds"]
                    metrics["jev_calls"] = calls
                    metrics["jev_calls_per_active_hour"] = round(calls * 3600 / seconds, 3) if seconds else 0.
                results.append(metrics)
            return results

    def backup(self, destination):
        """Создаёт совместимую с SQLite копию сохранений."""
        with self._lock:
            self._checkpoint()
            self._backup(destination)

    def _backup(self, destination):
        with self._db() as source, closing(sqlite3.connect(destination)) as target:
            if self._postgres:
                rows = source.execute("SELECT owner,name,gender,revision,data FROM worlds")
                with target:
                    target.execute(_WORLD_TABLE)
                    target.executemany("INSERT INTO worlds VALUES (?, ?, ?, ?, ?)", rows)
                    target.execute(_BALANCE_TABLE)
                    target.executemany("INSERT INTO game_balance VALUES (?, ?)",
                                       source.execute("SELECT id,data FROM game_balance"))
                    target.execute(AUDIT_TABLE)
                    target.executemany("INSERT INTO admin_audit VALUES (?, ?, ?, ?)",
                                       source.execute("SELECT id,occurred_at,action,data FROM admin_audit"))
                    target.execute(GOLD_TABLE)
                    target.executemany("INSERT INTO admin_gold_flow VALUES (?, ?, ?, ?)",
                                       source.execute("SELECT day,source,incoming,outgoing FROM admin_gold_flow"))
                    target.execute(PRICES_TABLE)
                    target.executemany("INSERT INTO admin_price_samples VALUES (?, ?, ?)",
                                       source.execute("SELECT id,occurred_at,data FROM admin_price_samples"))
            else:
                source.backup(target)

    def wipe(self, backup_path):
        """Удаляет миры после проверки и публикации новой резервной копии."""
        backup_path = Path(backup_path)
        with self._lock:
            if self._closed:
                raise RuntimeError("Хранилище закрыто")
            if backup_path.exists() or backup_path.is_symlink():
                raise FileExistsError(f"Путь резервной копии уже занят: {backup_path}")
            self._checkpoint()
            with self._db() as db, TemporaryDirectory(prefix=".wipe-", dir=backup_path.parent) as directory:
                if self._postgres:
                    db.execute("LOCK TABLE worlds, game_balance IN SHARE ROW EXCLUSIVE MODE")
                else:
                    db.execute("BEGIN IMMEDIATE")
                expected, = db.execute("SELECT COUNT(*) FROM worlds").fetchone()
                balance = db.execute("SELECT data FROM game_balance WHERE id=1").fetchone()
                staged = Path(directory) / "worlds.sqlite"
                self.backup(staged)
                self._verify_wipe_backup(staged, expected, balance)
                staged.chmod(0o600)
                with staged.open("rb") as file:
                    os.fsync(file.fileno())
                # Publish the verified file without replacing an existing backup.
                os.link(staged, backup_path)
                directory_fd = os.open(backup_path.parent, os.O_RDONLY)
                try:
                    os.fsync(directory_fd)
                finally:
                    os.close(directory_fd)
                deleted = db.execute("DELETE FROM worlds").rowcount
                remaining, = db.execute("SELECT COUNT(*) FROM worlds").fetchone()
                if deleted != expected or remaining:
                    raise RuntimeError("Удаление сохранило неожиданное число миров")
            self._sessions.clear()
            self._realm = SharedWorld(arena_pair_heroes=self._realm.arena_pair_heroes)
            return deleted

    @staticmethod
    def _verify_wipe_backup(path, expected, balance):
        with closing(sqlite3.connect(path)) as backup:
            if backup.execute("PRAGMA journal_mode=DELETE").fetchone() != ("delete",):
                raise ValueError("Резервная копия зависит от журнала WAL")
            if backup.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
                raise ValueError("Резервная копия не прошла проверку целостности")
            copied, = backup.execute("SELECT COUNT(*) FROM worlds").fetchone()
            if copied != expected:
                raise ValueError(f"В резервной копии {copied} миров, ожидалось {expected}")
            if backup.execute("SELECT data FROM game_balance WHERE id=1").fetchone() != balance:
                raise ValueError("Настройки баланса в резервной копии отличаются от исходных")

    def import_sqlite(self, path):
        """Import one SQLite snapshot without overwriting an existing world or setting."""
        uri = Path(path).resolve().as_uri() + "?mode=ro"
        with self._lock, closing(sqlite3.connect(uri, uri=True)) as source:
            added = self._import_sqlite(source)
            self._sessions.update(dict.fromkeys(added))
        return len(added)

    def _import_sqlite(self, source):
        with self._db() as target:
            source.execute("BEGIN")
            worlds = source.execute("SELECT owner,name,gender,revision,data FROM worlds")
            imported = []
            for row in worlds:
                cursor = target.execute("INSERT INTO worlds VALUES (?, ?, ?, ?, ?) ON CONFLICT (owner) DO NOTHING", row)
                if cursor.rowcount:
                    imported.append(row[0])
                elif target.execute("SELECT owner,name,gender,revision,data FROM worlds WHERE owner=?",
                                    (row[0],)).fetchone() != row:
                    raise ValueError("Сохранение уже существует в целевой базе с другим состоянием")
            has_balance = source.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='game_balance'").fetchone()
            row = source.execute("SELECT data FROM game_balance WHERE id=1").fetchone() if has_balance else None
            if row:
                balance = Balance(**json.loads(row[0]))
                target.execute("INSERT INTO game_balance VALUES (1, ?) ON CONFLICT (id) DO NOTHING", row)
                current, = target.execute("SELECT data FROM game_balance WHERE id=1").fetchone()
                if Balance(**json.loads(current)) != balance:
                    raise ValueError("В целевой базе уже сохранены другие настройки")
        return imported
