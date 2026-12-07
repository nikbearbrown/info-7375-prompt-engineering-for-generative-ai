"""PLAN.md as code: S0 load, two workers (GH, AB) each doing S1 fetch → S6 notes, join J, S7 report + C-TRACE.

    python3 -m js4.run init  [--out runs]
    python3 -m js4.run run   --label day1-live [--day-label "Day 1"] [--out runs]
    python3 -m js4.run run   --label day0-seeded --replay-js2        # SEEDED: JS2's saved 2026-11-10 bodies
    python3 -m js4.run run   --label seeded-x --fixtures DIR --out demo/x   # SEEDED from saved files

Budgets are constants (PLAN.md §5). Only a dated PLAN.md amendment changes them.
"""

import argparse
import gzip
import json
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from . import ats, checks, claims as C, report
from .policy import Policy, PolicyError
from .vstore import StaleWrite, StoreError, VStore, sha256

ROOT = Path(__file__).resolve().parent.parent
JS2_RAW = ROOT.parent / "js2-loop-tools-diff" / "runs" / "raw"
JS2_TAG = "20261110T194501Z-live-day2"
JS2_FETCHED_AT = "2026-11-10T19:45:01+00:00"

# PLAN.md §5. Constants on purpose.
LIMITS = {"GH": {"lists": 2, "retries": 2, "lookups": 10, "requests": 16},
          "AB": {"lists": 3, "retries": 3, "lookups": 0, "requests": 8}}
LOOKUPS_PER_BOARD = 5
GONE_SLOTS = 3  # PLAN.md v1.2 A1
RUN_SECONDS = 120.0
TIMEOUT, RETRY_TIMEOUT, RETRY_WAIT = 20.0, 40.0, 2.0
CONTENT_MIN_FRACTION = 0.90
WORKER_OF = {"greenhouse": "GH", "ashby": "AB"}
EXIT_CODES = {"finished": 0, "incomplete": 3, "budget_exhausted": 4, "error": 5}
UA = "INFO7375-js4-student-watch/1.0 (read-only)"


def lookup_sample(candidates, new_ids):
    """PLAN.md v1.2 A1: per Greenhouse board, 3 'gone?' candidates + 2 new postings (both already id-sorted);
    if either group is short, the other fills, up to LOOKUPS_PER_BOARD. (v1.1 was candidates first, then new.)"""
    g, n = candidates[:GONE_SLOTS], new_ids[:LOOKUPS_PER_BOARD - GONE_SLOTS]
    rest = LOOKUPS_PER_BOARD - len(g) - len(n)
    if rest > 0:
        g = candidates[:len(g) + rest] if len(candidates) > len(g) else g
        n = new_ids[:LOOKUPS_PER_BOARD - len(g)]
    return (g + n)[:LOOKUPS_PER_BOARD]


class Transient(Exception):
    pass


class BudgetExhausted(Exception):
    pass


def live_get(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError) as e:
        raise Transient(f"{type(e).__name__}: {getattr(e, 'reason', e)}") from None


