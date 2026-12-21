"""S1 and S3-S11 on one live Day 2 run (PLAN.md section 4 order), with every edge of section 8 recorded.

Writes runs/RUN_ID/ (never overwritten) and state/ (memory and notes, through the versioned writer only).
"""

import copy
import json
import time
from pathlib import Path

from agent.resume import check_resume
from js4 import summary_check
from js4.checker import VERDICTS, Bodies, check_claim
from js4.claims import make_claims, make_shortlist
from js4.common import ROOT, StopRun, check_copies, write_json
from js4.days import load_day1, load_day2
from js4.diffmem import diff, write_memory
from js4.store import Store
from js4.summary import write_summary
from js4.workers import claude_ask, worker_a, worker_b

FIXTURE = Path("tests") / "fixtures" / "planted-pay.json"


def planted_x7b(claims, bodies, day1, root):
    """Section 5, X7b: the fixture case always; the real-data case if a shortlisted job states a dollar amount."""
    fixture = json.loads((Path(root) / FIXTURE).read_text(encoding="utf-8"))
    digest = bodies.add(fixture["system"], json.dumps(fixture["body"], ensure_ascii=False).encode("utf-8"))
    claim = dict(fixture["claim"], source={"board": "constructed", "body_sha256": digest, "index": 0,
                                           "id": str(fixture["body"]["jobs"][0]["id"])})
    fixture_result = check_claim(claim, bodies, None)
    fixture_result.update(claim=claim, label=fixture["label"])
    real = next((c for c in claims if c["kind"] == "pay" and isinstance(c["value"], dict) and c["value"]["amounts"]),
                None)
    real_result = None
    if real is not None:
        planted = copy.deepcopy(real)
        amounts = planted["value"]["amounts"]
        largest = amounts.index(max(amounts))
        amounts[largest] += 10000
        planted.update(claim_id=real["claim_id"] + ":planted-X7b", made_by="X7b: a copy of the real claim, "
                       "largest amount raised by 10,000 on purpose")
        board = planted["source"]["board"]
        real_result = check_claim(planted, bodies, day1[board]["body_sha256"] if board in day1 else None)
        real_result.update(claim=planted, original_amounts=real["value"]["amounts"])
    for name, result in (("fixture", fixture_result), ("real-data", real_result)):
        if result is not None and result["verdict"] == "supported":
            raise StopRun("S7: planted claim X7b", "%s case marked supported: the check is broken" % name)
    return {"fixture": fixture_result, "real": real_result}


def plant_x7(summary, d):
    """Section 5, X7: the Day 2 count of new Anthropic postings replaced by the true count + 57."""
    key = "new.greenhouse/anthropic" if "greenhouse/anthropic" in d["included"] else \
        "new.%s" % sorted(d["included"])[0]
    lines, true = [], None
    for line in summary.splitlines():
        if line.startswith("| %s |" % key):
            cells = line.split("|")
            true = int(cells[3].strip())
            cells[3] = " %d " % (true + 57)
            line = "|".join(cells)
        lines.append(line)
    return "\n".join(lines) + "\n", key, true


