"""One watch run in PLAN.md v2's order: S1 (only if memory is missing), S0, S2, S3, S5 and S6 (in parallel), S4, S7,
S8, S9. Every step writes its evidence under runs/<run>/ and a line per event to runs/<run>/trace.jsonl."""
from __future__ import annotations

import gzip
import hashlib
import json
import random
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from . import checks, claude_cli, collect, judge, liveness, memory, notes, policy
from . import filter as flt
from .sheet import readable_text
from .store import StaleWrite, Store

MEMORY, NOTES = "state/memory.json", "notes/notes.json"
EXTRACT_KEYS = {"location", "remote", "sponsorship", "pay"}


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def jload(path):
    return json.loads(policy.check_read(path).read_text(encoding="utf-8"))


class Run:
    def __init__(self, run_id: str, budgets: dict):
        self.id, self.budgets = run_id, budgets
        self.dir = policy.ROOT / "runs" / run_id
        self.claude_calls = 0
        self._lock = threading.Lock()

    def log(self, step: str, event: str, **kw):
        with self._lock:
            path = policy.check_write(self.dir / "trace.jsonl")
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps({"t": now(), "step": step, "event": event, **kw}, ensure_ascii=False) + "\n")

    def save(self, name: str, obj) -> None:
        body = obj if isinstance(obj, (bytes, bytearray)) else (
            "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in obj) if isinstance(obj, list)
            else json.dumps(obj, indent=1, ensure_ascii=False) + "\n").encode("utf-8")
        policy.write_bytes(self.dir / name, body)

    def claude(self, prompt: str, tag: str):
        """One budgeted, isolated Claude call; stdout saved unmodified. Returns stdout bytes, or None if over budget."""
        with self._lock:
            if self.claude_calls >= self.budgets["claude_calls_per_run"]:
                return None
            self.claude_calls += 1
        _, out, err, code = claude_cli.run(prompt, [])
        policy.write_bytes(self.dir / "raw" / "claude" / f"{tag}.json", out)
        return out


# --- S1, S0 -----------------------------------------------------------------------------------------------------

def s1(run: Run) -> None:
    store = Store(MEMORY)
    v, _ = store.read()
    if v > 0:
        run.log("S1", "skipped", reason=f"memory exists at v{v}")
        return
    new = store.write(memory.build_v1(), 0, "S1:build-from-JS3-day-1")
    run.log("S1", "done", memory_version=new)


def s0(run: Run) -> dict:
    try:
        st = subprocess.run([claude_cli.claude_bin(), "auth", "status"], capture_output=True, timeout=60)
        logged_in = bool(json.loads(st.stdout.decode("utf-8")).get("loggedIn"))
    except Exception as e:                                               # noqa: BLE001
        logged_in, st = False, None
        run.log("S0", "auth_status_error", error=str(e))
    v, _ = Store(MEMORY).read()
    pre = {"run": run.id, "at": now(), "budgets": run.budgets, "claude_logged_in": logged_in,
           "memory_version": v, "memory_ok": isinstance(v, int) and v >= 1,
           "requests_needed_by_S2_estimate": "1 + 1 + 1 + one per Canva posting"}
    run.save("preflight.json", pre)
    run.log("S0", "done", **{k: pre[k] for k in ("claude_logged_in", "memory_version", "memory_ok")})
    if not pre["memory_ok"]:
        raise SystemExit("S0: memory is not at a valid version; refusing to run (PLAN §2 condition 3)")
    return pre


# --- S2, S3 -----------------------------------------------------------------------------------------------------

def s2(run: Run) -> tuple[dict, list[dict]]:
    cfg = jload("config/sources.json")
    cfg["budget"] = {"requests": run.budgets["requests_per_run"], "seconds": run.budgets["seconds_per_run"]}
    summary = collect.collect(cfg, policy.ROOT / "data" / "collections", run_id=run.id)
    d = policy.ROOT / "data" / "collections" / run.id
    lines = gzip.decompress((d / "postings.jsonl.gz").read_bytes())
    edge = {"summary_exists": (d / "summary.json").exists(),
            "postings_sha256_matches": hashlib.sha256(lines).hexdigest() == summary["postings_sha256"],
            "exit_allowed": summary["exit"] in ("finished", "budget-exhausted")}
    run.log("S2", "done", exit=summary["exit"], requests_used=summary["requests_used"], edge_S2_S3=edge)
    if not all(edge.values()):
        raise SystemExit(f"S2 -> S3 edge failed: {edge}")
    return summary, collect.load_postings(d)


