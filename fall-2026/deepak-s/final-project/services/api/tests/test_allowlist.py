"""The permission allowlist (INFO 7375 final project, Dec 17, 2026).

Contract: packet/plan.md, "Contract 3: the permission allowlist". One table of allowed
(caller, model id, endpoint) in app/meta/permissions.py, checked inside LiveCaller before the
budget check and before anything is sent. An unlisted call raises PermissionRefusedError and
writes one log line naming the caller, the model id and the endpoint (no key, no headers, no
body): nothing sent, no ledger line, the call cap unused. A job fails as stage_failed with the
same detail in its error message; a request gets the server's 500, whose body says only that
the request failed. Mock replay goes through the same LiveCaller, so it is refused offline too.

The first six test functions (nine cases) were written before the implementation (commit
5a44735), marked xfail(strict=True) there; the implementation commit removed the mark. The
tests that pass on the code before it, a0fc964 (every row goes ahead, every product call site
sends a listed pair, one way in), came with the implementation commit, unmarked
(packet/plan.md, Contract 3).
The transports are httpx.MockTransport or the ReplayTransport, so nothing here reaches the
network.
"""

import asyncio
import io
import logging
import wave
from pathlib import Path
from typing import Any

import httpx
import pytest

from app.meta.live import Ledger, LiveCaller, WorstCase
from tests.test_budget_stop import BUDGET, RULES, Counting, caller, lines
from tests.test_live_ledger import KEY

MODELS = RULES.meta.models
SPARK, SAM, VOICE = MODELS.spark, MODELS.sam, MODELS.voice
CHAT, RESPONSES, TRANSCRIBE = "/chat/completions", "/responses", "/asr/transcribe"
REFUSED = "PermissionRefusedError"
GATE_LOG = "app.meta.permissions"  # the logger of the one refusal line
BODY_MARKER = "allowlist-test-body-7f3a"  # sent in every request body here; must never be logged

PRODUCT = {
    ("s1", SPARK, CHAT),
    ("s2", SAM, RESPONSES),
    ("fix", SAM, RESPONSES),
    ("ask", SPARK, CHAT),
    ("ask", VOICE, TRANSCRIBE),
}
DEV = {
    ("smoke", SPARK, CHAT),
    ("smoke", SAM, RESPONSES),
    ("smoke", VOICE, TRANSCRIBE),
    ("latency_spike", SPARK, CHAT),
    ("latency_spike", VOICE, TRANSCRIBE),
    ("s2_bakeoff", SPARK, CHAT),
    ("s2_bakeoff", SAM, RESPONSES),
    ("sam_diagnostic", SAM, RESPONSES),
}
WORST: dict[str, WorstCase] = {
    CHAT: {"output_tokens": 1000},
    RESPONSES: {"images": 1},
    TRANSCRIBE: {"audio_seconds": 2.0},
}


async def send(live: LiveCaller, who: str, model: str, path: str) -> Any:
    """One call of the (caller, model, endpoint) given, with the method that endpoint takes."""
    kw: dict[str, Any] = {
        "caller": who,
        "model": model,
        "describe": "allowlist test",
        "worst_case": WORST.get(path, {"output_tokens": 1000}),
    }
    if path == TRANSCRIBE:
        files = {"audio": ("q.wav", b"RIFF", "audio/wav"), "note": (None, BODY_MARKER)}
        return await live.post_multipart(path, files, **kw)
    body = {"model": model, "note": BODY_MARKER}
    if path == RESPONSES:
        return await live.post_sse(path, body, **kw)
    return await live.post_json(path, body, **kw)


def refusal_line(caplog: pytest.LogCaptureFixture, who: str, model: str, path: str) -> None:
    """Exactly one log line from the gate, naming the caller, the model id and the endpoint, and
    nothing in any captured log holds the key, an auth header or the request body."""
    gate = [r for r in caplog.records if r.name == GATE_LOG]
    assert len(gate) == 1, [r.getMessage() for r in gate]
    line = gate[0].getMessage()
    for part in (who, model, path):
        assert part in line, line
    everything = caplog.text
    for secret in (KEY, "Bearer", "Authorization", "authorization", BODY_MARKER):
        assert secret not in everything, secret


