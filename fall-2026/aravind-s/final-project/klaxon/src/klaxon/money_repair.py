"""A person's commands for a proven repair plan (week 9, item 1): make repair-apply and make repair-undo.

Klaxon's only write is a rollback, and money repairs stay proposals (Aravind's decision of 2026-10-19). After a
passed verification, the repair proof (klaxon.checks.repair) may leave a plan in the run's folder: the double
postings to reverse, proven on a copy of the ledger, with nothing written. Applying it is a person's call, typed in
a person's own terminal, never Klaxon's:

    make repair-apply RUN=<folder>
        1. The plan is read and checked whole: proven, not refused, and its SHA-256 and id its own. A plan already
           applied is not applied again.
        2. It is shown, and the person types its id to apply it; anything else applies nothing. A process with no
           terminal (Claude's shell, for one) is refused, as by make approve.
        3. Then one transaction, as ledger_writer, a role that may add ledger rows and never change or delete one,
           at REPEATABLE READ: one snapshot of the books, plus what the transaction itself writes.
           a. The snapshot is taken, and only then are the provider's records read, up to the plan's cutoff: so
              whatever the books hold from the provider is in those records, as in the money check
              (klaxon.checks.live), and a payment made meanwhile cannot look like a posting it never sent.
           b. The double postings are found again, at the plan's cutoff, by the code that planned them: on any
              difference from the plan, it refuses, and nothing is written.
           c. Every event with a posting that counts but no row in processed_events gets one (the naive handler
              keeps none), so a late copy of its webhook is not booked again (DECISIONS, 2026-11-26, default (c)).
           d. Each planned posting is reversed: a new posting, every line flipped, pointing at it.
           e. Invariants 1 to 3 run again at the plan's cutoff. It commits only if all three pass.
        4. What it wrote is saved in the folder (repair-applied.json), once.

    make repair-undo RUN=<folder>
        For an applied plan: its id typed again, then one transaction, the same way. The record must list exactly
        the plan's reversals, and each must still be the repair's own (its description names the plan). Each posting
        the repair reversed is posted again, as a new posting with its own lines (a reversal cannot itself be
        reversed). It commits only if the books are as they were before the repair: balanced, the same double
        postings, and the same money off. processed_events keeps the repair's rows: those events are booked either
        way, and ledger_writer cannot delete. Saved as repair-undone.json, once.

A webhook of a planned event booked by the ledger consumer at the same moment is either seen by the snapshot (and the
plan no longer matches), or makes the database refuse the transaction (a serialization failure), or waits behind the
repair's processed_events row and is then skipped. Refused, nothing is written, and the command can be run again.

Every step goes to the run's repair log (repair-log.jsonl), with times and never the Mac's user name. A step inside
the transaction is logged as not committed; the last line says whether it committed. The gate's own log is not
written: it is the record of the approval, and the postmortem reads it.

The SQL runs on the live ledger (PostgreSQL) and on the first piece's SQLite ledger, which has the same tables and
names, so the offline tests run this code itself; the two differ only in placeholders and two columns (Books).

Its limits, said plainly. As with make approve, any process running as Aravind can type the id, or write the files;
that Klaxon never repairs money is a rule. A repair stopped after its commit but before its last log line leaves the
books repaired, with no "repair applied" line and no record: a second apply then finds no double posting and refuses,
and each reversal's description names the plan. The proof shown before the id is typed is the plan file's own (its
SHA-256 covers the reversals and the cutoff, not the proof); the transaction checks the books again either way.

Run: python -m klaxon.money_repair apply FOLDER     (make repair-apply RUN=FOLDER)
     python -m klaxon.money_repair undo FOLDER      (make repair-undo RUN=FOLDER)
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import sys
import time
from collections import Counter
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import psycopg
from psycopg.conninfo import conninfo_to_dict

from klaxon.agent import gate
from klaxon.agent.tools import clean_text
from klaxon.checks import live, repair
from klaxon.checks.money import ProviderRecords, check_money, format_cents
from klaxon.patient.ledger import Line, check_lines
from klaxon.traffic import LOCAL_HOSTS

APPLIED, UNDONE = "repair-applied.json", "repair-undone.json"
REPAIR_LOG = "repair-log.jsonl"  # the run's repair log: the plan, and every step of an apply or an undo
APPLIED_LABEL = "A repair plan, applied by a person with make repair-apply: what it wrote."
UNDONE_LABEL = "A repair plan's undo, by a person with make repair-undo: what it wrote."
# This Mac's view of the stack, as ledger_writer (compose.yaml). A local development password, not a secret.
WRITER_DSN = os.environ.get(
    "KLAXON_LEDGER_WRITER_DSN",
    "postgresql://ledger_writer:ledger-writer-dev-only@127.0.0.1:5432/klaxon?hostaddr=127.0.0.1",
)
REVERSAL_KEYS = {"event_id", "type", "payment_id", "amount_cents", "keep", "reverse"}
NOT_COMMITTED = "inside its transaction, not committed yet"


def _n(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


class RepairRefused(RuntimeError):
    """A plan that cannot be applied or undone, or books that differ from it: nothing is written."""


# The run's repair log.


def _clean(value: object) -> object:
    """A log field: text cleaned (hidden characters out, the home folder as ~, capped), and lists kept whole (they
    hold at most repair.MAX_REVERSALS postings), unlike the gate's log, which caps them."""
    if isinstance(value, str):
        return clean_text(value, 1000)
    if isinstance(value, Mapping):
        return {str(key): _clean(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [_clean(item) for item in value]
    return value if value is None or isinstance(value, bool | int | float) else clean_text(str(value), 1000)


def log(folder: Path, event: str, now: Callable[[], float] = time.time, **fields: object) -> None:
    """One line in the run's repair log, under an exclusive lock, with its time and never the Mac's user name."""
    record = {"at": gate.utc(now()), "event": event} | {key: _clean(value) for key, value in fields.items()}
    with open(Path(folder) / REPAIR_LOG, "a", encoding="utf-8") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


# The plan, as the proof saved it.


def read_plan(folder: Path) -> dict:
    """The folder's repair plan, checked whole: a proven plan, in the shape the proof writes, whose SHA-256 and id
    are its own. RepairRefused otherwise, saying why."""
    try:
        plan = json.loads((Path(folder) / repair.PLAN_FILE).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise RepairRefused("this folder holds no repair plan") from None
    except (OSError, ValueError):
        raise RepairRefused("the repair plan cannot be read") from None
    keys = {"id", "sha256", "cutoff", "reversals", "count", "cents", "proven", "refused"}
    if not isinstance(plan, dict) or not keys <= set(plan):
        raise RepairRefused("the file is not a repair plan")
    if plan["refused"] is not None:
        raise RepairRefused(f"there is no plan to apply: {_one_line(plan['refused'], 300)}")
    if plan["proven"] is not True:
        raise RepairRefused("the plan is not proven on a copy of the ledger, so it is never applied")
    reversals, cutoff = plan["reversals"], plan["cutoff"]
    if not isinstance(reversals, list) or not reversals or not all(_shaped(item) for item in reversals):
        raise RepairRefused("the plan's reversals are not in the shape the proof writes")
    if cutoff is not None and (not isinstance(cutoff, int) or isinstance(cutoff, bool)):
        raise RepairRefused("the plan's cutoff is not a time the money check writes")
    sha = repair.digest(cutoff, reversals)
    if plan["sha256"] != sha or plan["id"] != f"p-{sha[:4]}":
        raise RepairRefused("the plan was changed after the proof saved it: its SHA-256 is not its own")
    if plan["count"] != len(reversals) or plan["cents"] != sum(item["amount_cents"] for item in reversals):
        raise RepairRefused("the plan's totals do not match its reversals")
    return plan


def _shaped(item: object) -> bool:
    if not isinstance(item, dict) or set(item) != REVERSAL_KEYS:
        return False
    ids = (item["keep"], item["reverse"], item["amount_cents"])
    if not all(isinstance(n, int) and not isinstance(n, bool) and n > 0 for n in ids):
        return False
    texts = (item["event_id"], item["type"], item["payment_id"])
    return all(isinstance(text, str) for text in texts) and item["keep"] < item["reverse"]


def _read_record(folder: Path, name: str) -> dict | None:
    try:
        value = json.loads((Path(folder) / name).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        raise RepairRefused(f"{name} cannot be read") from None
    if not isinstance(value, dict):
        raise RepairRefused(f"{name} is not a record this command writes")
    return value


def _save_once(folder: Path, name: str, value: Mapping) -> None:
    """Write a record in the folder, once: a second is refused (FileExistsError)."""
    with (Path(folder) / name).open("x", encoding="utf-8") as out:
        json.dump(value, out, indent=2, sort_keys=True)
        out.write("\n")


# The ledger a repair writes.


@dataclass
class Books:
    """The ledger a repair writes: PostgreSQL as ledger_writer (the stack), or the first piece's SQLite ledger (the
    offline tests). The same tables and names; they differ in placeholders, and in posted_at and source, which
    PostgreSQL fills or keeps and SQLite does not have or default."""

    conn: Any
    postgres: bool

    def run(self, query: str, params: Sequence = ()) -> list[tuple]:
        """One statement, and the rows it returns: none for a statement that returns no rows (an INSERT without
        RETURNING), which psycopg refuses to fetch from. Placeholders are %s; SQLite gets ?."""
        cursor = self.conn.execute(query if self.postgres else query.replace("%s", "?"), tuple(params))
        return [] if cursor.description is None else list(cursor.fetchall())

    @contextmanager
    def transaction(self) -> Iterator[None]:
        """One database transaction: all of it, or none of it. On PostgreSQL, at the connection's isolation level
        (connect_writer: REPEATABLE READ); SQLite's BEGIN IMMEDIATE holds its write lock from the start."""
        if self.postgres:
            with self.conn.transaction():
                yield
            return
        self.conn.execute("BEGIN IMMEDIATE")
        try:
            yield
        except BaseException:
            self.conn.execute("ROLLBACK")
            raise
        self.conn.execute("COMMIT")

    def snapshot(self) -> None:
        """Take the transaction's snapshot now, with its first read (PostgreSQL takes it at the first statement)."""
        self.run("SELECT COUNT(*) FROM transactions")

    def post(self, event_id: str, payment_id: str, description: str, source: str, reverses: int | None) -> int:
        if self.postgres:
            query = (
                "INSERT INTO transactions (event_id, payment_id, description, source, reverses_transaction_id)"
                " VALUES (%s, %s, %s, %s, %s) RETURNING id"
            )
            params: tuple = (event_id, payment_id, description, source, reverses)
        else:
            query = (
                "INSERT INTO transactions (event_id, payment_id, description, posted_at, reverses_transaction_id)"
                " VALUES (%s, %s, %s, 0, %s) RETURNING id"
            )
            params = (event_id, payment_id, description, reverses)
        [(new,)] = self.run(query, params)
        return int(new)

    def add_lines(self, transaction_id: int, lines: Sequence[Line]) -> None:
        for line in lines:
            self.run(
                "INSERT INTO entries (transaction_id, account, side, amount_cents) VALUES (%s, %s, %s, %s)",
                (transaction_id, line.account, line.side, line.amount_cents),
            )

    def mark_processed(self) -> list[str]:
        """processed_events gets a row for every event with a posting that counts (not a reversal, not reversed,
        with lines) and no row yet. The events it added, sorted."""
        counts = (
            "FROM transactions t WHERE t.reverses_transaction_id IS NULL"
            " AND NOT EXISTS (SELECT 1 FROM transactions r WHERE r.reverses_transaction_id = t.id)"
            " AND EXISTS (SELECT 1 FROM entries e WHERE e.transaction_id = t.id)"
            " AND NOT EXISTS (SELECT 1 FROM processed_events p WHERE p.event_id = t.event_id)"
        )
        if self.postgres:
            query = f"INSERT INTO processed_events (event_id) SELECT DISTINCT t.event_id {counts}"
        else:
            query = f"INSERT INTO processed_events (event_id, processed_at) SELECT DISTINCT t.event_id, 0 {counts}"
        return sorted(
            str(event_id) for (event_id,) in self.run(query + " ON CONFLICT (event_id) DO NOTHING RETURNING event_id")
        )

    def transaction_row(self, transaction_id: int) -> tuple[str, str, int | None, str] | None:
        """A transaction's event, payment, the posting it reverses (None: it reverses none) and its description."""
        rows = self.run(
            "SELECT event_id, payment_id, reverses_transaction_id, description FROM transactions WHERE id = %s",
            (transaction_id,),
        )
        return None if not rows else (str(rows[0][0]), str(rows[0][1]), rows[0][2], str(rows[0][3]))

    def reversal_of(self, transaction_id: int) -> int | None:
        rows = self.run("SELECT id FROM transactions WHERE reverses_transaction_id = %s", (transaction_id,))
        return None if not rows else int(rows[0][0])

    def lines(self, transaction_id: int) -> list[Line]:
        rows = self.run(
            "SELECT account, side, amount_cents FROM entries WHERE transaction_id = %s ORDER BY id", (transaction_id,)
        )
        return [Line(str(account), str(side), int(cents)) for account, side, cents in rows]


def require_local_writer(dsn: str) -> None:
    """Refuse unless the ledger written is this Mac's, by host and by hostaddr (libpq would take PGHOSTADDR)."""
    params = conninfo_to_dict(dsn)
    if params.get("host", "") not in LOCAL_HOSTS or params.get("hostaddr", "") not in LOCAL_HOSTS:
        raise RepairRefused("refusing: the ledger a repair writes must be this Mac's, by host and by hostaddr")


@contextmanager
def connect_writer(dsn: str = WRITER_DSN) -> Iterator[Books]:
    """The live ledger as ledger_writer: autocommit, so each Books.transaction() is the only transaction, and each
    at REPEATABLE READ, one snapshot from its first read."""
    require_local_writer(dsn)
    with psycopg.connect(dsn, autocommit=True, connect_timeout=5) as conn:
        conn.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
        yield Books(conn, postgres=True)


def read_provider(cutoff: int | None) -> ProviderRecords:
    """The provider's records, as the money check reads them, with its balance as of the plan's cutoff."""
    live.require_local_sources()
    return live.ProviderAPI(as_of=cutoff)


# Apply.


def _proven(provider: ProviderRecords, books: Books, cutoff: int | None) -> dict[str, dict]:
    report = check_money(provider, books.conn, cutoff=cutoff)
    return {i.name: {"passed": i.passed, "summary": i.summary} for i in report.invariants if i.name in repair.PROVEN_BY}


def found_again(plan: Mapping, provider: ProviderRecords, books: Books) -> tuple[list[dict], int]:
    """The double postings the books hold now, at the plan's cutoff, found by the code that planned them, and how
    far the books are from the provider (the money off). Refused (RepairRefused) when they are not exactly the
    plan's."""
    report = check_money(provider, books.conn, cutoff=plan["cutoff"])
    try:
        now = repair.reversals_from(report)
    except repair.Refused as exc:
        raise RepairRefused(f"the books no longer hold the plan's double postings: {exc}") from None
    if now != plan["reversals"]:
        raise RepairRefused(f"the books no longer hold exactly the plan's double postings: {_difference(plan, now)}")
    return now, int(report.money_off_cents)


def _difference(plan: Mapping, now: Sequence[Mapping]) -> str:
    planned = {(item["event_id"], item["keep"], item["reverse"]) for item in plan["reversals"]}
    found = {(item["event_id"], item["keep"], item["reverse"]) for item in now}
    parts = []
    if found - planned:
        event, keep, reverse = sorted(found - planned)[0]
        parts.append(f"{len(found - planned)} not in the plan, such as {event} (#{reverse}, keeping #{keep})")
    if planned - found:
        event, keep, reverse = sorted(planned - found)[0]
        parts.append(f"{len(planned - found)} of the plan's no longer there, such as {event} (#{reverse})")
    return "; ".join(parts) or "the same postings, said differently"


def flip(lines: Sequence[Line]) -> list[Line]:
    """A reversal's lines: every line of the posting, on the other side."""
    return [Line(line.account, "credit" if line.side == "debit" else "debit", line.amount_cents) for line in lines]


def reversal_description(original: int, plan_id: str) -> str:
    """How a repair's reversal describes itself: its posting, why, and its plan (the undo checks it)."""
    return f"reversal of #{original}: {repair.REASON} (repair plan {plan_id})"


def reverse(books: Books, item: Mapping, plan_id: str) -> int:
    """Reverse one planned posting, after checking it is still what the plan says: a posting of its event, not a
    reversal, and not reversed. The new transaction's id."""
    original = int(item["reverse"])
    row = books.transaction_row(original)
    if row is None or row[0] != item["event_id"] or row[2] is not None:
        raise RepairRefused(f"#{original} is not a posting of {item['event_id']} the plan can reverse")
    if books.reversal_of(original) is not None:
        raise RepairRefused(f"#{original} is already reversed")
    lines = flip(books.lines(original))
    check_lines(item["event_id"], lines)
    new = books.post(row[0], row[1], reversal_description(original, plan_id), f"make repair-apply {plan_id}", original)
    books.add_lines(new, lines)
    return new


def apply_plan(
    plan: Mapping, books: Books, provider: Callable[[int | None], ProviderRecords], step: Callable[..., None]
) -> dict:
    """Steps a to e of the module docstring, in one transaction: committed only if invariants 1 to 3 pass after the
    reversals. What it wrote; RepairRefused (and nothing written) otherwise. provider(cutoff) reads the provider's
    records; step(name, **fields) logs each step."""
    with books.transaction():
        books.snapshot()  # first: whatever these books hold from the provider is then in the records read next
        records = provider(plan["cutoff"])
        again, off = found_again(plan, records, books)
        step("found again", matches_plan=True, count=len(again), money_off_cents=off)
        added = books.mark_processed()
        step("processed_events", added=len(added), events=added)
        reversed_ = [{"reverse": int(item["reverse"]), "reversal": reverse(books, item, plan["id"])} for item in again]
        step("reversed", postings=[[item["reverse"], item["reversal"]] for item in reversed_])
        after = _proven(records, books, plan["cutoff"])
        failed = [name for name in repair.PROVEN_BY if not after[name]["passed"]]
        step("invariants after", passed={name: found["passed"] for name, found in after.items()})
        if failed:
            raise RepairRefused(f"after the reversals, {', '.join(failed)} still failed")
    return {"reversed": reversed_, "processed_events_added": added, "after": after, "money_off_before_cents": off}


def apply(
    folder: Path,
    open_terminal: Callable[[], gate.Terminal | None] = gate.Terminal.open,
    connect: Callable[[], AbstractContextManager[Books]] = connect_writer,
    provider: Callable[[int | None], ProviderRecords] = read_provider,
    now: Callable[[], float] = time.time,
) -> int:
    """make repair-apply: 0 when the plan was applied; 1 when nothing was (another answer, or applied before); 2
    when it was refused."""
    folder = Path(folder).expanduser()
    terminal = open_terminal()
    if terminal is None:
        return _refused(
            folder,
            "repair apply refused",
            "make repair-apply reads the answer from a terminal, and this process has none. Repairs are typed by a"
            " person",
            now,
        )
    try:
        plan = read_plan(folder)
        if _read_record(folder, APPLIED) is not None:
            terminal.write(f"Already applied: see {APPLIED}. Nothing to do.\n")
            return 1
    except RepairRefused as exc:
        return _refused(folder, "repair apply refused", str(exc), now)
    terminal.write(render(plan, folder))
    answer = terminal.ask(f"Type {plan['id']} to apply it. Anything else applies nothing: ")
    if answer.strip() != plan["id"]:
        log(folder, "repair not applied", now, plan=plan["id"], how=f"not the plan's id, {gate.TYPED}")
        terminal.write("Nothing was applied.\n")
        return 1
    log(folder, "repair apply began", now, plan=plan["id"], sha256=plan["sha256"], how=gate.TYPED)

    def step(name: str, **fields: object) -> None:
        log(folder, "repair step", now, plan=plan["id"], step=name, committed=False, note=NOT_COMMITTED, **fields)

    try:
        with connect() as books:
            done = apply_plan(plan, books, provider, step)
    except RepairRefused as exc:
        return _refused(folder, "repair apply refused", f"{exc}: nothing was written", now, terminal, plan["id"])
    except Exception as exc:  # the stack out of reach, the database refusing a row or the snapshot: nothing written
        why = f"{type(exc).__name__}: {clean_text(str(exc), 300)}: nothing was written"
        return _refused(folder, "repair apply refused", why, now, terminal, plan["id"])
    record = {
        "label": APPLIED_LABEL,
        "plan": plan["id"],
        "plan_sha256": plan["sha256"],
        "cutoff": plan["cutoff"],
        "applied_at": gate.utc(now()),
        "how": gate.TYPED,
    } | done
    log(
        folder,
        "repair applied",
        now,
        plan=plan["id"],
        committed=True,
        postings=[[item["reverse"], item["reversal"]] for item in done["reversed"]],
        processed_events_added=len(done["processed_events_added"]),
        after={name: found["passed"] for name, found in done["after"].items()},
    )
    terminal.write(
        f"Applied: {_n(len(done['reversed']), 'posting', 'postings')} reversed, {format_cents(plan['cents'])}, in one"
        " transaction. Invariants 1 to 3 passed after it.\n"
    )
    if _keep(folder, APPLIED, record, now, terminal, plan["id"]):
        terminal.write(f"Saved in {APPLIED}. To undo it: make repair-undo RUN={clean_text(str(folder))}\n")
    return 0


def _keep(
    folder: Path, name: str, value: Mapping, now: Callable[[], float], terminal: gate.Terminal, plan_id: str
) -> bool:
    """Save what a committed repair wrote. The books are written either way: a record that cannot be saved is said,
    and logged, never raised (the log's last lines name every posting)."""
    try:
        _save_once(folder, name, value)
    except OSError as exc:
        why = f"{name} could not be saved ({type(exc).__name__}); the transaction is committed"
        log(folder, "repair record not saved", now, plan=plan_id, why=why)
        terminal.write(f"Warning: {why}. The log's last lines name every posting.\n")
        return False
    return True


def _refused(
    folder: Path,
    event: str,
    why: str,
    now: Callable[[], float],
    terminal: gate.Terminal | None = None,
    plan_id: str | None = None,
) -> int:
    """Say a refusal, and log it when the folder holds a plan (never a log anywhere else)."""
    text = f"Refused: {_one_line(why, 600)}."
    if terminal is not None:
        terminal.write(text + "\n")
    print(text, file=sys.stderr)
    if (Path(folder) / repair.PLAN_FILE).is_file():
        log(folder, event, now, plan=plan_id, why=why, committed=False)
    return 2


def _one_line(text: object, limit: int = 1000) -> str:
    return " ".join(clean_text(str(text), limit).split())


def render(plan: Mapping, folder: Path) -> str:
    """The plan as a person reads it before typing its id: what it reverses, its proof, and what applying does."""
    cutoff = plan["cutoff"]
    when = "every record" if cutoff is None else f"records up to {live.utc(cutoff)} (the provider's clock)"
    lines = [
        f"A repair plan from Klaxon's verification: {plan['id']}, proven on a copy of the ledger. Nothing has been"
        " written yet.",
        f"Run: {_one_line(Path(folder).name, 200)}",
        f"It was made from the money check of {when}, and its SHA-256 is {plan['sha256']}.",
        f"It reverses {_n(plan['count'], 'posting', 'postings')}, {format_cents(plan['cents'])}: each event the"
        " provider sent once keeps its first posting.",
    ]
    for item in plan["reversals"]:
        lines.append(
            f"  {_one_line(item['event_id'], 64)}  {_one_line(item['type'], 40)}  {_one_line(item['payment_id'], 64)}"
            f"  {format_cents(item['amount_cents'])}  keep #{item['keep']}  reverse #{item['reverse']}"
        )
    after = plan.get("after_on_copy") or {}
    proof = ", ".join(
        f"{name} {'passed' if after.get(name, {}).get('passed') else 'FAILED'}" for name in repair.PROVEN_BY
    )
    lines += [
        f"On the copy, after the reversals, as the plan file says: {proof}.",
        "",
        "Applying it is one transaction, as ledger_writer (it adds rows, and never changes or deletes one):",
        "  1. the double postings are found again at the same cutoff; on any difference from this plan, nothing is"
        " written;",
        "  2. every event the ledger has booked with no row in processed_events gets one, so a late copy of its"
        " webhook is not booked again;",
        "  3. each posting above is reversed: a new posting, every line flipped;",
        "  4. invariants 1 to 3 run again; it commits only if all three pass.",
        f"Its undo: make repair-undo RUN={clean_text(str(folder))} posts each reversed posting again.",
        "",
    ]
    return "\n".join(lines)


# Undo.


def undo_plan(
    plan: Mapping,
    applied: Mapping,
    books: Books,
    provider: Callable[[int | None], ProviderRecords],
    step: Callable[..., None],
) -> dict:
    """The undo's transaction: each posting the repair reversed, posted again as a new posting with its own lines.
    Committed only if the books are as they were before the repair: balanced, the plan's events counted as many
    times, and the money off what it was."""
    with books.transaction():
        books.snapshot()  # first, as in apply_plan
        records = provider(plan["cutoff"])
        posted = []
        for pair in applied["reversed"]:
            original, reversal = int(pair["reverse"]), int(pair["reversal"])
            row, undone = books.transaction_row(original), books.transaction_row(reversal)
            if (  # the record lists exactly the plan's postings (_applied_record); each reversal must still be its own
                row is None
                or undone is None
                or undone[2] != original
                or undone[3] != reversal_description(original, plan["id"])
            ):
                raise RepairRefused(f"#{reversal} is no longer the repair's reversal of #{original}")
            lines = books.lines(original)
            check_lines(row[0], lines)
            description = f"posted again: undo of repair plan {plan['id']} (#{original} stays reversed by #{reversal})"
            new = books.post(row[0], row[1], description, f"make repair-undo {plan['id']}", None)
            books.add_lines(new, lines)
            posted.append({"reverse": original, "reversal": reversal, "posted_again": new})
        step("posted again", postings=[[item["reverse"], item["posted_again"]] for item in posted])
        report = check_money(records, books.conn, cutoff=plan["cutoff"])
        balanced = report.invariant("ledger_balanced").passed
        try:
            counted = Counter((item["event_id"], item["keep"]) for item in repair.reversals_from(report))
        except repair.Refused:
            counted = Counter()
        before = Counter((item["event_id"], item["keep"]) for item in plan["reversals"])
        off = int(report.money_off_cents)
        same_off = off == applied.get("money_off_before_cents")
        step("as before the repair", balanced=balanced, same_double_postings=counted == before, money_off_cents=off)
        if not balanced or counted != before or not same_off:
            raise RepairRefused("after posting them again, the books are not as they were before the repair")
    return {"posted_again": posted}


def _applied_record(folder: Path, plan: Mapping) -> dict:
    """The apply's record, checked against the plan: it names the plan, and lists exactly its reversals."""
    applied = _read_record(folder, APPLIED)
    if applied is None:
        raise RepairRefused("nothing was applied from this folder, so there is nothing to undo")
    if applied.get("plan") != plan["id"] or applied.get("plan_sha256") != plan["sha256"]:
        raise RepairRefused(f"{APPLIED} names another plan")
    pairs = applied.get("reversed")
    if not isinstance(pairs, list) or not pairs or not all(isinstance(pair, dict) for pair in pairs):
        raise RepairRefused(f"{APPLIED} lists no reversal")
    listed = sorted(pair.get("reverse") for pair in pairs if isinstance(pair.get("reverse"), int))
    if len(listed) != len(pairs) or listed != sorted(int(item["reverse"]) for item in plan["reversals"]):
        raise RepairRefused(f"{APPLIED} does not list exactly the plan's reversals")
    return applied


def undo(
    folder: Path,
    open_terminal: Callable[[], gate.Terminal | None] = gate.Terminal.open,
    connect: Callable[[], AbstractContextManager[Books]] = connect_writer,
    provider: Callable[[int | None], ProviderRecords] = read_provider,
    now: Callable[[], float] = time.time,
) -> int:
    """make repair-undo: 0 when the repair was undone; 1 when nothing was; 2 when it was refused."""
    folder = Path(folder).expanduser()
    terminal = open_terminal()
    if terminal is None:
        return _refused(
            folder,
            "repair undo refused",
            "make repair-undo reads the answer from a terminal, and this process has none. Repairs are typed by a"
            " person",
            now,
        )
    try:
        plan = read_plan(folder)
        applied = _applied_record(folder, plan)
        if _read_record(folder, UNDONE) is not None:
            terminal.write(f"Already undone: see {UNDONE}. Nothing to do.\n")
            return 1
    except RepairRefused as exc:
        return _refused(folder, "repair undo refused", str(exc), now)
    count = len(applied["reversed"])
    terminal.write(
        "\n".join(
            [
                f"Undo repair plan {plan['id']}, applied at {_one_line(applied.get('applied_at'), 40)}.",
                f"Each of its {_n(count, 'reversed posting is', 'reversed postings are')} posted again, as a new posting"
                " with its own lines (a reversal cannot itself be reversed). The double postings come back: the books"
                " as they were before the repair.",
                "processed_events keeps the rows the repair added: those events are booked either way.",
                "",
            ]
        )
    )
    answer = terminal.ask(f"Type {plan['id']} to undo it. Anything else changes nothing: ")
    if answer.strip() != plan["id"]:
        log(folder, "repair not undone", now, plan=plan["id"], how=f"not the plan's id, {gate.TYPED}")
        terminal.write("Nothing was changed.\n")
        return 1
    log(folder, "repair undo began", now, plan=plan["id"], how=gate.TYPED)

    def step(name: str, **fields: object) -> None:
        log(folder, "repair step", now, plan=plan["id"], step=name, committed=False, note=NOT_COMMITTED, **fields)

    try:
        with connect() as books:
            done = undo_plan(plan, applied, books, provider, step)
    except RepairRefused as exc:
        return _refused(folder, "repair undo refused", f"{exc}: nothing was written", now, terminal, plan["id"])
    except Exception as exc:
        why = f"{type(exc).__name__}: {clean_text(str(exc), 300)}: nothing was written"
        return _refused(folder, "repair undo refused", why, now, terminal, plan["id"])
    postings = [[item["reverse"], item["posted_again"]] for item in done["posted_again"]]
    log(folder, "repair undone", now, plan=plan["id"], committed=True, postings=postings)
    terminal.write(f"Undone: {_n(len(postings), 'posting', 'postings')} posted again, in one transaction.\n")
    record = {"label": UNDONE_LABEL, "plan": plan["id"], "undone_at": gate.utc(now()), "how": gate.TYPED} | done
    if _keep(folder, UNDONE, record, now, terminal, plan["id"]):
        terminal.write(f"Saved in {UNDONE}.\n")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m klaxon.money_repair", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name, what in (("apply", "apply a run's proven repair plan"), ("undo", "undo a repair plan applied before")):
        command = commands.add_parser(name, help=f"{what}, typed in your own terminal")
        command.add_argument("folder", type=Path, help="the run's folder (make repair-apply RUN=...)")
    args = parser.parse_args(argv)
    return apply(args.folder) if args.command == "apply" else undo(args.folder)


if __name__ == "__main__":
    raise SystemExit(main())
