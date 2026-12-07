"""Job-Search Agent 4: the run in PLAN.md v1.1, step by step.

    python3 src/agent.py --run-id live-20261128                     # live: two workers, real GETs
    python3 src/agent.py --run-id replay-20261114 --replay live-20261114   # rebuild day-1 memory
                                                                    # from the saved 2026-11-14 responses

Two worker processes (GH: Airbnb, Figma; LA: Spotify, Linear) run S1-S8 at the same time against
one memory/state.json and one memory/notes.json (compare-and-swap, src/memory.py). Then S9 asks
Claude for a summary from code-computed counts only, S10 checks it (src/checks.py), S11 reports.
Every event goes to runs/<id>/trace-<worker>.jsonl. Standard library only, plus the `claude` CLI
for S9.
"""
import argparse
import datetime as dt
import hashlib
import json
import multiprocessing as mp
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import filter as flt  # noqa: E402
import memory  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "memory", "state.json")
NOTES = os.path.join(ROOT, "memory", "notes.json")
ALLOWED_HOSTS = {"boards-api.greenhouse.io", "api.lever.co", "api.ashbyhq.com"}
USER_AGENT = "INFO7375-JS4-student-project (read-only; public job-board APIs)"
INSTRUCTION_LIKE = re.compile(r"\b(ignore (all |any )?(previous|prior|above) instructions|system prompt|"
                              r"you are (now )?an? (ai|assistant)|disregard .{0,30}instructions)\b", re.I)
SPONSOR = re.compile(r"\b(sponsor\w*|visa\w*|work authori[sz]ation|authori[sz]ed to work|immigration)\b", re.I)
PAY = re.compile(r"(?:USD\s?)?\$\s?\d[\d,]*(?:\.\d+)?\s*[kK]?\s*(?:[-–—]|to)\s*(?:USD\s?)?\$?\s?\d[\d,]*(?:\.\d+)?\s*[kK]?")


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def norm(text):
    """Rule Q1: entities unescaped, tags removed, whitespace collapsed."""
    return re.sub(r"\s+", " ", flt.plain_text(text or "")).strip()


class Refused(Exception):
    pass


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise Refused(f"redirect to {newurl} refused")


def check_url(url):
    p = urllib.parse.urlparse(url)
    if p.scheme != "https" or p.hostname not in ALLOWED_HOSTS:
        raise Refused(f"{url} is not on the allow-list")


def http_get(url, timeout=30):
    """-> (status, body bytes, headers dict). HTTP errors are returned, not raised."""
    check_url(url)
    opener = urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with opener.open(req, timeout=timeout) as r:
            return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers or {})


# ---------- S0 ----------

def load_config():
    with open(os.path.join(ROOT, "config", "boards.json"), encoding="utf-8") as f:
        boards = json.load(f)
    with open(os.path.join(ROOT, "config", "budgets.json"), "rb") as f:
        raw = f.read()
    budgets = json.loads(raw)
    return boards, budgets, sha(raw)


def plan_budgets():
    """Rule B2: the budget line in PLAN.md section 8 is the reference."""
    # Job-Search Agent 5: the budget table lives in the copied plan (the only change to this file).
    with open(os.path.join(ROOT, "PLAN-from-js4.md"), encoding="utf-8") as f:
        text = f.read()
    m = re.search(r"\*\*Budget table after v1\.1:\*\* board fetches (\d+) · liveness lookups (\d+) per worker"
                  r" \((\d+) total\) · Claude calls (\d+) · wall-clock (\d+) minutes", text)
    if not m:
        raise SystemExit("S0: PLAN.md has no budget line; refusing to run")
    f, per, total, claude, minutes = map(int, m.groups())
    return {"board_fetches": f, "liveness_lookups_per_worker": per, "liveness_lookups": total,
            "claude_calls": claude, "wall_clock_seconds": minutes * 60}


def check_budgets(budgets):
    want = plan_budgets()
    got = {k: budgets.get(k) for k in want}
    if got != want:
        raise SystemExit(f"S0: config/budgets.json {got} differs from PLAN.md {want}; refusing to run")


# ---------- parsing (same fields as Job-Search Agent 3) ----------

