"""JS4: the memory revision rule, the scoped diff, the checks, and the reconciliation (no network, no Claude)."""
import json

import pytest

from js4 import checks
from js4.memory import Notes, StaleWrite


class T:
    def __init__(self): self.events = []
    def log(self, e, **d): self.events.append((e, d))


def test_stale_write_is_rejected_and_merged_not_lost(tmp_path):
    n = Notes(tmp_path)
    v0 = n.read()
    n.write(v0, {"a1": {"board": "A"}}, "A")                  # A writes v1 from v0
    with pytest.raises(StaleWrite):
        n.write(v0, {"b1": {"board": "B"}}, "B")              # B's copy is v0: rejected
    r = Notes(tmp_path).write_with_retry(v0, {"b1": {"board": "B"}}, "B", T())
    assert r["status"] == "written after merge" and set(n.read()["entries"]) == {"a1", "b1"} and n.read()["version"] == 2


def test_without_the_version_check_the_update_is_lost(tmp_path):    # the premortem, in miniature
    n = Notes(tmp_path)
    v0 = n.read()
    n.write(v0, {"a1": {"board": "A"}}, "A")
    n.write(v0, {"b1": {"board": "B"}}, "B", check_version=False)
    assert set(n.read()["entries"]) == {"b1"}


def test_a_refused_writer_writes_nothing(tmp_path):              # PLAN.md v2, R6
    class Racing(Notes):                                       # a third writer lands before each of B's attempts
        def write(self, base, changes, writer, check_version=True):
            if writer == "B":
                super().write(super().read(), {f"c{super().read()['version']}": {"board": "C"}}, "C")
            return super().write(base, changes, writer, check_version)
    n = Racing(tmp_path)
    v0 = n.read()
    r = n.write_with_retry(v0, {"b1": {"board": "B"}}, "B", T())
    final = Notes(tmp_path).read()
    writers = [json.loads(l)["writer"] for l in open(tmp_path / "history.jsonl")]
    assert r["status"] == "not written" and "b1" not in final["entries"] and "B" not in writers


def test_sponsorship_reader_catches_the_negated_quote():               # PLAN.md v2, R3
    text = "We do not sponsor visas for this role. You will build pipelines."
    assert checks.sponsorship_in_text(text) == "no"
    r = checks.check_sponsorship({"value": "yes", "quote": "sponsor visas for this role"}, text)
    assert r["status"] == "contradicted"


def test_sponsorship_both_sides_is_conflicting():
    text = "Visa sponsorship: We do sponsor visas! However, we aren't able to successfully sponsor visas for every role."
    assert checks.sponsorship_in_text(text) == "conflicting"
    assert checks.check_sponsorship({"value": "yes"}, text)["status"] == "contradicted"
    assert checks.check_sponsorship({"value": "unclear"}, text)["status"] == "verified"


def test_pay_regex_reads_the_digits():
    assert checks.pay_in_text("The annual salary is $170,000—$220,000 USD.") == (170000, 220000)
    assert checks.check_pay({"value": "$170,000-$220,000"}, "Annual: $170,000 - $220,000")["status"] == "verified"
    assert checks.check_pay({"value": "$190,000-$220,000"}, "Annual: $170,000 - $220,000")["status"] == "contradicted"


def test_independent_reader_counts_raw_jobs_and_skips_unlisted():     # PLAN.md v2, R4
    raw = json.dumps({"jobs": [{"id": "1"}, {"id": "2", "isListed": False}]}).encode()
    assert checks.raw_ids("ashby", raw) == ["1"] and checks.raw_ids("greenhouse", raw) == ["1", "2"]


def test_planted_99_is_caught(tmp_path):
    import gzip
    from js4.reconcile import reconcile
    run = tmp_path / "run"; (run / "raw").mkdir(parents=True)
    raw = json.dumps({"jobs": [{"id": 1}, {"id": 2}]}).encode()
    (run / "raw" / "greenhouse-x.json.gz").write_bytes(gzip.compress(raw))
    (run / "notes-before.json").write_text(json.dumps({"version": 0, "entries": {}}))
    (run / "trace.jsonl").write_text(json.dumps({"event": "run-start", "plan_sha256": "h"}) + "\n" +
                                     json.dumps({"event": "S4-diff", "board": "greenhouse:x", "new": 2}) + "\n")
    good = {"plan_sha256": "h", "boards": {"greenhouse:x": {"status": "ok", "today": 2, "new": 2, "gone_candidates": 0}}}
    (run / "report.json").write_text(json.dumps(good))
    assert reconcile(run)["ok"]
    good["boards"]["greenhouse:x"]["new"] = 99
    (run / "report.json").write_text(json.dumps(good))
    rec = reconcile(run)
    assert not rec["ok"] and any(m["report"] == 99 for m in rec["mismatches"])


def test_no_decision_reads_untrusted_text():                            # premortem 2
    import pathlib
    root = pathlib.Path(__file__).resolve().parent.parent
    for f in (root / "js4").glob("*.py"):
        src = f.read_text()
        assert src.count("untrusted_text") <= 1, f.name           # written once (run.py), never read


def test_shrink_guard_stops_a_board_that_suddenly_shrinks(tmp_path):     # PLAN.md v2, R5
    import gzip
    from js3 import filterdoc
    from js4 import run as runmod
    snap = tmp_path / "snap"; (snap / "raw").mkdir(parents=True)
    jobs = [{"id": i, "title": "AI Engineer", "location": {"name": "Boston"}, "content": "Python",
             "absolute_url": f"https://x/{i}"} for i in range(3)]
    (snap / "raw" / "greenhouse-anthropic.json.gz").write_bytes(gzip.compress(json.dumps({"jobs": jobs}).encode()))
    base = {"version": 1, "entries": {f"greenhouse:anthropic:{i}": {"board": "greenhouse:anthropic", "status": "listed"}
                                      for i in range(100, 160)}}
    out = runmod.work("A", ["greenhouse:anthropic"], base, "replay", str(snap), tmp_path / "run",
                      runmod.Trace(tmp_path / "run" / "trace.jsonl"), filterdoc.load(), [])
    r = out["boards"]["greenhouse:anthropic"]
    assert r["status"] == "unverified" and out["changes"] == {}          # stopped; nothing to write for it
