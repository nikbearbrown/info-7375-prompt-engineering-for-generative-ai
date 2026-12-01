"""Step 2 real run: the Tool Evidence Matrix checks on REAL postings and REAL
model claims. No network, no API calls.

Inputs (all real, all already on disk):
  A. JS4 run 1, logs/run_20261130T091131Z.json (+ evidence/), a live JS2
     collection made 2026-11-30T09:11:31Z.
  B. JS3's committed run 20261121T132140Z and the REAL Claude claims in JS3's
     shortlist outputs (~/Desktop/js3-filter-tool-score/logs/shortlist/
     shortlist_*.json, model claude-opus-5-5, prompt shortlist-v1). Read only.

What runs:
  check 3 (location)  - every run-1 posting: the ATS location field vs body text
                      - JS3's real Claude location/remote claims, re-checked
                        against JS3's evidence AND against today's run-1 text
  check 4 (work auth) - every run-1 posting: narrow patterns vs a naive
                        bare-"sponsor" search (false-positive measurement)
                      - JS3's real Claude "does not mention sponsorship" claims
  check 5 (pay)       - JS3's real Claude pay claims
                      - every run-1 posting with a stated range: a summary
                        COPIED from the posting (must be supported)
                      - ONE PLANTED ERROR, CONSTRUCTED: a summary of a real
                        posting with one number changed (must be mismatch)

    python3 tools/evidence_matrix_run.py
Writes logs/evidence_matrix_<run stamp>.json.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from js4 import checks, deps, postings  # noqa: E402
from js4.permissions import WritePolicy  # noqa: E402

RUN1 = ROOT / "logs" / "run_20261130T091131Z.json"
JS3_RUN = deps.JS3_ROOT / "logs" / "run_20261121T132140Z.json"
JS3_SHORTLISTS = sorted((deps.JS3_ROOT / "logs" / "shortlist").glob("shortlist_*.json"))
LOC_RE = re.compile(r"remote|on-?site|hybrid|location|office|Boston", re.I)
PAY_RE = re.compile(r"salary|compensation|pay\b|\$|PLN|EUR|USD", re.I)
AUTH_RE = re.compile(r"sponsor|visa|authori[sz]", re.I)
NAIVE_SPONSOR = re.compile(r"\bsponsor", re.I)

# PLANTED ERROR (CONSTRUCTED). The posting and its stated range are real
# (run 1); the summary text is written by hand with the FIRST number changed
# from $59,000 to $99,000. It stands in for a summarizer that got a number
# wrong. It is not output from any model.
PLANTED = {"board": "gitlab", "id": 8532272002,
           "summary": "United States Salary Range $99,000 — $84,000 USD",
           "label": "CONSTRUCTED planted error: real posting, hand-written summary, first number changed $59,000 -> $99,000"}


def section(out, title):
    out.append("")
    out.append("=" * 72)
    out.append(title)
    out.append("=" * 72)


def main():
    out, record = [], {"inputs": {}, "check3": {}, "check4": {}, "check5": {}}
    rep1, ps1, _, h1 = postings.load_run(RUN1, ROOT)
    rep3, ps3, _, h3 = postings.load_run(JS3_RUN, deps.JS3_ROOT)
    by1 = {(p["board"], p["id"]): p for p in ps1}
    by3 = {(p["board"], p["id"]): p for p in ps3}
    record["inputs"] = {"run1": str(RUN1.relative_to(ROOT)), "run1_evidence_sha256": h1,
                        "js3_run": str(JS3_RUN), "js3_evidence_sha256": h3,
                        "js3_shortlists": [str(p) for p in JS3_SHORTLISTS]}
    out.append(f"Tool Evidence Matrix - real run over {RUN1.name} ({len(ps1)} postings) and JS3 run "
               f"20261121T132140Z ({len(ps3)} postings) + {len(JS3_SHORTLISTS)} JS3 shortlist file(s)")

    # Real Claude claims from JS3 (deduplicate identical claim text per posting across runs).
    claims, seen = [], set()
    for f in JS3_SHORTLISTS:
        d = json.loads(f.read_text())
        for r in d["results"]:
            for c in r.get("claims") or []:
                k = (r["board"], r["id"], c["claim"], c["quote"])
                if k not in seen:
                    seen.add(k)
                    claims.append({"source_file": f.name, "board": r["board"], "id": r["id"], **c})

    # ---------------- check 3 ----------------
    section(out, "CHECK 3 (location/remote) - ATS location field vs the posting's own text, all run-1 postings")
    rows = [checks.check_location(p, p["meta"]["location"] or "") for p in ps1]
    cnt = Counter((p["board"], r["result"]) for p, r in zip(ps1, rows))
    for b in ("gitlab", "stripe", "palantir"):
        out.append(f"  {b:<9} supported {cnt[(b, 'supported')]:>4}   insufficient {cnt[(b, 'insufficient')]:>4}")
    ex = [(p, r) for p, r in zip(ps1, rows) if r["result"] == "insufficient"][:3] + \
         [(p, r) for p, r in zip(ps1, rows) if r["result"] == "supported"][:2]
    for p, r in ex:
        out.append(f"    e.g. [{r['result']}] {p['board']} {p['id']} location field {p['meta']['location']!r}"
                   f"{' found in ' + r['field'] if r['field'] else ' not in title/content/lever_extra'}")
    record["check3"]["ats_field_vs_text"] = {"counts": {f"{b}:{k}": v for (b, k), v in cnt.items()}, "rows": rows}

    section(out, "CHECK 3 - JS3's REAL Claude location/remote claims, re-checked against the source text")
    loc_claims = [c for c in claims if LOC_RE.search(c["claim"])]
    rec = []
    for c in loc_claims:
        key = (c["board"], c["id"])
        then = checks.check_location(by3[key], c["quote"] or "") if key in by3 else None
        now_p = by1.get(key)
        now = checks.check_location(now_p, c["quote"] or "") if now_p else None
        rec.append({"claim": c, "js3_evidence": then, "run1": now, "still_in_run1": now_p is not None})
        out.append(f"  {c['board']} {c['id']}  JS3 label [{c['label']}]  claim: {c['claim'][:90]}")
        out.append(f"      quote: {c['quote']!r:.100}")
        out.append(f"      vs JS3 evidence (2026-11-21): {then['result'] if then else 'posting not in JS3 run'}"
                   f"   vs run 1 (2026-11-30): "
                   f"{now['result'] if now else 'POSTING NOT IN RUN 1 (gone from the board)'}")
    record["check3"]["js3_claims"] = rec

    # ---------------- check 4 ----------------
    section(out, "CHECK 4 (work authorization) - narrow patterns vs naive bare 'sponsor', all run-1 postings")
    loc = [checks.locate_work_authorization(p) for p in ps1]
    naive = [p for p in ps1 if any(NAIVE_SPONSOR.search(t) for _, t in checks.segments(p))]
    narrow_ids = {(r["board"], r["id"]) for r in loc if r["result"] == "mentioned"}
    naive_only = [p for p in naive if (p["board"], p["id"]) not in narrow_ids]
    for b in ("gitlab", "stripe", "palantir"):
        nb = sum(1 for r in loc if r["board"] == b and r["result"] == "mentioned")
        out.append(f"  {b:<9} narrow patterns: {nb:>3} mention work authorization   "
                   f"naive 'sponsor': {sum(1 for p in naive if p['board'] == b):>3}")
    out.append(f"  naive-only matches (bare 'sponsor' hit, no narrow hit): {len(naive_only)}. First 3 contexts:")
    for p in naive_only[:3]:
        for _, t in checks.segments(p):
            m = NAIVE_SPONSOR.search(t)
            if m:
                out.append(f"    {p['board']} {p['id']}: ...{t[max(0, m.start() - 50):m.end() + 40]}...")
                break
    shown = [r for r in loc if r["result"] == "mentioned"][:4]
    out.append("  located sentences (first 4 postings; interpretation BLOCKED-ON-KEY, js4/authz_judge.py):")
    for r in shown:
        out.append(f"    {r['board']} {r['id']} [{r['hits'][0]['field']}] {r['hits'][0]['sentence'][:150]!r}")
    record["check4"]["locate"] = {"rows": [r for r in loc if r["result"] == "mentioned"],
                                  "mentioned": len(narrow_ids), "naive_sponsor": len(naive),
                                  "naive_only_ids": [[p["board"], p["id"]] for p in naive_only]}

    section(out, "CHECK 4 - JS3's REAL Claude claims about sponsorship, checked against the posting text")
    rec = []
    for c in [c for c in claims if AUTH_RE.search(c["claim"])]:
        key = (c["board"], c["id"])
        absence = re.search(r"does not (?:mention|state|address)|not mentioned|no mention", c["claim"], re.I)
        r = checks.check_absence_claim(by3[key], c["claim"]) if absence else checks.locate_work_authorization(by3[key])
        rec.append({"claim": c, "row": r})
        out.append(f"  {c['board']} {c['id']}  JS3 label [{c['label']}]  claim: {c['claim'][:95]}")
        out.append(f"      check ({r['check']}): {r['result']}"
                   + (f"  located: {r['hits'][0]['sentence'][:120]!r}" if r["hits"] else ""))
    record["check4"]["js3_claims"] = rec

    # ---------------- check 5 ----------------
    section(out, "CHECK 5 (pay) - JS3's REAL Claude pay claims")
    rec = []
    for c in [c for c in claims if PAY_RE.search(c["claim"] + " " + str(c["quote"]))]:
        key = (c["board"], c["id"])
        r = checks.check_pay(by3[key], c["claim"] + " " + (c["quote"] or ""))
        if r["result"] == "no_pay_claim":
            continue
        rec.append({"claim": c, "row": r})
        out.append(f"  {c['board']} {c['id']}  claim: {c['claim'][:90]}")
        out.append(f"      quote: {c['quote']!r:.90}")
        out.append(f"      -> {r['result']}  claim values {r['claim_values']}  unmatched {r['unmatched_claim_values']}")
    record["check5"]["js3_claims"] = rec

    section(out, "CHECK 5 - run-1 postings with a stated range: summary copied from the posting's own range")
    range_re = re.compile(r"\$\d{1,3}(?:,\d{3})+\s*(?:—|–|-|to)\s*\$\d{1,3}(?:,\d{3})+")
    copied = []
    for p in ps1:
        for _, t in checks.segments(p):
            m = range_re.search(t)
            if m:
                copied.append(checks.check_pay(p, m.group(0)))
                break
    out.append(f"  {len(copied)} postings; results: {dict(Counter(r['result'] for r in copied))}")
    record["check5"]["copied_ranges"] = copied

    section(out, "CHECK 5 - PLANTED ERROR (CONSTRUCTED summary of a REAL posting)")
    p = by1[(PLANTED["board"], PLANTED["id"])]
    r = checks.check_pay(p, PLANTED["summary"])
    t = next(t for f, t in checks.segments(p) if "Salary Range" in t)
    i = t.index("Salary Range")
    out.append(f"  {PLANTED['label']}")
    out.append(f"  posting {p['board']} {p['id']} {p['title']!r}")
    out.append(f"  posting text (run 1 evidence): ...{t[i - 15:i + 50]}...")
    out.append(f"  summary (CONSTRUCTED):         {PLANTED['summary']}")
    out.append(f"  -> result: {r['result'].upper()}   claim values {r['claim_values']}   posting values "
               f"{r['posting_values']}   unmatched {r['unmatched_claim_values']}")
    correct = checks.check_pay(p, "United States Salary Range $59,000 — $84,000 USD")
    out.append(f"  control, same posting, correct summary: {correct['result']}")
    record["check5"]["planted"] = {"label": PLANTED["label"], "row": r, "control": correct}

    stamp = RUN1.stem.removeprefix("run_")
    path = ROOT / "logs" / f"evidence_matrix_{stamp}.json"
    WritePolicy(ROOT).write_bytes(path, (json.dumps(record, indent=1, ensure_ascii=False, default=str) + "\n").encode())
    out.append("")
    out.append(f"wrote {path.relative_to(ROOT)}")
    print("\n".join(out))


if __name__ == "__main__":
    main()