def parse(ats, board, body):
    out = []
    if ats == "greenhouse":
        for j in body.get("jobs", []):
            out.append({"id": str(j.get("id") or ""), "title": j.get("title"), "url": j.get("absolute_url"),
                        "location": (j.get("location") or {}).get("name"), "country": None, "remote": None,
                        "text": flt.plain_text(j.get("content"))})
    elif ats == "lever":
        for j in body:
            parts = [j.get("descriptionPlain") or ""]
            parts += [(x.get("text") or "") + "\n" + flt.plain_text(x.get("content")) for x in j.get("lists") or []]
            parts.append(j.get("additionalPlain") or "")
            out.append({"id": str(j.get("id") or ""), "title": j.get("text"), "url": j.get("hostedUrl"),
                        "location": (j.get("categories") or {}).get("location"), "country": j.get("country"),
                        "remote": j.get("workplaceType"), "text": "\n".join(p for p in parts if p.strip())})
    elif ats == "ashby":
        for j in body.get("jobs", []):
            if j.get("isListed") is False:
                continue
            out.append({"id": str(j.get("id") or ""), "title": j.get("title"), "url": j.get("jobUrl"),
                        "location": j.get("location"),
                        "country": ((j.get("address") or {}).get("postalAddress") or {}).get("addressCountry"),
                        "remote": j.get("workplaceType") or ("Remote" if j.get("isRemote") else None),
                        "text": (j.get("descriptionPlain") or "").strip()})
    return [p for p in out if p["id"] and p["title"]]


def single_lookup_url(b, pid):
    if b["ats"] == "greenhouse":
        return f"https://boards-api.greenhouse.io/v1/boards/{b['slug']}/jobs/{pid}"
    if b["ats"] == "lever":
        return f"https://api.lever.co/v0/postings/{b['slug']}/{pid}"
    return None  # rule L1: Ashby has no public single-posting lookup


# ---------- S6 ----------

def sentences(text):
    """Split on the RAW text's line breaks and bullets first, then normalize each piece. Normalizing
    first erased the boundary between two fields and produced "quotes" that span them (found by
    check C3 in the first day-1 replay)."""
    out = []
    for piece in re.split(r"\n+|\s*•\s*", flt.plain_text(text or "")):
        # "U.S." / "e.g." are not sentence ends (JS5 review finding 3: "authorized to work in the U.S.
        # without sponsorship" was split, and the "no" was lost)
        out += [norm(s) for s in re.split(r"(?<![A-Z]\.[A-Z]\.)(?<!\be\.g\.)(?<!\bi\.e\.)(?<=[.!?;])\s+", piece) if norm(s)]
    return out


NO_SPONSOR = re.compile(r"\b(no|not|unable|cannot|can't|will not|won't|does not|doesn't|without)\b", re.I)
YES_SPONSOR = re.compile(r"\b(will sponsor|sponsorship (is )?available|we sponsor|offer(s)? (visa )?sponsorship)\b", re.I)


def sponsor_direction(sentence):
    """Smit's choice (2026-11-28): say which way the quoted sentence leans; words only, no model."""
    if YES_SPONSOR.search(sentence) and not NO_SPONSOR.search(sentence):
        return "offers sponsorship"
    if NO_SPONSOR.search(sentence):
        return "says no sponsorship"
    return "mentions it, unclear"


def extract_claims(p, prov, listed_at):
    """Each claim is a quote from the normalized posting, or the literal 'not stated'."""
    sp = [s for s in sentences(p["text"]) if SPONSOR.search(s)]
    pay = [s for s in sentences(p["text"]) if PAY.search(s)]
    loc = p["location"] or ""
    return {
        "live": {"value": "listed on the board", "evidence": f"board list fetched {listed_at}", "source": prov},
        "new": {"value": "not in memory before this run", "source": prov},
        "location": {"value": loc or "not stated", "quote": loc or None,
                     "country": p.get("country"), "workplace": p.get("remote"), "source": prov},
        "sponsorship": {"value": sponsor_direction(sp[0]) if sp else "not stated", "quote": sp[0] if sp else None,
                        "source": prov},
        "pay": {"value": PAY.search(pay[0]).group(0) if pay else "not stated", "quote": pay[0] if pay else None,
                "source": prov},
    }


# ---------- one worker: S1-S8 ----------

