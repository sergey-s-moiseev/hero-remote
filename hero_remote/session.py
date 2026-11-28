"""Гостевые миры, аренда видимых вкладок и сохранение."""

import hashlib
import json
import math
import secrets
import sqlite3
import time
import unicodedata
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path
from threading import RLock

from .balance import Balance, DEFAULT_BALANCE
from .store import CATALOG_VERSION, RULES_VERSION, SCHEMA_VERSION, dump_campaign, load_campaign
from .world import TICK_SECONDS


CLIENT_VERSION = 34
LEASE_SECONDS = 5.0
MAX_ACTIVE_WORLDS = 5
TRUST_DECAY_SECONDS = 24 * 60 * 60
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
    revision: int = 0
    tabs: dict[str, Tab] = field(default_factory=dict)
    grace_until: float = 0.0
    next_tick: float | None = None
    last_activity_at: float | None = None

    def active_until(self):
        return max((self.grace_until, *(tab.expires for tab in self.tabs.values())))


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


def _envelope(session, dump):
    return json.dumps({"schema": SCHEMA_VERSION, "rules": RULES_VERSION, "catalog": CATALOG_VERSION,
                       "state": dump(session.campaign), "last_activity_at": session.last_activity_at},
                      ensure_ascii=False, allow_nan=False)


