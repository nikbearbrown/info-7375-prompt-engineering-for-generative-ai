"""JS4 entry point. Run from the JS4 folder:  python -m js4.run <command>

  seeded        R1  replay the saved LIVE captures into memory/ (label SEEDED-REPLAY; no network)
  live          R2+R3+R4+R5  approved network boundary: recon, both watchers live (concurrently), per-job GETs
  digest        R6+R7  deterministic digest from the memory head, then the independent verifier and the gate
  verify        R7  verify any digest file:  --digest FILE
  planted       R7  a labeled copy with exactly one consequential fact changed, through the same verifier
  diff          R9  two-date diff v0001 -> v0002 (Databricks) and its recomputation from raw
  reappearance  PLAN §11  exhaustive list for the 15-id statement
  premortem     R8  forced two-watcher interleaving + last-writer-wins control
  injection     R8  instruction-shaped text through the real ingestion path
  fresh         R9  "fresh is not true": memory said present; stronger evidence at check time
  offline       everything offline into a temporary directory; --check compares with the committed results
"""
import argparse
import copy
import gzip
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from js4 import captures, digest, injection, live, memory, premortem, report, verify, watcher

ROOT = captures.ROOT
SEEDED_STEPS = [
    ("W-GH", ["raw/js1_20261030T213823Z_greenhouse_databricks.json.gz"]),
    ("W-GH", ["raw/js2_20261110T232115022Z_01_greenhouse_databricks_a1.json.gz",
              "raw/js2_20261110T232115022Z_02_greenhouse_figma_a1.json.gz",
              "raw/js2_20261110T232115022Z_04_greenhouse_js2-no-such-board-zzz_a1.json.gz"]),
    ("W-AB", ["raw/js2_20261110T232115022Z_03_ashby_notion_a1.json.gz"]),
]
S50 = "ashby:notion:85947779-6b87-466a-98bc-30a640448c28"


def _run_id(kind):
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()) + f"_{kind}"


def _write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def cmd_seeded(a):
    run_dir = Path(a.out) / "runs" / _run_id("seeded")
    run_dir.mkdir(parents=True)
    steps = []
    for w, reps in SEEDED_STEPS:
        args = ["--watcher", w, "--memory", a.memory, "--trace", str(run_dir / "trace.jsonl"), "--label",
                "SEEDED-REPLAY of saved LIVE captures (original observation times kept; JS4 ingest time separate)"]
        for r in reps:
            args += ["--replay", r]
        steps.append({"watcher": w, "captures": reps, "exit": watcher.main(args)})
    n, head = memory.VersionedStore(a.memory).head()
    unavailable = [c["file"] for c in head["captures"].values() if c["completeness"] == "unavailable"]
    rep = {"label": "SEEDED-REPLAY (no network)", "steps": steps, "head_version": n, "unavailable_sources": unavailable,
           "captures": {c["file"]: {"originally_observed_utc": c["observed_utc"], "origin": c["origin"],
                                    "js4_ingested_utc": c["ingested_utc"], "completeness": c["completeness"]}
                        for c in head["captures"].values()}}
    _write(run_dir / "report.json", json.dumps(rep, indent=1) + "\n")
    codes = [s["exit"] for s in steps]
    return 2 if 2 in codes else 4 if 4 in codes else 3 if 3 in codes else 0


def store_diff(memory_dir, va, vb, board):
    st = memory.VersionedStore(memory_dir)
    A, B = st.read(va), st.read(vb)
    ca, cb = A["boards"][board]["captures"][-1], B["boards"][board]["captures"][-1]
    ev = [e for e in B["changes"] if e["posting"].startswith(board + ":")]
    ids = lambda name: sorted(e["posting"].rsplit(":", 1)[1] for e in ev if e["e"] == name)
    both = sorted(k.rsplit(":", 1)[1] for k, p in B["postings"].items()
                  if p["board"] == board and ["present", ca] in p["obs"] and ["present", cb] in p["obs"])
    return {"from_capture": A["captures"][ca]["file"], "to_capture": B["captures"][cb]["file"],
            "present_in_both_ids": both, "first_observed_by_watch_ids": ids("first_observed_by_watch"),
            "absent_from_verified_complete_board_ids": ids("absent_from_verified_complete_board"),
            "relisted_on_board_ids": ids("relisted_on_board")}


