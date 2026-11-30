"""HTTP interface for the authoritative local game."""
import asyncio
import os
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import asynccontextmanager
from dataclasses import asdict, fields
from logging import getLogger
from pathlib import Path
from secrets import compare_digest
from threading import BoundedSemaphore
from typing import Annotated, Literal

from fastapi import Cookie, Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from . import equipment_fit
from .balance import Balance
from .credentials import load_credential
from .ledger import LedgerError, PostgresLedger, SQLiteBudget, campaign_usage, daily_campaign_usage
from .narrative import NarrativeJournal, journal_items, saved_generated_speech
from .postgres import configured_dsn
from .session import CLIENT_VERSION, SessionBusy, SessionStore, _owner_key
from .world import TICK_SECONDS

def accepted_encodings(header):
    """Разбирает Accept-Encoding: токен принимается, если его q (по умолчанию 1) больше нуля."""
    accepted = set()
    for item in header.split(","):
        token, *params = item.split(";")
        token = token.strip().lower()
        if not token:
            continue
        quality = 1.0
        for param in params:
            name, _, value = param.partition("=")
            if name.strip() == "q":
                try:
                    quality = float(value)
                except ValueError:
                    quality = 0.0
        if quality > 0:
            accepted.add(token)
    return accepted


STATIC = Path(__file__).with_name("static")
SILERO_MODEL = STATIC.parents[1] / ".bench" / "voices" / "v5_6_ru.pt"
COOKIE = "hero_owner"
LOG = getLogger(__name__)


