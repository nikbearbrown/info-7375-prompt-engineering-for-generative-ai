"""One JS4 search run, steps S0-S12 of PLAN.md v2.

    python -m earlybird.agent run --mode seeded --day 2026-11-01 --label seeded-2026-11-01
    python -m earlybird.agent run --mode live   --day 2026-12-05 --label live-2026-12-05

Memory is written only at S11, only if S10 said PASS about THIS summary and THIS candidate (hash-bound), and only if
the file is still at the version S1 read. Everything before S11 is read-only apart from raw responses, notes and reports.
"""
import argparse
import copy
import hashlib
import json
import threading
import time
from datetime import date
from pathlib import Path

from . import Refused, boards as boardmod, gate, liveness, memdiff, plan, summary as summarymod, verify, workers
from .policy import Policy
from .resume import load_resume
from .store import StaleWrite, Store
from . import tools as tools_mod
from .tools import Tools, Trace

MEMORY_SCHEMA = "earlybird-memory/1"
NOTES_SCHEMA = "earlybird-notes/1"
PRECEDENCE = ["error", "stale-write-rejected", "verify-failed", "budget-exhausted", "incomplete", "finished"]
EXIT_CODES = {"finished": 0, "incomplete": 1, "error": 2, "budget-exhausted": 3, "verify-failed": 4, "stale-write-rejected": 5}


class HashMismatch(Exception):
    """The verdict does not describe the summary and candidate that are about to be committed."""


def sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def commit_guard(verdict, summary, candidate):
    if verdict.get("result") != "PASS":
        raise HashMismatch("the verdict is not PASS")
    if verdict.get("summary_sha256") != sha(summary):
        raise HashMismatch("the summary changed after it was verified")
    if verdict.get("memory_next_sha256") != sha(candidate):
        raise HashMismatch("the memory candidate changed after it was verified")


def exit_status(flags):
    for e in PRECEDENCE:
        if e in flags:
            return e
    return "finished"


def _evidence_from_cache(d, board_list, cache):
    """A redo after a stale write never fetches again: cached lookups are reused, the rest is labelled budget-spent."""
    by_key = {b["key"]: b for b in board_list}
    out = []
    for key in sorted(d):
        for pid in sorted(d[key]["missing"]):
            out.append(cache.get((key, pid)) or {
                "board": key, "id": pid, "http": None, "url": None, "source": None, "raw_path": None,
                "evidence": "no-endpoint" if by_key.get(key, {}).get("platform") not in liveness.LOOKUP_URLS else "budget-spent"})
    return out


