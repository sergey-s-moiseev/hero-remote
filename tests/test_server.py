import asyncio
import json
import unittest
from logging import INFO, LogRecord
from types import SimpleNamespace

from hero_remote.game_server import _log_http_request, accepted_encodings, create_app
from hero_remote.session import CLIENT_VERSION


def asgi_request(app, method, path, body=None, headers=()):
    """Минимальный ASGI-прогон запроса без TestClient (httpx не установлен)."""
    raw = b"" if body is None else json.dumps(body).encode()
    raw_headers = [(key.encode(), value.encode()) for key, value in headers]
    if body is not None:
        raw_headers.append((b"content-type", b"application/json"))
        raw_headers.append((b"content-length", str(len(raw)).encode()))

    async def main():
        scope = {"type": "http", "asgi": {"version": "3.0", "spec_version": "2.3"},
                 "http_version": "1.1", "method": method, "scheme": "http",
                 "path": path, "raw_path": path.encode(), "query_string": b"",
                 "root_path": "", "headers": raw_headers, "client": ("test", 1234),
                 "server": ("testserver", 80)}
        messages = []

        sent_request = False

        async def receive():
            nonlocal sent_request
            if sent_request:
                return {"type": "http.disconnect"}
            sent_request = True
            return {"type": "http.request", "body": raw, "more_body": False}

        async def send(message):
            messages.append(message)

        await app(scope, receive, send)
        start = next(message for message in messages if message["type"] == "http.response.start")
        payload = b"".join(message.get("body", b"") for message in messages
                           if message["type"] == "http.response.body")
        return start["status"], {key.decode(): value.decode() for key, value in start["headers"]}, payload

    return asyncio.run(main())


def asgi_get(app, path):
    status, headers, _ = asgi_request(app, "GET", path)
    return status, headers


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
        self.assertEqual(headers["cache-control"], "public, max-age=3600")
        self.assertEqual(headers["cross-origin-opener-policy"], "same-origin")

        for path in ("/art/nonexistent.png", "/music/nonexistent.mp3", "/fonts/PTSerif-Bold.ttf"):
            _, headers = asgi_get(app, path)
            self.assertEqual(headers["cache-control"], "public, max-age=300", path)


if __name__ == "__main__":
    unittest.main()
