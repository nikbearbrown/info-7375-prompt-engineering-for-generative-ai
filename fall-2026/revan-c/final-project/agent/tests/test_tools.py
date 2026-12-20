from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

import httpx
import pytest

from reminx_agent import tools
from reminx_agent.tools import TOOLS, ToolError, run_tool

from .fakes import FakeAPI, compare_response, json_response, quote

DECIMAL = re.compile(r"^-?[0-9]+\.[0-9]+$")


def strings(obj: Any) -> set[str]:
    """All string values in a nested JSON value."""
    if isinstance(obj, str):
        return {obj}
    if isinstance(obj, dict):
        return set().union(*(strings(v) for v in obj.values())) if obj else set()
    if isinstance(obj, list):
        return set().union(*(strings(v) for v in obj)) if obj else set()
    return set()


def assert_numbers_copied(raw: Any, trimmed: Any) -> None:
    """Every decimal string in the trimmed output exists in the raw API data."""
    new = {s for s in strings(trimmed) if DECIMAL.match(s)} - strings(raw)
    assert not new, f"trim made new numbers: {new}"


# ---- schemas ---------------------------------------------------------------


def test_tool_schemas_are_strict_and_closed():
    assert len(TOOLS) == 5
    for t in TOOLS:
        s = t["input_schema"]
        assert t["strict"] is True
        assert s["additionalProperties"] is False
        assert set(s["required"]) <= set(s["properties"])


# ---- trim ------------------------------------------------------------------


def test_trim_compare_caps_counts_and_copies_numbers():
    raw = compare_response()
    out = tools.trim_compare(raw)
    assert [r["rank"] for r in out["results"]] == [1, 2, 3, 4, 5]
    assert out["results_total"] == 8
    assert (out["results"][0]["pay_in_method"], out["results"][0]["pay_out_method"]) == (
        "DIRECT_DEBIT", "BANK_TRANSFER")
    assert out["excluded_by_reason"] == {"quality_not_ok": 1, "stale": 2}
    assert len(out["routes"]["results"]) == 4 and out["routes"]["results_total"] == 4
    assert out["routes"]["results"][0]["evidence"] == ["onramp_fees:1", "exchange_bids:469", "offramp_fees:2"]
    assert out["routes"]["excluded_by_reason"] == {"stale_leg": 1}
    assert len(out["banks"]["results"]) == 3 and out["banks"]["results_total"] == 5
    b = out["banks"]["results"][0]
    assert (b["recipient_amount"], b["recipient_min"], b["recipient_max"]) == (
        "19601.51407520", "19461.04441680", "19601.51407520")
    assert out["reference"] == {"id": 251, "source": "exchangerate_fun", "rate": "19.925304000000",
                                "is_fallback": False, "observed_at": "2026-12-17T19:06:35.088Z"}
    assert_numbers_copied(raw, out)


def test_trim_compare_without_routes_and_banks():
    out = tools.trim_compare(compare_response(with_routes=False, with_banks=False))
    assert "routes" not in out and "banks" not in out


def test_trim_compare_no_reference():
    raw = compare_response(n_results=0, with_routes=False, with_banks=False)
    raw["reference"] = None
    out = tools.trim_compare(raw)
    assert out["reference"] is None and out["results"] == []


def test_trim_quotes_caps_and_flags_more():
    raw = {"checked_at": "t", "stale_after_hours": 2, "next_cursor": None,
           "data": [quote(i) for i in range(tools.MAX_QUOTES + 3)]}
    out = tools.trim_quotes(raw)
    assert out["returned"] == tools.MAX_QUOTES and out["more_available"] is True
    assert "source" not in out["quotes"][0]
    assert_numbers_copied(raw, out)

    small = tools.trim_quotes({"checked_at": "t", "stale_after_hours": 2, "next_cursor": None, "data": [quote(1)]})
    assert small["more_available"] is False


