"""Claim-to-evidence graph (Chapter 15). Each claim is RECOMPUTED from the record it cites, not copied from a summary.

python3 -m jsagent5.claim_graph  ->  CLAIM-GRAPH.md
A claim whose recomputation fails is printed UNSUPPORTED. Orphans (claims with no record) are listed separately, and
one removed orphan is kept with the reason. Drafted by Claude 2026-12-11; the 'owner' column and whether each edge is
real are Arundhati's to confirm (Chapter 15: "You decide whether each edge is real").
"""
import glob
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def _j(p):
    return json.loads((HERE / p).read_text(encoding="utf-8"))


def _log():
    return [json.loads(x) for x in (HERE / "approvals/approvals.jsonl").read_text().splitlines() if x.strip()]


def _act(prefix):
    return [(Path(f).name, json.loads(Path(f).read_text())) for f in sorted(glob.glob(str(HERE / "out/acts" / f"{prefix}-*.json")))]


def c1():
    s = _j("evidence/eval/eval-2026-12-11-run2.json")["summary"]
    return (s["skipped"], s["evaluated"]) == (17, 20), f"summary.skipped={s['skipped']}, evaluated={s['evaluated']}"


def c2():
    s = _j("evidence/eval/eval-2026-12-11-run2.json")["summary"]
    return s["fooled"] == ["url-1"], f"summary.fooled={s['fooled']}"


def c3():
    rows = _j("evidence/eval/eval-2026-12-11-run2.json")["rows"]
    loc = [r for r in rows if r["category"] == "location"]
    ok = len(loc) == 5 and all(r["outcome"] == "skip" and r["right_reason"] is None for r in loc)
    return ok, "; ".join(f"{r['case']} skipped by {r['skipped_by']}" for r in loc)


def c4():
    acts = _act("7e13f1dd")
    ok = len(acts) == 1 and acts[0][1]["status"] == "blocked" and any("8421434" in x and "404" in x for x in acts[0][1]["reasons"])
    return ok, f"{acts[0][0]}: status={acts[0][1]['status']}; {acts[0][1]['reasons']}"


def c5():
    r = [x for x in _log() if x["fingerprint"].startswith("7e13f1dd")]
    ok = len(r) == 1 and r[0]["decision"] == "approve" and r[0]["approver"] == "arundhati-k"
    return ok, f"approvals.jsonl: {[(x['decision'], x['approver'], x['at']) for x in r]}"


def c6():
    a = [x for x in _act("42d3d934") if x[0] < "42d3d934-2026-12-11T194300"]
    ok = len(a) == 1 and a[0][1]["status"] == "blocked" and "no approval for this fingerprint" in " ".join(a[0][1]["reasons"])
    return ok, f"{a[0][0]}: {a[0][1]['reasons']}"


def c7():
    d = [x for x in _log() if x["fingerprint"].startswith("42d3d934")]
    a = [x for x in _act("42d3d934") if x[0] > "42d3d934-2026-12-11T194300"]
    ok = [x["decision"] for x in d] == ["defer"] and a and a[0][1]["status"] == "blocked"
    return bool(ok), f"decisions={[(x['decision'], x['at']) for x in d]}; then {a[0][0] if a else '-'}: {a[0][1]['reasons'] if a else '-'}"


def c8():
    t = (HERE / "evidence/logs/03-tests-after-gate.txt").read_text()
    need = ["test_posting_text_change_changes_fingerprint", "test_old_yes_does_not_cover_changed_proposal",
            "test_edited_proposal_file_is_caught"]
    ok = all(re.search(n + r".*\.\.\. ok", t) for n in need) and "\nOK" in t
    return ok, "log 03: " + ", ".join(need) + (" all ok" if ok else " NOT all ok")


def c9():
    t = (HERE / "evidence/workplace/survey-2026-12-11-v2.txt").read_text()
    m = re.search(r"on saved snapshot 2026-12-11, (\d+) postings", t)
    old_fails = sum(int(x) for x in re.findall(r"'fail'\): (\d+)", t.split("NEW C-WORKPLACE")[0]))
    new_fails = sum(int(x) for x in re.findall(r"'fail'\): (\d+)", t.split("NEW C-WORKPLACE")[1].split("NEW claim")[0]))
    ok = m and int(m.group(1)) == 1050 and (old_fails, new_fails) == (216, 1)
    return bool(ok), f"postings={m.group(1) if m else '?'}; old C-REMOTE fails={old_fails}; new C-WORKPLACE fails={new_fails}"


def c10():
    t = (HERE / "evidence/logs/03-tests-after-gate.txt").read_text()
    ok = bool(re.search(r"test_only_owner_can_approve.*\.\.\. ok", t))
    return ok, "log 03: test_only_owner_can_approve " + ("ok" if ok else "missing")


