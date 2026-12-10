"""One run of the agent, in PLAN v1.3 order: S1 -> S1b -> S2 (replay pending, then read) -> S3 (workers A || B) -> S4 (+ edge check)
   -> S5 -> S6 -> S7 -> S8 -> S9 -> S11 (recount from saved files) -> S10.
  python3 -m js4.run --run day2            (live)
Outputs: data/<run>/, out/<run>/ (diff, live checks, shortlist, claims, verification, digest, report), state/seen.json v+1."""
import argparse, gzip, json, random, sys
from pathlib import Path
from js4.policy import Policy
from js4.memory import Store, StaleWrite, now
from js4.merge import merge
from js4.diff import board_gate, compute_diff, board_of, check_edges
from js4 import liveness, verify, claims, workers, recount, pending
from js4.filter import load_filter, evaluate

ROOT = Path(__file__).resolve().parent.parent


def jw(pol, path, obj):
    p = pol.check_write(ROOT / path); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, ensure_ascii=False)); return p


def s5_ids(preflight_ok, preflight_why, pick, ctrl):
    """v1.3 §12.3: if S1b failed, S5 checks nothing (and so no id changes status from a direct GET)."""
    if not preflight_ok: return [], f"S5 skipped: pre-flight failed ({preflight_why})"
    return pick + ctrl, "ok"