class Worker:
    def __init__(self, name, boards, run_id, budgets, replay=None, barrier=None):
        self.name, self.boards, self.run_id, self.budgets = name, boards, run_id, budgets
        self.replay, self.barrier = replay, barrier
        self.dir = os.path.join(ROOT, "runs", run_id)
        self.trace_path = os.path.join(self.dir, f"trace-{name}.jsonl")
        self.lookups = 0
        self.started = time.time()

    def trace(self, step, **kw):
        with open(self.trace_path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"at": now(), "worker": self.name, "step": step, **kw}, ensure_ascii=False) + "\n")

    def out_of_time(self):
        return time.time() - self.started > self.budgets["wall_clock_seconds"]

    def fetch_board(self, b):
        if self.replay:  # rebuild memory from saved responses of an earlier live run (labeled in the trace)
            rdir = os.path.join(ROOT, "runs", self.replay)
            with open(os.path.join(rdir, "manifest.json"), encoding="utf-8") as f:
                entry = next(x for x in json.load(f)["boards"] if x["board"] == b["board"])
            with open(os.path.join(rdir, entry["raw"]), "rb") as f:
                body = f.read()
            return {"status": entry.get("http", 200), "body": body, "fetched_at": entry["at"],
                    "headers": {"note": f"replayed from saved run {self.replay}"}, "url": entry["url"]}
        status, body, headers = http_get(b["url"])
        return {"status": status, "body": body, "fetched_at": now(), "url": b["url"],
                "headers": {k: headers.get(k) for k in ("Content-Type", "Date") if headers.get(k)}}

    def run(self):
        os.makedirs(os.path.join(self.dir, "raw"), exist_ok=True)
        self.trace("S1", event="read memory")
        snap = memory.read(STATE)
        mine_at_s1 = section_hashes(snap["data"], [b["board"] for b in self.boards])
        if self.barrier:
            self.barrier.wait()
        results = {}
        for b in self.boards:                                            # S2
            try:
                r = self.fetch_board(b)
            except (Refused, urllib.error.URLError, OSError) as e:
                self.trace("S2", board=b["board"], status="not collected", error=f"{type(e).__name__}: {e}")
                continue
            path = os.path.join("raw", f"{b['board']}.json")
            with open(os.path.join(self.dir, path), "wb") as f:
                f.write(r["body"])
            entry = {"board": b["board"], "url": r["url"], "http": r["status"], "bytes": len(r["body"]),
                     "sha256": sha(r["body"]), "fetched_at": r["fetched_at"], "headers": r["headers"], "raw": path}
            try:
                body = json.loads(r["body"]) if r["status"] == 200 else None
                postings = parse(b["ats"], b["board"], body) if body is not None else None
            except (ValueError, AttributeError, TypeError):
                postings = None
            if postings is None:
                self.trace("S2", status="not collected", **entry)
                continue
            self.trace("S2", status="collected", count=len(postings), **entry)
            results[b["board"]] = {"b": b, "entry": entry, "postings": postings}

        snap3 = memory.read(STATE)                                       # S1 -> S3 edge (rule W1)
        mine_at_s3 = section_hashes(snap3["data"], [b["board"] for b in self.boards])
        if mine_at_s3 != mine_at_s1:
            self.trace("S3", event="STOP: this worker's boards changed in memory between S1 and S3")
            return
        changes, notes = {}, []
        for board, r in results.items():                                 # S3
            prev = ((snap3["data"] or {}).get("boards", {}).get(board) or {}).get("postings", {})
            prev_listed = {i for i, p in prev.items() if p["status"] != "gone"}
            today = {p["id"]: p for p in r["postings"]}
            if prev_listed and len(today) < 0.5 * len(prev_listed):      # rule D1
                self.trace("S3", board=board, event="STOP board: needs a human", before=len(prev_listed),
                           after=len(today))
                continue
            new = sorted(set(today) - set(prev))
            returned = sorted(i for i in set(today) & set(prev) if prev[i]["status"] != "listed")
            still = sorted(i for i in set(today) & set(prev) if prev[i]["status"] == "listed")
            missing = sorted(prev_listed - set(today))
            self.trace("S3", board=board, new=len(new), still_listed=len(still), missing=len(missing),
                       returned=len(returned), new_ids=new, missing_ids=missing)
            live = self.liveness(r["b"], missing, still)                 # S4
            changes[board] = {"r": r, "today": today, "new": new, "missing": missing, "live": live}
        for board, c in changes.items():                                 # S5, S6
            r = c["r"]
            prov = {"run_id": self.run_id, "source": "board list", "url": r["entry"]["url"],
                    "fetched_at": r["entry"]["fetched_at"], "raw_sha256": r["entry"]["sha256"]}
            c["prov"] = prov
            for pid in c["new"]:
                p = c["today"][pid]
                v = flt.judge({**p, "board": board}, SKILLS)
                claims = extract_claims(p, prov, r["entry"]["fetched_at"])
                flags = ["instruction-like text in posting"] if INSTRUCTION_LIKE.search(p["text"] or "") else []
                notes.append({"worker": self.name, "board": board, "posting_id": pid, "run_id": self.run_id,
                              "filter": {"verdict": v["verdict"], "rule": v["rule"], "score": v["score"]},
                              "claims": claims, "untrusted_text": {"title": p["title"],
                                                                   "excerpt": norm(p["text"])[:400]},
                              "flags": flags})
            self.trace("S5-S6", board=board, new_judged=len(c["new"]),
                       kept=sum(1 for n in notes if n["board"] == board and n["filter"]["verdict"] == "keep"))
        if not changes:
            self.trace("S7", event="nothing to write")
            return
        own = list(changes)

        def apply(data):                                                 # S7 (rule M3: others copied)
            data = json.loads(json.dumps(data)) if data else {"boards": {}}
            for board, c in changes.items():
                sec = data["boards"].setdefault(board, {"ats": c["r"]["b"]["ats"], "postings": {}})
                sec["last_collected"] = {**c["prov"], "http": c["r"]["entry"]["http"], "count": len(c["today"])}
                ps = sec["postings"]
                for pid, p in c["today"].items():
                    rec = ps.get(pid) or {"first_seen": c["prov"]}
                    rec.update({"title": p["title"], "location": p["location"], "country": p["country"],
                                "url": p["url"], "status": "listed", "last_seen": c["prov"],
                                "status_evidence": {"how": "on the board list", "source": c["prov"]}})
                    if pid in c["live"]:
                        rec["liveness"] = c["live"][pid]
                    ps[pid] = rec
                for pid in c["missing"]:
                    lk = c["live"].get(pid, {"result": "not checked"})
                    status = {"gone": "gone", "cannot verify": "missing_unverified"}.get(lk["result"],
                                                                                         "missing_not_checked")
                    if lk["result"] == "live":
                        status = "missing_but_live"
                    ps[pid]["status"] = status
                    ps[pid]["status_evidence"] = {"how": "absent from the board list", "run_id": self.run_id,
                                                  "board_list": c["prov"], "lookup": lk}
            return data
        try:
            v = memory.update(STATE, apply, self.name, self.run_id, note=f"boards {own}")
            self.trace("S7", event="memory written", version=v, boards=own)
        except memory.StaleWrite as e:
            self.trace("S7", event="STOP worker: memory write rejected twice", detail=str(e))
            return

        def add_notes(data):                                             # S8 (rule M1)
            data = json.loads(json.dumps(data)) if data else {"entries": []}
            data["entries"].extend({**n, "memory_version": v} for n in notes)
            return data
        try:
            nv = memory.update(NOTES, add_notes, self.name, self.run_id, note=f"{len(notes)} notes")
            self.trace("S8", event="notes written", version=nv, notes=len(notes), memory_version=v)
        except memory.StaleWrite as e:
            self.trace("S8", event="STOP worker: notes write rejected twice", detail=str(e))

    def liveness(self, b, missing, still):
        """S4, rules L1 and B1: missing first, then still-listed, both sorted, up to the per-worker budget."""
        out = {}
        url_board = b["url"]
        if single_lookup_url(b, "x") is None:
            # Rule L1, before any budget test: a board with no lookup needs no budget. The first live
            # run checked the budget first, so Linear's missing postings became "not checked" once
            # Spotify had used the worker's 20 lookups.
            return {pid: {"result": "cannot verify", "why": "no public single-posting lookup (Ashby)",
                          "checked_at": now()} for pid in missing}
        for pid in sorted(missing) + sorted(still):
            if self.lookups >= self.budgets["liveness_lookups_per_worker"] or self.out_of_time():
                break
            url = single_lookup_url(b, pid)
            if self.replay:
                continue  # replays make no network calls
            status, body, _ = http_get(url)
            self.lookups += 1
            result = "live" if status == 200 else "gone" if status == 404 else "unknown"
            out[pid] = {"result": result, "url": url, "http": status, "checked_at": now(),
                        "board_list_url": url_board, "board_list_http_this_run": 200}
            self.trace("S4", board=b["board"], posting_id=pid, url=url, http=status, result=result,
                       lookups_used=self.lookups)
            time.sleep(0.5)
        return out


