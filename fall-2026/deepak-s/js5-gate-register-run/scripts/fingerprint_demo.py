"""JS5 Phase 3d (SEEDED): copy the real day-3 proposal, change one posting, rebuild the fingerprint,
and run the gate with Deepak's real approval record. Expected: a different fingerprint and REFUSE.
Run: .venv/bin/python -B scripts/fingerprint_demo.py   (writes proposals/SEEDED_changed_20261213T205808Z-v1.json)
Written by Claude Code (claude-opus-5-5), 2026-12-13."""
import json
import subprocess
import sys

sys.path.insert(0, ".")
from jobwatch import gate  # noqa: E402

SRC = "proposals/20261213T205808Z-v1.json"
DST = "proposals/SEEDED_changed_20261213T205808Z-v1.json"
LOOKUPS = "proposals/20261213T205808Z-v1/lookups-20261213T205832Z.json"
KEY, FIELD, NEW = "greenhouse:stripe:8243617", "title", "SEEDED Senior Machine Learning Engineer, Radar"


def main():
    p = json.load(open(SRC, encoding="utf-8"))
    items = [dict(it) for it in p["items"]]
    old_value = next(it[FIELD] for it in items if it["key"] == KEY)
    for it in items:
        if it["key"] == KEY:
            it[FIELD] = NEW
    q = gate.build_proposal(items, p["scope"], p["created_at"], p["expires_at"], proposal_id=p["proposal_id"],
                            budget=p["attention_budget"])
    # SEEDED is marked by the file name only, so the one changed field is the only difference.
    with open(DST, "w", encoding="utf-8") as f:
        f.write(json.dumps(q, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    print(f"SEEDED change: {KEY} {FIELD}: {old_value!r} -> {NEW!r}")
    print(f"real proposal fingerprint:   {p['fingerprint']}")
    print(f"SEEDED proposal fingerprint: {q['fingerprint']}")
    print(f"fingerprints differ: {p['fingerprint'] != q['fingerprint']}")
    cmd = [sys.executable, "-B", "-m", "jobwatch", "gate", "--proposal", DST, "--lookups", LOOKUPS, "--out", "old-approval"]
    print("$ python " + " ".join(cmd[1:]))
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(r.stdout + r.stderr, end="")
    print(f"exit={r.returncode}")
    return 0 if r.returncode == 8 else 1


if __name__ == "__main__":
    sys.exit(main())