def s7_skip_reason(short, no_claude, claude_available):
    if not short: return "0 shortlisted: S7 and S8 skipped (PLAN 2.3)"
    if no_claude: return "--no-claude: S7 and S8 skipped"
    if not claude_available: return "claude is not on PATH: S7 and S8 skipped, memory is still written (PLAN 2.4)"
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--run", required=True); ap.add_argument("--no-claude", action="store_true")
    a = ap.parse_args(argv); run = a.run; pol = Policy(ROOT); log = []
    say = lambda s: (print(s, flush=True), log.append(s))

    # S1 config
    bud = json.loads((ROOT / "budgets.json").read_text())
    boards = json.loads((ROOT / "boards.json").read_text())["boards"]
    say(f"[S1] {now()} budgets {bud}")
    # S1b pre-flight (PLAN v1.1 10.1)
    ok, why = liveness.preflight(pol, ["greenhouse:x:1", "lever:x:abc"])
    say(f"[S1b] per-posting URLs allowed by policy: {ok} ({why})")
    # S2 read memory
    st = Store(ROOT / "state/seen.json")
    replayed = pending.replay(st, ROOT / "state/pending", f"js4.run {run}")
    say(f"[S2] pending deltas replayed first: {replayed or 'none'}")
    snap = st.read()
    say(f"[S2] memory version {snap.version}, {len(snap.data)} postings, sha256 {snap.sha256[:12]}")
    if snap.version == 0: say("[S2] memory is empty: run `python3 -m js4.seed` first"); return 1
    # S3 two workers (separate processes); they also write state/notes.json through the revision rule
    say("[S3] starting workers A (Greenhouse) and B (Lever)")
    rc = workers.main(["--run", run])
    summary, today = {}, {}
    for w in ("A", "B"):
        s = json.loads((ROOT / f"data/{run}/summary_{w}.json").read_text()); summary.update(s["boards"])
        with gzip.open(ROOT / f"data/{run}/corpus_{w}.jsonl.gz", "rt", encoding="utf-8") as f:
            for line in f: p = json.loads(line); today[p["id"]] = p
    fetched_at = {w: json.loads((ROOT / f"data/{run}/summary_{w}.json").read_text())["finished"] for w in ("A", "B")}
    # S3 -> S4 gate (PLAN v1.1 10.2)
    states = {}
    for k, r in summary.items():
        live_before = sum(1 for pid, rec in snap.data.items() if board_of(pid) == k and rec["status"] == "live")
        states[k] = board_gate(r["status"], r["n"], live_before)
        say(f"[S3] {k:22s} {r['status']:6s} http={r.get('http')} n={r['n']} raw_items={r.get('raw_items')} remembered_live={live_before} -> {states[k]}")
    if not any(s == "ok" for s in states.values()): say("[S3] no board ok: STOP, memory not written"); return 1
    # S4 diff
    diff = compute_diff(snap.data, today, states)
    bad = check_edges(snap.data, today, states, diff)
    say(f"[S4] edge check (PLAN §3): {'holds' if not bad else bad}")
    if bad: say("[S4] edge violated: STOP before S5, memory not written"); return 1
    jw(pol, f"out/{run}/diff.json", {"memory_version_read": snap.version, "board_states": states, **diff})
    say(f"[S4] new {len(diff['new'])}, still_listed {len(diff['still_listed'])}, missing_from_list {len(diff['missing_from_list'])}, not_compared {len(diff['not_compared'])}")
    # S5 liveness: missing ids (round-robin, oldest first) + a seeded sample of still-listed ids as a control
    n_ctrl = 5; n_missing = bud["liveness_gets_per_run"] - n_ctrl
    pick = liveness.select(snap.data, diff["missing_from_list"], n_missing)
    ctrl = random.Random(7).sample(diff["still_listed"], min(n_ctrl, len(diff["still_listed"])))
    from js4.fetch import make_fetch
    ids, why5 = s5_ids(ok, why, pick, ctrl)
    if why5 != "ok": say(f"[S5] {why5}")
    lc = liveness.check_all(ids, make_fetch(pol, follow_redirects=False), bud["request_timeout_s"])
    for x in lc: x["why_checked"] = "missing_from_list" if x["id"] in pick else "control: still listed"
    jw(pol, f"out/{run}/live_checks.json", lc)
    sp = liveness.split_unchecked(snap.data, diff["missing_from_list"], [x["id"] for x in lc])   # day-3 regression
    unchecked = sp["unchecked_budget"]
    from collections import Counter
    say(f"[S5] checked {len(lc)} (missing {len(pick)}, control {len(ctrl)}): {dict(Counter((x['why_checked'], x['result']) for x in lc))}; "
        f"missing and already gone in memory (not re-checked) {len(sp['already_gone'])}; missing but unchecked (budget) {len(unchecked)}")
    # S6 filter v1.2 on new postings
    cfg = load_filter(ROOT / "filters/filter_v1.2.json")
    ds = [evaluate(today[p], cfg) for p in diff["new"]]
    short = claims.order([d for d in ds if d["status"] == "kept"])
    jw(pol, f"out/{run}/shortlist.json", short)
    say(f"[S6] filter v1.2 on {len(ds)} new postings: kept {len(short)}")
    # S7 + S8 claims and checks
    results, spent, last = [], 0.0, 0.0
    skip7 = s7_skip_reason(short, a.no_claude, claims.available())
    if skip7: say(f"[S7] {skip7}")
    for d in short[: bud["claude_calls_per_run"]] if not skip7 else []:
        if not claims.may_call(spent, last, bud["claude_max_cost_usd_per_run"]): say("[S7] cost cap reached: stop"); break
        p = today[d["id"]]; rec = claims.ask(p); last = rec["cost_usd"] or 0; spent += last
        jw(pol, f"out/{run}/claims/{d['id'].replace(':', '_')}.json", rec)
        c = rec["claims"] or {}
        ver = {"id": d["id"], "title": p["title"], "structured_location": p.get("location"),
               "new": {"verdict": "supported" if d["id"] not in snap.data else "contradicted", "check": f"memory v{snap.version} lookup", "reason": "id not in memory" if d["id"] not in snap.data else "id already in memory"},
               "live": {"verdict": "supported", "check": "listed in today's board-list response", "reason": f"in {board_of(d['id'])} list fetched {fetched_at['A' if d['id'].startswith('greenhouse') else 'B']}"}}
        if c:
            ver["location"] = verify.check_location(c["location"], p.get("location"))
            ver["remote"] = verify.check_remote(c["remote"], p.get("location"), p["text"])
            ver["work_authorization"] = verify.check_work_auth(c["work_authorization"], p["text"], sentence_check=True)
            ver["pay"] = verify.check_pay(c["pay"], p["text"], sentence_check=True)
            ver["claims"] = c
        else: ver["parse"] = "Claude's reply did not parse as the claims JSON"
        results.append(ver)
        say(f"[S7/S8] {d['id']} ${last:.4f}: " + ", ".join(f"{k}={ver[k]['verdict']}" for k in ("location", "remote", "work_authorization", "pay") if k in ver))
    not_summarised = [d["id"] for d in short[bud["claude_calls_per_run"]:]] if short else []
    jw(pol, f"out/{run}/verification.json", {"claude_spent_usd": round(spent, 4), "results": results, "not_summarised_budget": not_summarised})
    # S9 write memory (revision rule; one re-merge; then pending)
    def observations():
        obs = []
        for pid in diff["new"] + diff["still_listed"]:
            w = "A" if pid.startswith("greenhouse") else "B"; b = summary[board_of(pid)]
            obs.append({"id": pid, "status": "live", "at": fetched_at[w], "title": today[pid]["title"], "board": board_of(pid),
                        "source": {"kind": "board-list", "at": fetched_at[w], "url": b.get("url"), "response_sha256": b.get("sha256")}})
        for x in lc:
            if x["result"] in ("live", "gone"):
                obs.append({"id": x["id"], "status": x["result"], "at": x["at"],
                            "source": {"kind": "direct-get", "at": x["at"], "url": x["url"], "http": x["http"], "detail": x["detail"]}})
        return obs
    written = None
    for attempt in (1, 2):
        base = snap if attempt == 1 else st.read()
        try:
            written = st.write(merge(base.data, observations()), base.version, f"js4.run {run}")
            say(f"[S9] memory written: version {base.version} -> {written} (attempt {attempt})"); break
        except StaleWrite as e:
            say(f"[S9] StaleWrite on attempt {attempt}: {e}")
    if written is None:
        jw(pol, f"state/pending/{run}.json", observations()); say("[S9] second StaleWrite: pending delta saved, STOP")
    # S11 (v1.3 §12.1): the digest is computed by code from the trace; js4/recount.py then re-derives every number
    # from the SAVED files (diff.json, live_checks.json, memory versions read and written, today's corpus files)
    trace = {"diff": diff, "live_checks": lc, "memory_version": written}
    dg = verify.digest_from_trace(trace)
    jw(pol, f"out/{run}/digest.json", dg)
    mism = recount.check(ROOT, run, dg)
    planted = json.loads((ROOT / "fixtures/digest_planted.json").read_text())
    planted_m = recount.check(ROOT, run, {**dg, **planted["override"]})      # the real digest with one number planted wrong
    jw(pol, f"out/{run}/digest_check.json", {"method": "js4/recount.py: re-derived from saved files (PLAN v1.3 §12.1)",
                                             "digest_mismatches": mism, "planted_fixture": planted.get("_note"), "planted_mismatches": planted_m})
    say(f"[S11] recount from saved files, mismatches: {mism}; planted digest: {planted_m}")
    # S10 report
    after = st.read().data
    lines = [f"# Run {run} report ({now()})", "", f"- memory: version {snap.version} -> {written}", f"- boards: {states}",
             f"- diff: new {dg['new']}, still listed {dg['still_listed']}, missing from list {dg['missing_from_list']} (checked {len(pick)}, already gone {len(sp['already_gone'])}, unchecked for budget {len(unchecked)}), not compared {dg['not_compared']}",
             f"- direct GETs: gone {dg['gone_confirmed']}, live {dg['live_confirmed']}, unknown {dg['unknown_after_check']}",
             f"- recount from saved files: {'every number and memory change checks out' if not mism else mism}",
             f"- shortlisted by filter v1.2: {len(short)}" + (" (S7 and S8 had nothing to do)" if not short else ""),
             "", "## Shortlisted new postings (claims shown with their verdicts)"]
    for r in results:
        lines.append(f"- **{r['title']}** (`{r['id']}`), board location '{r['structured_location']}'")
        for k in ("new", "live", "location", "remote", "work_authorization", "pay"):
            if k in r: lines.append(f"  - {k}: {json.dumps((r.get('claims') or {}).get(k, {}).get('value')) if k in (r.get('claims') or {}) else ''} → **{r[k]['verdict']}** ({r[k]['reason']})")
    if not_summarised: lines.append(f"- not summarised (Claude budget): {not_summarised}")
    if not results: lines.append("- none")
    gone = [x for x in lc if x["result"] == "gone"]
    if gone:
        lines += ["", "## Remembered as live, now gone (dated)"]
        lines += [f"- `{x['id']}` ({(snap.data.get(x['id']) or {}).get('title')}): last listed {(snap.data.get(x['id']) or {}).get('last_seen')}; {x['detail']} at {x['at']}" for x in gone]
    lines += ["", "Remembered statuses are dated: `live` means only that the named source said so at that time."]
    jw(pol, f"out/{run}/report.md", None).write_text("\n".join(lines) + "\n")
    (pol.check_write(ROOT / f"logs/run_{run}.txt")).write_text("\n".join(log) + "\n")
    return 0


if __name__ == "__main__": sys.exit(main())