def test_the_table_is_the_product_calls_and_the_four_dev_tools() -> None:
    from app.meta import permissions  # noqa: PLC0415

    assert permissions.allowed(MODELS) == PRODUCT | DEV
    kinds = {(row.caller, row.kind) for row in permissions.ALLOWED}
    assert {c for c, k in kinds if k == "dev"} == {
        "smoke",
        "latency_spike",
        "s2_bakeoff",
        "sam_diagnostic",
    }
    assert {c for c, k in kinds if k == "product"} == {"s1", "s2", "fix", "ask"}


UNLISTED = {
    "unknown caller": ("stranger", SPARK, CHAT),
    "wrong model": ("s1", SAM, CHAT),
    "wrong endpoint": ("s1", SPARK, RESPONSES),
    "contributor id": ("s1", f"{SPARK}-contributor", CHAT),
}


@pytest.mark.parametrize("kind", list(UNLISTED))
def test_an_unlisted_call_is_refused_before_anything_else(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, kind: str
) -> None:
    """Refused before the budget check: with no budget left, the refusal is still the
    allowlist's, not the budget's. One log line, nothing sent, no ledger line, the call cap
    unused, nothing held."""
    caplog.set_level(logging.INFO)
    handler = Counting()
    live = caller(tmp_path, handler, spent=BUDGET)
    with pytest.raises(Exception) as err:
        asyncio.run(send(live, *UNLISTED[kind]))
    assert type(err.value).__name__ == REFUSED, repr(err.value)
    for part in UNLISTED[kind]:
        assert part in str(err.value)
    refusal_line(caplog, *UNLISTED[kind])
    assert handler.sent == 0
    assert lines(tmp_path) == []
    assert live.calls == 0
    assert live.meter.held_usd == 0