def s3(run: Run, summary: dict, postings: list[dict]) -> tuple[dict, int, dict]:
    v, mem = Store(MEMORY).read()
    d = memory.diff(mem, v, summary, postings)
    run.save("diff.json", d)
    run.log("S3", "done", base_version=v, counts={b: x.get("counts") for b, x in d["boards"].items()})
    return d, v, mem


# --- S5, S6: the two workers ------------------------------------------------------------------------------------

def s5(run: Run, cfg: dict, new: list[dict]) -> dict:
    rows, out = [], []
    for p in new:
        r = flt.evaluate(cfg, p)
        reason = (f"score {r['score']} (keep line {cfg['keep_threshold']})" if r["score"] is not None
                  else "; ".join(r["reasons"]))
        rows.append({"key": memory.key(p), "verdict": r["verdict"], "reasons": r["reasons"], "score": r["score"]})
        out.append({"key": memory.key(p), "verdict": r["verdict"], "reason": reason[:notes.MAX_REASON]})
    run.save("worker_a_rules.jsonl", rows)
    res = notes.append(Store(NOTES), "rules", run.id, out)
    run.log("S5", "done", scored=len(out), notes_write=res)
    return {r["key"]: r for r in rows}


def s6(run: Run, cfg: dict, new: list[dict], pre: dict) -> dict | None:
    if not pre["claude_logged_in"]:
        run.log("S6", "not_run", reason="Claude CLI not logged in at S0 (PLAN §4); no output invented")
        return None
    persona = jload("data/persona_resume.json")
    template = policy.check_read("prompts/judge_v1.md").read_text(encoding="utf-8")
    with_text = [p for p in new if p.get("text")]

    def one(p):
        prompt = judge.fill(template, persona, p, judge.requirements_text(cfg, p))
        reasons = []
        for attempt in ("", "_retry1"):
            out = run.claude(prompt, f"judge-{p['board']}-{p['id']}{attempt}")
            if out is None:
                return {"key": memory.key(p), "verdict": None, "status": "not_run_budget"}
            ans, why = judge.validate(out)
            if ans:
                return {"key": memory.key(p), "verdict": ans["verdict"], "status": "ok",
                        "justification": ans["justification"]}
            reasons.append(why)
        return {"key": memory.key(p), "verdict": "invalid_output", "status": "invalid_output", "reasons": reasons}

    with ThreadPoolExecutor(max_workers=4) as ex:
        rows = list(ex.map(one, with_text))
    run.save("worker_b_claude.jsonl", rows)
    out = [{"key": r["key"], "verdict": r["verdict"], "reason": (r.get("justification") or "; ".join(r.get("reasons", [])))[:notes.MAX_REASON]}
           for r in rows if r["verdict"]]
    res = notes.append(Store(NOTES), "claude", run.id, out)
    run.log("S6", "done", scored=len(out), skipped_no_text=len(new) - len(with_text), notes_write=res,
            claude_calls_so_far=run.claude_calls)
    return {r["key"]: r for r in rows}


# --- S4 ---------------------------------------------------------------------------------------------------------

