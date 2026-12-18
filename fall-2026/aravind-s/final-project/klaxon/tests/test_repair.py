"""The repair proof (klaxon.checks.repair, week 9, item 1): a plan for money booked twice, proven on a copy."""

import json
import sqlite3

import pytest

from klaxon.checks import repair
from klaxon.checks.money import MONEY_EFFECT, check_money
from klaxon.demo import duplicate_webhook
from klaxon.patient.ledger import Ledger, posting_lines


def naive_run(seed=7):
    """The first piece's demo: the provider sends one webhook twice, and the naive handler books it twice."""
    return duplicate_webhook.run("naive", seed=seed)


def again(result, event_id):
    """The provider sends an event once more; the naive handler books it once more."""
    provider = result.provider
    endpoint = duplicate_webhook.WebhookEndpoint(
        result.ledger, duplicate_webhook.DEMO_SECRET, "naive", now=provider.clock.now
    )
    provider.clock.advance(1)
    assert endpoint(provider.signed_request(provider.event(event_id))) == 200


def rows(ledger):
    return ledger.conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0], ledger.conn.execute(
        "SELECT COUNT(*) FROM entries"
    ).fetchone()[0]


def doubled(report):
    return [item for item in report.invariant("posted_exactly_once").evidence if item["times_posted"] >= 2]


def test_a_double_posting_gets_a_plan_proven_on_a_copy_and_nothing_is_written():
    result = naive_run()
    assert not result.report.passed
    (item,) = doubled(result.report)
    before = rows(result.ledger)
    plan = repair.make_plan(result.report, result.ledger.conn, result.provider)
    assert rows(result.ledger) == before  # the ledger it read is untouched
    assert plan["refused"] is None and plan["proven"] is True
    assert plan["reversals"] == [
        {
            "event_id": item["event_id"],
            "type": item["type"],
            "payment_id": item["payment_id"],
            "amount_cents": item["amount_cents"],
            "keep": min(item["transaction_ids"]),
            "reverse": max(item["transaction_ids"]),
        }
    ]
    assert (plan["count"], plan["cents"]) == (1, item["amount_cents"])
    assert plan["before"]["posted_exactly_once"]["passed"] is False
    assert all(found["passed"] for found in plan["after_on_copy"].values())
    assert set(plan["after_on_copy"]) == set(repair.PROVEN_BY)
    assert plan["sha256"] == repair.digest(None, plan["reversals"]) and plan["id"] == f"p-{plan['sha256'][:4]}"


def test_an_event_booked_three_times_keeps_its_first_posting():
    result = naive_run()
    (item,) = doubled(result.report)
    again(result, item["event_id"])
    report = check_money(result.provider, result.ledger.conn)
    (tripled,) = doubled(report)
    assert tripled["times_posted"] == 3
    plan = repair.make_plan(report, result.ledger.conn, result.provider)
    first, *later = sorted(tripled["transaction_ids"])
    assert [(r["keep"], r["reverse"]) for r in plan["reversals"]] == [(first, later[0]), (first, later[1])]
    assert plan["proven"] is True and plan["cents"] == 2 * tripled["amount_cents"]


def test_no_plan_when_nothing_is_counted_twice():
    result = duplicate_webhook.run("idempotent", seed=7)
    plan = repair.make_plan(result.report, result.ledger.conn, result.provider)
    assert plan["refused"] == "invariant 1 passed: no event is counted more than once"
    assert (plan["proven"], plan["id"], plan["reversals"], plan["after_on_copy"]) == (False, None, [], None)


def test_no_plan_for_a_lost_event():
    provider = duplicate_webhook.build_provider(7)
    ledger = Ledger()  # nothing was delivered: every event is lost
    report = check_money(provider, ledger.conn)
    plan = repair.make_plan(report, ledger.conn, provider)
    assert plan["refused"].startswith("invariant 1 found evt_") and "lost: a person's to repair" in plan["refused"]