def rel(p):
    try:
        return str(Path(p).resolve().relative_to(ROOT.parent))
    except ValueError:
        return str(p)


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Worker(threading.Thread):
    def __init__(self, name, boards, ctx):
        super().__init__(name=name)
        self.wname, self.boards, self.ctx = name, boards, ctx
        self.limits = LIMITS[name]
        self.used = {"lists": 0, "retries": 0, "lookups": 0, "requests": 0}
        self.policy = Policy(ctx["run_dir"], ctx["read_roots"])
        self.policy.display_root = ROOT.parent
        self.trace = self.policy.log
        self.policy.clock = ctx["elapsed"]
        self.board_results, self.claims, self.verdicts, self.notes = [], [], [], []
        self.new_board_mem = {}
        self.outcome = {"worker": name, "memory": None, "notes": None, "stopped": None}

    # ---- trace and budget ----
    def event(self, kind, **f):
        self.trace.append({"t": self.ctx["elapsed"](), "worker": self.wname, "kind": kind, **f})

    def spend(self, what):
        if self.ctx["elapsed"]() >= RUN_SECONDS:
            raise BudgetExhausted(f"time: {RUN_SECONDS}s")
        if self.used["requests"] >= self.limits["requests"] or self.used[what] >= self.limits[what]:
            raise BudgetExhausted(f"{self.wname} {what} budget: {self.used}")
        self.used[what] += 1
        self.used["requests"] += 1

    def request(self, url, kind, timeout):
        self.policy.check_request("GET", url)  # before any connection
        self.spend(kind)
        self.event("request", url=url, budget_kind=kind, timeout=timeout)
        t = max(0.5, min(timeout, RUN_SECONDS - self.ctx["elapsed"]()))
        try:
            status, body = self.ctx["get"](url, t)
        except Transient as e:
            self.event("response", url=url, error=str(e))
            raise
        self.event("response", url=url, status=status, bytes=len(body), sha256=sha256(body))
        return status, body

    # ---- S1 ----
    def fetch(self, system, board):
        url = ats.SYSTEMS[system][0](board)
        key = f"{system}:{board}"
        res = {"board": key, "worker": self.wname, "url": url, "status": None, "http_status": None, "postings": None,
               "attempts": 0, "reason": None, "raw": None, "raw_sha256": None, "fetched_at": None}
        body = None
        for attempt in (1, 2):
            if attempt == 2:
                self.event("retry_wait", board=key, seconds=RETRY_WAIT, next_timeout=RETRY_TIMEOUT)
                time.sleep(RETRY_WAIT)
            res["attempts"] = attempt
            try:
                status, body = self.request(url, "lists" if attempt == 1 else "retries",
                                            TIMEOUT if attempt == 1 else RETRY_TIMEOUT)
            except Transient as e:
                res["reason"] = f"transient: {e}"
                body = None
                continue
            res["http_status"] = status
            if 500 <= status < 600 and attempt == 1:
                res["reason"] = f"HTTP {status}"
                continue
            break
        if body is None or res["http_status"] is None:
            res["status"] = "failed"
            return res, None
        res["fetched_at"] = self.ctx["fetched_at_override"] or now_iso()
        replay = getattr(self.ctx["get"], "files", {}).get(url)
        if replay:
            res["raw"], res["source"] = rel(replay), "replay"
        else:
            p = self.ctx["run_dir"] / "raw" / f"{system}-{board}.json.gz"
            self.policy.write_bytes(p, gzip.compress(body, mtime=0))
            res["raw"], res["source"] = rel(p), "live" if self.ctx["kind"] == "live" else "fixture"
        res["raw_sha256"] = sha256(body)
        if res["http_status"] != 200:
            res.update(status="failed", reason=f"HTTP {res['http_status']}" +
                       (" (4xx: not retried)" if 400 <= res["http_status"] < 500 else " after retry"))
            return res, None
        return res, body

    # ---- S2 edge ----
    def parse(self, system, res, body):
        try:
            postings = ats.SYSTEMS[system][1](body)
            n_raw = len(json.loads(body)["jobs"])
        except ats.ParseError as e:
            res.update(status="bad_body", reason=str(e))
            return None
        ids = [p["id"] for p in postings]
        res["postings"] = len(postings)
        if len(postings) != n_raw:
            res.update(status="bad_body", reason=f"parsed {len(postings)} of {n_raw}")
        elif len(set(ids)) != len(ids):
            res.update(status="bad_body", reason="duplicate posting ids within the board")
        elif not postings:
            res.update(status="suspect_empty", reason="HTTP 200 with 0 postings")
        elif sum(1 for p in postings if p["content"]) < CONTENT_MIN_FRACTION * len(postings):
            res.update(status="suspect_truncated", reason="fewer than 90% of postings have content")
        else:
            res.update(status="ok")
            return postings
        return None

    def run(self):
        try:
            for system, board in self.boards:
                if self.ctx["elapsed"]() >= RUN_SECONDS:
                    raise BudgetExhausted(f"time: {RUN_SECONDS}s")
                self.do_board(system, board)
        except BudgetExhausted as e:
            self.outcome["stopped"] = f"budget_exhausted: {e}"
            self.event("budget_exhausted", reason=str(e))
        except (PolicyError, OSError, ValueError, KeyError) as e:
            self.outcome["stopped"] = f"error: {type(e).__name__}: {e}"
            self.event("error", reason=self.outcome["stopped"])
        done = {r["board"] for r in self.board_results}
        for system, board in self.boards:
            if f"{system}:{board}" not in done:
                self.board_results.append({"board": f"{system}:{board}", "worker": self.wname, "status": "never_ran",
                                           "postings": None, "reason": self.outcome["stopped"]})
        if not self.outcome["stopped"] or self.outcome["stopped"].startswith("budget"):
            self.write_memory()
            if self.outcome["memory"] and self.outcome["memory"]["status"] == "written":
                self.write_notes()

    def do_board(self, system, board):
        key = f"{system}:{board}"
        res, body = self.fetch(system, board)
        postings = self.parse(system, res, body) if body is not None and res["status"] is None else None
        self.event("board_result", **{k: v for k, v in res.items()})
        self.board_results.append(res)
        if postings is None:
            return  # PLAN.md §4: memory for this board is not changed
        snap = self.ctx["mem_snapshot"]
        board_mem = snap["boards"].get(key)
        baseline_at = (board_mem or {}).get("baseline_fetched_at")
        raw_jobs = checks.raw_index(body)
        mem_disk = self.ctx["mem_version_doc"]
        bclaims, bverd = [], []
        for p in postings:
            cl = C.make_claims(p, key, res["raw"], board_mem, self.ctx["mem_v_read"], baseline_at)
            bclaims += cl
            for c in cl:
                if c["claim"] == "work_auth":
                    bverd.append(checks.c_quote(c, raw_jobs, system))
                elif c["claim"] == "pay":
                    bverd.append(checks.c_pay(c, raw_jobs, system))
                elif c["claim"] == "location":
                    bverd.append(checks.c_loc(c, raw_jobs, system, C.location_state))
                elif c["claim"] == "new":
                    bverd.append(checks.c_new(c, mem_disk))
        listed = {p["id"] for p in postings}
        remembered = {i: r for i, r in (board_mem or {}).get("postings", {}).items() if r["status"] != "gone"}
        candidates = sorted((i for i in remembered if i not in listed), key=lambda x: (len(x), x))
        new_ids = sorted((c["id"] for c in bclaims if c["claim"] == "new" and c["value"].startswith("new_since")),
                         key=lambda x: (len(x), x))
        live_v = {}
        if system == "greenhouse":
            sample = lookup_sample(candidates, [i for i in new_ids if i not in candidates])
            for i in sample:
                live_v[i] = self.c_live(board, key, i, i in listed)
        for c in bclaims:
            if c["claim"] == "live":
                if c["id"] in live_v:
                    bverd.append(live_v[c["id"]])
                else:
                    bverd.append(checks.verdict("C-LIVE", c, "not run", reason=(
                        "no per-posting endpoint on the allow-list" if system == "ashby" else "outside sample")))
        gone_v = {}
        for i in candidates:
            fake = {"board": key, "id": i, "claim": "still_live_remembered"}
            v = live_v.get(i) or checks.verdict("C-GONE", fake, "not run", reason=(
                "no per-posting endpoint on the allow-list" if system == "ashby" else "outside sample"))
            v = {**v, "check": "C-GONE", "claim": "still_live_remembered"}
            if v["verdict"] == "pass":
                v["found"] = "missing from today's list, but the per-posting lookup says 200"
            gone_v[i] = v
            bverd.append(v)
        self.claims += bclaims
        self.verdicts += bverd
        self.new_board_mem[key] = self.board_memory(key, res, postings, board_mem, bclaims, live_v, gone_v)
        self.make_notes(key, postings, bclaims, bverd, gone_v)

    def c_live(self, board, key, job_id, listed):
        url = ats.greenhouse_job_url(board, job_id)
        c = {"board": key, "id": job_id, "claim": "live" if listed else "still_live_remembered"}
        try:
            status, _ = self.request(url, "lookups", TIMEOUT)
        except Transient as e:
            return checks.verdict("C-LIVE", c, "not run", reason=f"transient: {e}")
        if status == 200:
            return checks.verdict("C-LIVE", c, "pass", found="HTTP 200")
        if status in (404, 410):
            return checks.verdict("C-LIVE", c, "fail", found=f"HTTP {status}: gone")
        return checks.verdict("C-LIVE", c, "not run", reason=f"HTTP {status}: not a gone signal")

    # ---- memory record for one board (labels every remembered fact with its source) ----
    def board_memory(self, key, res, postings, old, bclaims, live_v, gone_v):
        run_id = self.ctx["run_id"]
        src = {"run_id": run_id, "day_label": self.ctx["day_label"], "raw": res["raw"], "fetched_at": res["fetched_at"],
               "kind": res["source"]}
        rec = {"baseline_fetched_at": (old or {}).get("baseline_fetched_at") or res["fetched_at"],
               "baseline_run": (old or {}).get("baseline_run") or run_id,
               "last_read": src, "postings": {}}
        oldp = (old or {}).get("postings", {})
        for p in postings:
            prev = oldp.get(p["id"])
            v = live_v.get(p["id"])
            rec["postings"][p["id"]] = {
                "title": p["title"], "status": "listed",
                "live": ("verified" if v and v["verdict"] == "pass" else "unverified"),
                "live_source": ({"check": "C-LIVE", "run_id": run_id, "found": v["found"]} if v and v["verdict"] == "pass"
                                else {"check": None, "why": "list membership only (PLAN.md §3: non-pass = unverified)"}),
                "first_seen": (prev or {}).get("first_seen") or src,
                "last_seen": src,
                "published": p.get("published"),
            }
        for i, prev in oldp.items():
            if i in rec["postings"]:
                continue
            r = dict(prev)
            gv = gone_v.get(i)
            if prev["status"] == "gone":
                pass
            elif gv and gv["verdict"] == "fail":
                r.update(status="gone", live="no", gone_source={"check": "C-LIVE", "run_id": run_id,
                                                              "found": gv["found"], "at": now_iso()})
            elif gv and gv["verdict"] == "pass":
                r.update(status="missing_from_list_but_lookup_live", live="verified",
                         live_source={"check": "C-LIVE", "run_id": run_id, "found": gv["found"]})
            else:
                r.update(status="missing_from_list", live="unverified",
                         missing_source={"run_id": run_id, "why": (gv or {}).get("reason")})
            rec["postings"][i] = r
        return rec

    def make_notes(self, key, postings, bclaims, bverd, gone_v):
        titles = {p["id"]: p["title"] for p in postings}
        base = {"worker": self.wname, "board": key, "run_id": self.ctx["run_id"],
                "based_on_memory_version": self.ctx["mem_v_read"]}
        old = self.ctx["mem_snapshot"]["boards"].get(key, {}).get("postings", {})
        for i, v in gone_v.items():
            if v["verdict"] == "fail":
                self.notes.append({**base, "posting_id": i, "kind": "gone", "detail": f"C-LIVE {v['found']}",
                                   "quoted_text": old.get(i, {}).get("title")})
            elif v["verdict"] == "pass":
                self.notes.append({**base, "posting_id": i, "kind": "list_lookup_disagree", "detail": v["found"],
                                   "quoted_text": old.get(i, {}).get("title")})
        for c in bclaims:
            if c["claim"] == "new" and c["value"].startswith("new_since"):
                self.notes.append({**base, "posting_id": c["id"], "kind": "new", "detail": c["value"],
                                   "quoted_text": titles.get(c["id"])})
            if c["claim"] == "instruction_like_text":
                self.notes.append({**base, "posting_id": c["id"], "kind": "instruction_like_text",
                                   "detail": "posting text looks like an instruction; stored as data, not followed",
                                   "quoted_text": c["quote"]})
        for v in bverd:
            if v["verdict"] == "fail" and v["check"] in ("C-QUOTE", "C-PAY", "C-LOC", "C-NEW"):
                self.notes.append({**base, "posting_id": v["id"], "kind": "check_failed",
                                   "detail": f"{v['check']} on {v['claim']}: {v['found'] or v['reason']}",
                                   "quoted_text": titles.get(v["id"])})

    # ---- S5 / S6: PLAN.md §3a ----
    def _commit(self, store, v_read, build, what):
        out = {"status": None, "v_read": v_read, "merged_onto": None, "written": None, "rejections": []}
        base_doc = self.ctx["mem_snapshot"] if what == "memory" else self.ctx["notes_snapshot"]
        parent = v_read
        for attempt in (1, 2):
            doc = build(base_doc)
            try:
                n, sha = store.commit(doc, parent, f"{self.wname}@{self.ctx['run_id']}",
                                      extra={"day_label": self.ctx["day_label"], "run_id": self.ctx["run_id"]})
                out.update(status="written", written=n, sha256=sha)
                self.event(f"{what}_write", version=n, parent_version=parent, v_read=v_read,
                           merged_onto=out["merged_onto"])
                return out
            except StaleWrite as e:
                out["rejections"].append({"expected": e.expected, "found": e.found})
                self.event(f"{what}_stale_write_rejected", expected=e.expected, found=e.found, attempt=attempt)
                if attempt == 2:
                    break
                base_doc, parent, _, _ = store.read_head()  # a NEW input: the other worker's version
                out["merged_onto"] = parent
        p = self.ctx["run_dir"] / "rejected" / f"{what}-{self.wname}.json"
        self.policy.write_text(p, json.dumps(build(base_doc), indent=1))
        out.update(status="stopped_stale_twice", saved=rel(p))
        return out

    def write_memory(self):
        if not self.new_board_mem:
            self.outcome["memory"] = {"status": "nothing_to_write"}
            return

        def build(base):
            doc = json.loads(json.dumps(base))
            doc.setdefault("boards", {}).update(self.new_board_mem)
            doc["runs"] = doc.get("runs", []) + [{"run_id": self.ctx["run_id"], "worker": self.wname,
                                                  "boards": sorted(self.new_board_mem), "day_label": self.ctx["day_label"]}]
            return doc
        self.outcome["memory"] = self._commit(self.ctx["mem_store"], self.ctx["mem_v_read"], build, "memory")

    def write_notes(self):
        mem_v = self.outcome["memory"]["written"]
        for n in self.notes:
            n["memory_version_written"] = mem_v

        def build(base):
            doc = json.loads(json.dumps(base))
            doc["notes"] = doc.get("notes", []) + self.notes
            return doc
        self.outcome["notes"] = self._commit(self.ctx["notes_store"], self.ctx["notes_v_read"], build, "notes")


