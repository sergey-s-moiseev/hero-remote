import asyncio
from contextlib import closing
import json
import os
import unittest
from logging import INFO, LogRecord
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from hero_remote.arena import ARENA_SEARCH_TICKS
from hero_remote.game_server import _log_http_request, accepted_encodings, create_app
from hero_remote.inventory import ITEM_NAMES
from hero_remote.narrative import NarrativeJournal
from hero_remote.session import CLIENT_VERSION, SessionStore


def asgi_request(app, method, path, body=None, headers=()):
    """Минимальный ASGI-прогон запроса без TestClient (httpx не установлен)."""
    path, _, query = path.partition("?")
    raw = b"" if body is None else json.dumps(body).encode()
    raw_headers = [(key.encode(), value.encode()) for key, value in headers]
    if body is not None:
        raw_headers.append((b"content-type", b"application/json"))
        raw_headers.append((b"content-length", str(len(raw)).encode()))

    async def main():
        scope = {"type": "http", "asgi": {"version": "3.0", "spec_version": "2.3"},
                 "http_version": "1.1", "method": method, "scheme": "http",
                 "path": path, "raw_path": path.encode(), "query_string": query.encode(),
                 "root_path": "", "headers": raw_headers, "client": ("test", 1234),
                 "server": ("testserver", 80)}
        messages = []

        sent_request = False
        response_complete = asyncio.Event()

        async def receive():
            nonlocal sent_request
            if sent_request:
                await response_complete.wait()
                return {"type": "http.disconnect"}
            sent_request = True
            return {"type": "http.request", "body": raw, "more_body": False}

        async def send(message):
            messages.append(message)
            if message["type"] == "http.response.body" and not message.get("more_body"):
                response_complete.set()

        await app(scope, receive, send)
        start = next(message for message in messages if message["type"] == "http.response.start")
        payload = b"".join(message.get("body", b"") for message in messages
                           if message["type"] == "http.response.body")
        return start["status"], {key.decode(): value.decode() for key, value in start["headers"]}, payload

    return asyncio.run(main())


def asgi_get(app, path):
    status, headers, _ = asgi_request(app, "GET", path)
    return status, headers


class LandingTests(unittest.TestCase):
    def test_root_is_public_and_play_links_to_the_existing_game_shell(self):
        with TemporaryDirectory() as folder:
            app = create_app(Path(folder) / "worlds.sqlite")
            status, _, landing = asgi_request(app, "GET", "/")
            self.assertEqual(status, 200)
            self.assertIn(b'href="/play"', landing)
            self.assertNotIn(b'id="auth-gate"', landing)
            self.assertIn(b"/blob/main/LICENSE", landing)
            status, _, play = asgi_request(app, "GET", "/play?lang=en")
            self.assertEqual(status, 200)
            self.assertIn(b'id="auth-gate"', play)
            self.assertIn(b'id="game"', play)
            status, headers = asgi_get(app, "/landing.css")
            self.assertEqual(status, 200)
            self.assertIn("text/css", headers["content-type"])
            status, _, license_text = asgi_request(app, "GET", "/license")
            self.assertEqual(status, 200)
            self.assertIn(b"The Wayward Noncommercial License", license_text)


class AccessLogTests(unittest.TestCase):
    def test_keeps_failed_polls_and_nonroutine_requests(self):
        for method, target, status, expected in (
                ("GET", "/health", 200, False),
                ("POST", "/api/heartbeat", 200, False),
                ("GET", "/health", 503, True),
                ("POST", "/api/heartbeat", 422, True),
                ("GET", "/api/version", 200, True)):
            with self.subTest(method=method, target=target, status=status):
                record = LogRecord("uvicorn.access", INFO, "", 0, '%s - "%s %s HTTP/%s" %d',
                                   ("localhost", method, target, "1.1", status), None)
                self.assertEqual(_log_http_request(record), expected)


class AcceptEncodingTests(unittest.TestCase):
    def test_token_is_accepted_only_with_positive_quality(self):
        self.assertEqual(accepted_encodings("gzip"), {"gzip"})
        self.assertEqual(accepted_encodings("gzip;q=0.5"), {"gzip"})
        self.assertEqual(accepted_encodings("gzip;q=1.0"), {"gzip"})
        self.assertEqual(accepted_encodings("gzip;q=0"), set())
        self.assertEqual(accepted_encodings("gzip;q=0.0"), set())
        self.assertEqual(accepted_encodings("gzip;q=0.00"), set())
        self.assertEqual(accepted_encodings(""), set())
        self.assertEqual(accepted_encodings("br, gzip;q=0"), {"br"})
        self.assertEqual(accepted_encodings("GZip ; q=0.7"), {"gzip"})
        self.assertEqual(accepted_encodings("*;q=0.1"), {"*"})
        self.assertEqual(accepted_encodings("identity;q=0.5, *;q=0"), {"identity"})

    def test_wasm_gzip_follows_negotiated_quality(self):
        app = create_app()
        endpoint = next(route.endpoint for route in app.routes if route.path.endswith("/index.wasm"))

        def fetch(header):
            headers = {} if header is None else {"accept-encoding": header}
            return asyncio.run(endpoint(SimpleNamespace(headers=headers)))

        response = fetch("gzip")
        self.assertEqual(response.headers["Content-Encoding"], "gzip")
        self.assertTrue(str(response.path).endswith(".wasm.gz"))
        response = fetch("gzip;q=0.5")
        self.assertEqual(response.headers["Content-Encoding"], "gzip")
        for header in (None, "gzip;q=0", "gzip;q=0.0", "br"):
            response = fetch(header)
            self.assertNotIn("Content-Encoding", response.headers, header)
            self.assertTrue(str(response.path).endswith(".wasm"), header)