def run(root, mode, day, label, opener=None, sleep=time.sleep, tamper=None, tamper_retry=False, candidate_tamper=None,
        before_commit=None, max_requests=None, max_boards=None, max_lookups=None, max_seconds=None,
        boards_file="config/boards.json", resume_file="data/resume/rohan-desai.example.json", only=None):
    root = Path(root).resolve()
    res = {"label": label, "day": day, "mode": mode, "exit": None, "reason": None, "verdict": None, "first_verdict": None,
           "summary": None, "summary_retries": 0, "stale_retries": 0, "memory_version": None, "injection_hits": 0,
           "boards": {}, "evidence": [], "notes": {}, "budget": None, "plan_order": []}
    flags, reasons = set(), []
    tools = trace = budget = None
    board_states, core = {}, None
    try:
        policy = Policy(root)
        limits = {k: v for k, v in (("boards", max_boards), ("requests", max_requests), ("seconds", max_seconds),
                                    ("lookups", max_lookups)) if v is not None}
        budget = gate.Budget(**limits)
        trace = Trace(budget)
        tools = Tools(policy, budget, trace, day, replay=(mode == "seeded"), opener=opener or tools_mod.open_no_redirect, sleep=sleep)

        # S0 plan-check
        pc = plan.load_and_check(root)
        if pc["errors"]:
            raise Refused("plan check failed: " + "; ".join(pc["errors"]))
        res["plan_order"] = pc["order"]
        trace.record(None, "plan", order=pc["order"], worst_case_requests=pc["worst_case_requests"])
        resume = load_resume(policy.check_read(resume_file))
        board_list = boardmod.load(tools.read_text(boards_file))
        if only:
            board_list = [b for b in board_list if b["key"] in only.split(",")]

        # S1 read-memory
        mem_path, notes_path = policy.check_write("data/state/memory.json"), policy.check_write("data/state/notes.json")
        mem_store = Store(mem_path, MEMORY_SCHEMA, {"boards": {}})
        notes_store = Store(notes_path, NOTES_SCHEMA, {"entries": []})
        N, mem = mem_store.read()
        trace.record(None, "memory-read", version=N)

        # S2 fetch, S3 parse
        for i, b in enumerate(board_list):
            key = b["key"]
            trace.record(key, "decide", detail=f"board {i + 1}/{len(board_list)}: fetch {b['platform']} listing")
            budget.start_board(key)
            obs = tools.fetch(key, boardmod.url(b), boardmod.raw_name(b))
            if obs["status"] != "ok":
                board_states[key] = {"status": "error", "postings": None, "raw_path": obs.get("raw_path"), "error": obs["error"]}
                continue
            try:
                postings = boardmod.parse(b["platform"], obs["body"])
            except boardmod.ShapeError as e:
                trace.record(key, "parse", result="error", error=str(e), raw_path=obs["raw_path"])
                board_states[key] = {"status": "error", "postings": None, "raw_path": obs["raw_path"],
                                     "error": f"bad response shape: {e}"}
                continue
            trace.record(key, "parse", result="ok", count=len(postings), raw_path=obs["raw_path"])
            board_states[key] = {"status": "ok", "postings": postings, "raw_path": obs["raw_path"], "error": None}

        lookup_cache = {}
        source_for = (lambda k: f"seeded:snapshot-{day} (replay) {board_states[k]['raw_path']}") if mode == "seeded" \
            else (lambda k: f"listing:{board_states[k]['raw_path']}")

        def compute_core(N, mem, allow_network):
            d0 = memdiff.diff(mem, board_states)
            if mode != "live":
                evidence = []
            elif allow_network:
                evidence = liveness.run(d0, board_list, tools, budget, trace, cache=lookup_cache, max_lookups=max_lookups)
            else:
                evidence = _evidence_from_cache(d0, board_list, lookup_cache)
            d = memdiff.apply_lookups(d0, evidence)
            trace.record(None, "diff", boards={k: {kk: (len(v) if isinstance(v, list) else v) for kk, v in info.items()}
                                               for k, info in d.items()})
            new_postings = []
            for key in sorted(d):
                ids = set(d[key]["new"])
                new_postings += [(key, p) for p in (board_states[key]["postings"] or []) if p["id"] in ids]

            outs, errors = {}, []

            def go(name, fn):
                try:
                    out = fn(new_postings, resume, label)
                    workers.write_notes(Store(notes_path, NOTES_SCHEMA, {"entries": []}), out["entries"])
                    outs[name] = out
                except Exception as e:   # reported below; a worker that dies must stop the run, not vanish
                    errors.append(e)

            ts = [threading.Thread(target=go, args=("A", workers.worker_a)), threading.Thread(target=go, args=("B", workers.worker_b))]
            [t.start() for t in ts]
            [t.join() for t in ts]
            if errors:
                raise errors[0]
            for name in "AB":
                trace.record(None, "worker", worker=name, counts=outs[name]["counts"], entries=len(outs[name]["entries"]))
            claims = summarymod.make_claims(d, evidence, board_states, N, outs["A"]["relevant"], outs["B"]["labels"])
            trace.record(None, "claims", claims=claims)
            return {"d": d, "evidence": evidence, "claims": claims, "a": outs["A"]["counts"], "b": outs["B"]["counts"]}

        def assemble(core, N, mem, from_trace, summary_tamper, cand_tamper):
            claims = summarymod.latest_claims_from_trace(trace.events) if from_trace else core["claims"]
            summary = summarymod.render(copy.deepcopy(claims), day, label)     # S8 / S8r
            if summary_tamper:
                summary = summary_tamper(summary)
            candidate = memdiff.build_candidate(mem, core["d"], core["evidence"], board_states, day, source_for)   # S9
            candidate["version"] = N + 1
            if cand_tamper:
                candidate = cand_tamper(candidate)
            notes = notes_store.read()[1]["entries"]
            verdict = verify.check(summary, mem, candidate, root, N + 1, notes, label)                          # S10
            verdict.update(summary_sha256=sha(summary), memory_next_sha256=sha(candidate))
            trace.record(None, "verify", result=verdict["result"], discrepancies=len(verdict["discrepancies"]))
            return {"summary": summary, "candidate": candidate, "verdict": verdict}

        core = compute_core(N, mem, allow_network=True)
        b = assemble(core, N, mem, False, tamper, candidate_tamper)
        res["first_verdict"] = b["verdict"]
        if b["verdict"]["result"] == "FAIL" and res["summary_retries"] < gate.SUMMARY_RETRIES:
            res["summary_retries"] += 1   # S8r: a different action, the summary is rebuilt from the trace, not re-sent
            b = assemble(core, N, mem, True, tamper if tamper_retry else None, None)
        res["summary"], res["verdict"] = b["summary"], b["verdict"]

        # S11 commit
        if b["verdict"]["result"] != "PASS":
            flags.add("verify-failed")
            reasons.append(f"{len(b['verdict']['discrepancies'])} discrepancies; memory not written")
        else:
            while True:
                if before_commit:
                    before_commit()
                try:
                    commit_guard(b["verdict"], b["summary"], b["candidate"])
                    res["memory_version"] = mem_store.write(N, {k: v for k, v in b["candidate"].items() if k != "version"})
                    trace.record(None, "commit", memory_version=res["memory_version"])
                    workers.mark_verified(notes_store, label)
                    break
                except StaleWrite as e:
                    trace.record(None, "stale-write", expected=e.expected, actual=e.actual)
                    if res["stale_retries"] >= gate.CAS_RETRIES:
                        flags.add("stale-write-rejected")
                        reasons.append(str(e))
                        break
                    res["stale_retries"] += 1    # re-read, redo S4-S10 on the cached fetches, commit once more
                    N, mem = mem_store.read()
                    core = compute_core(N, mem, allow_network=False)
                    b = assemble(core, N, mem, False, None, None)
                    res["summary"], res["verdict"] = b["summary"], b["verdict"]
                    if b["verdict"]["result"] != "PASS":
                        flags.add("verify-failed")
                        reasons.append("the redo after a stale write failed verification; memory not written")
                        break
        if any(s["status"] != "ok" for s in (core["d"] if core else {}).values()):
            flags.add("incomplete")
    except gate.BudgetExhausted as e:
        flags.add("budget-exhausted")
        reasons.append(str(e))
    except Refused as e:
        flags.add("error")
        reasons.append(f"refused: {e}")
    except Exception as e:   # unexpected: stop and hand it to a human
        flags.add("error")
        reasons.append(f"{type(e).__name__}: {e}")

    res["exit"], res["reason"] = exit_status(flags), "; ".join(reasons) or None
    if core:
        res["evidence"] = core["evidence"]
        res["injection_hits"] = core["a"]["injection_hits"]
        res["notes"] = {"A": core["a"], "B": core["b"]}
        for key, info in core["d"].items():
            st = board_states[key]
            res["boards"][key] = {"status": info["status"], "count": info["count"], "raw_path": st["raw_path"],
                                  "reason": info["suspect_reason"] or st.get("error"), "new": len(info["new"]),
                                  "missing": len(info["missing"]), "baseline": info["baseline"]}
    for key, st in board_states.items():
        res["boards"].setdefault(key, {"status": st["status"], "count": None, "raw_path": st["raw_path"], "reason": st.get("error")})
    res["budget"] = budget.snapshot() if budget else None
    if tools:
        trace.record(None, "exit", label=label, status=res["exit"], reason=res["reason"])
        tools.write_text(f"reports/{label}-trace.jsonl", trace.jsonl())
        tools.write_text(f"reports/{label}.json", json.dumps(res, indent=1, ensure_ascii=False, default=str))
        tools.write_text(f"reports/{label}.md", markdown(res))
    res["exit_code"] = EXIT_CODES[res["exit"]]
    return res


