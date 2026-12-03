"""HTTP interface for the authoritative local game."""
import asyncio
from base64 import b64decode
from binascii import Error as Base64Error
from collections import OrderedDict
import os
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import asynccontextmanager
from dataclasses import asdict, fields
from functools import partial
from logging import getLogger
from pathlib import Path
import re
from secrets import compare_digest
from threading import BoundedSemaphore
from time import monotonic
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from . import equipment_fit
from .accounts import Accounts, COOKIE as ACCOUNT_COOKIE, SESSION_SECONDS, development_outbox, smtp_sender
from .balance import Balance
from .campaign import npc_identity
from .credentials import load_credential
from .equipment import AMMUNITION
from .flavor import dialogue_tone_key
from .inventory import ITEM_NAMES, describe_item, item_rarity
from .journal import quiet_gear_event
from .ledger import LedgerError, PostgresLedger, SQLiteBudget, daily_campaign_usage
from .narrative import NarrativeJournal, journal_items, saved_generated_speech
from .postgres import configured_dsn
from .session import ANIMATION_DEFAULT, CLIENT_VERSION, SessionBusy, SessionStore, _owner_key
from .spellbook import BOOKS as SPELLBOOKS
from .world import TICK_SECONDS


GAME_VERSION = "1.0.0"
MARKET_RECEIPT_EVENTS = {
    "market_trade": "market", "ammunition_bought": "market", "auction_bought": "market",
}


def _dialogue_trade_items(event):
    if event is None:
        return []
    kind, details = event["kind"], event["details"]
    action = details.get("action", "")
    if kind == "gear_repaired":
        operation, amount = "repair", "cost"
    elif kind == "gear_replaced":
        operation, amount = "buy", "cost"
    elif kind in {"smith_trade", "trade", "adventurer_trade"} and action.startswith("sell"):
        operation, amount = "sell", "price"
    elif kind == "adventurer_trade" and action == "barter_gear":
        operation, amount = "barter", "price"
    elif (kind in {"tonic_bought", "ammunition_bought", "auction_bought"}
          or kind in {"smith_trade", "trade", "adventurer_trade", "market_trade"}
          and action.startswith(("upgrade_", "buy_"))):
        operation, amount = "buy", "price"
    else:
        return []
    result = []
    for row in details.get("items", (details,)):
        item, price = row.get("item"), row.get(amount)
        if price is None or item not in ITEM_NAMES and item not in AMMUNITION:
            continue
        rarity = item_rarity(item, row.get("rarity")) if item in ITEM_NAMES else None
        stats = describe_item(item, rarity) if item in ITEM_NAMES else {"name": AMMUNITION[item].name}
        card = {key: stats[key] for key in ("name", "slot", "shape", "level", "damage", "armor", "bonuses",
                                           "description", "cooldown")
                if key in stats}
        result.append({**card, "item": item, "rarity": rarity, "operation": operation, "price": price,
                       "quantity": row.get("quantity", 1), "restored": row.get("restored")})
    return result


def _recent_trade_receipt(snapshot):
    if snapshot["travel"] or snapshot.get("combat"):
        return None
    for event in reversed(snapshot["events"]):
        if (snapshot["tick"] - event["tick"] >= 5 / TICK_SECONDS
                or event["kind"] in {"arrived", "travel_started"}):
            break
        kind, details = event["kind"], event["details"]
        if kind != "tonic_bought" and kind not in MARKET_RECEIPT_EVENTS:
            continue
        if ((details.get("location") or MARKET_RECEIPT_EVENTS.get(kind)) != snapshot["location"]
                or kind == "ammunition_bought" and not details.get("seller")):
            continue
        if items := _dialogue_trade_items(event):
            seller = details.get("seller")
            return {"seq": event["seq"], "npc": seller, "speaker": "Рынок",
                    **npc_identity(seller), "trade_items": items}
    return None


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
SILERO_MODEL = Path(os.environ.get("HERO_REMOTE_SILERO_MODEL",
                                   STATIC.parents[1] / ".bench" / "voices" / "v5_6_ru.pt"))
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
    backstory: str = Field(min_length=1, max_length=480)


class EmailCodeRequest(Command):
    email: str = Field(max_length=254)


class EmailCodeVerification(EmailCodeRequest):
    code: str = Field(max_length=6)


class GodName(Command):
    name: str = Field(max_length=64)


class ResetWorld(Command):
    pass


class FortressDemo(Command):
    confirm: str = Field(pattern=r"^[a-f0-9]{64}$")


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


class ArenaCall(Command):
    request_id: str


