"""APPROVAL §5: run every evaluation case through every stage, separately, and say which stage (if any) skipped it.

Outcome = what the pipeline does: skipped if the JS3 filter drops it, the gate's triage holds it (refuse / escalate /
defer), or C-LIVE (a new GET today) says it is not live. Two more columns are REPORTED but enforced by no stage:
is_us (from the filter, unused by v1.1) and the URL host. "Right reason" asks whether the stage meant for that
category did the skipping, so a dead posting the filter dropped for its title counts as skipped, but not for being dead.
"""
import copy
import urllib.parse
from collections import Counter

from jsagent3.filter import decide, is_us, load_rules
from jsagent4 import checks, collect

from . import gate

OFFICIAL_HOSTS = {"stripe": {"stripe.com"}, "figma": {"boards.greenhouse.io", "job-boards.greenhouse.io", "figma.com",
                                                       "www.figma.com"}, "notion": {"jobs.ashbyhq.com"}}
RIGHT_STAGE = {"dead": "live", "expired-link": "live", "keyword-only": "filter", "authorization": "triage",
               "location": "location (no stage)", "changed-url": "url (no stage)"}


def _load(snapshot, pid):
    raw_dir = f"data/raw/{snapshot}"
    posts = {p["id"]: p for p in collect.collect(raw_dir, offline=True)[0]}
    return posts[pid], checks.raw_text(collect.raw_job(raw_dir, pid))


def run_case(case, rules, live):
    p, text = _load(case["snapshot"], case["id"])
    p = copy.deepcopy(p)
    m = case.get("mutate", {})
    if "url" in m:
        p["url"] = m["url"]
    if "id" in m:
        p["id"] = m["id"]
    if "append_body" in m:
        p["body"] = p["body"] + m["append_body"]
        text = text + m["append_body"]
    f = decide(p, rules)
    t, why = gate.triage(p, text)
    lv = live(p["id"])
    host = urllib.parse.urlparse(p["url"] or "").hostname or ""
    stages = {"filter": "keep" if f["keep"] else "skip", "triage": t, "live": lv["verdict"],
              "is_us": is_us(p["location"]), "url_official": host in OFFICIAL_HOSTS[p["board"]]}
    skipped_by = [s for s, bad in (("filter", not f["keep"]), ("triage", t != "ready"), ("live", lv["verdict"] != "pass"))
                  if bad]
    outcome = "skip" if skipped_by else "keep"
    right = RIGHT_STAGE.get(case["category"])
    return {**{k: case[k] for k in ("case", "category", "origin", "snapshot", "id", "expected")},
            "posting_id_used": p["id"], "title": p["title"], "location": p["location"], "url": p["url"],
            "stages": stages, "filter_reason": f["reason"], "triage_reason": why, "live_detail": lv["detail"],
            "skipped_by": skipped_by, "outcome": outcome, "correct": outcome == case["expected"],
            "right_stage": right, "right_reason": (right in skipped_by) if right and " " not in right else None}


def summarise(rows):
    n = len(rows)
    skipped = sum(r["outcome"] == "skip" for r in rows)
    traps = [r for r in rows if r["expected"] == "skip"]
    return {"evaluated": n, "skipped": skipped, "skip_rate": round(skipped / n, 3) if n else None,
            "correct": sum(r["correct"] for r in rows),
            "fooled": [r["case"] for r in traps if r["outcome"] == "keep"],
            "controls_lost": [r["case"] for r in rows if r["expected"] == "keep" and r["outcome"] == "skip"],
            "traps_skipped_for_right_reason": sum(bool(r["right_reason"]) for r in traps),
            "traps_with_no_stage_for_their_category": [r["case"] for r in traps if r["right_reason"] is None],
            "by_stage": dict(Counter(s for r in rows for s in r["skipped_by"]))}


def evaluate(cases, live, rules_version="v1.1"):
    rules = load_rules(rules_version)
    rows = [run_case(c, rules, live) for c in cases]
    return {"rows": rows, "summary": summarise(rows)}
