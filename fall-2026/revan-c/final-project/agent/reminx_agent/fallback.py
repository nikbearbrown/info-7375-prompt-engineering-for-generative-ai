"""Plain answer without AI text, for when the Claude API is not available.

It finds the corridor and the amount (in the question, or from the last good
compare_routes call), calls compare_routes and prints the top results.
Numbers are the engine's values, rounded for reading. Nothing is computed.
"""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

import anthropic

from .tools import ReminxClient, ToolError, run_tool

# Destination names -> corridor. The 10 corridors in GET /v1/corridors (all from the US).
COUNTRIES = {
    "argentina": "US-AR", "brazil": "US-BR", "dominican republic": "US-DO", "guatemala": "US-GT",
    "indonesia": "US-ID", "india": "US-IN", "mexico": "US-MX", "nigeria": "US-NG",
    "philippines": "US-PH", "turkey": "US-TR", "türkiye": "US-TR",
}
_AMOUNT = re.compile(r"(?:\$|usd\s*)\s*([0-9][0-9,]*(?:\.[0-9]{1,2})?)|([0-9][0-9,]*(?:\.[0-9]{1,2})?)\s*(?:usd|dollars?)",
                     re.IGNORECASE)
_CORRIDOR = re.compile(r"\bUS-[A-Z]{2}\b", re.IGNORECASE)


def find_request(question: str, last: dict[str, Any] | None) -> tuple[str, str] | None:
    """Corridor and amount from the question; missing parts come from the last compare call."""
    q = question.lower()
    corridor = None
    m = _CORRIDOR.search(question)
    if m:
        corridor = m.group(0).upper()
    else:
        for name, code in sorted(COUNTRIES.items(), key=lambda kv: -len(kv[0])):
            if re.search(rf"\b{re.escape(name)}\b", q):
                corridor = code
                break
    amount = None
    m = _AMOUNT.search(question)
    if m:
        amount = (m.group(1) or m.group(2)).replace(",", "")
    if last:
        corridor = corridor or str(last.get("corridor", "")).upper() or None
        amount = amount or last.get("amount")
    if corridor and amount:
        return corridor, amount
    return None


def _r(v: str | None, places: str = "0.01") -> str:
    if v is None:
        return "unknown"
    return f"{Decimal(v).quantize(Decimal(places), ROUND_HALF_UP):,}"


def plain_answer(reminx: ReminxClient, question: str, last: dict[str, Any] | None) -> str:
    head = "The AI model is not available now. "
    req = find_request(question, last)
    if req is None:
        return head + "Please name a destination country and an amount, for example: $200 to Mexico."
    corridor, amount = req
    try:
        out = run_tool(reminx, "compare_routes", {"corridor": corridor, "amount": amount})
    except ToolError as e:
        return head + f"The Reminx data is not available either ({e})."

    lines = [head + f"Plain Reminx results for {amount} USD, {corridor} (no AI text):", ""]
    ref = out["reference"]
    if ref:
        lines.append(f"Reference rate {_r(ref['rate'], '0.0001')} (observed {ref['observed_at']}).")
    lines.append("Direct quotes (indicative), ranked by effective rate:")
    for r in out["results"][:3]:
        lines.append(f"  {r['rank']}. {r['provider_name']} ({r['pay_in_method']} -> {r['pay_out_method']}): "
                     f"recipient gets {_r(r['recipient_amount'])}, sender pays {_r(r['sender_total'])} USD, "
                     f"cost {_r(r['implied_cost_pct'])} %, observed {r['observed_at']}")
    if not out["results"]:
        lines.append("  none" + (f" ({out['no_direct_quotes_reason']})" if out.get("no_direct_quotes_reason") else ""))
    routes = (out.get("routes") or {}).get("results") or []
    if routes:
        r = routes[0]
        lines.append(f"Best stablecoin route (estimated): {r['route_id']}: recipient gets "
                     f"{_r(r['recipient_amount'])}, cost {_r(r['implied_cost_pct'])} %, flags {', '.join(r['flags'])}")
        if r.get("timing"):
            lines.append(f"Estimated timing: {r['timing']['summary']}. Funding and payout are separate steps.")
    banks = (out.get("banks") or {}).get("results") or []
    if banks:
        b = banks[0]
        lines.append(f"Best bank (estimated): {b['name']}: recipient gets {_r(b['recipient_amount'])} "
                     f"(range {_r(b['recipient_min'])} to {_r(b['recipient_max'])}), flags {', '.join(b['flags'])}")
    lines.append("Quotes are indicative, not guaranteed. Routes and bank results are estimates.")
    return "\n".join(lines)


def claude_error_reason(e: Exception) -> str | None:
    """A short reason for a Claude API error, or None when our own request is wrong (HTTP 400).

    A 400 gets no fallback answer, so that a bug is not hidden. Other errors are not
    Claude API errors and are raised again by the caller.
    """
    if isinstance(e, anthropic.BadRequestError):
        return None
    if isinstance(e, anthropic.AuthenticationError):
        return "the Claude API refused the key (check ANTHROPIC_API_KEY)"
    if isinstance(e, anthropic.PermissionDeniedError):
        return "the key has no permission for this model"
    if isinstance(e, anthropic.RateLimitError):
        return "the Claude API is busy (rate limit) after 2 retries"
    if isinstance(e, anthropic.APIStatusError):
        return f"the Claude API had an error (HTTP {e.status_code}) after 2 retries"
    if isinstance(e, anthropic.APITimeoutError):
        return "the Claude API did not answer in time"
    if isinstance(e, anthropic.APIConnectionError):
        return "the Claude API is not reachable"
    raise TypeError(f"not a Claude API error: {type(e).__name__}")