class ProviderStartupTests(unittest.TestCase):
    def test_zero_impulse_budget_disables_the_optional_provider(self):
        async def start():
            with TemporaryDirectory() as directory:
                path = Path(directory)
                with (patch.dict(os.environ, {"HERO_REMOTE_JEV_IMPULSE_BUDGET_USD": "0"}, clear=True),
                      patch("hero_remote.game_server.SILERO_MODEL", path / "no-voice-model"),
                      patch("hero_remote.game_server.load_credential", return_value="configured") as credential):
                    app = create_app(path / "worlds.sqlite3")
                    async with app.router.lifespan_context(app):
                        self.assertIsNone(app.state.store._submit_impulse)
                    credential.assert_not_called()
        asyncio.run(start())


class PossessionApiTests(unittest.TestCase):
    def test_hunt_ends_possession_and_preserves_live_updates(self):
        with (TemporaryDirectory() as directory,
              closing(SessionStore(Path(directory) / "worlds.sqlite3", clock=lambda: 100.0)) as store):
            owner = store.create("Илья", "male", 42)
            app = create_app()
            app.state.store = store
            app.state.journal = NarrativeJournal()
            headers = (("cookie", f"hero_owner={owner}"),)
            heartbeat = {"tab_id": "tab", "seq": 1, "visible_ready": True, "client_version": CLIENT_VERSION}
            self.assertEqual(asgi_request(app, "POST", "/api/heartbeat", heartbeat, headers)[0], 200)
            campaign = next(iter(store._sessions.values())).campaign
            campaign.location = "forest"
            campaign._start_combat("forest", 100.0)
            control = {"tab_id": "tab", "control_id": "control", "action": "start"}
            self.assertEqual(asgi_request(app, "POST", "/api/possession", control, headers)[0], 200)
            hunt = {**control, "action": "impulse", "impulse": "hunt", "request_id": "hunt"}
            status, _, result = asgi_request(app, "POST", "/api/possession", hunt, headers)
            self.assertEqual(status, 200)
            state = json.loads(result)
            event = next(event for event in state["feed"] if event["kind"] == "possession_ended")
            self.assertEqual(event["details"]["reason"], "hunt")
            self.assertIn("Вселение закончилось.", event["text"])
            self.assertIsNone(campaign.possession.active)
            self.assertEqual(asgi_request(app, "POST", "/api/heartbeat", {**heartbeat, "seq": 2}, headers)[0], 200)


class ArenaApiTests(unittest.TestCase):
    def test_refused_call_keeps_resources_and_eligible_call_starts_the_duel(self):
        with (TemporaryDirectory() as directory,
              closing(SessionStore(Path(directory) / "worlds.sqlite3", clock=lambda: 100.0)) as store):
            owner = store.create("Илья", "male", 42)
            store.heartbeat(owner, "tab", 1, True)
            campaign = next(iter(store._sessions.values())).campaign
            campaign.location = "market"
            campaign.world.prana = 74.5
            trust = campaign.minds["hero"].trust
            app = create_app()
            app.state.store = store
            app.state.journal = NarrativeJournal()
            headers = (("cookie", f"hero_owner={owner}"),)

            def call(request_id):
                status, _, payload = asgi_request(app, "POST", "/api/world/arena", {"request_id": request_id}, headers)
                self.assertEqual(status, 200)
                return json.loads(payload)

            denied = call("low-prana")
            self.assertIsNone(denied["arena_call"])
            self.assertEqual(denied["arena_block"], "Нужно 75 праны")
            self.assertEqual(denied["arena_prana_cost"], 75)
            self.assertEqual((denied["prana"], denied["divine_trust"]), (74.5, trust))
            self.assertEqual(denied["location"], "market")
            campaign.world.prana = 75
            campaign.minds["hero"].trust = 14
            approved = call("ready")
            self.assertEqual(approved["arena_call"]["kind"], "arena_called")
            self.assertEqual(approved["arena"]["phase"], "search")
            self.assertEqual(approved["location"], "market")
            self.assertEqual(approved["arena_transfer_tick"], approved["tick"] + ARENA_SEARCH_TICKS)
            self.assertEqual((approved["prana"], approved["divine_trust"]), (0, 0))
            self.assertEqual(call("ready")["arena_call"], approved["arena_call"])