def markdown(r, max_sentences=120):
    seeded = "**SEEDED RUN: a replay of responses saved earlier, not a live fetch.** " if r["mode"] == "seeded" else ""
    v = r["verdict"] or {}
    lines = [f"# Early Bird JS4 run: {r['label']}", "",
             f"- {seeded}Board day: {r['day']} · mode: {r['mode']}",
             f"- **Exit: `{r['exit']}`**" + (f" ({r['reason']})" if r["reason"] else ""),
             f"- Verdict: {v.get('result', 'not reached')} · summary retries {r['summary_retries']} · stale-write retries {r['stale_retries']}"
             f" · memory version written: {r['memory_version']}",
             f"- Budget used: {r['budget']}", f"- Postings with instruction-like text (counted, never obeyed): {r['injection_hits']}", "",
             "| Board | Status | Postings | New | Missing | Note |", "|---|---|---|---|---|---|"]
    for key, b in sorted(r["boards"].items()):
        lines.append(f"| {key} | {b['status']} | {b['count'] if b['count'] is not None else '-'} | {b.get('new', '-')} | "
                     f"{b.get('missing', '-')} | {b['reason'] or ''} |")
    if r["first_verdict"] and r["first_verdict"]["result"] == "FAIL":
        lines += ["", "## First verdict: FAIL", ""] + [f"- {d}" for d in r["first_verdict"]["discrepancies"][:40]]
    if v.get("result") == "FAIL":
        lines += ["", "## Final verdict: FAIL", ""] + [f"- {d}" for d in v["discrepancies"][:40]]
    if r["summary"]:
        lines += ["", "## Summary (one sentence per claim; each claim is checked against the raw files)", ""]
        sentences = r["summary"]["text"]
        lines += [f"- {t['sentence']}" for t in sentences[:max_sentences]]
        if len(sentences) > max_sentences:
            lines.append(f"- ... {len(sentences) - max_sentences} more in `reports/{r['label']}.json`")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="earlybird.agent")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--mode", choices=["seeded", "live"], required=True)
    r.add_argument("--day", default=None, help="YYYY-MM-DD; live defaults to today, seeded requires it")
    r.add_argument("--label", required=True)
    r.add_argument("--only")
    r.add_argument("--max-requests", type=int)
    r.add_argument("--max-lookups", type=int)
    a = ap.parse_args(argv)
    if a.mode == "seeded" and not a.day:
        ap.error("--mode seeded needs --day (the saved day to replay)")
    day = a.day or date.today().isoformat()
    root = Path(__file__).resolve().parent.parent
    res = run(root, a.mode, day, a.label, only=a.only, max_requests=a.max_requests, max_lookups=a.max_lookups)
    for key, b in sorted(res["boards"].items()):
        print(f"  {key:26} {b['status']:8} " + (f"{b['count']:5} postings" if b["count"] is not None else "    -"))
    v = res["verdict"] or {}
    print(f"{a.label}: exit {res['exit']}" + (f" ({res['reason']})" if res["reason"] else "")
          + f" | verdict {v.get('result', '-')} | memory version {res['memory_version']} | budget {res['budget']}")
    return res["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
