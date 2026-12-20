"""The 5 read-only tools of the Reminx agent.

Each tool: check the input, call one Go endpoint, trim the result.
The trim code only drops fields and rows. It never changes a number:
money values stay the decimal strings that the Go engine sent.
"""

from __future__ import annotations

import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, Callable

import httpx

# Output caps (fewer tokens, less cost).
MAX_QUOTES = 30
TOP_RESULTS = 5
TOP_ROUTES = 4  # Retain both ACH and card variants for USDC and USDT.
TOP_BANKS = 3
MAX_HISTORY_HOURS = 168
HISTORY_PAGE_LIMIT = 200
HISTORY_MAX_PAGES = 5
MAX_HISTORY_GROUPS = 15

# Send amounts (USD) that the ingestion jobs collect quotes for (ingestion/src/config.ts AMOUNTS).
# A test keeps this list the same as the ingestion config.
QUOTE_AMOUNTS = ("1", "10", "50", "100", "200", "500", "1000", "5000", "10000")

_CORRIDOR = re.compile(r"^[A-Za-z]{2}-[A-Za-z]{2}$")
_AMOUNT = re.compile(r"^[0-9]{1,12}(\.[0-9]{1,8})?$")
_SLUG = re.compile(r"^[a-z0-9_]{1,40}$")


class ToolError(Exception):
    """A failure that goes back to the model as a tool result with is_error."""


# --------------------------------------------------------------------------
# Tool schemas (Claude API format, strict)
# --------------------------------------------------------------------------

_CORRIDOR_PROP = {"type": "string", "description": "Corridor code, like US-MX. See list_supported_corridors."}
_AMOUNT_PROP = {
    "type": "string",
    "description": "Send amount in USD as a decimal string, like \"500\". Direct provider quotes exist only for "
                   + ", ".join(QUOTE_AMOUNTS) + " USD.",
}
_PROVIDER_PROP = {"type": "string", "description": "Provider slug, like wise or western_union."}

TOOLS: list[dict[str, Any]] = [
    {
        "name": "list_supported_corridors",
        "description": "List the corridors (from country, to country, currencies) that Reminx has data for.",
        "strict": True,
        "input_schema": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    },
    {
        "name": "get_data_status",
        "description": (
            "Freshness of each data job: last data time (a partial run counts: it stored the data of every "
            "source that worked), whether the data is stale (older than 2 hours), and issues: the sources "
            "that did not report all their data in the newest run."
        ),
        "strict": True,
        "input_schema": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    },
    {
        "name": "get_latest_quotes",
        "description": (
            "The latest raw provider quotes in one corridor: sender total, recipient amount, fee, rate, "
            "pay-in and pay-out method, observed time. No ranking. Use compare_routes to rank."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"corridor": _CORRIDOR_PROP, "amount": _AMOUNT_PROP, "provider": _PROVIDER_PROP},
            "required": ["corridor"],
            "additionalProperties": False,
        },
    },
    {
        "name": "compare_routes",
        "description": (
            "Rank all options for one corridor and amount with the Reminx engine: direct provider quotes, "
            "estimated stablecoin routes, and estimated bank transfers. Gives effective rate, implied cost "
            "against a reference rate, flags and evidence ids. Use these numbers as they are."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "corridor": _CORRIDOR_PROP,
                "amount": _AMOUNT_PROP,
                "include_routes": {"type": "boolean", "description": "Add estimated stablecoin routes. Default true."},
                "include_banks": {"type": "boolean", "description": "Add estimated bank transfers. Default true."},
                "pay_in": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Pay-in categories, like bank_account, debit_card, credit_card. Empty: all.",
                },
                "pay_out": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "Pay-out categories, like bank_deposit, cash_pickup, mobile_wallet. Empty: all.",
                },
            },
            "required": ["corridor", "amount"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_quote_history",
        "description": (
            "How quotes changed over the last hours for one corridor and amount: per provider and method, "
            "the first, last, lowest and highest recipient amount with times and quote ids."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "corridor": _CORRIDOR_PROP,
                "amount": _AMOUNT_PROP,
                "provider": _PROVIDER_PROP,
                "hours": {"type": "integer", "description": "Hours back from now, 1 to 168. Default 24."},
            },
            "required": ["corridor", "amount"],
            "additionalProperties": False,
        },
    },
]

# --------------------------------------------------------------------------
# HTTP client for the Go API
# --------------------------------------------------------------------------


