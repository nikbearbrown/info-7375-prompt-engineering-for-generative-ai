"""Check JS3's dated sponsorship quotes against the posting text they were drawn from
(PLAN.md v0.2 section 7, row 6). No model call.

    .venv/bin/python checks/sponsorship_quotes.py \
        ../js3-filter-tool-score/evidence/claims/claims-v1.jsonl \
        ../js3-filter-tool-score/evidence/claims/raw

For every sponsorship claim in claims-v1.jsonl:
- empty quote -> "no quote" (JS3 labeled it insufficient); nothing to check;
- otherwise open the saved request for that posting's successful attempt
  (<raw>/<board with '/' -> '-'>-<posting_id>-attempt<N>-request.json), read the posting text
  that was sent, and check (1) the request is for the same posting_id (source attribution) and
  (2) the quote is an exact substring of that posting text.

claims-v1.jsonl has no claim-ID field; a claim is located here by its line number and its
index in that line's claims list. A found quote does NOT upgrade a claim to supported: it
does not show entailment or current employer policy. Imports nothing from agent/.
Exit 0 if every non-empty quote is found and attributed, 1 otherwise, 2 unreadable.
"""

import argparse
import json
import sys
from pathlib import Path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("claims", type=Path)
    ap.add_argument("raw_dir", type=Path)
    args = ap.parse_args(argv)
    rows, bad = [], 0
    try:
        lines = args.claims.read_text().splitlines()
        for n, line in enumerate(lines, 1):
            rec = json.loads(line)
            attempt = next((a["attempt"] for a in rec.get("attempts", []) if a.get("ok")), None)
            sent_at = next((a.get("sent_at") for a in rec.get("attempts", []) if a.get("ok")), None)
            for i, claim in enumerate(rec.get("claims") or []):
                if claim.get("kind") != "sponsorship":
                    continue
                where = f"line {n} claim {i}"
                if claim.get("quote", "") == "":
                    rows.append((where, rec["posting_id"], sent_at, claim.get("proposed_label"), "no quote", "-"))
                    continue
                req_path = args.raw_dir / f"{rec['board'].replace('/', '-')}-{rec['posting_id']}-attempt{attempt}-request.json"
                req = json.loads(req_path.read_bytes())
                content = req["request"]["messages"][0]["content"]
                payload = json.loads(content if isinstance(content, str) else content[0]["text"])
                attributed = str(payload.get("posting_id")) == str(rec["posting_id"])
                found = claim["quote"] in payload.get("posting_text", "")
                result = "found" if found and attributed else ("NOT FOUND" if attributed else "WRONG SOURCE")
                bad += result != "found"
                rows.append((where, rec["posting_id"], sent_at, claim.get("proposed_label"), result, req_path.name))
    except (OSError, ValueError, KeyError, StopIteration) as err:
        print(f"error: {err}", file=sys.stderr)
        return 2
    print(f"sponsorship claims: {len(rows)} in {len(lines)} posting records")
    print("locator          posting_id                             claim date (sent_at)        JS3 label      quote check  request file")
    for where, pid, at, label, result, src in rows:
        print(f"{where:<17}{pid:<39}{str(at):<28}{str(label):<15}{result:<13}{src}")
    with_quote = [r for r in rows if r[4] != "no quote"]
    print(f"non-empty quotes: {len(with_quote)}; found and attributed: {sum(r[4] == 'found' for r in with_quote)}; "
          f"empty quotes: {len(rows) - len(with_quote)}")
    print("note: a found quote is not entailment and not current employer policy; labels are not upgraded")
    if bad:
        print("RESULT: FAIL")
    elif not with_quote:
        print("RESULT: NOTHING TO CHECK - every sponsorship claim has an empty quote, so no quote was verified")
    else:
        print("RESULT: PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