def s4(run: Run, d: dict, summary: dict, today: list[dict], day1: list[dict], a: dict, b: dict | None,
       cfg: dict) -> dict:
    today_by = {memory.key(p): p for p in today}
    day1_by = {memory.key(p): p for p in day1}
    # JS5 fix (Siddi approved 2026-12-13 after the day-3 run crashed on stripe:8421102): a remembered posting first
    # seen on day 2 is in neither today's nor day 1's collection, so its lookup is built from the memory record.
    mem_posts = jload(MEMORY)["postings"]
    systems = {bx["board"]: bx["system"] for bx in summary["boards"]}

    def posting(k):
        p = today_by.get(k) or day1_by.get(k)
        if p is None:
            r = mem_posts[k]
            p = {"board": r["board"], "id": r["id"], "system": systems[r["board"]], "title": r["title"],
                 "location": {"name": r.get("location") or "", "country": None, "remote": None, "other": []}}
        return p

    complete = {bn for bn, x in d["boards"].items() if x["status"] == "diffed"}
    on_list = {}
    for k in set(today_by) | set(day1_by) | set(mem_posts):
        bn = k.split(":", 1)[0]
        on_list[k] = (k in today_by) if bn in complete else None
    new_keys = [k for bx in d["boards"].values() for k in bx.get("new", [])]
    selected_new = [k for k in new_keys if a.get(k, {}).get("verdict") == "keep"
                    or (b or {}).get(k, {}).get("verdict") == "relevant"]
    day1_kept = sorted(memory.key(p) for p in day1 if flt.evaluate(cfg, p)["verdict"] == "keep")
    left = min(run.budgets["s4_lookups_max"], run.budgets["requests_per_run"] - summary["requests_used"])
    needs_request = lambda k: liveness.lookup_url(posting(k)["system"], k.split(":")[0], k.split(":", 1)[1]) is not None  # noqa: E731
    first = list(dict.fromkeys(selected_new + day1_kept))
    room = max(0, left - sum(1 for k in first if needs_request(k)))
    not_listed = sorted(k for bn in ("stripe", "Canva") for k in d["boards"].get(bn, {}).get("not_listed", []))
    sample = random.Random(7377).sample(not_listed, min(room, len(not_listed)))
    order = list(dict.fromkeys(first + sample))
    roles = {k: [r for r, s in (("selected_new", selected_new), ("day1_kept", day1_kept), ("not_listed_sample", sample))
                 if k in s] for k in order}
    recs = liveness.check([posting(k) for k in order], on_list, run.dir,
                          liveness.Budget(left))
    for r in recs:
        r["roles"] = roles[r["key"]]
    run.save("checks/liveness.jsonl", recs)
    counts = {}
    for r in recs:
        counts[r["verdict"]] = counts.get(r["verdict"], 0) + 1
    run.log("S4", "done", lookups_allowed=left, checked=len(recs), verdicts=counts,
            selected_new=len(selected_new), day1_kept=len(day1_kept), not_listed_sample=len(sample))
    return {r["key"]: r for r in recs}


# --- S7, S8 -----------------------------------------------------------------------------------------------------

def extract(run: Run, p: dict) -> tuple[dict | None, str | None]:
    t = policy.check_read("prompts/extract_v1.md").read_text(encoding="utf-8").split("---", 2)[2].lstrip("\n")
    text = readable_text(p)[:12000]
    prompt = t.replace("{{title}}", p["title"]).replace("{{text}}", text)
    why = None
    for attempt in ("", "_retry1"):
        out = run.claude(prompt, f"extract-{p['board']}-{p['id']}{attempt}")
        if out is None:
            return None, "claude budget exhausted"
        result, why = claude_cli.envelope_result(out)
        if result is None:
            continue
        try:
            obj = json.loads(result)
        except ValueError:
            why = "result is not exactly one JSON object"
            continue
        if isinstance(obj, dict) and set(obj) == EXTRACT_KEYS:
            return obj, None
        why = f"keys are not exactly {sorted(EXTRACT_KEYS)}"
    return None, why


