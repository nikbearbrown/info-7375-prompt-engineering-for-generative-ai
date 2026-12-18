"""The repair proof (week 9, item 1): a plan for money booked twice, proven on a copy of the ledger. It writes nothing.

A rollback fixes the code, not the books. After fault 1's approved rollback (a ledger deploy without its dedupe), the
money check can still find events counted more than once. Here code, never the model, plans their repair:

    refused  unless invariant 1 (posted_exactly_once) failed and every one of its findings is an event the provider
             sent, counted two or more times. Anything else it found (a lost event, a posting the provider never sent)
             is a person's to repair: no plan, and it says why. Refused too above MAX_REVERSALS postings or MAX_CENTS.
    planned  each such event keeps its first posting, the lowest transaction id, and every later one is reversed.
    proven   the ledger's rows, read through the connection given (on the live stack, the money check's read-only
             role), are copied into the first piece's SQLite ledger (klaxon.patient.ledger), which has the same
             tables. The reversals are applied to the copy with Ledger.reverse, and the money check's invariants 1 to 3
             run again on it, against the same provider records and cutoff. Proven only if all three pass.

Nothing here writes to the ledger it reads: the copy lives in memory and is dropped. The plan names each reversal and
carries a SHA-256 over them and the cutoff, so a command that applies it can check, inside its own transaction, that
the books still hold exactly these double postings, and refuse otherwise.

When to plan is verification's call: after an action it passed, from its later money check, once that check settled
(week 9). No model is called. On the stack, plan_live reads the ledger again for the copy, through the read-only
role, in one snapshot (traffic may still flow, and two reads at different moments could hold a line whose posting
the copy lacks), and only then the provider's records, as the money check reads them (klaxon.checks.live): so every
posting in the copy has its event in those records, and one made since the check is not taken for one the provider
never sent.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

import psycopg

from klaxon.checks import live
from klaxon.checks.money import MoneyReport, ProviderRecords, SqlConnection, check_money, format_cents
from klaxon.patient.ledger import Ledger

LABEL = "A repair plan for money booked twice, proven on a copy of the ledger. It writes nothing."
PLAN_FILE = "repair-plan.json"
MAX_REVERSALS = 200  # DECISIONS, 2026-11-26, default (b)
MAX_CENTS = 2_000_000  # $20,000, the same default
PROVEN_BY = ("posted_exactly_once", "ledger_balanced", "matches_provider")  # invariants 1 to 3
REASON = "a double posting: the provider sent this event once"


def _n(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


class Refused(ValueError):
    """No plan: what the money check found is not money booked twice, or it is too much for one plan."""


def reversals_from(report: MoneyReport) -> list[dict]:
    """The reversals invariant 1's findings call for: each event counted two or more times keeps its lowest
    transaction id, and the rest are reversed. Refused when invariant 1 passed, or found anything else."""
    first = report.invariant(PROVEN_BY[0])
    if first.passed:
        raise Refused("invariant 1 passed: no event is counted more than once")
    out = []
    for item in first.evidence:
        times = item.get("times_posted")
        ids = item.get("transaction_ids")
        sent = "type" in item and item.get("expected") == 1
        if not sent or not isinstance(times, int) or times < 2 or not isinstance(ids, list) or len(ids) != times:
            problem = str(item.get("problem") or "a finding it cannot read")
            raise Refused(f"invariant 1 found {item.get('event_id')!s} {problem}: a person's to repair")
        kept, *extra = sorted(ids)
        for transaction_id in extra:
            out.append(
                {
                    "event_id": item["event_id"],
                    "type": item["type"],
                    "payment_id": item["payment_id"],
                    "amount_cents": item["amount_cents"],
                    "keep": kept,
                    "reverse": transaction_id,
                }
            )
    cents = sum(item["amount_cents"] for item in out)
    if len(out) > MAX_REVERSALS or cents > MAX_CENTS:
        raise Refused(
            f"{_n(len(out), 'reversal', 'reversals')}, {format_cents(cents)}: more than one plan may hold"
            f" ({MAX_REVERSALS} reversals, {format_cents(MAX_CENTS)})"
        )
    return out


def copy_ledger(source: SqlConnection) -> Ledger:
    """The source's transactions and entries, in a fresh SQLite ledger in memory, with the same transaction ids."""
    copy = Ledger()
    transactions = source.execute(
        "SELECT id, event_id, payment_id, description, reverses_transaction_id FROM transactions ORDER BY id"
    ).fetchall()
    entries = source.execute("SELECT transaction_id, account, side, amount_cents FROM entries ORDER BY id").fetchall()
    copy.conn.execute("BEGIN")
    try:
        copy.conn.executemany(
            "INSERT INTO transactions (id, event_id, payment_id, description, posted_at, reverses_transaction_id)"
            " VALUES (?, ?, ?, ?, 0, ?)",
            [(int(i), str(e), str(p), str(d), None if r is None else int(r)) for i, e, p, d, r in transactions],
        )
        copy.conn.executemany(
            "INSERT INTO entries (transaction_id, account, side, amount_cents) VALUES (?, ?, ?, ?)",
            [(int(t), str(a), str(s), int(c)) for t, a, s, c in entries],
        )
    except BaseException:
        copy.conn.execute("ROLLBACK")
        raise
    copy.conn.execute("COMMIT")
    return copy


