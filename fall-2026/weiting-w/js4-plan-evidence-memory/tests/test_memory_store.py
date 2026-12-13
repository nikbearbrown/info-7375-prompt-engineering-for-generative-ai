"""PLAN.md section 10, and premortem P5."""

from __future__ import annotations

import json

import pytest

from memory.store import SOURCE_LABELS, BadFact, Fact, Stale, StaleWrite, Store
from plan import caps as capsmod


class Mem:
    """An in-memory stand-in for Caps, so a test does not touch the real log."""

    def __init__(self):
        self.files: dict[str, str] = {}

    def exists(self, rel): return rel in self.files
    def read_text(self, rel): return self.files[rel]
    def read_json(self, rel): return json.loads(self.files[rel])
    def write_text(self, rel, text): self.files[rel] = text
    def write_json(self, rel, obj, indent=1):
        self.files[rel] = json.dumps(obj, default=str)
    def append_text(self, rel, text):
        self.files[rel] = self.files.get(rel, "") + text


def fresh() -> Store:
    return Store(Mem(), run="test")


OK = {"key": "k", "value": 1, "source": "measured", "observed_at": "2026-11-11"}


# -- source labels ---------------------------------------------------------

def test_a_fact_without_a_source_is_rejected():
    s = fresh()
    with pytest.raises(BadFact) as exc:
        s.write([{k: v for k, v in OK.items() if k != "source"}], 0)
    assert "source has no default" in str(exc.value)


def test_a_source_outside_the_closed_list_is_rejected():
    s = fresh()
    with pytest.raises(BadFact):
        s.write([dict(OK, source="probably")], 0)


def test_a_fact_without_an_observed_at_is_rejected():
    s = fresh()
    with pytest.raises(BadFact):
        s.write([{k: v for k, v in OK.items() if k != "observed_at"}], 0)


def test_a_value_of_none_is_a_value():
    s = fresh()
    s.write([dict(OK, value=None)], 0)
    assert s.latest()["k"].value is None


def test_measured_and_stated_by_source_are_different_labels():
    assert "measured" in SOURCE_LABELS and "stated-by-source" in SOURCE_LABELS
    assert "measured" != "stated-by-source"


# -- the stale write, premortem P5 ----------------------------------------

def test_a_write_with_a_version_that_is_behind_is_rejected():
    s = fresh()
    s.write([OK], 0)                      # head -> 1
    s.write([dict(OK, value=2)], 1)       # head -> 2
    before = (s.head(), s.line_count())
    with pytest.raises(StaleWrite) as exc:
        s.write([dict(OK, value=999)], 1)     # legitimately read, now behind
    assert exc.value.expected == 1 and exc.value.current == 2
    assert (s.head(), s.line_count()) == before, "head or log moved"
    assert s.latest()["k"].value == 2


def test_a_write_with_a_version_that_is_ahead_is_also_rejected():
    """P5: this is the easy direction, and it must not be the only test."""
    s = fresh()
    s.write([OK], 0)
    with pytest.raises(StaleWrite):
        s.write([dict(OK, value=5)], 9)


def test_nothing_is_appended_when_one_fact_in_a_batch_is_bad():
    s = fresh()
    s.write([OK], 0)
    lines = s.line_count()
    with pytest.raises(BadFact):
        s.write([dict(OK, value=7), dict(OK, source="nope")], 1)
    assert s.line_count() == lines, "a rejected batch left a partial write"


def test_there_is_no_flag_for_last_write_wins():
    import inspect
    sig = inspect.signature(Store.write)
    assert set(sig.parameters) == {"self", "facts", "expected_version"}


# -- fresh is not true, PLAN.md 10.4 --------------------------------------

def test_current_returns_stale_for_an_old_observation():
    s = fresh()
    s.write([dict(OK, observed_at="2026-11-11", max_age_days=7)], 0)
    got = s.current("k", as_of="2026-12-06")
    assert isinstance(got, Stale)
    assert got.age_days == 25 and got.max_age_days == 7
    assert "not current" in str(got)


def test_current_returns_the_fact_when_the_observation_is_young():
    s = fresh()
    s.write([dict(OK, observed_at="2026-12-05", max_age_days=7)], 0)
    assert isinstance(s.current("k", as_of="2026-12-06"), Fact)


def test_a_rule_has_no_max_age_and_never_goes_stale():
    s = fresh()
    s.write([dict(OK, key="rule/threshold", value=6, source="stated-by-me",
                  observed_at="2026-11-11")], 0)
    assert isinstance(s.current("rule/threshold", as_of="2030-01-01"), Fact)


def test_observed_at_and_written_at_are_separate_fields():
    s = fresh()
    s.write([OK], 0)
    f = s.latest()["k"]
    assert f.observed_at == "2026-11-11"
    assert f.written_at != f.observed_at
    assert f.written_at.startswith("20")


def test_there_is_no_accessor_that_returns_a_bare_value():
    """Wrong version P-W4: a store that always answers."""
    public = [n for n in dir(Store) if not n.startswith("_")]
    assert sorted(public) == ["all", "current", "head", "latest", "line_count",
                              "write"]


# -- A6: retraction -------------------------------------------------------

def test_a_retracted_key_is_not_carried_forward():
    s = fresh()
    s.write([dict(OK, key="gate/G3", value=26, source="replayed")], 0)
    assert s.latest()["gate/G3"].value == 26
    s.write([dict(OK, key="gate/G3", value=None, source="derived",
                  note="retracted")], 1)
    assert s.latest()["gate/G3"].value is None


