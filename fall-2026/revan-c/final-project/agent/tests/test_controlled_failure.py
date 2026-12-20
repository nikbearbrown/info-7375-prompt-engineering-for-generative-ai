"""The controlled-failure trigger, offline (SEEDED).

test_before_recovery was written BEFORE the recovery (commit a3ebdd7, then without the recovery=False
argument). It now runs with the loop check turned off, to keep the "before" behavior visible.
The other tests were written with the recovery (2026-12-20).
"""

from __future__ import annotations

from evals import controlled_failure as cf


def test_before_recovery_failure_reaches_user_and_check_catches_it():
    r = cf.run_offline(recovery=False)
    assert r["label"].startswith("SEEDED")
    assert r["shown_to_user"] == cf.SEEDED_ANSWER          # nothing stops or marks it
    assert r["unmatched_numbers"] == ["117.49", "0.13"]    # the computed numbers, and only those
    assert r["grounding"]["status"] == "not_checked" and r["repair_request"] is None
    assert [t["name"] for t in r["tools"]] == ["get_quote_history"]


def test_recovery_repairs_the_answer():
    r = cf.run_offline()
    assert r["grounding"] == {"status": "repaired", "first": ["117.49", "0.13"], "repaired": True, "final": []}
    assert r["shown_to_user"] == cf.SEEDED_REPAIRED
    assert r["unmatched_numbers"] == []                    # the eval check agrees on the shown text
    assert "117.49, 0.13" in r["repair_request"]
    assert r["passes"] == 3


def test_recovery_warns_when_the_repair_fails():
    r = cf.run_offline(repair_text=cf.SEEDED_ANSWER)        # the model repeats the bad answer
    assert r["grounding"]["status"] == "warning"
    assert r["shown_to_user"].startswith(cf.SEEDED_ANSWER)
    assert "[Check: these numbers are not in the Reminx data and may be wrong: 117.49, 0.13." in r["shown_to_user"]
    assert r["passes"] == 3                                 # one repair only
