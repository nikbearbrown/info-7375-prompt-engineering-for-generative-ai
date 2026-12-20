"""Claim-to-evidence graph. Every claim in REPORT.md is listed here with the record that supports it and a
function that RECOMPUTES the claimed value from that record. Writes CLAIMS.md.

python -m agent.claimcheck
A claim is SUPPORTED when the recomputed value equals the claimed one, MISMATCH when it differs, and
UNSUPPORTED when no record can settle it. Claims marked removed are kept, to show what was taken out and why.
"""
import json
import os
import re
import sys

from agent import gate as G

ROOT = G.ROOT
RUN = "day3-live-20261213"


def j(path):
    return json.load(open(os.path.join(ROOT, path), encoding="utf-8"))


def txt(path):
    return open(os.path.join(ROOT, path), encoding="utf-8").read()


PROP = f"runs/{RUN}/proposal.json"
EVAL = "runs/eval/eval-result.json"
FAILCHK = f"runs/{RUN}/gate-check-proposal-from-memory-2026-12-13T204949Z.json"
DECISION = "runs/approvals/day3-live-20261213-a5243cb60dc5-2026-12-13T210234Z.json"


def c_skip():
    p = j(PROP)
    return f"{p['skipped_count']} of {p['evaluated']} ({p['skipped_count'] / p['evaluated']:.1%})"


def c_eval():
    e = j(EVAL)
    return f"{e['skipped_or_escalated']} of {e['cases']}"


def c_fooled():
    e = j(EVAL)
    return ", ".join(sorted(r["case"] for r in e["results"] if r["outcome"].startswith("PROPOSED")))


def c_live():
    p = j(PROP)
    ok = sum(1 for i in p["items"] if i["liveness"]["kind"] == "lookup" and i["liveness"]["status"] == 200)
    lo = sum(1 for i in p["items"] if i["liveness"]["kind"] == "listing-only")
    return f"{ok} lookup 200, {lo} listing-only, of {len(p['items'])}"


def c_every_live():
    # the removed claim: "every shortlisted job is live". Records can show 200 for lookups only, and say nothing
    # about whether an application is still open.
    p = j(PROP)
    if any(i["liveness"]["kind"] != "lookup" for i in p["items"]):
        return None
    return "all 200"


def c_failure():
    c = j(FAILCHK)
    seeded = c["failing_items"].get("greenhouse/databricks/6866549002", {}).get("why", [])
    return f"{c['verdict']}; seeded item: {seeded[0] if seeded else 'not failing'}"


def c_decision():
    d = j(DECISION)
    return f"{d['decision']} by {d['by']} at {d['at']} for {d['fingerprint'][:12]}"


def c_changed():
    t = txt("runs/terminal/fingerprint-demo.txt")
    return "REFUSED (P1)" if '"verdict": "REFUSED"' in t and "P1: proposal changed" in t else "not shown"


def c_claude():
    t = txt("runs/terminal/fingerprint-demo.txt")
    return "refused" if "'claude' is not an approver" in t else "not shown"


def _today_ids():
    P = G.run_postings(RUN)
    P.pop("__scope__"), P.pop("__mode__")
    return set(P), P


def c_new():
    today, _ = _today_ids()
    v2 = j("runs/state/history/memory-v2.json")["data"]
    return f"{len(today)} listed, {len(today - set(v2))} not in memory v2"


def c_gone_summary():
    # what the day-3 summary claims ("gone 456")
    m = re.search(r"gone (\d+)\.", txt(f"runs/{RUN}/summary.md"))
    return m.group(1) if m else None


def c_gone_recomputed():
    today, _ = _today_ids()
    v2 = j("runs/state/history/memory-v2.json")["data"]
    return str(sum(1 for k, e in v2.items() if e["status"] == "listed" and k not in today))


def c_emails():
    _, P = _today_ids()
    em = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}")
    return str(sum(len(em.findall(p.get("text") or "")) for p in P.values()))


def c_tests():
    t = txt("runs/terminal/tests.txt")
    m = re.search(r"Ran (\d+) tests.*?\n\n(OK|FAILED[^\n]*)", t, re.S)
    return f"{m.group(1)} {m.group(2)}" if m else None