class ReminxClient:
    """Read-only calls to the Reminx Go API. Errors become ToolError."""

    def __init__(self, base_url: str, timeout_s: float = 10.0, transport: httpx.BaseTransport | None = None,
                 token: str = ""):
        headers = {"User-Agent": "reminx-agent/0.1"}
        if token:
            # Shared secret with the Go API (private network). Go skips the per-IP limit for it.
            headers["X-Agent-Token"] = token
        self._http = httpx.Client(
            base_url=base_url,
            timeout=timeout_s,
            transport=transport,
            headers=headers,
            follow_redirects=False,
        )

    def close(self) -> None:
        self._http.close()

    def get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        return self._send("GET", path, params=params)

    def post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        return self._send("POST", path, json=body)

    def _send(self, method: str, path: str, **kw: Any) -> dict[str, Any]:
        try:
            resp = self._http.request(method, path, **kw)
        except httpx.TimeoutException:
            raise ToolError("The Reminx API did not answer in time (timeout).") from None
        except httpx.HTTPError as e:
            raise ToolError(f"The Reminx API is not reachable ({type(e).__name__}).") from None
        if resp.status_code >= 400:
            raise ToolError(_error_text(resp))
        try:
            data = resp.json()
        except ValueError:
            raise ToolError(f"The Reminx API sent a response that is not JSON (HTTP {resp.status_code}).") from None
        if not isinstance(data, dict):
            raise ToolError("The Reminx API sent an unexpected response.")
        return data


def _error_text(resp: httpx.Response) -> str:
    code, message = "error", ""
    try:
        err = resp.json().get("error", {})
        code = str(err.get("code", code))
        message = str(err.get("message", ""))[:200]
    except (ValueError, AttributeError):
        pass
    text = f"HTTP {resp.status_code} {code}"
    if message:
        text += f": {message}"
    if resp.status_code == 429 and resp.headers.get("Retry-After"):
        text += f" (retry after {resp.headers['Retry-After']} s)"
    return text


# --------------------------------------------------------------------------
# Input checks
# --------------------------------------------------------------------------


def _check_keys(args: dict[str, Any], allowed: set[str], required: set[str]) -> None:
    if not isinstance(args, dict):
        raise ToolError("Tool input must be an object.")
    extra = set(args) - allowed
    if extra:
        raise ToolError(f"Unknown input field(s): {', '.join(sorted(extra))}.")
    missing = required - set(args)
    if missing:
        raise ToolError(f"Missing input field(s): {', '.join(sorted(missing))}.")


def _corridor(v: Any) -> str:
    if not isinstance(v, str) or not _CORRIDOR.match(v):
        raise ToolError("corridor must look like US-MX.")
    return v.upper()


def _amount(v: Any) -> str:
    if not isinstance(v, str) or not _AMOUNT.match(v) or Decimal(v) <= 0:
        raise ToolError("amount must be a positive decimal string, like \"500\".")
    return v


def _provider(v: Any) -> str:
    if not isinstance(v, str) or not _SLUG.match(v):
        raise ToolError("provider must be a slug, like wise.")
    return v


def _categories(name: str, v: Any) -> list[str]:
    if not isinstance(v, list) or len(v) > 10 or not all(isinstance(x, str) and _SLUG.match(x) for x in v):
        raise ToolError(f"{name} must be a list of up to 10 category slugs, like bank_account.")
    return v


def _bool(name: str, v: Any) -> bool:
    if not isinstance(v, bool):
        raise ToolError(f"{name} must be true or false.")
    return v


def _hours(v: Any) -> int:
    if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= MAX_HISTORY_HOURS:
        raise ToolError(f"hours must be a whole number from 1 to {MAX_HISTORY_HOURS}.")
    return v


# --------------------------------------------------------------------------
# Trim functions (pure: dict in, dict out; numbers are copied, never computed)
# --------------------------------------------------------------------------


def trim_corridors(raw: dict[str, Any]) -> dict[str, Any]:
    return {
        "corridors": [
            {
                "code": c["code"],
                "to_country": c["destination_country"],
                "send_currency": c["source_currency"],
                "receive_currency": c["destination_currency"],
            }
            for c in raw["data"]
        ]
    }


