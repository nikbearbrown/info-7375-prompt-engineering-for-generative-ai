"""Price alerts with a human gate and Telegram delivery.

Contract: docs/final-project/gate-contract.md. Tests: tests/test_alerts.py.

    propose_price_alert (model, CLI only)  -> Proposal (no effect)
    AlertStore.decide (CLI code, human)    -> approve / refuse / defer, bound to the shown hash
    run_check (alerts check command)       -> reads Reminx, sends at most one Telegram message per alert

Commands:
    cd agent && uv run python -m reminx_agent.alerts list
    cd agent && uv run python -m reminx_agent.alerts check --dry-run   (writes to state/outbox, sends nothing)
    cd agent && uv run python -m reminx_agent.alerts check             (sends with Telegram)
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import sys
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable, Protocol

import httpx

from .tools import (_CORRIDOR_PROP, _PROVIDER_PROP, QUOTE_AMOUNTS, ReminxClient, ToolError, _amount,
                    _check_keys, _corridor, _is_quote_amount, _provider)

EXPIRY = timedelta(days=7)
MAX_SENDS = 1
DECISIONS = ("approve", "refuse", "defer")

_THRESHOLD = re.compile(r"^[0-9]{1,12}(\.[0-9]{1,8})?$")
_SLUG = re.compile(r"^[a-z0-9_]{1,40}$")

PROPOSE_TOOL: dict[str, Any] = {
    "name": "propose_price_alert",
    "description": (
        "Propose a price alert: one Telegram message when the provider's recipient amount for this corridor "
        "and amount is at or above the threshold. This saves nothing and sends nothing. The person sees the "
        "proposal after your answer and approves, refuses or defers it. The current value comes from Reminx."
    ),
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {
            "corridor": _CORRIDOR_PROP,
            "amount": {"type": "string", "description": "Send amount in USD. Only " + ", ".join(QUOTE_AMOUNTS)
                       + " USD have direct quotes."},
            "provider": _PROVIDER_PROP,
            "threshold": {"type": "string", "description": "Recipient amount in the receive currency, as a "
                          "decimal string. It must be higher than the current value."},
            "pay_out": {"type": "string", "description": "Optional pay-out category, like cash_pickup."},
        },
        "required": ["corridor", "amount", "provider", "threshold"],
        "additionalProperties": False,
    },
}

ALERT_PROMPT = """
Price alerts (this terminal only)
- You can propose a price alert with propose_price_alert. A proposal saves nothing and sends nothing.
- After your answer, the person sees the full proposal and types approve, refuse or defer. Never say \
that an alert is set up. Say that the person must read the proposal and decide.
- Alerts are only for direct provider quotes. The person must give the provider and the threshold.
"""


class GateError(Exception):
    """The gate refused the decision. Nothing was created."""


class SendError(Exception):
    """A message was not sent. The text never contains a secret."""


class DeliveryUnknown(SendError):
    """The server may have accepted the message. Do not retry automatically."""


@dataclass
class AlertContext:
    """Set in the CLI only: turns on propose_price_alert."""
    chat_id: str
    now: Callable[[], datetime] = field(default=lambda: datetime.now(timezone.utc))


def canonical(data: dict[str, Any]) -> bytes:
    return json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_of(data: dict[str, Any]) -> str:
    return hashlib.sha256(canonical(data)).hexdigest()


@dataclass
class Proposal:
    data: dict[str, Any]

    @property
    def sha256(self) -> str:
        """Computed from the data each time, so a change after display gives a new hash."""
        return sha256_of(self.data)


# --------------------------------------------------------------------------
# Proposal
# --------------------------------------------------------------------------


def _best_quote(raw: dict[str, Any], provider: str, pay_out: str | None) -> dict[str, Any] | None:
    """The current direct result of this provider (and pay-out) with the highest recipient amount."""
    best = None
    for r in raw.get("results") or []:
        q = r["quote"]
        if q["provider"] != provider or q.get("stale") or q.get("quality_status") != "ok":
            continue
        if pay_out and (q.get("pay_out") or {}).get("category") != pay_out:
            continue
        if q.get("recipient_amount") is None:
            continue
        if best is None or Decimal(q["recipient_amount"]) > Decimal(best["quote"]["recipient_amount"]):
            best = r
    return best


def _compare(client: ReminxClient, corridor: str, amount: str, pay_out: str | None) -> dict[str, Any]:
    body: dict[str, Any] = {"corridor": corridor, "amount": amount, "include_routes": False,
                            "include_banks": False}
    if pay_out:
        body["pay_out"] = [pay_out]
    return client.post("/v1/compare", body)


def _braces(s: str) -> str:
    return s.replace("{", "{{").replace("}", "}}")


def build_proposal(client: ReminxClient, args: dict[str, Any], *, chat_id: str, now: datetime,
                   label: str | None = None) -> Proposal:
    """Check the input, read the current value from Reminx and build a proposal. No effect.

    label (code only, never the model): for example "SEEDED DEMO". It goes into the proposal and at the
    start of the message, so the hash covers it and the person sees it.
    """
    if not chat_id:
        raise ToolError("Price alerts are not set up here (no Telegram chat). Tell the person.")
    _check_keys(args, {"corridor", "amount", "provider", "threshold", "pay_out"},
                {"corridor", "amount", "provider", "threshold"})
    corridor = _corridor(args["corridor"])
    amount = _amount(args["amount"])
    provider = _provider(args["provider"])
    threshold = args["threshold"]
    if not isinstance(threshold, str) or not _THRESHOLD.match(threshold) or Decimal(threshold) <= 0:
        raise ToolError("threshold must be a positive decimal string, like \"17500\".")
    pay_out = args.get("pay_out") or None
    if pay_out is not None and (not isinstance(pay_out, str) or not _SLUG.match(pay_out)):
        raise ToolError("pay_out must be a category slug, like cash_pickup.")
    if not _is_quote_amount(amount):
        raise ToolError("Reminx has direct quotes only for " + ", ".join(QUOTE_AMOUNTS)
                        + " USD. An alert needs one of these amounts.")

    raw = _compare(client, corridor, amount, pay_out)
    best = _best_quote(raw, provider, pay_out)
    if best is None:
        raise ToolError(f"There is no current quote from {provider} for {corridor} at {amount} USD"
                        + (f" with pay-out {pay_out}" if pay_out else "") + ". No alert is possible.")
    q = best["quote"]
    if Decimal(q["recipient_amount"]) >= Decimal(threshold):
        raise ToolError(f"The condition is already true now: {provider} gives {q['recipient_amount']} "
                        f"{q['receive_currency']}. No alert is needed.")

    prefix = f"[{_braces(label)}] " if label else ""
    message = (f"{prefix}Reminx price alert: {_braces(q['provider_name'])} now gives {{recipient_amount}} "
               f"{_braces(q['receive_currency'])} for {amount} USD ({corridor}"
               + (f", {pay_out}" if pay_out else "") + "). Quote {quote_id}, observed {observed_at}. "
               "Indicative price: it is not locked. Check with the provider before you send money.")
    data = {
        "kind": "price_alert",
        "version": 1,
        "corridor": corridor,
        "amount": amount,
        "provider": provider,
        "pay_out": pay_out,
        "condition": {"field": "recipient_amount", "op": ">=", "threshold": threshold,
                      "currency": q["receive_currency"]},
        "current": {"recipient_amount": q["recipient_amount"], "quote_id": best["quote_id"],
                    "observed_at": q["observed_at"]},
        "channel": "telegram",
        "chat_id": chat_id,
        "message": message,
        "max_sends": MAX_SENDS,
        "created_at": now.isoformat(),
        "expires_at": (now + EXPIRY).isoformat(),
    }
    if label:
        data["label"] = label
    return Proposal(data)


def render(p: Proposal) -> str:
    """The text the person sees. It shows every field that the hash covers."""
    d = p.data
    c = d["condition"]
    return "\n".join([
        "=" * 72,
        "PRICE ALERT PROPOSAL (nothing is saved or sent yet)"
        + (f"  ***** {d['label']} *****" if d.get("label") else ""),
        f"  When {d['provider']} gives >= {c['threshold']} {c['currency']} for {d['amount']} USD on {d['corridor']}"
        + (f" ({d['pay_out']})" if d["pay_out"] else ""),
        f"  Now: {d['current']['recipient_amount']} {c['currency']} (quote {d['current']['quote_id']}, "
        f"observed {d['current']['observed_at']})",
        f"  Send to: Telegram chat {d['chat_id']}, at most {d['max_sends']} message(s), until {d['expires_at']}",
        f"  Message: {d['message']}",
        "Full proposal (this is what the hash covers):",
        json.dumps(d, indent=2, sort_keys=True, ensure_ascii=False),
        f"SHA-256: {p.sha256}",
        "=" * 72,
    ])


# --------------------------------------------------------------------------
# Store and gate
# --------------------------------------------------------------------------


class AlertStore:
    """Two append-only JSONL files: alerts.jsonl (alerts and their status lines), decisions.jsonl."""

    def __init__(self, directory: str | Path):
        self.dir = Path(directory)
        self.alerts_path = self.dir / "alerts.jsonl"
        self.decisions_path = self.dir / "decisions.jsonl"

    @contextmanager
    def locked(self):
        """Serialize local CLI decisions and delivery across processes. Close releases the lock."""
        import fcntl  # Local alert commands require macOS or Linux.

        self.dir.mkdir(parents=True, exist_ok=True)
        with (self.dir / ".alerts.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            yield

    def _append(self, path: Path, obj: dict[str, Any]) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(obj, separators=(",", ":"), ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())

    @staticmethod
    def _read(path: Path) -> list[dict[str, Any]]:
        if not path.exists():
            return []
        with open(path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]

    def decisions(self) -> list[dict[str, Any]]:
        return self._read(self.decisions_path)

    def alerts(self) -> list[dict[str, Any]]:
        """Each alert with its latest status and send count."""
        out: dict[str, dict[str, Any]] = {}
        for rec in self._read(self.alerts_path):
            if rec.get("type") == "alert":
                out[rec["id"]] = {**rec, "status": "active", "sends": 0}
            elif rec.get("type") == "status" and rec.get("id") in out:
                out[rec["id"]]["status"] = rec["status"]
                out[rec["id"]]["sends"] = rec.get("sends", out[rec["id"]]["sends"])
        return list(out.values())

    def mark(self, alert_id: str, now: datetime, **fields: Any) -> None:
        self._append(self.alerts_path, {"type": "status", "id": alert_id, "at": now.isoformat(), **fields})

    def decide(self, p: Proposal, shown_hash: str, decision: str, now: datetime | None = None) -> None:
        """Record a human decision. Only approve with the shown hash makes an alert (G1–G6)."""
        with self.locked():
            self._decide(copy.deepcopy(p), shown_hash, decision, now or datetime.now(timezone.utc))

    def _decide(self, p: Proposal, shown_hash: str, decision: str, now: datetime) -> None:
        actual = p.sha256
        line = {"at": now.isoformat(), "decision": decision, "sha256": shown_hash, "corridor": p.data.get("corridor"),
                "provider": p.data.get("provider"),
                "threshold": (p.data.get("condition") or {}).get("threshold")}

        def reject(reason: str) -> None:
            self._append(self.decisions_path, {**line, "decision": "rejected", "asked": decision,
                                               "reason": reason, "proposal_sha256": actual})
            raise GateError(f"Decision rejected: {reason}. Nothing was created.")

        if decision not in DECISIONS:
            reject("unknown_decision")
        if shown_hash != actual:
            reject("hash_mismatch")
        if decision == "approve":
            if now >= datetime.fromisoformat(p.data["expires_at"]):
                reject("expired")
            if any(d["decision"] == "approve" and d["sha256"] == actual for d in self.decisions()):
                reject("already_approved")
            self._append(self.alerts_path, {"type": "alert", "id": actual[:16], "sha256": actual,
                                            "approved_at": now.isoformat(), "data": copy.deepcopy(p.data)})
        self._append(self.decisions_path, line)


# --------------------------------------------------------------------------
# Senders
# --------------------------------------------------------------------------


class Sender(Protocol):
    def send(self, chat_id: str, text: str) -> None: ...


class TelegramSender:
    """Sends with the Telegram Bot API, only to allowed chat ids. The token is never shown."""

    def __init__(self, token: str, allowed_chat_ids: set[str] | frozenset[str],
                 transport: httpx.BaseTransport | None = None, timeout_s: float = 10.0):
        if not token:
            raise ValueError("TELEGRAM_BOT_TOKEN is not set")
        self.__token = token
        self.allowed = frozenset(str(c) for c in allowed_chat_ids)
        self._http = httpx.Client(base_url="https://api.telegram.org", transport=transport, timeout=timeout_s,
                                  follow_redirects=False)

    def __repr__(self) -> str:
        return f"TelegramSender(allowed_chat_ids={sorted(self.allowed)})"

    def send(self, chat_id: str, text: str) -> None:
        if str(chat_id) not in self.allowed:
            raise SendError("The chat id is not in TELEGRAM_ALLOWED_CHAT_IDS. Nothing was sent.")
        try:
            resp = self._http.post(f"/bot{self.__token}/sendMessage", json={"chat_id": str(chat_id), "text": text})
        except httpx.HTTPError as e:
            # httpx error text can hold the URL, and the URL holds the token: drop the cause.
            raise DeliveryUnknown(f"Telegram is not reachable ({type(e).__name__}).") from None
        try:
            result = resp.json()
        except ValueError:
            result = None
        if resp.status_code >= 500 or not isinstance(result, dict) or type(result.get("ok")) is not bool:
            raise DeliveryUnknown("Cannot verify Telegram delivery.")
        if result["ok"] and not resp.is_success:
            raise DeliveryUnknown("Conflicting Telegram delivery status.")
        if not result["ok"]:
            raise SendError(f"Telegram refused the message (HTTP {resp.status_code}).")


class OutboxSender:
    """Dry run: writes each message to a file. Sends nothing."""

    def __init__(self, directory: str | Path):
        self.dir = Path(directory)

    def send(self, chat_id: str, text: str) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        (self.dir / f"{stamp}-telegram-{chat_id}.txt").write_text(text + "\n", encoding="utf-8")


# --------------------------------------------------------------------------
# Check
# --------------------------------------------------------------------------


def run_check(store: AlertStore, client: ReminxClient, sender: Sender, now: datetime | None = None) -> list[dict[str, Any]]:
    """Check each active alert once. Reads Reminx; sends only for an intact, approved alert (C1–C5)."""
    with store.locked():
        return _check_locked(store, client, sender, lambda: now or datetime.now(timezone.utc))


def _check_locked(store: AlertStore, client: ReminxClient, sender: Sender, clock: Callable[[], datetime]) -> list[dict[str, Any]]:
    preview = isinstance(sender, OutboxSender)
    approvals = {line["sha256"]: line for line in store.decisions() if line.get("decision") == "approve"}
    events: list[dict[str, Any]] = []

    def mark(a: dict[str, Any], status: str, sends: int | None = None) -> None:
        if not preview:
            store.mark(a["id"], clock(), status=status, sends=a["sends"] if sends is None else sends)

    def event(a: dict[str, Any], outcome: str, **extra: Any) -> None:
        events.append({"alert_id": a["id"], "outcome": outcome, **extra})
        if preview:
            return
        store._append(store.alerts_path, {"type": "check", "id": a["id"], "at": clock().isoformat(),
                                          "outcome": outcome, **extra})

    for a in store.alerts():
        if a["status"] != "active":
            continue
        d = a["data"]
        if sha256_of(d) != a["sha256"] or a["id"] != a["sha256"][:16]:
            mark(a, "integrity_failed")
            event(a, "integrity_failed")
            continue
        decision = approvals.get(a["sha256"])
        expected = {"at": a["approved_at"], "corridor": d["corridor"], "provider": d["provider"],
                    "threshold": d["condition"]["threshold"]}
        if not decision or any(decision.get(k) != v for k, v in expected.items()):
            mark(a, "approval_missing")
            event(a, "approval_missing")
            continue
        expires = datetime.fromisoformat(d["expires_at"])
        if clock() >= expires:
            mark(a, "expired")
            event(a, "expired")
            continue
        try:
            raw = _compare(client, d["corridor"], d["amount"], d["pay_out"])
        except ToolError as e:
            event(a, "api_error", reason=str(e))
            continue
        best = _best_quote(raw, d["provider"], d["pay_out"])
        if best is None:
            event(a, "no_data")
            continue
        q = best["quote"]
        if q.get("receive_currency") != d["condition"]["currency"]:
            event(a, "currency_mismatch")
            continue
        if Decimal(q["recipient_amount"]) < Decimal(d["condition"]["threshold"]):
            event(a, "not_met", recipient_amount=q["recipient_amount"])
            continue
        text = d["message"].format(recipient_amount=q["recipient_amount"], quote_id=best["quote_id"],
                                   observed_at=q["observed_at"])
        if clock() >= expires:  # The quote request can cross the deadline.
            mark(a, "expired")
            event(a, "expired")
            continue
        if preview:
            sender.send(d["chat_id"], text)
            event(a, "preview", quote_id=best["quote_id"])
            continue
        # Persist the claim before external I/O. A crash leaves the alert blocked for review.
        mark(a, "delivery_unknown")
        try:
            sender.send(d["chat_id"], text)
        except DeliveryUnknown as e:
            event(a, "delivery_unknown", reason=str(e))
            continue
        except SendError as e:
            mark(a, "active")
            event(a, "send_failed", reason=str(e))
            continue
        sends = a["sends"] + 1
        mark(a, "sent", sends)
        event(a, "sent", recipient_amount=q["recipient_amount"], quote_id=best["quote_id"])
    return events


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    from . import config

    parser = argparse.ArgumentParser(description="Reminx price alerts.")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="Show the alerts and their status.")
    chk = sub.add_parser("check", help="Check active alerts once; send for each alert that is met.")
    chk.add_argument("--dry-run", action="store_true", help="Write messages to state/outbox; send nothing.")
    args = parser.parse_args(argv)

    cfg = config.load()
    store = AlertStore(cfg.state_dir)
    if args.cmd == "list":
        for a in store.alerts():
            d = a["data"]
            print(f"{a['id']}  {a['status']:<16} {d['provider']} {d['corridor']} {d['amount']} USD "
                  f">= {d['condition']['threshold']} {d['condition']['currency']}  until {d['expires_at']}")
        return 0

    if args.dry_run:
        sender: Sender = OutboxSender(os.path.join(cfg.state_dir, "outbox"))
    else:
        if not cfg.telegram_bot_token or not cfg.telegram_allowed_chat_ids:
            print("Set TELEGRAM_BOT_TOKEN and TELEGRAM_ALLOWED_CHAT_IDS in agent/.env, or use --dry-run.")
            return 64
        sender = TelegramSender(cfg.telegram_bot_token, set(cfg.telegram_allowed_chat_ids))
    client = ReminxClient(cfg.api_url, cfg.http_timeout_s)
    events = run_check(store, client, sender)
    for e in events:
        print(json.dumps(e, ensure_ascii=False))
    print(f"{len(events)} active alert(s) checked" + (" (dry run: nothing sent)" if args.dry_run else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
