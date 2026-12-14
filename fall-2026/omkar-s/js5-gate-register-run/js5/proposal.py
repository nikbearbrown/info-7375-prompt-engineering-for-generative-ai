"""Build a proposal (APPROVAL.md §1) from one JS4 run's files, and fingerprint it (§3).

    python3 -m js5.proposal build --run runs/<run>                    # -> proposals/<run>[-<plant>].json
    python3 -m js5.proposal build --run <path> --plant stale-clock     # the planted bug (CONTROLLED-FAILURE.md)
    python3 -m js5.proposal show proposals/<file>.json

Nothing here calls the network or Claude. A proposal is built from saved records only, so the gate can
re-derive it later (APPROVAL.md A3) and compare.
"""
import argparse
import datetime as dt
import gzip
import json
import os
import re
import sys
from pathlib import Path

from js3 import textutil
from js3.js2 import ats

from . import canon, store

SCHEMA = "js5.proposal/v1"
ACTION = ("add to Omkar's local reading list (approved/<date>-<fp16>.md) for the fictional persona Aarav Patel; "
          "no application, email, message, login or network write")
PLANTS = ("stale-clock",)
WATCHERS = ("G", "AL")

# JS5's own authorization lexicon (APPROVAL.md §4 ESCALATED). Separate from JS4's C4 sponsorship check on
# purpose: C4 checks a Claude claim; this flags text a person must read before the gate may pass the item.
AUTH_PATTERNS = (
    ("citizenship", r"\bU\.?\s?S\.?\s+citizen(s|ship)?\b|\bUnited States citizen(s|ship)?\b|\bcitizenship is required\b"),
    ("clearance", r"\b(security|secret|top[- ]secret|TS/SCI|public trust)\s+clearance\b|\bTS/SCI\b|\bclearance is required\b"),
    ("export-control", r"\bITAR\b|\bexport[- ]control(led)?\b"),
    ("no-sponsorship", r"\b(not|unable to|cannot|can ?not|will not|won'?t|do not|does not|are not able to)\s+"
                       r"(currently\s+)?(provide|offer|support|sponsor)\w*\s*(\w+\s+){0,3}?(visa\s+)?sponsor"
                       r"|\b(not|unable to|cannot|will not|do not|does not)\s+sponsor\b"
                       r"|\bwithout\s+(the\s+need\s+for\s+)?(current\s+or\s+future\s+|now\s+or\s+in\s+the\s+future\s+)?"
                       r"(visa\s+|employer\s+|employment\s+)?sponsorship\b"
                       r"|\bsponsorship\s+(is\s+)?not\s+(available|offered|provided)\b"),
)
_AUTH = [(k, re.compile(p, re.I)) for k, p in AUTH_PATTERNS]

# Added 2026-12-12 AFTER evalset run 1, where the CONSTRUCTED item 9000000001 ("filled; no longer accepting
# applications", HTTP 200) passed every layer. Written from that one example, so passing it again is not
# evidence; the false-positive count on the real saved postings is (evidence/outputs/closed-text-scan.txt).
CLOSED = re.compile(r"\b(no longer (accepting|taking|reviewing) (applications|applicants|candidates)"
                    r"|(this|the) (position|role|job|req(uisition)?) (has been|is) (filled|closed|cancell?ed)"
                    r"|applications (are|have) (now )?closed)\b", re.I)


def closed_text(text):
    m = CLOSED.search(text or "")
    return m.group(0) if m else None


def utcnow():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_utc(s):
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)