def section_hashes(data, boards):
    secs = (data or {}).get("boards", {})
    return {b: sha(json.dumps(secs.get(b), sort_keys=True).encode()) for b in boards}


with open(os.path.join(ROOT, "persona", "aarav-patel.resume.json"), encoding="utf-8") as _f:
    SKILLS = flt.resume_skills(json.load(_f))


def _worker_main(name, boards, run_id, budgets, replay, barrier):
    Worker(name, boards, run_id, budgets, replay, barrier).run()


# ---------- S9-S11 ----------

SUMMARY_PROMPT = """You write a short run summary for a job-search agent. You are given ONLY numbers and ids that code
computed; you are never given posting text. Reply with ONE JSON object and nothing else, with exactly these keys:
run_id, boards_collected, new_total, new_by_board, gone_total, missing_unverified_total, kept_total, headline.
Copy every number from the input. "headline" is one plain sentence that contains NO digits."""


def summarize(run_id, counts):
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run(["claude", "-p", json.dumps(counts), "--model", "sonnet", "--tools", "",
                            "--setting-sources", "", "--strict-mcp-config", "--no-session-persistence",
                            "--system-prompt", SUMMARY_PROMPT, "--output-format", "json"],
                           cwd=tmp, capture_output=True, text=True, timeout=300)
    rec = {"asked_at": now(), "input": counts, "exit": r.returncode}
    try:
        cli = json.loads(r.stdout)
        rec.update(reply=cli.get("result"), models_used=sorted(cli.get("modelUsage", {})),
                   cost_usd=cli.get("total_cost_usd"))
    except ValueError:
        rec.update(reply=None, error=r.stderr[-400:])
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--replay", help="rebuild from a saved earlier live run instead of fetching")
    ap.add_argument("--no-summary", action="store_true", help="skip S9 (no Claude call)")
    a = ap.parse_args()
    boards, budgets, budget_sha = load_config()                          # S0
    check_budgets(budgets)
    for b in boards["boards"]:
        check_url(b["url"])
    run_dir = os.path.join(ROOT, "runs", a.run_id)
    if os.path.exists(os.path.join(run_dir, "run.json")):
        raise SystemExit(f"{run_dir} already ran; use a new run id")
    os.makedirs(run_dir, exist_ok=True)
    before = memory.read(STATE)
    if os.path.exists(STATE):
        shutil.copy(STATE, os.path.join(run_dir, "memory-before.json"))
    header = {"run_id": a.run_id, "started": now(), "kind": "replay of " + a.replay if a.replay else "live",
              "budgets": budgets, "budgets_sha256": budget_sha, "memory_version_at_start": before["version"],
              "workers": boards["workers"]}
    by_name = {b["board"]: b for b in boards["boards"]}
    procs = [mp.Process(target=_worker_main, args=(w, [by_name[x] for x in bs], a.run_id, budgets, a.replay, None))
             for w, bs in boards["workers"].items()]
    for p in procs:
        p.start()
    for p in procs:
        p.join()
    header["finished_workers"] = now()
    for src, dst in ((STATE, "memory-after.json"), (NOTES, "notes-after.json")):
        if os.path.exists(src):                                          # frozen copies, so checks re-run later
            shutil.copy(src, os.path.join(run_dir, dst))                 # still see this run's memory
    with open(os.path.join(run_dir, "run.json"), "w", encoding="utf-8") as f:
        json.dump(header, f, indent=1)
    import checks
    counts = checks.recompute(a.run_id)
    if not a.no_summary:
        rec = summarize(a.run_id, counts)                                 # S9
        with open(os.path.join(run_dir, "summary-claude.json"), "w", encoding="utf-8") as f:
            json.dump(rec, f, indent=1, ensure_ascii=False)
    result = checks.run_all(a.run_id)                                     # S10
    checks.report(a.run_id, result)                                       # S11
    print(json.dumps({"counts": counts, "checks": {k: v["result"] for k, v in result.items()}}, indent=1))


if __name__ == "__main__":
    main()