def s7_s8(run: Run, d: dict, base_version: int, summary: dict, today: list[dict], day1: list[dict], a: dict,
          b: dict | None, live: dict) -> tuple[list[dict], dict]:
    today_by = {memory.key(p): p for p in today}
    new_keys = [k for bx in d["boards"].values() for k in bx.get("new", [])]
    selected = [k for k in new_keys if a.get(k, {}).get("verdict") == "keep"
                or (b or {}).get(k, {}).get("verdict") == "relevant"]
    claims, results = [], []
    mem_v = policy.ROOT / "state" / "versions" / "memory" / f"v{base_version}.json"
    coll = policy.ROOT / "data" / "collections" / run.id
    for k in selected:
        p = today_by[k]
        board = p["board"]
        claims.append({"key": k, "type": "live", "value": "live", "produced_by": "code: today's board list (S2)"})
        claims.append({"key": k, "type": "new", "value": True, "produced_by": "code: S3 diff"})
        ex, why = extract(run, p) if p.get("text") else (None, "no text collected")
        if ex is None:
            claims.append({"key": k, "type": "extraction", "value": None, "produced_by": "claude extract_v1",
                           "withdrawn": why})
        else:
            for t in ("location", "remote", "sponsorship", "pay"):
                claims.append({"key": k, "type": t, "value": ex[t], "produced_by": "claude extract_v1"})
        results.append({"key": k, **checks.check_live(k, live)})
        results.append({"key": k, **checks.check_new(k, coll / "raw" / f"{board}-list.json.gz", mem_v)})
        if ex is not None:
            results.append({"key": k, **checks.check_location(ex["location"], p)})
            results.append({"key": k, **checks.check_remote(ex["remote"], p)})
            results.append({"key": k, **checks.check_sponsorship(ex["sponsorship"], p)})
            results.append({"key": k, **checks.check_pay(ex["pay"], p)})
    # memory's own claim about its day-1 shortlist: "these are live" (as of Nov 26), checked today
    for k, rec in live.items():
        if "day1_kept" in rec.get("roles", []):
            claims.append({"key": k, "type": "live", "value": "live (memory, as of 2026-11-26)",
                           "produced_by": "memory v1: listed on the Nov 26 board list"})
            results.append({"key": k, "memory_claim": True, **checks.check_live(k, live)})
    run.save("claims.jsonl", claims)
    run.save("checks/claims.jsonl", results)
    # the report's numbers, and the same numbers recounted from raw files, the frozen memory version and the notes
    rep = report_numbers(d, a, b, live)
    rec = recount(run, base_version, live)
    sum_checks = checks.check_summary(rep, rec)
    planted = dict(rep, new_postings=99)
    planted_checks = checks.check_summary(planted, rec)
    run.save("checks/summary.jsonl", sum_checks)
    run.save("checks/planted_error.jsonl", [{"label": "PLANTED: the report's new_postings changed to 99 on purpose",
                                             "planted_summary": planted}] + planted_checks)
    caught = any(c["result"] == "FAIL" and c["claim"] == "summary.new_postings" for c in planted_checks)
    run.log("S7", "done", claims=len(claims), selected_new=len(selected))
    run.log("S8", "done", claim_checks={x: sum(1 for r in results if r["result"] == x) for x in ("pass", "FAIL", "not applicable")},
            summary_all_pass=all(c["result"] == "pass" for c in sum_checks), planted_caught=caught,
            claude_calls=run.claude_calls)
    if not caught:
        raise SystemExit("S8: the planted error was NOT caught; stopping before S9")
    return results, rep


def report_numbers(d: dict, a: dict, b: dict | None, live: dict) -> dict:
    out = {"new_postings": sum(x["counts"]["new"] for x in d["boards"].values() if "counts" in x),
           "not_listed": sum(x["counts"]["not_listed"] for x in d["boards"].values() if "counts" in x),
           "still_listed": sum(x["counts"]["still_listed"] for x in d["boards"].values() if "counts" in x),
           "rules_keep": sum(1 for r in a.values() if r["verdict"] == "keep"),
           "claude_relevant": sum(1 for r in (b or {}).values() if r["verdict"] == "relevant")}
    for v in ("live", "gone", "conflicting", "unknown"):
        out[f"lookup_{v}"] = sum(1 for r in live.values() if r["verdict"] == v)
    return out


def recount(run: Run, base_version: int, live: dict) -> dict:
    """An independent recount: raw board-list responses + the frozen memory version + notes.json + liveness.jsonl."""
    mem = json.loads((policy.ROOT / "state" / "versions" / "memory" / f"v{base_version}.json").read_text(encoding="utf-8"))
    coll = policy.ROOT / "data" / "collections" / run.id
    summ = json.loads((coll / "summary.json").read_text(encoding="utf-8"))
    new = not_listed = still = 0
    for b in summ["boards"]:
        if b["status"] != "ok":
            continue
        body = json.loads(gzip.decompress((coll / "raw" / f"{b['board']}-list.json.gz").read_bytes()).decode("utf-8"))
        ids = {f"{b['board']}:{j['id']}" for j in (body.get("jobs") or body.get("content") or [])}
        remembered = {k for k, v in mem["postings"].items() if v["board"] == b["board"]}
        on_board = {k for k in remembered if mem["postings"][k].get("on_list", mem["postings"][k]["status"] in memory.ON_BOARD)}
        new += len(ids - remembered)
        still += len(ids & on_board)
        not_listed += len(on_board - ids)
    _, nd = Store(NOTES).read()
    mine = [n for n in nd.get("notes", []) if n.get("run") == run.id]
    lv = [json.loads(x) for x in (run.dir / "checks" / "liveness.jsonl").read_text(encoding="utf-8").splitlines() if x]
    out = {"new_postings": new, "not_listed": not_listed, "still_listed": still,
           "rules_keep": sum(1 for n in mine if n["worker"] == "rules" and n["verdict"] == "keep"),
           "claude_relevant": sum(1 for n in mine if n["worker"] == "claude" and n["verdict"] == "relevant")}
    for v in ("live", "gone", "conflicting", "unknown"):
        out[f"lookup_{v}"] = sum(1 for r in lv if r["verdict"] == v)
    return out


