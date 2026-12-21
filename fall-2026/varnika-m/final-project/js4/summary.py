"""S10: write summary.md. Every number in it sits in a table that S11 (js4/summary_check.py) recomputes.

The prose around the tables carries no numbers, except dates, run ids, hashes and step names, so nothing in
the summary escapes the check.
"""

from js4.common import DAY1_LABEL, day2_label

KINDS = ("live", "new", "location", "sponsorship", "pay")
VERDICT_KEYS = (("supported", "supported"), ("not supported", "not_supported"), ("cannot tell", "cannot_tell"))


def numbers(ctx):
    d, rows = ctx["diff"], []
    for key in sorted(ctx["day1"]):
        rows.append(("day1.%s" % key, "Day 1 unique ids (historical)", len(ctx["day1"][key]["unique_ids"])))
    for key in sorted(ctx["day2"]):
        rows.append(("day2.%s" % key, "Day 2 unique ids (live)", len(ctx["day2"][key]["unique_ids"])))
    for key in sorted(d["included"]):
        b = d["included"][key]
        rows += [("new.%s" % key, "new on Day 2", b["new_count"]),
                 ("gone.%s" % key, "in the Day 1 list, not in the Day 2 list", b["gone_count"]),
                 ("still.%s" % key, "in both lists", b["still_count"])]
    rows.append(("diff.excluded", "boards excluded from the diff, each with its reason", len(d["excluded"])))
    memory = ctx["memory"]
    rows.append(("memory.final_version", "memory version after S5", memory["version"]))
    for key in sorted(memory["boards"]):
        rows.append(("memory.seen.%s" % key, "ids the memory has ever seen", len(memory["boards"][key]["seen"])))
    rows.append(("shortlist.jobs", "jobs on the shortlist (filter v1.1, one per group)", len(ctx["shortlist"])))
    rows.append(("shortlist.postings", "posting ids behind them", sum(len(e["ids"]) for e in ctx["shortlist"])))
    checks = ctx["checks"]
    rows.append(("claims.total", "claims checked (not counting planted ones)", len(checks)))
    for verdict, slug in VERDICT_KEYS + (("unresolvable", "unresolvable"),):
        rows.append(("claims.%s" % slug, "claims %s" % verdict, sum(c["verdict"] == verdict for c in checks)))
    for kind in KINDS:
        for verdict, slug in VERDICT_KEYS:
            rows.append(("claims.%s.%s" % (kind, slug), "%s claims %s" % (kind, verdict),
                         sum(c["kind"] == kind and c["verdict"] == verdict for c in checks)))
    claims = ctx["claims"]
    rows.append(("pay.stated", "shortlisted jobs whose text states a dollar amount",
                 sum(c["kind"] == "pay" and c["value"] != "not stated" for c in claims)))
    rows.append(("sponsorship.stated", "shortlisted jobs whose text mentions visas, sponsorship, authorization, "
                 "clearance or citizenship", sum(c["kind"] == "sponsorship" and c["value"] == "stated" for c in claims)))
    notes = ctx["notes"]
    a = [n for n in notes if n["worker"] == "A"]
    b = [n for n in notes if n["worker"] == "B"]
    rows += [("notes.worker_a", "Worker A notes", len(a)),
             ("notes.worker_b.accepted", "Worker B replies accepted by the validator",
              sum(n["status"] == "accepted" for n in b)),
             ("notes.worker_b.rejected", "Worker B replies rejected or failed",
              sum(n["status"] in ("rejected", "error") for n in b)),
             ("notes.worker_b.not_run", "Worker B jobs not run", sum(n["status"].startswith("not ") for n in b)),
             ("notes.worker_b.match", "Worker B MATCH opinions", sum(n.get("verdict") == "MATCH" for n in b)),
             ("notes.worker_b.not_match", "Worker B NOT_MATCH opinions", sum(n.get("verdict") == "NOT_MATCH" for n in b)),
             ("notes.final_version", "notes version after S8 and S9", ctx["notes_version"])]
    clock = ctx["clock"]
    rows += [("claude.calls", "claude -p calls made in S9", clock["calls"]),
             ("claude.cost_usd", "their cost in US dollars, as each reply reports it", "%.2f" % ctx["claude_cost"]),
             ("claude.seconds", "seconds on the S9 clock", "%.1f" % (clock["seconds"] or 0)),
             ("budget.claude_calls_limit", "Claude call limit (P5)", clock["limit_calls"]),
             ("budget.claude_seconds_limit", "Claude time limit in seconds (P5)", clock["limit_seconds"]),
             ("budget.http_requests_used", "HTTP requests used by S2", ctx["record"]["budget"]["used"]["requests"]),
             ("budget.http_requests_limit", "HTTP request limit (P1)", ctx["record"]["budget"]["limits"]["requests"])]
    return rows


