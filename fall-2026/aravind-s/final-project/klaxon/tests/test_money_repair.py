"""make repair-apply and make repair-undo (klaxon.money_repair, week 9, item 1), offline.

The first piece's own ledger (SQLite, klaxon.patient.ledger) plays the books: the same tables and names as the live
ledger, so the commands' own SQL runs here. Its naive handler books one webhook twice; the repair proof plans and
proves the repair; then a scripted terminal types the answer, in the commands' real code. A scripted answer, not a
person. The live ledger, as ledger_writer, is tests/integration/test_money_repair.py's (make up first)."""

import json
from contextlib import nullcontext

import pytest

from klaxon import money_repair
from klaxon.agent import gate
from klaxon.checks import repair
from klaxon.checks.money import check_money
from klaxon.demo import duplicate_webhook
from klaxon.patient.ledger import WebhookEndpoint
from tests.agent.test_gate import ScriptedTerminal

NOW = 1_792_400_000.0


def planned(folder, seed=7):
    """The demo's books, with one event booked twice, and the proof's plan saved in folder."""
    result = duplicate_webhook.run("naive", seed=seed)
    plan = repair.make_plan(result.report, result.ledger.conn, result.provider)
    assert plan["proven"] is True
    repair.save(folder, plan)
    return result, plan


def books(result):
    return nullcontext(money_repair.Books(result.ledger.conn, postgres=False))


def command(which, folder, result, *typed, terminal="scripted"):
    shown = ScriptedTerminal(*typed) if terminal == "scripted" else terminal
    code = which(folder, lambda: shown, lambda: books(result), lambda cutoff: result.provider, lambda: NOW)
    return code, shown


def log(folder):
    return [json.loads(line) for line in (folder / money_repair.REPAIR_LOG).read_text().splitlines()]


def rows(result):
    query = "SELECT COUNT(*) FROM {}"
    return tuple(
        result.ledger.conn.execute(query.format(table)).fetchone()[0]
        for table in ("transactions", "entries", "processed_events")
    )


def doubled(result):
    return [i for i in result.report.invariant("posted_exactly_once").evidence if i["times_posted"] == 2]


def booked_again(result, event_id, mode):
    """The provider sends an event once more, to a handler in this mode: its HTTP status and outcome."""
    endpoint = WebhookEndpoint(result.ledger, duplicate_webhook.DEMO_SECRET, mode, now=result.provider.clock.now)
    result.provider.clock.advance(1)
    status = endpoint(result.provider.signed_request(result.provider.event(event_id)))
    return status, endpoint.requests[-1].outcome


# Apply


def test_typing_the_plans_id_reverses_exactly_the_extra_posting_and_the_money_check_passes(tmp_path):
    result, plan = planned(tmp_path)
    [item] = doubled(result)
    keep, extra = sorted(item["transaction_ids"])
    before = rows(result)
    code, shown = command(money_repair.apply, tmp_path, result, plan["id"])
    assert code == 0
    ledger = result.ledger.conn
    [(reversal, reverses, description)] = ledger.execute(
        "SELECT id, reverses_transaction_id, description FROM transactions WHERE id > ?", (before[0],)
    ).fetchall()
    assert reverses == extra and description == f"reversal of #{extra}: {repair.REASON} (repair plan {plan['id']})"
    lines = "SELECT account, side, amount_cents FROM entries WHERE transaction_id = ? ORDER BY id"
    flipped = {"debit": "credit", "credit": "debit"}
    assert ledger.execute(lines, (reversal,)).fetchall() == [
        (account, flipped[side], cents) for account, side, cents in ledger.execute(lines, (extra,)).fetchall()
    ]
    after = check_money(result.provider, ledger)
    assert after.passed  # invariants 1 to 3 (the only ones the first piece has)
    events = sorted(e.id for e in result.provider.events)
    assert [r[0] for r in ledger.execute("SELECT event_id FROM processed_events ORDER BY event_id")] == events
    record = json.loads((tmp_path / money_repair.APPLIED).read_text())
    assert record["plan"] == plan["id"] and record["plan_sha256"] == plan["sha256"]
    assert record["reversed"] == [{"reverse": extra, "reversal": reversal}]
    assert record["processed_events_added"] == events and record["how"] == gate.TYPED
    assert all(found["passed"] for found in record["after"].values())
    assert f"Type {plan['id']} to apply it. Anything else applies nothing: " in shown.shown
    assert any(f"keep #{keep}  reverse #{extra}" in text for text in shown.shown)
    assert keep < extra


