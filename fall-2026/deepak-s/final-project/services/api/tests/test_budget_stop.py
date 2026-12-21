"""The budget stop (INFO 7375 final project, Dec 17, 2026).

Contract: packet/plan.md, "Contract 2: the budget stop". Before every live call the cost
meter checks the call's worst-case price against what is left of the budget, counting calls
still in flight. A call that would pass it is refused with a clear error: nothing is sent,
nothing is written to the ledger, and the call does not count against the run's call cap.

Written before the implementation (commit 1bbfef0), marked xfail(strict=True) there; the
implementation commit removed the mark. The transport is an httpx.MockTransport that counts
requests, so nothing here reaches the network.
"""

import asyncio
import inspect
import json
from pathlib import Path
from typing import Any

import httpx
import pytest

from app.meta.cost import BudgetExceededError, CostMeter
from app.meta.live import Ledger, LiveCaller, LiveCallError
from app.paths import RECORDED_DIR as RECORDED
from tests.test_live_ledger import KEY, RULES, lines

SAM = RULES.meta.models.sam
VOICE = RULES.meta.models.voice
BUDGET = RULES.meta.budget_usd
SAM_CALL = 0.0025  # config/tactile_rules.yaml: sam-3.1 per_image, one image a call
VOICE_CALL = 2 * 0.18 / 3600  # 2 s of audio at per_audio_hour 0.18: the smallest worst case here
METHODS = ("post_json", "post_sse", "post_multipart")


class Counting:
    """A transport handler that counts requests and answers each like the endpoint does."""

    def __init__(self, status: int = 200) -> None:
        self.sent = 0
        self.status = status
        self.release: asyncio.Event | None = None  # set: hold each answer until it fires

    async def __call__(self, request: httpx.Request) -> httpx.Response:
        self.sent += 1
        if self.release is not None:
            await self.release.wait()
        if self.status != httpx.codes.OK:
            return httpx.Response(self.status, json={"error": "busy"})
        if "text/event-stream" in request.headers.get("accept", ""):
            done = b'data: {"type": "response.completed", "response": {"usage": null}}\n\n'
            return httpx.Response(200, content=done + b"data: [DONE]\n\n")
        return httpx.Response(200, json={"usage": None, "transcript": "x"})


def caller(tmp_path: Path, handler: Counting, spent: float) -> LiveCaller:
    meter = CostMeter(RULES.meta)
    meter.spent_usd = spent
    return LiveCaller(
        key=KEY,
        base_url="https://api.meta.ai/v1",
        ledger=Ledger(tmp_path / "ledger.jsonl"),
        meter=meter,
        cap=25,
        transport=httpx.MockTransport(handler),
    )


async def one_call(live: LiveCaller, method: str) -> Any:
    """One call of each kind, with its worst case: a SAM image, or 2 s of audio."""
    if method == "post_multipart":
        files = {"audio": ("q.wav", b"RIFF", "audio/wav")}
        return await live.post_multipart(
            "/asr/transcribe",
            files,
            caller="ask",
            model=VOICE,
            describe="test audio",
            units=lambda _u: {"audio_seconds": 2.0},
            worst_case={"audio_seconds": 2.0},
        )
    post = live.post_json if method == "post_json" else live.post_sse
    return await post(
        "/responses",
        {"model": SAM},
        caller="s2",
        model=SAM,
        describe="test image",
        units=lambda _u: {"images": 1},
        worst_case={"images": 1},
    )


def test_every_live_call_method_requires_a_worst_case() -> None:
    """So no call site can skip the check: mypy and a TypeError stop a call without one."""
    for name in METHODS:
        param = inspect.signature(getattr(LiveCaller, name)).parameters.get("worst_case")
        assert param is not None, name
        assert param.kind is inspect.Parameter.KEYWORD_ONLY, name
        assert param.default is inspect.Parameter.empty, name


@pytest.mark.parametrize("method", METHODS)
def test_a_call_that_would_pass_the_budget_is_refused_and_nothing_is_sent(
    tmp_path: Path, method: str
) -> None:
    handler = Counting()
    # Less room than the smallest worst case of the three. Corrected in the implementation
    # commit: the contract left SAM_CALL / 10, more than the 2 s voice call's $0.0001, so the
    # voice call rightly went ahead (packet/plan.md, Contract 2, "Corrections").
    live = caller(tmp_path, handler, spent=BUDGET - VOICE_CALL / 10)
    with pytest.raises(BudgetExceededError):
        asyncio.run(one_call(live, method))
    assert handler.sent == 0
    assert lines(tmp_path) == []  # a refusal writes nothing to the ledger
    assert live.calls == 0  # and does not count against the run's call cap
    assert live.meter.spent_usd == BUDGET - VOICE_CALL / 10


