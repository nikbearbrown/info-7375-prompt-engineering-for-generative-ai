"""The damage clock (klaxon.checks.damage_clock, week 9, item 2), offline: its measures, its file, its thread, and
the lines make approve shows. The money checks' reports here are made up, but one: the first piece's own ledger
(SQLite), whose naive handler books one webhook twice, measured by the real money check."""

import json
import threading

import pytest

from klaxon import alerts
from klaxon.checks import damage_clock
from klaxon.checks.money import InvariantResult, MoneyReport
from klaxon.demo import duplicate_webhook

T0 = 1_792_400_000  # 2026-10-19T08:53:20Z


def at(seconds):
    from klaxon.agent.gate import utc

    return utc(T0 + seconds)


def report(off=0, **failed):
    invariants = [InvariantResult(name, False, "made up", evidence) for name, evidence in failed.items()]
    return MoneyReport(not failed, 0, 0, off, invariants)


def counted(event, times, cents, sent=True):
    item = {"event_id": event, "payment_id": "pay_1", "amount_cents": cents, "times_posted": times, "expected": 1}
    return item | ({"type": "payment.succeeded"} if sent else {"expected": 0})


def charged(payment, amount, *charges):
    return {
        "payment_id": payment,
        "amount_cents": amount,
        "provider_charges": [{"id": f"ch_{n}", "amount_cents": cents} for n, cents in enumerate(charges)],
        "problem": "made up",
    }


def reading(seconds, outcome="failed", over=(0, 0), twice=(0, 0), off=0, why=None):
    found = {"at_utc": at(seconds), "outcome": outcome}
    if outcome not in damage_clock.RAN:
        return found | {"why": why}
    measures = {
        "overcharged": {"payments": over[0], "cents": over[1]},
        "counted_twice": {"events": twice[0], "cents": twice[1]},
        "money_off_cents": off,
    }
    return found | {"measures": measures}


# The measures


def test_events_counted_more_than_once_are_measured_by_the_real_money_check():
    result = duplicate_webhook.run("naive", seed=7)
    [doubled] = [i for i in result.report.invariant("posted_exactly_once").evidence if i["times_posted"] == 2]
    measures = damage_clock.measure(result.report)
    assert measures["counted_twice"] == {"events": 1, "cents": doubled["amount_cents"]}
    assert measures["money_off_cents"] == doubled["amount_cents"] and measures["overcharged"] == {
        "payments": 0,
        "cents": 0,
    }


def test_counted_cents_are_what_was_counted_over_and_a_posting_never_sent_is_not_counted_twice():
    found = damage_clock.measure(
        report(
            posted_exactly_once=[
                counted("evt_1", 2, 2_500),
                counted("evt_2", 3, 1_000),  # counted twice over
                counted("evt_3", 0, 900),  # lost: not counted twice
                counted("evt_4", 2, 700, sent=False),  # never sent: a person's
            ]
        )
    )
    assert found["counted_twice"] == {"events": 2, "cents": 2_500 + 2 * 1_000}


def test_overcharged_payments_are_ours_charged_more_than_their_amount():
    found = damage_clock.measure(
        report(
            off=0,
            payments_match_provider=[
                charged("pmt_1", 500, 50_000),  # the money-unit bug: 100 times the amount
                charged("pmt_2", 500, 500, 500),  # charged twice
                charged("pmt_3", 500, 400),  # charged less: not overcharged
                charged(None, None, 9_999) | {"amount_cents": None},  # charged but not ours: not a payment of ours
                charged("pmt_4", 500),  # succeeded but never charged
            ],
        )
    )
    assert found["overcharged"] == {"payments": 2, "cents": 49_500 + 500}


def test_a_check_that_passed_measures_no_damage():
    found = damage_clock.measure(MoneyReport(True, 0, 0, 0, [InvariantResult("posted_exactly_once", True, "ok")]))
    assert found == {
        "overcharged": {"payments": 0, "cents": 0},
        "counted_twice": {"events": 0, "cents": 0},
        "money_off_cents": 0,
    }


def test_a_reading_keeps_measures_when_the_check_gave_a_verdict_and_why_when_not():
    made = report(off=2_500, posted_exactly_once=[counted("evt_1", 2, 2_500)])
    assert damage_clock.entry(at(0), "failed", None, made)["measures"]["counted_twice"] == {"events": 1, "cents": 2_500}
    stalled = damage_clock.entry(at(0), "could not settle", "x" * 900, None)
    assert stalled == {"at_utc": at(0), "outcome": "could not settle", "why": "x" * damage_clock.MAX_WHY}
    assert "measures" not in damage_clock.entry(at(0), "could not run", "no", made)


def test_the_clock_reads_at_the_alert_rules_interval():
    assert damage_clock.EVERY_SECONDS == alerts.EVERY_SECONDS == 15.0


# The file


