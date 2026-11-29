"""Гостевые миры, серверные тики и учёт наблюдения."""

import hashlib
import json
import math
import secrets
import sqlite3
import time
import unicodedata
from contextlib import closing, contextmanager
from dataclasses import asdict, dataclass, field
from logging import getLogger
from pathlib import Path
from threading import RLock

from .balance import Balance, DEFAULT_BALANCE
from .journal import journal_event, recent_feed
from .narrative import saved_generated_speech, valid_generated_line
from .possession import IMPULSES
from .shared_world import SharedWorld
from .store import CATALOG_VERSION, RULES_VERSION, SCHEMA_VERSION, dump_campaign, load_campaign
from .world import TICK_SECONDS


CLIENT_VERSION = 68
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
    dirty: bool = False
    shared_meta: dict | None = None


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
    campaign = session.campaign
    realm = getattr(campaign, "shared_world", None)
    host = not realm or realm.is_host(campaign)
    state = dump(campaign, include_roster=host) if dump is dump_campaign else dump(campaign)
    envelope = {"schema": SCHEMA_VERSION, "rules": RULES_VERSION, "catalog": CATALOG_VERSION,
                "state": state, "last_activity_at": session.last_activity_at}
    if realm:
        actor = campaign.shared_actor_id
        envelope["shared"] = {"tick": realm.phase.tick, "roster": host, "roster_seed": realm.roster_seed}
        if host:
            state["shared_roster_seed"] = realm.roster_seed
        if expedition := realm.expeditions.get(actor):
            envelope["shared"]["expedition"] = asdict(expedition)
    return json.dumps(envelope, ensure_ascii=False, allow_nan=False)