def test_each_step_goes_to_the_runs_log_and_only_the_last_line_says_committed(tmp_path):
    result, plan = planned(tmp_path)
    command(money_repair.apply, tmp_path, result, plan["id"])
    lines = log(tmp_path)
    assert [line["event"] for line in lines] == ["repair apply began", *["repair step"] * 4, "repair applied"]
    assert [line["step"] for line in lines[1:5]] == ["found again", "processed_events", "reversed", "invariants after"]
    assert {line["committed"] for line in lines[1:5]} == {False} and lines[-1]["committed"] is True
    assert lines[0]["how"] == gate.TYPED and lines[0]["sha256"] == plan["sha256"]
    assert lines[-1]["after"] == dict.fromkeys(repair.PROVEN_BY, True) and len(lines[-1]["postings"]) == 1
    assert all(line["at"] == gate.utc(NOW) for line in lines)


def test_after_the_repair_a_late_copy_of_its_webhook_is_not_booked_again(tmp_path):
    """Known gap 18 (a), and default (c): the naive handler kept no record of what it booked, so after a rollback to
    the idempotent handler a late copy of such a webhook was booked once more. The repair gives each a row."""
    result, plan = planned(tmp_path)
    [item] = doubled(result)
    (tmp_path / "other").mkdir()
    other, _ = planned(tmp_path / "other")
    assert booked_again(other, item["event_id"], "idempotent") == (200, "posted")  # unrepaired: booked a third time
    command(money_repair.apply, tmp_path, result, plan["id"])
    assert booked_again(result, item["event_id"], "idempotent") == (200, "already_processed")
    assert check_money(result.provider, result.ledger.conn).passed


def test_anything_but_the_plans_id_applies_nothing(tmp_path):
    result, plan = planned(tmp_path)
    before = rows(result)
    code, shown = command(money_repair.apply, tmp_path, result, "yes")
    assert code == 1 and rows(result) == before and not (tmp_path / money_repair.APPLIED).exists()
    assert shown.shown[-1] == "Nothing was applied.\n"
    [line] = log(tmp_path)
    assert (line["event"], line["how"]) == ("repair not applied", f"not the plan's id, {gate.TYPED}")


def test_with_no_terminal_nothing_is_applied(tmp_path, capsys):
    result, _ = planned(tmp_path)
    before = rows(result)
    assert command(money_repair.apply, tmp_path, result, terminal=None)[0] == 2
    assert rows(result) == before
    assert "reads the answer from a terminal, and this process has none" in capsys.readouterr().err
    assert log(tmp_path)[-1]["event"] == "repair apply refused"


@pytest.mark.parametrize(
    "change, why",
    [
        (lambda plan: plan["reversals"][0].update(reverse=plan["reversals"][0]["reverse"] + 1), "was changed after"),
        (lambda plan: plan.update(cutoff=12), "was changed after"),
        (lambda plan: plan.update(proven=False), "not proven on a copy of the ledger"),
        (lambda plan: plan.update(refused="invariant 1 passed"), "there is no plan to apply: invariant 1 passed"),
        (lambda plan: plan.update(count=2), "totals do not match"),
        (lambda plan: plan["reversals"][0].update(keep=99), "not in the shape the proof writes"),
        (lambda plan: plan["reversals"][0].pop("type"), "not in the shape the proof writes"),
        (lambda plan: plan.update(reversals=[]), "not in the shape the proof writes"),
        (lambda plan: plan.pop("sha256"), "not a repair plan"),
    ],
)
def test_a_plan_changed_refused_or_not_proven_is_never_applied(tmp_path, capsys, change, why):
    result, plan = planned(tmp_path)
    change(plan)
    (tmp_path / repair.PLAN_FILE).write_text(json.dumps(plan))
    before = rows(result)
    assert command(money_repair.apply, tmp_path, result, plan.get("id"))[0] == 2
    assert rows(result) == before and why in capsys.readouterr().err


def test_a_folder_with_no_plan_is_refused_and_gets_no_log(tmp_path, capsys):
    result = duplicate_webhook.run("naive", seed=7)
    assert command(money_repair.apply, tmp_path, result, "p-0000")[0] == 2
    assert "this folder holds no repair plan" in capsys.readouterr().err
    assert not (tmp_path / money_repair.REPAIR_LOG).exists() and not (tmp_path / gate.LOG).exists()