def test_trim_history_first_last_min_max():
    rows = [
        quote(1, recipient="10.00000000", observed_at="2026-12-17T10:00:00Z"),
        quote(2, recipient="30.00000000", observed_at="2026-12-17T11:00:00Z"),
        quote(3, recipient="5.00000000", observed_at="2026-12-17T12:00:00Z"),
        quote(4, recipient="20.00000000", observed_at="2026-12-17T13:00:00Z"),
        quote(5, provider="western_union", variant="w", recipient="99.00000000"),
    ]
    out = tools.trim_history(list(reversed(rows)), {"hours": 24}, truncated=False)
    assert out["series_total"] == 2 and out["rows_read"] == 5
    wise = next(s for s in out["series"] if s["provider_name"] == "Wise")
    assert (wise["first"]["quote_id"], wise["last"]["quote_id"]) == (1, 4)
    assert (wise["lowest"]["quote_id"], wise["highest"]["quote_id"]) == (3, 2)
    assert wise["points"] == 4
    # Sorted by the last recipient amount, highest first.
    assert out["series"][0]["provider_name"] == "Western Union"
    assert_numbers_copied(rows, out)


def test_trim_data_status_and_corridors():
    ds = tools.trim_data_status({"checked_at": "t", "stale_after_hours": 2, "data": [
        {"job": "fx", "last_run": {"id": "x", "status": "success"}, "last_success_at": "s", "stale": True},
        {"job": "wise", "last_run": None, "last_success_at": None, "stale": True}]})
    assert ds["jobs"][0] == {"job": "fx", "last_success_at": "s", "last_data_at": "s", "stale": True,
                             "last_run_status": "success", "issues": None}
    assert ds["jobs"][1]["last_run_status"] is None
    c = tools.trim_corridors({"data": [{"code": "US-MX", "source_country": "US", "destination_country": "MX",
                                        "source_currency": "USD", "destination_currency": "MXN"}]})
    assert c == {"corridors": [{"code": "US-MX", "to_country": "MX", "send_currency": "USD",
                                "receive_currency": "MXN"}]}


# ---- input checks ----------------------------------------------------------


@pytest.mark.parametrize("name,args,msg", [
    ("compare_routes", {"corridor": "USMX", "amount": "100"}, "corridor"),
    ("compare_routes", {"corridor": "US-MX", "amount": 100}, "amount"),
    ("compare_routes", {"corridor": "US-MX", "amount": "0"}, "amount"),
    ("compare_routes", {"corridor": "US-MX", "amount": "1e5"}, "amount"),
    ("compare_routes", {"corridor": "US-MX"}, "Missing"),
    ("compare_routes", {"corridor": "US-MX", "amount": "1", "sql": "x"}, "Unknown input"),
    ("compare_routes", {"corridor": "US-MX", "amount": "1", "include_banks": "yes"}, "include_banks"),
    ("compare_routes", {"corridor": "US-MX", "amount": "1", "pay_in": ["Bank Account"]}, "pay_in"),
    ("get_latest_quotes", {"corridor": "US-MX", "provider": "../x"}, "provider"),
    ("get_quote_history", {"corridor": "US-MX", "amount": "1", "hours": 0}, "hours"),
    ("get_quote_history", {"corridor": "US-MX", "amount": "1", "hours": 169}, "hours"),
    ("get_quote_history", {"corridor": "US-MX", "amount": "1", "hours": True}, "hours"),
    ("list_supported_corridors", {"x": 1}, "Unknown input"),
    ("send_money", {}, "Unknown tool"),
])
def test_bad_input_never_calls_the_api(name, args, msg):
    api = FakeAPI(lambda req: json_response({}))
    with pytest.raises(ToolError, match=msg):
        run_tool(api.client(), name, args)
    assert api.requests == []


# ---- HTTP calls ------------------------------------------------------------



def test_trim_data_status_partial_run_and_issues():
    ds = tools.trim_data_status({"checked_at": "t", "stale_after_hours": 2, "data": [
        {"job": "fx", "last_run": {"id": "x", "status": "partial"}, "last_success_at": "old",
         "last_data_at": "new", "stale": False,
         "issues": [{"provider": "Quidax", "message": "m" * 300}] + [{"provider": "P", "message": "x"}] * 12}]})
    j = ds["jobs"][0]
    assert j["last_data_at"] == "new" and j["last_success_at"] == "old" and j["stale"] is False
    assert len(j["issues"]) == 10 and j["issues"][0] == {"provider": "Quidax", "message": "m" * 200}