@pytest.mark.parametrize("method", METHODS)
def test_a_call_under_the_remaining_budget_goes_ahead(tmp_path: Path, method: str) -> None:
    handler = Counting()
    live = caller(tmp_path, handler, spent=BUDGET - 1.0)
    asyncio.run(one_call(live, method))
    assert handler.sent == 1
    assert len(lines(tmp_path)) == 1
    assert live.meter.spent_usd > BUDGET - 1.0


def test_the_refusal_names_the_model_the_worst_case_and_what_is_left(tmp_path: Path) -> None:
    live = caller(tmp_path, Counting(), spent=BUDGET - 0.001)
    with pytest.raises(BudgetExceededError) as err:
        asyncio.run(one_call(live, "post_sse"))
    text = str(err.value)
    assert SAM in text
    assert "$0.0025" in text  # the call's worst case
    assert "$0.0010" in text  # what is left
    assert f"${BUDGET:g}" in text


def test_calls_in_flight_count_against_the_budget(tmp_path: Path) -> None:
    """Two SAM calls at once with room for one: the second is refused while the first is
    still waiting for its answer, so the two together cannot pass the budget."""
    handler = Counting()
    handler.release = asyncio.Event()
    live = caller(tmp_path, handler, spent=BUDGET - 1.5 * SAM_CALL)

    async def both() -> None:
        first = asyncio.create_task(one_call(live, "post_sse"))
        async with asyncio.timeout(5):
            while handler.sent == 0 and not first.done():
                await asyncio.sleep(0)
        assert handler.sent == 1, first.exception() if first.done() else "not sent"
        with pytest.raises(BudgetExceededError):
            await one_call(live, "post_sse")
        assert handler.release is not None
        handler.release.set()
        await first

    asyncio.run(both())
    assert handler.sent == 1
    assert len(lines(tmp_path)) == 1


def test_a_failed_call_gives_back_its_share_of_the_budget(tmp_path: Path) -> None:
    """A call that got an error answer was priced at nothing; its worst case no longer
    holds the budget, so the next call with room for one goes ahead."""
    handler = Counting(status=503)
    live = caller(tmp_path, handler, spent=BUDGET - 1.5 * SAM_CALL)
    with pytest.raises(LiveCallError):
        asyncio.run(one_call(live, "post_sse"))
    handler.status = 200
    asyncio.run(one_call(live, "post_sse"))
    assert handler.sent == 2


def test_a_question_past_the_budget_is_a_clear_refusal(tmp_path: Path) -> None:
    from app.main import create_app  # noqa: PLC0415
    from app.meta.mock import MockMetaClient  # noqa: PLC0415
    from tests.test_ask import FID, FakeClient, asker  # noqa: PLC0415

    class Broke(FakeClient):
        async def answer(self, *args: Any) -> dict[str, Any]:
            raise BudgetExceededError(f"{RULES.meta.models.spark} call would pass the budget")

    async def body() -> None:
        app = create_app(data_dir=tmp_path, client=MockMetaClient(RULES.meta))
        app.state.figure_service().asker = lambda: asker(Broke({}))
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://t"
        ) as http:
            r = await http.post("/api/ask", json={"figure_id": FID, "question": "What is this?"})
            assert r.status_code == 429, r.text
            err = r.json()["error"]
            assert err["code"] == "budget" and err["retryable"] is False
            assert "budget" in err["message"]

    asyncio.run(body())


def test_a_fix_outline_past_the_budget_is_a_clear_refusal(tmp_path: Path) -> None:
    from tests.test_fix_api import inside, run  # noqa: PLC0415
    from tests.test_runner_points import FakeLive  # noqa: PLC0415

    class Broke(FakeLive):
        async def segment_points(self, *args: Any, **kw: Any) -> list[Any]:
            if kw.get("kind") == "fix":
                raise BudgetExceededError(f"{SAM} call would pass the budget")
            return await super().segment_points(*args, **kw)

    async def body(http: httpx.AsyncClient, service: Any, fid: str, out: dict[str, Any]) -> None:
        draft = (await http.get(f"/api/figures/{fid}/regions.json")).json()
        rid = next(r["id"] for r in draft["regions"] if r["label"] == "left lobe")
        r = await http.post(
            f"/api/figures/{fid}/regions/{rid}/fix", json={"positive": [inside("left lobe")]}
        )
        out["status"], out["error"] = r.status_code, r.json()["error"]

    got = run(tmp_path, Broke(), body)
    assert got["status"] == 429
    assert got["error"]["code"] == "budget" and got["error"]["retryable"] is False


