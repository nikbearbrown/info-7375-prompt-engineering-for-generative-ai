"""Agent service (M5 phase 2): POST /chat streams one answer as server-sent events (SSE).

Only the Go API calls it, on the Railway private network, with the shared token
(header X-Agent-Token). The service keeps no conversations: each request has the
earlier questions and answers as plain text (docs/m5-plan.md section 12.3).

    cd agent && AGENT_TOKEN=... uv run python -m reminx_agent.server

Events: tool, text, done, fallback, error (docs/m5-plan.md section 12.4).
Logs: one line per request, with no question text, no answer text and no IP address.
"""

from __future__ import annotations

import asyncio
import hmac
import json
import logging
import re
import socket
import sys
import threading
import time
import uuid
from datetime import date, datetime, timezone
from typing import Any, AsyncIterator, Callable

import anthropic
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response, StreamingResponse
from starlette.routing import Route

from . import config
from .fallback import claude_error_reason, find_request, plain_answer
from .chart import web_tools
from .loop import Agent
from .views import presentation, visuals
from .prompt import WEB_PROMPT
from .tools import ReminxClient

MAX_BODY_BYTES = 64 * 1024
MAX_USER_MESSAGES = 20
MAX_USER_CHARS = 2000
MAX_ASSISTANT_CHARS = 8000
MAX_CONCURRENT = 8
PING_SECONDS = 15.0
# Hard stop for one stream. The loop stops at 60 s between model passes and a stalled
# stream ends after 20 s without events, so this is only a backstop. Go allows 90 s.
STREAM_MAX_SECONDS = 85.0

_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")  # same rule as the Go API
log = logging.getLogger("reminx_agent")


class BadInput(ValueError):
    pass


class DailyBudget:
    """Adds the real cost of each answer. Over the limit, no model call is made until the next UTC day.

    The count is in memory: a restart sets it to 0. The Claude Console monthly limit is the backstop.
    Answers that run at the same time can go a little over the limit (at most MAX_CONCURRENT answers).
    """

    def __init__(self, limit_usd: float, today: Callable[[], date] = lambda: datetime.now(timezone.utc).date()):
        self.limit_usd = limit_usd
        self._today = today
        self._day = today()
        self._spent = 0.0
        self._lock = threading.Lock()

    def _roll(self) -> None:
        d = self._today()
        if d != self._day:
            self._day, self._spent = d, 0.0

    def allowed(self) -> bool:
        with self._lock:
            self._roll()
            return self._spent < self.limit_usd

    def add(self, usd: float) -> None:
        with self._lock:
            self._roll()
            self._spent += usd

    @property
    def spent(self) -> float:
        with self._lock:
            self._roll()
            return self._spent


def validate(body: Any) -> list[dict[str, str]]:
    """Check the request body. Returns the messages. Raises BadInput with a short reason."""
    if not isinstance(body, dict) or set(body) != {"messages"}:
        raise BadInput('body must be {"messages": [...]}')
    msgs = body["messages"]
    if not isinstance(msgs, list) or not msgs:
        raise BadInput("messages must be a non-empty list")
    users = 0
    for i, m in enumerate(msgs):
        if not isinstance(m, dict) or set(m) != {"role", "content"}:
            raise BadInput(f"messages[{i}] must have only role and content")
        want = "user" if i % 2 == 0 else "assistant"
        if m["role"] != want:
            raise BadInput(f"messages[{i}].role must be {want} (roles alternate, starting with user)")
        c = m["content"]
        if not isinstance(c, str) or not c.strip():
            raise BadInput(f"messages[{i}].content must be a non-empty string")
        if want == "user":
            users += 1
            if len(c) > MAX_USER_CHARS:
                raise BadInput(f"messages[{i}].content is longer than {MAX_USER_CHARS} characters")
        elif len(c) > MAX_ASSISTANT_CHARS:
            raise BadInput(f"messages[{i}].content is longer than {MAX_ASSISTANT_CHARS} characters")
    if msgs[-1]["role"] != "user":
        raise BadInput("the last message must be from the user")
    if users > MAX_USER_MESSAGES:
        raise BadInput(f"at most {MAX_USER_MESSAGES} user messages; start a new conversation")
    return msgs


def _error(status: int, code: str, message: str, request_id: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message, "request_id": request_id}}, status_code=status)


