#!/usr/bin/env python3
"""S12: independent checks of one run (PLAN.md v1.1, sections 2, 4 and 8).

usage (from this folder):
  python3 s12_checks.py --run-id <id> [--earlier <run-id>] [--runs-dir runs] [--memory-dir memory] [--checks-dir checks]
  python3 s12_checks.py ... --no-record     # for copies: do not append to the write log

This file imports NONE of the agent's code (not watcher, claims, shared_memory, nor JS2's
providers or JS3's filter). It re-reads the saved files with its own small readers, so a
bug in the code that produced a number cannot also hide it here. It recomputes:

  1. trace against raw files: every observation's sha256 equals its saved file's
  2. summary against recomputation: every number in summary.json "counts" is recounted from
     the raw listing and the memory snapshot the run started from (the planted-error check)
  3. claims against the source: each cited JSON path resolves, belongs to the claimed posting,
     and its excerpt equals the source value's slice
  4. lookups: each saved lookup file's sha256 and HTTP status match the record
  5. memory chain: snapshots v1..vN exist, match the write log's sha256, and the current file
     equals the newest snapshot (postings and notes)
  6. notes: no 20-character run of a posting's raw text appears outside quoted_untrusted
  7. two-run diff (with --earlier): per board, postings in one run's raw listing and not the other's
  8. negative claims (added 2026-12-05, PLAN.md section 10, entry A): every "not stated" claim
     is searched for again with S12's OWN rules. A field that states the thing (a pay-range
     block or compensation field with an amount, a location field or isRemote/workplaceType
     saying Remote, visa or work-authorization wording) is a CONTRADICTION, reported as a
     problem. Text that only might be about it (a currency amount elsewhere, "remote" in the
     description, the word "visa", export-control or citizenship wording) is UNVERIFIED, listed
     in checks.json but not a failure. "Holds" means nothing was found; it is not a proof.

Writes checks/<run-id>/checks.json (create-only) and, unless --no-record, appends one
"verification" record to memory/write-log.jsonl while holding memory/postings.lock.
Exit code 0: every check passed. 1: at least one mismatch. 2: cannot check.
"""
import argparse
import datetime
import fcntl
import hashlib
import html
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Check 8's own rules. They are written here, separately from the agent's claims.py.
MONEY = re.compile(r"(?:[A-Z]{1,3})?[$£€¥₹₩]\s?\d[\d,.]*|\b\d[\d,.]*\s?(?:USD|GBP|EUR|CAD|CHF|JPY|SGD|AUD|INR|KRW|SEK|NOK|DKK|PLN|ILS)\b")
REMOTE = re.compile(r"\bremote\b", re.I)
VISA_CLEAR = re.compile(r"visa sponsorship|sponsor\w*\W+(?:\w+\W+){0,3}?visas?\b|\bvisas?\W+(?:\w+\W+){0,2}?sponsor|\bH-?1B\b"
                        r"|green card|work authori[sz]ation|employment authori[sz]ation|authori[sz]ed to work|eligible to work", re.I)
VISA_MAYBE = re.compile(r"\bvisas?\b|immigration|export[- ]control|\bITAR\b|U\.S\. persons?\b|\bcitizen\w*|permanent resident"
                        r"|security clearance|right to work|work permit", re.I)
COMP_FIELDS = ("compensationTierSummary", "scrapeableCompensationSalarySummary", "summaryComponents", "compensationTiers")


def plain(s):
    t = html.unescape(html.unescape(s or ""))
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)).strip()


def around(text, m, width=60):
    return text[max(0, m.start() - width):m.end() + width]


def negative_check(job, claim):
    """Check 8 for one "not stated" claim: ("contradicted" | "unverified" | "holds", reason, excerpt)."""
    kind = claim["type"]
    text = plain(job.get("content") or job.get("descriptionHtml") or job.get("descriptionPlain"))
    if kind == "pay":
        content = html.unescape(html.unescape(job.get("content") or ""))
        k = content.find("pay-range")
        if k >= 0:
            end = content.find("</div>", k)
            block = plain(content[k:end if end > k else k + 1500])
            m = MONEY.search(block)
            if m:
                return "contradicted", "the pay-range block states an amount", block[:120]
        comp = job.get("compensation") or {}
        for f in COMP_FIELDS:
            if comp.get(f) not in (None, "", [], {}):
                return "contradicted", f"compensation.{f} is not empty", json.dumps(comp[f], ensure_ascii=False)[:120]
        m = MONEY.search(text)
        if m:
            return "unverified", "the text has a currency amount that may not be this role's pay", around(text, m)
        return "holds", "", ""
    if kind == "remote":
        if job.get("isRemote") is True or str(job.get("workplaceType") or "").lower() == "remote":
            return "contradicted", "isRemote or workplaceType says remote", f"isRemote={job.get('isRemote')!r}, workplaceType={job.get('workplaceType')!r}"
        loc = job.get("location")
        locs = [loc.get("name") if isinstance(loc, dict) else loc] + [(s or {}).get("location") for s in job.get("secondaryLocations") or []]
        for v in locs:
            if isinstance(v, str) and REMOTE.search(v):
                return "contradicted", "a location field says Remote", v
        m = REMOTE.search(text) or REMOTE.search(job.get("title") or "")
        if m:
            src = text if REMOTE.search(text) else job.get("title") or ""
            return "unverified", "the title or description mentions 'remote', which may not be about this role", around(src, m)
        return "holds", "", ""
    if kind == "sponsorship":
        m = VISA_CLEAR.search(text)
        if m:
            return "contradicted", "the description has visa or work-authorization wording", around(text, m)
        m = VISA_MAYBE.search(text)
        if m:
            return "unverified", "the description has wording that may concern visas or eligibility", around(text, m)
        return "holds", "", ""
    return "unverified", f"S12 has no re-search rule for a {kind!r} claim", ""