def cell(text):
    return str(text if text is not None else "—").replace("|", "/").replace("\n", " ")


def write_summary(ctx):
    run_id = ctx["run_id"]
    lines = ["# JS4 run %s: summary" % run_id, "",
             "Written by S10 (`js4/summary.py`). **Every number is in a table below**, and S11 "
             "(`js4/summary_check.py`, separate code) recomputes each one from the raw bodies, the trace, "
             "`checks.json`, the notes, the memory history and the saved Claude replies.", "",
             "- **Day 1:** %s, replayed from the saved bodies in `data/day1/`. Never fetched again." % DAY1_LABEL,
             "- **Day 2:** %s, one fetch at %s through JS2's loop (copied), exit `%s`."
             % (day2_label(run_id), ctx["record"]["started_at"], ctx["record"]["exit"]),
             "- **Candidate:** the fictional persona Aarav Patel.", "",
             "## Numbers", "", "| Key | What | Value |", "|---|---|---:|"]
    lines += ["| %s | %s | %s |" % (k, cell(w), v) for k, w, v in numbers(ctx)]
    lines += ["", "## Boards excluded from the diff", "", "| Board | Reason |", "|---|---|"]
    lines += ["| %s | %s |" % (e["board"], cell(e["reason"])) for e in ctx["diff"]["excluded"]]
    lines += ["", "## Remembered live, now gone", "",
              "The memory says these postings were live on Day 1. They are not in the Day 2 list. The memory "
              "keeps them as seen, and their board's live set is now the Day 2 list. Up to five per board:", "",
              "| Board | Id | Day 1 title |", "|---|---|---|"]
    for key in sorted(ctx["diff"]["included"]):
        titles = {p["id"]: p["title"] for p in ctx["day1"][key]["postings"]}
        for i in ctx["diff"]["included"][key]["gone"][:5]:
            lines.append("| %s | %s | %s |" % (key, i, cell(titles.get(i))))
    lines += ["", "## Fresh is not true", "",
              "A posting in today's list is **in the list**, which is all the live claim says. A list can still "
              "show a job that is closed, and a job can be open on a page the list leaves out. The Day 1 facts in "
              "the memory are **historical**: they say what the list showed on Day 1, and nothing about today. A "
              "board that fails on Day 2 keeps its Day 1 live set, labeled with its Day 1 source and date, never "
              "as live today.", "",
              "## The shortlist: two workers, one notes file", "",
              "Worker A is my rule filter (FILTER.md v1.1). Worker B is Claude's judgment, an opinion. The "
              "validator checks only its format. The last column counts this job's claim verdicts as "
              "supported / not supported / cannot tell.", "",
              "| Job | Title | Worker A | Worker B | Claims |", "|---|---|---|---|---|"]
    a = {n["job"]: n for n in ctx["notes"] if n["worker"] == "A"}
    b = {n["job"]: n for n in ctx["notes"] if n["worker"] == "B"}
    for entry in ctx["shortlist"]:
        mine = [c for c in ctx["checks"] if c["job"] == entry["job"]]
        counts = " / ".join(str(sum(c["verdict"] == v for c in mine)) for v, _ in VERDICT_KEYS)
        bn = b.get(entry["job"], {})
        lines.append("| %s | %s | %s | %s | %s |" % (
            entry["job"], cell(entry["title"]), a.get(entry["job"], {}).get("outcome", "—"),
            bn.get("verdict") or bn.get("status", "—"), counts))
    planted = ctx["planted"]
    lines += ["", "## Planted errors", "",
              "- **X7b, fixture case (constructed posting):** %s." % planted["fixture"]["verdict"],
              "- **X7b, real-data case:** %s." % (planted["real"]["verdict"] if planted["real"] else
                                                  "not possible: no shortlisted job has a dollar amount"),
              "- **X7 (this summary, planted copy):** checked by S11 after this file is written; see "
              "`summary-planted-check.json`.", "",
              "## What this run did not check", "",
              "- Whether any shortlisted job is still open on the employer's own page (P2: list membership only).",
              "- Whether Claude's opinions are right. The validator checks format only.",
              "- Anything about the employers beyond their own board data: no check here is independent of the "
              "employer.", ""]
    return "\n".join(lines)