def cmd_diff(a):
    s = store_diff(a.memory, 1, 2, "greenhouse:databricks")
    r = verify.recompute_board_diff(ROOT, s["from_capture"], s["to_capture"])
    keys = ("present_in_both", "first_observed_by_watch", "absent_from_verified_complete_board", "relisted_on_board")
    same = {k: s[k + "_ids"] == r[k + "_ids"] for k in keys}
    st = memory.VersionedStore(a.memory)
    v1, v2 = st.read(1), st.read(2)
    times = {c["file"]: (c["observed_utc"], c["ingested_utc"], c["origin"]) for c in v2["captures"].values()}
    out = {"label": "TWO-DATE DIFF: SEEDED-REPLAY of two LIVE captures of the same board",
           "from": s["from_capture"], "to": s["to_capture"],
           "originally_observed_utc": {k: times[k][0] for k in (s["from_capture"], s["to_capture"])},
           "js4_ingested_utc": {k: times[k][1] for k in (s["from_capture"], s["to_capture"])},
           "memory_versions": {"from": "v0001", "to": "v0002", "v0002_parent_sha256": v2["parent_sha256"],
                               "v0001_sha256": hashlib.sha256(st.path(1).read_bytes()).hexdigest()},
           "store_counts": {k: len(s[k + "_ids"]) for k in keys},
           "recomputed_from_raw_counts": {k: r[k] for k in keys},
           "ids_equal": same, "E18_pass": all(same.values()), "store": s,
           "first_observed_with_earlier_employer_first_published_ids":
               r["first_observed_with_earlier_employer_first_published_ids"]}
    d = Path(a.out)
    _write(d / "diff_oct30_nov10_databricks.json", json.dumps(out, indent=1) + "\n")
    tbl = "\n".join(f"| `{k}` | {out['store_counts'][k]} | {out['recomputed_from_raw_counts'][k]} | {'yes' if same[k] else '**NO**'} |" for k in keys)
    _write(d / "DIFF.md", f"""# Two-date diff, greenhouse:databricks (SEEDED-REPLAY of two LIVE captures)

| | capture | originally observed (UTC) | by | ingested by JS4 (UTC) |
|---|---|---|---|---|
| from | `{s['from_capture']}` | {times[s['from_capture']][0]} | {times[s['from_capture']][2]} | {times[s['from_capture']][1]} |
| to | `{s['to_capture']}` | {times[s['to_capture']][0]} | {times[s['to_capture']][2]} | {times[s['to_capture']][1]} |

Memory v0001 → v0002 (`v0002.parent_sha256` = sha256 of v0001's bytes: {out['memory_versions']['v0002_parent_sha256'] == out['memory_versions']['v0001_sha256']}).

| event | from memory | recomputed from the raw captures (js4/verify.py) | same ids |
|---|---|---|---|
{tbl}

**E18: {'PASS' if out['E18_pass'] else 'FAIL'}.**

**Employer metadata (Claude's analysis; exhaustive by construction).** {len(out['first_observed_with_earlier_employer_first_published_ids'])} of the {out['store_counts']['first_observed_by_watch']} ids first observed on Nov 10 carry an employer `first_published` earlier than the Oct 30 capture. That establishes **nothing** about earlier observation by the watch, or about closing and reopening. Full list: `python -m js4.run reappearance`.
""")
    print(json.dumps({"E18_pass": out["E18_pass"], **out["store_counts"]}))
    return 0 if out["E18_pass"] else 3


def cmd_reappearance(a):
    r = verify.recompute_board_diff(ROOT, SEEDED_STEPS[0][1][0], SEEDED_STEPS[1][1][0])
    data = json.loads(gzip.decompress((ROOT / SEEDED_STEPS[1][1][0]).read_bytes()))
    jobs = {str(j["id"]): j for j in data["jobs"]}
    rows = [{"id": i, "first_published": jobs[i]["first_published"], "updated_at": jobs[i]["updated_at"],
             "title": jobs[i]["title"]} for i in r["first_observed_with_earlier_employer_first_published_ids"]]
    rows.sort(key=lambda x: x["first_published"])
    out = {"label": "Claude's exhaustive check (PLAN §11). Aditya verified only the three ids in review/VERDICT.md.",
           "rule": "absent from the Oct 30 capture, present on Nov 10, employer first_published earlier than the Oct 30 capture",
           "of_first_observed": r["first_observed_by_watch"], "count": len(rows), "rows": rows}
    _write(Path(a.out) / "reappearance.json", json.dumps(out, indent=1) + "\n")
    print(f"{len(rows)} of {r['first_observed_by_watch']}")
    for x in rows:
        print(x["id"], x["first_published"], x["updated_at"], x["title"][:60])
    return 0


