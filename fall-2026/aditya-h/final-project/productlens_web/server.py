"""HTTP server for the ProductLens web interface (standard library only).

Local by default: binds 127.0.0.1, accepts only localhost Host headers, and
takes JSON POSTs only (a cross-site form cannot send them without a CORS
preflight, which this server never grants). Live mode is off unless started
with --allow-live, and is impossible in --public mode.
"""

import json
import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from .backend import Backend, WebError

STATIC = Path(__file__).resolve().parent / "static"
MAX_BODY = 64 * 1024
LOCAL_HOSTS = ("127.0.0.1", "localhost", "[::1]")


def make_handler(backend, allowed_hosts=None):
    allowed = set(allowed_hosts or ())

    class Handler(BaseHTTPRequestHandler):
        server_version = "ProductLensWeb/1.0"

        def log_message(self, fmt, *args):  # keep the terminal quiet; errors still reach the browser
            pass

        # ---------------------------------------------------------- helpers
        def _host_ok(self):
            # Blocks DNS-rebinding pages from driving a local server. A public, mock-only demo accepts any host.
            if backend.public:
                return True
            raw = self.headers.get("Host") or ""
            host = raw[:raw.index("]") + 1] if raw.startswith("[") and "]" in raw else raw.split(":")[0]
            return host in LOCAL_HOSTS or host in allowed

        def _client(self):
            """Visitor address for the public demo's rate limit (public mode only; local mode uses the socket).
            Render serves through Cloudflare, which sets CF-Connecting-IP to the visitor's address and overwrites
            any value a client sends. X-Forwarded-For is a last resort: checked on the live site on 2026-12-20,
            a client could set its last entry freely, so it does not limit a determined visitor."""
            if backend.public:
                for name in ("CF-Connecting-IP", "True-Client-IP"):
                    v = (self.headers.get(name) or "").strip()
                    if v:
                        return v[:64]
                xff = self.headers.get("X-Forwarded-For")
                if xff:
                    return xff.split(",")[-1].strip()[:64]
            return self.client_address[0]

        def _send(self, status, body, ctype="application/json; charset=utf-8", extra=None):
            data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False, default=str).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Frame-Options", "DENY")
            if ctype.startswith("text/html"):
                self.send_header("Content-Security-Policy",
                                 "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
                                 "script-src 'self'; frame-ancestors 'none'")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def _err(self, status, message):
            self._send(status, {"error": message})

        def _body(self):
            if not (self.headers.get("Content-Type") or "").startswith("application/json"):
                raise WebError("send JSON (Content-Type: application/json)", 415)
            n = int(self.headers.get("Content-Length") or 0)
            if n > MAX_BODY:
                raise WebError("request too large", 413)
            try:
                return json.loads(self.rfile.read(n) or b"{}")
            except ValueError as exc:
                raise WebError("invalid JSON") from exc

        def _route(self, method):
            if not self._host_ok():
                return self._err(HTTPStatus.FORBIDDEN, "unexpected Host header")
            path = urlparse(self.path).path
            parts = [p for p in path.split("/") if p]
            try:
                if parts[:1] == ["api"]:
                    return self._api(method, parts[1:])
                if method != "GET":
                    return self._err(HTTPStatus.METHOD_NOT_ALLOWED, "method not allowed")
                return self._static(path)
            except WebError as exc:
                return self._err(exc.status, str(exc))
            except Exception as exc:  # noqa: BLE001 - shown to the operator rather than hidden
                return self._err(HTTPStatus.INTERNAL_SERVER_ERROR, f"{type(exc).__name__}: {exc}")

        def _static(self, path):
            name = "index.html" if path in ("/", "/index.html") else path.lstrip("/")
            f = (STATIC / name).resolve()
            if not f.is_relative_to(STATIC) or not f.is_file():
                return self._err(HTTPStatus.NOT_FOUND, "not found")
            ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
            if ctype.startswith("text/") or ctype.endswith("javascript"):
                ctype += "; charset=utf-8"
            return self._send(HTTPStatus.OK, f.read_bytes(), ctype)

        # ---------------------------------------------------------- API
        def _api(self, method, p):
            b = backend
            if method == "GET" and p == ["config"]:
                return self._send(200, {"allow_live": b.allow_live, "public": b.public, **b.constants()})
            if method == "GET" and p == ["scenarios"]:
                return self._send(200, b.scenarios())
            if method == "GET" and p == ["runs"]:
                return self._send(200, b.list_runs())
            if method == "POST" and p == ["runs"]:
                body = self._body()
                return self._send(201, b.start_run(body.get("scenario"), body.get("mode", "mock"),
                                                   body.get("plant") or None, body.get("live_confirm"),
                                                   client=self._client()))
            if len(p) >= 2 and p[0] == "runs":
                rid = p[1]
                if method == "GET" and len(p) == 2:
                    return self._send(200, b.view(rid))
                if method == "POST" and p[2:] == ["gate"]:
                    body = self._body()
                    try:
                        gate = int(body.get("gate"))
                    except (TypeError, ValueError) as exc:
                        raise WebError("gate must be 1 or 2") from exc
                    return self._send(202, b.decide(rid, gate, body.get("decision"), body.get("operator", ""),
                                                    body.get("seen", ""), body.get("reason", ""), body.get("live_confirm")))
                if method == "POST" and p[2:] == ["verify"]:
                    return self._send(200, b.verify(rid))
                if method == "GET" and len(p) == 4 and p[2] == "export":
                    data, ctype = b.export_file(rid, p[3])
                    disp = "inline" if p[3].endswith(".html") else f'attachment; filename="{rid}-{p[3]}"'
                    return self._send(200, data, ctype, {"Content-Disposition": disp})
            return self._err(HTTPStatus.NOT_FOUND, "no such API route")

        def do_GET(self):
            self._route("GET")

        def do_POST(self):
            self._route("POST")

    return Handler


def serve(host="127.0.0.1", port=8765, root=None, allow_live=False, public=False, allowed_hosts=None):
    backend = Backend(root, allow_live=allow_live, public=public)
    httpd = ThreadingHTTPServer((host, port), make_handler(backend, allowed_hosts))
    httpd.daemon_threads = True
    return httpd, backend