def test_no_plan_for_a_posting_the_provider_never_sent():
    result = naive_run()
    for _ in range(2):  # even twice: what the provider never sent is not money booked twice
        result.ledger.post(
            event_id="evt_forged",
            payment_id="pay_forged",
            description="not from the provider",
            lines=posting_lines("payment.succeeded", 1_000),
            posted_at=0,
        )
    report = check_money(result.provider, result.ledger.conn)
    plan = repair.make_plan(report, result.ledger.conn, result.provider)
    assert plan["refused"] == (
        "invariant 1 found evt_forged posted, but the provider never sent it: a person's to repair"
    )


class AtCutoff:
    """The provider's records as a live check reads them at a cutoff: every event, and its balance up to the cutoff."""

    def __init__(self, provider, cutoff):
        self.events = provider.events
        self.balance = sum(
            MONEY_EFFECT[e.type] * e.amount_cents
            for e in provider.events
            if e.type in MONEY_EFFECT and e.created <= cutoff
        )

    def balance_cents(self):
        return self.balance


def test_a_posting_after_the_cutoff_is_left_for_the_next_check():
    result = naive_run()
    cutoff = max(e.created for e in result.provider.events)
    result.provider.clock.advance(5)
    result.provider.create_payment("cus_new", 4_200)
    newer = result.provider.events[-1]
    assert newer.created > cutoff
    again(result, newer.id)
    again(result, newer.id)  # booked twice, after the cutoff
    records = AtCutoff(result.provider, cutoff)
    report = check_money(records, result.ledger.conn, cutoff=cutoff)
    assert [item["event_id"] for item in doubled(report)] != [newer.id] and len(doubled(report)) == 1
    plan = repair.make_plan(report, result.ledger.conn, records)
    assert (plan["proven"], plan["count"], plan["cutoff"]) == (True, 1, cutoff)


def test_no_plan_above_the_caps(monkeypatch):
    result = naive_run()
    (item,) = doubled(result.report)
    monkeypatch.setattr(repair, "MAX_REVERSALS", 0)
    plan = repair.make_plan(result.report, result.ledger.conn, result.provider)
    assert plan["refused"].startswith("1 reversal,") and "more than one plan may hold (0 reversals" in plan["refused"]
    monkeypatch.setattr(repair, "MAX_REVERSALS", 200)
    monkeypatch.setattr(repair, "MAX_CENTS", item["amount_cents"] - 1)
    assert repair.make_plan(result.report, result.ledger.conn, result.provider)["refused"] is not None
    monkeypatch.setattr(repair, "MAX_CENTS", item["amount_cents"])
    assert repair.make_plan(result.report, result.ledger.conn, result.provider)["proven"] is True


def test_a_plan_made_on_older_books_is_not_proven():
    # A second event booked twice after the money check: the plan covers only the first, so on the copy invariant 1
    # still fails. The books changed under the plan, and the proof says so.
    result = naive_run()
    (item,) = doubled(result.report)
    other = next(e.id for e in result.provider.events if e.id != item["event_id"] and e.type == "payment.succeeded")
    again(result, other)
    plan = repair.make_plan(result.report, result.ledger.conn, result.provider)
    assert plan["refused"] is None and plan["proven"] is False
    assert plan["after_on_copy"]["posted_exactly_once"]["passed"] is False
    assert repair.say(plan) == [
        f"A repair plan ({plan['id']}) to reverse 1 posting ({duplicate_webhook.format_cents(plan['cents'])})"
        " is NOT proven: on the copy, posted_exactly_once, matches_provider still failed."
    ]


def test_a_reversal_the_copy_refuses_means_no_plan():
    result = naive_run()
    (item,) = doubled(result.report)
    result.ledger.reverse(max(item["transaction_ids"]), reason="repaired by hand", posted_at=0)
    # The report still names the double posting, but the ledger already holds its reversal.
    plan = repair.make_plan(result.report, result.ledger.conn, result.provider)
    assert plan["proven"] is False and plan["refused"].startswith("the copy could not take the reversals (")


