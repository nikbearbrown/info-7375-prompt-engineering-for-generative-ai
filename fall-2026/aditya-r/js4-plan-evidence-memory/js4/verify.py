"""Independent verifier for the digest (PLAN R7, §8; VERDICT D3).

It shares no code with the generator. It imports only the standard library (test T-V1). It:
- reads each capture itself (gzip, sha256, JSON) and finds captures on disk itself, not from memory;
- renders HTML with its own code (not inherited/rules.py), so a quote must survive a second rendering;
- recomputes board arithmetic from the jobs arrays, and completeness from meta.total;
- scans work-authorization text with a broader pattern than the generator, so a "none found" claim that the
  broader scan contradicts becomes NEEDS_HUMAN_READ, never PASS.

    python -m js4.verify DIGEST.md [--root DIR]   (exit 0 PASS, 3 FAIL)
"""
import gzip
import hashlib
import html
import json
import re
import sys
from datetime import datetime
from functools import lru_cache
from pathlib import Path

FACT_RE = re.compile(r"^- \[(?P<id>F\d{3,})\] (?P<subject>\S+) · (?P<pred>[a-z_]+)(?: \((?P<qual>[^)]*)\))?: "
                     r"\*\*(?P<value>(?:\\.|[^*\\])*)\*\*(?P<rest>.*)$")
SRC_RE = re.compile(r"(?:source|board response|capture|body): (?P<file>\S+) sha256:(?P<sha>[0-9a-f]{12,64})(?: (?P<ptr>/\S+))?")
QUOTE_RE = re.compile(r"“((?:\\.|[^”\\])*)”")
WORDING = {"present": "observed present", "absent_verified": "absent from a verified-complete board",
           "not_observed": "not observed in this response"}
BROAD_AUTH = re.compile(r"sponsor|visa|immigra|authori[sz]|citizen|green card|eligible to work|right to work|"
                        r"work permit|clearance|h-?1b|\bopt\b|\bcpt\b|permanent resident", re.I)
MONEY = re.compile(r"\$\s?(\d[\d,]*)(?:\.\d+)?\s*([kK])?\s*(?:-|–|—|to)\s*\$?\s?(\d[\d,]*)(?:\.\d+)?\s*([kK])?")
WORK = re.compile(r"#LI-(Remote|Hybrid|Onsite)\b|\b(remote|hybrid|on-?site|in[- ]office)\b", re.I)


def unesc(s):
    return re.sub(r"\\(.)", r"\1", s)


# ------------------------------------------------------------------ own reader

def _meta(root, rel):
    man = root / "raw" / "CAPTURES.json"
    if man.exists():
        for c in json.loads(man.read_text(encoding="utf-8"))["captures"]:
            if c["file"] == rel:
                return {"file": rel, "provider": c["provider"], "board": c["board"], "observed_utc": c["captured_utc"],
                        "status": c["status"], "body_sha256": c["body_sha256"]}
    side = root / (rel + ".meta.json")
    if side.exists():
        return json.loads(side.read_text(encoding="utf-8"))
    raise FileNotFoundError(f"no record for {rel}")


def _open(root, rel):
    return _open_cached(str(root), rel)


@lru_cache(maxsize=128)  # captures are create-only, so a cached read cannot go stale within one run
def _open_cached(root_s, rel):
    root = Path(root_s)
    meta = _meta(root, rel)
    raw = (root / rel).read_bytes()
    body = gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw
    sha = hashlib.sha256(body).hexdigest()
    if sha != meta["body_sha256"]:
        raise ValueError(f"{rel}: body hash {sha[:12]} != recorded {meta['body_sha256'][:12]}")
    try:
        data = json.loads(body)
    except ValueError:
        data = None
    return meta, data, sha


def _disk_captures(root):
    metas = []
    man = root / "raw" / "CAPTURES.json"
    if man.exists():
        metas += [_meta(root, c["file"]) for c in json.loads(man.read_text(encoding="utf-8"))["captures"]]
    for d in (root / "raw" / "live", root / "synthetic"):
        if d.exists():
            metas += [json.loads(p.read_text(encoding="utf-8")) for p in sorted(d.glob("*.json.gz.meta.json"))]
    return sorted(metas, key=lambda m: (m["observed_utc"], m["file"]))