# --- S9 ---------------------------------------------------------------------------------------------------------

def next_memory(mem: dict, d: dict, run_id: str, summary: dict, today: list[dict], live: dict) -> dict:
    at = summary["finished_at"]
    today_by = {memory.key(p): p for p in today}
    posts = json.loads(json.dumps(mem["postings"]))
    for bn, x in d["boards"].items():
        if x["status"] != "diffed":
            for k in x["remembered_undecided"]:
                posts[k].update(status="unknown", on_list=None, status_basis=f"board {bn} not complete in {run_id}",
                                status_as_of={"run": run_id, "at": at})
            continue
        sysname = next(b["system"] for b in summary["boards"] if b["board"] == bn)
        listed = memory.source_label(bn, sysname, run_id, at, "live collection")
        for k in x["new"] + x["still_listed"] + x["reappeared"]:
            p = today_by[k]
            e = posts.get(k) or {"board": bn, "id": p["id"], "first_seen": listed}
            e.update(title=p["title"], location=p["location"].get("name") or "", last_listed=listed, on_list=True,
                     status="listed", status_basis="on the board list; no per-posting lookup was made",
                     status_as_of={"run": run_id, "at": at})
            posts[k] = e
        for k in x["not_listed"]:
            posts[k].update(on_list=False, status="not_listed",
                            status_basis="absent from the complete board list; no per-posting lookup was made",
                            status_as_of={"run": run_id, "at": at})
    for k, r in live.items():
        if k in posts:
            basis = {"live": "board list and per-posting lookup agree", "gone": "absent from the list and the lookup says not found",
                     "conflicting": r.get("reason"), "unknown": r.get("reason")}[r["verdict"]]
            posts[k].update(status=r["verdict"], status_basis=basis,
                            live_check={"run": run_id, "at": r["at"], "url": r.get("url"), "http_status": r.get("http_status"),
                                        "lookup": r.get("lookup"), "raw": r.get("raw")})
    runs = mem["runs"] + [{"run": run_id, "role": "day 2: live collection", "postings_sha256": summary["postings_sha256"]}]
    return {"schema": memory.SCHEMA, "postings": posts, "runs": runs}


def s9(run: Run, d: dict, base_version: int, summary: dict, today: list[dict], live: dict) -> int:
    store = Store(MEMORY)
    _, mem = store.read()
    for attempt in (1, 2):
        try:
            v = store.write(next_memory(mem, d, run.id, summary, today, live), base_version, f"S9@{run.id}")
            run.log("S9", "memory_written", version=v, attempt=attempt)
            return v
        except StaleWrite as e:
            run.log("S9", "stale_write_rejected", attempt=attempt, error=str(e))
            if attempt == 2:
                raise SystemExit("S9: second stale write; stopping (PLAN §4)")
            base_version, mem = store.read()                   # re-read and recompute from the raw files
            d = memory.diff(mem, base_version, summary, today)
    raise AssertionError


def main(run_id: str | None = None) -> dict:
    budgets = jload("config/budgets.json")
    run = Run(run_id or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ"), budgets)
    run.log("run", "start", plan="PLAN.md v2", budgets=budgets)
    cfg = jload(flt.CONFIG)
    # Review finding 5 (D22): read the day-1 collection before any board request or Claude call, so a missing file
    # stops the run before it writes notes for a run that cannot finish.
    day1 = collect.load_postings(memory.DAY1_DIR)
    s1(run)
    pre = s0(run)
    summary, today = s2(run)
    d, base, mem = s3(run, summary, today)
    new_keys = {k for bx in d["boards"].values() for k in bx.get("new", [])}
    new = [p for p in today if memory.key(p) in new_keys]
    results = {}
    ta = threading.Thread(target=lambda: results.__setitem__("a", s5(run, cfg, new)))
    tb = threading.Thread(target=lambda: results.__setitem__("b", s6(run, cfg, new, pre)))
    ta.start(); tb.start(); ta.join(); tb.join()                                        # noqa: E702
    live = s4(run, d, summary, today, day1, results["a"], results["b"], cfg)
    claim_results, numbers = s7_s8(run, d, base, summary, today, day1, results["a"], results["b"], live)
    v = s9(run, d, base, summary, today, live)
    out = {"run": run.id, "memory_version": v, "numbers": numbers, "claude_calls": run.claude_calls,
           "requests_used_S2": summary["requests_used"]}
    run.save("summary.json", out)
    run.log("run", "end", **out)
    return out
