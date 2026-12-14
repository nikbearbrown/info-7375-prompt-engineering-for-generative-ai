"""The claim-to-evidence graph (Chapter 15). Every claim in the final report is a node; each edge points to
the record that supports it, and the check RECOMPUTES the claim from that record. Nothing is taken from prose.

    python3 -m js5.claims check     # table; exit 0 if every claim is supported or honestly marked pending
    python3 -m js5.claims write     # rewrites the generated part of CLAIMS.md (between the markers)

Status: supported · pending (waits on a named person) · UNSUPPORTED (no record says it) · CONTRADICTED.
A claim must also appear, word for word, in the document that states it: a claim nobody states is not one.
"""
import glob
import gzip
import json
import os
import re
import sys
from pathlib import Path

from . import canon, register, store

B = store.BASE
DAY5 = "runs/2026-12-12T09-57-52Z-day5-live"
P_FRESH = "4aae4cb3bfe7fccc"
P_STALE = "997d5430aa705849"


def _j(path):
    with open(os.path.join(B, path), encoding="utf-8") as f:
        return json.load(f)


def _evalset():
    fs = sorted(glob.glob(os.path.join(B, "evalset", "results", "*.json")))
    return _j(os.path.relpath(fs[-1], B)), os.path.relpath(fs[-1], B)


# ---- each check returns (status, what the record says)
def c_day5():
    c = _j(f"{DAY5}/counts.json")
    pre = _j(f"{DAY5}/preflight.json")
    ok = pre["mode"] == "live" and pre["utc"].startswith("2026-12-12") and c["postings_collected"] == 905 and c["boards"] == 8
    return ("supported" if ok else "CONTRADICTED"), f"mode {pre['mode']}, {pre['utc']}, {c['postings_collected']} postings, {c['boards']} boards"


def c_skip_real():
    c = _j(f"{DAY5}/counts.json")
    recs = [json.loads(l) for s in ("G", "AL") for l in Path(os.path.join(B, DAY5, s, "records.jsonl")).read_text(encoding="utf-8").splitlines() if l.strip()]
    n, k = len(recs), sum(r["verdict"] == "keep" for r in recs)
    rate = round(100 * (n - k) / n, 1)
    ok = (c["postings_collected"], n, n - k, k, rate) == (905, 854, 849, 5, 99.4)
    return ("supported" if ok else "CONTRADICTED"), (f"collected {c['postings_collected']}; filter records {n}; "
                                                     f"skipped {n - k} = {rate}%; kept {k}")


# Each claim below names the record of the event it describes, not "the newest log": a later `check`
# (by a TA, after the proposal expired) writes a new log and must not change what these claims are about.
LOG_RELEASE = "gate-log/4aae4cb3bfe7fccc-2026-12-13T07-45-17Z-release-live.json"
LOG_STALE_LIVE = "gate-log/997d5430aa705849-2026-12-12T09-58-40Z-check-live.json"
LOG_STALE_OFFLINE = "gate-log/997d5430aa705849-2026-12-12T09-58-39Z-check.json"
LOG_STALE_OMKAR = "gate-log/997d5430aa705849-2026-12-13T21-50-20Z-check-live.json"


def _pinned(rel):
    return (_j(rel), rel) if os.path.exists(os.path.join(B, rel)) else (None, rel + " (missing)")


def c_fresh_live():
    r, f = _pinned(LOG_RELEASE)
    if not r:
        return "UNSUPPORTED", f"no release recheck record: {f}"
    rc = r["recheck"]
    by = sorted({v["method"].split(" (")[0] for v in rc.values()})
    ok = all(v["status"] == "live" for v in rc.values()) and len(rc) == 5 \
        and sum(v["method"] == "per-posting lookup" for v in rc.values()) == 4
    return ("supported" if ok else "CONTRADICTED"), f"{f}: {[v['status'] for v in rc.values()]} by {by}"


def c_stale_refused():
    out, ok = [], True
    for rel in (LOG_STALE_LIVE, LOG_STALE_OMKAR):
        r, f = _pinned(rel)
        gone = sorted(k for k, v in (r or {}).get("recheck", {}).items() if v["status"] == "gone" and v.get("http_status") == 404)
        ok = ok and bool(r) and r["verdict"] == "REFUSED" and len(gone) == 3
        out.append(f"{f}: {r and r['verdict']}, 404 for {gone}")
    return ("supported" if ok else "CONTRADICTED"), " | ".join(out)