def replay_get(policy_roots):
    """SEEDED Day 0: answer each PLAN.md §6 URL from JS2's saved 2026-11-10 body (same board names; the planted
    board has none). Nothing is copied: the report points at the JS2 file and its sha256."""
    files = {}
    for system, board in [("greenhouse", "databricks"), ("greenhouse", "anthropic"), ("ashby", "openai"),
                          ("ashby", "notion")]:
        files[ats.SYSTEMS[system][0](board)] = JS2_RAW / f"{system}-{board}-{JS2_TAG}-a1.json"

    def get(url, timeout):
        f = files.get(url)
        if f is None:
            raise Transient(f"no saved response for {url} (seeded run)")
        return 200, f.read_bytes()
    get.files = files
    return get


def fixture_get(folder):
    folder = Path(folder)
    files = {}
    for p in folder.glob("*.json*"):
        system, board = p.name.split(".")[0].split("-", 1)
        if system in ats.SYSTEMS:
            files[ats.SYSTEMS[system][0](board)] = p

    def get(url, timeout):
        f = files.get(url)
        if f is None:
            raise Transient(f"no fixture for {url}")
        b = f.read_bytes()
        return 200, gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
    get.files = files
    return get


def load_boards(path):
    cfg = json.loads(Path(path).read_text())
    if set(cfg) - {"boards", "_comment"}:
        raise ValueError("unknown config keys: budgets live in PLAN.md, not in config")
    return [(b["system"], b["board"]) for b in cfg["boards"]]


