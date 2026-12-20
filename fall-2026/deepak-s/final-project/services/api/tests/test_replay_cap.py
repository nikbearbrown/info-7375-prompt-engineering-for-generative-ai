"""Mock replay and the Spark output cap (INFO 7375 final project, Dec 17, 2026).

Contract: packet/plan.md, "Contract 2: the budget stop", "Mock replay and the cap". Replay
matches the whole sanitized request body (app/meta/record.py:182-198), and the S1 recordings
were made with no max_completion_tokens. Deepak's decision of Dec 17, 2026: replay sets the
cap aside when the recording has none, and serves the recording only if its completion fits
under the cap sent. Otherwise it still answers 599.

The first test was written before the implementation (commit 1bbfef0) and marked
xfail(strict=True) there; the implementation commit removed the mark. The other two passed
before the implementation and must keep passing.
"""

import copy
import json
from typing import Any

import httpx

from app.meta.record import NO_RECORDING, ReplayTransport
from app.paths import RECORDED_DIR

URL = "https://api.meta.ai/v1/chat/completions"


def recording(name: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((RECORDED_DIR / f"{name}.json").read_text())
    return data


def replay(rec: dict[str, Any], body: dict[str, Any]) -> httpx.Response:
    """The recorded body holds each image as its digest, which the sanitizer leaves as it is."""
    return ReplayTransport([rec]).handle_request(httpx.Request("POST", URL, json=body))


def with_cap(rec: dict[str, Any], cap: int) -> dict[str, Any]:
    body: dict[str, Any] = copy.deepcopy(rec["request"]["json"])
    body["max_completion_tokens"] = cap
    return body


S1 = recording("plan_heart_s1_list")  # no cap; 1,776 completion tokens (ledger line 271)
USED = S1["response"]["json"]["usage"]["completion_tokens"]


def test_a_capped_request_replays_an_uncapped_recording_that_fits_under_the_cap() -> None:
    assert "max_completion_tokens" not in S1["request"]["json"]
    res = replay(S1, with_cap(S1, USED))
    assert res.status_code == httpx.codes.OK
    assert res.json() == S1["response"]["json"]


def test_a_recording_the_cap_would_have_cut_is_not_served() -> None:
    assert replay(S1, with_cap(S1, USED - 1)).status_code == NO_RECORDING


def test_a_recording_made_with_a_cap_still_needs_that_cap() -> None:
    answer = recording("qa7_ask_what_is_this_457138ed")
    assert answer["request"]["json"]["max_completion_tokens"] == 2000
    assert replay(answer, with_cap(answer, 2000)).status_code == httpx.codes.OK
    assert replay(answer, with_cap(answer, 3000)).status_code == NO_RECORDING
