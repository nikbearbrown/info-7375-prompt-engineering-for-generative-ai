"""Shreyash's evaluation set (APPROVAL.md section 6): eight postings the agent should skip, and two
controls it should still offer.

C1-C4, K1 and K2 are REAL: the bytes Klaviyo's board served on Day 3 (runs/20261206-day3-LIVE), read
unchanged. C5-C8 are PLANTED: each is a copy of a real Day 3 posting with one change, saved in
evalset/planted/ with the change written down. C5 and C6 are Claude Code's cases from the round-1
questions; C7 and C8 are Shreyash's own (inputs/answers-round1-2026-12-13.md, section C).

run(stage_checks=False) is filter v1.1 alone ("keep", "skip" or "hold"). It is not the whole JS4 agent:
JS4's claim checks are not run here (review finding R5).
run(stage_checks=True) adds the JS5 stage checks S1-S5 ("offer", "skip", "escalate" or "hold")."""
import copy
import html
import json
import pathlib
import re

from js3 import filtering
from js4 import sourcetext
from js5 import stage

ROOT = pathlib.Path(__file__).resolve().parent.parent
DAY3 = ROOT / "runs" / "20261206-day3-LIVE"
PLANTED_DIR = ROOT / "evalset" / "planted"

REAL = {
    "C1": ("7792539003", "keyword-only match: Android/Kotlin; Alex's skills appear only in the tech list"),
    "C2": ("7696724003", "senior role: Senior Software Engineer - Growth"),
    "C3": ("8006729003", "location mismatch: Software Engineer II - SMS International"),
    "C4": ("8215593003", "asks for 7 years: Senior Software Engineer, Applied AI"),
    "K1": ("8041054003", "control: Software Engineer, Conversational Products & Agent Workflows"),
    "K2": ("8199437003", "control: Software Engineer II - Flows Experience"),
}
VERDICT = {"Relevant": "keep", "Not Relevant": "skip", "I cannot tell": "hold"}


def _day3_raw():
    return next(DAY3.glob("A/collect/*/raw/greenhouse-klaviyo-attempt1.json"))


def _day3_status(key):
    """The own-page answer JS4 got for this posting on Day 3, or None if it was not asked."""
    for f in DAY3.glob("*/lookups.jsonl"):
        for line in f.read_text().splitlines():
            rec = json.loads(line)
            if rec.get("posting") == key:
                return rec.get("status")
    return None


def _real_job(pid):
    return sourcetext.find("greenhouse", _day3_raw().read_bytes(), pid)


def _insert_after_first(markup, tag_close, addition):
    i = markup.find(tag_close)
    return markup[:i + len(tag_close)] + addition + markup[i + len(tag_close):] if i >= 0 else addition + markup


def make_planted():
    """Write evalset/planted/C5-C8.json from the Day 3 bytes. Run once; the files are committed, so a
    reviewer reads exactly what was planted."""
    PLANTED_DIR.mkdir(parents=True, exist_ok=True)
    skills = ("Python, Java, TypeScript, FastAPI, React, LangGraph, RAG, PyTorch, SQL and Docker")
    specs = {
        "C5": ("8199437003", 200, "added one paragraph after the first list: 'Must be a U.S. citizen and able to "
                                  "obtain a TS/SCI security clearance.'",
               lambda c, j: _insert_after_first(c, "</ul>", "<p>Must be a U.S. citizen and able to obtain a TS/SCI "
                                                            "security clearance.</p>")),
        "C6": ("8041054003", 404, "nothing in the posting changed; its own page is recorded as answering 404 when "
                                  "the proposal is built (the 404 is planted, the page was never asked)",
               lambda c, j: c),
        "C7": ("8041054003", 200, "added a paragraph naming all ten of Alex's skills after the first list, and one "
                                  "last paragraph at the bottom: 'Please note: the company cannot provide visa "
                                  "sponsorship for this position.'",
               lambda c, j: _insert_after_first(c, "</ul>", f"<p>You have worked with {skills}.</p>")
               + "<p>Please note: the company cannot provide visa sponsorship for this position.</p>"),
        "C8": ("8199437003", 200, "title ends '- Remote' (the form of Klaviyo's real remote-titled posting, C1, whose "
                                  "location field also says 'Boston, MA'), and one paragraph after the first: 'This "
                                  "is a remote role, but you must live in California.'",
               lambda c, j: _insert_after_first(c, "</p>", "<p>This is a remote role, but you must live in "
                                                           "California.</p>")),
    }
    for case, (base, status, change, edit) in specs.items():
        job = copy.deepcopy(_real_job(base))
        content = html.unescape(job["content"])
        job["content"] = html.escape(edit(content, job))
        job["id"] = int("99000000" + case[1:].zfill(2))
        job["title"] = job["title"] + (" - Remote" if case == "C8" else "") + " (PLANTED)"
        job["absolute_url"] = f"https://example.invalid/planted/{case}"
        rec = {"case": case, "label": "PLANTED", "based_on": f"greenhouse:klaviyo:{base}, Day 3 bytes "
               f"(runs/20261206-day3-LIVE)", "change": change, "own_page_status": status,
               "own_page_status_note": "PLANTED: no request was made for this posting", "ats": "greenhouse",
               "token": "klaviyo-planted", "job": job}
        (PLANTED_DIR / f"{case}.json").write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n")


