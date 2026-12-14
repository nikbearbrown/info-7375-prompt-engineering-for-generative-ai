"""Make the proposal of APPROVAL.md section 1 from one live JS2 run: scope, the batch of 10, the queue, the fingerprint.

The shortlist comes from JS4's code unchanged (js4.days.load_day2, js4.claims.make_shortlist: JS3's filter v1.1).
JS5 adds only what the gate needs: each posting's raw-JSON hash, an escalation flag, times, and the fingerprint.

    python3 -m js5.propose RUN_ID
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

from agent.resume import check_resume
from js4.claims import make_shortlist
from js4.days import load_day2
from js5 import flags
from js5.common import (ALLOWED_BOARDS, BUDGET, EXPIRY, FILTER, PERSONA, ROOT, canonical, iso, now_utc, read_json,
                        sha256, write_json)

FINGERPRINTED = ("scope", "items", "created_at", "expires_at")


def fingerprint(proposal):
    """APPROVAL.md section 3: SHA-256 of the canonical JSON of scope, items, created_at and expires_at."""
    return sha256(canonical({key: proposal[key] for key in FINGERPRINTED}))


def raw_job_sha256(job):
    """The posting's own JSON object exactly as the board sent it, in canonical form."""
    return sha256(canonical(job))


def item_of(rank, entry, posting):
    return {"rank": rank, "job": entry["job"], "board": entry["board"], "id": entry["id"], "title": entry["title"],
            "location": entry["location"], "url": posting.get("absolute_url"), "ids": entry["ids"],
            "score": entry["score"], "failed": entry["failed"], "skills": entry["skills"],
            "text_sha256": entry["text_sha256"], "raw_job_sha256": raw_job_sha256(posting["raw"]),
            "escalate": flags.escalation(posting["text"])}


def make_proposal(run_id, root=ROOT, created=None, budget=BUDGET):
    """(proposal, queue, numbers). Nothing is written here."""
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
               "flagged_in_shortlist": sum(1 for i in items if i["escalate"])}
    return proposal, queue, numbers


def review_sheet(proposal, numbers):
    """A plain page I read before deciding. It shows everything the fingerprint covers, in order."""
    s = proposal["scope"]
    lines = ["# Review sheet: proposal for run %s" % s["run_id"], "",
             "Fingerprint `%s`" % proposal["fingerprint"], "",
             "- Scope: live run %s (started %s UTC), boards %s, filter %s, persona sha256 %s..." % (
                 s["run_id"], s["run_started_at"], ", ".join(s["boards"]), s["filter"], s["persona_sha256"][:12]),
             "- Created %s, **expires %s** (24 h)." % (proposal["created_at"], proposal["expires_at"]),
             "- Evaluated %d postings; the filter kept %d; skip rate **%.1f%%**." % (
                 numbers["evaluated"], numbers["kept_by_filter"], 100 * numbers["skip_rate"]),
             "- %d shortlisted after grouping: **%d in this review**, %d wait in the queue (not approved)." % (
                 numbers["shortlisted_after_grouping"], numbers["in_batch"], numbers["in_queue"]), ""]
    for item in proposal["items"]:
        lines.append("## %d. %s" % (item["rank"], item["title"]))
        lines.append("- Board `%s`, id `%s`; location: %s" % (item["board"], item["id"], item["location"]))
        lines.append("- Link: %s" % item["url"])
        lines.append("- Filter: score %d/5, skills matched: %s" % (item["score"], ", ".join(item["skills"]) or "none"))
        if len(item["ids"]) > 1:
            lines.append("- Same job, %d ids: %s" % (len(item["ids"]), ", ".join(item["ids"])))
        if item["escalate"]:
            lines.append("- **ESCALATE flag:** needs %s, because the text says: %s. Approve is refused for this item." % (
                item["escalate"]["needs"], "; ".join('"%s"' % w for w in item["escalate"]["because"])))
        lines.append("")
    return "\n".join(lines)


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
    (out / "review-sheet.md").write_text(review_sheet(proposal, numbers) + "\n", encoding="utf-8")
    print("proposal %s: %d in the batch, %d in the queue, fingerprint %s, expires %s" % (
        out / "proposal.json", numbers["in_batch"], numbers["in_queue"], proposal["fingerprint"],
        proposal["expires_at"]))
    print("evaluated %d, kept %d, skip rate %.1f%%" % (numbers["evaluated"], numbers["kept_by_filter"],
                                                         100 * numbers["skip_rate"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