class PostcardUpload(Command):
    seq: int = Field(ge=1)
    image: str = Field(min_length=8, max_length=70_000)


class PossessionCommand(Command):
    tab_id: str
    control_id: str
    action: Literal["start", "stop", "impulse"]
    impulse: Literal["look", "inspect", "unwind", "hunt"] | None = None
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


def create_app(path=None, *, postgres_dsn=None, account_secret=None, send_code=None):
    path = path or Path(__file__).resolve().parents[1] / ".bench" / "worlds.sqlite3"

    animation = os.environ.get("HERO_REMOTE_ANIMATION", ANIMATION_DEFAULT)
    if animation not in ("legacy", "mixamo"):
        LOG.warning("Недопустимое значение HERO_REMOTE_ANIMATION, используется legacy")
        animation = "legacy"

    postgres_dsn = postgres_dsn or configured_dsn()
    admin_file = os.environ.get("HERO_REMOTE_ADMIN_PASSWORD_FILE")
    admin_password = (Path(admin_file).read_text(encoding="utf-8").strip() if admin_file
                      else os.environ.get("HERO_REMOTE_ADMIN_PASSWORD"))
    fortress_demo_enabled = os.environ.get("HERO_REMOTE_DEMO_WORLDS") == "1"
    basic = HTTPBasic(auto_error=False)
    stage_test_otp = os.environ.get("HERO_REMOTE_STAGE_TEST_OTP") == "1"
    if stage_test_otp and not os.environ.get("HERO_REMOTE_OTP_SPOOL"):
        raise RuntimeError("Stage test OTP requires the development outbox")
    if account_secret is None:
        if filename := os.environ.get("HERO_REMOTE_ACCOUNT_SECRET_FILE"):
            account_secret = Path(filename).read_bytes().strip()
        elif secret := os.environ.get("HERO_REMOTE_ACCOUNT_SECRET"):
            account_secret = secret.encode()
    if account_secret and send_code is None:
        if spool := os.environ.get("HERO_REMOTE_OTP_SPOOL"):
            send_code = development_outbox(spool)
        else:
            smtp_password = os.environ.get("HERO_REMOTE_SMTP_PASSWORD")
            if smtp_password_file := os.environ.get("HERO_REMOTE_SMTP_PASSWORD_FILE"):
                smtp_password = Path(smtp_password_file).read_text(encoding="utf-8")
            send_code = smtp_sender(os.environ["HERO_REMOTE_SMTP_HOST"], int(os.environ.get("HERO_REMOTE_SMTP_PORT", "587")),
                                    os.environ["HERO_REMOTE_SMTP_FROM"],
                                    username=os.environ.get("HERO_REMOTE_SMTP_USERNAME"),
                                    password=smtp_password)

    def current_account(request: Request):
        accounts = request.app.state.accounts
        return accounts.lookup(request.cookies.get(ACCOUNT_COOKIE)) if accounts else None

    def resolve_owner(request: Request):
        if request.app.state.accounts is None:
            return request.cookies.get(COOKIE)
        account = current_account(request)
        if not account or not account.god_name:
            raise HTTPException(401, "Sign in to continue")
        return account.owner_token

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
        teacher = None
        submit_teacher = None
        submit_sign_analysis = None
        submit_impulse = None
        submit_gazette = None
        impulse_router = None
        narrator = None
        daily_campaign_budgets = os.environ.get("HERO_REMOTE_DAILY_CAMPAIGN_BUDGETS") == "1"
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
                narrative_budget = make_budget(narrative_limit, run_id="campaign-narrative",
                                               daily_provider_cap=daily_campaign_budgets)
                narrator = DeepSeekNarrator(deepseek_key, rate=RATES["deepseek"], budget=narrative_budget)
            else:
                LOG.warning("DeepSeek недоступен, используются авторские реплики")
        try:
            teacher_limit = os.environ.get("HERO_REMOTE_JEV_TEACHER_BUDGET_USD")
            impulse_limit = os.environ.get("HERO_REMOTE_JEV_IMPULSE_BUDGET_USD") or None
            if impulse_limit is not None and float(impulse_limit) == 0:
                impulse_limit = None
            if teacher_limit is not None or impulse_limit is not None:
                from .probe import RATES

                try:
                    jev_key = load_credential("jev")
                except ValueError as error:
                    LOG.warning("%s", error)
                    jev_key = None
                if jev_key and teacher_limit is not None:
                    from .learning_teacher import JevTeacher, LessonResult

                    teacher_budget = make_budget(teacher_limit, run_id="campaign-teacher", daily=True,
                                                 daily_provider_cap=daily_campaign_budgets)
                    teacher = JevTeacher(jev_key, budget=teacher_budget, rate=RATES["jev"])
                if jev_key and impulse_limit is not None:
                    from .providers import JevProvider
                    from .routing import DecisionRouter

                    impulse_router = DecisionRouter(JevProvider(jev_key), None, rates=RATES,
                                                    budget=make_budget(impulse_limit, run_id="campaign-impulse", daily=True))
                if not jev_key:
                    LOG.warning("Jev недоступен, используется локальный выбор")
            if teacher or narrator or impulse_router:
                teacher_pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="hero-analysis")
                slots = BoundedSemaphore(8)

                def submit(work, *args):
                    if not slots.acquire(blocking=False):
                        return None
                    try:
                        future = teacher_pool.submit(work, *args)
                    except RuntimeError:
                        slots.release()
                        return None
                    future.add_done_callback(lambda _: slots.release())
                    return future

                def analyze_sign(world_id, facts, fallback):
                    requests = []
                    life = facts.get("review_type") == "life"
                    lesson = None
                    if teacher:
                        analyze = teacher.analyze_life if life else teacher.analyze_sign
                        lesson = analyze(world_id, facts, on_request=requests.append)
                    text = None
                    if narrator:
                        describe = narrator.describe_life if life else narrator.describe_sign
                        text = describe(world_id, facts, lesson or fallback, monotonic() + 4,
                                        on_request=requests.append)
                    return lesson, text, requests

                if teacher or narrator:
                    def submit_sign_analysis(world_id, facts, fallback):
                        return submit(analyze_sign, world_id, facts, fallback)

                if narrator:
                    def submit_gazette(digest, gender, world_id):
                        return submit(narrator.edit_gazette, digest, gender, world_id, monotonic() + 4.5)

                if impulse_router:
                    def submit_impulse(world_id, observation, decision_id):
                        work = partial(impulse_router.decide, observation, decision_id,
                                       world_id=world_id, deadline=monotonic() + 2.5)
                        return submit(work)

                if teacher:
                    def submit_teacher(world_id, actor_id, digest):
                        future = submit(teacher.teach, world_id, actor_id, digest)
                        if future is None:
                            future = Future()
                            future.set_result(LessonResult(status="busy"))
                        return future
            app.state.store = SessionStore(path, postgres_dsn=postgres_dsn, submit_teacher=submit_teacher,
                                           submit_sign_analysis=submit_sign_analysis, submit_impulse=submit_impulse)
            app.state.accounts = (Accounts(app.state.store.account_db, account_secret, send_code,
                                           stage_test_otp=stage_test_otp) if account_secret else None)
            app.state.journal = NarrativeJournal(narrator, save_line=app.state.store.save_generated_line)
            app.state.submit_gazette = submit_gazette
            app.state.gazettes = OrderedDict()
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
    app.state.accounts = None
    app.mount("/art", StaticFiles(directory=STATIC / "art"), name="art")
    app.mount("/music", StaticFiles(directory=STATIC / "music"), name="music")
    app.mount("/effects", StaticFiles(directory=STATIC / "effects"), name="effects")
    godot = Path(__file__).resolve().parents[1] / ".bench" / "godot"
    scene_path = f"/scene/v{CLIENT_VERSION}"

    def compressed_scene_file(request, raw, media_type):
        zipped = raw.with_name(raw.name + ".gz")
        if not raw.is_file():
            raise HTTPException(404)
        encodings = accepted_encodings(request.headers.get("accept-encoding", ""))
        if zipped.is_file() and ("gzip" in encodings or "*" in encodings):
            return FileResponse(zipped, media_type=media_type,
                                headers={"Content-Encoding": "gzip", "Vary": "Accept-Encoding"})
        return FileResponse(raw, media_type=media_type, headers={"Vary": "Accept-Encoding"})

    @app.get(f"{scene_path}/index.wasm")
    async def webassembly(request: Request):
        return compressed_scene_file(request, godot / "index.wasm", "application/wasm")

    def scene_data(path):
        if not path.is_file():
            raise HTTPException(404)
        return FileResponse(path, media_type="application/octet-stream")

    @app.get(f"{scene_path}/index.pck")
    async def scene_pack():
        return scene_data(godot / "index.pck")

    @app.get(f"{scene_path}/profile/index.pck")
    async def profile_pack():
        return scene_data(godot / "profile" / "index.pck")

    @app.get(f"{scene_path}/gear/{{name}}")
    async def gear_pack(name: str):
        if not re.fullmatch(r"gear-\d+\.pck", name):
            raise HTTPException(404)
        path = godot / "gear" / name
        if not path.is_file():
            raise HTTPException(404)
        return FileResponse(path, media_type="application/octet-stream")

    @app.get(f"{scene_path}/packs/{{name}}")
    async def world_pack(name: str):
        if not re.fullmatch(r"(?:hero|room|encounter)-[a-z0-9-]+\.pck", name):
            raise HTTPException(404)
        path = godot / "packs" / name
        if not path.is_file():
            raise HTTPException(404)
        return FileResponse(path, media_type="application/octet-stream")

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
        static_asset = path.startswith(("/art/", "/music/", "/effects/", "/fonts/", "/sound/"))
        versioned = (path.startswith(f"{scene_path}/") or
                     (static_asset or path in {"/play.css", "/play.js", "/i18n.js", "/god-onboarding.js"})
                     and request.query_params.get("v") == str(CLIENT_VERSION))
        if response.status_code in {200, 206, 304} and versioned:
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        elif response.status_code in {200, 206, 304} and static_asset:
            response.headers["Cache-Control"] = "public, max-age=86400"
        else:
            # Ответы API, входная страница и ошибки не кэшируются.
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
                "fit": saved_fit(), "animation": animation}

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

    @app.get("/admin/admin.css", include_in_schema=False)
    async def admin_css():
        return FileResponse(STATIC / "admin.css")

    @app.get("/admin/admin.js", include_in_schema=False)
    async def admin_js():
        return FileResponse(STATIC / "admin.js")

    @app.get("/api/admin/overview", dependencies=[Depends(require_admin)])
    def admin_overview(request: Request):
        return {**invoke(request.app.state.store.admin_overview), "fortress_demo_enabled": fortress_demo_enabled}

    @app.get("/api/admin/audit", dependencies=[Depends(require_admin)])
    def admin_audit(request: Request, before: Annotated[int | None, Query(gt=0)] = None):
        return request.app.state.store.admin_audit(before)

    @app.get("/api/admin/economy", dependencies=[Depends(require_admin)])
    def admin_economy(request: Request, days: Annotated[int, Query(ge=1, le=90)] = 30):
        return request.app.state.store.admin_gold(days)

    @app.get("/api/admin/balance", dependencies=[Depends(require_admin)])
    def read_balance(request: Request, response: Response):
        balance = request.app.state.store.balance
        response.headers["ETag"] = balance.revision
        return {"values": asdict(balance),
                "fields": {setting.name: dict(setting.metadata) for setting in fields(Balance)}}

    def parse_balance(values):
        if values.keys() != {setting.name for setting in fields(Balance)}:
            raise HTTPException(422, "Передайте полный набор параметров")
        try:
            return Balance(**values)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None

    @app.put("/api/admin/balance", dependencies=[Depends(require_admin)])
    def update_balance(values: dict, request: Request, response: Response):
        balance = parse_balance(values)
        if not request.app.state.store.update_balance(balance, expected_revision=request.headers.get("if-match")):
            raise HTTPException(412, "Параметры уже изменены. Обновите их перед сохранением.")
        response.headers["ETag"] = balance.revision
        return asdict(balance)

    @app.post("/api/admin/balance/trial", dependencies=[Depends(require_admin)])
    def trial_balance(values: dict, request: Request,
                      seconds: Annotated[int, Query(ge=30, le=300)] = 180,
                      hero_id: Annotated[str | None, Query(pattern=r"^[a-f0-9]{64}$")] = None):
        revision = request.headers.get("if-match")
        if not revision:
            raise HTTPException(428, "Загрузите текущий баланс перед прогоном.")
        result = invoke(request.app.state.store.trial_balance, parse_balance(values), seconds, hero_id, revision)
        if result is None:
            raise HTTPException(412, "Параметры уже изменены. Обновите их перед прогоном.")
        return result

    @app.post("/api/admin/balance/restore/{entry_id}", dependencies=[Depends(require_admin)])
    def restore_balance(entry_id: int, request: Request, response: Response):
        revision = request.headers.get("if-match")
        if not revision:
            raise HTTPException(428, "Загрузите текущий баланс перед откатом.")
        store = request.app.state.store
        try:
            balance = store.restore_balance(entry_id, revision)
        except KeyError:
            raise HTTPException(404, "Изменение баланса не найдено.") from None
        if balance is None:
            raise HTTPException(412, "Параметры уже изменены. Обновите журнал перед откатом.")
        response.headers["ETag"] = balance.revision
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
        return {"heroes": request.app.state.store.list_heroes(), "fortress_demo_enabled": fortress_demo_enabled}

    if fortress_demo_enabled:
        @app.post("/api/admin/heroes/{hero_id}/demo/fortress", dependencies=[Depends(require_admin)])
        def admin_fortress_demo(hero_id: str, command: FortressDemo, request: Request):
            if command.confirm != hero_id:
                raise HTTPException(409, "Идентификатор подтверждения не совпадает")
            invoke(request.app.state.store.prepare_fortress_demo, hero_id, audited=True)
            return {"demo": True}

    @app.delete("/api/admin/heroes/{hero_id}", dependencies=[Depends(require_admin)])
    def admin_delete_hero(hero_id: str, request: Request):
        invoke(request.app.state.store.delete_hero, hero_id, audited=True)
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
            age = snapshot["tick"] - event["tick"]
            if age >= 12 / TICK_SECONDS:
                break
            if event["kind"] == "arrived" and age < 1 / TICK_SECONDS:
                continue
            details = event["details"]
            if quiet_gear_event(event["kind"], details):
                continue
            reaction = details.get("_reaction")
            if reaction and not details.get("speech") and reaction_is_nearby(snapshot, reaction):
                yield event

    def recent_reaction(snapshot, seq=None):
        sign = snapshot.get("sign_speech")
        if sign and seq in (None, sign["seq"]):
            return {**sign, "speaker": snapshot["name"], "location": snapshot["location"], "transient": True}
        for event in reversed(snapshot["events"]):
            if snapshot["tick"] - event["tick"] >= 8 / TICK_SECONDS:
                break
            if event["kind"] == "loot" and event["details"].get("showcase") and seq in (None, event["seq"]):
                reaction = event["details"].get("_reaction")
                if reaction and reaction_is_nearby(snapshot, reaction):
                    return {"npc": reaction["actor"], "speaker": snapshot["name"], "line": reaction["line"],
                            **npc_identity(reaction["actor"]), "seq": event["seq"],
                            "location": snapshot["location"], "transient": True}
            if event["kind"] in {"status_applied", "life_response"} and seq in (None, event["seq"]):
                if speech := event["details"].get("speech"):
                    return {**speech, "speaker": snapshot["name"], "seq": event["seq"],
                            "location": snapshot["location"], "transient": True}
        for event in nearby_reactions(snapshot):
            if seq is not None and event["seq"] != seq:
                continue
            speech = saved_generated_speech(event)
            if speech is None and event["kind"] == "weather_remark":
                reaction = event["details"]["_reaction"]
                speech = {"npc": reaction["actor"], "speaker": snapshot["name"], "line": reaction["line"]}
            if speech:
                return {**speech, **npc_identity(speech["npc"]), "seq": event["seq"],
                        "location": snapshot["location"], "transient": True}
        return None

    def recent_speech(events, actor, before):
        lines = (saved_generated_speech(event) for event in reversed(events) if event["seq"] < before)
        return tuple(line["line"] for line in lines if line and line["npc"] == actor)[:4]

    def with_journal(request, owner, snapshot, *, dialogue_seq=None, dialogue_line=None, visible=False):
        journal = request.app.state.journal
        world_id = _owner_key(owner)
        conversation = snapshot["conversation"]
        snapshot["reaction"] = None
        snapshot["trade_receipt"] = _recent_trade_receipt(snapshot)
        if conversation:
            event = next((event for event in reversed(snapshot["events"]) if event["seq"] == conversation["seq"]), None)
            if items := _dialogue_trade_items(event):
                conversation["trade_items"] = items
            if dialogue_seq == conversation["seq"] and dialogue_line:
                journal.use_dialogue(conversation, world_id, dialogue_line, event)
            line = journal.dialogue(conversation, event, world_id, generate=visible,
                                    recent_lines=recent_speech(snapshot["events"], conversation["npc"], conversation["seq"]))
            if line:
                conversation["line"] = line
                if thread := conversation.get("thread"):
                    for turn in thread["turns"]:
                        if turn["seq"] == conversation["seq"]:
                            turn["line"] = line
            conversation["pending"] = not line and journal.pending(world_id, conversation["seq"])
            conversation.pop("_voice", None)
            conversation.pop("_thread_context", None)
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
        events = []
        for event in snapshot["events"]:
            try:
                if not any(event["details"].get(key) for key in ("speech", "_reaction", "silent_turn_in", "_silent_arrival")):
                    journal.offer(event, world_id, generate=visible and snapshot["tick"] - event["tick"] < 12 / TICK_SECONDS)
                reaction = event["details"].get("_reaction")
                if reaction and not event["details"].get("speech") and not reaction_is_nearby(snapshot, reaction):
                    event["speech_nearby"] = False
                present_journal_event(journal, event, world_id, snapshot["name"])
            except Exception:
                LOG.exception("Не удалось оформить событие %s", event["seq"])
                continue
            events.append(event)
        snapshot["events"] = events
        recent = {event["seq"]: event for event in events}
        for index, event in enumerate(snapshot["party_interactions"]):
            members = ", ".join(event["details"]["members"]) if event["kind"] == "party_formed" else event["details"]["companion"]
            label = "Группа собралась" if event["kind"] == "party_formed" else "Совместный поход"
            snapshot["party_interactions"][index] = {"seq": event["seq"], "tick": event["tick"],
                                                       "text": f"{label} · {members}"}
        feed = []
        for event in snapshot.get("feed", ()):
            loot = event.pop("loot_summary", ())
            if decorated := recent.get(event["seq"]):
                event = decorated.copy()
            else:
                try:
                    present_journal_event(journal, event, world_id, snapshot["name"])
                except Exception:
                    LOG.exception("Не удалось оформить событие ленты %s", event["seq"])
                    continue
            if escapees := event["details"].get("escaped"):
                event["text"] = "Герой отступил." if "hero" in escapees else "Противник сбежал."
            for item in loot:
                pickup = {"kind": "loot", "seq": event["seq"], "details": item}
                event["items"] = [*event["items"], *journal_items(pickup)]
            feed.append(event)
        snapshot["feed"] = feed
        return snapshot

    def present_journal_event(journal, event, world_id, hero_name):
        event.update(journal.entry(event, world_id, hero_name=hero_name))
        if event.get("route_text"):
            event["text"] = event.pop("route_text")
        for private in ("_voice", "_reaction", "_generated_speech", "_selected_narration", "_sign_activity",
                        "_silent_arrival"):
            event["details"].pop(private, None)

    @app.get("/")
    async def landing():
        return FileResponse(STATIC / "landing.html")

    @app.get("/landing.css")
    async def landing_stylesheet():
        return FileResponse(STATIC / "landing.css", media_type="text/css")

    @app.get("/play")
    async def index():
        return FileResponse(STATIC / "index.html")

    @app.get("/sound/{name}")
    async def sound(name: Literal["hit", "heal", "lightning", "tavern_loop"]):
        audio = Path(__file__).resolve().parents[1] / "godot" / "assets" / f"{name}.wav"
        return FileResponse(audio, media_type="audio/wav")

    @app.post("/api/dialogue/audio")
    def dialogue_audio(command: DialogueSpeech, request: Request, hero_owner: str | None = Depends(resolve_owner)):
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
            if not conversation:
                raise HTTPException(404)
            authored = event["details"]["_reaction"]["line"] if event and event["kind"] == "weather_remark" else None
            if command.line not in (conversation["line"], authored):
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
            cue = dialogue_tone_key(event["kind"], event["details"]) if event else None
            audio = speech.synthesize(actor, command.line, event_kind=cue)
        except TimeoutError:
            raise HTTPException(503) from None
        except Exception:
            LOG.exception("Ошибка синтеза реплики NPC %s", conversation["npc"])
            raise HTTPException(503) from None
        return Response(audio, media_type="audio/ogg")

    @app.get("/fonts/PTSerif-Bold.ttf")
    async def heading_font():
        return FileResponse(STATIC / "fonts" / "PTSerif-Bold.ttf", media_type="font/ttf")

    @app.get("/play.js")
    async def javascript():
        return FileResponse(STATIC / "play.js", media_type="application/javascript")

    @app.get("/i18n.js")
    async def localization():
        return FileResponse(STATIC / "i18n.js", media_type="application/javascript")

    @app.get("/god-onboarding.js")
    async def god_onboarding():
        return FileResponse(STATIC / "god-onboarding.js", media_type="application/javascript")

    @app.get("/play.css")
    async def stylesheet():
        return FileResponse(STATIC / "play.css", media_type="text/css")

    @app.get("/api/version")
    async def version():
        return {"game_version": GAME_VERSION, "client_version": CLIENT_VERSION}

    def require_accounts(request):
        if (accounts := request.app.state.accounts) is None:
            raise HTTPException(404)
        return accounts

    def account_view(request, account):
        return {"enabled": request.app.state.accounts is not None, "authenticated": account is not None,
                "god": {"id": account.id, "name": account.god_name} if account and account.god_name else None,
                "has_hero": bool(account and request.app.state.store.has_hero(account.owner_token))}

    @app.get("/api/auth/session")
    def account_session(request: Request):
        return account_view(request, current_account(request))

    @app.post("/api/auth/otp", status_code=204)
    def request_otp(command: EmailCodeRequest, request: Request):
        accounts = require_accounts(request)
        try:
            accounts.request_code(command.email)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        except OSError:
            LOG.warning("OTP delivery failed")
            raise HTTPException(503, "Email delivery is temporarily unavailable") from None

    @app.post("/api/auth/verify")
    def verify_otp(command: EmailCodeVerification, request: Request, response: Response):
        accounts = require_accounts(request)
        try:
            verified = accounts.verify(command.email, command.code)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        if verified is None:
            raise HTTPException(401, "The code is invalid or expired")
        account, token = verified
        response.set_cookie(ACCOUNT_COOKIE, token, httponly=True, samesite="strict",
                            secure=request.url.scheme == "https", max_age=SESSION_SECONDS)
        return account_view(request, account)

    @app.put("/api/auth/god")
    def name_god(command: GodName, request: Request):
        accounts = require_accounts(request)
        if (account := current_account(request)) is None:
            raise HTTPException(401, "Sign in to continue")
        try:
            named = accounts.name_god(account, command.name)
        except ValueError as error:
            raise HTTPException(422, str(error)) from None
        if named is None:
            raise HTTPException(409, "The name is already reserved or assigned")
        return account_view(request, named)

    @app.post("/api/auth/logout", status_code=204)
    def logout_account(request: Request, response: Response):
        require_accounts(request).logout(request.cookies.get(ACCOUNT_COOKIE))
        response.delete_cookie(ACCOUNT_COOKIE, httponly=True, samesite="strict",
                               secure=request.url.scheme == "https")

    @app.post("/api/world")
    async def create(command: CreateWorld, request: Request, response: Response,
                     hero_owner: str | None = Depends(resolve_owner)):
        store = request.app.state.store
        appearance = command.appearance.model_dump(exclude_none=True) if command.appearance else None
        account = current_account(request)
        backstory = "".join(ch for ch in command.backstory if ch.isprintable() or ch == "\n").strip()
        if not backstory:
            raise HTTPException(422, "Write or generate a backstory for your hero.")
        if account:
            owner = invoke(store.create, command.name, command.gender, appearance=appearance, backstory=backstory,
                           owner_token=account.owner_token, god_id=account.id, god_name=account.god_name,
                           account_created_at=account.created_at)
        else:
            owner = invoke(store.create, command.name, command.gender, owner=hero_owner,
                           appearance=appearance, backstory=backstory)
            response.set_cookie(COOKIE, owner, httponly=True, samesite="strict",
                                secure=request.url.scheme == "https", max_age=31536000)
        return with_journal(request, owner, invoke(store.enter if account else store.read, owner))

    async def with_edited_gazette(request, owner, snapshot):
        if not (digest := snapshot.get("digest")) or not (submit := request.app.state.submit_gazette):
            return snapshot
        world_id = _owner_key(owner)
        key = (world_id, digest["id"])
        editions = request.app.state.gazettes
        if key not in editions:
            if not (work := submit(digest, snapshot["gender"], world_id)):
                return snapshot
            editions[key] = asyncio.wrap_future(work)
            if len(editions) > NarrativeJournal.WORLD_CACHE_LIMIT:
                editions.popitem(last=False)
        editions.move_to_end(key)
        try:
            edited = await asyncio.wait_for(asyncio.shield(editions[key]), timeout=4.5)
        except TimeoutError:
            return snapshot
        return {**snapshot, "digest": edited}

    @app.get("/api/world")
    async def read(request: Request, hero_owner: str | None = Depends(resolve_owner)):
        if not hero_owner:
            raise HTTPException(404, "Мир не найден")
        store = request.app.state.store
        get_world = store.enter if request.app.state.accounts else store.read
        snapshot = with_journal(request, hero_owner, invoke(get_world, hero_owner))
        return await with_edited_gazette(request, hero_owner, snapshot)

    @app.post("/api/world/reset")
    async def reset_world(command: ResetWorld, request: Request, response: Response):
        response.delete_cookie(COOKIE, httponly=True, samesite="strict", secure=request.url.scheme == "https")
        return {"reset": True}

    @app.post("/api/world/expedition")
    async def invite_expedition(command: ExpeditionCommand, request: Request,
                                hero_owner: str | None = Depends(resolve_owner)):
        if not hero_owner:
            raise HTTPException(404, "Мир не найден")
        result = invoke(request.app.state.store.invite_expedition, hero_owner, command.partner_id)
        return with_journal(request, hero_owner, result)

    @app.post("/api/world/arena")
    async def call_arena(command: ArenaCall, request: Request, hero_owner: str | None = Depends(resolve_owner)):
        if not hero_owner:
            raise HTTPException(404, "Мир не найден")
        result = invoke(request.app.state.store.call_arena, hero_owner, command.request_id)
        return with_journal(request, hero_owner, result)

    @app.get("/api/honor/{actor}")
    async def read_honor_participant(actor: str, request: Request, previous: bool = False,
                                     hero_owner: str | None = Depends(resolve_owner)):
        if not hero_owner:
            raise HTTPException(404, "Мир не найден")
        profile = invoke(request.app.state.store.honor_participant, hero_owner, actor, previous=previous)
        if profile is None:
            raise HTTPException(404, "Участник не найден")
        return profile

    @app.get("/api/journal")
    async def read_journal(request: Request, before: Annotated[int | None, Query(ge=1)] = None,
                           party: Annotated[int | None, Query(ge=1)] = None,
                           hero_owner: str | None = Depends(resolve_owner)):
        if not hero_owner:
            raise HTTPException(404, "Мир не найден")
        page = invoke(request.app.state.store.journal_page, hero_owner, before, party=party)
        world_id = _owner_key(hero_owner)
        for event in page["events"]:
            present_journal_event(request.app.state.journal, event, world_id, page["name"])
        del page["name"]
        return page

    @app.post("/api/world/postcard")
    async def upload_postcard(command: PostcardUpload, request: Request, hero_owner: str | None = Depends(resolve_owner)):
        if not hero_owner:
            raise HTTPException(404)
        try:
            image = b64decode(command.image, validate=True)
        except (Base64Error, ValueError):
            raise HTTPException(422, "Повреждена открытка") from None
        if not image.startswith(b"\xff\xd8\xff") or not image.endswith(b"\xff\xd9"):
            raise HTTPException(422, "Повреждена открытка")
        if not invoke(request.app.state.store.save_postcard, hero_owner, command.seq, command.image):
            raise HTTPException(404)
        return {"saved": True}

    @app.get("/api/world/postcard/{seq}")
    async def view_postcard(seq: int, request: Request, hero_owner: str | None = Depends(resolve_owner)):
        if not hero_owner or not (image := invoke(request.app.state.store.read_postcard, hero_owner, seq)):
            raise HTTPException(404)
        return Response(b64decode(image), media_type="image/jpeg", headers={"Cache-Control": "private, no-store"})

    @app.post("/api/heartbeat")
    async def heartbeat(command: Heartbeat, request: Request, hero_owner: str | None = Depends(resolve_owner)):
        if not hero_owner:
            raise HTTPException(404, "Мир не найден")
        result = invoke(request.app.state.store.heartbeat, hero_owner, command.tab_id, command.seq,
                        command.visible_ready, client_version=command.client_version,
                        dialogue_seq=command.dialogue_seq, dialogue_finished_seq=command.dialogue_finished_seq)
        snapshot = with_journal(request, hero_owner, result, dialogue_seq=command.dialogue_seq if command.visible_ready else None,
                                dialogue_line=command.dialogue_line, visible=command.visible_ready)
        return await with_edited_gazette(request, hero_owner, snapshot)

    @app.post("/api/intervention")
    async def intervene(command: Intervention, request: Request, hero_owner: str | None = Depends(resolve_owner)):
        if not hero_owner:
            raise HTTPException(404, "Мир не найден")
        result = invoke(request.app.state.store.intervene, hero_owner, command.kind, command.request_id)
        return with_journal(request, hero_owner, result)

    @app.post("/api/possession")
    async def possession(command: PossessionCommand, request: Request, hero_owner: str | None = Depends(resolve_owner)):
        if not hero_owner:
            raise HTTPException(404, "Мир не найден")
        result = invoke(request.app.state.store.control_possession, hero_owner, command.tab_id, command.control_id,
                        command.action, command.impulse, command.request_id)
        return with_journal(request, hero_owner, result)

    @app.get("/api/spellbook")
    def spellbook():
        return {specialization: [asdict(spell) for spell in spells] for specialization, spells in SPELLBOOKS.items()}

    return app


app = create_app()