def _sse(kind: str, data: dict[str, Any]) -> str:
    return f"event: {kind}\ndata: {json.dumps(data, separators=(',', ':'), ensure_ascii=False)}\n\n"


def _fallback_text(reminx: ReminxClient, msgs: list[dict[str, str]]) -> str:
    """Plain answer for the newest user question; corridor and amount may come from an earlier question."""
    users = [m["content"] for m in msgs if m["role"] == "user"]
    question = next((q for q in reversed(users) if find_request(q, None) is not None), users[-1])
    try:
        return plain_answer(reminx, question, None)
    except Exception:  # the plain answer must never break the stream
        return "The AI model is not available now, and the plain results could not be made."


def create_app(*, token: str, model: str, budget: DailyBudget, claude: Any, reminx: ReminxClient,
               clock: Callable[[], float] = time.monotonic) -> Starlette:
    if not token:
        raise ValueError("AGENT_TOKEN must be set")
    active = 0
    active_lock = threading.Lock()

    def run_answer(request_id: str, msgs: list[dict[str, str]], emit: Callable[[str, dict[str, Any]], None]) -> None:
        nonlocal active
        start = clock()
        record: dict[str, Any] = {"request_id": request_id, "model": model, "user_messages":
                                  sum(m["role"] == "user" for m in msgs)}
        try:
            def forward(kind: str, data: dict[str, Any]) -> None:
                if kind == "text":
                    data = {"text": presentation(data["text"])[2]}
                emit(kind, data)

            agent = Agent(claude, reminx, model, on_event=forward)
            agent.system = WEB_PROMPT
            agent.web_charts = True
            agent.tools = web_tools(agent.tools)
            agent.messages = [{"role": m["role"], "content": [{"type": "text", "text": m["content"]}]}
                              for m in msgs[:-1]]
            try:
                ans = agent.ask(msgs[-1]["content"])
            except anthropic.APIError as e:
                reason = claude_error_reason(e)
                record.update(outcome="claude_error", error=type(e).__name__)
                if reason is None:
                    emit("error", {"code": "model_request_error",
                                   "message": "The model refused the request.", "request_id": request_id})
                else:
                    emit("fallback", {"reason": reason, "text": _fallback_text(reminx, msgs),
                                      "request_id": request_id})
                return
            cost = ans.usage.cost_usd(model)
            budget.add(cost)
            u = ans.usage
            stats = {"stop_reason": ans.stop_reason, "passes": ans.passes,
                     "tools": [c.name + (" (error)" if c.is_error else "") for c in ans.tool_calls],
                     "tokens": {"input": u.input, "output": u.output, "cache_write": u.cache_write,
                                "cache_read": u.cache_read},
                     "cost_usd": round(cost, 6), "seconds": round(ans.seconds, 2),
                     # Counts only: the flagged numbers come from the answer text, which is never logged.
                     "grounding": {"status": ans.grounding.status, "first": len(ans.grounding.first),
                                   "final": len(ans.grounding.final)}}
            record.update(outcome="answer", **stats)
            view, focus, answer = presentation(ans.text)
            comparison, history = visuals(reminx, ans.tool_calls, msgs[-1]["content"], answer, view, focus)
            record["visual"] = comparison["view"] if comparison else "history" if history else "none"
            emit("done", {"comparison": comparison, "history": history, "text": answer,
                          "model": model, "request_id": request_id, **stats})
        except Exception as e:  # a bug: say so, log the type only
            record.update(outcome="internal_error", error=type(e).__name__)
            emit("error", {"code": "internal", "message": "The agent had an internal error.",
                           "request_id": request_id})
        finally:
            with active_lock:
                active -= 1
            record.update(total_seconds=round(clock() - start, 2), budget_spent_usd=round(budget.spent, 6))
            log.info(json.dumps(record, separators=(",", ":")))

    async def chat(request: Request) -> Response:
        nonlocal active
        rid = request.headers.get("x-request-id", "")
        rid = rid if _REQUEST_ID.match(rid) else uuid.uuid4().hex
        if not hmac.compare_digest(request.headers.get("x-agent-token", "").encode(), token.encode()):
            return _error(401, "unauthorized", "missing or wrong token", rid)
        if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
            return _error(415, "unsupported_media_type", "Content-Type must be application/json", rid)
        body = b""
        async for chunk in request.stream():
            body += chunk
            if len(body) > MAX_BODY_BYTES:
                return _error(413, "body_too_large", f"body is larger than {MAX_BODY_BYTES} bytes", rid)
        try:
            msgs = validate(json.loads(body))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return _error(400, "invalid_body", "body is not valid JSON", rid)
        except BadInput as e:
            return _error(400, "invalid_body", str(e), rid)

        queue: asyncio.Queue[tuple[str, dict[str, Any]] | None] = asyncio.Queue()
        loop = asyncio.get_running_loop()

        def emit(kind: str, data: dict[str, Any]) -> None:
            loop.call_soon_threadsafe(queue.put_nowait, (kind, data))

        if not budget.allowed():
            log.info(json.dumps({"request_id": rid, "outcome": "budget_exhausted",
                                 "budget_spent_usd": round(budget.spent, 6)}))
            queue.put_nowait(("error", {"code": "budget_exhausted", "message":
                                        "The daily limit for AI answers is reached. Please try again tomorrow "
                                        "(UTC).", "request_id": rid}))
            queue.put_nowait(None)
        else:
            with active_lock:
                busy = active >= MAX_CONCURRENT
                if not busy:
                    active += 1
            if busy:
                queue.put_nowait(("error", {"code": "busy", "message": "Too many questions at the same time. "
                                            "Please try again in a minute.", "request_id": rid}))
                queue.put_nowait(None)
            else:
                def worker() -> None:
                    try:
                        run_answer(rid, msgs, emit)
                    finally:
                        loop.call_soon_threadsafe(queue.put_nowait, None)

                threading.Thread(target=worker, name=f"answer-{rid[:8]}", daemon=True).start()

        async def events() -> AsyncIterator[str]:
            end = loop.time() + STREAM_MAX_SECONDS
            while True:
                left = end - loop.time()
                if left <= 0:
                    # The answer thread ends by itself later (SDK read timeout); its result is dropped.
                    log.info(json.dumps({"request_id": rid, "outcome": "stream_timeout"}))
                    yield _sse("error", {"code": "timeout", "message": "The answer took too long. "
                                         "Please try again.", "request_id": rid})
                    return
                try:
                    item = await asyncio.wait_for(queue.get(), timeout=min(PING_SECONDS, left))
                except asyncio.TimeoutError:
                    yield ": ping\n\n"  # keeps proxies from closing a quiet stream
                    continue
                if item is None:
                    return
                yield _sse(*item)

        return StreamingResponse(events(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no",
                                          "X-Request-ID": rid})

    async def healthz(request: Request) -> Response:
        return JSONResponse({"status": "ok"})

    return Starlette(routes=[Route("/chat", chat, methods=["POST"]), Route("/healthz", healthz, methods=["GET"])])