def sha(b):
    return hashlib.sha256(b).hexdigest()


def path_value(doc, path):
    value = doc
    for name, index in re.findall(r"([A-Za-z_]+)|\[(\d+)\]", path):
        value = value[name] if name else value[int(index)]
    return value


def read_json(p):
    return json.loads(Path(p).read_bytes())


def listing_ids(raw_bytes, board):
    return {f"{board}:{j['id']}" for j in json.loads(raw_bytes)["jobs"]}


def remembered(snapshot, board):
    """Keys for this board in a memory snapshot, and which are listed (latest listing fact)."""
    known, listed = set(), set()
    for key, p in snapshot["postings"].items():
        if p.get("board") != board:
            continue
        known.add(key)
        last = [f["type"] for f in p["facts"] if f["type"] in ("listed", "not_listed")]
        if last and last[-1] == "listed":
            listed.add(key)
    return known, listed


def check_worker(wdir, memory_dir, problems, report):
    w = wdir.name
    summary, load = read_json(wdir / "summary.json"), read_json(wdir / "load.json")
    trace = [json.loads(x) for x in (wdir / "trace.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    board = load["board"]
    # 1. trace against raw files
    obs = [e for e in trace if e.get("event") == "observation" and e.get("raw_file")]
    for e in obs:
        f = wdir / e["raw_file"]
        if not f.is_file() or sha(f.read_bytes()) != e["sha256"]:
            problems.append(f"{w}: trace sha256 for {e['raw_file']} does not match the saved file")
    reqs = sum(1 for e in trace if e.get("event") == "request")
    if reqs != summary["requests_used"]:
        problems.append(f"{w}: summary.requests_used = {summary['requests_used']}, the trace shows {reqs} requests")
    listing = [e for e in obs if e.get("step") == "S2" and e.get("http_status") == 200]
    if summary["status"] != "finished" or not listing:
        report[w] = {"status": summary["status"], "checked": "only the trace: the worker did not finish"}
        return
    raw = (wdir / listing[-1]["raw_file"]).read_bytes()
    today = listing_ids(raw, board)
    snap = memory_dir / f"postings.v{load['postings_version']}.json"
    known, listed_v = remembered(read_json(snap), board)
    # 2. summary against recomputation
    recomputed = {"postings": len(json.loads(raw)["jobs"]), "new": len(today - known),
                  "reappeared": len(today & (known - listed_v)), "still_listed": len(today & listed_v),
                  "not_listed": len(listed_v - today), "listed_in_memory": len(listed_v)}
    for k, v in recomputed.items():
        if summary["counts"].get(k) != v:
            problems.append(f"{w}: summary.counts.{k} = {summary['counts'].get(k)}, recomputed {v} from the raw listing and {snap.name}")
    suspicious = bool(listed_v) and (recomputed["not_listed"] > 0.5 * len(listed_v) or not today)
    if summary.get("suspicious_drop") != suspicious:
        problems.append(f"{w}: summary.suspicious_drop = {summary.get('suspicious_drop')}, recomputed {suspicious}")
    # 3. claims against the source
    cl = read_json(wdir / "claims.json")
    doc, raw_sha, n_field = json.loads(raw), sha(raw), 0
    by_id = {str(j.get("id")): j for j in doc["jobs"]}
    negative = {"checked": 0, "holds": 0, "unverified": [], "contradicted": []}
    for c in cl["claims"]:
        ev = c.get("evidence") or {}
        if c.get("status") == "not stated":
            # 8. negative claims, re-searched with S12's own rules
            negative["checked"] += 1
            job = by_id.get(c["posting_id"])
            verdict, reason, excerpt = ("unverified", "the posting is not in the raw listing", "") if job is None else negative_check(job, c)
            if verdict == "holds":
                negative["holds"] += 1
            else:
                negative[verdict].append({"posting_key": c["posting_key"], "type": c["type"], "reason": reason, "excerpt": excerpt})
                if verdict == "contradicted":
                    problems.append(f"{w}: {c['posting_key']} {c['type']} is claimed 'not stated', but {reason}: {excerpt!r}")
        if c["type"] == "not_listed":
            if c["posting_key"] in today:
                problems.append(f"{w}: {c['posting_key']} is claimed not listed but is in the raw listing")
            continue
        if c["type"] == "lookup" or not ev.get("items"):
            continue
        n_field += 1
        if ev.get("raw_sha256") != raw_sha:
            problems.append(f"{w}: claim {c['type']} for {c['posting_key']} cites a different raw file")
            continue
        for it in ev["items"]:
            m = re.match(r"jobs\[(\d+)\]", it["json_path"])
            try:
                job, value = doc["jobs"][int(m.group(1))], path_value(doc, it["json_path"])
            except (AttributeError, KeyError, IndexError, TypeError):
                problems.append(f"{w}: {c['posting_key']} {c['type']}: path {it['json_path']} does not resolve")
                continue
            if str(job.get("id")) != c["posting_id"]:
                problems.append(f"{w}: {c['type']} claim for {c['posting_key']} cites {it['json_path']}, which is posting {job.get('id')}")
            got = value[it["start"]:it["end"]] if isinstance(value, str) else json.dumps(value)
            if got != it["excerpt"]:
                problems.append(f"{w}: {c['posting_key']} {c['type']}: excerpt differs from the source at {it['json_path']}")
    if summary.get("claims_kept") != len(cl["claims"]):
        problems.append(f"{w}: summary.claims_kept = {summary.get('claims_kept')}, claims.json has {len(cl['claims'])}")
    # 4. lookups
    lk = read_json(wdir / "lookups.json")
    for x in lk.get("lookups", []):
        if x.get("raw_file"):
            f = wdir / x["raw_file"]
            if not f.is_file() or sha(f.read_bytes()) != x.get("raw_sha256") or f"-http{x.get('status')}." not in x["raw_file"]:
                problems.append(f"{w}: lookup file for {x['key']} does not match its record")
            want = {200: "listed (lookup)", 404: "gone (lookup)"}.get(x.get("status"), "unknown")
            if x["outcome"] != want:
                problems.append(f"{w}: lookup {x['key']} outcome {x['outcome']!r}, status {x.get('status')} means {want!r}")
    for o, n in summary.get("lookups", {}).items():
        if n != sum(1 for x in lk.get("lookups", []) if x["outcome"] == o):
            problems.append(f"{w}: summary.lookups[{o!r}] = {n} does not match lookups.json")
    # 6. notes from this worker in this run
    notes = read_json(memory_dir / "notes.json")["notes"]
    # The posting's text fields only. Its id is the identifier the agent uses as a key, not posting prose
    # (review/IMPLEMENTATION-NOTES.md, note 4).
    def text_fields(j):
        loc = j.get("location")
        parts = [j.get("title"), loc.get("name") if isinstance(loc, dict) else loc, j.get("content"), j.get("descriptionHtml"),
                 j.get("descriptionPlain"), ((j.get("compensation") or {}).get("compensationTierSummary"))]
        parts += [(s or {}).get("location") for s in j.get("secondaryLocations") or []]
        return "\n".join(p for p in parts if isinstance(p, str))
    texts = {f"{board}:{j['id']}": text_fields(j) for j in doc["jobs"]}
    for note in (x for x in notes if x.get("worker") == board and x.get("run") == wdir.parent.name):
        outside = json.dumps({k: v for k, v in note.items() if k != "quoted_untrusted"}, ensure_ascii=False)
        src = texts.get(note.get("posting_key"), "")
        for i in range(0, max(0, len(outside) - 19)):
            if outside[i:i + 20] in src and not re.fullmatch(r"[\w:.-]+", outside[i:i + 20]):
                problems.append(f"{w}: a note for {note['posting_key']} has posting text outside quoted_untrusted: {outside[i:i + 20]!r}")
                break
    negative_summary = {"checked": negative["checked"], "holds": negative["holds"], "unverified": len(negative["unverified"]),
                        "contradicted": len(negative["contradicted"]), "unverified_cases": negative["unverified"],
                        "contradicted_cases": negative["contradicted"]}
    report[w] = {"status": summary["status"], "recomputed": recomputed, "field_claims_checked": n_field,
                 "negative_claims": negative_summary,
                 "lookups_checked": len(lk.get("lookups", [])), "postings_version_started": load["postings_version"],
                 "memory_versions_written": [a.get("new_version") for a in read_json(wdir / "memory-write.json")["attempts"] if a.get("accepted")],
                 "notes_versions_written": [a.get("new_version") for a in read_json(wdir / "notes-write.json")["attempts"] if a.get("accepted")]}


def check_chain(memory_dir, problems):
    log = [json.loads(x) for x in (memory_dir / "write-log.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    out = {}
    for name in ("postings", "notes"):
        acc = [r for r in log if r.get("store") == name and r.get("event") == "accepted"]
        versions = [r["new_version"] for r in acc]
        if versions != list(range(1, len(versions) + 1)):
            problems.append(f"memory: {name} accepted versions are {versions}, not 1..{len(versions)} in order")
        for r in acc:
            snap = memory_dir / r["snapshot"]
            if not snap.is_file() or sha(snap.read_bytes()) != r["sha256"]:
                problems.append(f"memory: {name} snapshot {r['snapshot']} does not match the write log")
        cur = memory_dir / f"{name}.json"
        if acc and sha(cur.read_bytes()) != acc[-1]["sha256"]:
            problems.append(f"memory: {name}.json differs from its newest logged snapshot")
        out[name] = {"versions": versions, "rejected_writes": sum(1 for r in log if r.get("store") == name and r.get("event") == "rejected")}
    return out


def two_run_diff(runs_dir, run_id, earlier):
    out = {}
    for wdir in sorted((runs_dir / run_id).iterdir()):
        e = runs_dir / earlier / wdir.name
        def raw_of(d):
            obs = [json.loads(x) for x in (d / "trace.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
            ok = [o for o in obs if o.get("step") == "S2" and o.get("http_status") == 200]
            return (d / ok[-1]["raw_file"]).read_bytes() if ok else None
        now_raw, then_raw = raw_of(wdir), (raw_of(e) if e.is_dir() else None)
        if now_raw is None or then_raw is None:
            out[wdir.name] = "not available: one of the runs has no listing"
            continue
        board = read_json(wdir / "load.json")["board"]
        a, b = listing_ids(then_raw, board), listing_ids(now_raw, board)
        out[wdir.name] = {"earlier": earlier, "earlier_count": len(a), "now_count": len(b), "only_now": len(b - a),
                          "only_earlier": len(a - b), "in_both": len(a & b)}
    return out


def record(memory_dir, rec):
    fd = os.open(memory_dir / "postings.lock", os.O_RDONLY)          # the same stable lock file as the workers
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        line = (json.dumps(rec, sort_keys=True) + "\n").encode("utf-8")
        lf = os.open(memory_dir / "write-log.jsonl", os.O_WRONLY | os.O_APPEND)
        try:
            os.write(lf, line)
            os.fsync(lf)
        finally:
            os.close(lf)
    finally:
        fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def main(argv=None):
    ap = argparse.ArgumentParser(description="S12: independent checks of one run.")
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--earlier", help="an earlier run id, for the two-run diff")
    ap.add_argument("--runs-dir", default=str(HERE / "runs"))
    ap.add_argument("--memory-dir", default=str(HERE / "memory"))
    ap.add_argument("--checks-dir", default=str(HERE / "checks"))
    ap.add_argument("--no-record", action="store_true", help="do not append to the write log (for copies)")
    a = ap.parse_args(argv)
    runs_dir, memory_dir = Path(a.runs_dir), Path(a.memory_dir)
    problems, report = [], {}
    try:
        for wdir in sorted((runs_dir / a.run_id).iterdir()):
            if wdir.is_dir():
                check_worker(wdir, memory_dir, problems, report)
        chain = check_chain(memory_dir, problems)
        diff = two_run_diff(runs_dir, a.run_id, a.earlier) if a.earlier else "not requested"
    except (OSError, ValueError, KeyError) as e:
        print(f"CANNOT CHECK: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    result = "passed" if not problems else "failed"
    out = {"run": a.run_id, "checked_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "result": result, "problems": problems, "workers": report, "memory_chain": chain, "two_run_diff": diff,
           "imports": "none of the agent's code"}
    cdir = Path(a.checks_dir) / a.run_id
    cdir.mkdir(parents=True, exist_ok=True)
    with open(cdir / "checks.json", "x", encoding="utf-8") as f:
        f.write(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    if not a.no_record:
        versions = sorted({v for r in report.values() if isinstance(r, dict) for v in
                           [r.get("postings_version_started")] + r.get("memory_versions_written", []) if v})
        record(memory_dir, {"t": out["checked_at"], "store": "postings", "event": "verification", "who": "S12",
                            "run": a.run_id, "result": result, "postings_versions_checked": versions, "problems": len(problems)})
    print(f"S12 {result.upper()}: {len(problems)} problem(s)  ->  {cdir / 'checks.json'}")
    for p in problems:
        print(f"  - {p}")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
