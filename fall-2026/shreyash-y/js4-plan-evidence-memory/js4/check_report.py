"""P10 check-report (edge E10): recompute the report from the saved files and compare.

It imports nothing from the code that wrote the report (js4/report.py, js4/watcher.py, js4/claims.py)
and reads the notes versions as plain JSON files. Counts are recounted from the raw bytes with JS2's
independent parser (jsagent/check.py). Every number in report.md is read back out of the Markdown
and compared with report.json, so a number changed in either copy is found (PLAN.md v2, F5).

  python3 -m js4 check-report runs/<run> [--report-json F --report-md F]   (exit 1 on any finding)"""
import json
import pathlib
import re

from jsagent import check as js2check

ROW_RE = re.compile(r"^\| (\S+) \| ([A-Z]) \| (\S+) \| (\S+) \| (\S+) \| (\S+) \| (\S+) \| (\S+) \|$", re.M)
CLAIM_RE = re.compile(r"^- (still_listed|new|location|sponsorship|pay): (VERIFIED|NOT VERIFIED|NOT CHECKED): ", re.M)
HEAD_RE = re.compile(r"^### `([^`]+)`", re.M)
WORD = {"verified": "VERIFIED", "failed": "NOT VERIFIED", "not-checked": "NOT CHECKED"}


def _load(p):
    return json.loads(pathlib.Path(p).read_text())


def _num(s):
    return None if s == "-" else int(s)


def recount(run_dir, project):
    """Per board: fetched, new, not listed today, gone and returned, from saved bytes and notes files."""
    out = {}
    for wd in sorted(p for p in run_dir.iterdir() if p.is_dir() and (p / "observations.json").exists()):
        w = wd.name
        ended = _load(wd / "ended.json")
        nr = _load(wd / "notes-read.json")
        mem = project / nr.get("memory", "runs/memory")
        read_v = nr["version"]
        read = _load(mem / f"notes-v{read_v:04d}.json")
        written = (_load(mem / f"notes-v{ended['version']:04d}.json")
                   if ended.get("version") is not None else None)
        loop_dir = wd / "collect" / f"{run_dir.name}-{w}"
        summary = _load(loop_dir / "summary.json")
        for b in summary["boards"]:
            token, ats = b["token"], b["ats"]
            row = {"watcher": w, "status": b["status"], "fetched": None, "new": None, "not_listed": None,
                   "gone": None, "returned": None}
            if b["status"] == "ok":
                data = json.loads((project / b["raw_files"][-1]).read_bytes())
                ids = js2check.raw_ids(ats, data)
                row["fetched"] = js2check.count_raw(ats, data)
                known = {r["id"]: r for r in read["postings"].values() if r["board"] == token}
                last_ok = (read["boards"].get(token) or {}).get("last_ok") or {}
                if last_ok.get("listed_count") and len(ids) < last_ok["listed_count"] / 2:
                    row["status"] = "suspect"
                else:
                    row["new"] = len(ids - set(known))
                    row["not_listed"] = sum(1 for i, r in known.items() if i not in ids and r["status"]["value"] != "gone")
                    row["returned"] = sum(1 for i, r in known.items() if i in ids and r["status"]["value"] != "listed")
            elif b["status"] == "empty":
                row["fetched"] = 0
            if written is not None:
                row["gone"] = sum(1 for k, r in written["postings"].items() if r["board"] == token
                                  and r["status"]["value"] == "gone"
                                  and read["postings"].get(k, {}).get("status", {}).get("value") != "gone")
            out[b["name"]] = row
    return out


def check(run_dir, project, report_json=None, report_md=None):
    run_dir, project = pathlib.Path(run_dir), pathlib.Path(project)
    rep = _load(report_json or run_dir / "report.json")
    md = pathlib.Path(report_md or run_dir / "report.md").read_text()
    findings = []
    truth = recount(run_dir, project)
    # 1. report.json against the recount
    for b in rep["boards"]:
        t = truth.get(b["board"])
        if t is None:
            findings.append(f"{b['board']}: in the report but not in any saved run summary")
            continue
        for k in ("watcher", "status", "fetched", "new", "not_listed", "gone", "returned"):
            if b.get(k) != t[k]:
                findings.append(f"report.json {b['board']} {k}: the report says {b.get(k)}, the saved files give {t[k]}")
    missing = set(truth) - {b["board"] for b in rep["boards"]}
    if missing:
        findings.append(f"boards left out of the report: {sorted(missing)}")
    # 2. report.md against report.json, number by number
    rows = {m.group(1): m.groups() for m in ROW_RE.finditer(md) if m.group(1) not in ("Board", "---")}
    for b in rep["boards"]:
        g = rows.get(b["board"])
        if g is None:
            findings.append(f"report.md has no row for {b['board']}")
            continue
        vals = dict(zip(("board", "watcher", "status", "fetched", "new", "not_listed", "gone", "returned"), g))
        for k in ("watcher", "status"):
            if vals[k] != str(b[k]):
                findings.append(f"report.md {b['board']} {k}: {vals[k]}, report.json says {b[k]}")
        for k in ("fetched", "new", "not_listed", "gone", "returned"):
            if _num(vals[k]) != b[k]:
                findings.append(f"report.md {b['board']} {k}: {vals[k]}, report.json says {b[k]}")
    m = re.search(r"Exit: `([^`]+)`", md)
    if not m or m.group(1) != rep["exit"]:
        findings.append(f"report.md exit {m.group(1) if m else None}, report.json says {rep['exit']}")
    # 3. every claim's result against verified.json, in both copies
    results = {}
    for wd in run_dir.iterdir():
        if (wd / "verified.json").exists():
            for r in _load(wd / "verified.json"):
                results[(r["posting"], r["type"])] = r["result"]
    for k in rep["kept"]:
        for c in k["claims"]:
            saved = results.get((k["posting"], c["type"]))
            if saved != c["result"]:
                findings.append(f"report.json {k['posting']} {c['type']}: {c['result']}, verified.json says {saved}")
    blocks = re.split(r"(?=^### `)", md, flags=re.M)
    md_claims = {}
    for blk in blocks:
        h = HEAD_RE.match(blk)
        if h:
            for cm in CLAIM_RE.finditer(blk):
                md_claims[(h.group(1), cm.group(1))] = cm.group(2)
    for (posting, typ), res in results.items():
        if md_claims.get((posting, typ)) != WORD[res]:
            findings.append(f"report.md {posting} {typ}: {md_claims.get((posting, typ))}, verified.json says {WORD[res]}")
    return findings
