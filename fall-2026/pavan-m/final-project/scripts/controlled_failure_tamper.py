"""Controlled failure A: change the evidence card after it is shown, before the decision is recorded.

Runs the real human gate (citeline.review.main, unchanged) twice, on fresh copies of one incident
from the latest held-out run:

  control   nothing changes between showing and deciding  -> the decision must be RECORDED
  tampered  after the card is shown, run 1's cause is edited
            in the saved run                              -> the decision must be REJECTED

Scripted answers stand in for typing; everything else is the real code path. The copies live in
results/controlled-failure-tamper-<time>/, so the real held-out decisions are never touched.

  .venv/bin/python scripts/controlled_failure_tamper.py [incident]     (default: abl-04)
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from citeline import review                      # noqa: E402
from citeline.data import load_incidents         # noqa: E402
from citeline.gate import card_hash              # noqa: E402
from citeline.policy import safe_write           # noqa: E402

RESULTS = ROOT / "results"
REVIEWER = "scripted (controlled failure A)"


def latest_heldout() -> Path:
    runs = sorted(p for p in RESULTS.glob("heldout-claude-*") if p.is_dir())
    if not runs:
        sys.exit("no results/heldout-claude-* folder found")
    return runs[-1]


def fresh_copy(src: Path, dst: Path, iid: str) -> None:
    """A run folder holding only this incident, flagged, with no decisions yet."""
    s = json.loads((src / "summary.json").read_text())
    if not s["review"].get(iid):
        sys.exit(f"{iid} was not flagged for review in {src.name}; pick a flagged incident")
    s["review"] = {iid: s["review"][iid]}
    s["incidents"] = {iid: s["incidents"][iid]}
    dst.mkdir(parents=True, exist_ok=False)
    safe_write(dst / "summary.json", json.dumps(s, indent=2), RESULTS)


def tamper(run_dir: Path, iid: str) -> None:
    p = run_dir / "summary.json"
    s = json.loads(p.read_text())
    run1 = next(r for r in s["incidents"][iid] if r.get("answer"))
    old = run1["answer"]["cause"]
    new = "resource_exhaustion" if old != "resource_exhaustion" else "db_slow"
    run1["answer"]["cause"] = new
    safe_write(p, json.dumps(s, indent=2), RESULTS)
    print(f"\n[tamper] saved run edited AFTER the card was shown: run 1 cause {old} -> {new}")


def scripted_ask(note: str, before_reason=None):
    def ask(prompt: str) -> str:
        if prompt.startswith("decision"):
            answer = "refuse"
        elif prompt.startswith("your name"):
            answer = REVIEWER
        else:
            if before_reason:
                before_reason()
            answer = note
        print(prompt + answer)
        return answer
    return ask


def decisions_in(run_dir: Path) -> int:
    p = run_dir / "decisions.jsonl"
    return len(p.read_text().splitlines()) if p.exists() else 0


def main() -> int:
    iid = sys.argv[1] if len(sys.argv) > 1 else "abl-04"
    src = latest_heldout()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    base = RESULTS / f"controlled-failure-tamper-{stamp}"
    control, tampered = base / "control", base / "tampered"
    fresh_copy(src, control, iid)
    fresh_copy(src, tampered, iid)
    print(f"source run: {src.name}   incident: {iid}   copies: {base.relative_to(ROOT)}")

    print("\n" + "#" * 72 + "\n# CONTROL: nothing changes between showing and deciding\n" + "#" * 72)
    review.main([str(control)], ask=scripted_ask("control case, card unchanged"))

    print("\n" + "#" * 72 + "\n# TAMPERED: the saved run is edited after the card is shown\n" + "#" * 72)
    review.main([str(tampered)], ask=scripted_ask("tampered case", before_reason=lambda: tamper(tampered, iid)))

    log_lines = next(iter(load_incidents(ROOT / "incidents", ids=[iid])))["log_text"].splitlines()
    shown_hash = card_hash(review.card_for(control, iid, log_lines))
    now_hash = card_hash(review.card_for(tampered, iid, log_lines))
    c, t = decisions_in(control), decisions_in(tampered)
    ok = c == 1 and t == 0 and shown_hash != now_hash

    print("\n" + "=" * 72 + "\nRESULT")
    print(f"  card hash as shown:        {shown_hash}")
    print(f"  card hash after tampering: {now_hash}")
    print(f"  control decisions recorded:  {c} (expected 1)")
    print(f"  tampered decisions recorded: {t} (expected 0)")
    print("  CONTROLLED FAILURE A: " + ("PASS, the gate rejected the decision on a changed card"
                                         if ok else "FAIL, investigate before going further"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
