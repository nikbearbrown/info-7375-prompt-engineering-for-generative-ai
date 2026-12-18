"""A demo of the repair proof and its two commands, offline (week 9, item 1): the first piece's books, in memory. No
Docker, no model, and nothing on this Mac's stack changes.

    make repair-demo     in your own terminal: the books, the plan, then make repair-apply's code, then
                         make repair-undo's; you type the plan's id for each

1. The first piece's duplicate-webhook demo (seed 7): the provider sends one webhook twice, and the naive handler books
   it twice in its SQLite ledger. The money check fails.
2. The repair proof plans the reversal and proves it on a copy of the ledger, as verification does after a passed
   rollback. The plan, and every step's log line, go in a temporary folder printed at the start.
3. make repair-apply's own code, on these books: it shows the plan, and you type its id to apply it (anything else
   applies nothing). Then the money check again, and a late copy of the webhook, which the idempotent handler skips.
4. make repair-undo's own code, the same way: the double posting comes back, as it was before the repair.

The commands are the real ones (klaxon.money_repair.apply and undo), given these books instead of the live ledger,
and the demo's provider records instead of the provider's API. As make approve, they read the answer from a terminal
only, so a process without one cannot apply or undo anything.

Run: python -m klaxon.demo.repair_demo
"""

from __future__ import annotations

import sys
import tempfile
from collections.abc import Callable
from contextlib import nullcontext
from pathlib import Path

from klaxon import money_repair
from klaxon.agent import gate
from klaxon.agent.tools import clean_text
from klaxon.checks import repair
from klaxon.checks.money import check_money, format_cents
from klaxon.demo import duplicate_webhook
from klaxon.patient.ledger import WebhookEndpoint
from klaxon.patient.provider import FakeProvider

BANNER = (
    "SIMULATION: the first piece's made-up books, in SQLite in memory (the duplicate-webhook demo, seed 7). No Docker,"
    " no model; this Mac's stack is not touched."
)


def money(result: duplicate_webhook.RunResult, when: str) -> str:
    """The money check on the demo's books, in a few lines."""
    report = check_money(result.provider, result.ledger.conn)
    lines = [f"{when}: the money check {'PASSED' if report.passed else 'FAILED'}"]
    lines += [f"  {'PASS' if i.passed else 'FAIL'}  {i.name:<20} {i.summary}" for i in report.invariants]
    if report.money_off_cents:
        lines.append(f"  our books are {format_cents(report.money_off_cents, signed=True)} off the provider's")
    return "\n".join(lines)


def late_copy(result: duplicate_webhook.RunResult, event_id: str) -> str:
    """The provider sends the repaired event once more, to the idempotent handler: what came of it."""
    endpoint = WebhookEndpoint(
        result.ledger, duplicate_webhook.DEMO_SECRET, "idempotent", now=result.provider.clock.now
    )
    result.provider.clock.advance(1)
    status = endpoint(result.provider.signed_request(result.provider.event(event_id)))
    return f"A late copy of {event_id}'s webhook, to the idempotent handler: {status}, {endpoint.requests[-1].outcome}"


def main(
    open_terminal: Callable[[], gate.Terminal | None] = gate.Terminal.open,
    folder: Path | None = None,
    say: Callable[[str], None] = print,
) -> int:
    say(BANNER)
    result = duplicate_webhook.run("naive", seed=7)
    folder = Path(folder) if folder is not None else Path(tempfile.mkdtemp(prefix="klaxon-repair-demo-"))
    say(f"The demo's folder: {clean_text(str(folder))}\n")
    say(money(result, "Before the repair") + "\n")
    plan = repair.make_plan(result.report, result.ledger.conn, result.provider)
    repair.save(folder, plan)
    say("The repair proof, as verification asks for it after a passed rollback:")
    say("\n".join(f"  {line}" for line in repair.say(plan)) + "\n")

    def books() -> nullcontext[money_repair.Books]:
        return nullcontext(money_repair.Books(result.ledger.conn, postgres=False))

    def records(cutoff: int | None) -> FakeProvider:
        return result.provider

    code = money_repair.apply(folder, open_terminal, books, records)
    if code != 0:
        say("Nothing was applied, so the demo ends here.")
        return code
    say("\n" + money(result, "After the repair"))
    say(late_copy(result, plan["reversals"][0]["event_id"]) + "\n")
    code = money_repair.undo(folder, open_terminal, books, records)
    if code == 0:
        say("\n" + money(result, "After the undo"))
    say(f"\nEvery step is in {clean_text(str(folder / money_repair.REPAIR_LOG))}.")
    return code


if __name__ == "__main__":
    sys.exit(main())