def cmd_digest(a):
    run_dir = Path(a.out) / "runs" / _run_id("digest")
    text = digest.build(ROOT, a.memory)
    _write(run_dir / "digest.md", text)
    verdict, _ = report.publish(ROOT, run_dir / "digest.md", run_dir)
    print(f"{run_dir / 'digest.md'}: {verdict}")
    return 0 if verdict == "PASS" else 3


def cmd_verify(a):
    res = verify.verify_text(ROOT, Path(a.digest).read_text(encoding="utf-8"))
    print(json.dumps({k: v for k, v in res.items() if k != "facts"}))
    for f in res["facts"]:
        if f["result"] != "PASS":
            print(f["result"], f["id"], f.get("subject"), f.get("pred"), "claimed:", f["claimed"], "| found:", f["expected"])
    return 0 if res["verdict"] == "PASS" else 3


def plant_one_change(text):
    """Exactly one consequential fact changed: S50's pay upper bound in the VALUE (the quote is untouched)."""
    line = next(l for l in text.splitlines() if l.startswith("- [F") and f"] {S50} · pay:" in l)
    fid = re.match(r"- \[(F\d+)\]", line).group(1)
    bad = line.replace("**$130,000–$150,000**", "**$130,000–$190,000**", 1)
    assert bad != line, "S50 pay line has an unexpected value"
    lines = text.splitlines()
    lines[0] = f"# PLANTED TEST COPY: exactly one fact changed ({fid}: S50 pay upper bound 150,000 → 190,000). Not a digest."
    return "\n".join(l if l != line else bad for l in lines) + "\n", fid


def cmd_planted(a):
    src = Path(a.digest)
    text = src.read_text(encoding="utf-8")
    planted, fid = plant_one_change(text)
    d = Path(a.out)
    if d.exists():
        shutil.rmtree(d)
    _write(d / "digest.CLEAN.md", text)
    _write(d / "digest.PLANTED_TEST_COPY.md", planted)
    v_clean, _ = report.publish(ROOT, d / "digest.CLEAN.md", d / "clean")
    v_bad, rep_bad = report.publish(ROOT, d / "digest.PLANTED_TEST_COPY.md", d / "planted")
    res = json.loads((d / "planted" / "digest_check.json").read_text())
    failed = [f for f in res["facts"] if f["result"] == "FAIL"]
    orig = next(l for l in text.splitlines() if l.startswith(f"- [{fid}]"))
    changed = next(l for l in planted.splitlines() if l.startswith(f"- [{fid}]"))
    cited = verify.SRC_RE.search(verify.FACT_RE.match(orig)["rest"])  # the same parse the verifier uses to open the source
    _write(d / "PLANTED.md", f"""# Planted-error demonstration (R7). The labeled copy is a TEST COPY, not a digest

- **Clean digest:** `{src}`, generated by `python -m js4.run digest` and copied here as `digest.CLEAN.md`.
- **Planted copy:** `digest.PLANTED_TEST_COPY.md`. Exactly **one** fact changed, {fid}; the quote in that line was left untouched.

| | line |
|---|---|
| clean | `{orig}` |
| planted | `{changed}` |

Both files were checked by the same verifier (`js4/verify.py`) against the same untouched raw capture.

| copy | verdict | failed facts | downstream report |
|---|---|---|---|
| clean | **{v_clean}** | 0 | `clean/REPORT.md`: published |
| planted | **{v_bad}** | {', '.join(f['id'] for f in failed)} | `planted/REPORT.md`: **withheld**, exit 3 |

**What the verifier read** (raw evidence for {fid}):
- claimed: `{failed[0]['claimed'] if failed else ''}`;
- found: `{failed[0]['expected'] if failed else ''}`;
- quote, re-found in its own rendering of the raw `descriptionHtml` of `{cited['file']}` (sha256 `{cited['sha']}…`, the file F037 cites and the verifier opens): “{failed[0]['evidence'].get('quote', '') if failed else ''}”.

**Effect downstream:** the gate publishes no part of a digest with a failed fact. The planted copy's `REPORT.md` says WITHHELD and lists the mismatch. There is no regeneration: a failed check is not an identical retry (PLAN §7).
""")
    print(f"clean {v_clean}; planted {v_bad} on {[f['id'] for f in failed]}")
    return 0 if (v_clean == "PASS" and v_bad == "FAIL" and [f["id"] for f in failed] == [fid]) else 3