class Command(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


AppearanceIndex = Annotated[int, Field(ge=0, le=9)]


class HeroAppearance(Command):
    torso: AppearanceIndex
    arms: AppearanceIndex
    legs: AppearanceIndex
    head: AppearanceIndex
    face: AppearanceIndex
    hair: AppearanceIndex
    skin: Annotated[int, Field(ge=0, le=3)] = 0
    hair_color: Annotated[int, Field(ge=0, le=3)] | None = None
    model: Literal["meshy", "catalog"] | None = None


class CreateWorld(Command):
    name: str
    gender: Literal["male", "female"]
    appearance: HeroAppearance | None = None


class ResetWorld(Command):
    pass


class ExpeditionCommand(Command):
    partner_id: str = Field(pattern=r"^traveler-[a-f0-9]{24}$")


class Heartbeat(Command):
    tab_id: str
    seq: int
    visible_ready: bool
    client_version: int | str
    dialogue_seq: int | None = None
    dialogue_finished_seq: int | None = None
    dialogue_line: str | None = Field(default=None, min_length=1, max_length=160)


class DialogueSpeech(Command):
    seq: int = Field(ge=1)
    line: str = Field(min_length=1, max_length=160)


class Intervention(Command):
    kind: Literal["positive", "negative"]
    request_id: str


class PossessionCommand(Command):
    tab_id: str
    control_id: str
    action: Literal["start", "stop", "impulse"]
    impulse: Literal["caution", "hurry", "look", "rest"] | None = None
    request_id: str | None = None


class FitCommand(Command):
    revision: str
    fit: dict


def _log_http_request(record):
    # Uvicorn supplies peer, method, request target, HTTP version, and status.
    if not isinstance(record.args, tuple) or len(record.args) != 5:
        return True
    _, method, target, _, status = record.args
    return status != 200 or (method, target.split("?", 1)[0]) not in {
        ("GET", "/health"), ("POST", "/api/heartbeat"),
    }


def create_app(path=None, *, postgres_dsn=None):
    path = path or Path(__file__).resolve().parents[1] / ".bench" / "worlds.sqlite3"

    postgres_dsn = postgres_dsn or configured_dsn()
    admin_file = os.environ.get("HERO_REMOTE_ADMIN_PASSWORD_FILE")
    admin_password = (Path(admin_file).read_text(encoding="utf-8").strip() if admin_file
                      else os.environ.get("HERO_REMOTE_ADMIN_PASSWORD"))
    basic = HTTPBasic(auto_error=False)

    def require_admin(credentials: Annotated[HTTPBasicCredentials | None, Depends(basic)]):
        if not admin_password:
            raise HTTPException(404)
        if (credentials is None or credentials.username != "admin"
                or not compare_digest(credentials.password.encode(), admin_password.encode())):
            raise HTTPException(401, headers={"WWW-Authenticate": 'Basic realm="Hero Remote Admin"'})

    @asynccontextmanager
    async def lifespan(app):
        ledger = PostgresLedger(postgres_dsn) if postgres_dsn else None
        app.state.ai_ledger = ledger
        make_budget = ledger.budget if ledger else SQLiteBudget
        app.state.speech = None
        if SILERO_MODEL.is_file():
            from .speech import SileroSpeech

            try:
                app.state.speech = await asyncio.to_thread(SileroSpeech, SILERO_MODEL)
            except Exception:
                LOG.exception("Не удалось загрузить голоса Silero")
        teacher_pool = None
        submit_teacher = None
        narrator = None
        narrative_limit = os.environ.get("HERO_REMOTE_NARRATIVE_BUDGET_USD")
        if narrative_limit is not None:
            from .narrative import DeepSeekNarrator
            from .probe import RATES

            try:
                deepseek_key = load_credential("deepseek")
            except ValueError as error:
                LOG.warning("%s", error)
                deepseek_key = None
            if deepseek_key:
                narrative_budget = make_budget(narrative_limit, run_id="campaign-narrative")
                narrator = DeepSeekNarrator(deepseek_key, rate=RATES["deepseek"], budget=narrative_budget)
            else:
                LOG.warning("DeepSeek недоступен, используются авторские реплики")
        try:
            teacher_limit = os.environ.get("HERO_REMOTE_JEV_TEACHER_BUDGET_USD")
            if teacher_limit is not None:
                from .learning_teacher import JevTeacher, LessonResult
                from .probe import RATES

                try:
                    jev_key = load_credential("jev")
                except ValueError as error:
                    LOG.warning("%s", error)
                    jev_key = None
                if jev_key:
                    teacher = JevTeacher(jev_key, budget=make_budget(teacher_limit, run_id="campaign-teacher", daily=True),
                                         rate=RATES["jev"])
                    teacher_pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="jev-lesson")
                    slots = BoundedSemaphore(8)

                    def submit_teacher(world_id, actor_id, digest):
                        if not slots.acquire(blocking=False):
                            skipped = Future()
                            skipped.set_result(LessonResult(status="busy"))
                            return skipped
                        try:
                            future = teacher_pool.submit(teacher.teach, world_id, actor_id, digest)
                        except RuntimeError:
                            slots.release()
                            raise
                        future.add_done_callback(lambda _: slots.release())
                        return future
                else:
                    LOG.warning("Jev недоступен, персонажи учатся на исходах")
            app.state.store = SessionStore(path, postgres_dsn=postgres_dsn, submit_teacher=submit_teacher)
            app.state.journal = NarrativeJournal(narrator, save_line=app.state.store.save_generated_line)
        except BaseException:
            if teacher_pool:
                teacher_pool.shutdown(wait=True, cancel_futures=True)
            raise

        stopped = asyncio.Event()

        async def tick():
            while not stopped.is_set():
                try:
                    await asyncio.wait_for(stopped.wait(), TICK_SECONDS)
                except TimeoutError:
                    await asyncio.to_thread(app.state.store.step_all)

        task = asyncio.create_task(tick())
        access_log = getLogger("uvicorn.access")
        access_log.addFilter(_log_http_request)
        try:
            yield
        finally:
            access_log.removeFilter(_log_http_request)
            stopped.set()
            try:
                await task
            finally:
                try:
                    await asyncio.to_thread(app.state.journal.close)
                finally:
                    try:
                        app.state.store.close()
                    finally:
                        if teacher_pool:
                            teacher_pool.shutdown(wait=True, cancel_futures=True)

    app = FastAPI(lifespan=lifespan)
    app.mount("/art", StaticFiles(directory=STATIC / "art"), name="art")
    app.mount("/music", StaticFiles(directory=STATIC / "music"), name="music")
    app.mount("/effects", StaticFiles(directory=STATIC / "effects"), name="effects")
    godot = Path(__file__).resolve().parents[1] / ".bench" / "godot"
    scene_path = f"/scene/v{CLIENT_VERSION}"

    @app.get(f"{scene_path}/index.wasm")
    async def webassembly(request: Request):
        raw = godot / "index.wasm"
        zipped = raw.with_suffix(".wasm.gz")
        if not raw.is_file():
            raise HTTPException(404)
        encodings = accepted_encodings(request.headers.get("accept-encoding", ""))
        if zipped.is_file() and ("gzip" in encodings or "*" in encodings):
            return FileResponse(zipped, media_type="application/wasm",
                                headers={"Content-Encoding": "gzip", "Vary": "Accept-Encoding"})
        return FileResponse(raw, media_type="application/wasm", headers={"Vary": "Accept-Encoding"})

    if (godot / "index.html").is_file():
        app.mount(scene_path, StaticFiles(directory=godot, html=True), name="scene")

        @app.get("/scene/")
        async def current_scene():
            return RedirectResponse(f"{scene_path}/")

    @app.middleware("http")
    async def scene_headers(request, call_next):
        response = await call_next(request)
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        response.headers["Cross-Origin-Embedder-Policy"] = "require-corp"
        path = request.url.path
        if path.startswith(f"{scene_path}/"):
            # Путь сцены версионирован CLIENT_VERSION, поэтому кэшируется подолгу.
            response.headers["Cache-Control"] = "public, max-age=3600"
        elif path.startswith(("/art/", "/music/", "/effects/", "/fonts/", "/sound/")):
            response.headers["Cache-Control"] = "public, max-age=300"
        else:
            # API и HTML по-прежнему не кэшируются.
            response.headers["Cache-Control"] = "no-store"
        return response

    def saved_fit():
        try:
            return equipment_fit.load()
        except (OSError, ValueError):
            LOG.exception("Файл посадки не читается, персонажи собраны без правок")
            return equipment_fit.empty()

    @app.get("/api/view")
    async def view(request: Request):
        return {"godot": (godot / "index.html").is_file(), "scene_url": f"{scene_path}/",
                "neural_speech": request.app.state.speech is not None, "sound_effects": True,
                "fit": saved_fit()}

    @app.get("/health", include_in_schema=False)
    def health(request: Request):
        try:
            request.app.state.store.check_database()
        except Exception:
            raise HTTPException(503, "База данных недоступна") from None
        return {"status": "ok"}

    @app.get("/admin", dependencies=[Depends(require_admin)], include_in_schema=False)
    async def admin():
        return FileResponse(STATIC / "admin.html")

    @app.get("/api/admin/balance", dependencies=[Depends(require_admin)])
    def read_balance(request: Request):
        return {"values": asdict(request.app.state.store.balance),
                "fields": {setting.name: dict(setting.metadata) for setting in fields(Balance)}}

    @app.put("/api/admin/balance", dependencies=[Depends(require_admin)])
    def update_balance(values: dict, request: Request):
        if values.keys() != {setting.name for setting in fields(Balance)}:
            raise HTTPException(422, "Передайте полный набор параметров")
        try:
            balance = Balance(**values)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        request.app.state.store.update_balance(balance)
        return asdict(balance)

    @app.get("/api/admin/usage", dependencies=[Depends(require_admin)])
    def admin_usage(request: Request):
        ledger = request.app.state.ai_ledger
        report = ledger.daily_campaign_usage if ledger else daily_campaign_usage
        return {"days": invoke(report), "timezone": "UTC"}

    @app.get("/api/admin/learning", dependencies=[Depends(require_admin)])
    def admin_learning(request: Request):
        return {"worlds": request.app.state.store.learning_metrics()}

    @app.get("/api/admin/heroes", dependencies=[Depends(require_admin)])
    def admin_heroes(request: Request):
        return {"heroes": request.app.state.store.list_heroes()}

    @app.delete("/api/admin/heroes/{hero_id}", dependencies=[Depends(require_admin)])
    def admin_delete_hero(hero_id: str, request: Request):
        invoke(request.app.state.store.delete_hero, hero_id)
        return {"deleted": True}

    @app.get("/admin/fitting", dependencies=[Depends(require_admin)], include_in_schema=False)
    async def admin_fitting():
        return FileResponse(STATIC / "fitting.html")

    @app.get("/api/admin/fit", dependencies=[Depends(require_admin)])
    def read_fit():
        try:
            return {"fit": equipment_fit.load(), "revision": equipment_fit.revision(),
                    "writable": equipment_fit.writable()}
        except (OSError, ValueError) as error:
            raise HTTPException(409, f"Файл посадки не читается: {error}") from None

    @app.put("/api/admin/fit", dependencies=[Depends(require_admin)])
    def update_fit(command: FitCommand):
        try:
            fit = equipment_fit.save(command.fit, command.revision)
        except (equipment_fit.FitReadOnly, equipment_fit.FitStale) as error:
            raise HTTPException(409, str(error)) from None
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        return {"fit": fit, "revision": equipment_fit.revision(), "writable": True}

    @app.get("/api/admin/fit/catalog", dependencies=[Depends(require_admin)])
    def fitting_catalog():
        return equipment_fit.catalog()

    def invoke(call, *args, **kwargs):
        try:
            return call(*args, **kwargs)
        except (LedgerError, SessionBusy) as error:
            raise HTTPException(503, str(error)) from None
        except KeyError:
            raise HTTPException(404, "Мир не найден") from None
        except ValueError as error:
            raise HTTPException(409, str(error)) from None

    def reaction_is_nearby(snapshot, reaction):
        return reaction.get("location") == snapshot["location"] and reaction["actor"] in snapshot["audible_speakers"]

    def nearby_reactions(snapshot):
        for event in reversed(snapshot["events"]):
            if snapshot["tick"] - event["tick"] >= 12 / TICK_SECONDS:
                break
            details = event["details"]
            reaction = details.get("_reaction")
            if reaction and not details.get("speech") and reaction_is_nearby(snapshot, reaction):
                yield event

    def recent_reaction(snapshot, seq=None):
        for event in nearby_reactions(snapshot):
            if (seq is None or event["seq"] == seq) and (saved := saved_generated_speech(event)):
                return {**saved, "seq": event["seq"], "location": snapshot["location"], "transient": True}
        return None

    def recent_speech(events, actor, before):
        lines = (saved_generated_speech(event) for event in reversed(events) if event["seq"] < before)
        return tuple(line["line"] for line in lines if line and line["npc"] == actor)[:4]

    def with_journal(request, owner, snapshot, *, dialogue_seq=None, dialogue_line=None, visible=False):
        journal = request.app.state.journal
        world_id = _owner_key(owner)
        conversation = snapshot["conversation"]
        snapshot["reaction"] = None
        if conversation:
            event = next((event for event in reversed(snapshot["events"]) if event["seq"] == conversation["seq"]), None)
            if dialogue_seq == conversation["seq"] and dialogue_line:
                journal.use_dialogue(conversation, world_id, dialogue_line, event)
            line = journal.dialogue(conversation, event, world_id, generate=visible,
                                    recent_lines=recent_speech(snapshot["events"], conversation["npc"], conversation["seq"]))
            if line:
                conversation["line"] = line
            conversation["pending"] = not line and journal.pending(world_id, conversation["seq"])
            conversation.pop("_voice", None)
            if event and not event["details"].get("speech"):
                event["details"]["speech"] = conversation
        else:
            snapshot["reaction"] = recent_reaction(snapshot)
            if visible:
                event = next(nearby_reactions(snapshot), None)
                if event:
                    actor = event["details"]["_reaction"]["actor"]
                    journal.reaction(event, world_id, snapshot["name"], hero_gender=snapshot["gender"],
                                     recent_lines=recent_speech(snapshot["events"], actor, event["seq"]))
        for event in snapshot["events"]:
            if not any(event["details"].get(key) for key in ("speech", "_reaction", "silent_turn_in")):
                journal.offer(event, world_id, generate=visible and snapshot["tick"] - event["tick"] < 12 / TICK_SECONDS)
            reaction = event["details"].get("_reaction")
            if reaction and not event["details"].get("speech") and not reaction_is_nearby(snapshot, reaction):
                event["speech_nearby"] = False
            present_journal_event(journal, event, world_id, snapshot["name"])
        recent = {event["seq"]: event for event in snapshot["events"]}
        for index, event in enumerate(snapshot.get("feed", ())):
            loot = event.pop("loot_summary", ())
            if decorated := recent.get(event["seq"]):
                event = snapshot["feed"][index] = decorated.copy()
            else:
                present_journal_event(journal, event, world_id, snapshot["name"])
            if escapees := event["details"].get("escaped"):
                event["text"] = "Герой отступил." if "hero" in escapees else "Противник сбежал."
            for item in loot:
                pickup = {"kind": "loot", "seq": event["seq"], "details": item}
                event["items"] = [*event["items"], *journal_items(pickup)]
        return snapshot

    def present_journal_event(journal, event, world_id, hero_name):
        event.update(journal.entry(event, world_id, hero_name=hero_name))
        if event.get("route_text"):
            event["text"] = event.pop("route_text")
        for private in ("_voice", "_reaction", "_generated_speech", "_selected_narration"):
            event["details"].pop(private, None)

    @app.get("/")
    async def index():
        return FileResponse(STATIC / "index.html")

    @app.get("/sound/{name}")
    async def sound(name: Literal["hit", "heal", "lightning", "tavern_loop"]):
        audio = Path(__file__).resolve().parents[1] / "godot" / "assets" / f"{name}.wav"
        return FileResponse(audio, media_type="audio/wav")

    @app.post("/api/dialogue/audio")
    def dialogue_audio(command: DialogueSpeech, request: Request, hero_owner: str | None = Cookie(default=None)):
        speech = request.app.state.speech
        if not hero_owner or speech is None:
            raise HTTPException(404)
        snapshot = invoke(request.app.state.store.read, hero_owner)
        conversation = snapshot["conversation"]
        event = next((event for event in reversed(snapshot["events"]) if event["seq"] == command.seq), None)
        if conversation and conversation["seq"] == command.seq:
            if not request.app.state.journal.use_dialogue(conversation, _owner_key(hero_owner), command.line, event):
                raise HTTPException(404)
        else:
            conversation = recent_reaction(snapshot, command.seq)
            if not conversation or conversation["line"] != command.line:
                raise HTTPException(404)
        actor = conversation["npc"]
        if actor == "hero":
            actor = f'hero_{snapshot["gender"]}'
        elif actor.startswith("traveler-"):
            peer = next((item for item in snapshot.get("shared_actors", ()) if item["id"] == actor), None)
            if not peer:
                raise HTTPException(404)
            actor = f'hero_{peer["gender"]}'
        try:
            audio = speech.synthesize(actor, command.line, event_kind=event["kind"] if event else None)
        except TimeoutError:
            raise HTTPException(503) from None
        except Exception:
            LOG.exception("Ошибка синтеза реплики NPC %s", conversation["npc"])
            raise HTTPException(503) from None
        return Response(audio, media_type="audio/wav")

    @app.get("/fonts/PTSerif-Bold.ttf")
    async def heading_font():
        return FileResponse(STATIC / "fonts" / "PTSerif-Bold.ttf", media_type="font/ttf")

    @app.get("/play.js")
    async def javascript():
        return FileResponse(STATIC / "play.js", media_type="application/javascript")

    @app.get("/play.css")
    async def stylesheet():
        return FileResponse(STATIC / "play.css", media_type="text/css")

    @app.get("/api/version")
    async def version():
        return {"client_version": CLIENT_VERSION}

    @app.post("/api/world")
    async def create(command: CreateWorld, request: Request, response: Response,
                     hero_owner: str | None = Cookie(default=None)):
        store = request.app.state.store
        appearance = command.appearance.model_dump(exclude_none=True) if command.appearance else None
        owner = invoke(store.create, command.name, command.gender, owner=hero_owner, appearance=appearance)
        response.set_cookie(COOKIE, owner, httponly=True, samesite="strict",
                            secure=request.url.scheme == "https", max_age=31536000)
        return with_journal(request, owner, invoke(store.read, owner))

    @app.get("/api/world")
    async def read(request: Request, hero_owner: str | None = Cookie(default=None)):
        if not hero_owner:
            raise HTTPException(404, "Мир не найден")
        return with_journal(request, hero_owner, invoke(request.app.state.store.read, hero_owner))

    @app.post("/api/world/reset")
    async def reset_world(command: ResetWorld, request: Request, response: Response):
        response.delete_cookie(COOKIE, httponly=True, samesite="strict", secure=request.url.scheme == "https")
        return {"reset": True}

    @app.post("/api/world/expedition")
    async def invite_expedition(command: ExpeditionCommand, request: Request,
                                hero_owner: str | None = Cookie(default=None)):
        if not hero_owner:
            raise HTTPException(404, "Мир не найден")
        result = invoke(request.app.state.store.invite_expedition, hero_owner, command.partner_id)
        return with_journal(request, hero_owner, result)

    @app.get("/api/journal")
    async def read_journal(request: Request, before: Annotated[int | None, Query(ge=1)] = None,
                           hero_owner: str | None = Cookie(default=None)):
        if not hero_owner:
            raise HTTPException(404, "Мир не найден")
        page = invoke(request.app.state.store.journal_page, hero_owner, before)
        world_id = _owner_key(hero_owner)
        for event in page["events"]:
            present_journal_event(request.app.state.journal, event, world_id, page["name"])
        del page["name"]
        return page

    @app.get("/api/usage")
    def usage(request: Request, hero_owner: str | None = Cookie(default=None)):
        if not hero_owner:
            raise HTTPException(404, "Мир не найден")
        ledger = request.app.state.ai_ledger
        report = ledger.campaign_usage if ledger else campaign_usage
        return invoke(report, invoke(_owner_key, hero_owner))

    @app.post("/api/heartbeat")
    async def heartbeat(command: Heartbeat, request: Request, hero_owner: str | None = Cookie(default=None)):
        if not hero_owner:
            raise HTTPException(404, "Мир не найден")
        result = invoke(request.app.state.store.heartbeat, hero_owner, command.tab_id, command.seq,
                        command.visible_ready, client_version=command.client_version,
                        dialogue_seq=command.dialogue_seq, dialogue_finished_seq=command.dialogue_finished_seq)
        return with_journal(request, hero_owner, result, dialogue_seq=command.dialogue_seq if command.visible_ready else None,
                            dialogue_line=command.dialogue_line, visible=command.visible_ready)

    @app.post("/api/intervention")
    async def intervene(command: Intervention, request: Request, hero_owner: str | None = Cookie(default=None)):
        if not hero_owner:
            raise HTTPException(404, "Мир не найден")
        result = invoke(request.app.state.store.intervene, hero_owner, command.kind, command.request_id)
        return with_journal(request, hero_owner, result)

    @app.post("/api/possession")
    async def possession(command: PossessionCommand, request: Request, hero_owner: str | None = Cookie(default=None)):
        if not hero_owner:
            raise HTTPException(404, "Мир не найден")
        result = invoke(request.app.state.store.control_possession, hero_owner, command.tab_id, command.control_id,
                        command.action, command.impulse, command.request_id)
        return with_journal(request, hero_owner, result)

    return app


app = create_app()