def test_readings_are_appended_and_read_back_oldest_first_and_a_bad_line_is_left_out(tmp_path):
    assert damage_clock.load(tmp_path) == []  # a run from before the clock
    damage_clock.append(tmp_path, reading(0) | {"seq": 0})
    with open(tmp_path / damage_clock.CLOCK_FILE, "a") as handle:
        handle.write('{"half a line\n[1, 2]\n{"at_utc": "yesterday", "outcome": "failed"}\n')
    damage_clock.append(tmp_path, reading(15, "passed") | {"seq": 1})
    assert [found["seq"] for found in damage_clock.load(tmp_path)] == [0, 1]


# The thread


class Waits:
    """The clock's wait, scripted: False (go on) n times, then True (stopped)."""

    def __init__(self, n):
        self.left, self.asked = n, []

    def __call__(self, seconds):
        self.asked.append(seconds)
        self.left -= 1
        return self.left < 0


def test_the_clock_reads_every_interval_until_stopped_and_numbers_each_reading(tmp_path):
    made = iter([reading(15), reading(30, "passed")])
    clock = damage_clock.Clock(tmp_path, lambda: next(made), decided=lambda: False)
    clock._save(reading(0))  # the reading at the request
    waits = Waits(2)
    clock.run(waits)
    assert waits.asked == [damage_clock.EVERY_SECONDS] * 3
    assert [(found["seq"], found["at_utc"]) for found in damage_clock.load(tmp_path)] == [
        (0, at(0)),
        (1, at(15)),
        (2, at(30)),
    ]


def test_the_clock_stops_once_the_request_is_decided(tmp_path):
    calls = []
    clock = damage_clock.Clock(tmp_path, lambda: calls.append(1) or reading(15), decided=lambda: len(calls) == 1)
    clock.run(Waits(5))
    assert calls == [1] and len(damage_clock.load(tmp_path)) == 1


def test_a_reading_under_way_when_the_clock_stops_is_not_saved(tmp_path):
    clock = damage_clock.Clock(tmp_path, lambda: clock._stop.set() or reading(15), decided=lambda: False)
    clock.run(Waits(5))
    assert damage_clock.load(tmp_path) == []


def test_a_reading_or_a_write_that_fails_stops_the_clock_and_never_the_run(tmp_path):
    def broken():
        raise OSError("no")

    damage_clock.Clock(tmp_path, broken, decided=lambda: False).run(Waits(5))  # returns, raises nothing
    clock = damage_clock.Clock(tmp_path / "gone", lambda: reading(15), decided=lambda: False)
    clock.run(Waits(5))  # its folder does not exist: the write fails, and the clock stops


def test_the_clock_starts_with_the_reading_at_the_request_and_its_thread_stops_when_told(tmp_path):
    clock = damage_clock.Clock(tmp_path, lambda: reading(15), decided=lambda: False)
    clock.start(reading(0, twice=(1, 2_500), off=2_500))
    assert clock.running and [t.name for t in threading.enumerate()].count("damage-clock") >= 1
    with pytest.raises(RuntimeError, match="already started"):
        clock.start(reading(0))
    clock.stop()
    assert not clock.running
    [first] = damage_clock.load(tmp_path)
    assert first["seq"] == 0 and first["measures"]["counted_twice"] == {"events": 1, "cents": 2_500}


# What make approve shows


def test_growing_damage_shows_the_request_the_latest_and_the_growth_a_minute():
    readings = [
        reading(0, twice=(12, 32_150), off=89_182),
        reading(15, twice=(14, 37_100), off=94_132),
        reading(90, twice=(24, 64_150), off=121_182),
    ]
    assert damage_clock.lines(readings, T0 + 98) == [
        "The damage while it waits, read by code every 15 s, plus the time each reading takes (the model sees none of it):",
        f"  at the request  {at(0)}  0 overcharged payments ($0.00), 12 events counted more than once ($321.50);"
        " our books $891.82 ahead of the provider's balance",
        f"  latest          {at(90)}  (8 s ago)  0 overcharged payments ($0.00), 24 events counted more than once"
        " ($641.50); our books $1,211.82 ahead of the provider's balance",
        "  growth a minute since the request: overcharged payments +0.0 ($0.00), events counted more than once +8.0"
        f" (+$213.33), money off +$213.33 (from {at(0)} to {at(90)})",
    ]


def test_overcharged_payments_growing_are_shown_with_their_cents():
    readings = [reading(0, over=(149, 1_475_100)), reading(60, over=(209, 2_069_100))]
    lines = damage_clock.lines(readings, T0 + 75)
    assert lines[2].startswith(f"  latest          {at(60)}  (15 s ago)  209 overcharged payments ($20,691.00),")
    assert lines[3].startswith("  growth a minute since the request: overcharged payments +60.0 (+$5,940.00),")