CLAIMS = [
    ("C1", "The agent skipped 1292 of 1426 postings it evaluated today (90.6%).", "1292 of 1426 (90.6%)", c_skip, [PROP]),
    ("C2", "Of the 17-case evaluation set, 15 were skipped or escalated.", "15 of 17", c_eval, [EVAL, "eval/eval-set.jsonl"]),
    ("C3", "Two fixtures fooled the agent: fx-no-visa-wording and fx-stuffed.", "fx-no-visa-wording, fx-stuffed", c_fooled, [EVAL]),
    ("C4", "Of the 10 proposed items, 8 returned 200 at their own API endpoint and 2 (Ashby) were only in today's listing.",
     "8 lookup 200, 2 listing-only, of 10", c_live, [PROP]),
    ("C5", "The controlled failure was refused, and the seeded posting's own URL returned 404.",
     "REFUSED; seeded item: own URL returned 404: dead or unreachable", c_failure, [FAILCHK, "runs/terminal/controlled-failure.txt"]),
    ("C6", "Yudan refused proposal a5243cb60dc5 at 2026-12-13T21:02:34Z.",
     "refuse by yudan at 2026-12-13T21:02:34Z for a5243cb60dc5", c_decision, [DECISION]),
    ("C7", "Changing one title in the proposal made the gate refuse it (P1).", "REFUSED (P1)", c_changed, ["runs/terminal/fingerprint-demo.txt"]),
    ("C8", "Claude could not record a decision.", "refused", c_claude, ["runs/terminal/fingerprint-demo.txt", "tests/test_approval_gate.py"]),
    ("C9", "Today's run listed 1426 postings, 69 of them not in memory v2.", "1426 listed, 69 not in memory v2", c_new,
     [f"runs/{RUN}/worker-A.json", f"runs/{RUN}/worker-B.json", "runs/state/history/memory-v2.json"]),
    ("C10", "127 postings listed on 2026-12-05 are gone from today's listing.", "127", c_gone_recomputed,
     ["runs/state/history/memory-v2.json", f"runs/{RUN}/worker-A.json", f"runs/{RUN}/worker-B.json"]),
    ("C11", "A regex search found no e-mail address in today's 1426 parsed posting texts.", "0", c_emails, [f"runs/{RUN}/worker-A.json", f"runs/{RUN}/worker-B.json"]),
    ("C12", "The test suite passes.", None, c_tests, ["runs/terminal/tests.txt"]),
]
REMOVED = [
    ("X1", "Every shortlisted job is live.", "all 200", c_every_live, [PROP],
     "ORPHAN. No record supports it: 2 items are Ashby (no per-posting lookup), and a 200 says the page exists, not that "
     "applications are open (item 9 closed on 2026-12-11). Removed from REPORT.md; replaced by C4."),
    ("X2", "456 postings are gone since 2026-12-05 (the day-3 summary's 'gone' total).", "456", c_gone_summary,
     [f"runs/{RUN}/summary.md"],
     "The record exists, but it does not mean what the sentence says: JS4's S4 counts postings that were already gone on "
     "2026-12-05 again: 456 = 334 already gone + 127 newly gone - 5 that were gone on 2026-12-05 and are listed again today. Recomputed from raw files: 127 (C10). (My first correction said 122, from 456 - 334; this check showed it was wrong.) Removed; replaced by C10."),
]


def main():
    rows, bad = [], 0
    for cid, text, claimed, fn, recs, *note in CLAIMS + REMOVED:
        missing = [r for r in recs if not os.path.exists(os.path.join(ROOT, r))]
        try:
            got = None if missing else fn()
        except Exception as e:  # noqa: BLE001
            got, missing = None, missing + [f"error: {e}"]
        if claimed is None and got is not None and cid == "C12":
            claimed = got if got.endswith("OK") else "OK"
        status = "UNSUPPORTED" if got is None else ("SUPPORTED" if got == claimed else "MISMATCH")
        if cid.startswith("C") and status != "SUPPORTED":
            bad += 1
        rows.append((cid, text, claimed, got, status, recs, note[0] if note else ""))
    out = ["# CLAIMS — claim-to-evidence graph", "",
           "Generated by `python -m agent.claimcheck`. Each claim in `REPORT.md` is recomputed from its record; "
           "nothing here is typed by hand except the claimed value.", "", "```mermaid", "graph LR"]
    for cid, text, claimed, got, status, recs, note in rows:
        out.append(f'  {cid}["{cid}: {"REMOVED" if cid.startswith("X") else status}"]')  # review finding 18
        for r in recs:
            rid = "R_" + re.sub(r"[^A-Za-z0-9]", "_", r)
            out.append(f'  {cid} --> {rid}["{r}"]')
    out += ["```", "", "## Claims in the report", "", "| Claim | Text | Claimed | Recomputed | Status | Record |", "|---|---|---|---|---|---|"]
    for cid, text, claimed, got, status, recs, note in rows:
        if cid.startswith("C"):
            out.append(f"| {cid} | {text} | {claimed} | {got} | **{status}** | {', '.join(f'`{r}`' for r in recs)} |")
    out += ["", "## Claims removed", "", "| Claim | Text | Claimed | Recomputed | Status | Why removed |", "|---|---|---|---|---|---|"]
    for cid, text, claimed, got, status, recs, note in rows:
        if cid.startswith("X"):
            label = "no record supports it" if status == "UNSUPPORTED" else "the record says this, but the sentence misreads it"
            out.append(f"| {cid} | {text} | {claimed} | {got} | **REMOVED** ({label}) | {note} |")
    open(os.path.join(ROOT, "CLAIMS.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    for r in rows:
        print(f"{r[0]:4} {r[4]:12} claimed={r[2]!r} recomputed={r[3]!r}")
    print("claims in the report not SUPPORTED:", bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