def trim_data_status(raw: dict[str, Any]) -> dict[str, Any]:
    return {
        "checked_at": raw["checked_at"],
        "stale_after_hours": raw["stale_after_hours"],
        "jobs": [
            {
                "job": j["job"],
                "last_success_at": j["last_success_at"],
                "last_data_at": j.get("last_data_at", j["last_success_at"]),
                "stale": j["stale"],
                "last_run_status": (j.get("last_run") or {}).get("status"),
                # None: the API could not read them (or is an older version).
                "issues": None
                if j.get("issues") is None
                else [{"provider": i["provider"], "message": i["message"][:200]} for i in j["issues"][:10]],
            }
            for j in raw["data"]
        ],
    }


def _quote(q: dict[str, Any]) -> dict[str, Any]:
    fee = q.get("fee") or {}
    delivery = q.get("delivery") or {}
    return {
        "quote_id": q["id"],
        "provider": q["provider"],
        "provider_name": q["provider_name"],
        "pay_in": (q.get("pay_in") or {}).get("category"),
        "pay_in_method": (q.get("pay_in") or {}).get("code"),
        "pay_out": (q.get("pay_out") or {}).get("category"),
        "pay_out_method": (q.get("pay_out") or {}).get("code"),
        "payout_service": q.get("payout_service"),
        "amount_basis": q["amount_basis"],
        "sender_total": q["sender_total"],
        "send_currency": q["send_currency"],
        "recipient_amount": q["recipient_amount"],
        "receive_currency": q["receive_currency"],
        "rate": q["rate"],
        "fee": fee.get("amount"),
        "fee_currency": fee.get("currency"),
        "delivery": delivery.get("speed_label"),
        "delivery_minutes": [delivery.get("min_minutes"), delivery.get("max_minutes")],
        "quality_status": q["quality_status"],
        "stale": q["stale"],
        "observed_at": q["observed_at"],
    }


def trim_quotes(raw: dict[str, Any]) -> dict[str, Any]:
    rows = raw["data"]
    return {
        "checked_at": raw["checked_at"],
        "stale_after_hours": raw["stale_after_hours"],
        "quotes": [_quote(q) for q in rows[:MAX_QUOTES]],
        "returned": min(len(rows), MAX_QUOTES),
        "more_available": len(rows) > MAX_QUOTES or bool(raw.get("next_cursor")),
    }


def _reason_counts(items: list[dict[str, Any]]) -> dict[str, int]:
    return dict(sorted(Counter(e["reason"] for e in items).items()))


def _result(r: dict[str, Any]) -> dict[str, Any]:
    q = _quote(r["quote"])
    return {
        "rank": r["rank"],
        "quote_id": r["quote_id"],
        "provider_name": q["provider_name"],
        "receive_currency": q["receive_currency"],
        "pay_in": q["pay_in"],
        "pay_in_method": q["pay_in_method"],
        "pay_out": q["pay_out"],
        "pay_out_method": q["pay_out_method"],
        "payout_service": q["payout_service"],
        "amount_basis": q["amount_basis"],
        "sender_total": q["sender_total"],
        "recipient_amount": q["recipient_amount"],
        "fee": q["fee"],
        "fee_currency": q["fee_currency"],
        "effective_rate": r["effective_rate"],
        "implied_cost": r["implied_cost"],
        "implied_cost_pct": r["implied_cost_pct"],
        "flags": r["flags"],
        "delivery": q["delivery"],
        "delivery_minutes": q["delivery_minutes"],
        "observed_at": q["observed_at"],
    }


def _route(r: dict[str, Any]) -> dict[str, Any]:
    evidence: list[str] = []
    for leg in r["legs"]:
        evidence.extend(leg.get("evidence") or [])
    return {
        "rank": r["rank"],
        "direct_rank": r["direct_rank"],
        "route_id": r["route_id"],
        "funding_method": r["funding_method"],
        "timing": r.get("timing"),
        "asset": r["asset"],
        "receive_currency": next((leg.get("out_currency") for leg in r["legs"] if leg["leg"] == "offramp"), None),
        "chain": r["chain"],
        "offramp": r["offramp"],
        "sender_total": r["sender_total"],
        "recipient_amount": r["recipient_amount"],
        "effective_rate": r["effective_rate"],
        "implied_cost": r["implied_cost"],
        "implied_cost_pct": r["implied_cost_pct"],
        "fees_checked_on": r["fees_checked_on"],
        "flags": r["flags"],
        "legs": [
            {"leg": leg["leg"], "venue": leg["venue"], "fee": leg["fee"], "fee_currency": leg["fee_currency"],
             "out_amount": leg.get("out_amount"), "out_currency": leg.get("out_currency")}
            for leg in r["legs"]
        ],
        "evidence": evidence,
    }