def fmt_utc(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def auth_flags(text):
    return sorted({k for k, rx in _AUTH if rx.search(text or "")})


def content_sha256(posting):
    """posting: one item from js3.js2.ats.parse(). Title, location and the cleaned full text, normalised."""
    return canon.sha256({"title": canon.norm(posting.get("title")),
                         "location": canon.norm((posting.get("location") or {}).get("name")),
                         "text": canon.norm(textutil.clean(posting.get("content")))})


def fingerprint(p):
    """The bound part of a proposal: everything a yes is a yes to. Not created_utc, not waiting, not paths."""
    return canon.sha256({k: p[k] for k in ("schema", "action", "scope", "expires_utc", "items")})


def _read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _jsonl(path):
    return store.read_jsonl(path)


def run_base(run_dir):
    """A JS4 run lives at <base>/runs/<id>; its raw_path values are relative to <base>."""
    run_dir = os.path.abspath(run_dir)
    if os.path.basename(os.path.dirname(run_dir)) != "runs":
        raise ValueError(f"{run_dir}: not a runs/<id> folder")
    return os.path.dirname(os.path.dirname(run_dir))


def load_run(run_dir):
    """-> {"run", "boards": {source: board}, "postings": {key: parsed posting}, "records", "checks", "liveness"}."""
    base = run_base(run_dir)
    out = {"run": os.path.basename(os.path.abspath(run_dir)), "boards": {}, "postings": {}, "records": {},
           "checks": {}, "liveness": {}, "kept": []}
    for w in WATCHERS:
        wd = os.path.join(run_dir, w)
        if not os.path.isdir(wd):
            continue
        res = _read_json(os.path.join(wd, "result.json"))
        out["kept"] += list(res.get("kept") or [])
        for b in res["boards"]:
            out["boards"][b["source"]] = b
            if b.get("status") == "ok" and b.get("raw_path"):
                body = gzip.decompress(Path(os.path.join(base, b["raw_path"])).read_bytes())
                a = b["source"].split(":")[0]
                for p in ats.parse(a, body):
                    out["postings"][f"{b['source']}:{p['id']}"] = p
        for r in _jsonl(os.path.join(wd, "records.jsonl")):
            out["records"][f"{r['source']}:{r['id']}"] = r
        for c in _jsonl(os.path.join(wd, "checks.jsonl")):
            out["checks"].setdefault(c["key"], []).append(c)
        for l in _jsonl(os.path.join(wd, "liveness.jsonl")):
            out["liveness"][f"{l['board']}:{l['id']}"] = l  # the last row for an id wins
    return out


def _allow_list(base_js5):
    return {f"{s['ats']}:{s['slug']}" for s in _read_json(os.path.join(base_js5, "config", "sources.json"))["sources"]}


def build(run_dir, now=None, plant=None, cfg=None, base=store.BASE):
    """-> proposal dict (with "fingerprint"). Deterministic for a given (run files, now, plant, cfg)."""
    if plant not in (None,) + PLANTS:
        raise ValueError(f"unknown plant {plant!r}; known: {PLANTS}")
    cfg = cfg or _read_json(os.path.join(base, "config", "gate.json"))
    now = now or utcnow()
    run = load_run(run_dir)
    allow = _allow_list(base)
    ok_boards = sorted(s for s, b in run["boards"].items() if b.get("health") == "ok" and s in allow)
    items, excluded = [], []
    for key in run["kept"]:
        source = key.rsplit(":", 1)[0]
        if source not in ok_boards:
            excluded.append({"key": key, "why": f"board {source} not ok or not allow-listed in this run"})
            continue
        rec, post = run["records"].get(key), run["postings"].get(key)
        if rec is None or post is None:
            excluded.append({"key": key, "why": "no record or no raw posting for this key"})
            continue
        board = run["boards"][source]
        lv = run["liveness"].get(key)
        if lv and lv.get("status") == "live":
            liveness = {"status": "live", "method": "per-posting lookup", "observed_utc": lv["observed_utc"],
                        "http_status": lv.get("http_status")}
        else:
            liveness = {"status": "listed", "method": "board list" + (" (seeded bytes)" if board.get("seeded") else ""),
                        "observed_utc": board["observed_utc"]}
        if plant == "stale-clock":  # THE PLANTED BUG: observation time replaced by the build clock
            liveness["observed_utc"] = now
        items.append({
            "key": key, "company": rec.get("company"), "title": rec.get("title"), "location": rec.get("location"),
            "url": rec.get("url"), "score": rec.get("score"), "filter_version": rec.get("filter_version"),
            "content_sha256": content_sha256(post),
            "auth_flags": auth_flags(textutil.clean(post.get("content"))),
            "closed_text": closed_text(textutil.clean(post.get("content"))),
            "claims": sorted(({"claim": c["claim"], "check": c["check"], "result": c["result"]}
                              for c in run["checks"].get(key, [])), key=lambda c: (c["check"], c["claim"])),
            "liveness": liveness,
        })
    items.sort(key=lambda i: (-(i["score"] or 0), i["key"]))
    budget = int(cfg["attention_budget"])
    waiting = [i["key"] for i in items[budget:]]
    items = sorted(items[:budget], key=lambda i: i["key"])
    obs = [i["liveness"]["observed_utc"] for i in items]
    oldest = min(obs) if obs else now
    expires = min(parse_utc(now) + dt.timedelta(hours=cfg["expiry_hours"]),
                  parse_utc(oldest) + dt.timedelta(hours=cfg["live_fact_expires_hours"]))
    p = {
        "schema": SCHEMA, "action": ACTION,
        "scope": {"boards": ok_boards, "date": oldest[:10], "run": run["run"],
                  "filter_version": sorted({i["filter_version"] for i in items} or {""})[-1],
                  "checks_version": _checks_version(run), "memory_version": _memory_version(run_dir)},
        "expires_utc": fmt_utc(expires), "items": items,
        "created_utc": now, "waiting": waiting, "excluded": excluded,
        "planted": plant, "persona": "aarav-patel (FICTIONAL)", "run_dir": os.path.relpath(os.path.abspath(run_dir), base),
    }
    p["fingerprint"] = fingerprint(p)
    return p


def _checks_version(run):
    vs = {c.get("checks_version") for cs in run["checks"].values() for c in cs}
    vs.discard(None)
    return sorted(vs)[-1] if vs else "unrecorded"


def _memory_version(run_dir):
    for w in WATCHERS:
        f = os.path.join(run_dir, w, "result.json")
        if os.path.exists(f):
            return _read_json(f).get("base_version")
    return None


def save(p, base=store.BASE):
    name = p["scope"]["run"] + (f"-{p['planted']}" if p["planted"] else "") + f"-{p['fingerprint'][:16]}.json"
    return store.write_json(os.path.join("proposals", name), p, base)


def show(p):
    lines = [f"proposal {p['fingerprint'][:16]}  ({len(p['items'])} items, {len(p['waiting'])} waiting)",
             f"  run {p['scope']['run']} · date {p['scope']['date']} · expires {p['expires_utc']}"
             + (f" · PLANTED: {p['planted']}" if p.get("planted") else "")]
    for i in p["items"]:
        lv = i["liveness"]
        lines.append(f"  - {i['key']}  {i['title'][:60]}  [{lv['status']} {lv['observed_utc']}]"
                     + (f"  auth:{','.join(i['auth_flags'])}" if i["auth_flags"] else ""))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m js5.proposal")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--run", required=True)
    b.add_argument("--plant", choices=PLANTS)
    s = sub.add_parser("show")
    s.add_argument("path")
    a = ap.parse_args(argv)
    if a.cmd == "build":
        p = build(a.run, plant=a.plant)
        path = save(p)
        print(show(p))
        print(f"-> {os.path.relpath(path, store.BASE)}")
    else:
        print(show(_read_json(a.path)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