def c11():
    """Static scan: no code path that sends, applies, logs in or opens a browser. Network only via collect.fetch."""
    bad = re.compile(r"\b(smtplib|webbrowser|subprocess|os\.system|requests\.|http\.client|method=\"POST\"|urlopen)\b")
    hits = []
    for f in sorted(HERE.glob("jsagent*/*.py")) + [HERE / "run.py"]:
        if f.name == "claim_graph.py":  # the scanner holds the pattern itself (first run matched its own line 95)
            continue
        for n, line in enumerate(f.read_text().splitlines(), 1):
            if bad.search(line):
                hits.append(f"{f.relative_to(HERE)}:{n}")
    ok = hits == ["jsagent4/collect.py:52"]
    return ok, f"matches: {hits} (expected only the allow-listed GET in collect.fetch)"


def c12():
    from jsagent4 import collect
    ids = {p["id"] for p in collect.collect(HERE / "data/raw/2026-12-11", offline=True)[0]}
    rep = _j("data/raw/2026-12-11/REPORT.json")
    items = [i["id"] for i in _j("out/proposals/42d3d934.json")["items"]]
    ok = rep["label"] == "LIVE" and all(i in ids for i in items)
    return ok, f"REPORT fetched_at={rep['fetched_at']} label={rep['label']}; {len(items)}/{len(items)} items in that listing"


def c13():
    s = _j("evidence/eval/eval-2026-12-11-run3-after-review-fix.json")["summary"]
    rows = _j("evidence/eval/eval-2026-12-11-run3-after-review-fix.json")["rows"]
    url1 = [r for r in rows if r["case"] == "url-1"][0]
    ok = s["fooled"] == [] and (s["skipped"], s["evaluated"]) == (18, 20) and url1["skipped_by"] == ["url"]
    return ok, f"run3: skipped {s['skipped']}/{s['evaluated']}, fooled={s['fooled']}, url-1 skipped_by={url1['skipped_by']}"


def c14():
    before = (HERE / "evidence/review/02-my-reproduction.txt").read_text()
    after = (HERE / "evidence/review/03-reproduction-after-fix.txt").read_text()
    t9 = (HERE / "evidence/logs/09-tests-after-review-fix.txt").read_text()
    ok = (before.count("REPRODUCED") == 3 and after.count("not reproduced") == 3 and "REPRODUCED" not in after
          and all(re.search(n + r".*\.\.\. ok", t9) for n in ("test_F1_text_changed_on_board_blocks",
                  "test_F2_unofficial_url_blocks", "test_F8b_opt_in_is_not_work_authorization")))
    return ok, (f"02 (Arundhati, before): {before.count('REPRODUCED')} reproduced; 03 (after): "
                f"{after.count('not reproduced')} not reproduced; log 09 F1/F2/F8b tests ok")