def _bank(b: dict[str, Any]) -> dict[str, Any]:
    return {
        "rank": b["rank"],
        "direct_rank": b["direct_rank"],
        "bank_id": b["bank_id"],
        "name": b["name"],
        "sender_total": b["sender_total"],
        "recipient_amount": b["recipient_amount"],
        "recipient_min": b["recipient_min"],
        "recipient_max": b["recipient_max"],
        "effective_rate": b["effective_rate"],
        "implied_cost_pct": b["implied_cost_pct"],
        "total_cost_usd": b["total_cost"],
        "speed": b["speed"],
        "fees_checked_on": b["fees_checked_on"],
        "flags": b["flags"],
        "evidence": b["evidence"],
    }


def trim_compare(raw: dict[str, Any]) -> dict[str, Any]:
    ref = raw.get("reference")
    out: dict[str, Any] = {
        "checked_at": raw["checked_at"],
        "corridor": raw["corridor"],
        "amount": raw["amount"],
        "reference": None
        if ref is None
        else {
            "id": ref["id"],
            "source": ref["source"],
            "rate": ref["rate"],
            "is_fallback": ref["is_fallback"],
            "observed_at": ref["observed_at"],
        },
        "results": [_result(r) for r in raw["results"][:TOP_RESULTS]],
        "results_total": len(raw["results"]),
        "excluded_by_reason": _reason_counts(raw["excluded"]),
        "notes": raw["notes"],
    }
    if not raw["results"] and not raw["excluded"] and not _is_quote_amount(raw["amount"]):
        out["no_direct_quotes_reason"] = (
            f"Reminx collects direct quotes only for these send amounts (USD): {', '.join(QUOTE_AMOUNTS)}. "
            "Ask the user to pick one of them.")
    routes = raw.get("routes")
    if routes is not None:
        out["routes"] = {
            "results": [_route(r) for r in routes["results"][:TOP_ROUTES]],
            "results_total": len(routes["results"]),
            "excluded_by_reason": _reason_counts(routes["excluded"]),
            "no_route_reason": routes["no_route_reason"],
            "notes": routes["notes"],
        }
    banks = raw.get("banks")
    if banks is not None:
        out["banks"] = {
            "results": [_bank(b) for b in banks["results"][:TOP_BANKS]],
            "results_total": len(banks["results"]),
            "excluded_by_reason": _reason_counts(banks["excluded"]),
            "no_bank_reason": banks["no_bank_reason"],
            "notes": banks["notes"],
        }
    return out


def _is_quote_amount(amount: str) -> bool:
    try:
        return Decimal(str(amount)) in {Decimal(a) for a in QUOTE_AMOUNTS}
    except ArithmeticError:
        return False


def _point(q: dict[str, Any]) -> dict[str, Any]:
    return {
        "quote_id": q["id"],
        "observed_at": q["observed_at"],
        "sender_total": q["sender_total"],
        "recipient_amount": q["recipient_amount"],
    }


def trim_history(rows: list[dict[str, Any]], window: dict[str, Any], truncated: bool) -> dict[str, Any]:
    """Group by provider and method. Keep first, last, min and max points.

    Decimal is used only to compare values and pick rows; the output values
    are the original strings from the API.
    """
    groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for q in rows:
        if q.get("recipient_amount") is None:
            continue
        groups.setdefault((q["provider"], q["variant"]), []).append(q)

    summaries = []
    for qs in groups.values():
        qs = sorted(qs, key=lambda q: (q["observed_at"], q["id"]))
        amt = lambda q: Decimal(q["recipient_amount"])  # noqa: E731
        last = qs[-1]
        summaries.append(
            {
                "provider_name": last["provider_name"],
                "pay_in": (last.get("pay_in") or {}).get("category"),
                "pay_in_method": (last.get("pay_in") or {}).get("code"),
                "pay_out": (last.get("pay_out") or {}).get("category"),
                "pay_out_method": (last.get("pay_out") or {}).get("code"),
                "payout_service": last.get("payout_service"),
                "receive_currency": last["receive_currency"],
                "points": len(qs),
                "first": _point(qs[0]),
                "last": _point(last),
                "lowest": _point(min(qs, key=amt)),
                "highest": _point(max(qs, key=amt)),
                "_sort": amt(last),
            }
        )
    summaries.sort(key=lambda s: s["_sort"], reverse=True)
    for s in summaries:
        del s["_sort"]
    return {
        **window,
        "series": summaries[:MAX_HISTORY_GROUPS],
        "series_total": len(summaries),
        "rows_read": len(rows),
        "rows_truncated": truncated,
    }


