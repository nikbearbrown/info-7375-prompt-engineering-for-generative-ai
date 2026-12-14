"""Recompute every numeric result in a JS4 summary from the trace and the saved evidence.

    .venv/bin/python checks/summary_check.py <run_dir> [--summary PATH]

<run_dir> is a JS4 run folder (out/runs/<run-id>/ or a copy). --summary checks another
summary file (for example a deliberately corrupted copy) against the same evidence.

Independent of the production code: it imports nothing from agent/ and does not call the
production diff or summary writer. It re-parses the saved raw listings and lookup responses,
re-applies PLAN.md v0.2's listing rules itself, and reads the frozen pre-run memory. Every
numeric leaf in the summary must have a recomputed value; one it cannot recompute counts as
UNVERIFIED and fails the check.

Exit 0: every numeric result matches. 1: any mismatch or unverified number. 2: unreadable input.
Limit: agreement with the trace shows the report is consistent with the saved evidence, not
that the source feed was complete or true.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

PLAN_LIMITS = {"max_http_attempts": 30, "max_lookup_targets": 20, "run_seconds": 120,
               "network_stop_seconds": 115, "attempt_cap_seconds": 10, "retry_wait_seconds": 1,
               "max_retries_per_target": 1, "memory_conflict_reruns": 1}
FIELDS = {"greenhouse": ["title", "location", "absolute_url", "offices"],
          "ashby": ["title", "location", "secondaryLocations", "address", "isRemote", "workplaceType",
                    "jobUrl", "applyUrl"]}
SET_FIELDS = {"new_ids", "unchecked_ids"}
EXIT_CODES = {"finished": 0, "error": 2, "incomplete": 3, "budget-exhausted": 4}


class Unreadable(Exception):
    pass


def load_json(path: Path):
    try:
        return json.loads(path.read_bytes())
    except (OSError, ValueError) as err:
        raise Unreadable(f"{path}: {err}") from None


def local(run_dir: Path, recorded):
    """A path recorded relative to the output root (runs/<id>/...) mapped into run_dir."""
    if recorded is None:
        return None
    parts = Path(recorded).parts
    if Path(recorded).is_absolute() or ".." in parts or len(parts) < 3 or parts[0] != "runs":
        raise Unreadable(f"unsafe recorded path {recorded!r}")
    return run_dir.joinpath(*parts[2:])


def canon(value) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def id_ok(provider, value) -> bool:
    if provider == "greenhouse":
        return type(value) is int
    return isinstance(value, str) and value != ""


def recheck_listing(provider, status, body, baseline) -> dict:
    """PLAN section 3 rules, written again here."""
    out = {"outcome": "failed", "unique": None, "jobs": None, "dups": None, "conflicts": None,
           "declared_total": None, "records": {}, "order": []}
    if status != 200 or not body:
        return out
    try:
        data = json.loads(body)
    except ValueError:
        return out
    if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
        return out
    jobs = data["jobs"]
    if not all(isinstance(j, dict) and "id" in j and id_ok(provider, j["id"]) for j in jobs):
        return out
    first, conflicts, dups = {}, set(), 0
    for j in jobs:
        if j["id"] not in first:
            first[j["id"]] = j
        elif canon(j) == canon(first[j["id"]]):
            dups += 1
        else:
            conflicts.add(j["id"])
    anomalous = bool(conflicts)
    if provider == "greenhouse":
        meta = data.get("meta")
        if not isinstance(meta, dict) or "total" not in meta:
            out["declared_total"] = "missing"
            anomalous = True
        else:
            total = meta["total"]
            out["declared_total"] = total
            if type(total) is not int or total < 0 or total != len(jobs):
                anomalous = True
    unique = len(first)
    if unique == 0 or (baseline is not None and unique * 5 < baseline * 4):
        anomalous = True
    out.update(outcome="anomalous" if anomalous else "accepted", unique=unique, jobs=len(jobs), dups=dups,
               conflicts=len(conflicts), records={k: v for k, v in first.items() if k not in conflicts},
               order=list(first))
    return out


def lookup_verdict(meta: dict, body: bytes | None, pid: int) -> str:
    if meta.get("kind") != "response":
        return "unknown"
    if meta.get("status") == 404:
        return "gone"
    if meta.get("status") != 200 or not body:
        return "unknown"
    try:
        data = json.loads(body)
    except ValueError:
        return "unknown"
    got = data.get("id") if isinstance(data, dict) else None
    return "live" if type(got) is int and got == pid else "unknown"


def recompute(run_dir: Path) -> dict:
    events = [json.loads(line) for line in (run_dir / "trace.jsonl").read_text().splitlines() if line.strip()]
    pre_bytes = (run_dir / "pre-run-memory.json").read_bytes()
    pre = json.loads(pre_bytes) or {"version": 0, "postings": {}, "boards": {}}
    ops = lambda name: [e for e in events if e["operation"] == name]  # noqa: E731
    exp = {}
    exp["attempts_used"] = len(ops("attempt-start"))
    fin = ops("finalize")
    if fin:
        exp["elapsed_s"] = fin[-1]["elapsed_s"]
    for k, v in PLAN_LIMITS.items():
        exp[f"limits.{k}"] = v
    exp["pre_run_memory.version"] = pre["version"]
    exp["pre_run_memory.sha256"] = hashlib.sha256(pre_bytes).hexdigest()
    commits = ops("memory-commit")
    exp["memory.commits"] = len(commits)
    exp["memory.rejected_writes"] = len(ops("memory-reject"))
    exp["memory.final_version"] = max([c["new_version"] for c in commits], default=pre["version"])

    config = ops("config")
    boards = config[0]["boards"] if config else []
    gates = {e["board"]: e for e in ops("listing-gate")}
    incomplete = bool(ops("watchers-unfinished") or ops("memory-unresolved"))
    for key in boards:
        provider, token = key.split("/", 1)
        p = f"boards[{key}]"
        prerun = {r["posting_id"]: r for r in pre["postings"].values() if f"{r['provider']}/{r['board']}" == key}
        base_fact = (pre["boards"].get(key) or {}).get("accepted_listing_count")
        baseline = base_fact["value"] if base_fact else None
        ev = gates.get(key)
        if ev is None:
            incomplete = True
            for name in ("unique_ids", "jobs_in_response", "exact_duplicates_removed", "conflicting_ids",
                         "declared_total", "baseline_count", "new", "still_present", "reappeared", "absent",
                         "unresolved", "previously_gone_absent", "changed", "new_ids"):
                exp[f"{p}.{name}"] = None
            exp[f"{p}.confirmed_gone"] = exp[f"{p}.lookup_live"] = 0
            exp[f"{p}.diff_available"] = False
            continue
        meta = load_json(local(run_dir, ev["meta_path"])) if ev.get("meta_path") else {}
        body = local(run_dir, ev["raw_path"]).read_bytes() if ev.get("raw_path") else None
        g = recheck_listing(provider, meta.get("status") if meta.get("kind") == "response" else None, body, baseline)
        exp[f"{p}.listing_outcome"] = g["outcome"]
        if g["outcome"] != "accepted":
            incomplete = True
        exp[f"{p}.unique_ids"] = g["unique"]
        exp[f"{p}.jobs_in_response"] = g["jobs"]
        exp[f"{p}.exact_duplicates_removed"] = g["dups"]
        exp[f"{p}.conflicting_ids"] = g["conflicts"] if g["outcome"] != "failed" else 0
        exp[f"{p}.declared_total"] = g["declared_total"]
        exp[f"{p}.baseline_count"] = baseline
        exp[f"{p}.diff_available"] = g["outcome"] == "accepted"
        present = set(g["order"])
        # lookups (Greenhouse Stripe only), from the saved lookup responses
        verdicts = {}
        if key == "greenhouse/stripe" and g["outcome"] != "failed":
            candidates = sorted(i for i, r in prerun.items() if i not in present and r["status"]["value"] != "gone")
            selected = candidates[:20]
            checked = []
            for pid in selected:
                d = run_dir / "lookups" / key / str(pid)
                metas = sorted(d.glob("attempt-*.meta.json")) if d.exists() else []
                if not metas:
                    continue
                m = load_json(metas[-1])
                raw = local(run_dir, m["raw_path"]).read_bytes() if m.get("raw_path") else None
                verdicts[pid] = lookup_verdict(m, raw, pid)
                checked.append(pid)
            unchecked = [i for i in selected if i not in checked]
            exp[f"{p}.lookups.candidates"] = len(candidates)
            exp[f"{p}.lookups.selected"] = len(selected)
            exp[f"{p}.lookups.not_selected_cap"] = len(candidates) - len(selected)
            exp[f"{p}.lookups.checked"] = len(checked)
            exp[f"{p}.lookups.unchecked"] = len(unchecked)
            exp[f"{p}.lookups.unchecked_ids"] = unchecked
            for k, v in verdicts.items():
                exp[f"{p}.lookups.results.{k}"] = v
        gone = [i for i, v in verdicts.items() if v == "gone"]
        live = [i for i, v in verdicts.items() if v == "live"]
        exp[f"{p}.confirmed_gone"] = len(gone)
        exp[f"{p}.lookup_live"] = len(live)
        if g["outcome"] != "accepted":
            for name in ("new", "still_present", "reappeared", "absent", "unresolved",
                         "previously_gone_absent", "changed"):
                exp[f"{p}.{name}"] = None
            exp[f"{p}.new_ids"] = None
            continue
        absent = set(prerun) - present
        prev_gone = {i for i in absent if prerun[i]["status"]["value"] == "gone"}
        new = [i for i in g["order"] if i not in prerun]
        exp[f"{p}.new"] = len(new)
        exp[f"{p}.new_ids"] = new
        exp[f"{p}.still_present"] = sum(1 for i in present & set(prerun) if prerun[i]["status"]["value"] == "live")
        exp[f"{p}.reappeared"] = sum(1 for i in present & set(prerun) if prerun[i]["status"]["value"] != "live")
        exp[f"{p}.absent"] = len(absent)
        exp[f"{p}.previously_gone_absent"] = len(prev_gone)
        exp[f"{p}.unresolved"] = len(absent - set(gone) - set(live) - prev_gone)
        changed = 0
        for i in present & set(prerun):
            now = {f: g["records"][i][f] for f in FIELDS[provider] if f in g["records"][i]}
            before = {f: fact["value"] for f, fact in prerun[i]["facts"].items()}
            if canon(now) != canon(before):
                changed += 1
        exp[f"{p}.changed"] = changed

    budget_hit = any(e.get("limit") for e in ops("attempt-refused") + ops("retry-pending"))
    fatal = bool(ops("worker-error") or ops("startup-stop"))
    exit_name = ("error" if fatal else "budget-exhausted" if budget_hit
                 else "incomplete" if incomplete else "finished")
    exp["exit_code"] = EXIT_CODES[exit_name]
    exp["exit"] = exit_name
    return exp


def leaves(value, path=""):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from leaves(v, f"{path}.{k}" if path else k)
    elif isinstance(value, list) and path.rsplit(".", 1)[-1] in SET_FIELDS:
        yield path, value
    elif isinstance(value, list):
        for i, v in enumerate(value):
            if isinstance(v, dict) and "board" in v:
                yield from leaves({k: x for k, x in v.items() if k != "board"}, f"{path}[{v['board']}]")
            else:
                yield from leaves(v, f"{path}[{i}]")
    else:
        yield path, value


def is_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def compare(summary: dict, exp: dict) -> tuple[list, list, int]:
    """Every recomputed path is compared with the summary; every numeric leaf must be recomputed."""
    mismatches, unverified, checked = [], [], 0
    for path, value in leaves(summary):
        if path not in exp:
            if is_number(value) or path.rsplit(".", 1)[-1] in SET_FIELDS:
                unverified.append((path, value))
            continue
        checked += 1
        expected = exp[path]
        if path.rsplit(".", 1)[-1] in SET_FIELDS and isinstance(value, list) and isinstance(expected, list):
            same = sorted(map(str, value)) == sorted(map(str, expected))
        else:
            same = value == expected and (is_number(value) == is_number(expected))
        if not same:
            mismatches.append((path, value, expected))
    return mismatches, unverified, checked


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--summary", type=Path)
    args = ap.parse_args(argv)
    try:
        summary = load_json(args.summary or args.run_dir / "summary.json")
        exp = recompute(args.run_dir)
    except (Unreadable, OSError, ValueError, KeyError) as err:
        print(f"error: cannot read the evidence: {err}", file=sys.stderr)
        return 2
    mismatches, unverified, checked = compare(summary, exp)
    print(f"summary: {args.summary or args.run_dir / 'summary.json'}")
    print(f"run: {summary.get('run_id')}  mode: {summary.get('mode')}")
    print(f"values compared: {checked}")
    for path, reported, expected in mismatches:
        print(f"MISMATCH {path}: summary claims {reported!r}; recomputed from trace and evidence: {expected!r}")
    for path, reported in unverified:
        print(f"UNVERIFIED {path}: summary reports {reported!r}; this checker cannot recompute it")
    if mismatches or unverified:
        print(f"RESULT: FAIL ({len(mismatches)} mismatch(es), {len(unverified)} unverified)")
        return 1
    print("RESULT: PASS (every numeric result recomputed and equal)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
