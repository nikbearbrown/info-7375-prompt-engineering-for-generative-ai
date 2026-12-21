"""Per-card gate decisions (Isaac, 2026-12-20).

Why: Isaac tried the agent on his own résumé and found that one approve / refuse for a whole list
cannot say "card 3 yes, card 5 no". Now each card gets its own decision, given by number at a real
terminal; any card not named is deferred, so nothing unclear counts as a yes. Each approved card is
bound to its own hash, so a card changed after the answer falls back to defer instead of riding on
the old yes, while the other cards keep their answers.
"""

import json
from datetime import datetime, timedelta, timezone

import pytest

from agent.__main__ import main
from agent.gate import card_hash, check, record

NOW = datetime(2026, 12, 20, 13, 0, tzinfo=timezone.utc)


def _cards(n=3):
    return [{"board": "stripe", "posting_id": str(i), "title": f"Backend Engineer {i}", "location": "New York, NY",
             "url": f"https://stripe.com/jobs/{i}", "label": "apply", "reason": "all six steps pass",
             "quotes": ["Experience with Python"], "text_sha256": "a" * 64} for i in range(1, n + 1)]


def _answers(*replies):
    it = iter(replies)
    return lambda question: next(it)


def _decisions(result):
    return [result.per_card[("stripe", str(i))] for i in range(1, len(result.per_card) + 1)]


def test_approve_some_refuse_some_defer_the_rest():
    c = _cards(3)
    a = record(c, _answers("1", "3"), NOW)
    r = check(a, c, NOW + timedelta(minutes=1))
    assert _decisions(r) == ["approve", "defer", "refuse"]
    assert r.outcome == "approve"


def test_all_approves_every_card():
    c = _cards(3)
    r = check(record(c, _answers("all", ""), NOW), c, NOW)
    assert _decisions(r) == ["approve"] * 3


def test_bad_input_is_asked_once_more_then_counts_as_none():
    c = _cards(3)
    a = record(c, _answers("9", "x", "2", ""), NOW)     # approve: 9 (out of range), x (not a number) -> none
    assert [e["decision"] for e in a["per_card"]] == ["defer", "refuse", "defer"]


def test_a_card_in_both_answers_is_not_refused_and_not_approved_twice():
    c = _cards(2)
    a = record(c, _answers("1", "1", "1"), NOW)          # refuse "1" clashes twice -> refuse none
    assert [e["decision"] for e in a["per_card"]] == ["approve", "defer"]


def test_with_nobody_to_ask_every_card_is_deferred():
    c = _cards(2)
    a = record(c, None, NOW)
    assert a["cleared_by"] == "nobody" and all(e["decision"] == "defer" for e in a["per_card"])
    assert check(a, c, NOW).outcome == "defer"


def test_a_card_changed_after_the_answer_falls_back_to_defer_only_that_card():
    c = _cards(2)
    a = record(c, _answers("all", ""), NOW)
    c[1]["reason"] = "edited after the answer"
    r = check(a, c, NOW)
    assert _decisions(r) == ["approve", "defer"] and "changed" in r.reason


def test_a_card_added_after_the_answer_is_deferred():
    c = _cards(2)
    a = record(c, _answers("all", ""), NOW)
    c.append(_cards(3)[2])
    assert check(a, c, NOW).per_card[("stripe", "3")] == "defer"


@pytest.mark.parametrize("change", [{"cleared_by": "claude"}, {"at": (NOW + timedelta(hours=1)).isoformat()},
                                    {"at": (NOW - timedelta(hours=25)).isoformat()}])
def test_a_yes_that_fails_a_rule_approves_nothing(change):
    c = _cards(2)
    a = dict(record(c, _answers("all", ""), NOW), **change)
    r = check(a, c, NOW)
    assert r.outcome == "refuse" and "approve" not in r.per_card.values()


def test_card_hash_changes_with_any_field():
    c = _cards(1)[0]
    assert card_hash(c) != card_hash(dict(c, title="Other"))


def test_gate_command_moves_each_card_to_its_own_state(tmp_path, monkeypatch, capsys):
    from tests.test_audit_fixes import _paths, _run
    paths = _paths(tmp_path)
    r1 = _run(paths, [1, 2, 3])
    monkeypatch.setattr("sys.stdin.isatty", lambda: True)
    replies = iter(["1", "2"])
    monkeypatch.setattr("builtins.input", lambda q: next(replies))
    assert main(["gate", str(r1.run_dir)]) == 0
    assert "approved 1, refused 1, deferred 1" in capsys.readouterr().out
    approved = (r1.run_dir / "approved.md").read_text()
    assert "stripe.com/jobs/1" in approved and "jobs/2" not in approved and "jobs/3" not in approved
    r2 = _run(paths, [1, 2, 3])                     # only the deferred card comes back
    assert [c["posting_id"] for c in json.loads((r2.run_dir / "cards.json").read_text())] == ["3"]
