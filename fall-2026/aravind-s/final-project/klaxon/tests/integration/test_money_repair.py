"""The repair proof, make repair-apply and make repair-undo on PostgreSQL (week 9, item 1): make up, then
make test-integration.

Each test gets a scratch database built from the schema, with the stack's roles (tests/integration/conftest.py), so
the stack's own data is never touched. The naive handler (PgLedger, as ledger_writer) books one webhook twice. The
proof reads the ledger as klaxon_readonly, in one snapshot, and proves its plan on a SQLite copy. The commands write
as ledger_writer, in their own transactions, answered by a scripted terminal (not a person). The provider's records
are made up, as in test_postgres.py."""

import json

import pytest

from klaxon import money_repair
from klaxon.checks import live, repair
from klaxon.checks.money import check_money
from klaxon.patient.provider import PAYMENT_SUCCEEDED, Event
from klaxon.patient.services.events import ProviderEvent
from klaxon.patient.services.pg_ledger import PgLedger
from tests.agent.test_gate import ScriptedTerminal
from tests.integration.conftest import dsn
from tests.integration.test_postgres import Records, readonly_snapshot

pytestmark = pytest.mark.integration

SENT = [
    ProviderEvent(f"evt_{n:06d}", PAYMENT_SUCCEEDED, 1_791_504_000 + n, f"pay_{n:06d}", 1_000 * n, "usd")
    for n in (1, 2, 3)
]
PROVIDER = Records(*(Event(e.id, e.type, e.payment_id, e.amount_cents, e.created) for e in SENT))
NOW = 1_792_400_000.0


def local(role, database):
    return dsn(role, database) + "?hostaddr=127.0.0.1"


@pytest.fixture
def booked(pool_as):
    """The naive handler books every event, and the second one twice: transactions 1 to 4, #4 the extra one."""
    ledger = PgLedger(pool_as("ledger_writer"), "naive")
    for n, event in enumerate([*SENT, SENT[1]]):
        assert ledger.book(event, f"provider-events/0@{n}") == "posted"
    return ledger


def planned(folder, connect, database):
    report = check_money(PROVIDER, readonly_snapshot(connect))
    plan = repair.plan_live(
        live.LiveCheck(None, None, PROVIDER, report),
        readonly_dsn=local("klaxon_readonly", database),
        provider=lambda as_of: PROVIDER,
    )
    repair.save(folder, plan)
    return plan


def command(which, folder, database, *typed):
    terminal = ScriptedTerminal(*typed)
    code = which(
        folder,
        lambda: terminal,
        lambda: money_repair.connect_writer(local("ledger_writer", database)),
        lambda cutoff: PROVIDER,
        lambda: NOW,
    )
    return code, terminal


def counts(connect):
    reader = connect("klaxon_readonly")
    return tuple(
        reader.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        for t in ("transactions", "entries", "processed_events")
    )


def test_the_proof_plans_from_the_live_ledger_and_proves_it_on_a_copy(booked, connect, database, tmp_path):
    before = counts(connect)
    plan = planned(tmp_path, connect, database)
    assert plan["proven"] is True and plan["refused"] is None
    assert [(r["event_id"], r["keep"], r["reverse"], r["amount_cents"]) for r in plan["reversals"]] == [
        ("evt_000002", 2, 4, 2_000)
    ]
    assert counts(connect) == before  # read as klaxon_readonly: nothing written


def test_apply_reverses_the_extra_posting_as_ledger_writer_and_the_money_check_passes(
    booked, connect, database, tmp_path
):
    plan = planned(tmp_path, connect, database)
    code, _ = command(money_repair.apply, tmp_path, database, plan["id"])
    assert code == 0
    assert check_money(PROVIDER, readonly_snapshot(connect)).passed
    reader = connect("klaxon_readonly")
    [(reversal, reverses, source)] = reader.execute(
        "SELECT id, reverses_transaction_id, source FROM transactions WHERE id > 4"
    ).fetchall()
    assert (reverses, source) == (4, f"make repair-apply {plan['id']}")
    assert reader.execute(
        "SELECT account, side, amount_cents FROM entries WHERE transaction_id = %s ORDER BY id", (reversal,)
    ).fetchall() == [("provider_clearing", "credit", 2_000), ("sales", "debit", 2_000)]
    processed = [row[0] for row in reader.execute("SELECT event_id FROM processed_events ORDER BY event_id")]
    assert processed == [e.id for e in SENT]
    record = json.loads((tmp_path / money_repair.APPLIED).read_text())
    assert record["reversed"] == [{"reverse": 4, "reversal": reversal}]
    assert record["processed_events_added"] == [e.id for e in SENT]
    assert [json.loads(line)["event"] for line in (tmp_path / money_repair.REPAIR_LOG).read_text().splitlines()][
        -1
    ] == "repair applied"


def test_after_the_repair_the_idempotent_handler_skips_a_late_copy(booked, pool_as, connect, database, tmp_path):
    plan = planned(tmp_path, connect, database)
    assert command(money_repair.apply, tmp_path, database, plan["id"])[0] == 0
    assert PgLedger(pool_as("ledger_writer"), "idempotent").book(SENT[1], "provider-events/0@9") == "already_processed"
    assert check_money(PROVIDER, readonly_snapshot(connect)).passed


def test_books_that_changed_since_the_plan_are_refused_and_nothing_is_written(booked, connect, database, tmp_path):
    plan = planned(tmp_path, connect, database)
    assert booked.book(SENT[2], "provider-events/0@8") == "posted"  # a second double posting, after the plan
    before = counts(connect)
    assert command(money_repair.apply, tmp_path, database, plan["id"])[0] == 2
    assert counts(connect) == before  # rolled back whole: no reversal, and no processed_events row
    assert not (tmp_path / money_repair.APPLIED).exists()


def test_undo_posts_the_reversed_posting_again_and_the_books_are_as_before(booked, connect, database, tmp_path):
    plan = planned(tmp_path, connect, database)
    off = check_money(PROVIDER, readonly_snapshot(connect)).money_off_cents
    assert command(money_repair.apply, tmp_path, database, plan["id"])[0] == 0
    assert command(money_repair.undo, tmp_path, database, plan["id"])[0] == 0
    report = check_money(PROVIDER, readonly_snapshot(connect))
    [again] = report.invariant("posted_exactly_once").evidence
    assert again["event_id"] == "evt_000002" and again["times_posted"] == 2 and 2 in again["transaction_ids"]
    assert report.money_off_cents == off == 2_000
    reader = connect("klaxon_readonly")
    [(source, reverses)] = reader.execute(
        "SELECT source, reverses_transaction_id FROM transactions ORDER BY id DESC LIMIT 1"
    ).fetchall()
    assert (source, reverses) == (f"make repair-undo {plan['id']}", None)


def test_a_repair_whose_check_after_fails_writes_nothing_on_postgresql(
    booked, connect, database, tmp_path, monkeypatch
):
    plan = planned(tmp_path, connect, database)
    monkeypatch.setattr(money_repair, "flip", list)  # a reversal that copies the posting: invariant 3 catches it
    before = counts(connect)
    assert command(money_repair.apply, tmp_path, database, plan["id"])[0] == 2
    assert counts(connect) == before  # one transaction: the processed_events rows and the reversal roll back together