class TradeDialogueTests(unittest.TestCase):
    def test_receipt_only_appears_for_an_actual_purchase_and_expires(self):
        with (TemporaryDirectory() as directory,
              closing(SessionStore(Path(directory) / "worlds.sqlite3", clock=lambda: 100.0)) as store):
            owner = store.create("Илья", "male", 42)
            campaign = next(iter(store._sessions.values())).campaign
            app = create_app()
            app.state.store = store
            app.state.journal = NarrativeJournal()
            headers = (("cookie", f"hero_owner={owner}"),)

            def snapshot():
                status, _, payload = asgi_request(app, "GET", "/api/world", headers=headers)
                self.assertEqual(status, 200)
                return json.loads(payload)

            campaign.location = "tavern"
            self.assertIsNone(snapshot()["trade_receipt"])
            purchase = campaign.world.record("tonic_bought", "hero", item="clear_head", seller="innkeeper",
                                             price=9, location="tavern")
            receipt = snapshot()["trade_receipt"]
            self.assertEqual((receipt["seq"], receipt["speaker_name"]), (purchase.seq, "Агата"))
            item, = receipt["trade_items"]
            self.assertEqual((item["item"], item["operation"], item["price"]), ("clear_head", "buy", 9))
            campaign.world.tick += 20
            self.assertIsNone(snapshot()["trade_receipt"])

    def test_trade_cards_use_actual_prices_without_recipe_prose(self):
        item = "kettle.blunt.guild.1"
        with (TemporaryDirectory() as directory,
              closing(SessionStore(Path(directory) / "worlds.sqlite3", clock=lambda: 100.0)) as store):
            owner = store.create("Илья", "male", 42)
            campaign = next(iter(store._sessions.values())).campaign
            app = create_app()
            app.state.store = store
            app.state.journal = NarrativeJournal()
            headers = (("cookie", f"hero_owner={owner}"),)
            stock = {"item": item, "rarity": "green"}
            for operation, kind, details, price, restored in (
                    ("repair", "gear_repaired", {"items": [{**stock, "cost": 3, "restored": 6}],
                                                "cost": 3, "restored": 6}, 3, 6),
                    ("sell", "smith_trade", {"action": "sell_gear", "items": [{**stock, "price": 8}],
                                             "price": 8, "gold": 28}, 8, None),
                    ("buy", "smith_trade", {"action": "upgrade_weapon", **stock, "price": 14, "gold": 14}, 14, None),
                    ("buy", "smith_trade", {"action": "upgrade_weapon", **stock, "gold": 14}, None, None)):
                with self.subTest(operation=operation, price=price):
                    event = campaign.world.record(kind, "hero", **details)
                    conversation = {"npc": "blacksmith", "speaker": "Семён", "line": "Готово.",
                                    "seq": event.seq, "location": "smithy"}
                    with patch.object(campaign, "_conversation", return_value=conversation):
                        status, _, payload = asgi_request(app, "GET", "/api/world", headers=headers)
                    self.assertEqual(status, 200)
                    snapshot = json.loads(payload)
                    cards = snapshot["conversation"].get("trade_items", [])
                    original = next(row for row in snapshot["events"] if row["seq"] == event.seq)
                    self.assertEqual(original["items"][0]["name"], ITEM_NAMES[item])
                    if price is None:
                        self.assertFalse(cards)
                        continue
                    card, = cards
                    self.assertEqual((card["operation"], card["price"], card["restored"]), (operation, price, restored))
                    self.assertEqual(card["name"], ITEM_NAMES[item])
                    self.assertEqual(card["shape"], "kettle")
                    self.assertTrue(card["damage"])
                    self.assertFalse({"origin", "origin_name", "caption", "rule_text", "scars"} & card.keys())


class CacheControlTests(unittest.TestCase):
    def test_api_is_not_stored_while_versioned_scene_and_static_are_cached(self):
        app = create_app()
        status, headers = asgi_get(app, "/api/version")
        self.assertEqual(status, 200)
        self.assertEqual(headers["cache-control"], "no-store")
        self.assertEqual(headers["cross-origin-opener-policy"], "same-origin")
        self.assertEqual(headers["cross-origin-embedder-policy"], "require-corp")

        status, headers = asgi_get(app, "/")
        self.assertEqual(status, 200)
        self.assertEqual(headers["cache-control"], "no-store")

        status, headers = asgi_get(app, f"/scene/v{CLIENT_VERSION}/index.js")
        self.assertEqual(status, 200)
        self.assertEqual(headers["cache-control"], "public, max-age=31536000, immutable")
        self.assertEqual(headers["cross-origin-opener-policy"], "same-origin")

        for path in ("/art/hero-female.webp", "/fonts/PTSerif-Bold.ttf", "/play.css"):
            status, headers = asgi_get(app, f"{path}?v={CLIENT_VERSION}")
            self.assertEqual(status, 200)
            self.assertEqual(headers["cache-control"], "public, max-age=31536000, immutable", path)
        status, headers = asgi_get(app, "/art/hero-female.webp")
        self.assertEqual(status, 200)
        self.assertEqual(headers["cache-control"], "public, max-age=86400")
        status, headers = asgi_get(app, f"/art/nonexistent.png?v={CLIENT_VERSION}")
        self.assertEqual(status, 404)
        self.assertEqual(headers["cache-control"], "no-store")


if __name__ == "__main__":
    unittest.main()