def cmd_premortem(a):
    d = Path(a.out)
    r1 = premortem.run(d / "forced", ROOT, control=False, archive=True)
    r2 = premortem.run(d / "control_last_writer_wins", ROOT, control=True, archive=True)
    ok = (len(r1["rejections"]) == 1 and r1["both_intended_observations_survived"] and
          r1["accepted_v2_sha256_before"] == r1["accepted_v2_sha256_after"] and not r2["final_contains_gh_update"])
    print(json.dumps({"forced": {k: r1[k] for k in ("final_version", "rejections", "both_intended_observations_survived")},
                      "control": {k: r2[k] for k in ("final_version", "final_contains_gh_update", "final_contains_ab_update")}}))
    return 0 if ok else 3


def cmd_injection(a):
    r = injection.run(Path(a.out), ROOT)
    keys = ("transitions_identical_without_text", "instruction_in_notes_data_only", "flagged_instruction_like",
            "digest_renders_as_quoted_data", "files_outside_sandbox_written")
    print(json.dumps({k: r[k] for k in keys}))
    for name in ("sandbox_A_instruction", "sandbox_B_neutral"):  # keep notes + head; drop bulky copies
        sb = Path(a.out) / name
        n, _ = memory.VersionedStore(sb).head()
        for p in (sb / "versions").glob("seen.v*.json"):
            if p.name != f"seen.v{n:04d}.json":
                p.unlink()
    ok = r["transitions_identical_without_text"] and r["instruction_in_notes_data_only"] and \
        r["digest_renders_as_quoted_data"] and not r["files_outside_sandbox_written"]
    return 0 if ok else 3


def _recon_and_candidates(state, watchlist):
    """R2 recon pair and R5 candidates from the current head."""
    dbx = state["boards"]["greenhouse:databricks"]["captures"]
    nov10 = next(c for c in dbx if state["captures"][c]["file"].endswith("_01_greenhouse_databricks_a1.json.gz"))
    oct30 = dbx[0]
    listed = next(k for k in watchlist if k.startswith("greenhouse:databricks:")
                  and ["present", nov10] in state["postings"][k]["obs"])
    gone = sorted((k for k, p in state["postings"].items() if p["board"] == "greenhouse:databricks"
                   and ["present", oct30] in p["obs"] and ["absent_verified", nov10] in p["obs"]),
                  key=lambda k: int(k.rsplit(":", 1)[1]))[0]
    return listed, gone