def test_with_no_money_damage_found_it_says_so():
    passed = [
        reading(0, "passed"),
        reading(15, "passed"),
        reading(30, "could not run", why="the money check could not run (OSError)"),
    ]
    lines = damage_clock.lines(passed, T0 + 200)
    assert lines[1] == f"  at the request  {at(0)}  the money check passed: no money damage"
    assert lines[2] == (
        f"  latest          {at(30)}  (2 min 50 s ago)  could not run: the money check could not run (OSError)"
    )
    assert lines[3] == "  No money damage found: the money check passed at 2 of 3 readings (the others could not run)."
    assert damage_clock.lines(passed[:2], T0 + 20)[-1] == (
        "  No money damage found: the money check passed at 2 of 2 readings."
    )


def test_faults_whose_check_cannot_settle_find_no_money_damage_and_say_why():
    why = "not settled after 15.03 s: webhooks up to its cutoff not acknowledged by our receiver yet"
    stalled = [reading(0, "could not settle", why=why), reading(16, "could not settle", why=why)]
    assert damage_clock.lines(stalled, T0 + 20)[-1] == (
        f"  No money damage found: no reading could run, so none is known (the latest could not settle: {why})."
    )


def test_a_latest_reading_that_could_not_run_is_shown_and_growth_comes_from_the_newest_that_ran():
    readings = [
        reading(0, twice=(1, 2_500), off=2_500),
        reading(60, twice=(3, 7_500), off=7_500),
        reading(75, "could not run", why="the money check could not run (ConnectError)"),
    ]
    lines = damage_clock.lines(readings, T0 + 80)
    assert (
        lines[2]
        == f"  latest          {at(75)}  (5 s ago)  could not run: the money check could not run (ConnectError)"
    )
    assert lines[3] == (
        "  growth a minute since the request: overcharged payments +0.0 ($0.00), events counted more than once +2.0"
        f" (+$50.00), money off +$50.00 (from {at(0)} to {at(60)})"
    )


def test_growth_is_not_known_without_a_reading_at_the_request_or_a_later_one():
    late = [reading(0, "could not settle", why="slow"), reading(15, twice=(1, 2_500), off=2_500)]
    assert (
        damage_clock.lines(late, T0 + 20)[-1]
        == "  growth a minute: not known: the reading at the request could not settle"
    )
    alone = [reading(0, twice=(1, 2_500), off=2_500)]
    assert damage_clock.lines(alone, T0 + 9)[2:] == [
        "  no later reading yet: the one at the request is 9 s old",
        "  growth a minute since the request: not known yet: no later reading ran",
    ]


def test_with_no_reading_saved_it_says_so():
    assert damage_clock.lines([], T0) == [
        "The damage while it waits, read by code every 15 s, plus the time each reading takes (the model sees none of it):",
        "  No reading is saved for this request.",
    ]


def test_the_reading_shown_is_the_latest_with_its_age():
    readings = [reading(0) | {"seq": 0}, reading(30, twice=(2, 5_000)) | {"seq": 1}]
    assert damage_clock.shown(readings, T0 + 42) == {
        "seq": 1,
        "at_utc": at(30),
        "outcome": "failed",
        "measures": readings[1]["measures"],
        "age_seconds": 12,
        "readings": 2,
    }
    assert damage_clock.shown([], T0) is None
    stalled = damage_clock.shown([reading(0, "could not settle", why="slow") | {"seq": 0}], T0 + 3)
    assert stalled == {
        "seq": 0,
        "at_utc": at(0),
        "outcome": "could not settle",
        "why": "slow",
        "age_seconds": 3,
        "readings": 1,
    }
    assert json.dumps(stalled)  # it goes in the gate's log line as it is


def test_a_failed_reading_with_no_damage_measured_says_it_failed_and_on_what():
    made = report(refunds_match_provider=[{"refund_id": "rfd_1", "problem": "refunded twice"}])
    found = damage_clock.entry(at(0), "failed", None, made)
    assert found["failed"] == ["refunds_match_provider"]
    assert damage_clock.describe(found) == (
        "the money check failed (refunds_match_provider), but on no overcharge, no event counted twice and no money off"
    )
    assert damage_clock.lines([found], T0 + 1)[-1].startswith("  growth a minute since the request: not known yet")


def test_a_line_whose_measures_are_not_whole_is_left_out(tmp_path):
    damage_clock.append(tmp_path, reading(0) | {"seq": 0})
    broken = reading(15) | {"seq": 1}
    del broken["measures"]["counted_twice"]
    damage_clock.append(tmp_path, broken)
    damage_clock.append(tmp_path, reading(30) | {"seq": 2, "measures": {"money_off_cents": "12"}})
    assert [found["seq"] for found in damage_clock.load(tmp_path)] == [0]


def test_the_reading_logged_keeps_what_failed_as_shown():
    made = report(refunds_match_provider=[{"refund_id": "rfd_1", "problem": "refunded twice"}])
    found = damage_clock.entry(at(0), "failed", None, made) | {"seq": 0}
    assert damage_clock.shown([found], T0 + 2)["failed"] == ["refunds_match_provider"]