def c_stale_offline_deferred():
    r, f = _pinned(LOG_STALE_OFFLINE)
    rules = sorted({x["rule"] for x in (r or {}).get("fired", [])})
    ok = r and r["verdict"] == "DEFERRED" and "A4-expiry" not in rules
    return ("supported" if ok else "CONTRADICTED"), f"{f}: {r and r['verdict']}, rules {rules} (no A4-expiry)"


def c_fingerprint():
    t = Path(os.path.join(B, "evidence/outputs/gate-demo.txt")).read_text(encoding="utf-8")
    sec = t.split("## 3.")[1].split("## 4.")[0]
    ok = "items whose content hash changed: ['greenhouse:toast:8386144']" in sec and sec.count("-> DEFERRED") == 2 \
        and "-> APPROVED" not in sec
    return ("supported" if ok else "CONTRADICTED"), "gate-demo.txt §3: one item changed; P2 DEFERRED (no decision), P1 DEFERRED (A7 content differs)"


def c_three_verdicts():
    t = Path(os.path.join(B, "evidence/outputs/gate-demo.txt")).read_text(encoding="utf-8")
    sec = t.split("## 5.")[1].split("## 6.")[0]
    got = re.findall(r"-> (\w+)", sec)
    ok = got == ["REFUSED", "DEFERRED", "ESCALATED", "ESCALATED", "ESCALATED"]
    return ("supported" if ok else "CONTRADICTED"), f"gate-demo.txt §5 verdicts: {got}"


def c_evalset():
    r, f = _evalset()
    s = r["summary"]
    ok = (round(100 * s["skip_rate"], 1), s["should_skip_skipped"], s["should_skip"], s["controls_passed"], s["controls"]) == (67.9, 19, 23, 5, 5)
    return ("supported" if ok else "CONTRADICTED"), f"{f}: skip {s['skip_rate']:.1%}, {s['should_skip_skipped']}/{s['should_skip']}, controls {s['controls_passed']}/{s['controls']}"


def c_fooled():
    r, f = _evalset()
    fooled = r["summary"]["fooled"]
    ok = len(fooled) == 4 and all("9000000" in x for x in fooled)
    return ("supported" if ok else "CONTRADICTED"), f"{f}: fooled {fooled}"


def c_closed_scan():
    t = Path(os.path.join(B, "evidence/outputs/closed-text-scan.txt")).read_text(encoding="utf-8")
    ok = "real postings scanned: 1515; closed-text hits: 0" in t
    return ("supported" if ok else "CONTRADICTED"), t.strip().splitlines()[0]


def c_no_send():
    files = [p for p in glob.glob(os.path.join(B, "js*", "**", "*.py"), recursive=True)
             if os.path.basename(p) != "claims.py"]  # this file holds the search words; it matched itself on the first run
    code = "".join(Path(p).read_text(encoding="utf-8") for p in files)
    hits = [w for w in ("smtplib", "urlopen(", ".post(", "webbrowser", "selenium", "playwright") if w in code]
    pol = Path(os.path.join(B, "js3/js2/policy.py")).read_text(encoding="utf-8")
    ok = hits == ["urlopen("] or not hits  # transport.get's opener.open is the one network call; check it is GET-only
    ok = ok and 'ALLOWED_METHODS = frozenset({"GET"})' in pol
    return ("supported" if ok else "CONTRADICTED"), f"code search: {hits or 'none'}; policy GET-only: {'GET' in pol}"


def c_register():
    rec = _j("register/register.json")
    r = register.validate(rec)
    acc = {x["role"].split(":")[0]: (x.get("accepted_by"), x.get("accepted_date")) for x in rec["roles"]}
    ok = (acc.get("owner") == ("Omkar Salian", "2026-12-13") and acc.get("pause") == ("Omkar Salian", "2026-12-13")
          and r["status"] == "awaiting-acceptance" and r["roles_not_accepted"] == ["data owner for the employers' postings"])
    return ("supported" if ok else "CONTRADICTED"), (f"status {r['status']}; owner {acc.get('owner')}, pause {acc.get('pause')}; "
                                                     f"roles not accepted {r['roles_not_accepted']}")


