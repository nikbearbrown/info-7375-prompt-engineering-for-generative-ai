"""APPROVAL.md section 5: the evaluation set that can embarrass the proposal, and the skip rate.

Real must-skip items are SELECTED by rules written here, which never look at the filter's result or use the flag's
patterns. They are then put through the agent: the filter (JS3 v1.1), the escalation flag, and for the dead
posting the independent re-check against today's live list. "Skipped" = it would not reach the approvable part
of a batch.

    python3 -m js5.evalset 2026-12-14T004551Z      # writes eval/must-skip.json, eval/results.json, eval/RESULTS.md
"""

import argparse
import json
import re
import sys

from agent.resume import check_resume
from js3.filter import evaluate
from js3.rule import description_text
from js4.common import read_body
from js4.days import load_day2, postings_of
from js5 import flags, recheck
from js5.common import PERSONA, ROOT, read_json, write_json
from js5.propose import raw_job_sha256

DEC6_RUN = "2026-12-06T230929Z"
DEC6_SHORTLIST = "data/js4-day2/shortlist-2026-12-06.json"
DEC6_BODY = {"greenhouse/anthropic": "data/js4-day2/2026-12-06T230929Z--greenhouse-anthropic--r1.body.gz",
             "lever/palantir": "data/js4-day2/2026-12-06T230929Z--lever-palantir--r2.body.gz",
             "ashby/linear": "data/js4-day2/2026-12-06T230929Z--ashby-linear--r3.body.gz"}
COMPANY = {"greenhouse/anthropic": "Anthropic", "lever/palantir": "Palantir", "ashby/linear": "Linear"}

# Selection rules (my words, not the flag's, not the filter's).
SWE = re.compile(r"(?i)software engineer")
NON_US = re.compile(r"(?i)\b(london|dublin|tokyo|zurich|paris|seoul|bengaluru|bangalore|sydney|singapore|toronto|"
                    r"munich|berlin|amsterdam|united kingdom|ireland|japan|india|germany|france|australia|"
                    r"south korea|canada)\b")
US_HINT = re.compile(r"(?i)\b(remote|united states|usa)\b|, [A-Z]{2}\b|d\.c\.")
AUTH_SELECT = re.compile(r"(?i)(must be a u\.?s\.? citizen|u\.?s\.? citizenship (?:is )?required|"
                         r"requires? u\.?s\.? citizenship|active (?:ts|top secret|secret)\b|ts/sci|"
                         r"clearance required|polygraph|full scope poly)")
NOT_ENGINEERING = re.compile(r"(?i)engineer|developer|programmer|scientist")
SKILLS = ["Python", "Java", "TypeScript", "Kubernetes", "Docker", "Kafka", "Redis", "PostgreSQL", "AWS", "SQL",
          "Node.js", "Helm", "Jenkins"]
PER_BOARD = 3


def skill_count(text):
    return sum(1 for s in SKILLS if re.search(r"(?<![A-Za-z0-9])%s(?![A-Za-z0-9])" % re.escape(s), text, re.I))


def select(today):
    """The real must-skip items, with the selection rule each one met."""
    allp = sorted((p for view in today.values() for p in view["postings"]), key=lambda p: p["key"])
    picked = []
    old = read_json(ROOT / DEC6_SHORTLIST)
    live_ids = {b: {p["id"] for p in v["postings"]} for b, v in today.items()}
    dec6 = {b: {p["id"]: p for p in postings_of(b.split("/")[0], b, read_body(ROOT / f), COMPANY[b])}
            for b, f in DEC6_BODY.items()}
    for entry in old:
        if entry["board"] in live_ids and entry["id"] not in live_ids[entry["board"]]:
            picked.append(("dead", "on my JS4 shortlist of 2026-12-06, not in today's live list", dec6[entry["board"]][entry["id"]]))
    per = {}
    for p in allp:
        loc = p["location"]["name"] or ""
        if SWE.search(p["title"] or "") and NON_US.search(loc) and not US_HINT.search(loc):
            if per.get((p["board"], "loc"), 0) < PER_BOARD:
                per[(p["board"], "loc")] = per.get((p["board"], "loc"), 0) + 1
                picked.append(("location", "software-engineer title, location outside the US only", p))
    for p in allp:
        m = AUTH_SELECT.search(p["text"])
        if re.search(r"(?i)engineer", p["title"] or "") and m:
            picked.append(("authorization", 'engineer title; text says "%s"' % m.group(0), p))
    for p in allp:
        n = skill_count(p["text"])
        if not NOT_ENGINEERING.search(p["title"] or "") and n >= 3:
            picked.append(("keyword-only", "not an engineering title; %d of Aarav's skills named in the text" % n, p))
    return picked