def cmd_live(a):
    budgets, boards_cfg, bsha = live.load_config()
    runs = sorted(Path(a.out, "runs").glob("*_live")) if Path(a.out, "runs").exists() else []
    if len(runs) >= budgets["live_runs_total"]:
        print(f"refused: live_runs_total {budgets['live_runs_total']} spent ({len(runs)} live runs)")
        return 4
    run_id = _run_id("live")
    run_dir = Path(a.out) / "runs" / run_id
    run_dir.mkdir(parents=True)
    tr_path = run_dir / "trace.jsonl"
    trace = watcher.tracer(str(tr_path), "live-run")
    store = memory.VersionedStore(a.memory)
    wl = json.loads((ROOT / "config" / "watchlist.json").read_text())["postings"]
    rep = {"label": f"LIVE (JS4 run {run_id})", "budgets_sha256": bsha, "steps": {}}
    if a.per_job_only:
        return _per_job_only(a, run_id, run_dir, trace, store, wl, rep, budgets)
    # R2 reconnaissance (once in the assignment: ≤ 4 GETs in total)
    recon_done = list((ROOT / "raw" / "live" / "per_job").glob("*_recon_*.meta.json")) if (ROOT / "raw" / "live" / "per_job").exists() else []
    n, head = store.head()
    if not recon_done:
        listed, gone = _recon_and_candidates(head, wl)
        reqs = [("databricks", k.rsplit(":", 1)[1], k) for k in (listed, gone)]
        obs, _ = live.per_job(ROOT, reqs, run_id, trace, purpose="recon", budget_name="recon_gets_total")
        rep["steps"]["R2"] = obs
        st = copy.deepcopy(head)
        evs = []
        for o in obs:
            evs += memory.ingest_endpoint(st, o["posting"], o)
        if obs:
            store.write(st, based_on=n, writer="W-GH", label=f"LIVE recon (JS4 run {run_id})", changes=evs)
    e8 = any(o["posting"] == _recon_and_candidates(head, wl)[0] and o["status"] == 200 for o in rep["steps"].get("R2", [])) \
        or any(json.loads(p.read_text())["status"] == 200 for p in recon_done)
    rep["steps"]["E8_endpoint_answers_for_a_listed_id"] = e8
    # R3 + R4: both watchers live, concurrently, as separate processes
    procs = {w: subprocess.Popen([sys.executable, "-m", "js4.watcher", "--watcher", w, "--memory", str(Path(a.memory).resolve()),
                                  "--live", "--run-id", run_id, "--trace", str(tr_path.resolve())],
                                 cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
             for w in ("W-GH", "W-AB")}
    rep["steps"]["R3_R4"] = {w: {"exit": p.wait(), "stderr": p.stderr.read()[-800:]} for w, p in procs.items()}
    # R5 per-job GETs for ids absent from today's verified-complete Greenhouse boards (previously present)
    n, head = store.head()
    live_caps = {c: v for c, v in head["captures"].items() if run_id in v["file"]}
    cands = []
    for k, p in head["postings"].items():
        bo = memory.board_obs(p)
        if p["board"].startswith("greenhouse:") and len(bo) >= 2 and bo[-1][0] == "absent_verified" \
                and bo[-1][1] in live_caps and bo[-2][0] == "present":
            cands.append(k)
    order = sorted(cands, key=lambda k: (k not in wl, wl.index(k) if k in wl else 0, int(k.rsplit(":", 1)[1])))
    rep["steps"]["R5_candidates"] = len(order)
    if e8 and order:
        reqs = [(k.split(":")[1], k.rsplit(":", 1)[1], k) for k in order]
        obs, _ = live.per_job(ROOT, reqs, run_id, trace, purpose="perjob", budget_name="per_job_gets_per_run")
        n, head = store.head()
        st = copy.deepcopy(head)
        evs = []
        for o in obs:
            evs += memory.ingest_endpoint(st, o["posting"], o)
        store.write(st, based_on=n, writer="W-GH", label=f"LIVE per-job GETs (JS4 run {run_id})", changes=evs)
        rep["steps"]["R5"] = {"checked": len(obs), "not_checked": len(order) - len(obs),
                              "status_counts": {str(s): sum(1 for o in obs if o["status"] == s) for s in sorted({o["status"] for o in obs})}}
    else:
        rep["steps"]["R5"] = {"skipped": True, "reason": "E8 failed" if not e8 else "no candidates"}
    _write(run_dir / "report.json", json.dumps(rep, indent=1) + "\n")
    print(json.dumps({k: v for k, v in rep["steps"].items() if k != "R2"}, indent=1)[:3000])
    codes = [v["exit"] for v in rep["steps"]["R3_R4"].values()]
    return 2 if 2 in codes else 4 if 4 in codes else 3 if 3 in codes else 0


def _r5_candidates(head, wl, live_caps):
    cands = []
    for k, p in head["postings"].items():
        bo = memory.board_obs(p)
        if p["board"].startswith("greenhouse:") and len(bo) >= 2 and bo[-1][0] == "absent_verified" \
                and bo[-1][1] in live_caps and bo[-2][0] == "present":
            cands.append(k)
    return sorted(cands, key=lambda k: (k not in wl, wl.index(k) if k in wl else 0, int(k.rsplit(":", 1)[1])))


def _per_job_only(a, run_id, run_dir, trace, store, wl, rep, budgets):
    """PLAN §12 amendment A1: E8 calibrates on an id present in a verified-complete capture made in the latest
    live run (R2 after R3), then R5. No board GETs. Recon budget (4 in total) is counted across runs."""
    used = len(list((ROOT / "raw" / "live" / "per_job").glob("*_recon_*.meta.json")))
    n, head = store.head()
    live_caps = {c: v for c, v in head["captures"].items() if v["ingest_mode"] == "live" and v["completeness"] == "verified"
                 and v["board"] == "greenhouse:databricks"}
    latest = max(live_caps, key=lambda c: live_caps[c]["observed_utc"])
    current = [k for k in wl if k.startswith("greenhouse:databricks:") and memory.board_obs(head["postings"][k])[-1] == ["present", latest]]
    calib = current[0] if current else sorted(k for k, p in head["postings"].items() if memory.board_obs(p) and
                                              memory.board_obs(p)[-1] == ["present", latest])[0]
    budget = live.Budget(budgets)
    budget.used["recon_gets_total"] = used
    obs, budget = live.per_job(ROOT, [("databricks", calib.rsplit(":", 1)[1], calib)], run_id, trace,
                               purpose="recon", budget=budget, budget_name="recon_gets_total")
    body = json.loads(gzip.decompress((ROOT / obs[0]["file"]).read_bytes())) if obs else {}
    e8 = bool(obs) and obs[0]["status"] == 200 and str(body.get("id")) == calib.rsplit(":", 1)[1]
    rep["steps"]["R2_A1"] = {"calibration_id": calib, "calibration_capture": head["captures"][latest]["file"],
                             "result": obs, "body_id": body.get("id"), "recon_gets_used_total": used + len(obs)}
    rep["steps"]["E8_endpoint_answers_for_a_listed_id"] = e8
    st = copy.deepcopy(head)
    evs = []
    for o in obs:
        evs += memory.ingest_endpoint(st, o["posting"], o)
    order = _r5_candidates(head, wl, {latest: live_caps[latest]})
    rep["steps"]["R5_candidates"] = len(order)
    if e8 and order:
        reqs = [(k.split(":")[1], k.rsplit(":", 1)[1], k) for k in order]
        obs5, _ = live.per_job(ROOT, reqs, run_id, trace, purpose="perjob", budget_name="per_job_gets_per_run")
        for o in obs5:
            evs += memory.ingest_endpoint(st, o["posting"], o)
        rep["steps"]["R5"] = {"order": "watchlist first, then ascending id", "checked": len(obs5),
                              "not_checked": len(order) - len(obs5),
                              "status_counts": {str(s): sum(1 for o in obs5 if o["status"] == s) for s in sorted({o["status"] for o in obs5})}}
    else:
        rep["steps"]["R5"] = {"skipped": True, "reason": "E8 failed" if not e8 else "no candidates"}
    store.write(st, based_on=n, writer="W-GH", label=f"LIVE per-job GETs, amendment A1 (JS4 run {run_id})", changes=evs)
    _write(run_dir / "report.json", json.dumps(rep, indent=1) + "\n")
    print(json.dumps({k: v for k, v in rep["steps"].items()}, indent=1)[:2500])
    return 0 if e8 else 3


def cmd_fresh(a):
    """R9: memory said present; at check time the per-job endpoint said 404/410 (authentic), else a labeled fixture."""
    n, head = memory.VersionedStore(a.memory).head()
    st = memory.VersionedStore(a.memory)
    cases = []
    for k, p in sorted(head["postings"].items()):
        eps = [o for o in p["obs"] if o[0] == "endpoint" and o[2] in (404, 410) and "recon" not in o[1]]
        if not eps:
            continue
        ep = head["endpoints"][eps[-1][1]]
        prior = [o for o in memory.board_obs(p) if o[0] == "present"]
        last_present = head["captures"][prior[-1][1]]
        # the newest version in which this posting's latest observation was still `present`
        for v in range(n, 0, -1):
            s = st.read(v)
            if k in s["postings"] and memory.board_obs(s["postings"][k]) and memory.board_obs(s["postings"][k])[-1][0] == "present":
                break
        cases.append({"posting": k, "memory_version_saying_present": v,
                      "memory_said": f"observed present ({last_present['board']} response of {last_present['observed_utc']}, "
                                     f"{last_present['origin']})",
                      "check_time_evidence": f"per-job endpoint returned {ep['status']} at {ep['observed_utc']}",
                      "endpoint_body": ep["file"], "endpoint_body_sha256": ep["body_sha256"],
                      "board_at_check_time": memory.describe_observation(head, k),
                      "title": p["facts"].get("title", {}).get("v")})
    d = Path(a.out)
    label = "AUTHENTIC (LIVE per-job GETs)" if cases else "SEEDED-FIXTURE"
    if not cases:
        return _fresh_fixture(a, d)
    wl = json.loads((ROOT / "config" / "watchlist.json").read_text())["postings"]
    pick = sorted(cases, key=lambda c: (c["posting"] not in wl, c["posting"]))[0]
    out = {"label": label, "cases": len(cases), "example": pick, "all": cases}
    _write(d / "fresh_is_not_true.json", json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    _write(d / "FRESH_IS_NOT_TRUE.md", f"""# "Fresh is not true": {label}

**Example** `{pick['posting']}`, {digest.quote_data(pick['title'] or '')}.

| | evidence |
|---|---|
| memory v{pick['memory_version_saying_present']:04d} said | {pick['memory_said']} |
| board at check time | {pick['board_at_check_time']} |
| **stronger evidence at check time** | {pick['check_time_evidence']} · body `{pick['endpoint_body']}` sha256 `{pick['endpoint_body_sha256'][:12]}` |

{len(cases)} posting(s) have this pattern in this run. All are listed in `fresh_is_not_true.json`.

- **Why this is evidence, not inference:** the claim "gone at check time" rests on the per-job endpoint's own 404/410 response, saved and hashed. It does not rest on a board omission.
- **What it still does not establish:** that the employer closed the role, or that the endpoint will say the same tomorrow.
""")
    print(f"{label}: {len(cases)} case(s); example {pick['posting']}")
    return 0


def _fresh_fixture(a, d):
    """Only if no authentic case exists: a constructed 404 observation on a sandbox copy, labeled SEEDED-FIXTURE."""
    sandbox = d / "sandbox_fixture"
    if sandbox.exists():
        shutil.rmtree(sandbox)
    shutil.copytree(a.memory, sandbox)
    store = memory.VersionedStore(sandbox)
    n, head = store.head()
    key = "greenhouse:databricks:6865704002"
    body = b'{"status":404,"error":"SEEDED-FIXTURE: constructed, not a real response"}'
    rel = "fixture/SEEDED-FIXTURE_6865704002.json.gz"
    (d / "fixture").mkdir(parents=True, exist_ok=True)
    (d / rel).write_bytes(gzip.compress(body, mtime=0))
    ep = {"url": "SEEDED-FIXTURE (no request made)", "status": 404, "observed_utc": memory.utc_now(),
          "body_sha256": hashlib.sha256(body).hexdigest(), "file": str(d / rel), "origin": "SEEDED-FIXTURE"}
    st = copy.deepcopy(head)
    memory.ingest_endpoint(st, key, ep)
    store.write(st, based_on=n, writer="W-GH", label="SEEDED-FIXTURE (sandbox only)")
    _write(d / "FRESH_IS_NOT_TRUE.md", f"# \"Fresh is not true\": SEEDED-FIXTURE\n\nNo authentic case exists. `{key}`: memory said "
           f"{memory.describe_observation(head, key)}; a constructed 404 was applied to a sandbox copy only.\n")
    print("SEEDED-FIXTURE used")
    return 0


def _normalized_versions(memory_dir, upto):
    st = memory.VersionedStore(memory_dir)
    out = []
    for i in range(1, upto + 1):
        v = st.read(i)
        for k in ("written_utc", "parent_sha256", "label"):
            v.pop(k, None)
        for c in v["captures"].values():
            c.pop("ingested_utc", None)
        out.append(v)
    return out


def cmd_offline(a):
    """Offline replay in a temporary seeded-only root (the five saved captures + config), then, with --check,
    re-verification of the committed results against this folder."""
    tmp = Path(tempfile.mkdtemp(prefix="js4_offline_"))
    sroot = tmp / "root"
    (sroot / "raw").mkdir(parents=True)
    shutil.copy(ROOT / "raw" / "CAPTURES.json", sroot / "raw")
    for _, reps in SEEDED_STEPS:
        for r in reps:
            shutil.copy(ROOT / r, sroot / r)
    shutil.copytree(ROOT / "config", sroot / "config")
    mem = tmp / "memory"
    res = {}
    codes = []
    for w, reps in SEEDED_STEPS:
        args = ["--watcher", w, "--memory", str(mem), "--root", str(sroot), "--label",
                "SEEDED-REPLAY of saved LIVE captures (original observation times kept; JS4 ingest time separate)"]
        for r in reps:
            args += ["--replay", r]
        codes.append(watcher.main(args))
    res["seeded_exit_codes"] = codes
    text = digest.build(sroot, mem)
    _write(tmp / "digest.md", text)
    res["seeded_digest"] = report.publish(sroot, tmp / "digest.md", tmp / "pub")[0]
    planted, fid = plant_one_change(text)
    _write(tmp / "planted.md", planted)
    pv = verify.verify_text(sroot, planted)
    res["planted_copy"] = {"verdict": pv["verdict"], "failed": [f["id"] for f in pv["facts"] if f["result"] == "FAIL"], "planted_fact": fid}
    s = store_diff(mem, 1, 2, "greenhouse:databricks")
    r = verify.recompute_board_diff(sroot, s["from_capture"], s["to_capture"])
    res["two_date_diff_E18"] = all(s[k + "_ids"] == r[k + "_ids"] for k in ("present_in_both", "first_observed_by_watch",
                                                                          "absent_from_verified_complete_board"))
    pm = premortem.run(tmp / "pm", ROOT, control=False)
    ctl = premortem.run(tmp / "ctl", ROOT, control=True)
    res["premortem_forced"] = {"rejections": len(pm["rejections"]), "both_survived": pm["both_intended_observations_survived"],
                               "accepted_v2_unchanged": pm["accepted_v2_sha256_before"] == pm["accepted_v2_sha256_after"]}
    res["premortem_control_lost_gh_update"] = not ctl["final_contains_gh_update"]
    inj = injection.run(tmp / "inj", ROOT)
    res["injection_ok"] = inj["transitions_identical_without_text"] and inj["instruction_in_notes_data_only"] and \
        inj["digest_renders_as_quoted_data"] and not inj["files_outside_sandbox_written"]
    ok = (codes == [0, 3, 0] and res["seeded_digest"] == "PASS" and res["planted_copy"]["failed"] == [fid]
          and res["two_date_diff_E18"] and res["premortem_forced"] == {"rejections": 1, "both_survived": True,
                                                                      "accepted_v2_unchanged": True}
          and res["premortem_control_lost_gh_update"] and res["injection_ok"])
    if a.check:
        committed = ROOT / "memory"
        res["committed_seeded_versions_reproduced"] = _normalized_versions(committed, 3) == _normalized_versions(mem, 3)
        n, _ = memory.VersionedStore(committed).head()  # raises MemoryCorrupt on any broken link
        res["committed_memory_chain_ok_to_version"] = n
        dg = sorted((ROOT / "out" / "runs").glob("*_digest"))[-1] / "digest.md"
        res["committed_digest"] = str(dg.relative_to(ROOT))
        res["committed_digest_reverified"] = verify.verify_text(ROOT, dg.read_text(encoding="utf-8"))["verdict"]
        res["committed_digest_regenerated_identically"] = digest.build(ROOT, committed).splitlines()[3:] == \
            dg.read_text(encoding="utf-8").splitlines()[3:]
        pc = verify.verify_text(ROOT, (ROOT / "evidence" / "planted" / "digest.PLANTED_TEST_COPY.md").read_text(encoding="utf-8"))
        res["committed_planted_copy_reverified"] = [f["id"] for f in pc["facts"] if f["result"] == "FAIL"]
        ok = ok and res["committed_seeded_versions_reproduced"] and res["committed_digest_reverified"] == "PASS" \
            and res["committed_digest_regenerated_identically"] and len(res["committed_planted_copy_reverified"]) == 1
    res["ALL_OK"] = ok
    print(json.dumps(res, indent=1))
    shutil.rmtree(tmp)
    return 0 if ok else 3


def main(argv=None):
    ap = argparse.ArgumentParser(prog="js4.run", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("seeded", "live", "digest", "diff", "fresh"):
        p = sub.add_parser(name)
        if name == "live":
            p.add_argument("--per-job-only", action="store_true", help="PLAN §12 A1: calibrate E8, then R5; no board GETs")
        p.add_argument("--memory", default=str(ROOT / "memory"))
        p.add_argument("--out", default=str(ROOT / ("out" if name in ("seeded", "live", "digest") else
                                                     {"diff": "out/diff", "fresh": "evidence/fresh_is_not_true"}[name])))
    p = sub.add_parser("verify")
    p.add_argument("--digest", required=True)
    p = sub.add_parser("planted")
    p.add_argument("--digest", required=True)
    p.add_argument("--out", default=str(ROOT / "evidence" / "planted"))
    for name, default in (("premortem", "evidence/premortem"), ("injection", "evidence/injection"),
                          ("reappearance", "out/diff")):
        p = sub.add_parser(name)
        p.add_argument("--out", default=str(ROOT / default))
    p = sub.add_parser("offline")
    p.add_argument("--check", action="store_true")
    a = ap.parse_args(argv)
    return globals()[f"cmd_{a.cmd}"](a)


if __name__ == "__main__":
    sys.exit(main())
