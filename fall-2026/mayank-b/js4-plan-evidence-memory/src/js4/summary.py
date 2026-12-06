"""S10 (summary + narration) and S11 (the summary check).

S10's facts come from the watchers' report.json files (what the agent says it did).
S11 recomputes the same facts with DIFFERENT code from the lower-level files: the trace's observations,
records.jsonl rows, the memory version file the watcher read, liveness.json, checks.jsonl and
state/rejections.jsonl. It never reads facts.json to get a value; it reads facts.json and summary.md
only to know which numbers were CLAIMED. A shared assumption both routes could still get wrong is
named in EVIDENCE-MATRIX.md (both trust that a watcher wrote every file it says it wrote).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import policy

FACT_LINE = re.compile(r"^- `(?P<key>[A-Za-z0-9_./:-]+)`: (?P<value>-?\d+)\s*$")


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()] if path.exists() else []


# ---- S10: facts as the agent reports them --------------------------------------------------
def facts_from_reports(run_dir: Path) -> dict:
    f = {}
    for w in ("W-GH", "W-AS"):
        rp = run_dir / w / "report.json"
        if not rp.exists():
            continue
        r = json.loads(rp.read_text(encoding="utf-8"))
        dif = json.loads((run_dir / w / "diff.json").read_text(encoding="utf-8"))
        live = json.loads((run_dir / w / "liveness.json").read_text(encoding="utf-8")) if (run_dir / w / "liveness.json").exists() else []
        for b in r["boards"]:
            k = b["board"]
            if b["result"] != "ok":
                f[f"{k}.fetch_error"] = 1
                continue
            d = dif["boards"][k]
            f[f"{k}.postings"] = b["postings"]
            f[f"{k}.new"] = len(d["new"])
            f[f"{k}.missing"] = len(d["missing"])
            for res in ("gone", "listed", "uncertain", "unchecked"):
                f[f"{k}.missing_{res}"] = sum(1 for x in live if x["board"] == k and x.get("role", "missing") == "missing" and x["result"] == res)
        f[f"{w}.claude_calls"] = r["claude_calls"]
        f[f"{w}.call_failed"] = r["call_failed"]
        f[f"{w}.stale_rejections"] = sum(1 for a in r["memory_write"]["attempts"] if a["result"].startswith("rejected"))
        f[f"{w}.memory_version_written"] = r["memory_write"].get("version", -1)
        for row in _jsonl(run_dir / w / "checks.jsonl"):
            kk = f"{w}.checks.{row['field']}.{row['verdict']}"
            f[kk] = f.get(kk, 0) + 1
    return dict(sorted(f.items()))


def render(run_id: str, facts: dict, mode: str) -> str:
    head = [f"# Run {run_id}", "",
            f"Mode: **{mode}**" + (" (day 1 replays the responses JS3 saved at 2026-11-26T02:20:27Z; nothing was fetched)" if mode == "replay" else ""),
            "", "Every number below is checked by S11 (`summary-check.json`) against the trace, records, liveness and checks files.", ""]
    return "\n".join(head + [f"- `{k}`: {v}" for k, v in facts.items()]) + "\n"


def narration_prompt(facts: dict) -> str:
    return ("Write one short paragraph (at most 120 words) summarizing this job-board watcher run for the job seeker's "
            "own review. Use ONLY the numbers given; do not compute new ones. Facts (JSON):\n" + json.dumps(facts))


# ---- S11: recompute from the lower-level files -----------------------------------------------
def recompute(root: Path, run_dir: Path) -> dict:
    out = {}
    for w in ("W-GH", "W-AS"):
        wd = run_dir / w
        if not wd.exists():
            continue
        trace = _jsonl(wd / "trace.jsonl")
        records = _jsonl(wd / "records.jsonl")
        dif = json.loads((wd / "diff.json").read_text(encoding="utf-8"))
        vread = dif["memory_version_read"]
        mem_read = json.loads((root / f"state/versions/memory.v{vread:04d}.json").read_text(encoding="utf-8"))
        obs = {}
        for t in trace:
            if t["step"] == "S2" and t["event"] == "observation":
                obs[t["board"]] = t                       # the last observation per board decides
        for board, t in obs.items():
            if t.get("kind") != "ok":
                out[f"{board}.fetch_error"] = 1
                continue
            ids_today = {r["id"] for r in records if r["board"] == board}
            out[f"{board}.postings"] = t["postings"]
            known = [p for p in mem_read["postings"].values() if p["board"] == board]
            if board not in mem_read["boards"]:
                new, missing = set(), set()
            else:
                new = ids_today - {p["id"] for p in known}
                missing = {p["id"] for p in known if p["facts"]["status"]["value"] == "listed"} - ids_today
            out[f"{board}.new"] = len(new)
            out[f"{board}.missing"] = len(missing)
            live = json.loads((wd / "liveness.json").read_text(encoding="utf-8")) if (wd / "liveness.json").exists() else []
            for res in ("gone", "listed", "uncertain", "unchecked"):
                out[f"{board}.missing_{res}"] = sum(1 for x in live if x["board"] == board and x["id"] in missing and x["result"] == res)
        claim_files = list((wd / "claims").glob("*.json")) if (wd / "claims").exists() else []
        out[f"{w}.claude_calls"] = len(claim_files)
        ok_keys = {c["key"] for c in _jsonl(wd / "claims.jsonl")}
        out[f"{w}.call_failed"] = len(claim_files) - len(ok_keys)
        rej = [r for r in _jsonl(root / "state/rejections.jsonl") if r["run"] == run_dir.name and r["writer"] == w and r["store"] == "memory"]
        out[f"{w}.stale_rejections"] = len(rej)
        written = [t for t in trace if t["event"] == "memory-written"]
        out[f"{w}.memory_version_written"] = written[-1]["version"] if written else -1
        for row in _jsonl(wd / "checks.jsonl"):
            k = f"{w}.checks.{row['field']}.{row['verdict']}"
            out[k] = out.get(k, 0) + 1
    return dict(sorted(out.items()))


IGNORE_NUM = re.compile(r"\b\d{4}-\d{2}-\d{2}(?:T[\d:.]+Z?)?\b|\b\d{1,2}:\d{2}\b|\bv\d+\b")


def check(root: Path, run_dir: Path, summary_text: str, narration_text: str | None) -> dict:
    truth = recompute(root, run_dir)
    rows, ok = [], True
    for line in summary_text.splitlines():
        m = FACT_LINE.match(line)
        if not m:
            continue
        k, v = m["key"], int(m["value"])
        t = truth.get(k)
        good = t == v
        ok &= good
        rows.append({"where": "summary.md", "key": k, "claimed": v, "recomputed": t, "pass": good})
    for k in truth:
        if not any(r["key"] == k for r in rows):
            rows.append({"where": "summary.md", "key": k, "claimed": None, "recomputed": truth[k], "pass": False, "why": "missing from summary"})
            ok = False
    narr = []
    if narration_text is not None:
        values = set(truth.values())
        for m in re.finditer(r"(?<![\w.])\d[\d,]*(?![\w.]*\d)", IGNORE_NUM.sub(" ", narration_text)):
            n = int(m.group(0).replace(",", ""))
            good = n in values
            ok &= good
            narr.append({"where": "narration", "number": n, "context": narration_text[max(0, m.start() - 40):m.end() + 40],
                         "pass": good, "why": "" if good else "no recomputed fact has this value"})
    return {"pass": ok, "summary_rows": rows, "narration_numbers": narr,
            "rule": "every `key`: number line must equal the value recomputed from the trace/records/memory/liveness/checks files; "
                    "every number in the narration must equal some recomputed value (dates, times and version tags ignored)"}