def _floor(root):
    p = root / "config" / "budgets.json"
    return json.loads(p.read_text())["ashby_sanity_floor"] if p.exists() else 0.8


def _completeness(meta, data, prev_n, floor):
    if meta["status"] != 200 or not isinstance(data, dict) or not isinstance(data.get("jobs"), list) or not data["jobs"]:
        return "unavailable"
    n = len(data["jobs"])
    if meta["provider"] == "greenhouse":
        m = data.get("meta")
        if isinstance(m, dict) and "total" in m:
            return "verified" if m["total"] == n else "inconsistent"
        return "unverifiable"
    return "suspect_incomplete" if prev_n and n < floor * prev_n else "unverifiable"


def _timeline(root, board_key):
    """[(meta, completeness, ids, data)] for every capture of this board on disk, oldest first."""
    out, prev_n, floor = [], None, _floor(root)
    for m in _disk_captures(root):
        if f"{m['provider']}:{m['board']}" != board_key:
            continue
        meta, data, _ = _open(root, m["file"])
        c = _completeness(meta, data, prev_n, floor)
        ids = {str(j["id"]) for j in data["jobs"]} if c != "unavailable" else set()
        if c != "unavailable":
            prev_n = len(data["jobs"])
        out.append((meta, c, ids, data))
    return out


def _render(provider, job):
    s = (job.get("content") if provider == "greenhouse" else job.get("descriptionHtml")) or ""
    if provider == "greenhouse":
        s = html.unescape(s)
    s = re.sub(r"(?is)<(script|style)\b.*?</\1\s*>", " ", s)
    s = re.sub(r"<[^>]*>", " ", s)
    return " ".join(html.unescape(s).split())