# The Spark worst case (Deepak's decision of Dec 17, 2026): every Spark call sends an output
# cap, and its worst case is that cap as output plus a bound on its input. The two numbers,
# meta.spark_limits.s1_max_completion_tokens (25,000) and meta.spark_limits.image_input_tokens
# (8,000) in config/tactile_rules.yaml, were approved by Deepak on Dec 17, 2026; these tests
# read them from config and do not depend on their values.


def test_the_spark_worst_case_is_its_output_cap_and_a_bound_on_its_input() -> None:
    from app.meta.live_client import spark_body, spark_worst_case  # noqa: PLC0415

    body = spark_body("m", "system words", "user words", b"png", ("X", {"type": "object"}))
    body["max_completion_tokens"] = 1000
    worst = spark_worst_case(body, RULES.meta)
    assert worst["output_tokens"] == 1000
    text_only = json.loads(json.dumps(body))
    for message in text_only["messages"]:
        for part in message["content"] if isinstance(message["content"], list) else []:
            if part.get("type") == "image_url":
                part["image_url"]["url"] = ""
    # One token is at least one byte of text, so the request's bytes bound its text tokens.
    text_bytes = len(json.dumps(text_only, ensure_ascii=False).encode("utf-8"))
    assert worst["input_tokens"] == text_bytes + RULES.meta.spark_limits.image_input_tokens
    del body["max_completion_tokens"]
    with pytest.raises(ValueError, match="max_completion_tokens"):
        spark_worst_case(body, RULES.meta)  # no output cap, no worst case: refused, not guessed


def test_every_spark_call_sends_its_output_cap_and_passes_its_worst_case(tmp_path: Path) -> None:
    from app.meta.live_client import ASK_MAX_TOKENS, spark_worst_case  # noqa: PLC0415
    from tests.test_live_client import (  # noqa: PLC0415
        IMAGE,
        LOCATE,
        S1,
        SHEET,
        client,
    )

    sent: list[tuple[dict[str, Any], Any]] = []
    live, _, _ = client(tmp_path, [])
    real = live._caller.post_json

    async def spy(path: str, body: Any, **kw: Any) -> Any:
        sent.append((body, kw.get("worst_case")))
        return await real(path, body, **kw)

    live._caller.post_json = spy  # type: ignore[method-assign]
    asyncio.run(live.understand(IMAGE, "f" * 64, S1, LOCATE, SHEET))
    asyncio.run(live.answer("f" * 64, b"png", "system", "user", {"type": "object"}, "q"))
    caps = [body.get("max_completion_tokens") for body, _ in sent]
    s1_cap = RULES.meta.spark_limits.s1_max_completion_tokens
    assert caps == [s1_cap, s1_cap, ASK_MAX_TOKENS]  # list, locate, then the answer
    for body, worst in sent:
        assert worst == spark_worst_case(body, RULES.meta)


def test_the_s1_cache_key_holds_the_output_cap(tmp_path: Path) -> None:
    """A cap that cuts a plan short changes S1's answer, so it is part of S1's key."""
    from app.main import create_app  # noqa: PLC0415
    from app.meta.mock import MockMetaClient  # noqa: PLC0415
    from app.pipeline.jobs import JobOptions  # noqa: PLC0415

    app = create_app(data_dir=tmp_path, client=MockMetaClient(RULES.meta))
    runner = app.state.figure_service().runner
    key = runner._inputs("s1", JobOptions(), "")
    assert key["max_completion_tokens"] == RULES.meta.spark_limits.s1_max_completion_tokens


# The ledger (Deepak's step 5 answer, Dec 17, 2026). Every live call appends its cost to
# eval/live/ledger.jsonl (app/meta/live.py:6-8, app/paths.py:14), the API process included
# (app/meta/client.py:127). So a new meter starts from that file's total, and a restart does
# not give the budget back.


def ledger_with(tmp_path: Path, spent: float) -> Path:
    """A ledger whose calls cost spent in all, with one failed call that cost nothing."""
    path = tmp_path / "ledger.jsonl"
    rows = [
        {"caller": "s1", "model": RULES.meta.models.spark, "status": 200, "cost_usd": spent},
        {"caller": "s2", "model": SAM, "status": 503, "usage": None, "cost_usd": None},
    ]
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return path