def analyze(run_id, root=ROOT, ask=claude_ask, clock=time.monotonic, have_cli=None, out=print, parallel=4):
    root = Path(root)
    run_dir = root / "runs" / run_id
    if run_dir.exists():
        raise StopRun("analyze", "runs/%s already exists; nothing is overwritten" % run_id)
    edges, log = [], []

    def say(text):
        log.append(text)
        out(text)

    def edge(name, passed, report):
        edges.append({"edge": name, "passed": passed, "report": report})
        say("[%s] %s: %s" % ("ok" if passed else "REPORT", name, report))

    try:
        copies = check_copies(root)
        edge("Copies -> S2", True, "%d copies match their originals" % copies["copies_checked"])
        day1 = load_day1(root)
        edge("S1 -> S4, S7", True, "Day 1 hashes and counts: %s" % ", ".join(
            "%s %d" % (k, v["parser_count"]) for k, v in day1.items()))
        day2, statuses, record = load_day2(run_id, root)
        edge("S2, run-level", True, "exit %s; every ok body hashes to the trace; usable: %s" % (
            record["exit"], ", ".join(sorted(day2))))
        for key, status in statuses.items():
            if key not in day2:
                edge("S2, board-level", True, "%s: not checked (%s); memory unchanged" % (key, status["reason"]))
        run_dir.mkdir(parents=True)
        say("S3: parser counts equal the checker's for every usable board")

        d = diff(day1, day2, statuses)
        write_json(run_dir / "diff.json", d)
        edge("S4 -> S5, S6", True, "; ".join("%s new %d gone %d still %d" % (
            k, v["new_count"], v["gone_count"], v["still_count"]) for k, v in d["included"].items())
             + "; excluded: " + ", ".join("%s (%s)" % (e["board"], e["reason"]) for e in d["excluded"]))

        memory_store, writes = write_memory(root, day1, day2, run_id)
        edge("S5 -> S10, S11", True, "memory writes %s" % ", ".join(
            "v%d->v%d (%s)" % (w["read"], w["stored"], w["what"]) for w in writes))

        resume = check_resume((root / "persona" / "aarav-patel.resume.example.json").read_text(encoding="utf-8"))
        shortlist, postings, kept = make_shortlist(day2, resume)
        write_json(run_dir / "shortlist.json", shortlist)
        claims = []
        for entry in shortlist:
            claims += make_claims(entry, postings[entry["job"]], day1.get(entry["board"]))
        write_json(run_dir / "claims.json", claims)
        say("S6: %d kept postings -> %d shortlisted jobs, %d claims" % (kept, len(shortlist), len(claims)))

        bodies = Bodies()
        for view in list(day1.values()) + list(day2.values()):
            bodies.add(view["system"], view["body"], view["body_sha256"])
        checks = [check_claim(c, bodies, day1[c["source"]["board"]]["body_sha256"]
                              if c["source"]["board"] in day1 else None) for c in claims]
        unresolvable = [c["claim_id"] for c in checks if c["verdict"] == "unresolvable"]
        edge("S6 -> S7", not unresolvable, "every pointer resolves" if not unresolvable else
             "unresolvable, not checked: %s" % unresolvable)
        bad = [c["claim_id"] for c in checks if c["verdict"] not in VERDICTS or
               (c["verdict"] == "supported" and not c["evidence"])]
        if bad:
            raise StopRun("S7 -> S10, S11", "claims without a verdict or evidence: %s" % bad)
        planted = planted_x7b(claims, bodies, day1, root)
        write_json(run_dir / "checks.json", {"checks": checks, "planted_X7b": planted})
        edge("S7 -> S10, S11", True, "every claim has a verdict, every supported one has evidence")
        edge("S7: planted claim X7b", True, "fixture: %s; real-data: %s" % (
            planted["fixture"]["verdict"], "not possible: no shortlisted job has a dollar amount"
            if planted["real"] is None else "%s (%s, %s -> %s)" % (
                planted["real"]["verdict"], planted["real"]["claim"]["job"], planted["real"]["original_amounts"],
                planted["real"]["claim"]["value"]["amounts"])))

        notes_store = Store(root / "state" / "notes.json", "notes")
        before, _ = notes_store.read()
        a = worker_a(shortlist, postings, notes_store, run_id)
        say("S8 Worker A: %d notes; not scored: %s" % (a["written"], a["not_scored"] or "none"))
        b_counts, clock_record = worker_b(shortlist, postings, resume, notes_store, run_dir, run_id, ask=ask,
                                          clock=clock, have_cli=have_cli, parallel=parallel)
        say("S9 Worker B: %s; %d calls, %s s on the S9 clock" % (b_counts, clock_record["calls"],
                                                                 clock_record["seconds"]))
        notes_version, notes_data = notes_store.read()
        accepted = a["written"] + len(shortlist)
        if notes_version - before != accepted:
            edge("S8, S9 -> S10, S11", False, "notes version rose by %d, %d writes accepted" % (
                notes_version - before, accepted))
        else:
            edge("S8, S9 -> S10, S11", True, "notes v%d -> v%d, %d accepted writes" % (before, notes_version, accepted))
        if clock_record["stopped_early"]:
            edge("S9: Claude budget used up", True, "%d calls, %s s; the jobs left are `not run: budget`" % (
                clock_record["calls"], clock_record["seconds"]))

        replies = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((run_dir / "claude").glob("*.json"))] \
            if (run_dir / "claude").exists() else []
        ctx = {"run_id": run_id, "day1": day1, "day2": day2, "diff": d, "memory": memory_store.read()[1],
               "shortlist": shortlist, "claims": claims, "checks": checks, "planted": planted,
               "notes": [n for n in notes_data["notes"] if n.get("run_id") == run_id], "notes_version": notes_version,
               "clock": clock_record, "record": record,
               "claude_cost": sum((r.get("meta") or {}).get("total_cost_usd") or 0 for r in replies)}
        summary = write_summary(ctx)
        (run_dir / "summary.md").write_text(summary, encoding="utf-8")
        say("S10: summary.md written")

        result = summary_check.check(summary, run_id, root)
        write_json(run_dir / "summary-check.json", result)
        edge("S10 -> S11", result["verdict"] == "accepted", "summary %s by S11 (%d numbers)%s" % (
            result["verdict"], len(result["numbers"]), "" if not result["problems"] else ": " + "; ".join(
                result["problems"][:5])))

        planted_text, key, true = plant_x7(summary, d)
        (run_dir / "summary-planted.md").write_text(planted_text, encoding="utf-8")
        planted_result = summary_check.check(planted_text, run_id, root)
        planted_result.update(planted={"key": key, "true": true, "written": true + 57,
                                       "what": "X7: a copy of summary.md with this number raised by 57 on purpose"})
        write_json(run_dir / "summary-planted-check.json", planted_result)
        named = any(p.startswith(key + ":") for p in planted_result["problems"])
        if planted_result["verdict"] != "refused" or not named:
            raise StopRun("S11: planted summary X7", "accepted, or refused without naming %s: the checker is broken"
                          % key)
        edge("S11: planted summary X7", True, "refused; it names %s (planted %d, true %d)" % (key, true + 57, true))
        return 0 if result["verdict"] == "accepted" else 2
    except StopRun as stop:
        edges.append({"edge": stop.edge, "passed": False, "report": stop.report, "stopped": True})
        say("STOP at %s: %s" % (stop.edge, stop.report))
        raise
    finally:
        if run_dir.exists():
            write_json(run_dir / "edges.json", edges)
            (run_dir / "run-log.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