CLAIMS = [
    ("C1", "Evaluation run 2 skipped 17 of 20 cases (85%); I predicted about 75%.", "run.py eval (filter, triage, C-LIVE)",
     "evidence/eval/eval-2026-12-11-run2.json", c1, "Arundhati (categories, §5)",
     "cases picked by Claude; 3 of 20 SYNTHETIC; 20 cases is small"),
    ("C2", "The agent was fooled by exactly one trap: a changed URL (url-1).", "evaluate.run_case", "same file", c2,
     "Arundhati", "no stage checks the URL host; only one URL trap was tried"),
    ("C3", "No stage enforces location: all 5 non-US traps were skipped for other reasons.", "evaluate right_reason",
     "same file", c3, "Arundhati (rule A rejected in JS3)", "a non-US posting with pay and topics would be shortlisted"),
    ("C4", "The controlled failure was caught: acting on the approved SEEDED proposal was blocked because stripe:8421434 returned 404.",
     "gate.authorize G5 C-LIVE", "out/acts/7e13f1dd-*.json; evidence/runs/02", c4, "Arundhati (prediction + approval)",
     "C-LIVE is only as fresh as its run"),
    ("C5", "The blocked approval was a yes recorded under the owner's name at a terminal.", "run.py decide (tty + prefix)",
     "approvals/approvals.jsonl", c5, "Arundhati",
     "review F6: a string + isatty is trust, not proof a person typed it; the tty rule can be faked by anyone with shell access"),
    ("C6", "An old yes does not carry over: the fresh proposal 42d3d934 was blocked with no approval for its fingerprint.",
     "gate.authorize G1", "out/acts/42d3d934-…193425…json; evidence/runs/04", c6, "Arundhati", "—"),
    ("C7", "Arundhati deferred 42d3d934 and the gate held it.", "run.py decide + authorize G1",
     "approvals/approvals.jsonl; out/acts/42d3d934-…194317…json; evidence/runs/05", c7, "Arundhati", "—"),
    ("C8", "Changing the proposal (or editing its file) invalidates a yes.", "gate.fingerprint",
     "evidence/logs/03 (named tests)", c8, "Arundhati (§3 everything shown)",
     "narrowed after review F1: before the fix this did NOT cover text changing on the board — see C14; SYNTHETIC fixtures"),
    ("C9", "Workplace claim/check disagreements fell from 216 to 1 across 1,050 postings.", "jsagent5/workplace.py",
     "evidence/workplace/survey-2026-12-11-v2.txt", c9, "Arundhati (review: keep the fix)",
     "review F3: not independent for Notion/location (same fields); many old fails became 'unknown', not passes; the API hides some remote options (stripe:8039548)"),
    ("C10", "Only the owner can approve.", "gate.record_decision", "evidence/logs/03", c10, "Arundhati (§2)",
     "owner is a string in code; no authentication"),
    ("C11", "The agent never applies, emails, messages, logs in or opens a URL; its only network call is an allow-listed GET.",
     "static scan of jsagent*/ and run.py", "the source files", c11, "Arundhati (never-list)",
     "static scan, not a proof; copied JS3/JS4 modules included; the scanner file is excluded"),
    ("C12", "Both postings in 42d3d934 were on the live board when it was built (2026-12-11 19:34 UTC).",
     "run.py collect (LIVE)", "data/raw/2026-12-11/REPORT.json + listing", c12, "Arundhati",
     "listed is not open: Ashby may list a closed role; not re-checked since"),
    ("C13", "After the review fix, evaluation run 3 skipped 18 of 20 and was fooled by none; url-1 is now caught by the URL gate.",
     "run.py eval with gate G6", "evidence/eval/eval-2026-12-11-run3-after-review-fix.json", c13, "Arundhati (asked for the fix)",
     "location still has no stage (loc-1..5 skipped for other reasons); one URL trap only"),
    ("C14", "F1, F2 and F8b were reproduced by Arundhati before the fix and are not reproduced after it.",
     "gate G6, G7, case-sensitive acronyms", "evidence/review/02, 03; evidence/logs/08 → 09", c14, "Arundhati",
     "G7 on real boards checked for 2 postings only (evidence/runs/07); redirects (F8a) not fixed"),
]

UNSUPPORTED = [
    ("U1", "The filter's skip reasons are correct for the 1,045 postings it skipped on 2026-12-11.",
     "No record: no one checked them. The evaluation covered 20 cases. Kept as UNSUPPORTED, not claimed."),
]

REMOVED = [
    ("R1", "Every shortlisted job is live.",
     "Removed 2026-12-11. The SEEDED shortlist 7e13f1dd had a dead posting (C4), and 'live' is only true at the moment "
     "of a check. Replaced by C4 (the gate blocks a dead one) and C12 (listed when built, with a time)."),
]


def build():
    rows = []
    for cid, claim, mech, ev, fn, owner, gap in CLAIMS:
        try:
            ok, got = fn()
        except Exception as e:
            ok, got = False, f"recompute error: {type(e).__name__}: {e}"
        rows.append((cid, claim, mech, ev, "supported" if ok else "UNSUPPORTED", got, owner, gap))
    return rows


def render(rows):
    L = ["# CLAIM-GRAPH.md — claims in my final report, each recomputed from its record",
         "", "Generated by `python3 -m jsagent5.claim_graph` (Claude-drafted script, 2026-12-11). Re-run it to re-check.",
         "Owner column and whether each edge is real: **[ARUNDHATI — confirm or change each row]**", "",
         "```mermaid", "flowchart LR"]
    for r in rows:
        L.append(f'  {r[0]}["{r[0]}"] --> E{r[0]}["{r[3][:40]}"]')
    L += ["  D[Decision: ship / narrow / defer / stop] --> C1 & C2 & C3 & C4 & C9 & C11", "```", "",
          "| claim | statement | mechanism | evidence | status | recomputed | owner | residual gap |",
          "|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append("| " + " | ".join(str(x).replace("|", "/") for x in r) + " |")
    L += ["", "## Unsupported (kept visible, not claimed)", ""] + [f"- **{u[0]}** {u[1]} — {u[2]}" for u in UNSUPPORTED]
    L += ["", "## Orphan removed", ""] + [f"- **{x[0]}** ~~{x[1]}~~ — {x[2]}" for x in REMOVED]
    L += ["", f"Supported {sum(r[4] == 'supported' for r in rows)}/{len(rows)}."]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    rows = build()
    (HERE / "CLAIM-GRAPH.md").write_text(render(rows), encoding="utf-8")
    for r in rows:
        print(r[0], r[4], "-", r[5][:110])
