"""Build the proposal from JS4's recorded run.

The proposal is data. It is read out of JS4's committed decisions, not recomputed,
because recomputing it here would make JS5 a second implementation of JS3's filter and
the two would drift. What JS5 adds is the gate, not another filter.

Every item carries exactly the fields `approval.fingerprint` accounts for -- those in
FIELD_LIST and those in NOT_FINGERPRINTED. A field in neither makes `canonical()`
refuse, which is the recovery in failure/PREDICTION.md section 6 working as intended.

Run:  python3 -m proposal.build
Writes: proposal/proposal.json
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from approval import fingerprint as fp  # noqa: E402

JS4 = ROOT.parent / "js4-plan-evidence-memory" / "evidence"

#: APPROVAL.md section 1.3. Exactly the two boards JS4's watchers read.
BOARDS_IN_SCOPE = ("ashby:ramp", "lever:spotify")


def main() -> int:
    decisions = json.loads((JS4 / "decisions.json").read_text())["decisions"]
    corpus = json.loads((JS4 / "corpus.json").read_text())
    observed_at = corpus["observed_at"]

    items = []
    for d in decisions:
        if d["bucket"] != "shortlisted":
            continue
        if d["board"] not in BOARDS_IN_SCOPE:
            # Not expected to fire: JS4 shortlisted nothing off these two boards.
            # Kept so that scope is enforced rather than assumed.
            continue
        score = d.get("score") or {}
        items.append({
            "identity": d["identity"],
            "board": d["board"],
            "posting_id": d["identity"].split(":", 1)[1],
            "title": d["title"],
            "location": d["location"],
            "job_family": d["job_family"],
            "url": d["url"],
            "score_total": score.get("total"),
            "filter_version": d["filter_version"],
            "scoring_scheme": "S-v5",
            "corpus_observed_at": observed_at,
        })

    items.sort(key=lambda i: i["identity"])

    gaps = fp.coverage_gaps(items)
    if gaps:
        sys.exit(f"proposal items carry unaccounted fields: {gaps}")

    proposal = {
        "proposed_by": "the agent built in JS1-JS4",
        "proposes": "that a person read these postings. Nothing else.",
        "scope_boards": list(BOARDS_IN_SCOPE),
        "corpus_observed_at": observed_at,
        "source": "js4-plan-evidence-memory/evidence/decisions.json",
        "fingerprint_version": fp.FINGERPRINT_VERSION,
        "items": items,
    }

    text = json.dumps(proposal, indent=2, ensure_ascii=True) + "\n"
    out = ROOT / "proposal" / "proposal.json"
    out.write_text(text)

    digest = fp.fingerprint(items)
    byte_digest = fp.bytes_digest(out)
    print(f"wrote {out.relative_to(ROOT)}  {len(items)} items")
    print(f"  fingerprint ({fp.FINGERPRINT_VERSION}, field list) : {digest}")
    print(f"  byte digest                                : {byte_digest}")
    print(f"  short                                      : {fp.short(digest)}")
    print()
    print("  not fingerprinted at this version: "
          + ", ".join(sorted(fp.NOT_FINGERPRINTED)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