def _dt(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def _agree(claimed, expected):
    """Seam for M5."""
    return claimed == expected


# ------------------------------------------------------------------ board arithmetic

def recompute_board_diff(root, file_a, file_b):
    root = Path(root)
    ma, da, _ = _open(root, file_a)
    mb, db, _ = _open(root, file_b)
    board = f"{mb['provider']}:{mb['board']}"
    tl = _timeline(root, board)
    before = [t for t in tl if t[0]["observed_utc"] < mb["observed_utc"]]
    ids_a = {str(j["id"]) for j in da["jobs"]}
    ids_b = {str(j["id"]) for j in db["jobs"]}
    cb = next(t[1] for t in tl if t[0]["file"] == file_b)
    ever = set().union(*[t[2] for t in before]) if before else set()
    relisted = set()
    for i in ids_b & ever:
        seen, last = False, None
        for meta, c, ids, _ in before:
            if i in ids:
                seen, last = True, "present"
            elif seen and c == "verified":
                last = "absent_verified"
            elif seen and c == "unverifiable":
                last = "not_observed"
        if seen and last == "absent_verified":
            relisted.add(i)
    jobs_b = {str(j["id"]): j for j in db["jobs"]}
    first = ids_b - ever
    earlier_fp = {i for i in first if jobs_b[i].get("first_published")
                  and _dt(jobs_b[i]["first_published"]) < _dt(ma["observed_utc"])}
    gone = ids_a - ids_b
    return {"board": board, "completeness_b": cb,
            "present_in_both_ids": sorted(ids_a & ids_b), "present_in_both": len(ids_a & ids_b),
            "first_observed_by_watch_ids": sorted(first), "first_observed_by_watch": len(first),
            "absent_from_verified_complete_board_ids": sorted(gone) if cb == "verified" else [],
            "absent_from_verified_complete_board": len(gone) if cb == "verified" else 0,
            "not_observed_in_response_ids": sorted(gone) if cb == "unverifiable" else [],
            "not_observed_in_response": len(gone) if cb == "unverifiable" else 0,
            "relisted_on_board_ids": sorted(relisted), "relisted_on_board": len(relisted),
            "first_observed_with_earlier_employer_first_published_ids": sorted(earlier_fp),
            "first_observed_with_earlier_employer_first_published": len(earlier_fp)}


# ------------------------------------------------------------------ one fact

def _job_at(root, f):
    s = SRC_RE.search(f["rest"])
    if not s:
        raise ValueError("no source cited")
    meta, data, sha = _open(root, s["file"])
    if not sha.startswith(s["sha"]):
        raise ValueError(f"cited sha256 {s['sha']} does not match {s['file']} ({sha[:12]})")
    jid = f["subject"].rsplit(":", 1)[1]
    hits = [(i, j) for i, j in enumerate(data["jobs"]) if str(j["id"]) == jid]
    if not hits:
        raise ValueError(f"{jid} is not in {s['file']}")
    return meta, hits[0][0], hits[0][1], s


def _check(root, f):
    pred, val, qual, subject = f["pred"], unesc(f["value"]), f["qual"] or "", f["subject"]
    if pred == "capture_completeness":
        meta, data, sha = _open(root, subject)
        tl = _timeline(root, f"{meta['provider']}:{meta['board']}")
        exp = next(t[1] for t in tl if t[0]["file"] == subject)
        return exp, {"file": subject, "body_sha256": sha[:12], "status": meta["status"],
                     "jobs": len(data["jobs"]) if isinstance(data, dict) and isinstance(data.get("jobs"), list) else None,
                     "meta": data.get("meta") if isinstance(data, dict) else None}
    if pred in ("present_in_both", "first_observed_by_watch", "absent_from_verified_complete_board",
                "not_observed_in_response", "relisted_on_board", "first_observed_with_earlier_employer_first_published") \
            and ":" not in subject.split(":", 1)[1]:
        if qual.startswith("board first capture: "):
            fb = qual.split(": ", 1)[1]
            tl = _timeline(root, subject)
            earlier = [t for t in tl if t[0]["file"] != fb and t[0]["observed_utc"] < _meta(root, fb)["observed_utc"] and t[1] != "unavailable"]
            ids = next(t[2] for t in tl if t[0]["file"] == fb)
            return str(len(ids) if not earlier else len(ids - set().union(*[t[2] for t in earlier]))), {"capture": fb}
        a, b = [x.strip() for x in qual.split("→")]
        d = recompute_board_diff(root, a, b)
        return str(d[pred]), {"from": a, "to": b, "completeness_to": d["completeness_b"],
                              "ids_sample": d[pred + "_ids"][:5]}
    if pred == "latest_board_observation":
        board, jid = subject.rsplit(":", 1)
        for meta, c, ids, _ in reversed(_timeline(root, board)):
            if jid in ids:
                kind = "present"
            elif c == "verified":
                kind = "absent_verified"
            elif c == "unverifiable":
                kind = "not_observed"
            else:
                continue
            ok_time = qual == f"as of {meta['observed_utc']}"
            return (WORDING[kind] if ok_time else f"{WORDING[kind]} (as of {meta['observed_utc']})"), \
                {"latest_capture": meta["file"], "completeness": c}
        return "no observation", {}
    if pred == "first_observed_by_watch":
        board, jid = subject.rsplit(":", 1)
        hit = next((m for m, c, ids, _ in _timeline(root, board) if jid in ids), None)
        return (hit["observed_utc"] if hit else "never observed"), {"earliest_capture_on_disk": hit and hit["file"]}
    if pred == "endpoint_status":
        s = SRC_RE.search(f["rest"])
        meta = _meta(root, s["file"])
        _, data, sha = _open(root, s["file"])
        body_status = data.get("status") if isinstance(data, dict) else None
        exp = str(meta["status"])
        if meta.get("posting") != subject or (body_status is not None and str(body_status) != exp) or not sha.startswith(s["sha"]):
            exp = f"inconsistent record (sidecar posting {meta.get('posting')}, sidecar status {meta['status']}, body status {body_status})"
        return exp, {"body": s["file"], "body_sha256": sha[:12], "sidecar_status": meta["status"], "body_status": body_status}
    meta, idx, job, s = _job_at(root, f)
    provider = meta["provider"]
    if pred in ("employer_first_published", "employer_updated_at", "employer_published_at", "location"):
        ptr = s["ptr"] or ""
        if not ptr.startswith(f"/jobs/{idx}/"):
            return f"pointer {ptr} is not posting {subject}", {}
        v = job
        for part in ptr.split("/")[3:]:
            v = v.get(part) if isinstance(v, dict) else None
        ev = {"pointer": ptr, "raw_value": v}
        if pred == "location" and provider == "ashby":
            sec = "; ".join(x.get("location") for x in job.get("secondaryLocations") or [] if isinstance(x, dict)) or "none"
            m = re.search(r"secondary: (.*?) · source", f["rest"])
            if not m or unesc(m.group(1)) != sec:
                return f"{v} (secondary locations: {sec})", ev
        return str(v), ev
    text = _render(provider, job)
    quotes = [unesc(q) for q in QUOTE_RE.findall(f["rest"])]
    missing = [q for q in quotes if " ".join(q.split()) not in text]
    if missing:
        return f"quote not found in the raw text: {missing[0][:120]}", {"rendered_chars": len(text)}
    if pred == "workplace":
        cats = set()
        ev = {"isRemote": job.get("isRemote"), "workplaceType": job.get("workplaceType"), "text_signals": []}
        if provider == "ashby":
            if job.get("isRemote") is True:
                cats.add("remote")
            wt = (job.get("workplaceType") or "").lower().replace("-", "")
            if wt in ("remote", "hybrid", "onsite"):
                cats.add(wt)
        for m in WORK.finditer(text):
            t = (m.group(1) or m.group(2)).lower()
            c = "hybrid" if "hybrid" in t else "onsite" if ("site" in t or "office" in t) else "remote"
            cats.add(c)
            ev["text_signals"].append(m.group(0))
        exp = "not stated" if not cats else next(iter(cats)) if len(cats) == 1 else "conflicting"
        return exp, ev
    if pred == "work_authorization":
        hits = [s for s in re.split(r"(?<=[.!?])\s+", text) if BROAD_AUTH.search(s)]
        if val == "no statement found by this scan":
            return (val if not hits else "NEEDS_HUMAN_READ"), {"broader_scan_sentences": [h[:200] for h in hits[:5]]}
        return ("statement found" if quotes else "statement found but no quote cited"), {"quotes_found_verbatim": len(quotes)}
    if pred == "pay":
        if val == "no pay range found by this scan":
            return (val if not MONEY.search(text) else "a pay range exists in the text"), {}
        if len(quotes) != 1:
            return "a pay claim must cite exactly one quote", {}
        ms = list(MONEY.finditer(quotes[0]))
        if not ms:
            return "no range in the quote", {"quote": quotes[0]}
        m = ms[-1]
        lo, hi = [int(float(x.replace(",", ""))) * (1000 if k else 1) for x, k in ((m.group(1), m.group(2)), (m.group(3), m.group(4)))]
        condition = quotes[0][:m.start()].strip()
        exp = f"${lo:,}–${hi:,}" if len(condition.split()) >= 3 else f"${lo:,}–${hi:,} (without its condition)"
        return exp, {"quote": quotes[0], "condition": condition}
    return f"unknown predicate {pred!r}: unverifiable claim", {}


def verify_text(root, text):
    root = Path(root)
    facts = []
    for line in text.splitlines():
        if not line.startswith("- [F"):
            continue
        m = FACT_RE.match(line)
        if not m:
            facts.append({"id": None, "line": line[:120], "result": "FAIL", "expected": "a well-formed fact line"})
            continue
        f = m.groupdict()
        claimed = unesc(f["value"])
        try:
            expected, evidence = _check(root, f)
        except Exception as e:  # an unreadable source is a failed check, never a pass
            expected, evidence = f"could not check: {type(e).__name__}: {e}", {}
        if expected == "NEEDS_HUMAN_READ":
            result = "NEEDS_HUMAN_READ"
        else:
            result = "PASS" if _agree(claimed, str(expected)) else "FAIL"
        facts.append({"id": f["id"], "subject": f["subject"], "pred": f["pred"], "qual": f["qual"],
                      "claimed": claimed, "expected": str(expected), "result": result, "evidence": evidence})
    verdict = "FAIL" if any(x["result"] == "FAIL" for x in facts) or not facts else "PASS"
    return {"verdict": verdict, "n_facts": len(facts),
            "n_fail": sum(x["result"] == "FAIL" for x in facts),
            "n_needs_human_read": sum(x["result"] == "NEEDS_HUMAN_READ" for x in facts), "facts": facts}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    root = Path(argv[argv.index("--root") + 1]) if "--root" in argv else Path(__file__).resolve().parent.parent
    res = verify_text(root, Path(argv[0]).read_text(encoding="utf-8"))
    print(json.dumps({k: v for k, v in res.items() if k != "facts"}))
    return 0 if res["verdict"] == "PASS" else 3


if __name__ == "__main__":
    sys.exit(main())
