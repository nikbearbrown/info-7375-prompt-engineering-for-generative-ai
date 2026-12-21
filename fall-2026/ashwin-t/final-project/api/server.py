"""A GET-only HTTP server over ``api.reader``.  Standard library only.

    python3 -m api.server [--port 8787] [--host 127.0.0.1]

Three properties are structural rather than conventional, because a browser
pointed at an evidence tree is exactly the kind of convenience that quietly
becomes a write path:

* **Only GET and HEAD are routed.**  ``do_POST`` and friends are not defined
  as guarded handlers -- they are defined as a single refusal that runs before
  any routing, so adding a route cannot accidentally add a verb.
* **It binds a loopback address.**  ``--host`` accepts ``127.0.0.1``,
  ``localhost`` and ``::1`` and refuses anything else, including ``0.0.0.0``.
  Serving preserved evidence to the local network is a threat model this
  project never reasoned about, and the place to say no is here, not in a
  README.
* **Nothing it imports can write.**  See ``api/__init__.py``;
  ``tests/test_api.py`` asserts it by inspecting this module's namespace.

CORS is allowed from the Vite dev origin only, so the client can run on 5173
during development without the adapter answering arbitrary pages.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Dict, List, Optional, Pattern, Tuple
from urllib.parse import unquote, urlparse

from api import API_VERSION, reader

DEFAULT_PORT = 8787
DEFAULT_HOST = "127.0.0.1"

#: The only hosts this will bind.  Not a warning, a refusal.
LOOPBACK = {"127.0.0.1", "localhost", "::1"}

#: Dev-server origins allowed to read the adapter cross-origin.
ALLOWED_ORIGINS = {
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:4173",
    "http://127.0.0.1:4173",
}

_ID = r"([A-Za-z0-9][A-Za-z0-9._:-]*)"


class Route:
    def __init__(self, pattern: str, handler: Callable[..., Any]):
        self.pattern: Pattern[str] = re.compile("^" + pattern + "$")
        self.handler = handler


def _routes(root: Any) -> List[Route]:
    return [
        Route(r"/api/health", lambda: _health(root)),
        Route(r"/api/overview", lambda: reader.overview(root)),
        Route(r"/api/scenarios", lambda: {"scenarios": reader.catalogue(root)}),
        Route(r"/api/runs", lambda: {"runs": reader.list_runs(root)}),
        Route(r"/api/runs/" + _ID, lambda run_id: reader.run_detail(run_id, root)),
        Route(r"/api/runs/" + _ID + r"/steps", lambda run_id: reader.run_steps(run_id, root)),
        Route(
            r"/api/runs/" + _ID + r"/evidence",
            lambda run_id: reader.run_evidence(run_id, root),
        ),
        Route(
            r"/api/runs/" + _ID + r"/evidence/" + _ID,
            lambda run_id, evidence_id: reader.resolve_evidence(run_id, evidence_id, root),
        ),
        Route(r"/api/runs/" + _ID + r"/gate", lambda run_id: reader.gate_state(run_id, root)),
        Route(
            r"/api/runs/" + _ID + r"/controlled-failure",
            lambda run_id: reader.controlled_failure(run_id, root),
        ),
        Route(r"/api/gate-log", lambda: reader.gate_log(root)),
        Route(r"/api/approvals", lambda: reader.approvals(root)),
        Route(r"/api/evaluation", lambda: reader.evaluation(root)),
        Route(r"/api/provenance", lambda: _provenance_manifest(root)),
    ]


def _health(root: Any) -> Dict[str, Any]:
    return {
        "api_version": API_VERSION,
        "read_only": True,
        "write_endpoints": 0,
        # Home collapsed to "~": the checkout is a fact worth reporting, the
        # name of the person whose laptop it sits on is not.
        "project_root": reader.display_path(reader._root(root)),
        "runs": len(reader.run_ids(root)),
        "note": (
            "This adapter has no write path. Approval, release and the "
            "controlled failure all happen at the terminal (C-014)."
        ),
    }


def _provenance_manifest(root: Any) -> Dict[str, Any]:
    from api import provenance

    return {
        "adapters": provenance.ADAPTERS,
        "unscored_means": (
            "No person has scored it. It is not a pass, not a zero, and not a "
            "pending computation -- the three numbers in this project are never "
            "merged and two of them are human judgements (CONTRACT 3.3, 4.2)."
        ),
        "incidents_are_synthetic": (
            "Every incident here is synthetic: a fault injected from "
            "faults/catalogue.json with a known true_cause. None of them "
            "happened to anyone."
        ),
        "durations": (
            "Wall clock and model time are reported separately because they once "
            "disagreed by an hour of machine sleep (C-011)."
        ),
    }


class Handler(BaseHTTPRequestHandler):
    server_version = "tracecase-api/" + API_VERSION
    sys_version = ""

    #: Set by :func:`serve`.
    project_root: Any = None
    quiet: bool = False

    # -- the only two verbs ------------------------------------------------

    def do_GET(self) -> None:  # noqa: N802
        self._handle(write_body=True)

    def do_HEAD(self) -> None:  # noqa: N802
        self._handle(write_body=False)

    def do_OPTIONS(self) -> None:  # noqa: N802
        # Answered so a browser preflight does not look like a server fault,
        # but it advertises only the two verbs that exist.
        self.send_response(204)
        self._cors()
        self.send_header("Allow", "GET, HEAD, OPTIONS")
        self.send_header("Access-Control-Allow-Methods", "GET, HEAD, OPTIONS")
        self.end_headers()

    def _refuse_verb(self) -> None:
        self._send(
            405,
            {
                "error": "method_not_allowed",
                "detail": (
                    "This adapter is read-only and routes GET and HEAD only. "
                    "Approval, release and the controlled failure happen at the "
                    "terminal on purpose (C-014)."
                ),
            },
        )

    # Every other verb is the same refusal, defined once, before routing.
    do_POST = do_PUT = do_PATCH = do_DELETE = _refuse_verb
    do_CONNECT = do_TRACE = _refuse_verb

    # -- routing -----------------------------------------------------------

    def _handle(self, write_body: bool) -> None:
        path = unquote(urlparse(self.path).path).rstrip("/") or "/"
        if path == "/":
            self._send(200, _health(self.project_root), write_body)
            return
        for route in _routes(self.project_root):
            match = route.pattern.match(path)
            if match is None:
                continue
            try:
                payload = route.handler(*match.groups())
            except reader.NotFound as exc:
                self._send(404, {"error": "not_found", "detail": str(exc)}, write_body)
            except Exception as exc:  # noqa: BLE001
                if not self.quiet:
                    traceback.print_exc()
                self._send(
                    500,
                    {"error": type(exc).__name__, "detail": str(exc)},
                    write_body,
                )
            else:
                self._send(200, payload, write_body)
            return
        self._send(
            404,
            {
                "error": "no_route",
                "detail": "no route for %s" % path,
                "routes": [r.pattern.pattern for r in _routes(self.project_root)],
            },
            write_body,
        )

    def _cors(self) -> None:
        origin = self.headers.get("Origin")
        if origin in ALLOWED_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")

    def _send(self, status: int, payload: Any, write_body: bool = True) -> None:
        # Every response passes through here, so the home directory is
        # removed HERE rather than at each endpoint. Frozen reports quote
        # absolute paths in their own prose ("baseline directory not found:
        # /Users/<name>/.../results/baseline"), and that prose is rendered
        # into screenshots that go into a submitted report. One substitution
        # at the boundary cannot be forgotten by a new endpoint; a dozen
        # scattered ones can. The files on disk are untouched -- they are the
        # measurement record (scripts/sanitize_presentation.py).
        body = json.dumps(payload, indent=2, sort_keys=False, default=str)
        body = reader.scrub_home(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        # The point of this adapter is to show what is on disk now.
        self.send_header("Cache-Control", "no-store")
        self._cors()
        self.end_headers()
        if write_body:
            self.wfile.write(body)

    def log_message(self, fmt: str, *args: Any) -> None:
        if not self.quiet:
            sys.stderr.write("  %s %s\n" % (self.address_string(), fmt % args))


def make_server(
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    root: Any = None,
    quiet: bool = False,
) -> ThreadingHTTPServer:
    if host not in LOOPBACK:
        raise ValueError(
            "refusing to bind %r: this serves preserved evidence and binds "
            "loopback only (%s)" % (host, ", ".join(sorted(LOOPBACK)))
        )
    handler = type(
        "BoundHandler",
        (Handler,),
        {"project_root": root, "quiet": quiet},
    )
    return ThreadingHTTPServer((host, port), handler)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python3 -m api.server",
        description="Read-only HTTP view of the TraceCase evidence tree (C-014).",
    )
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--root", default=None)
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    try:
        httpd = make_server(args.host, args.port, args.root, args.quiet)
    except ValueError as exc:
        sys.stderr.write("api.server: %s\n" % exc)
        return 2
    except OSError as exc:
        sys.stderr.write("api.server: cannot bind %s:%d: %s\n" % (args.host, args.port, exc))
        return 1

    root = reader._root(args.root)
    sys.stderr.write(
        "tracecase api %s  http://%s:%d\n"
        "  root      %s\n"
        "  runs      %d\n"
        "  read-only, GET and HEAD only, loopback only\n"
        % (API_VERSION, args.host, args.port, root, len(reader.run_ids(args.root)))
    )
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        sys.stderr.write("\nstopped\n")
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