def test_books_that_changed_since_the_plan_are_refused_and_nothing_is_written(tmp_path, capsys):
    result, plan = planned(tmp_path)
    [item] = doubled(result)
    other = next(e.id for e in result.provider.events if e.id != item["event_id"] and e.type == "payment.succeeded")
    booked_again(result, other, "naive")  # a second double posting, after the plan
    before = rows(result)
    code, _ = command(money_repair.apply, tmp_path, result, plan["id"])
    assert code == 2 and rows(result) == before
    err = capsys.readouterr().err
    assert f"no longer hold exactly the plan's double postings: 1 not in the plan, such as {other}" in err
    assert err.rstrip().endswith("nothing was written.")
    assert log(tmp_path)[-1]["event"] == "repair apply refused" and log(tmp_path)[-1]["committed"] is False


def test_a_planned_posting_reversed_by_hand_meanwhile_is_refused(tmp_path, capsys):
    result, plan = planned(tmp_path)
    result.ledger.reverse(plan["reversals"][0]["reverse"], reason="repaired by hand", posted_at=0)
    before = rows(result)
    assert command(money_repair.apply, tmp_path, result, plan["id"])[0] == 2
    assert rows(result) == before
    assert "no longer hold the plan's double postings: invariant 1 passed" in capsys.readouterr().err


def test_a_repair_whose_check_after_fails_is_rolled_back_whole(tmp_path, capsys, monkeypatch):
    # A reversal that copies the posting's lines instead of flipping them: invariant 3 catches it, and the whole
    # transaction rolls back, processed_events' rows and the reversal alike.
    monkeypatch.setattr(money_repair, "flip", list)
    result, plan = planned(tmp_path)
    before = rows(result)
    assert command(money_repair.apply, tmp_path, result, plan["id"])[0] == 2
    assert rows(result) == before
    assert "after the reversals, matches_provider still failed: nothing was written" in capsys.readouterr().err
    lines = log(tmp_path)
    assert [line.get("step") for line in lines if line["event"] == "repair step"][-1] == "invariants after"
    assert lines[-1]["event"] == "repair apply refused" and not (tmp_path / money_repair.APPLIED).exists()


def test_a_plan_already_applied_is_not_applied_again(tmp_path):
    result, plan = planned(tmp_path)
    assert command(money_repair.apply, tmp_path, result, plan["id"])[0] == 0
    before = rows(result)
    code, shown = command(money_repair.apply, tmp_path, result, plan["id"])
    assert code == 1 and rows(result) == before
    assert shown.shown == [f"Already applied: see {money_repair.APPLIED}. Nothing to do.\n"]


def test_a_failure_inside_the_transaction_rolls_it_back_and_says_so(tmp_path, capsys, monkeypatch):
    result, plan = planned(tmp_path)

    def broken(self, transaction_id, lines):
        raise OSError("the disk said no")

    monkeypatch.setattr(money_repair.Books, "add_lines", broken)
    before = rows(result)
    assert command(money_repair.apply, tmp_path, result, plan["id"])[0] == 2
    assert rows(result) == before
    assert "OSError: the disk said no: nothing was written" in capsys.readouterr().err


# Undo


def test_undo_posts_each_reversed_posting_again_and_the_books_are_as_before_the_repair(tmp_path):
    result, plan = planned(tmp_path)
    [item] = doubled(result)
    keep, extra = sorted(item["transaction_ids"])
    command(money_repair.apply, tmp_path, result, plan["id"])
    processed = rows(result)[2]
    code, shown = command(money_repair.undo, tmp_path, result, plan["id"])
    assert code == 0
    ledger = result.ledger.conn
    [(new, reverses, description)] = ledger.execute(
        "SELECT id, reverses_transaction_id, description FROM transactions ORDER BY id DESC LIMIT 1"
    ).fetchall()
    assert reverses is None and description.startswith(f"posted again: undo of repair plan {plan['id']} (#{extra}")
    lines = "SELECT account, side, amount_cents FROM entries WHERE transaction_id = ? ORDER BY id"
    assert ledger.execute(lines, (new,)).fetchall() == ledger.execute(lines, (extra,)).fetchall()
    report = check_money(result.provider, ledger)
    [again] = [i for i in report.invariant("posted_exactly_once").evidence if i["times_posted"] == 2]
    assert again["event_id"] == item["event_id"] and sorted(again["transaction_ids"]) == [keep, new]
    assert report.money_off_cents == result.report.money_off_cents  # the money as it was before the repair
    assert rows(result)[2] == processed  # processed_events keeps the repair's rows
    record = json.loads((tmp_path / money_repair.UNDONE).read_text())
    assert record["posted_again"] == [{"reverse": extra, "reversal": extra + 1, "posted_again": new}]
    assert [line["event"] for line in log(tmp_path)][-4:] == [
        "repair undo began",
        "repair step",
        "repair step",
        "repair undone",
    ]
    assert f"Type {plan['id']} to undo it. Anything else changes nothing: " in shown.shown