# --------------------------------------------------------------------------
# Tool functions
# --------------------------------------------------------------------------


def list_supported_corridors(client: ReminxClient, args: dict[str, Any]) -> dict[str, Any]:
    _check_keys(args, set(), set())
    return trim_corridors(client.get("/v1/corridors"))


def get_data_status(client: ReminxClient, args: dict[str, Any]) -> dict[str, Any]:
    _check_keys(args, set(), set())
    return trim_data_status(client.get("/v1/data-status"))


def get_latest_quotes(client: ReminxClient, args: dict[str, Any]) -> dict[str, Any]:
    _check_keys(args, {"corridor", "amount", "provider"}, {"corridor"})
    params: dict[str, Any] = {"corridor": _corridor(args["corridor"]), "limit": 200}
    if "amount" in args:
        params["amount"] = _amount(args["amount"])
    if "provider" in args:
        params["provider"] = _provider(args["provider"])
    return trim_quotes(client.get("/v1/quotes", params))


def compare_routes(client: ReminxClient, args: dict[str, Any]) -> dict[str, Any]:
    allowed = {"corridor", "amount", "include_routes", "include_banks", "pay_in", "pay_out"}
    _check_keys(args, allowed, {"corridor", "amount"})
    body: dict[str, Any] = {
        "corridor": _corridor(args["corridor"]),
        "amount": _amount(args["amount"]),
        "include_routes": _bool("include_routes", args.get("include_routes", True)),
        "include_banks": _bool("include_banks", args.get("include_banks", True)),
    }
    for key in ("pay_in", "pay_out"):
        if args.get(key):
            body[key] = _categories(key, args[key])
    return trim_compare(client.post("/v1/compare", body))


def get_quote_history(
    client: ReminxClient, args: dict[str, Any], now: Callable[[], datetime] = lambda: datetime.now(timezone.utc)
) -> dict[str, Any]:
    _check_keys(args, {"corridor", "amount", "provider", "hours"}, {"corridor", "amount"})
    hours = _hours(args.get("hours", 24))
    to = now().replace(microsecond=0)
    frm = to - timedelta(hours=hours)
    params: dict[str, Any] = {
        "corridor": _corridor(args["corridor"]),
        "amount": _amount(args["amount"]),
        "from": frm.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "to": to.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "limit": HISTORY_PAGE_LIMIT,
    }
    if "provider" in args:
        params["provider"] = _provider(args["provider"])

    rows: list[dict[str, Any]] = []
    cursor = None
    truncated = False
    for page in range(HISTORY_MAX_PAGES):
        if cursor:
            params["cursor"] = cursor
        raw = client.get("/v1/quotes/history", params)
        rows.extend(raw["data"])
        cursor = raw.get("next_cursor")
        if not cursor:
            break
        if page == HISTORY_MAX_PAGES - 1:
            truncated = True
    window = {"from": params["from"], "to": params["to"], "hours": hours}
    return trim_history(rows, window, truncated)


HANDLERS: dict[str, Callable[[ReminxClient, dict[str, Any]], dict[str, Any]]] = {
    "list_supported_corridors": list_supported_corridors,
    "get_data_status": get_data_status,
    "get_latest_quotes": get_latest_quotes,
    "compare_routes": compare_routes,
    "get_quote_history": get_quote_history,
}

assert set(HANDLERS) == {t["name"] for t in TOOLS}


def run_tool(client: ReminxClient, name: str, args: dict[str, Any]) -> dict[str, Any]:
    """Run one tool. Raises ToolError for bad input, unknown tools and API errors."""
    handler = HANDLERS.get(name)
    if handler is None:
        raise ToolError(f"Unknown tool: {name}.")
    try:
        return handler(client, args)
    except (KeyError, TypeError) as e:
        raise ToolError(f"The Reminx API sent data in an unexpected shape ({type(e).__name__}).") from None