def listen_socket(host: str, port: int) -> socket.socket:
    """A listening socket. For "::" it takes IPv6 and IPv4 (dual stack), like Go's ":port".

    The Railway private network and its health check use IPv6. asyncio sets IPV6_V6ONLY
    on its own sockets, so we make the socket ourselves and give it to uvicorn.
    """
    family = socket.AF_INET6 if ":" in host else socket.AF_INET
    sock = socket.socket(family, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    if family == socket.AF_INET6:
        sock.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
    sock.bind((host, port))
    sock.listen(128)
    sock.set_inheritable(True)
    return sock


def main() -> int:
    import uvicorn

    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    cfg = config.load()
    if not cfg.agent_token:
        print("AGENT_TOKEN must be set.", file=sys.stderr)
        return 2
    app = create_app(token=cfg.agent_token, model=cfg.model, budget=DailyBudget(cfg.daily_budget_usd),
                     claude=anthropic.Anthropic(),
                     reminx=ReminxClient(cfg.api_url, cfg.http_timeout_s, token=cfg.agent_token))
    sock = listen_socket(cfg.host, cfg.port)
    log.info(json.dumps({"event": "start", "model": cfg.model, "daily_budget_usd": cfg.daily_budget_usd,
                         "listen": f"[{cfg.host}]:{cfg.port}" if ":" in cfg.host else f"{cfg.host}:{cfg.port}"}))
    # access_log off: the access log has client addresses. Our own line per request has none.
    # log_level info shows uvicorn's start and stop lines (no client addresses).
    server = uvicorn.Server(uvicorn.Config(app, access_log=False, log_level="info"))
    server.run(sockets=[sock])
    return 0


if __name__ == "__main__":
    sys.exit(main())