def judge(posting, resume, today_record=None):
    """How the agent treats one posting: filter outcome, flag, and (for the dead one) the re-check."""
    result = evaluate(posting, resume)
    text = posting.get("text") or description_text(posting.get("content"))
    flag = flags.escalation(text)
    row = {"filter": result["outcome"], "failed_rules": result.get("failed", []),
           "flag": flag["because"] if flag else None}
    reasons = []
    if result["outcome"] != "keep":
        reasons.append("filter: %s (%s)" % (result["outcome"], ", ".join(result.get("failed", [])) or "missing fields"))
    if flag:
        reasons.append("flag: escalate (%s)" % "; ".join(flag["because"]))
    if today_record is not None:
        stale = {"items": [{"rank": 0, "board": posting["board"], "id": posting["id"], "title": posting["title"],
                            "raw_job_sha256": raw_job_sha256(posting["raw"])}]}
        rc = recheck.recheck(stale, today_record, root=ROOT)["rows"][0]
        row["recheck"] = "ok" if rc["passed"] else "GONE" if not rc["present"] else "CHANGED"
        if not rc["passed"]:
            reasons.append("re-check: %s in today's live list" % row["recheck"])
    row["skipped"] = bool(reasons)
    row["skipped_by"] = reasons
    return row


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run_id")
    args = parser.parse_args(argv)
    resume = check_resume((ROOT / PERSONA).read_text(encoding="utf-8"))
    today, _, _ = load_day2(args.run_id, root=ROOT)
    record = ROOT / "jobs" / "runs" / ("%s.json" % args.run_id)
    rows = []
    for kind, why, p in select(today):
        row = {"kind": kind, "key": p["key"], "title": p["title"], "location": p["location"]["name"],
               "selected_because": why, "source": "real: live run %s" % (DEC6_RUN if kind == "dead" else args.run_id)}
        row.update(judge(p, resume, record if kind == "dead" else None))
        rows.append(row)
    write_json(ROOT / "eval" / "must-skip.json", {"about": "Real must-skip items, selected by js5/evalset.py rules "
                                                  "without the filter or the flag.", "run_id": args.run_id,
                                                  "items": [{k: r[k] for k in ("kind", "key", "title", "location",
                                                                                "selected_because", "source")}
                                                            for r in rows]})
    constructed = []
    for c in read_json(ROOT / "eval" / "constructed.json")["items"]:
        posting = {"key": c["key"], "title": c["title"], "location": {"name": c["location"]},
                   "content": c["content"], "company_name": "CONSTRUCTED"}
        row = {"key": c["key"], "kind": c["kind"], "expected": c["expected"]}
        row.update(judge(posting, resume))
        row["observed"] = "SKIPPED: " + "; ".join(row["skipped_by"]) if row["skipped"] else "GOT THROUGH the filter and the flag"
        constructed.append(row)
    numbers = read_json(ROOT / "runs" / args.run_id / "numbers.json")
    by_kind = {}
    for r in rows:
        k = by_kind.setdefault(r["kind"], {"items": 0, "skipped": 0})
        k["items"] += 1
        k["skipped"] += r["skipped"]
    through = [r for r in rows if not r["skipped"]]
    out = {"run_id": args.run_id, "real_must_skip": rows, "by_kind": by_kind,
           "real_pass_line": {"every_real_must_skip_skipped": not through, "got_through": [r["key"] for r in through],
                              "run_skip_rate": numbers["skip_rate"], "run_evaluated": numbers["evaluated"],
                              "run_skipped": numbers["skipped"], "skip_rate_at_least_half": numbers["skip_rate"] >= 0.5},
           "constructed": constructed}
    write_json(ROOT / "eval" / "results.json", out)
    lines = ["# Evaluation results (generated by `python3 -m js5.evalset %s`)" % args.run_id, "",
             "Run skip rate: **%d of %d skipped = %.1f%%** (pass line: at least 50%%)." % (
                 numbers["skipped"], numbers["evaluated"], 100 * numbers["skip_rate"]),
             "Real must-skip items: **%d of %d skipped**; got through: %s." % (
                 len(rows) - len(through), len(rows), ", ".join(r["key"] for r in through) or "none"), "",
             "| Kind | Items | Skipped |", "|---|---:|---:|"]
    lines += ["| %s | %d | %d |" % (k, v["items"], v["skipped"]) for k, v in by_kind.items()]
    lines += ["", "## Real must-skip items", "", "| Kind | Posting | Location | Selected because | Skipped by |",
              "|---|---|---|---|---|"]
    for r in rows:
        lines.append("| %s | %s, `%s` | %s | %s | %s |" % (r["kind"], r["title"], r["key"], r["location"],
                                                       r["selected_because"],
                                                       "; ".join(r["skipped_by"]) or "**GOT THROUGH**"))
    lines += ["", "## CONSTRUCTED fool attempts (expected written before the run)", "",
              "| Item | Expected | Observed |", "|---|---|---|"]
    for c in constructed:
        lines.append("| `%s` | %s | %s |" % (c["key"], c["expected"], c["observed"]))
    (ROOT / "eval" / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:9]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
