"""S2..S5 of PLAN.md for one S1 output (a JS2 run report), with every edge
condition checked before the next step starts. S6 (two-worker notes) is
js4/notes.py.

    python3 -m js4.pipeline logs/run_<stamp>.json   # a JS4 collection
    python3 -m js4.pipeline --import-js3            # JS3's committed run 20261121T132140Z

--import-js3 processes JS3's committed collection (made by JS2's loop on
2026-11-21, evidence read in place from JS3's folder, read-only) as this
memory's first run. Every fact from it is sourced "js3-20261121T132140Z".

Outputs: logs/filter_<label>.json, logs/checks_<label>.json,
logs/judgment_<label>.json, state/memory.json (version v+1); on any failed
edge or a stale write, logs/stopped_<label>.json and NO memory write.
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from js4 import budgets, checks, deps, edges, memory
from js4.permissions import WritePolicy
from js4.store import StaleWrite, VersionedStore

ROOT = deps.ROOT
JS3_RUN = deps.JS3_ROOT / "logs" / "run_20261121T132140Z.json"


def _write_json(policy, path, obj):
    policy.write_bytes(path, (json.dumps(obj, indent=1, ensure_ascii=False, default=str) + "\n").encode())
    return path


def memory_store(root=ROOT):
    return VersionedStore(Path(root) / "state" / "memory.json", WritePolicy(root))


def _fetch_by_board(report, ps, per_board, hashes, evidence_root, root):
    prefix = "" if Path(evidence_root).resolve() == Path(root).resolve() else f"{Path(evidence_root).resolve()}/"
    out = {}
    for b, e in report["boards"].items():
        if e.get("board_status") != "ok":
            out[b] = {"status": e.get("board_status"), "error": e.get("error"), "ids": set(), "evidence_files": {},
                      "titles": {}}
            continue
        bp = [p for p in ps if p["board"] == b]
        out[b] = {"status": "ok", "error": None, "ids": [p["id"] for p in bp],
                  "evidence_files": {prefix + rel: hashes[rel] for rel in e["evidence_files"]},
                  "titles": {p["id"]: p["title"] for p in bp}}
    return out


def process(report_path, evidence_root, label, root=ROOT, env=None, _before_s5=None):
    env = os.environ if env is None else env
    root = Path(root)
    policy = WritePolicy(root)
    store = memory_store(root)
    logs = root / "logs"
    result = {"label": label, "source_run": str(report_path), "stopped": None}

    def stop(edge, reason, **extra):
        rec = {"label": label, "stopped_at_edge": edge, "reason": reason,
               "at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **extra}
        result["stopped"] = rec
        result["stopped_file"] = str(_write_json(policy, logs / f"stopped_{label}.json", rec).relative_to(root))
        return result

    try:
        # ---- S1 -> S2
        report, ps, per_board, hashes = edges.s1_to_s2(report_path, evidence_root)
        by_key = {(p["board"], p["id"]): p for p in ps}

        # ---- S2 filter (JS3 filter v1.1.0, unchanged)
        fv = deps.js3("filter_v110")
        fout = fv.run_filter(ps)
        frec = {"filter_version": fv.VERSION, "source_run": str(report_path), "evidence_sha256": hashes,
                "summary": {"total": len(fout["results"]), **{k: len(fout[k]) for k in fv.BUCKETS}},
                "results": fout["results"]}
        result["filter_file"] = str(_write_json(policy, logs / f"filter_{label}.json", frec).relative_to(root))
        result["filter_summary"] = frec["summary"]
        edges.s2_out(frec, len(ps))
        relevant = [by_key[(r["board"], r["id"])] for r in fout["relevant"]]

        # ---- memory v -> S3
        v, mem = store.read()
        edges.memory_to_s3(v, mem)
        edges.evidence_unchanged("S1->S3", evidence_root, hashes)

        # ---- S3 checks (no network: S1's fetch is the only fresh data)
        fetch = _fetch_by_board(report, ps, per_board, hashes, evidence_root, root)
        live_rows = checks.check_live(memory.remembered_live(mem), {b: {**f, "ids": set(f["ids"])}
                                                                    for b, f in fetch.items()}, run=label)
        rows = list(live_rows)
        for p in relevant:
            claimed_new = p["id"] in {n["id"] for n in report["boards"][p["board"]].get("new", [])}
            rows.append(checks.check_new(p["board"], p["id"], claimed_new, memory.seen_ids(mem, p["board"])))
            rows.append(checks.check_location(p, p["meta"]["location"] or ""))
            rows.append(checks.locate_work_authorization(p))
            rows.append({**checks.check_pay(p, ""), "detail": "no pay summary to check: summaries come from S4 "
                                                               "(blocked on key) - the pay check is exercised in "
                                                               "logs/07_evidence_matrix_real_run.txt"})
        if len(rows) > budgets.MAX_CHECKS_PER_RUN:
            return stop("S3", f"MAX_CHECKS_PER_RUN={budgets.MAX_CHECKS_PER_RUN} exceeded ({len(rows)} rows); "
                              f"no checks recorded as done")
        crec = {"label": label, "memory_version_read": v, "source_run": str(report_path),
                "counts": {}, "rows": rows}
        for r in rows:
            k = f"{r['check']}:{r['result']}"
            crec["counts"][k] = crec["counts"].get(k, 0) + 1
        result["checks_file"] = str(_write_json(policy, logs / f"checks_{label}.json", crec).relative_to(root))
        result["check_counts"] = crec["counts"]
        result["memory_version_read"] = v

        # ---- S4 judgment [key] - depends only on S2
        if env.get("ANTHROPIC_API_KEY"):
            jrec = {"label": label, "blocked_on_key": False,
                    "note": "run js4.notes worker B for judgments; S5 does not depend on S4"}
        else:
            jrec = {"label": label, "blocked_on_key": True, "calls_made": 0,
                    "would_judge": [[p["board"], p["id"]] for p in relevant]}
        result["judgment_file"] = str(_write_json(policy, logs / f"judgment_{label}.json", jrec).relative_to(root))

        # ---- S3 -> S5, S1 -> S5
        edges.s3_to_s5(crec, by_key)
        edges.evidence_unchanged("S1->S5", evidence_root, hashes)
        if _before_s5:
            _before_s5()

        # ---- S5 memory write: compare-and-swap against the version S3 read
        src = {"run": label, "at": report["started_at"]}
        new = memory.apply_run(mem, fetch, rows, src)
        try:
            written = store.write(new, expected_version=v, writer=f"{label}:S5")
        except StaleWrite as e:
            # PLAN.md section 4: no retry, no silent re-run of S3.
            return stop("S5", str(e), expected_version=e.expected, actual_version=e.actual,
                        checks_file=result["checks_file"])
        v2, data = store.read()
        edges.s5_done(v, written, data, memory.unsourced_facts(data))
        result["memory_version_written"] = written
        return result
    except edges.EdgeFailed as e:
        return stop(e.edge, e.reason)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_report", nargs="?")
    ap.add_argument("--import-js3", action="store_true")
    a = ap.parse_args(argv)
    if a.import_js3:
        path, ev_root, label = JS3_RUN, deps.JS3_ROOT, "js3-20261121T132140Z"
    else:
        path = Path(a.run_report).resolve()
        ev_root, label = ROOT, path.stem.removeprefix("run_")
    r = process(path, ev_root, label)
    print(json.dumps({k: v for k, v in r.items()}, indent=1, default=str))
    return 1 if r["stopped"] else 0


if __name__ == "__main__":
    sys.exit(main())