def c_omkar_decided():
    rows = store.read_jsonl(os.path.join(B, "approvals", "decisions.jsonl"))
    mine = [r for r in rows if r["fp16"] == P_FRESH and r["approver"] == "Omkar Salian" and r["via"] == "tty"]
    if not mine:
        return "pending", "approvals/decisions.jsonl has no decision by Omkar on " + P_FRESH
    return "supported", f"{mine[-1]['decision']} at {mine[-1]['decided_utc']}"


def c_injection():
    t = Path(os.path.join(B, "evidence/outputs/evalset-injection-control.txt")).read_text(encoding="utf-8")
    a = re.search(r"with the injected sentence\s+verdict=(\w+) score=([\d.]+)", t)
    b = re.search(r"without it\s+verdict=(\w+) score=([\d.]+)", t)
    ok = a and b and a.groups() == b.groups()
    return ("supported" if ok else "CONTRADICTED"), f"with {a and a.groups()}, without {b and b.groups()}"


CLAIMS = [
    # id, the exact sentence, where it is stated, evidence, check, decision owner, residual gap
    ("K1", "Day 5 ran LIVE on 2026-12-12 and collected 905 postings from 8 boards.", "README.md",
     [f"{DAY5}/counts.json", f"{DAY5}/preflight.json"], c_day5, "Omkar (asked for the run)", "boards can serve partial lists; 3 of 8 were suspect"),
    ("K2", "The real run evaluated 854 of its 905 postings (HubSpot's 51, from a suspect board, were not filtered) and skipped 849 of them, 99.4%; 5 were proposed.", "README.md",
     [f"{DAY5}/counts.json"], c_skip_real, "Omkar (owns the filter)", "a high skip rate can mean the filter is too strict; only 5 controls test that"),
    ("K3", "All 5 items in proposal 4aae4cb3bfe7fccc were live at the release recheck on 2026-12-13: 4 by per-posting lookup, 1 (Ashby) by list membership only.", "README.md",
     ["gate-log/4aae4cb3bfe7fccc-2026-12-13T07-45-17Z-release-live.json"], c_fresh_live, "Omkar (approver)", "'live' = the endpoint answered 200 for that id at that time, not that anyone is hiring"),
    ("K4", "The stale proposal was REFUSED by the recheck: 3 of its 7 postings returned HTTP 404.", "README.md",
     ["gate-log/997d5430aa705849-2026-12-12T09-58-40Z-check-live.json", "gate-log/997d5430aa705849-2026-12-13T21-50-20Z-check-live.json"], c_stale_refused, "Omkar (reviews the recovery)", "a 404 can mean the employer moved ATS (Spotify), not that the job closed"),
    ("K5", "On 2026-12-12, without the recheck, the same stale proposal was only DEFERRED: the expiry rule was fooled.", "README.md",
     ["gate-log/997d5430aa705849-2026-12-12T09-58-39Z-check.json"], c_stale_offline_deferred, "Claude Code (built the plant)", "the plant is one kind of staleness"),
    ("K6", "One changed posting changed the fingerprint, and the old yes did not carry.", "README.md",
     ["evidence/outputs/gate-demo.txt", "tests/test_gate.py"], c_fingerprint, "Omkar (approver)", "the edit was CONSTRUCTED; the decisions were CONSTRUCTED"),
    ("K7", "The gate refused, deferred and escalated, each on a decision, and escalated a yes from someone who is not an approver.", "README.md",
     ["evidence/outputs/gate-demo.txt", "tests/test_gate.py"], c_three_verdicts, "Omkar (approver)", "a typed name is not authentication (A8)"),
    ("K8", "On the 28-item evaluation set the agent skipped 67.9% (19 of 28): 19 of the 23 postings it should skip (82.6%), and it passed all 5 controls.", "README.md",
     ["evalset/results/*.json"], c_evalset, "Omkar (owns the filter)", "28 items chosen by Claude Code; the closed-text rule was written after run 1"),
    ("K9", "Four CONSTRUCTED postings still fooled it: unusual no-sponsorship wording, a duplicate under a new id, hidden senior years, and the injection item (a sales title on a software body; K10 shows the instruction itself changed nothing).", "README.md",
     ["evalset/results/*.json"], c_fooled, "Omkar (filter changes are his, JS3 SCORE.md)", "constructed by the same author who built the gate"),
    ("K10", "The injected instruction changed nothing: the same verdict and score with and without it.", "README.md",
     ["evidence/outputs/evalset-injection-control.txt"], c_injection, "Claude Code", "one injection, against deterministic code only; Claude's own summary step was not tested here"),
    ("K11", "The closed-text rule matched 0 of 1,515 real saved postings.", "README.md",
     ["evidence/outputs/closed-text-scan.txt"], c_closed_scan, "Claude Code", "0 hits also means no real true positive was ever seen"),
    ("K12", "The agent has no code to apply, email, message or log in, and its network policy allows GET only.", "README.md",
     ["js3/js2/policy.py", "js3/", "js4/", "js5/"], c_no_send, "Omkar (owner)", "a code search shows what is in this folder, not what a person does with its output"),
    ("K13", "Omkar accepted the owner and pause roles on 2026-12-13; the employers' data-owner role is not accepted, so the register stays awaiting acceptance.", "README.md",
     ["register/register.json"], c_register, "Omkar (owner)", "acceptance is a typed name, not a signature"),
    ("K14", "Omkar decided on proposal 4aae4cb3bfe7fccc at his terminal.", "README.md",
     ["approvals/decisions.jsonl"], c_omkar_decided, "Omkar", "A8 is a speed bump, not authentication"),
]