def test_an_undo_is_done_once_and_needs_a_repair_applied_first(tmp_path, capsys):
    result, plan = planned(tmp_path)
    assert command(money_repair.undo, tmp_path, result, plan["id"])[0] == 2
    assert "nothing was applied from this folder" in capsys.readouterr().err
    command(money_repair.apply, tmp_path, result, plan["id"])
    assert command(money_repair.undo, tmp_path, result, "no")[0] == 1  # another answer changes nothing
    assert command(money_repair.undo, tmp_path, result, plan["id"])[0] == 0
    before = rows(result)
    code, shown = command(money_repair.undo, tmp_path, result, plan["id"])
    assert code == 1 and rows(result) == before and shown.shown[0].startswith("Already undone")


def test_an_undo_whose_reversal_is_not_the_repairs_is_refused(tmp_path, capsys):
    result, plan = planned(tmp_path)
    command(money_repair.apply, tmp_path, result, plan["id"])
    record = json.loads((tmp_path / money_repair.APPLIED).read_text())
    record["reversed"][0]["reversal"] += 1  # not the repair's own reversal
    (tmp_path / money_repair.APPLIED).write_text(json.dumps(record))
    before = rows(result)
    assert command(money_repair.undo, tmp_path, result, plan["id"])[0] == 2
    assert rows(result) == before and "is no longer the repair's reversal of" in capsys.readouterr().err


def test_an_undo_that_would_not_leave_the_books_as_before_is_rolled_back(tmp_path, capsys, monkeypatch):
    result, plan = planned(tmp_path)
    command(money_repair.apply, tmp_path, result, plan["id"])
    monkeypatch.setattr(money_repair.Books, "lines", lambda self, transaction_id: [])  # it would post no money
    before = rows(result)
    assert command(money_repair.undo, tmp_path, result, plan["id"])[0] == 2
    assert rows(result) == before and not (tmp_path / money_repair.UNDONE).exists()


# The live ledger's side, offline


def test_a_ledger_elsewhere_is_never_written(monkeypatch):
    connected = []
    monkeypatch.setattr(money_repair.psycopg, "connect", lambda *a, **k: connected.append(a))
    for dsn in (
        "postgresql://ledger_writer:x@db.example.com:5432/klaxon?hostaddr=127.0.0.1",
        "postgresql://ledger_writer:x@127.0.0.1:5432/klaxon",  # no hostaddr: libpq would take PGHOSTADDR
        "postgresql://ledger_writer:x@127.0.0.1:5432/klaxon?hostaddr=10.0.0.5",
    ):
        with pytest.raises(money_repair.RepairRefused, match="must be this Mac's"):
            with money_repair.connect_writer(dsn):
                pass
    assert connected == []
    assert "ledger_writer" in money_repair.WRITER_DSN and "hostaddr=127.0.0.1" in money_repair.WRITER_DSN