class SessionStore:
    """Одна симуляция на владельца внутри одного серверного процесса."""

    def __init__(self, path=None, *, postgres_dsn=None, clock=time.monotonic, wall_clock=time.time,
                 create=_default_campaign, restore=load_campaign, dump=dump_campaign,
                 combat_provider=None, behavior_provider=None):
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
        self._combat_provider = combat_provider
        self._behavior_provider = behavior_provider
        self._create = create
        self._restore = restore
        self._dump = dump
        self._lock = RLock()
        self._sessions: dict[str, Session] = {}
        try:
            with self._db() as db:
                if not self._postgres:
                    db.execute("PRAGMA journal_mode=WAL")
                db.execute(_WORLD_TABLE)
                db.execute(_BALANCE_TABLE)
                row = db.execute("SELECT data FROM game_balance WHERE id=1").fetchone()
                self.balance = Balance(**json.loads(row[0])) if row else DEFAULT_BALANCE
        except BaseException:
            self.close()
            raise

    def close(self):
        with self._lock:
            if self._postgres:
                self._postgres.close()

    @contextmanager
    def _db(self):
        if self._postgres:
            with self._postgres.transaction() as db:
                yield db
        else:
            with closing(sqlite3.connect(self.path, timeout=2)) as db, db:
                yield db

    def check_database(self):
        with self._lock, self._db() as db:
            db.execute("SELECT 1").fetchone()

    def list_heroes(self):
        with self._lock, self._db() as db:
            rows = db.execute("SELECT owner,name,gender FROM worlds ORDER BY name,owner")
            return [{"id": key, "name": name, "gender": gender} for key, name, gender in rows]

    def delete_hero(self, key):
        with self._lock:
            with self._db() as db:
                deleted = db.execute("DELETE FROM worlds WHERE owner=?", (key,)).rowcount
                if not deleted:
                    raise SessionNotFound("Гостевой мир не найден")
            self._sessions.pop(key, None)

    def update_balance(self, balance):
        with self._lock:
            with self._db() as db:
                db.execute("INSERT INTO game_balance VALUES (1, ?) ON CONFLICT (id) DO UPDATE SET data=excluded.data",
                           (json.dumps(asdict(balance)),))
            self.balance = balance
            for session in self._sessions.values():
                session.campaign.world.balance = balance

    def create(self, name, gender, seed=None, *, owner=None, appearance=None):
        with self._lock:
            if owner:
                try:
                    self._get(_owner_key(owner))
                except SessionNotFound:
                    pass
                else:
                    return owner
            name = validate_name(name)
            if gender not in ("male", "female"):
                raise ValueError("Выберите мужской или женский пол героя")
            token = secrets.token_urlsafe(32)
            key = _owner_key(token)
            campaign = self._create(secrets.randbits(63) if seed is None else seed)
            if appearance is not None:
                campaign.appearance = appearance.copy()
            campaign.world.balance = self.balance
            campaign.world.hero.gold += self.balance.starting_gold - DEFAULT_BALANCE.starting_gold
            campaign.world.event_clock = self.wall_clock
            if self._combat_provider:
                campaign.attach_combat_provider(self._combat_provider, key)
            if self._behavior_provider:
                campaign.attach_behavior_provider(self._behavior_provider, key)
            campaign.world.set_paused(True, self.clock())
            session = Session(name, gender, campaign, last_activity_at=self.wall_clock())
            with self._db() as db:
                db.execute("INSERT INTO worlds VALUES (?, ?, ?, ?, ?)",
                           (key, name, gender, session.revision, _envelope(session, self._dump)))
            self._sessions[key] = session
            return token

    def _get(self, key):
        if key not in self._sessions:
            with self._db() as db:
                row = db.execute("SELECT name,gender,revision,data FROM worlds WHERE owner=?", (key,)).fetchone()
            if row is None:
                raise SessionNotFound("Гостевой мир не найден")
            name, gender, revision, data = row
            try:
                envelope = json.loads(data)
                versions = (envelope["schema"], envelope["rules"], envelope["catalog"])
                if versions != (SCHEMA_VERSION, RULES_VERSION, CATALOG_VERSION):
                    raise IncompatibleSave("Версия мира требует миграции сохранения")
                campaign = self._restore(envelope["state"])
                campaign.world.balance = self.balance
                campaign.world.event_clock = self.wall_clock
                if self._combat_provider or getattr(campaign, "model_combat", False):
                    campaign.attach_combat_provider(self._combat_provider, key)
                if self._behavior_provider:
                    campaign.attach_behavior_provider(self._behavior_provider, key)
            except (KeyError, ValueError, TypeError, IndexError, OverflowError) as error:
                if isinstance(error, IncompatibleSave):
                    raise
                raise IncompatibleSave("Сохранение несовместимо или повреждено") from None
            self._sessions[key] = Session(name, gender, campaign, revision,
                                          last_activity_at=envelope.get("last_activity_at"))
        return self._sessions[key]

    def _save(self, key, session):
        try:
            with self._db() as db:
                cursor = db.execute("UPDATE worlds SET revision=revision+1,data=? WHERE owner=? AND revision=?",
                                    (_envelope(session, self._dump), key, session.revision))
                if cursor.rowcount != 1:
                    raise SessionBusy("Мир уже обновился в другом процессе")
        except Exception:
            # Следующий запрос перечитывает последнее зафиксированное состояние.
            del self._sessions[key]
            raise
        session.revision += 1

    def _sync(self, key, session, now, *, before_command=False):
        deadline = session.active_until()
        campaign = session.campaign
        if hasattr(campaign, "playing_dialogues"):
            campaign.playing_dialogues = frozenset(
                tab.dialogue_seq for tab in session.tabs.values()
                if tab.expires > now and tab.dialogue_seq is not None
            )
        # Команда, принятая на границе тика, обрабатывается перед фазами мира.
        upper_tick = math.nextafter(now, -math.inf) if before_command and now < deadline else now
        dirty = False
        observed_until = max((tab.expires for tab in session.tabs.values()), default=0.0)
        observe_player = getattr(campaign, "observe_player", None)
        while session.next_tick is not None and session.next_tick <= min(deadline, upper_tick):
            if observe_player is not None and session.next_tick < observed_until:
                observe_player()
            campaign.advance(session.next_tick)
            session.next_tick += TICK_SECONDS
            dirty = True
        if session.next_tick is not None and now >= deadline:
            session.campaign.world.set_paused(True, now)
            session.next_tick = None
            dirty = True
        neglect_player = getattr(campaign, "neglect_player", None)
        if neglect_player is not None:
            wall_now = self.wall_clock()
            if session.last_activity_at is None:
                session.last_activity_at = wall_now
                dirty = True
            elif now >= observed_until:
                days = int((wall_now - session.last_activity_at) // TRUST_DECAY_SECONDS)
                if days > 0:
                    session.last_activity_at += days * TRUST_DECAY_SECONDS
                    dirty = True
                    neglect_player(days)
        if dirty:
            self._save(key, session)

    def _snapshot(self, session):
        campaign = session.campaign
        events = campaign.world.events
        return {**campaign.snapshot(), "name": session.name, "gender": session.gender,
                "paused": campaign.world.paused, "schema_version": SCHEMA_VERSION,
                "client_version": CLIENT_VERSION, "revision": session.revision,
                "event_seq": events[-1].seq if events else 0,
                "events": [asdict(event) for event in events[-30:]]}

    def read(self, owner):
        with self._lock:
            key = _owner_key(owner)
            session = self._get(key)
            self._sync(key, session, self.clock())
            return self._snapshot(session)

    def journal_page(self, owner, before=None):
        with self._lock:
            events = self._get(_owner_key(owner)).campaign.world.events
            end = len(events) if before is None else min(len(events), before - 1)
            start = max(0, end - 60)
            return {"events": [asdict(event) for event in reversed(events[start:end])],
                    "before": events[start].seq if start else None}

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
                return self._snapshot(session)
            if visible_ready and session.next_tick is None:
                for other_key, other in tuple(self._sessions.items()):
                    if other_key != key:
                        self._sync(other_key, other, now)
                if sum(s.next_tick is not None for s in self._sessions.values()) >= MAX_ACTIVE_WORLDS:
                    raise SessionBusy("Слишком много активных миров")
                session.campaign.world.set_paused(False, now)
                session.next_tick = now + TICK_SECONDS
            if visible_ready:
                session.last_activity_at = self.wall_clock()
                if not any(tab.expires > now for tab in session.tabs.values()):
                    self._save(key, session)
            snapshot = self._snapshot(session)
            conversation = snapshot.get("conversation")
            active_seq = conversation["seq"] if visible_ready and conversation else None
            if dialogue_seq != active_seq:
                dialogue_seq = None
            if active_seq is not None and active_seq == dialogue_finished_seq:
                session.campaign.finished_dialogue = active_seq
            session.tabs[tab_id] = Tab(seq, now + LEASE_SECONDS if visible_ready else 0.0, dialogue_seq)
            if visible_ready:
                session.grace_until = 0.0
            elif (previous is not None and previous.expires > now
                  and not any(tab.expires > now for tab in session.tabs.values())):
                session.grace_until = now + LEASE_SECONDS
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
                session.last_activity_at = self.wall_clock()
                self._save(key, session)
            return {**self._snapshot(session), "intervention": asdict(effect) if effect else None}

    def step_all(self):
        with self._lock:
            now = self.clock()
            for key, session in tuple(self._sessions.items()):
                self._sync(key, session, now)

    def backup(self, destination):
        """Создаёт совместимую с SQLite копию сохранений."""
        with self._lock, self._db() as source, closing(sqlite3.connect(destination)) as target:
            if self._postgres:
                rows = source.execute("SELECT owner,name,gender,revision,data FROM worlds")
                with target:
                    target.execute(_WORLD_TABLE)
                    target.executemany("INSERT INTO worlds VALUES (?, ?, ?, ?, ?)", rows)
                    target.execute(_BALANCE_TABLE)
                    target.executemany("INSERT INTO game_balance VALUES (?, ?)",
                                       source.execute("SELECT id,data FROM game_balance"))
            else:
                source.backup(target)

    def import_sqlite(self, path):
        """Import one SQLite snapshot without overwriting an existing world or setting."""
        uri = Path(path).resolve().as_uri() + "?mode=ro"
        with self._lock, closing(sqlite3.connect(uri, uri=True)) as source, self._db() as target:
            source.execute("BEGIN")
            worlds = source.execute("SELECT owner,name,gender,revision,data FROM worlds")
            imported = 0
            for row in worlds:
                cursor = target.execute("INSERT INTO worlds VALUES (?, ?, ?, ?, ?) ON CONFLICT (owner) DO NOTHING", row)
                if cursor.rowcount:
                    imported += 1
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