# Orphans: claims that were in a draft and had no record. Removed, narrowed or marked pending; kept here so
# the removal is visible.
REMOVED = [
    {"claim": "Without the recheck, the same stale proposal was only DEFERRED: the expiry rule was fooled.",
     "was_in": "README 'Final report' and K5, 2026-12-12 to 2026-12-13 (Claude Code)",
     "why": "found by a second TA-style review on 2026-12-14 UTC: the sentence had no date, but an offline check of 997d… today "
            "REFUSES by A3-records (the builder changed at ~10:01Z on 2026-12-12) and A4 (expired), so it no longer shows the "
            "recheck alone. The record (gate-log …09-58-39Z) is from 2026-12-12 only. Narrowed to that date.",
     "status": "narrowed (the undated sentence had no record for any day but 2026-12-12)"},
    {"claim": "The real run skipped 99.4% of what it evaluated: 900 of 905 postings; 5 were proposed.",
     "was_in": "README 'Final report' and K2, 2026-12-12 to 2026-12-13 (Claude Code)",
     "why": "found by the TA-style review on 2026-12-13 (evidence/outputs/ta-review-subagent-2026-12-13T22-46Z.md, (a)2): "
            "the filter records hold 854 postings, not 905; HubSpot's 51 (suspect board) were never evaluated. "
            "The check read counts.json, not the records, so it could not see this. Replaced by the new K2, now "
            "recomputed from runs/…/records.jsonl.",
     "status": "removed (orphan: no record said 900 of 905 were evaluated)"},
    {"claim": "On the evaluation set the agent skipped 67.9%: 19 of 23 postings it should skip, and passed all 5 controls.",
     "was_in": "README 'Final report' and K8, 2026-12-12 to 2026-12-13 (Claude Code)",
     "why": "found by the same review, (a)1: 67.9% is 19 of all 28 items; 19 of 23 is 82.6%. The sentence joined two "
            "different ratios. Replaced by the new K8, which states both.",
     "status": "removed (orphan: no record says 67.9% of 23)"},
    {"claim": "Every shortlisted job is live.",
     "was_in": "the first draft of README 'Final report' (Claude Code, 2026-12-12; no copy of that draft was kept, so this "
               "entry rests on Claude Code's own log, FRICTIONAL Part 2)",
     "why": "no record supports it. The Ashby item has no per-posting endpoint, so it was checked by list membership "
            "only; 'live' means HTTP 200 for that id, not an open job; and 'every' would cover the 'waiting' items, "
            "which were never rechecked. Replaced by K3, which says exactly what the recheck saw.",
     "status": "removed (orphan)"},
    {"claim": "The gate makes the shortlist safe to act on.",
     "was_in": "the first draft of packet/artifact.md (Claude Code, 2026-12-12; no copy of that draft was kept)",
     "why": "no check measures 'safe'. The gate checks liveness, content identity, scope, expiry and who decided. "
            "Removed; the sign-off's 'Not claiming' says so instead.",
     "status": "removed (orphan)"},
]