def test_compare_request_body_defaults():
    api = FakeAPI(lambda req: json_response(compare_response()))
    run_tool(api.client(), "compare_routes", {"corridor": "us-mx", "amount": "500", "pay_out": ["cash_pickup"]})
    req = api.requests[0]
    assert (req.method, req.url.path) == ("POST", "/v1/compare")
    assert api.body() == {"corridor": "US-MX", "amount": "500", "include_routes": True,
                          "include_banks": True, "pay_out": ["cash_pickup"]}


def test_latest_quotes_params():
    api = FakeAPI(lambda req: json_response({"checked_at": "t", "stale_after_hours": 2,
                                             "next_cursor": None, "data": [quote(1)]}))
    run_tool(api.client(), "get_latest_quotes", {"corridor": "US-MX", "amount": "100", "provider": "wise"})
    p = api.requests[0].url.params
    assert (p["corridor"], p["amount"], p["provider"], p["limit"]) == ("US-MX", "100", "wise", "200")


def test_history_window_and_page_cap(monkeypatch):
    def handler(req: httpx.Request) -> httpx.Response:
        return json_response({"from": "f", "to": "t", "checked_at": "c", "stale_after_hours": 2,
                              "data": [quote(len(api.requests))], "next_cursor": "more"})

    api = FakeAPI(handler)
    now = lambda: datetime(2026, 12, 17, 20, 0, 0, 123, tzinfo=timezone.utc)  # noqa: E731
    out = tools.get_quote_history(api.client(), {"corridor": "US-MX", "amount": "100", "hours": 6}, now=now)
    assert len(api.requests) == tools.HISTORY_MAX_PAGES
    p = api.requests[0].url.params
    assert (p["from"], p["to"]) == ("2026-12-17T14:00:00Z", "2026-12-17T20:00:00Z")
    assert api.requests[1].url.params["cursor"] == "more"
    assert out["rows_truncated"] is True and out["rows_read"] == tools.HISTORY_MAX_PAGES


@pytest.mark.parametrize("response,msg", [
    (json_response({"error": {"code": "unknown_corridor", "message": "no such corridor", "request_id": "r"}},
                   404), "HTTP 404 unknown_corridor: no such corridor"),
    (json_response({"error": {"code": "rate_limited", "message": "slow down", "request_id": "r"}}, 429,
                   {"Retry-After": "7"}), "retry after 7 s"),
    (httpx.Response(503, text="<html>down</html>"), "HTTP 503 error"),
    (httpx.Response(200, text="not json"), "not JSON"),
    (json_response([1, 2]), "unexpected response"),
    (json_response({"unexpected": True}), "unexpected shape"),
])
def test_api_errors_become_tool_errors(response, msg):
    api = FakeAPI(lambda req: response)
    with pytest.raises(ToolError, match=re.escape(msg)):
        run_tool(api.client(), "get_data_status", {})


def test_timeout_and_network_errors():
    def timeout(req):
        raise httpx.ReadTimeout("slow", request=req)

    def down(req):
        raise httpx.ConnectError("refused", request=req)

    with pytest.raises(ToolError, match="timeout"):
        run_tool(FakeAPI(timeout).client(), "get_data_status", {})
    with pytest.raises(ToolError, match="not reachable"):
        run_tool(FakeAPI(down).client(), "get_data_status", {})


def test_quote_amounts_match_the_ingestion_config():
    from pathlib import Path
    cfg = (Path(__file__).parents[2] / "ingestion" / "src" / "config.ts").read_text()
    line = next(l for l in cfg.splitlines() if "export const AMOUNTS" in l)
    assert tuple(re.findall(r"'([0-9]+)'", line)) == tools.QUOTE_AMOUNTS


def test_empty_compare_for_an_amount_without_quotes_says_why():
    raw = compare_response(n_results=0, with_routes=False, with_banks=False)
    raw["excluded"] = []
    raw["amount"] = "300"
    assert "200, 500" in tools.trim_compare(raw)["no_direct_quotes_reason"]
    raw["amount"] = "500.00"
    assert "no_direct_quotes_reason" not in tools.trim_compare(raw)