def test_the_copy_keeps_ids_reversals_and_lines():
    result = naive_run()
    (item,) = doubled(result.report)
    result.ledger.reverse(max(item["transaction_ids"]), reason="repaired by hand", posted_at=0)
    copy = repair.copy_ledger(result.ledger.conn)
    query = "SELECT id, event_id, payment_id, reverses_transaction_id FROM transactions ORDER BY id"
    assert copy.conn.execute(query).fetchall() == result.ledger.conn.execute(query).fetchall()
    lines = "SELECT transaction_id, account, side, amount_cents FROM entries ORDER BY id"
    assert copy.conn.execute(lines).fetchall() == result.ledger.conn.execute(lines).fetchall()
    assert check_money(result.provider, copy.conn).passed is True


def test_a_copy_that_cannot_hold_the_rows_writes_nothing():
    source = sqlite3.connect(":memory:")
    source.executescript(
        "CREATE TABLE transactions (id INTEGER, event_id TEXT, payment_id TEXT, description TEXT,"
        " reverses_transaction_id INTEGER);"
        "CREATE TABLE entries (id INTEGER, transaction_id INTEGER, account TEXT, side TEXT, amount_cents INTEGER);"
        "INSERT INTO transactions VALUES (1, 'evt_1', 'pay_1', 'x', NULL);"
        "INSERT INTO entries VALUES (1, 1, 'no_such_account', 'debit', 5);"
    )
    with pytest.raises(sqlite3.IntegrityError):
        repair.copy_ledger(source)


def test_the_digest_follows_the_reversals_and_the_cutoff():
    one = [{"event_id": "evt_1", "reverse": 2}]
    assert repair.digest(None, one) == repair.digest(None, [dict(one[0])])
    assert repair.digest(None, one) != repair.digest(5, one)
    assert repair.digest(None, one) != repair.digest(None, [{"event_id": "evt_1", "reverse": 3}])


def test_say_a_proven_plan_and_a_refusal():
    result = naive_run()
    plan = repair.make_plan(result.report, result.ledger.conn, result.provider)
    lines = repair.say(plan)
    assert lines[0].startswith(f"A repair plan ({plan['id']}), proven on a copy of the ledger: reverse 1 posting (")
    assert lines[1] == "Applying it is a person's call."
    assert repair.say({"refused": "invariant 1 passed: no event is counted more than once"}) == [
        "No repair plan: invariant 1 passed: no event is counted more than once."
    ]


def test_a_plan_is_saved_once(tmp_path):
    result = naive_run()
    plan = repair.make_plan(result.report, result.ledger.conn, result.provider)
    path = repair.save(tmp_path, plan)
    assert path.name == repair.PLAN_FILE and json.loads(path.read_text()) == plan
    with pytest.raises(FileExistsError):
        repair.save(tmp_path, plan)


def test_no_plan_made_has_a_plans_shape_and_says_why():
    result = naive_run()
    made = repair.not_made(result.report, "the repair proof could not run (OSError)")
    plan = repair.make_plan(result.report, result.ledger.conn, result.provider)
    assert set(made) == set(plan) and (made["before"], made["cutoff"]) == (plan["before"], plan["cutoff"])
    assert (made["id"], made["sha256"], made["proven"], made["reversals"]) == (None, None, False, [])
    assert repair.say(made) == ["No repair plan: the repair proof could not run (OSError)."]


class Snapshot:
    """psycopg.connect, made up: the first piece's SQLite ledger behind it, and how each query was asked."""

    def __init__(self, ledger):
        self.ledger, self.dsn, self.queries, self.closed = ledger, None, [], False
        self.isolation_level = self.read_only = None

    def __call__(self, dsn, connect_timeout):
        self.dsn = dsn
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.closed = True

    def execute(self, query):
        self.queries.append((self.isolation_level, self.read_only))
        return self.ledger.conn.execute(query)


