"""The only action allowed on an approved shortlist: copy it into the person's private shortlist file.

    python3 src/use.py --run-id live-20261203 [--proposal PATH] [--recheck-live]

Refuses unless gate.verify() says the approval counts (Smit P. approved this exact fingerprint,
not expired, every item reviewed, within the attention budget). Writes private/shortlist-<run>.md,
which is git-ignored and never leaves the machine. Never applies, emails or messages anyone.
Every attempt, allowed or refused, is appended to runs/<run>/use-log.jsonl.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gate  # noqa: E402

ROOT = gate.ROOT


def use(run_id, proposal_path=None, recheck_live=True):
    d = os.path.join(ROOT, "runs", run_id)
    proposal_path = proposal_path or os.path.join(d, "proposal.json")
    result = gate.verify(run_id, recheck_live=recheck_live, proposal_path=proposal_path)
    rec = {"at": gate.now().isoformat(timespec="seconds"), "proposal": os.path.relpath(proposal_path, ROOT),
           "allowed": result["counts"], "reasons": result["reasons"], "fingerprint_now": result.get("fingerprint_now"),
           # recorded, so a claim like "live when used" can be read back (review finding 1)
           "live_recheck": result.get("live_recheck", "not run")}
    if result["counts"]:
        with open(proposal_path, encoding="utf-8") as f:
            items = json.load(f)["items"]
        os.makedirs(os.path.join(ROOT, "private"), exist_ok=True)
        out = os.path.join(ROOT, "private", f"shortlist-{run_id}.md")
        with open(out, "w", encoding="utf-8") as f:
            f.write(f"# Approved shortlist ({run_id})\n\n")
            for i in items:
                f.write(f"- {i['title']} ({i['board']}) {i['url']}\n")
        rec["wrote"] = os.path.relpath(out, ROOT)
    with open(os.path.join(d, "use-log.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--proposal")
    ap.add_argument("--no-recheck-live", action="store_true", help="skip the use-time liveness re-check (not for real use)")
    a = ap.parse_args()
    if gate.paused():
        raise SystemExit("PAUSED: config/PAUSE exists")
    rec = use(a.run_id, a.proposal, not a.no_recheck_live)
    print(json.dumps(rec, indent=1))
    sys.exit(0 if rec["allowed"] else 4)


if __name__ == "__main__":
    main()
