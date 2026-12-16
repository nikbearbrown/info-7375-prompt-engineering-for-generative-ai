"""The human gate, interactive: show each flagged incident's evidence card and record a decision bound to it.

  python -m citeline.review results/<run-folder>

The card is re-rendered from the saved run at the moment of decision; if it no longer matches the hash of
the card you were shown, the decision is rejected (gate.decide)."""
import json
import sys
from pathlib import Path

from .data import load_incidents
from .gate import render_card, card_hash, decide, GateError, DECISIONS
from .policy import safe_write

ROOT = Path(__file__).resolve().parents[1]


def card_for(run_dir: Path, iid: str, log_lines: list) -> str:
    summary = json.loads((run_dir / "summary.json").read_text())
    return render_card(iid, summary["incidents"][iid], log_lines)


def main(argv=None, ask=input):
    run_dir = Path((argv or sys.argv[1:])[0]).resolve()
    summary = json.loads((run_dir / "summary.json").read_text())
    done_path = run_dir / "decisions.jsonl"
    done = {json.loads(l)["incident"] for l in done_path.read_text().splitlines()} if done_path.exists() else set()
    flagged = [i for i, reasons in summary["review"].items() if reasons and i not in done]
    logs = {i["id"]: i["log_text"].splitlines() for i in load_incidents(ROOT / "incidents", ids=flagged)} if flagged else {}
    print(f"{len(flagged)} incident(s) waiting for a decision")
    for iid in flagged:
        shown = card_for(run_dir, iid, logs[iid])
        h = card_hash(shown)
        print("\n" + "=" * 72 + "\n" + shown + f"card sha256: {h}\n")
        d = ""
        while d not in DECISIONS:
            d = ask(f"decision for {iid} ({'/'.join(DECISIONS)}): ").strip().lower()
        who = ask("your name: ").strip() or "unknown"
        note = ask("one-line reason: ").strip()
        try:
            rec = decide(iid, d, who, h, card_for(run_dir, iid, logs[iid]))
        except GateError as e:
            print(f"REJECTED: {e}")
            continue
        rec["note"] = note
        safe_write(done_path, json.dumps(rec) + "\n", ROOT / "results", append=True)
        print(f"recorded: {d} (bound to card {h[:12]}…)")


if __name__ == "__main__":
    main()