def init(out):
    out = Path(out)
    m = VStore(out / "memory", "memory").init({"kind": "memory", "boards": {}, "runs": []})
    n = VStore(out / "notes", "notes").init({"kind": "notes", "notes": []})
    return f"memory v{m[0]} ({m[1][:12]}), notes v{n[0]} ({n[1][:12]})"


def run(out, label, day_label=None, boards_file=None, replay_js2=False, fixtures=None, get=None, plant=None):
    out = Path(out)
    t0 = time.monotonic()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_id = f"{stamp}-{label}"
    run_dir = out / "runs" / run_id
    kind = "seeded" if (replay_js2 or fixtures) else "live"
    if kind == "seeded" and "seeded" not in label:
        raise ValueError("a seeded run's label must contain 'seeded'")
    mem_store, notes_store = VStore(out / "memory", "memory"), VStore(out / "notes", "notes")
    # S0
    mem_doc, mem_v, mem_sha, mem_rep = mem_store.read_head()
    notes_doc, notes_v, notes_sha, notes_rep = notes_store.read_head()
    mem_disk, _ = mem_store.load_version(mem_v)  # C-NEW's own copy, from disk, sha-verified
    boards = load_boards(boards_file or ROOT / "boards.json")
    ctx = {"run_dir": run_dir, "run_id": run_id, "kind": kind, "day_label": day_label or label,
           "read_roots": [ROOT, ROOT.parent / "js3-filter-tool-score"] + ([JS2_RAW] if replay_js2 else [])
           + ([Path(fixtures)] if fixtures else []),
           "elapsed": lambda: round(time.monotonic() - t0, 3),
           "get": get or (replay_get(None) if replay_js2 else fixture_get(fixtures) if fixtures else live_get),
           "fetched_at_override": JS2_FETCHED_AT if replay_js2 else None,
           "mem_snapshot": json.loads(json.dumps(mem_doc)), "mem_v_read": mem_v, "mem_version_doc": mem_disk,
           "notes_snapshot": notes_doc, "notes_v_read": notes_v, "mem_store": mem_store, "notes_store": notes_store}
    run_dir.mkdir(parents=True, exist_ok=True)
    workers = [Worker(w, [b for b in boards if WORKER_OF[b[0]] == w], ctx) for w in ("GH", "AB")]
    for w in workers:
        w.start()
    for w in workers:  # J: the join
        w.join()
    s0 = {"mem_v_read": mem_v, "mem_sha256": mem_sha, "mem_head_repaired": mem_rep, "notes_v_read": notes_v,
          "notes_head_repaired": notes_rep}
    return report.write(ctx, workers, s0, plant=plant)


def main(argv=None):
    ap = argparse.ArgumentParser(description="JS4 agent: plan, evidence, memory")
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init")
    i.add_argument("--out", default=str(ROOT / "runs"))
    r = sub.add_parser("run")
    r.add_argument("--out", default=str(ROOT / "runs"))
    r.add_argument("--label", required=True)
    r.add_argument("--day-label")
    r.add_argument("--boards")
    r.add_argument("--replay-js2", action="store_true", help="SEEDED: JS2's saved 2026-11-10 bodies")
    r.add_argument("--fixtures", help="SEEDED: answer from saved files <system>-<board>.json[.gz]")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "init":
            print(init(a.out))
            return
        rep = run(a.out, a.label, a.day_label, a.boards, a.replay_js2, a.fixtures)
    except (StoreError, ValueError, PolicyError) as e:
        sys.exit(f"REFUSED/ERROR: {e}")
    print(Path(rep["report_md"]).read_text())
    sys.exit(EXIT_CODES[rep["exit"]])


if __name__ == "__main__":
    main()