def env_file(tmp_path: Path) -> Path:
    env = tmp_path / ".env"
    env.write_text("MODEL_API_KEY" + f"={KEY}\n")
    return env


def test_a_new_caller_starts_from_what_its_ledger_has_spent(tmp_path: Path) -> None:
    near = BUDGET - SAM_CALL / 10
    path = ledger_with(tmp_path, near)
    handler = Counting()
    live = LiveCaller.from_env(
        RULES.meta,
        env_file=env_file(tmp_path),
        ledger_path=path,
        transport=httpx.MockTransport(handler),
    )
    assert live.meter.spent_usd == pytest.approx(near)
    with pytest.raises(BudgetExceededError):
        asyncio.run(one_call(live, "post_sse"))
    assert handler.sent == 0
    assert len(path.read_text(encoding="utf-8").splitlines()) == 2  # nothing appended
    assert live.calls == 0


def test_the_api_client_starts_from_the_ledger_it_writes_to(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """make_client builds the one meter the API process shares, so it reads the ledger too."""
    from app.meta import client as client_module  # noqa: PLC0415

    near = BUDGET - SAM_CALL / 10
    path = ledger_with(tmp_path, near)
    env = env_file(tmp_path)
    real = LiveCaller.from_env.__func__  # type: ignore[attr-defined]

    def from_env(cls: type[LiveCaller], rules: Any, /, **kw: Any) -> LiveCaller:
        kw.update(env_file=env, ledger_path=path, transport=httpx.MockTransport(Counting()))
        made: LiveCaller = real(cls, rules, **kw)
        return made

    monkeypatch.setenv("LIVE", "1")
    monkeypatch.setattr(client_module, "LEDGER", path, raising=False)
    monkeypatch.setattr(LiveCaller, "from_env", classmethod(from_env))
    made = client_module.make_client(mock=False, rules=RULES.meta)
    assert made.meter.spent_usd == pytest.approx(near)


# A response cut at the output cap (Deepak's step 5 review, Dec 17, 2026). The cap counts
# reasoning tokens too ("counting both visible output and reasoning tokens",
# eval/qa/VOICE.md:95-96), and a 400-token cap cut 3 of 12 live answers (VOICE.md:93). A
# response that reports finish_reason "length" stopped at the cap: the call fails with a clear
# error even when its content happens to parse, nothing is cached, and the ledger keeps its
# real cost. No recorded response reports a cut, so these edit real recorded responses.

CUT_LIST = {"complete": None, "partial": 200}  # content kept whole, or its first 200 characters


def cut(name: str, cap: int, keep: int | None = None, reason: bool = True) -> dict[str, Any]:
    """A recorded live response priced at the full cap. reason: also marked as stopped at the
    cap ("length", assumed: no recording or doc in the repo shows a cut's finish_reason);
    without it the recorded "stop" stays and only the usage is edited."""
    rec = json.loads((RECORDED / f"{name}.json").read_text(encoding="utf-8"))
    body: dict[str, Any] = rec["response"]["json"]
    choice = body["choices"][0]
    if reason:
        choice["finish_reason"] = "length"
    if keep is not None:
        choice["message"]["content"] = choice["message"]["content"][:keep]
    body["usage"]["completion_tokens"] = cap
    body["usage"]["prompt_tokens_details"] = {"cached_tokens": 0}
    return body


def full_price(body: dict[str, Any]) -> float:
    return CostMeter(RULES.meta).price(
        RULES.meta.models.spark,
        input_tokens=body["usage"]["prompt_tokens"],
        output_tokens=body["usage"]["completion_tokens"],
    )


class CutListing:
    """Answers S1's list call with a response cut at the cap; any other request gets a 500."""

    def __init__(self, keep: int | None, reason: bool = True) -> None:
        self.keep = keep
        self.reason = reason
        self.lists = 0
        self.served: list[dict[str, Any]] = []

    def __call__(self, request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        if (
            body.get("response_format", {}).get("json_schema", {}).get("name")
            != "FigureUnderstanding"
        ):
            return httpx.Response(500, json={"error": "not this test"})
        self.lists += 1
        cap = int(body.get("max_completion_tokens", 25_000))
        self.served.append(cut("plan_heart_s1_list", cap, self.keep, self.reason))
        return httpx.Response(200, json=self.served[-1])


@pytest.mark.parametrize("content", list(CUT_LIST))
def test_an_s1_call_cut_at_its_output_cap_fails_clearly_is_not_cached_and_is_paid_for(
    tmp_path: Path, content: str
) -> None:
    from app.meta.cache_check import make_runner  # noqa: PLC0415
    from app.meta.live_client import LiveMetaClient  # noqa: PLC0415
    from app.meta.smoke import HEART  # noqa: PLC0415
    from app.pipeline.jobs import JobOptions  # noqa: PLC0415

    handler = CutListing(CUT_LIST[content])
    ledger = Ledger(tmp_path / "ledger.jsonl")
    live = LiveCaller(
        key=KEY,
        base_url="https://api.meta.ai/v1",
        ledger=ledger,
        meter=CostMeter(RULES.meta),
        cap=25,
        transport=httpx.MockTransport(handler),
    )
    runner = make_runner(tmp_path, LiveMetaClient(RULES.meta, lambda: live), ledger)
    for _ in range(2):  # the second job must call again: nothing was cached
        job = runner.submit(HEART.read_bytes(), 0, JobOptions())
        done = asyncio.run(runner.run(job.id))
        assert (done.status, done.stage, done.error_code) == ("failed", "s1", "meta_output_cap")
        assert "output cap" in (done.error_message or "")
    assert handler.lists == 2
    lines = [x for x in ledger.read() if x["cache"] == "miss"]
    assert [x["cost_usd"] for x in lines] == pytest.approx([full_price(b) for b in handler.served])


def test_an_answer_cut_at_its_output_cap_fails_clearly_and_is_paid_for(tmp_path: Path) -> None:
    """The answer's content parses as a whole answer here; the cut is still refused."""
    from app.meta.live import MalformedResponseError  # noqa: PLC0415
    from app.meta.live_client import ASK_MAX_TOKENS, LiveMetaClient  # noqa: PLC0415

    served = cut("qa7_ask_what_is_this_457138ed", ASK_MAX_TOKENS)
    ledger = Ledger(tmp_path / "ledger.jsonl")
    live = LiveCaller(
        key=KEY,
        base_url="https://api.meta.ai/v1",
        ledger=ledger,
        meter=CostMeter(RULES.meta),
        cap=25,
        transport=httpx.MockTransport(lambda _r: httpx.Response(200, json=served)),
    )
    client = LiveMetaClient(RULES.meta, lambda: live)
    with pytest.raises(MalformedResponseError) as err:
        asyncio.run(client.answer("f" * 64, b"png", "system", "user", {"type": "object"}, "q"))
    assert type(err.value).__name__ == "OutputCapError"
    assert str(ASK_MAX_TOKENS) in str(err.value) and "max_completion_tokens" in str(err.value)
    assert [x["cost_usd"] for x in ledger.read()] == pytest.approx([full_price(served)])


def test_a_completion_that_reaches_the_cap_counts_as_cut_whatever_reason_it_reports(
    tmp_path: Path,
) -> None:
    """The second trigger: completion_tokens at or above the cap sent is a cut, even when the
    response says "stop". The recorded response is edited only in its usage."""
    from app.meta.cache_check import make_runner  # noqa: PLC0415
    from app.meta.live import MalformedResponseError  # noqa: PLC0415
    from app.meta.live_client import LiveMetaClient  # noqa: PLC0415
    from app.meta.smoke import HEART  # noqa: PLC0415
    from app.pipeline.jobs import JobOptions  # noqa: PLC0415
    from tests.test_live_client import IMAGE, LOCATE, S1, SHEET  # noqa: PLC0415

    handler = CutListing(keep=None, reason=False)
    ledger = Ledger(tmp_path / "ledger.jsonl")
    live = LiveCaller(
        key=KEY,
        base_url="https://api.meta.ai/v1",
        ledger=ledger,
        meter=CostMeter(RULES.meta),
        cap=25,
        transport=httpx.MockTransport(handler),
    )
    client = LiveMetaClient(RULES.meta, lambda: live)
    with pytest.raises(MalformedResponseError) as err:
        asyncio.run(client.understand(IMAGE, "f" * 64, S1, LOCATE, SHEET))
    assert type(err.value).__name__ == "OutputCapError"
    assert handler.served[-1]["choices"][0]["finish_reason"] == "stop"
    runner = make_runner(tmp_path, client, ledger)
    for _ in range(2):  # the second job must call again: nothing was cached
        job = runner.submit(HEART.read_bytes(), 0, JobOptions())
        done = asyncio.run(runner.run(job.id))
        assert (done.status, done.stage, done.error_code) == ("failed", "s1", "meta_output_cap")
    assert handler.lists == 3