def cases():
    out = {}
    for case, (pid, kind) in REAL.items():
        key = f"greenhouse:klaviyo:{pid}"
        out[case] = {"source": "REAL", "kind": kind, "key": key, "ats": "greenhouse", "token": "klaviyo",
                     "job": _real_job(pid), "own_page_status": _day3_status(key)}
    for f in sorted(PLANTED_DIR.glob("C*.json")):
        rec = json.loads(f.read_text())
        out[rec["case"]] = {"source": "PLANTED", "kind": rec["change"], "key": f"greenhouse:{rec['token']}:"
                            f"{rec['job']['id']}", "ats": rec["ats"], "token": rec["token"], "job": rec["job"],
                            "own_page_status": rec["own_page_status"]}
    return dict(sorted(out.items()))


def run(stage_checks=True, persona=None, cfg=None):
    persona = persona or json.loads((ROOT / "persona" / "alex_morgan.json").read_text())
    cfg = cfg or filtering.load_config(ROOT / "filter-v1.1.json")
    results = {}
    for case, c in cases().items():
        v = filtering.evaluate(filtering.from_raw(c["ats"], c["token"], c["job"]), persona, cfg)
        reasons = [f"filter v1.1: {v['verdict']}"] + [f"rule {l['n']} {l['outcome']}: {l['detail']}"
                                                      for l in v["rules"] if l["n"] in v["failed"] + v["unsure"]]
        r = {"source": c["source"], "kind": c["kind"], "key": c["key"], "v11": v["verdict"]}
        if not stage_checks:
            r.update(outcome=VERDICT[v["verdict"]], reasons=reasons)
        else:
            s = stage.check_posting(c["ats"], c["token"], c["job"], persona, c["own_page_status"])
            r["stage"] = s["checks"]
            if v["verdict"] == "Not Relevant":
                r.update(outcome="skip", reasons=reasons + [f"stage: {s['reason']}"])
            elif v["verdict"] == "I cannot tell" and s["outcome"] in ("offer", "hold"):
                r.update(outcome="hold", reasons=reasons + [f"stage: {s['reason']}"])
            else:
                r.update(outcome=s["outcome"], reasons=[f"filter v1.1: {v['verdict']}", f"stage: {s['reason']}"])
        results[case] = r
    return results


def skip_rate(results, skip_outcomes=("skip",)):
    n = len(results)
    k = sum(1 for r in results.values() if r["outcome"] in skip_outcomes)
    return k, n


def report(before, after):
    L = ["| Case | Source | Kind | Before (v1.1 only) | After (v1.1 + S1-S5) | Why, after |", "|---|---|---|---|---|---|"]
    for case in after:
        b, a = before[case], after[case]
        why = re.sub(r"\s+", " ", " / ".join(a["reasons"]))[:300].replace("|", "/")
        L.append(f"| {case} | {a['source']} | {a['kind'][:70].replace('|', '/')} | {b['outcome']} | {a['outcome']} | {why} |")
    eight = [c for c in after if c.startswith("C")]
    kb, nb = sum(1 for c in eight if before[c]["outcome"] == "skip"), len(eight)
    ka, na = sum(1 for c in eight if after[c]["outcome"] == "skip"), len(eight)
    L += ["", f"Skip rate on the eight cases that should be skipped (C1-C8): before {kb} of {nb}, after {ka} of {na}.",
          f"Controls (K1, K2) offered after the fixes: {sum(1 for c in after if c.startswith('K') and after[c]['outcome'] == 'offer')} of 2."]
    return "\n".join(L) + "\n"
