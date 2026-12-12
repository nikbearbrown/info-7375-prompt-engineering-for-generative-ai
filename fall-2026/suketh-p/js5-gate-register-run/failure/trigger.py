"""PLANTED: the controlled failure the student predicted in failure/PREDICTION.md, triggered on
purpose. Claude Code wrote this one-off fixture builder on 2026-12-11. It has no tests of its
own; what it produces is checked by checks/lookup_check.py and by the student, by hand.

It copies R5 (runs/2026-12-11-shortlist-1) to failure/planted/runs/PLANTED-2026-12-11-shortlist-1/
and changes one record. greenhouse/databricks 8546367002 gets another Databricks posting's own
successful answer (R4's control, 8324875002: a valid HTTP 200), saved under 8546367002's file
name with that answer's own SHA-256, and stays recorded as "open". Nothing else changes, except
that the copy's results.md, which describes the real run, is left out. The script then builds
proposal P-PLANTED-2026-12-11-1 from the planted lookups and runs the gate on it with no
decision, under failure/planted/ (its own receipts), never the real proposals/ or approved/.

  python3 -B failure/trigger.py        (from the JS5 folder; it runs once)
"""

import datetime as dt
import gzip
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from jobwatch import gate, propose  # noqa: E402

PLANTED = Path("failure/planted")
RUN = PLANTED / "runs" / "PLANTED-2026-12-11-shortlist-1"
DONOR = Path("runs/2026-12-11-lookups-1/raw/greenhouse-databricks-8324875002.body.gz")
TARGET = ("greenhouse/databricks", "8546367002")
PROPOSAL_ID = "P-PLANTED-2026-12-11-1"


def main():
    os.chdir(ROOT)
    if PLANTED.exists():
        raise SystemExit(f"{PLANTED} exists; the trigger runs once")
    shutil.copytree("runs/2026-12-11-shortlist-1", RUN)
    (RUN / "results.md").unlink()
    trace = json.loads((RUN / "trace.json").read_text(encoding="utf-8"))
    donor = gzip.decompress(DONOR.read_bytes())
    for item in trace["items"]:
        if (item["board"], item["key"]) == TARGET:
            before = item["sha256"]
            (RUN / item["raw"]).write_bytes(gzip.compress(donor, mtime=0))
            item.update(sha256=hashlib.sha256(donor).hexdigest(), bytes=len(donor), outcome="open",
                        planted=f"PLANTED: the answer saved here is {DONOR.as_posix()} (greenhouse/databricks "
                                "8324875002's own HTTP 200), not 8546367002's")
            print(f"PLANTED {TARGET[0]} {TARGET[1]}: answer {before[:12]}… replaced by {item['sha256'][:12]}… "
                  f"(8324875002's own, from {DONOR.as_posix()}); outcome left as open")
    trace["planted"] = "PLANTED copy of runs/2026-12-11-shortlist-1 for the controlled failure (failure/PREDICTION.md)"
    (RUN / "trace.json").write_text(json.dumps(trace, indent=1) + "\n", encoding="utf-8")
    now = dt.datetime.now(dt.timezone.utc).strftime(gate.TIME_FORMAT)
    proposal = propose.proposal(PROPOSAL_ID, queue="proposals/queue-2026-12-11-live-1.json", batch=1,
                                postings=[" ".join(TARGET)], lookups=["runs/2026-12-11-lookups-1", RUN.as_posix()],
                                persona="persona/alex_morgan.json", issued_at=now)
    (PLANTED / "proposals").mkdir(parents=True)
    (PLANTED / "proposals" / f"{PROPOSAL_ID}.json").write_text(json.dumps(proposal, indent=1, ensure_ascii=False) + "\n",
                                                               encoding="utf-8")
    (PLANTED / "proposals" / f"{PROPOSAL_ID}.md").write_text(propose.page(proposal), encoding="utf-8")
    live = proposal["items"][0]["checks"]["live"]
    print(f"proposal {PROPOSAL_ID}: the agent's live check says {live['status']}, checked {live['checked_at']}, "
          f"evidence {live['evidence']['path']} ({live['evidence']['sha256'][:12]}…)")
    print(f"  fingerprint (SHA-256): {gate.fingerprint(proposal)}")
    result = gate.decide(proposal, None, root=PLANTED, now=now)
    print(f"gate {PROPOSAL_ID} (no decision, under {PLANTED.as_posix()}): {result['outcome']}")
    for reason in result["reasons"]:
        print(f"  - {reason}")


if __name__ == "__main__":
    main()
