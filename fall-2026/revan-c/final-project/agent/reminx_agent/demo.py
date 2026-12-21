"""SEEDED DEMO of the price-alert gate. Prices come from fixture files, not from Reminx.

    cd agent && uv run python -m reminx_agent.demo            (dry run: the message goes to state/demo/outbox)
    cd agent && uv run python -m reminx_agent.demo --send     (sends the message with Telegram)

What is real: build_proposal, render, the gate prompt (cli.gate), AlertStore, run_check, the sender.
What is seeded: the two /v1/compare responses (fixtures/demo/*.json). The price "changes" from
1977.11 to 1995.50 MXN between them, so the check finds the condition true.
No model is called. The label "SEEDED DEMO" is in the proposal, its hash and the message.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import httpx

from . import config
from .alerts import AlertStore, OutboxSender, Sender, TelegramSender, build_proposal, run_check
from .cli import gate
from .tools import ReminxClient

LABEL = "SEEDED DEMO"
FIXTURES = Path(__file__).resolve().parent.parent / "fixtures" / "demo"
ARGS = {"corridor": "US-MX", "amount": "100", "provider": "wise", "threshold": "1990"}


def fixture_client(name: str) -> ReminxClient:
    """A ReminxClient that answers POST /v1/compare with one fixture file. Nothing goes to the network."""
    data = json.loads((FIXTURES / name).read_text(encoding="utf-8"))

    def handle(req: httpx.Request) -> httpx.Response:
        if req.method == "POST" and req.url.path == "/v1/compare":
            return httpx.Response(200, json=data)
        return httpx.Response(404, json={"error": {"code": "not_found", "message": "not in the demo fixtures"}})

    return ReminxClient("https://seeded-demo.invalid", transport=httpx.MockTransport(handle))


def run_demo(store: AlertStore, sender: Sender, chat_id: str, read: Callable[[str], str] = input,
             now: Callable[[], datetime] = lambda: datetime.now(timezone.utc)) -> dict:
    print("*" * 72)
    print(f"{LABEL}: the prices below come from fixture files, not from Reminx.")
    print("The gate, the alert store, the check and the sender are the real code.")
    print("*" * 72)

    print("\nStep 1: build a proposal (fixture price 1977.11 MXN, threshold 1990 MXN).")
    p = build_proposal(fixture_client("compare-us-mx-100-before.json"), dict(ARGS), chat_id=chat_id, now=now(),
                       label=LABEL)

    print("\nStep 2: the human gate.")
    [decision] = gate([p], store, read=read, now=now)
    if decision != "approve":
        print("\nNo approval, so no alert and no message. Demo ends.")
        return {"decision": decision, "checks": []}

    print("\nStep 3: check the alert (fixture price is now 1995.50 MXN).")
    first = run_check(store, fixture_client("compare-us-mx-100-after.json"), sender, now=now())
    for e in first:
        print(json.dumps(e))

    if not first or first[0]["outcome"] != "sent":
        print("No confirmed delivery. The demo stops here.")
        return {"decision": decision, "checks": [first]}

    print("\nStep 4: check again. The alert sent its one message, so nothing is sent.")
    second = run_check(store, fixture_client("compare-us-mx-100-after.json"), sender, now=now())
    for e in second:
        print(json.dumps(e))
    print(f"({len(second)} active alert(s) checked)")
    return {"decision": decision, "checks": [first, second]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="SEEDED DEMO of the price-alert gate (fixture prices).")
    parser.add_argument("--send", action="store_true", help="Send with Telegram. Default: write to the outbox.")
    args = parser.parse_args(argv)
    cfg = config.load()
    demo_dir = os.path.join(cfg.state_dir, "demo")
    os.makedirs(demo_dir, exist_ok=True)
    # A later --send must never process an earlier demo approval.
    demo_dir = tempfile.mkdtemp(prefix="run-", dir=demo_dir)
    store = AlertStore(demo_dir)
    if args.send:
        if not (cfg.telegram_bot_token and cfg.telegram_chat_id and cfg.telegram_allowed_chat_ids):
            print("Set TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID and TELEGRAM_ALLOWED_CHAT_IDS in agent/.env.")
            return 64
        sender: Sender = TelegramSender(cfg.telegram_bot_token, set(cfg.telegram_allowed_chat_ids))
        chat_id = cfg.telegram_chat_id
    else:
        sender = OutboxSender(os.path.join(demo_dir, "outbox"))
        chat_id = "demo-chat"
    run_demo(store, sender, chat_id)
    print(f"\nDemo state: {demo_dir}" + ("" if args.send else " (dry run: nothing was sent)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
