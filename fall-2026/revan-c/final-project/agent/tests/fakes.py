"""Small fake API responses in the shape of the Go API (see backend/openapi.yaml)."""

from __future__ import annotations

import json
from typing import Any, Callable

import httpx

from reminx_agent.tools import ReminxClient


def quote(id: int, provider: str = "wise", variant: str = "v1", recipient: str = "1958.37000000",
          observed_at: str = "2026-12-17T19:00:52.32Z", pay_in: str = "bank_account",
          pay_out: str = "bank_deposit") -> dict[str, Any]:
    return {
        "id": id,
        "provider": provider,
        "provider_name": provider.replace("_", " ").title(),
        "corridor": "US-MX",
        "variant": variant,
        "requested_amount": "100.00000000",
        "amount_basis": "sender_total",
        "send_currency": "USD",
        "receive_currency": "MXN",
        "sender_total": "100.00000000",
        "principal": None,
        "recipient_amount": recipient,
        "rate": "19.920400000000",
        "fee": {"amount": "1.69000000", "currency": "USD", "provider": None, "pay_in": None,
                "discount": None, "inclusion": "included_in_sender_total"},
        "pay_in": {"code": "DIRECT_DEBIT", "category": pay_in},
        "pay_out": {"code": "BANK_TRANSFER", "category": pay_out},
        "payout_service": None,
        "delivery": {"min_minutes": 1, "max_minutes": 1, "speed_label": None},
        "quote_type": "indicative",
        "quality_status": "ok",
        "observed_at": observed_at,
        "provider_created_at": None,
        "expires_at": None,
        "stale": False,
        "source": {"endpoint": "e", "ref": "r", "parser_version": "p", "run_id": "run-1"},
    }


def compare_result(rank: int, quote_id: int) -> dict[str, Any]:
    return {
        "rank": rank,
        "quote_id": quote_id,
        "effective_rate": f"19.{70 - rank:02d}000000",
        "benchmark_recipient": "1992.53040000",
        "implied_cost_pct": f"{rank}.1234",
        "implied_cost": f"{rank}.91425817",
        "flags": [],
        "quote": quote(quote_id),
    }


def route(rank: int) -> dict[str, Any]:
    return {
        "rank": rank, "direct_rank": rank, "route_id": f"ach:usdc:base:bitso{rank}", "funding_method": "ach",
        "asset": "USDC", "chain": "base", "offramp": "bitso", "sender_total": "100.00000000",
        "recipient_amount": f"197{rank}.49140000", "effective_rate": f"19.7{rank}149140",
        "benchmark_recipient": "1992.53040000", "implied_cost_pct": f"0.{rank}218",
        "implied_cost": f"0.{rank}1758624", "fees_checked_on": "2026-06",
        "flags": ["estimated", "top_of_book"],
        "legs": [
            {"leg": "onramp", "venue": "coinbase", "chain": None, "in_amount": "100", "in_currency": "USD",
             "out_amount": "100", "out_currency": "USDC", "fee": "0.00000000", "fee_currency": "USD",
             "rate": None, "evidence": ["onramp_fees:1"], "checked_on": "2026-06"},
            {"leg": "offramp", "venue": "bitso", "chain": None, "in_amount": "100", "in_currency": "USDC",
             "out_amount": "1978.1", "out_currency": "MXN", "fee": "15.55086000", "fee_currency": "MXN",
             "rate": "19.93700000", "evidence": ["exchange_bids:469", "offramp_fees:2"], "checked_on": None},
        ],
        "alternatives": [],
    }


def bank(rank: int) -> dict[str, Any]:
    return {
        "rank": rank, "direct_rank": 3 + rank, "bank_id": f"bank_{rank}", "bank": "citi", "product": "wire",
        "name": f"Bank {rank}", "sender_total": "1000.00000000", "recipient_amount": f"1960{rank}.51407520",
        "recipient_min": f"1946{rank}.04441680", "recipient_max": f"1960{rank}.51407520",
        "effective_rate": f"19.6{rank}251408", "benchmark_recipient": "19925.30400000",
        "implied_cost_pct": f"{rank}.6200", "implied_cost": f"1{rank}.20000000",
        "total_cost": {"min": "16.20000000", "typical": "16.20000000", "max": "23.30000000"},
        "breakdown": [], "speed": "Minutes-2 days", "fx_note": "note", "source": "https://bank.example",
        "fees_checked_on": None, "flags": ["estimated", "spread_estimated", "fee_date_unknown"],
        "evidence": [f"bank_fees:{rank}", "fx_reference_rates:251"],
    }


def compare_response(n_results: int = 8, n_routes: int = 4, n_banks: int = 5,
                     with_routes: bool = True, with_banks: bool = True) -> dict[str, Any]:
    raw: dict[str, Any] = {
        "checked_at": "2026-12-17T19:42:30.8Z",
        "corridor": "US-MX",
        "amount": "100",
        "stale_after_hours": 2,
        "reference_window_hours": 2,
        "reference": {"id": 251, "source": "exchangerate_fun", "base": "USD", "quote": "MXN",
                      "rate": "19.925304000000", "is_fallback": False,
                      "provider_timestamp": "2026-12-17T19:00:00Z", "observed_at": "2026-12-17T19:06:35.088Z",
                      "run_id": "run-2"},
        "results": [compare_result(i + 1, 100 + i) for i in range(n_results)],
        "excluded": [
            {"quote_id": 1, "provider": "wise", "variant": "a", "reason": "stale"},
            {"quote_id": 2, "provider": "wise", "variant": "b", "reason": "stale"},
            {"quote_id": 3, "provider": "western_union", "variant": "c", "reason": "quality_not_ok"},
        ],
        "notes": ["Quotes are indicative."],
    }
    if with_routes:
        raw["routes"] = {"results": [route(i + 1) for i in range(n_routes)],
                         "excluded": [{"route_id": "x", "reason": "stale_leg"}],
                         "no_route_reason": None, "notes": ["Routes are estimates."]}
    if with_banks:
        raw["banks"] = {"results": [bank(i + 1) for i in range(n_banks)],
                        "excluded": [{"bank_id": "y", "reason": "usd_payout"}],
                        "no_bank_reason": None, "notes": ["Bank results are estimates."]}
    return raw


class FakeAPI:
    """Records requests and answers with a handler function."""

    def __init__(self, handler: Callable[[httpx.Request], httpx.Response]):
        self.requests: list[httpx.Request] = []
        self._handler = handler

    def client(self) -> ReminxClient:
        def handle(req: httpx.Request) -> httpx.Response:
            self.requests.append(req)
            return self._handler(req)

        return ReminxClient("https://api.test", transport=httpx.MockTransport(handle))

    def body(self, i: int = -1) -> dict[str, Any]:
        return json.loads(self.requests[i].content)


def json_response(data: Any, status: int = 200, headers: dict[str, str] | None = None) -> httpx.Response:
    return httpx.Response(status, json=data, headers=headers)