def live_check(result):
    return repair.live.LiveCheck(None, None, result.provider, result.report)


def test_on_the_stack_the_copy_is_read_in_one_read_only_snapshot_and_the_provider_after_it(monkeypatch):
    result = naive_run()
    snapshot = Snapshot(result.ledger)
    monkeypatch.setattr(repair.psycopg, "connect", snapshot)
    read = []

    def provider(as_of):
        read.append((as_of, len(snapshot.queries)))
        return result.provider

    plan = repair.plan_live(live_check(result), provider=provider)
    assert plan["proven"] is True and plan["count"] == 1
    assert snapshot.dsn == repair.live.READONLY_DSN and "klaxon_readonly" in snapshot.dsn and snapshot.closed
    assert read == [(None, 1)]  # once, at the check's cutoff, after the query that takes the snapshot
    # every read, the copy's two and every query of the proof, in a REPEATABLE READ snapshot that writes nothing
    assert len(snapshot.queries) >= 3
    assert set(snapshot.queries) == {(repair.psycopg.IsolationLevel.REPEATABLE_READ, True)}


def test_on_the_stack_a_ledger_elsewhere_is_never_read(monkeypatch):
    result = naive_run()
    snapshot = Snapshot(result.ledger)
    monkeypatch.setattr(repair.psycopg, "connect", snapshot)
    with pytest.raises(ValueError, match="this Mac"):
        repair.plan_live(
            live_check(result),
            readonly_dsn="postgresql://klaxon_readonly:x@db.example.com:5432/klaxon",
            provider=lambda as_of: result.provider,
        )
    assert snapshot.dsn is None  # it never connected


def overcharge(times=100):
    """Invariant 4's finding for fault 4's kind of damage: a payment charged `times` its amount, booked once."""
    return {
        "payment_id": "pmt_000001",
        "status": "succeeded",
        "amount_cents": 500,
        "provider_payment_id": "ch_1",
        "provider_charges": [{"id": "ch_1", "amount_cents": 500 * times}],
        "problem": "amount differs",
    }


@pytest.mark.parametrize(
    "failed, why",
    [
        ({"payments_match_provider": [overcharge()]}, "invariant 1 passed"),  # fault 4: the money-unit bug
        ({"payments_match_provider": [overcharge(1) | {"problem": "charged twice"}]}, "invariant 1 passed"),
        ({"refunds_match_provider": [{"refund_id": "rfd_000001", "problem": "refunded twice"}]}, "invariant 1 passed"),
        ({"ledger_balanced": [{"transaction_id": 9, "lines": 1}]}, "invariant 1 passed"),
    ],
)
def test_a_plan_is_made_only_for_fault_1s_kind_of_damage(failed, why):
    """Fault 1's kind (events the provider sent once, booked twice) gets a plan proven on a copy (the tests above).
    Every other kind the money check can find gets none, and the proof says why: a person repairs it."""
    from klaxon.checks.money import InvariantResult, MoneyReport

    names = ("posted_exactly_once", "ledger_balanced", "matches_provider", "payments_match_provider")
    invariants = [InvariantResult(n, n not in failed, "made up", list(failed.get(n, []))) for n in names]
    if "refunds_match_provider" in failed:
        invariants.append(InvariantResult("refunds_match_provider", False, "made up", failed["refunds_match_provider"]))
    plan = repair.make_plan(MoneyReport(False, 0, 0, 0, invariants), sqlite3.connect(":memory:"), None)
    assert plan["id"] is None and plan["proven"] is False and plan["refused"].startswith(why)
    result = naive_run()  # and fault 1's kind, for contrast: a plan, proven
    assert repair.make_plan(result.report, result.ledger.conn, result.provider)["proven"] is True