def test_ask_with_sam_is_refused(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    """Deepak's Phase 2 decision: the question path may not call SAM."""
    caplog.set_level(logging.INFO)
    handler = Counting()
    live = caller(tmp_path, handler, spent=0.0)
    with pytest.raises(Exception) as err:
        asyncio.run(send(live, "ask", SAM, RESPONSES))
    assert type(err.value).__name__ == REFUSED, repr(err.value)
    refusal_line(caplog, "ask", SAM, RESPONSES)
    assert handler.sent == 0
    assert lines(tmp_path) == []


def test_a_refused_pair_is_refused_in_mock_replay_too(caplog: pytest.LogCaptureFixture) -> None:
    """Mock mode replays through a LiveCaller on a ReplayTransport, so the table applies
    offline: ask with SAM on the heart's replay is refused before the transport is asked."""
    from app.meta.mock import MockMetaClient  # noqa: PLC0415

    caplog.set_level(logging.INFO)

    heart = "913ba16a635188097dbb235741e05e376d23cca17bdb1789aec79a1497a67ada"
    replay = MockMetaClient(RULES.meta)._replay(heart)
    assert replay is not None
    with pytest.raises(Exception) as err:
        asyncio.run(send(replay._caller, "ask", SAM, RESPONSES))
    assert type(err.value).__name__ == REFUSED, repr(err.value)
    assert replay._caller.calls == 0
    refusal_line(caplog, "ask", SAM, RESPONSES)


def test_a_refused_call_fails_its_job_as_stage_failed_with_the_detail(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """A refusal is a code error, so a job fails as stage_failed (not a Meta error code), and
    the job's error message carries the caller, the model id and the endpoint."""
    from app.meta.cache_check import make_runner  # noqa: PLC0415
    from app.meta.live_client import LiveMetaClient  # noqa: PLC0415
    from app.meta.smoke import HEART  # noqa: PLC0415
    from app.pipeline.jobs import JobOptions  # noqa: PLC0415

    class Rogue(LiveMetaClient):
        """S1 sent under a caller name the table does not hold."""

        def for_job(self) -> "Rogue":
            return self

        async def understand(self, *args: Any, **kw: Any) -> Any:
            await send(self._caller, "stranger", SPARK, CHAT)
            raise AssertionError("the unlisted call was sent")

    caplog.set_level(logging.INFO)
    handler = Counting()
    ledger = Ledger(tmp_path / "ledger.jsonl")
    live = caller(tmp_path, handler, spent=0.0)
    runner = make_runner(tmp_path, Rogue(RULES.meta, lambda: live), ledger)
    job = runner.submit(HEART.read_bytes(), 0, JobOptions())
    done = asyncio.run(runner.run(job.id))
    assert (done.status, done.stage, done.error_code) == ("failed", "s1", "stage_failed")
    for part in ("stranger", SPARK, CHAT):
        assert part in (done.error_message or ""), done.error_message
    assert handler.sent == 0
    assert lines(tmp_path) == []
    refusal_line(caplog, "stranger", SPARK, CHAT)


def test_a_refused_call_in_a_request_is_a_plain_500(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """A request gets the server's 500. Its body says only that the request failed: no caller,
    no model id, no endpoint. The detail is in the one log line."""
    from app.main import create_app  # noqa: PLC0415
    from app.meta.mock import MockMetaClient  # noqa: PLC0415
    from tests.test_ask import FID, FakeClient, asker  # noqa: PLC0415

    handler = Counting()
    live = caller(tmp_path, handler, spent=0.0)

    class Rogue(FakeClient):
        """An answer sent to SAM, which the question path may not call."""

        async def answer(self, *args: Any) -> dict[str, Any]:
            await send(live, "ask", SAM, RESPONSES)
            raise AssertionError("the unlisted call was sent")

    async def body() -> httpx.Response:
        app = create_app(data_dir=tmp_path / "app", client=MockMetaClient(RULES.meta))
        app.state.figure_service().asker = lambda: asker(Rogue({}))
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as http:
            return await http.post("/api/ask", json={"figure_id": FID, "question": "What is this?"})

    caplog.set_level(logging.INFO)
    r = asyncio.run(body())
    assert r.status_code == 500, r.text
    assert r.json() == {
        "error": {"code": "internal", "message": "Something went wrong.", "retryable": True}
    }
    for part in ('"ask"', SAM, RESPONSES, "sam", "responses"):
        assert part not in r.text, part
    assert handler.sent == 0
    refusal_line(caplog, "ask", SAM, RESPONSES)


@pytest.mark.parametrize("row", sorted(PRODUCT | DEV))
def test_every_row_goes_ahead(tmp_path: Path, row: tuple[str, str, str]) -> None:
    handler = Counting()
    live = caller(tmp_path, handler, spent=0.0)
    asyncio.run(send(live, *row))
    assert handler.sent == 1
    assert len(lines(tmp_path)) == 1


class SentError(Exception):
    """Stops a spied call once its (caller, model, endpoint) is seen."""


def test_every_product_call_site_sends_a_listed_pair(tmp_path: Path) -> None:
    from tests.test_live_client import IMAGE, LOCATE, S1, S2, SHEET, client  # noqa: PLC0415

    live, _, _ = client(tmp_path, [])
    seen: set[tuple[str, str, str]] = set()

    def spy(method: str) -> Any:
        async def record(path: str, _body: Any, **kw: Any) -> Any:
            seen.add((kw["caller"], kw["model"], path))
            raise SentError(method)

        return record

    for method in ("post_json", "post_sse", "post_multipart"):
        setattr(live._caller, method, spy(method))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"\x00\x00" * 1600)
    fid = "f" * 64
    calls = [
        live.understand(IMAGE, fid, S1, LOCATE, SHEET),
        live.segment(IMAGE, fid, "box", S2),
        live.segment_points(IMAGE, fid, "box", [([(10, 10)], [])], S2),
        live.segment_points(IMAGE, fid, "box", [([(10, 10)], [])], S2, kind="fix"),
        live.transcribe(fid, buf.getvalue(), ["box"]),
        live.answer(fid, b"png", "system", "user", {"type": "object"}, "q"),
    ]
    for call in calls:
        with pytest.raises(SentError):
            asyncio.run(call)
    assert seen == PRODUCT


APP = Path(__file__).resolve().parents[1] / "app"
GATE = "meta/live.py"
DEV_TOOLS = {
    "meta/smoke.py",
    "meta/latency_spike.py",
    "meta/s2_bakeoff.py",
    "meta/sam_diagnostic.py",
}
CALL_SITES = {GATE, "meta/live_client.py", *DEV_TOOLS}
IMPORTERS = {"meta/live_client.py", "meta/client.py", "meta/mock.py", "meta/cache_check.py"}
IMPORTERS |= {GATE, *DEV_TOOLS}


def test_one_way_in() -> None:
    """Reads every module under app/ (ast, no import). Live calls happen only in the gate's
    known callers, only they import LiveCaller, and only the gate names the Meta API host."""
    import ast  # noqa: PLC0415

    calls, imports, hosts = [], [], []
    for path in sorted(APP.rglob("*.py")):
        rel = path.relative_to(APP).as_posix()
        text = path.read_text(encoding="utf-8")
        if "api.meta.ai" in text and rel != GATE:
            hosts.append(rel)
        for node in ast.walk(ast.parse(text)):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in {"post_json", "post_sse", "post_multipart"}
                and rel not in CALL_SITES
            ):
                calls.append(f"{rel}:{node.lineno}")
            named = isinstance(node, ast.ImportFrom) and any(
                a.name == "LiveCaller" for a in node.names
            )
            if named and rel not in IMPORTERS:
                imports.append(f"{rel}:{node.lineno}")
    assert calls == [], f"live calls outside the gate's callers: {calls}"
    assert imports == [], f"LiveCaller imported outside the gate's callers: {imports}"
    assert hosts == [], f"the Meta API host named outside the gate: {hosts}"


REPO = APP.parents[2]
HOST_MARKS = ("api.meta.ai", "META_API_BASE")  # the Meta API host, and the env name of its base
GATE_FILES = {GATE, "meta/permissions.py"}
NETWORK_IMPORTS = ("requests", "urllib.request", "http.client", "aiohttp", "socket", "websocket")
HTTPX_SENDERS = {"get", "post", "put", "patch", "delete", "head", "options", "request", "stream"}
HTTPX_SENDERS |= {"Client", "AsyncClient", "HTTPTransport", "AsyncHTTPTransport"}
IN_PROCESS = {"httpx.ASGITransport", "httpx.MockTransport", "httpx.WSGITransport"}
# Pre-event spike scripts (Oct 24, 2026) that call the Meta API with their own httpx client,
# outside the gate: the stated gap in packet/action-surface-map.md. Listed by name, so any other
# module that names the Meta API host or its base fails this test.
KNOWN_DIRECT = {
    "spikes/meta_common.py",
    "spikes/spark_spike.py",
    "spikes/sam_spike.py",
    "spikes/voice_spike.py",
}


def _dotted(node: Any, names: dict[str, str]) -> str:
    """The dotted name a call goes to, through the module's import aliases."""
    import ast  # noqa: PLC0415

    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return ""
    return ".".join([names.get(node.id, node.id), *reversed(parts)])


def _imports(tree: Any, rel: str) -> tuple[dict[str, str], list[str]]:
    """The module's import aliases (local name to dotted name), and its network imports."""
    import ast  # noqa: PLC0415

    names: dict[str, str] = {}
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                top = a.name.split(".")[0]
                names[a.asname or top] = a.name if a.asname else top
                if a.name.startswith(NETWORK_IMPORTS):
                    found.append(f"{rel}:{node.lineno}: imports {a.name}")
        elif isinstance(node, ast.ImportFrom) and node.module:
            for a in node.names:
                names[a.asname or a.name] = f"{node.module}.{a.name}"
            request = node.module == "urllib" and any(a.name == "request" for a in node.names)
            if node.module.startswith(NETWORK_IMPORTS) or request:
                found.append(f"{rel}:{node.lineno}: imports from {node.module}")
    return names, found


def _senders(tree: Any, rel: str, names: dict[str, str]) -> tuple[set[int], list[str]]:
    """httpx requests and clients that are not in-process, and the nodes passed to LiveCaller
    as base_url."""
    import ast  # noqa: PLC0415

    base_urls: set[int] = set()
    found: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        target = _dotted(node.func, names)
        if target.endswith("LiveCaller"):
            base_urls |= {id(k.value) for k in node.keywords if k.arg == "base_url"}
        head, _, leaf = target.rpartition(".")
        if head == "httpx" and leaf in HTTPX_SENDERS:
            transport = next((k.value for k in node.keywords if k.arg == "transport"), None)
            local = isinstance(transport, ast.Call) and _dotted(transport.func, names) in IN_PROCESS
            if not local:
                found.append(f"{rel}:{node.lineno}: calls {target}")
    return base_urls, found


def direct_calls(rel: str, text: str) -> list[str]:
    """Each way a module under app/ could reach the Meta API without LiveCaller: a network
    library imported, an httpx request or client that is not in-process, the base URL constant
    used other than as LiveCaller's base_url, or the host or its env name in the source."""
    import ast  # noqa: PLC0415

    tree = ast.parse(text)
    names, found = _imports(tree, rel)
    base_urls, sends = _senders(tree, rel, names)
    found += sends + [f"{rel}: names {mark}" for mark in HOST_MARKS if mark in text]
    for node in ast.walk(tree):
        named = isinstance(node, ast.Name) and names.get(node.id, "").endswith("DEFAULT_BASE")
        attr = isinstance(node, ast.Attribute) and node.attr == "DEFAULT_BASE"
        if (named or attr) and id(node) not in base_urls:
            found.append(f"{rel}:{node.lineno}: uses DEFAULT_BASE outside LiveCaller(base_url=)")
    return found


def _names_host(rel: str, text: str) -> list[str]:
    return [f"{rel}: names {mark}" for mark in HOST_MARKS if mark in text]


def test_no_module_calls_the_meta_api_directly() -> None:
    """Every module under app/ but the gate (meta/live.py, meta/permissions.py) is read with ast:
    none may import a network library, open an httpx request or client that is not in-process,
    use the base URL constant other than as LiveCaller's base_url, or name the host. Every other
    tracked Python and TypeScript file in the repository, tests apart, may not name the host or
    its env name, except the listed pre-event spikes."""
    found: list[str] = []
    for path in sorted(APP.rglob("*.py")):
        rel = path.relative_to(APP).as_posix()
        if rel not in GATE_FILES:
            found += direct_calls(rel, path.read_text(encoding="utf-8"))
    for pattern in ("scripts/**/*.py", "spikes/**/*.py", "eval/**/*.py", "apps/web/**/*.py"):
        for path in sorted(REPO.glob(pattern)):
            rel = path.relative_to(REPO).as_posix()
            skip = "/." in rel or "node_modules" in rel or path.name.startswith("test_")
            if skip or rel in KNOWN_DIRECT:
                continue
            found += _names_host(rel, path.read_text(encoding="utf-8"))
    for path in sorted((REPO / "apps/web/src").rglob("*.ts*")):
        found += _names_host(path.relative_to(REPO).as_posix(), path.read_text(encoding="utf-8"))
    assert found == [], f"direct calls to the Meta API outside the gate: {found}"


def test_the_known_direct_callers_still_exist_and_still_name_the_host() -> None:
    """The exception list stays true: each listed spike exists and names the host or its base.
    When one is removed or routed through LiveCaller, this fails, and the list must shrink."""
    for rel in sorted(KNOWN_DIRECT):
        text = (REPO / rel).read_text(encoding="utf-8")
        assert any(m in text for m in HOST_MARKS), rel