def test_on_postgresql_the_sql_keeps_its_placeholders_fills_source_and_fetches_only_what_returns_rows():
    """As psycopg 3 does, the made-up cursor refuses to fetch from a statement that returns no rows (an INSERT
    without RETURNING): the review's finding, which the first version's fake hid."""
    from klaxon.patient.ledger import Line

    asked = []

    class Cursor:
        def __init__(self, query):
            self.description = [("id",)] if "RETURNING" in query or query.startswith("SELECT") else None

        def fetchall(self):
            if self.description is None:
                raise money_repair.psycopg.ProgrammingError("the last operation didn't produce records")
            return [(41,)]

    class Conn:
        def execute(self, query, params):
            asked.append((query, params))
            return Cursor(query)

    books = money_repair.Books(Conn(), postgres=True)
    assert books.post("evt_1", "pay_1", "d", "make repair-apply p-ab12", 7) == 41
    query, params = asked[-1]
    assert "%s" in query and "?" not in query and "source" in query and params[-2:] == ("make repair-apply p-ab12", 7)
    books.add_lines(41, [Line("provider_clearing", "credit", 100), Line("sales", "debit", 100)])  # nothing fetched
    assert [q for q, _ in asked[-2:]] == [
        "INSERT INTO entries (transaction_id, account, side, amount_cents) VALUES (%s, %s, %s, %s)"
    ] * 2
    books.mark_processed()
    query, params = asked[-1]
    assert query.startswith("INSERT INTO processed_events (event_id) SELECT DISTINCT t.event_id FROM transactions")
    assert query.endswith("ON CONFLICT (event_id) DO NOTHING RETURNING event_id") and params == ()


def test_on_postgresql_the_writer_connects_at_repeatable_read(monkeypatch):
    class Conn:
        isolation_level = None

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    made = []
    monkeypatch.setattr(money_repair.psycopg, "connect", lambda *a, **k: made.append(k) or Conn())
    with money_repair.connect_writer() as books:
        assert books.postgres and books.conn.isolation_level == money_repair.psycopg.IsolationLevel.REPEATABLE_READ
    assert made == [{"autocommit": True, "connect_timeout": 5}]


def test_the_providers_records_are_read_after_the_books_snapshot_inside_the_transaction(tmp_path, monkeypatch):
    """The review's finding: read before the books, a payment made meanwhile looked like a posting the provider never
    sent. Now the books' snapshot is taken first, inside the transaction, and the records read after it."""
    result, plan = planned(tmp_path)
    order = []
    real = money_repair.Books.snapshot
    monkeypatch.setattr(money_repair.Books, "snapshot", lambda self: order.append("snapshot") or real(self))

    def records(cutoff):
        order.append(("provider", result.ledger.conn.in_transaction))
        return result.provider

    terminal = ScriptedTerminal(plan["id"])
    assert money_repair.apply(tmp_path, lambda: terminal, lambda: books(result), records, lambda: NOW) == 0
    assert order == ["snapshot", ("provider", True)]


def test_an_undo_with_reversals_the_plan_never_made_is_refused(tmp_path, capsys):
    """The review's finding: a record listing one more pair (a newer event's posting, reversed by someone else) made
    the undo post it again. Now the record must list exactly the plan's reversals."""
    from tests.test_repair import AtCutoff, again

    result = duplicate_webhook.run("naive", seed=7)
    cutoff = max(e.created for e in result.provider.events)
    result.provider.clock.advance(5)
    result.provider.create_payment("cus_new", 4_200)
    newer = result.provider.events[-1]
    again(result, newer.id)
    again(result, newer.id)  # a newer event booked twice, after the cutoff
    records = AtCutoff(result.provider, cutoff)
    plan = repair.make_plan(check_money(records, result.ledger.conn, cutoff=cutoff), result.ledger.conn, records)
    repair.save(tmp_path, plan)
    terminal = ScriptedTerminal(plan["id"])
    assert money_repair.apply(tmp_path, lambda: terminal, lambda: books(result), lambda c: records, lambda: NOW) == 0
    ids = [
        r[0]
        for r in result.ledger.conn.execute("SELECT id FROM transactions WHERE event_id = ? ORDER BY id", (newer.id,))
    ]
    later = result.ledger.reverse(ids[1], reason="a later repair", posted_at=0)
    record = json.loads((tmp_path / money_repair.APPLIED).read_text())
    record["reversed"].append({"reverse": ids[1], "reversal": later})
    (tmp_path / money_repair.APPLIED).write_text(json.dumps(record))
    before = rows(result)
    terminal = ScriptedTerminal(plan["id"])
    assert money_repair.undo(tmp_path, lambda: terminal, lambda: books(result), lambda c: records, lambda: NOW) == 2
    assert rows(result) == before
    assert "does not list exactly the plan's reversals" in capsys.readouterr().err


