"""JS4 tests written AFTER the implementation, each in response to a surviving mutant.

These are not part of the tests-before-code commit (fdf1a12). Each names the mutant it was added for.
"""
import json

from js4_support import DROPPED, FakeFetcher, day2_bodies, make_base, now_seq
from jsmemory import run


def test_first_seen_survives_day2_and_keeps_its_seeded_label(tmp_path):
    """Added for mutant M11 (day 2 overwrote first_seen with the live source)."""
    base = make_base(tmp_path)
    assert run.run_day("day1-seeded", base=base, approve_state_write=True, now=now_seq(),
                       run_id="d1")["status"] == "finished"
    t = run.run_day("day2-live", base=base, approve_state_write=True, fetcher=FakeFetcher(day2_bodies()),
                    now=now_seq(), run_id="d2")
    assert t["status"] == "finished"
    records = json.loads((base / "state/js4/postings.json").read_text())["records"]
    retained = records["duolingo:" + next(k.split(":")[1] for k in records if k.startswith("duolingo:"))]
    assert retained["first_seen"]["mode"] == "seeded"
    assert retained["first_seen"]["observed_at"] == "2026-11-10T06:33:08+00:00"
    assert retained["status_sources"][-1]["mode"] == "live"
    assert retained["history"][-1]["mode"] == "seeded"
    gone = records[f"{DROPPED[0]}:{DROPPED[1]}"]
    assert gone["first_seen"]["mode"] == "seeded"