def prove(
    reversals: Sequence[Mapping], source: SqlConnection, provider: ProviderRecords, cutoff: int | None
) -> dict[str, dict]:
    """The reversals, applied to a copy of the source; then invariants 1 to 3 on the copy, at the same cutoff."""
    copy = copy_ledger(source)
    for item in reversals:
        copy.reverse(int(item["reverse"]), reason=REASON, posted_at=0)
    after = check_money(provider, copy.conn, cutoff=cutoff)
    return {i.name: {"passed": i.passed, "summary": i.summary} for i in after.invariants if i.name in PROVEN_BY}


def digest(cutoff: int | None, reversals: Sequence[Mapping]) -> str:
    """The SHA-256 a plan is known by: over its cutoff and its reversals, as canonical JSON."""
    body = json.dumps({"cutoff": cutoff, "reversals": list(reversals)}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(body.encode()).hexdigest()


def not_made(report: MoneyReport, why: str) -> dict:
    """What there is when no plan was made: the plan's shape, with why."""
    return {
        "label": LABEL,
        "id": None,
        "sha256": None,
        "cutoff": report.cutoff,
        "before": {i.name: {"passed": i.passed, "summary": i.summary} for i in report.invariants},
        "reversals": [],
        "count": 0,
        "cents": 0,
        "after_on_copy": None,
        "proven": False,
        "refused": why,
    }


def make_plan(report: MoneyReport, source: SqlConnection, provider: ProviderRecords) -> dict:
    """A repair plan for the double postings report found, proven on a copy of source, or the reason there is none.
    report must come from source and provider, at report.cutoff."""
    try:
        reversals = reversals_from(report)
    except Refused as exc:
        return not_made(report, str(exc))
    sha = digest(report.cutoff, reversals)
    plan = not_made(report, "") | {
        "id": f"p-{sha[:4]}",
        "sha256": sha,
        "reversals": reversals,
        "count": len(reversals),
        "cents": sum(item["amount_cents"] for item in reversals),
        "refused": None,
    }
    try:
        after = prove(reversals, source, provider, report.cutoff)
    except (ValueError, sqlite3.Error) as exc:  # a reversal the copy refuses, or rows it cannot hold
        return plan | {"refused": f"the copy could not take the reversals ({type(exc).__name__}: {exc})"}
    proven = all(after[name]["passed"] for name in PROVEN_BY)
    return plan | {"after_on_copy": after, "proven": proven}


def read_provider(as_of: int | None) -> ProviderRecords:
    """The provider's records, as the money check reads them, with its balance as of the cutoff."""
    return live.ProviderAPI(as_of=as_of)


def plan_live(
    result: live.LiveCheck,
    readonly_dsn: str = live.READONLY_DSN,
    provider: Callable[[int | None], ProviderRecords] = read_provider,
) -> dict:
    """make_plan for a money check of the live stack (klaxon.checks.live.check_live), from its report: the ledger read
    again for the copy, as klaxon_readonly, in one snapshot, then the provider's records, read after that snapshot
    is taken, with the balance as of the same cutoff. A posting made since that check, of an event up to its cutoff,
    leaves the plan not proven; one of a newer event is left for the next check, as in the money check. Raises when
    the ledger or the provider cannot be read."""
    live.require_local_sources(readonly_dsn=readonly_dsn)  # this Mac only, as the money check itself
    with psycopg.connect(readonly_dsn, connect_timeout=5) as conn:
        conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ  # one snapshot for every read of the copy
        conn.read_only = True
        conn.execute("SELECT COUNT(*) FROM transactions").fetchone()  # the snapshot is taken here, before the provider
        return make_plan(result.report, conn, provider(result.report.cutoff))


def say(plan: Mapping) -> list[str]:
    """The plan, in the words verification's report uses."""
    if plan["refused"] is not None:
        return [f"No repair plan: {plan['refused']}."]
    what = f"reverse {_n(plan['count'], 'posting', 'postings')} ({format_cents(plan['cents'])})"
    if not plan["proven"]:
        failed = [name for name, found in plan["after_on_copy"].items() if not found["passed"]]
        return [f"A repair plan ({plan['id']}) to {what} is NOT proven: on the copy, {', '.join(failed)} still failed."]
    return [
        f"A repair plan ({plan['id']}), proven on a copy of the ledger: {what}. On the copy, every event is posted"
        " exactly once, the ledger is balanced, and it matches the provider. Nothing was written.",
        "Applying it is a person's call.",
    ]


def save(folder: Path, plan: Mapping) -> Path:
    """Write the plan in the run's folder, once: a second plan for the same run is refused (FileExistsError)."""
    path = Path(folder) / PLAN_FILE
    with path.open("x", encoding="utf-8") as out:
        json.dump(plan, out, indent=2, sort_keys=True)
        out.write("\n")
    return path