def test_an_undo_whose_reversal_does_not_name_the_plan_is_refused(tmp_path, capsys):
    result, plan = planned(tmp_path)
    command(money_repair.apply, tmp_path, result, plan["id"])
    [pair] = json.loads((tmp_path / money_repair.APPLIED).read_text())["reversed"]
    result.ledger.conn.execute(  # made up for the test: the ledger never edits a row, and ledger_writer cannot
        "UPDATE transactions SET description = 'reversal by hand' WHERE id = ?", (pair["reversal"],)
    )
    before = rows(result)
    assert command(money_repair.undo, tmp_path, result, plan["id"])[0] == 2
    assert rows(result) == before and "is no longer the repair's reversal of" in capsys.readouterr().err


def test_the_repair_log_keeps_every_posting_and_cleans_text(tmp_path):
    pairs = [[n, n + 1_000] for n in range(150)]
    money_repair.log(tmp_path, "repair applied", lambda: NOW, postings=pairs, why="a line\u202e with a hidden mark")
    [line] = log(tmp_path)
    assert line["postings"] == pairs and line["at"] == gate.utc(NOW) and "\u202e" not in line["why"]


def test_the_command_line_runs_apply_and_undo(monkeypatch, tmp_path):
    called = []
    monkeypatch.setattr(money_repair, "apply", lambda folder: called.append(("apply", folder)) or 0)
    monkeypatch.setattr(money_repair, "undo", lambda folder: called.append(("undo", folder)) or 1)
    assert money_repair.main(["apply", str(tmp_path)]) == 0 and money_repair.main(["undo", str(tmp_path)]) == 1
    assert called == [("apply", tmp_path), ("undo", tmp_path)]


def test_a_record_that_cannot_be_saved_after_the_commit_is_said_and_the_log_names_every_posting(tmp_path, monkeypatch):
    result, plan = planned(tmp_path)
    [item] = doubled(result)
    real = money_repair._save_once

    def full(folder, name, value):
        raise OSError("no space left")

    monkeypatch.setattr(money_repair, "_save_once", full)
    code, shown = command(money_repair.apply, tmp_path, result, plan["id"])
    assert code == 0 and check_money(result.provider, result.ledger.conn).passed  # committed all the same
    lines = log(tmp_path)
    applied = next(line for line in lines if line["event"] == "repair applied")
    assert applied["postings"] == [[max(item["transaction_ids"]), rows(result)[0]]]
    assert lines[-1]["event"] == "repair record not saved" and "the transaction is committed" in lines[-1]["why"]
    assert shown.shown[-1].startswith("Warning: repair-applied.json could not be saved (OSError)")
    monkeypatch.setattr(money_repair, "_save_once", real)


def test_a_double_posting_newer_than_the_plans_cutoff_is_left_for_the_next_check(tmp_path):
    from tests.test_repair import AtCutoff, again

    result = duplicate_webhook.run("naive", seed=7)
    cutoff = max(e.created for e in result.provider.events)
    result.provider.clock.advance(5)
    result.provider.create_payment("cus_new", 4_200)
    newer = result.provider.events[-1]
    again(result, newer.id)
    again(result, newer.id)  # booked twice, after the cutoff
    records = AtCutoff(result.provider, cutoff)
    plan = repair.make_plan(check_money(records, result.ledger.conn, cutoff=cutoff), result.ledger.conn, records)
    repair.save(tmp_path, plan)
    assert plan["cutoff"] == cutoff and plan["count"] == 1
    terminal = ScriptedTerminal(plan["id"])
    code = money_repair.apply(tmp_path, lambda: terminal, lambda: books(result), lambda at: records, lambda: NOW)
    assert code == 0 and check_money(records, result.ledger.conn, cutoff=cutoff).passed
    left = check_money(result.provider, result.ledger.conn).invariant("posted_exactly_once").evidence
    assert [(item["event_id"], item["times_posted"]) for item in left] == [(newer.id, 2)]  # the next check's


def test_a_posting_the_plan_names_is_reversed_only_while_it_still_is_what_the_plan_says():
    result = duplicate_webhook.run("naive", seed=7)
    plan = repair.make_plan(result.report, result.ledger.conn, result.provider)
    [item] = plan["reversals"]
    ledger = money_repair.Books(result.ledger.conn, postgres=False)
    with pytest.raises(money_repair.RepairRefused, match="is not a posting of evt_other"):
        money_repair.reverse(ledger, item | {"event_id": "evt_other"}, plan["id"])
    with pytest.raises(money_repair.RepairRefused, match="is not a posting of"):
        money_repair.reverse(ledger, item | {"reverse": 10_000}, plan["id"])
    reversal = result.ledger.reverse(item["reverse"], reason="by hand", posted_at=0)
    with pytest.raises(money_repair.RepairRefused, match=f"#{item['reverse']} is already reversed"):
        money_repair.reverse(ledger, item, plan["id"])
    with pytest.raises(money_repair.RepairRefused, match="is not a posting of"):  # a reversal is never reversed
        money_repair.reverse(ledger, item | {"reverse": reversal}, plan["id"])