class SessionStore:
    """Серверный мир с отдельным состоянием каждого героя."""

    def __init__(self, path=None, *, postgres_dsn=None, clock=time.monotonic, wall_clock=time.time,
                 create=_default_campaign, restore=load_campaign, dump=dump_campaign,
                 submit_teacher=None):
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
        self._create = create
        self._restore = restore
        self._dump = dump
        self._lock = RLock()
        self._sessions: dict[str, Session | None] = {}
        self._closed = False
        self._realm = SharedWorld()
        try:
            with self._db() as db:
                if not self._postgres:
                    db.execute("PRAGMA journal_mode=WAL")
                db.execute(_WORLD_TABLE)
                db.execute(_BALANCE_TABLE)
                row = db.execute("SELECT data FROM game_balance WHERE id=1").fetchone()
                self.balance = Balance(**json.loads(row[0])) if row else DEFAULT_BALANCE
                worlds = db.execute("SELECT owner,name,gender,revision,data FROM worlds ORDER BY owner").fetchall()
            now = self.clock()
            for key, *row in worlds:
                try:
                    session = self._sessions[key] = self._restore_session(key, row, now)
                    self._realm.attach(key, session, saved=session.shared_meta)
                except IncompatibleSave:
                    LOG.warning("Несовместимое сохранение пропущено планировщиком")
            self._realm.bind()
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
                if self._realm.detach(key):
                    for owner, session in self._sessions.items():
                        if owner != key and session is not None and session.dirty:
                            self._write_save(db, owner, session)
            self._sessions.pop(key, None)
            if self._realm.host:
                for session in self._realm.players.values():
                    if session.dirty:
                        self._mark_saved(session)

    def update_balance(self, balance):
        with self._lock:
            with self._db() as db:
                db.execute("INSERT INTO game_balance VALUES (1, ?) ON CONFLICT (id) DO UPDATE SET data=excluded.data",
                           (json.dumps(asdict(balance)),))
            self.balance = balance
            for session in self._sessions.values():
                if session is not None:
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
            campaign.hero_gender = gender
            if appearance is not None:
                campaign.appearance = appearance.copy()
            campaign.world.balance = self.balance
            campaign.world.hero.gold += self.balance.starting_gold - DEFAULT_BALANCE.starting_gold
            campaign.world.event_clock = self.wall_clock
            if hasattr(campaign, "learning"):
                campaign.learning.submit = self._submit_teacher
                campaign.learning.world_id = key
            now = self.clock()
            next_tick = now + TICK_SECONDS
            if self._realm.host and self._realm.compatible(campaign):
                self._sync_shared(now)
                next_tick = min(item.next_tick for item in self._realm.players.values())
            session = Session(name, gender, campaign, next_tick, now + SAVE_INTERVAL,
                              last_activity_at=self.wall_clock())
            self._realm.attach(key, session)
            self._realm.bind()
            with self._db() as db:
                db.execute("INSERT INTO worlds VALUES (?, ?, ?, ?, ?)",
                           (key, name, gender, session.revision, _envelope(session, self._dump)))
            self._sessions[key] = session
            return token

    def _get(self, key):
        session = self._sessions.get(key)
        if session is None:
            with self._db() as db:
                row = db.execute("SELECT name,gender,revision,data FROM worlds WHERE owner=?", (key,)).fetchone()
            if row is None:
                raise SessionNotFound("Гостевой мир не найден")
            session = self._sessions[key] = self._restore_session(key, row, self.clock())
            if self._realm.host and self._realm.compatible(session.campaign):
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
            campaign = self._restore(envelope["state"])
            campaign.hero_gender = gender
            campaign.world.balance = self.balance
            campaign.world.event_clock = self.wall_clock
            if hasattr(campaign, "learning"):
                campaign.learning.submit = self._submit_teacher
                campaign.learning.world_id = key
            campaign.world.set_paused(False, now)
        except (KeyError, ValueError, TypeError, IndexError, OverflowError) as error:
            if isinstance(error, IncompatibleSave):
                raise
            raise IncompatibleSave("Сохранение несовместимо или повреждено") from None
        return Session(name, gender, campaign, now + TICK_SECONDS, now + SAVE_INTERVAL, revision,
                       last_activity_at=envelope.get("last_activity_at"), shared_meta=envelope.get("shared"))

    def _write_save(self, db, key, session):
        cursor = db.execute("UPDATE worlds SET revision=revision+1,data=? WHERE owner=? AND revision=?",
                            (_envelope(session, self._dump), key, session.revision))
        if cursor.rowcount != 1:
            raise SessionBusy("Мир уже обновился в другом процессе")

    def _mark_saved(self, session):
        session.revision += 1
        session.dirty = False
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
        if getattr(session.campaign, "shared_world", None):
            self._sync_shared(now, before_command=before_command)
        else:
            self._advance_sessions(((key, session),), now, before_command=before_command)

    def _sync_shared(self, now, *, before_command=False):
        items = tuple((key, session) for key, session in self._sessions.items()
                      if session is not None and getattr(session.campaign, "shared_world", None))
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
            snapshot["phase_tick"] = realm.phase.tick
            snapshot["shared_expedition"] = realm.expedition_snapshot(campaign)
            snapshot["audible_speakers"].extend(actor["id"] for actor in visible if realm.can_meet(campaign, actor["id"]))
        return {**snapshot, "name": session.name, "gender": session.gender,
                "possession": possession.snapshot(tab_id) if possession else None,
                "paused": campaign.world.paused, "schema_version": SCHEMA_VERSION,
                "client_version": CLIENT_VERSION, "revision": session.revision,
                "event_seq": events[-1].seq if events else 0,
                "events": [journal_event(events, index) for index in range(max(0, len(events) - 30), len(events))],
                "feed": recent_feed(events)}

    def read(self, owner):
        with self._lock:
            key = _owner_key(owner)
            session = self._get(key)
            self._sync(key, session, self.clock())
            return self._snapshot(session)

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

    def journal_page(self, owner, before=None):
        with self._lock:
            session = self._get(_owner_key(owner))
            events = session.campaign.world.events
            offset = session.campaign.world.event_offset
            # Индекс события с seq == N равен N - offset - 1; before, указывающий
            # на уже обрезанное событие, даёт пустую страницу без исключений.
            end = len(events) if before is None else max(0, min(len(events), before - offset - 1))
            start = max(0, end - 60)
            return {"name": session.name, "events": [journal_event(events, index)
                                                     for index in range(end - 1, start - 1, -1)],
                    "before": events[start].seq if start else None}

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
            if visible_ready:
                session.last_activity_at = self.wall_clock()
                session.dirty = True
                if not any(tab.expires > now for tab in session.tabs.values()):
                    self._save(key, session)
            snapshot = self._snapshot(session, tab_id)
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
                return self._snapshot(session, tab_id)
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
                session.last_activity_at = self.wall_clock()
                self._save(key, session)
            return {**self._snapshot(session), "intervention": asdict(effect) if effect else None}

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
                self._sync_shared(now)
            except Exception:
                LOG.exception("Не удалось продвинуть общий мир")
            for key in tuple(self._sessions):
                try:
                    session = self._get(key)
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
            else:
                source.backup(target)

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