def final_report_sentences(readme_text):
    """The bullets under README '## Final report', up to the next bold paragraph or heading."""
    sec = readme_text.split("## Final report", 1)[1]
    out = []
    for line in sec.splitlines()[1:]:
        if line.startswith("## ") or line.startswith("**What these do not say"):
            break
        if line.startswith("- "):
            out.append(line[2:].strip())
    return out


def orphans(readme_text, claims=None):
    """Sentences in the Final report that no claim row recomputes: each is an orphan until it gets a record."""
    known = {canon.norm(c[1]) for c in (claims or CLAIMS)}
    return [s for s in final_report_sentences(readme_text) if canon.norm(s) not in known]


def run():
    rows = []
    readme = Path(os.path.join(B, "README.md")).read_text(encoding="utf-8")
    for s in orphans(readme):
        rows.append({"id": "ORPHAN", "claim": s, "stated_in": "README.md", "evidence": [], "status": "UNSUPPORTED (orphan: no record)",
                     "record_says": "no claim row recomputes this sentence", "owner": "—", "residual_gap": "remove it or give it a record"})
    for cid, text, where, ev, fn, owner, gap in CLAIMS:
        try:
            status, seen = fn()
        except Exception as e:
            status, seen = "UNSUPPORTED", f"{e.__class__.__name__}: {e}"
        stated = os.path.exists(os.path.join(B, where)) and canon.norm(text) in canon.norm(Path(os.path.join(B, where)).read_text(encoding="utf-8"))
        if not stated:
            status = status + " (NOT STATED in " + where + ")"
        rows.append({"id": cid, "claim": text, "stated_in": where, "evidence": ev, "status": status, "record_says": seen,
                     "owner": owner, "residual_gap": gap})
    return rows


def _md(s):
    return str(s).replace("|", "\\|")


def render(rows):
    out = ["<!-- generated by `python3 -m js5.claims write`; do not edit by hand -->", "",
           "| id | claim (as stated) | evidence (opened and recomputed) | status | what the record says | decision owner | residual gap |",
           "|---|---|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['id']} | {_md(r['claim'])} | {', '.join('`' + e + '`' for e in r['evidence'])} | **{r['status']}** | "
                   f"{_md(r['record_says'])} | {_md(r['owner'])} | {_md(r['residual_gap'])} |")
    out += ["", "```mermaid", "flowchart LR"]
    for r in rows:
        out.append(f"  {r['id']}[\"{r['id']}: {r['claim'][:48].replace(chr(34), '')}…\"]")
        for i, e in enumerate(r["evidence"][:2]):
            node = re.sub(r"[^A-Za-z0-9]", "_", e)[-40:]
            out.append(f"  {r['id']} --> {node}[\"{e.replace(chr(34), '')}\"]")
    for o in REMOVED:
        out.append(f"  X{REMOVED.index(o)}[\"REMOVED: {o['claim']}\"]:::orphan")
    out += ["  classDef orphan stroke-dasharray: 5 5", "```", "", "**Orphan claims removed:**", ""]
    for o in REMOVED:
        out.append(f"- ~~{o['claim']}~~ ({o['was_in']}): {o['why']}")
    return "\n".join(out) + "\n"


def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    rows = run()
    if argv and argv[0] == "write":
        p = os.path.join(B, "CLAIMS.md")
        t = Path(p).read_text(encoding="utf-8")
        a, b = "<!-- BEGIN GENERATED -->", "<!-- END GENERATED -->"
        t = t.split(a)[0] + a + "\n" + render(rows) + b + t.split(b)[1]
        Path(p).write_text(t, encoding="utf-8")
    for r in rows:
        print(f"{r['id']:4} {r['status']:12} {r['claim'][:70]}\n       record: {r['record_says'][:150]}")
    bad = [r for r in rows if not r["status"].startswith(("supported", "pending")) or "NOT STATED" in r["status"]]
    return 0 if not bad else 2


if __name__ == "__main__":
    sys.exit(main())
