"""The approver's command: save the decision the approver types and run the gate once.

  python3 -B -m jobwatch.decide --proposal proposals/P-ID.json --decision-id D-ID \
      --verdict approve|refuse|defer --fingerprint SHA256 --note "your own words" \
      [--acknowledge "BOARD KEY" ...]
  python3 -B -m jobwatch.decide --proposal proposals/P-ID.json --check
  (add --root FOLDER to run the gate in another folder, such as failure/planted)

The approver types the fingerprint they read on the proposal's review page; the gate refuses a
decision whose fingerprint is not the proposal's as it is now. The decision is saved once to
proposals/decisions/<decision id>.json and never replaced. --check runs the gate with no decision.
Offline: it reads the proposal and writes only under proposals/ and approved/."""

import argparse
import datetime as dt
import json
from pathlib import Path

from jobwatch import gate

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def main(argv=None, *, root=None, now=None):
    parser = argparse.ArgumentParser(prog="python3 -B -m jobwatch.decide",
                                     description="JS5: save the approver's decision and run the gate once.")
    parser.add_argument("--proposal", required=True)
    parser.add_argument("--check", action="store_true", help="run the gate with no decision")
    parser.add_argument("--decision-id")
    parser.add_argument("--verdict", choices=gate.VERDICTS)
    parser.add_argument("--fingerprint")
    parser.add_argument("--acknowledge", action="append", default=[], metavar="'BOARD KEY'")
    parser.add_argument("--note", default="")
    parser.add_argument("--approver", default=gate.APPROVER)
    parser.add_argument("--root", help="run the gate in this folder instead of the project's, for example "
                                       "failure/planted")
    args = parser.parse_args(argv)
    root = Path(args.root) if args.root else Path(root) if root is not None else PROJECT_ROOT
    now = now or dt.datetime.now(dt.timezone.utc).strftime(gate.TIME_FORMAT)
    proposal = json.loads((root / args.proposal).read_text(encoding="utf-8"))
    decision, saved = None, None
    if not args.check:
        if not (args.decision_id and args.verdict and args.fingerprint):
            parser.error("a decision needs --decision-id, --verdict and --fingerprint (or use --check)")
        decision = {"decision_id": args.decision_id, "approver": args.approver, "verdict": args.verdict,
                    "proposal_id": proposal["id"], "fingerprint": args.fingerprint, "scope": proposal["scope"],
                    "expires_at": proposal["expires_at"], "decided_at": now, "acknowledged": args.acknowledge,
                    "note": args.note}
        saved = f"proposals/decisions/{args.decision_id}.json"
        (root / saved).parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(root / saved, "x", encoding="utf-8") as fh:
                fh.write(json.dumps(decision, indent=1, ensure_ascii=False) + "\n")
        except FileExistsError:
            print(f"refused: {saved} exists; a decision ID is single-use")
            return 1
    result = gate.decide(proposal, decision, root=root, now=now)
    print(f"gate {proposal['id']}: {result['outcome']}")
    for reason in result["reasons"]:
        print(f"  - {reason}")
    if saved:
        print(f"  decision saved: {saved}")
    if result["published"]:
        print(f"  published: {result['published']}")
    print("  receipt: proposals/decisions.jsonl")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
