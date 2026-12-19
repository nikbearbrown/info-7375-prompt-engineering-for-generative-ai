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
CLAIM_RE = re.compile(r"^- (still_listed|new|location|sponsorship|pay): (VERIFIED|NOT VERIFIED|NOT CHECKED): (.*)$", re.M)
WATCHER_RE = re.compile(r"^- Watcher ([A-Z]): .*; lookups (\d+)$", re.M)
FRESH_RE = re.compile(r"^- `([^`]+)` .* answered (\d{3}) at (\S+)$", re.M)
MONEY_RE = re.compile(r"\$([0-9][0-9,]*)")
SERVED_RE = re.compile(r"served this posting at (\S+)")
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
    md_claims, md_says = {}, {}
    for blk in blocks:
        h = HEAD_RE.match(blk)
        if h:
            for cm in CLAIM_RE.finditer(blk):
                md_claims[(h.group(1), cm.group(1))] = cm.group(2)
                md_says[(h.group(1), cm.group(1))] = cm.group(3)
    for (posting, typ), res in results.items():
        if md_claims.get((posting, typ)) != WORD[res]:
            findings.append(f"report.md {posting} {typ}: {md_claims.get((posting, typ))}, verified.json says {WORD[res]}")
    findings += check_claim_words(run_dir, rep, md_says)
    findings += check_lookups_and_fresh(run_dir, project, rep, md)
    return findings


def check_claim_words(run_dir, rep, md_says):
    """What each claim line says, against the saved claims, check results and lookups (added after the
    review of ee1ce0b, finding 3: a pay number changed in both copies used to pass)."""
    out, verified, claimed, asked = [], {}, {}, {}
    for wd in run_dir.iterdir():
        if (wd / "verified.json").exists():
            verified.update({(r["posting"], r["type"]): r for r in _load(wd / "verified.json")})
            claimed.update({(c["posting"], c["type"]): c for c in _load(wd / "claims.json")})
            for line in (wd / "lookups.jsonl").read_text().splitlines():
                if line.strip():
                    l = json.loads(line)
                    asked[l["posting"]] = l
    for k in rep["kept"]:
        for c in k["claims"]:
            key = (k["posting"], c["type"])
            if md_says.get(key) != c["says"]:
                out.append(f"report.md {k['posting']} {c['type']}: the line differs from report.json's")
            r, cl = verified.get(key), claimed.get(key)
            if r is None or cl is None:
                out.append(f"report.json {k['posting']} {c['type']}: no saved claim or check result")
                continue
            if c["type"] == "pay" and r["result"] == "verified" and cl["value"]:
                said = [float(x.replace(",", "")) for x in MONEY_RE.findall(c["says"])[:2]]
                if said != [r["evidence"]["min"], r["evidence"]["max"]]:
                    out.append(f"report.json {k['posting']} pay: says {said}, the check recomputed "
                               f"{[r['evidence']['min'], r['evidence']['max']]}")
            if c["type"] == "still_listed" and r["result"] == "verified":
                m = SERVED_RE.search(c["says"])
                lk = asked.get(k["posting"])
                if not m or not lk or m.group(1) != lk["asked_at"] or lk.get("status") != 200:
                    out.append(f"report.json {k['posting']} still_listed: the time or answer does not match lookups.jsonl")
            if c["type"] == "new":
                if c["says"].startswith("new to the notes") != bool(cl["value"]):
                    out.append(f"report.json {k['posting']} new: says {c['says'][:30]!r}, the claim's value is {cl['value']}")
    return out


def check_lookups_and_fresh(run_dir, project, rep, md):
    """The lookup counts and the fresh-is-not-true list, recomputed from lookups.jsonl and the notes each
    watcher read (finding 3)."""
    out, expected = [], set()
    md_counts = {w: int(n) for w, n in WATCHER_RE.findall(md)}
    for wd in sorted(p for p in run_dir.iterdir() if (p / "lookups.jsonl").exists()):
        w = wd.name
        lines = [json.loads(l) for l in (wd / "lookups.jsonl").read_text().splitlines() if l.strip()]
        if rep["lookups"].get(w) != len(lines):
            out.append(f"report.json lookups for watcher {w}: {rep['lookups'].get(w)}, lookups.jsonl has {len(lines)}")
        if md_counts.get(w) != len(lines):
            out.append(f"report.md lookups for watcher {w}: {md_counts.get(w)}, lookups.jsonl has {len(lines)}")
        nr = _load(wd / "notes-read.json")
        read = _load(project / nr.get("memory", "runs/memory") / f"notes-v{nr['version']:04d}.json")
        for l in lines:
            before = read["postings"].get(l["posting"])
            if l.get("status") == 404 and before and before["status"]["value"] in ("listed", "not-listed"):
                expected.add((l["posting"], l["asked_at"]))
    got = {(f["posting"], f["asked_at"]) for f in rep["fresh_is_not_true"]}
    if any(f.get("lookup_status") != 404 for f in rep["fresh_is_not_true"]):
        out.append("report.json fresh_is_not_true: an entry whose lookup is not a 404")
    if got != expected:
        out.append(f"report.json fresh_is_not_true: {len(got)} entries, the lookups and notes give {len(expected)}")
    md_fresh = {(p, at) for p, code, at in FRESH_RE.findall(md) if code == "404"}
    if any(code != "404" for _, code, _ in FRESH_RE.findall(md)):
        out.append("report.md fresh-is-not-true: a line whose answer is not 404")
    if md_fresh != expected:
        out.append(f"report.md fresh-is-not-true: {len(md_fresh)} lines, the lookups and notes give {len(expected)}")
    return out
