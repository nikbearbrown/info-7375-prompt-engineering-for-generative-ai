"""The proposal for the final gate: JS5's proposal (js5/propose.py) with flag v4, and the gate's name in its scope.

The shortlist still comes from JS4's code unchanged (JS3's filter v1.1). Only the flag and two scope fields differ
from JS5; the fingerprint, the batch of 10, the queue and the 24-hour expiry are JS5's (APPROVAL.md sections 1, 3, 6).

    python3 -m final.propose RUN_ID
"""

import argparse
import sys
from pathlib import Path

from agent.resume import check_resume
from final import flags
from final.gate import GATE
from js4.claims import make_shortlist
from js4.days import load_day2
from js5.common import ALLOWED_BOARDS, BUDGET, EXPIRY, FILTER, PERSONA, ROOT, iso, now_utc, sha256, write_json
from js5.propose import fingerprint, raw_job_sha256, review_sheet


def item_of(rank, entry, posting):
    return {"rank": rank, "job": entry["job"], "board": entry["board"], "id": entry["id"], "title": entry["title"],
            "location": entry["location"], "url": posting.get("absolute_url"), "ids": entry["ids"],
            "score": entry["score"], "failed": entry["failed"], "skills": entry["skills"],
            "text_sha256": entry["text_sha256"], "raw_job_sha256": raw_job_sha256(posting["raw"]),
            "escalate": flags.escalation(posting["text"])}


def make_proposal(run_id, root=ROOT, created=None, budget=BUDGET):
    """(proposal, queue, numbers, shortlist keys). Nothing is written here."""
    root = Path(root)
    usable, statuses, record = load_day2(run_id, root=root)
    boards = sorted(usable)
    if any(b not in ALLOWED_BOARDS for b in boards):
        raise ValueError("a board outside the allow-list: %s" % boards)
    persona_text = (root / PERSONA).read_text(encoding="utf-8")
    resume = check_resume(persona_text)
    shortlist, postings, kept = make_shortlist(usable, resume)
    items = [item_of(i + 1, entry, postings[entry["job"]]) for i, entry in enumerate(shortlist)]
    created = created or now_utc()
    evaluated = sum(len(view["postings"]) for view in usable.values())
    proposal = {
        "scope": {"run_id": run_id, "run_started_at": record["started_at"], "source": record["source"],
                  "boards": boards, "board_body_sha256": {b: usable[b]["body_sha256"] for b in boards},
                  "persona_sha256": sha256(persona_text.encode("utf-8")), "filter": FILTER,
                  "flag": flags.VERSION, "gate": GATE,
                  "batch": "ranks 1-%d of %d shortlisted (APPROVAL.md section 6)" % (min(budget, len(items)),
                                                                                    len(items))},
        "items": items[:budget],
        "created_at": iso(created),
        "expires_at": iso(created + EXPIRY),
    }
    proposal["fingerprint"] = fingerprint(proposal)
    queue = {"about": "Shortlisted after rank %d: waiting, not approved (APPROVAL.md section 6). "
                      "Not part of the proposal or its fingerprint." % budget,
             "run_id": run_id, "status": "waiting, not approved", "items": items[budget:]}
    numbers = {"run_id": run_id, "boards": {b: len(usable[b]["postings"]) for b in boards},
               "board_status": statuses, "evaluated": evaluated, "kept_by_filter": kept,
               "shortlisted_after_grouping": len(items), "skipped": evaluated - kept,
               "skip_rate": round((evaluated - kept) / evaluated, 4) if evaluated else None,
               "in_batch": len(proposal["items"]), "in_queue": len(queue["items"]),
               "flagged_in_batch": sum(1 for i in proposal["items"] if i["escalate"]),
               "flagged_in_shortlist": sum(1 for i in items if i["escalate"]), "flag": flags.VERSION}
    return proposal, queue, numbers


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run_id")
    args = parser.parse_args(argv)
    out = ROOT / "runs" / args.run_id
    if (out / "proposal.json").exists():
        print("refused: %s exists. A proposal is never rewritten; a changed one needs a new run." % (
            out / "proposal.json"), file=sys.stderr)
        return 2
    proposal, queue, numbers = make_proposal(args.run_id)
    write_json(out / "proposal.json", proposal)
    write_json(out / "queue.json", queue)
    write_json(out / "numbers.json", numbers)
    sheet = review_sheet(proposal, numbers).replace(
        "- Created ", "- Flag %s; gate %s. Approve needs `final.gate decide` and then `final.gate apply`, both at "
                     "Varnika's own terminal.\n- Created " % (flags.VERSION, GATE), 1)
    (out / "review-sheet.md").write_text(sheet + "\n", encoding="utf-8")
    print("proposal %s: %d in the batch, %d in the queue, fingerprint %s, expires %s" % (
        out / "proposal.json", numbers["in_batch"], numbers["in_queue"], proposal["fingerprint"],
        proposal["expires_at"]))
    print("evaluated %d, kept %d, skip rate %.1f%%; flagged in batch %d" % (
        numbers["evaluated"], numbers["kept_by_filter"], 100 * numbers["skip_rate"], numbers["flagged_in_batch"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