def test_an_undo_that_would_post_other_money_is_rolled_back(tmp_path, capsys, monkeypatch):
    result, plan = planned(tmp_path)
    command(money_repair.apply, tmp_path, result, plan["id"])
    real = money_repair.Books.lines
    monkeypatch.setattr(  # balanced, counted as before, but twice the money
        money_repair.Books,
        "lines",
        lambda self, tid: [type(line)(line.account, line.side, 2 * line.amount_cents) for line in real(self, tid)],
    )
    before = rows(result)
    assert command(money_repair.undo, tmp_path, result, plan["id"])[0] == 2
    assert rows(result) == before
    assert "the books are not as they were before the repair: nothing was written" in capsys.readouterr().err


def test_an_undo_with_the_record_of_another_plan_is_refused(tmp_path, capsys):
    result, plan = planned(tmp_path)
    command(money_repair.apply, tmp_path, result, plan["id"])
    record = json.loads((tmp_path / money_repair.APPLIED).read_text())
    (tmp_path / money_repair.APPLIED).write_text(json.dumps(record | {"plan": "p-0000"}))
    assert command(money_repair.undo, tmp_path, result, plan["id"])[0] == 2
    assert f"{money_repair.APPLIED} names another plan" in capsys.readouterr().err


def test_the_apply_record_keeps_the_money_off_before_the_repair(tmp_path):
    result, plan = planned(tmp_path)
    command(money_repair.apply, tmp_path, result, plan["id"])
    record = json.loads((tmp_path / money_repair.APPLIED).read_text())
    assert record["money_off_before_cents"] == result.report.money_off_cents == plan["cents"]


def test_the_undo_reads_the_providers_records_after_its_snapshot_too(tmp_path, monkeypatch):
    result, plan = planned(tmp_path)
    command(money_repair.apply, tmp_path, result, plan["id"])
    order = []
    real = money_repair.Books.snapshot
    monkeypatch.setattr(money_repair.Books, "snapshot", lambda self: order.append("snapshot") or real(self))

    def records(cutoff):
        order.append(("provider", result.ledger.conn.in_transaction))
        return result.provider

    terminal = ScriptedTerminal(plan["id"])
    assert money_repair.undo(tmp_path, lambda: terminal, lambda: books(result), records, lambda: NOW) == 0
    assert order == ["snapshot", ("provider", True)]


def test_an_undo_whose_reversal_names_the_plan_but_cancels_another_posting_is_refused(tmp_path, capsys):
    """A reversal row with the right description that reverses some other posting: only a person with more than
    ledger_writer's rights could make one (it never edits a row). Made up here with SQLite's UPDATE."""
    result, plan = planned(tmp_path)
    command(money_repair.apply, tmp_path, result, plan["id"])
    record = json.loads((tmp_path / money_repair.APPLIED).read_text())
    [pair] = record["reversed"]
    [item] = doubled(result)
    first = min(item["transaction_ids"])
    other = next(
        tid
        for (tid,) in result.ledger.conn.execute("SELECT id FROM transactions WHERE reverses_transaction_id IS NULL")
        if tid not in (first, pair["reverse"])
    )
    forged = result.ledger.reverse(other, reason="by hand", posted_at=0)
    result.ledger.conn.execute(
        "UPDATE transactions SET description = ? WHERE id = ?",
        (money_repair.reversal_description(pair["reverse"], plan["id"]), forged),
    )
    (tmp_path / money_repair.APPLIED).write_text(json.dumps(record | {"reversed": [pair | {"reversal": forged}]}))
    before = rows(result)
    assert command(money_repair.undo, tmp_path, result, plan["id"])[0] == 2
    assert rows(result) == before
    assert f"#{forged} is no longer the repair's reversal of #{pair['reverse']}" in capsys.readouterr().err