def test_a_retraction_is_none_and_not_zero():
    """JS3's wrong version W1, in the memory store."""
    s = fresh()
    s.write([dict(OK, key="gate/G3", value=26, source="replayed")], 0)
    s.write([dict(OK, key="gate/G3", value=None, source="derived")], 1)
    f = s.latest()["gate/G3"]
    assert f.value is None
    assert f.value != 0


def test_without_a_retraction_the_store_would_still_answer():
    """The defect A6 fixed, kept as a test so it cannot come back quietly."""
    s = fresh()
    s.write([dict(OK, key="gate/G3", value=26, source="replayed")], 0)
    s.write([dict(OK, key="bucket/gated", value=417, source="derived")], 1)
    day2 = s.latest(upto=2)
    assert day2["gate/G3"].value == 26, (
        "latest() carries a key forward; that is the behaviour, and A6 is "
        "about M2 writing a retraction rather than about changing it here")
    assert day2["gate/G3"].version == 1


def test_the_real_log_retracts_exactly_one_key():
    caps = capsmod.reader("test")
    s = Store(caps, run="test")
    v2 = [f for f in s.all() if f.version == 2]
    nulls = [f for f in v2 if f.value is None]
    assert [f.key for f in nulls] == ["gate/G3_job_family"]
    assert "retracted" in nulls[0].note


# -- the real log, as this run left it ------------------------------------

def test_the_real_log_has_two_versions_and_every_fact_has_a_source():
    caps = capsmod.reader("test")
    s = Store(caps, run="test")
    facts = s.all()
    assert facts, "run the plan first"
    assert {f.version for f in facts} == {1, 2}
    assert all(f.source in SOURCE_LABELS for f in facts)
    assert all(f.observed_at for f in facts)


def test_day_one_facts_are_replayed_not_measured():
    caps = capsmod.reader("test")
    s = Store(caps, run="test")
    day1 = [f for f in s.all() if f.version == 1]
    buckets = [f for f in day1 if f.key.startswith("bucket/")]
    assert buckets and all(f.source == "replayed" for f in buckets), \
        "PLAN.md 2.2: day 1 is a replay of a record, not an execution"


# -- A9: the seen-postings state, over two real days ----------------------

def _seen():
    caps = capsmod.reader("test")
    return Store(caps, facts="memory/seen.jsonl", head="memory/seen-head.json",
                 run="test")


def test_the_seen_store_has_two_real_days():
    import pytest
    s = _seen()
    facts = s.all()
    if not facts:
        pytest.skip("run the plan first")
    assert {f.version for f in facts} == {1, 2}
    by_version = {}
    for f in facts:
        by_version.setdefault(f.version, set()).add(f.observed_at)
    assert by_version[1] == {"2026-10-31"}
    assert by_version[2] == {"2026-11-11"}


def test_the_seen_store_labels_a_title_as_the_employers_own_words():
    """`stated-by-source`, not `measured`: a title is a claim the board makes."""
    s = _seen()
    titles = [f for f in s.all() if f.key.endswith("/title")]
    assert titles
    assert {f.source for f in titles} == {"stated-by-source"}
    live = [f for f in s.all() if f.key.endswith("/live")]
    assert {f.source for f in live} == {"measured"}


def test_a_posting_that_is_gone_is_retracted_not_deleted():
    """A9 + A6. The key stays, with False, and version 1's True stays too."""
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    d = json.loads((root / "evidence" / "liveness-diff.json").read_text())
    s = _seen()
    latest = s.latest()
    for pid in d["gone_ids"]:
        key = f"seen/{pid}/live"
        assert key in latest, key
        assert latest[key].value is False
        assert latest[key].version == 2
    v1 = s.latest(upto=1)
    for pid in d["gone_ids"]:
        assert v1[f"seen/{pid}/live"].value is True


def test_the_retraction_is_false_and_not_a_missing_key():
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    d = json.loads((root / "evidence" / "liveness-diff.json").read_text())
    s = _seen()
    gone = set(d["gone_ids"])
    keys = {f.key for f in s.all()}
    assert all(f"seen/{p}/live" in keys for p in gone)
    # and the titles from day 1 are still there, so "I saw this once" survives
    assert all(f"seen/{p}/title" in keys for p in gone)


def test_the_stale_write_on_the_seen_store_was_rejected():
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    r = json.loads((root / "evidence" / "stale-write-seen.txt")
                   .read_text().split("\n--- json ---\n")[1])
    assert r["rejected"] is True
    assert r["head_before"] == r["head_after"] == 2
    assert r["lines_before"] == r["lines_after"]
    assert r["value_it_tried_to_write"] is True
    assert r["value_still_in_the_store"] is False, \
        "a stale writer must not be able to mark a closed posting live again"


def test_fresh_is_not_true_is_a_named_posting_with_both_dates():
    import json
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    d = json.loads((root / "evidence" / "liveness-diff.json").read_text())
    c = d["fresh_is_not_true"]
    assert c["id"] in set(d["gone_ids"])
    assert c["title"]
    assert c["memory_says_live_as_of"] == "2026-10-31"
    assert c["what_version_1_held"] is True
    assert c["what_version_2_holds"] is False
    assert "2026-11-11" in c["absent_from"]


def test_the_store_distinguishes_wrong_from_old():
    """Two different failures, and max_age_days catches only one of them."""
    import json
    from pathlib import Path

    from memory.store import Stale
    root = Path(__file__).resolve().parents[1]
    d = json.loads((root / "evidence" / "liveness-diff.json").read_text())
    s = _seen()
    got = s.current(f"seen/{d['fresh_is_not_true']['id']}/live")
    assert isinstance(got, Stale)
    assert got.fact.value is False      # wrong-ness was fixed by the retraction
    assert got.age_days > got.max_age_days   # old-ness is a separate verdict
