"""Build the proposal from JS4's recorded run.

The proposal is data. It is read out of JS4's committed decisions, not recomputed,
because recomputing it here would make JS5 a second implementation of JS3's filter and
the two would drift. What JS5 adds is the gate, not another filter.

Every item carries exactly the fields `approval.fingerprint` accounts for -- those in
FIELD_LIST and those in NOT_FINGERPRINTED. A field in neither makes `canonical()`
refuse, which is the recovery in failure/PREDICTION.md section 6 working as intended.

Run:  python3 -m proposal.build
      python3 -m proposal.build --narrow-to-locations-ok
Writes: proposal/proposal.json

`--narrow-to-locations-ok` builds the narrowed proposal: the same shortlist with the
location gate actually applied, which is the check the pipeline never performed. It is
a separate proposal with its own fingerprint, so approving it is a new decision and not
an edit to one already approved -- APPROVAL.md section 4.1 says a refused proposal can
only be replaced by a new one, never revised into acceptance.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from approval import fingerprint as fp  # noqa: E402

JS4 = ROOT.parent / "js4-plan-evidence-memory" / "evidence"

#: APPROVAL.md section 1.3. Exactly the two boards JS4's watchers read.
BOARDS_IN_SCOPE = ("ashby:ramp", "lever:spotify")


PERSONA = json.loads(
    (ROOT.parent / "js3-filter-tool-score" / "data" / "resume.persona.json").read_text()
)


def _location_passes_g4(location: str) -> bool:
    """What `G4_location` would answer, asked directly rather than reached by accident.

    Deliberately a re-statement of JS3's rule and not a call into it: JS3's version is
    unreachable for these postings, so calling it would return the same empty answer
    the pipeline already returned. The two must be kept in step by hand, and
    tests/test_findings.py is what notices if they drift.
    """
    loc = (location or "").casefold()
    if "remote" in loc and not PERSONA["remote_ok"]:
        return False
    return any(phrase in loc for phrase in PERSONA["locations_ok"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="build the proposal")
    parser.add_argument("--narrow-to-locations-ok", action="store_true",
                        help="keep only postings whose location passes the gate the "
                             "pipeline never reached")
    args = parser.parse_args(argv)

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

    dropped = []
    if args.narrow_to_locations_ok:
        kept = []
        for item in items:
            if _location_passes_g4(item["location"]):
                kept.append(item)
            else:
                dropped.append(item)
        items = kept

    proposal = {
        "proposed_by": "the agent built in JS1-JS4",
        "proposes": "that a person read these postings. Nothing else.",
        "scope_boards": list(BOARDS_IN_SCOPE),
        "corpus_observed_at": observed_at,
        "source": "js4-plan-evidence-memory/evidence/decisions.json",
        "fingerprint_version": fp.FINGERPRINT_VERSION,
        "narrowed": bool(args.narrow_to_locations_ok),
        "items": items,
    }
    if args.narrow_to_locations_ok:
        proposal["narrowing"] = {
            "rule": "the location must contain a phrase from the persona's "
                    "locations_ok; remote is a filter, not a bypass",
            "why": "the pipeline never evaluated G4_location for any of these "
                   "postings, because the inherited rule stops at the first failing "
                   "gate and JS3's amendment A1 overrides the verdict when that gate "
                   "is G3_job_family",
            "dropped": [
                {"identity": d["identity"], "title": d["title"],
                 "location": d["location"]}
                for d in dropped
            ],
        }

    gaps = fp.coverage_gaps(items, proposal)
    if gaps:
        sys.exit(
            f"the proposal carries fields in none of the declared lists: {gaps}.\n"
            "Amendment A1 exists because this check used to look only at items, so a "
            "new top-level field escaped the fingerprint silently. Add each field to "
            "fingerprint.py's FIELD_LIST / NOT_FINGERPRINTED (items) or "
            "TOP_LEVEL_IN_MEANING / TOP_LEVEL_NOT_IN_MEANING (top level), with a "
            "reason, and raise FINGERPRINT_VERSION if the meaning changed."
        )

    text = json.dumps(proposal, indent=2, ensure_ascii=True) + "\n"
    out = ROOT / "proposal" / "proposal.json"
    out.write_text(text)

    digest = fp.fingerprint(items, proposal)
    byte_digest = fp.bytes_digest(out)
    print(f"wrote {out.relative_to(ROOT)}  {len(items)} items")
    print(f"  fingerprint ({fp.FINGERPRINT_VERSION}, field list) : {digest}")
    print(f"  byte digest                                : {byte_digest}")
    print(f"  short                                      : {fp.short(digest)}")
    print()
    print("  not fingerprinted at this version: "
          + ", ".join(sorted(fp.NOT_FINGERPRINTED)))
    if dropped:
        print()
        print(f"  narrowed: {len(dropped)} dropped because the location gate the "
              f"pipeline never reached would have refused them:")
        for d in dropped:
            print(f"    - {d['title']}  ({d['location']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
