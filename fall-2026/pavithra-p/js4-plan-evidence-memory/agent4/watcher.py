"""One watcher: steps S1 to S8 of PLAN.md, for its own boards, inside its own deadline.

Two watchers run at the same time as two processes (agent4/orchestrate.py). They share one memory, and only the
versioned write (agent4/memory.py) decides which of them saves first.
"""
import copy
import json
import re
import time
from pathlib import Path

from agent import filter as filt
from agent import resume as js3_resume
from agent import tools
from agent.policy import PolicyRefused

from . import checks, claims, common, memory, source

INSTRUCTION_PATTERNS = re.compile(r"\bignore\b|\bdisregard\b|\binstructions?\b|system prompt|\byou are\b|\bassistant\b", re.I)
SHORTLIST_SIZE = 4


class Budget:
    """Every budget from config/budgets.json, and the one deadline (PLAN.md section 5).

    No operation starts unless its own timeout still fits before the deadline (section 2, item 3)."""

    def __init__(self, b, claude_calls, clock=time.monotonic):
        self.b, self.clock = b, clock
        self.t0 = clock()
        self.deadline = self.t0 + b["watcher_deadline_seconds"]
        self.lookups = 0
        self.claude_left = claude_calls
        self.claude_used = 0
        self.claude_timeout = b["claude_timeout_seconds"]
        self.reached = []

    def elapsed(self):
        return round(self.clock() - self.t0, 3)

    def fits(self, seconds):
        return self.clock() + seconds <= self.deadline

    def take_lookup(self):
        if self.lookups >= self.b["lookups_per_watcher"]:
            self.reached.append("lookups")
            return False
        if not self.fits(self.b["lookup_timeout_seconds"]):
            self.reached.append("deadline (lookup)")
            return False
        self.lookups += 1
        return True

    def take_claude(self):
        if self.claude_left <= 0:
            self.reached.append("Claude calls")
            return False
        if not self.fits(self.claude_timeout):
            self.reached.append("deadline (Claude)")
            return False
        self.claude_left -= 1
        self.claude_used += 1
        return True

    def past_deadline(self):
        return self.clock() > self.deadline


class Watcher:
    def __init__(self, name, boards, run_id, run_dir, memory_dir=common.MEMORY, pol=None, get=None, caller=None,
                 budgets=None, claude_calls=None, replay_dir=None, no_claude=False, hooks=None, clock=time.monotonic,
                 sleep=time.sleep, now=None, raw_dir=None):
        self.name, self.boards, self.run_id = name, boards, run_id
        self.run_dir, self.memory_dir = Path(run_dir), Path(memory_dir)
        self.pol = pol or common.policy()
        self.get = get or (lambda url, timeout: tools.http_get(url, self.pol, timeout))
        self.caller = caller or claims.call_claude
        budgets = budgets or common.load_config("budgets")
        self.b = budgets
        self.budget = Budget(budgets, budgets["claude_calls_per_watcher"] if claude_calls is None else claude_calls, clock)
        self.replay_dir = Path(replay_dir) if replay_dir else None
        self.no_claude = no_claude
        self.hooks = hooks or {}
        self.sleep = sleep
        self.now = now
        self.trace = []
        self.requests = 0
        self.stamp = run_id + (f"-{name}" if name else "")
        self.raw_dir = Path(raw_dir) if raw_dir else common.RAW

    # ---------- trace ----------
    def observe(self, step, **event):
        event = {"t": self.budget.elapsed(), "watcher": self.name, "step": step, **event}
        self.trace.append(event)
        return event

    def save_raw(self, name, body):
        path = self.pol.write_bytes(self.raw_dir / name, body)
        return str(path.relative_to(self.pol.root)), common.sha256_bytes(body)

    # ---------- S2 ----------
    def fetch_list(self, board):
        system, name = board.split(":", 1)
        url = source.list_url(system, name)
        out = {"board": board, "system": system, "url": url, "result": "failed", "attempts": [], "reason": ""}
        if self.replay_dir:
            return self._replay_list(board, out)
        for attempt in (1, 2):
            if not self.budget.fits(self.b["list_timeout_seconds"]):
                self.budget.reached.append("deadline (list)")
                out["reason"] = "deadline reached before this list (stop R5)"
                self.observe("S2", action=f"GET {url}", board=board, outcome="not sent", decision=f"failed: {out['reason']}")
                break
            try:
                self.pol.check_request("GET", url)
            except PolicyRefused as e:
                out["reason"] = str(e)
                self.observe("S2", action=f"GET {url}", board=board, outcome="refused", decision=str(e))
                break
            self.requests += 1
            started = self.budget.elapsed()
            try:
                resp = self.get(url, self.b["list_timeout_seconds"])
                status, body = resp.status, resp.body
            except tools.Timeout:
                status, body = "timeout", None
            except tools.NetworkError as e:
                status, body = f"network error: {e}", None
            raw = sha = None
            if body is not None:
                raw, sha = self.save_raw(f"{self.stamp}-{system}-{name}-a{attempt}.json", body)
            step = {"attempt": attempt, "outcome": f"HTTP {status}" if isinstance(status, int) else status,
                    "bytes": len(body or b""), "raw": raw, "sha256": sha, "seconds": round(self.budget.elapsed() - started, 3)}
            out["attempts"].append(step)
            if status == 200:
                try:
                    jobs, raws = source.parse_list(system, body)
                except Exception as e:
                    out["reason"] = f"invalid data: {e}"
                    self.observe("S2", action=f"GET {url}", board=board, **step, decision=f"failed: {out['reason']}")
                    break
                out.update(result="checked", jobs=jobs, raws=raws, raw=raw, raw_sha256=sha)
                self.observe("S2", action=f"GET {url}", board=board, **step, jobs=len(jobs), decision="checked")
                break
            transient = status == "timeout" or (isinstance(status, int) and (status == 429 or status >= 500))
            if transient and attempt == 1:
                self.observe("S2", action=f"GET {url}", board=board, **step, decision="transient, retry once after 2 s")
                self.sleep(self.b.get("retry_wait_seconds", 2))
                continue
            out["reason"] = f"{step['outcome']}" + (" after one retry" if transient else ", not retried (permanent)")
            self.observe("S2", action=f"GET {url}", board=board, **step, decision=f"failed: {out['reason']}")
            break
        return out

    def _replay_list(self, board, out):
        """REPLAY: read the list this board got in an earlier run's trace, instead of the network (labelled)."""
        system = out["system"]
        rows = [json.loads(l) for l in (self.replay_dir / f"trace-{self.name}.jsonl").read_text(encoding="utf-8").splitlines()]
        got = [r for r in rows if r.get("step") == "S2" and r.get("board") == board and r.get("decision") == "checked"]
        if not got:
            out["reason"] = "REPLAY: no checked list for this board in the replayed run"
            self.observe("S2", action="REPLAY", board=board, decision=f"failed: {out['reason']}")
            return out
        body = (self.pol.root / got[-1]["raw"]).read_bytes()
        jobs, raws = source.parse_list(system, body)
        out.update(result="checked", jobs=jobs, raws=raws, raw=got[-1]["raw"], raw_sha256=common.sha256_bytes(body))
        self.observe("S2", action=f"REPLAY {got[-1]['raw']}", board=board, jobs=len(jobs), decision="checked (REPLAY)")
        return out

    # ---------- S5 ----------
    def lookup(self, key, system, board_name, job_id):
        url = source.lookup_url(system, board_name, job_id)
        if url is None or self.replay_dir:
            return None
        if not self.budget.take_lookup():
            return {"status": checks.CANNOT_TELL, "reason": "not looked up: lookup budget or deadline reached (stop R5)",
                    "url": url, "not_looked_up": True}
        self.pol.check_request("GET", url)
        self.requests += 1
        started = self.budget.elapsed()
        try:
            resp = self.get(url, self.b["lookup_timeout_seconds"])
            status, body = resp.status, resp.body
        except tools.Timeout:
            status, body = "timeout", None
        except tools.NetworkError as e:
            status, body = f"network error: {e}", None
        raw = sha = None
        if body is not None:
            raw, sha = self.save_raw(f"{self.stamp}-lookup-{system}-{board_name}-{job_id}.json", body)
        verdict, reason = classify_lookup(status, body, job_id)
        out = {"status": verdict, "reason": reason, "url": url, "http": status if isinstance(status, int) else str(status),
               "raw": raw, "sha256": sha, "body": body}
        self.observe("S5", action=f"GET {url}", posting=key, outcome=out["http"], raw=raw, sha256=sha,
                     seconds=round(self.budget.elapsed() - started, 3), decision=verdict)
        return out

    # ---------- the run ----------
    def run(self):
        exit_info = {"watcher": self.name, "run": self.run_id, "boards": self.boards, "status": "error",
                     "replay": bool(self.replay_dir)}
        try:
            exit_info.update(self._run())
        except memory.MemoryUnreadable as e:
            exit_info.update(status="stopped", reason=str(e))
            self.observe("S1", decision=str(e))
        except Exception as e:  # report it, never hide it
            exit_info.update(status="error", reason=f"{type(e).__name__}: {e}")
            self.observe("error", decision=exit_info["reason"])
        exit_info.update(seconds=self.budget.elapsed(), requests=self.requests, lookups=self.budget.lookups,
                         claude_calls=self.budget.claude_used, budgets_reached=sorted(set(self.budget.reached)))
        self.pol.write_text(self.run_dir / f"trace-{self.name}.jsonl",
                            "".join(json.dumps(e, ensure_ascii=False, default=str) + "\n" for e in self.trace))
        common.write_json(self.pol, self.run_dir / f"exit-{self.name}.json", exit_info)
        return exit_info

    def _run(self):
        at = common.now_iso(self.now)
        # S1
        n, state = memory.read_latest(self.memory_dir)
        self.observe("S1", decision=f"read memory version {n}", version=n)
        hook = self.hooks.get("after_read")
        if hook:
            hook(self)
        # S2
        lists = [self.fetch_list(b) for b in self.boards]
        persona = js3_resume.load(common.PERSONA)
        spec = filt.load_filter(common.FILTER)
        changes = {"boards": {}, "postings": {}, "notes": []}
        counts = {"boards_checked": 0, "boards_failed": 0, "expected_failures": 0, "new": 0, "still_listed": 0,
                  "missing": 0, "gone": 0, "not_listed": 0, "cannot_tell": 0, "shortlisted": 0,
                  "claims_supported": 0, "claims_unsupported": 0, "claims_cannot_tell": 0}
        shortlist_all, check_rows = [], []
        for L in lists:
            board, system = L["board"], L["system"]
            board_name = board.split(":", 1)[1]
            prev_board = state["boards"].get(board, {})
            if L["result"] != "checked":
                counts["boards_failed"] += 1
                counts["expected_failures"] += board in common.EXPECTED_FAILURES
                changes["boards"][board] = {**prev_board, "last_result": "failed", "last_checked_at": at,
                                            "list_url": L["url"], "reason": L["reason"], "method": f"board list, run {self.run_id}"}
                continue
            counts["boards_checked"] += 1
            jobs, raws = L["jobs"], L["raws"]
            listed_ids = {j["id"] for j in jobs}
            # S3
            mine = {k: p for k, p in state["postings"].items() if p["board"] == board}
            comparable = {k: p for k, p in mine.items() if p["facts"]["status"]["value"] in ("listed", "cannot tell", "not listed")}
            new_keys, still_keys = [], []
            for j in jobs:
                key = common.posting_key(board, j["id"])
                (still_keys if key in mine else new_keys).append(key)
            missing_keys = sorted(k for k, p in comparable.items() if p["id"] not in listed_ids)
            self.observe("S3", board=board, new=len(new_keys), still_listed=len(still_keys), missing=len(missing_keys))
            # S4 (per board, joined after the loop)
            decisions = filt.decide_all([(board, j) for j in jobs], persona, spec)
            for d in decisions:
                if d.verdict == filt.KEEP:
                    shortlist_all.append((d.score, common.posting_key(board, d.job_id), d, board, system))
            by_id = {j["id"]: j for j in jobs}
            L["by_id"], L["new"], L["still"], L["missing"], L["mine"] = by_id, new_keys, still_keys, missing_keys, mine
            changes["boards"][board] = {"last_result": "checked", "last_checked_at": at, "last_success_at": at,
                                        "list_url": L["url"], "jobs": len(jobs), "raw": L["raw"], "raw_sha256": L["raw_sha256"],
                                        "method": f"board list, run {self.run_id}"}
        # S4: the top 4 kept postings across this watcher's boards; ties to the lower posting ID
        shortlist_all.sort(key=lambda t: (-t[0], t[1]))
        shortlist = shortlist_all[:SHORTLIST_SIZE]
        counts["shortlisted"] = len(shortlist)
        self.observe("S4", shortlist=[{"key": k, "score": s} for s, k, *_ in shortlist],
                     kept=len(shortlist_all))
        short_keys = {k for _, k, *_ in shortlist}
        # S5: shortlisted lookups first, then the missing ones
        lookups = {}
        for _, key, d, board, system in shortlist:
            lookups[key] = self.lookup(key, system, board.split(":", 1)[1], d.job_id)
        for L in lists:
            if L["result"] != "checked":
                continue
            for key in L["missing"]:
                p = L["mine"][key]
                lookups[key] = self.lookup(key, L["system"], L["board"].split(":", 1)[1], p["id"])
        # Build the posting changes (S3/S5 results)
        for L in lists:
            if L["result"] != "checked":
                continue
            board, system = L["board"], L["system"]
            prev_board = state["boards"].get(board, {})
            for key in L["new"] + L["still"]:
                job_id = key[len(board) + 1:]
                j = L["by_id"][job_id]
                raw = L["raws"][job_id]
                pub, field = source.published_at(system, raw)
                old = L["mine"].get(key)
                is_new = old is None
                entry = copy.deepcopy(old) if old else {"board": board, "id": job_id, "url": j["url"], "first_seen_at": at,
                                                         "first_seen_run": self.run_id, "history": []}
                method = f"board list, run {self.run_id}"
                lk = lookups.get(key)
                status = "listed"
                status_fact = common.fact("listed", L["url"], at, method)
                if lk and lk["status"] == "gone":
                    status = "gone"
                    status_fact = common.fact("gone", lk["url"], at, f"posting lookup, run {self.run_id}: listed in the board list but the posting URL answered 404")
                    counts["gone"] += 1
                entry["facts"] = {**entry.get("facts", {}),
                                  "title": common.fact(j["title"], L["url"], at, method),
                                  "location": common.fact(j["location"]["name"], L["url"], at, method),
                                  "status": status_fact,
                                  "published_at": common.fact(pub, L["url"], at, f"{method}, field {field}") if pub else None}
                entry["last_listed_at"] = at
                if not entry["history"] or entry["history"][-1]["status"] != status:
                    entry["history"].append({"at": at, "status": status, "method": status_fact["method"], "source_url": status_fact["source_url"]})
                if is_new:
                    c2 = checks.c2_new(key, False, prev_board.get("last_result"), pub, prev_board.get("last_success_at"))
                    entry["new_check"] = {**c2, "run": self.run_id}
                    counts["new"] += c2["result"] == checks.SUPPORTED
                else:
                    counts["still_listed"] += 1
                changes["postings"][key] = entry
                if INSTRUCTION_PATTERNS.search(checks.posting_text(j)) and key in short_keys:
                    changes["notes"].append(self.note(key, "flag", checks.posting_text(j)[:500], ["instruction-like text (stop R9)"], at))
            for key in L["missing"]:
                old = copy.deepcopy(L["mine"][key])
                lk = lookups.get(key)
                if lk is None:  # Ashby has no per-posting URL; a REPLAY run makes no lookups
                    why = "Ashby has no per-posting URL" if L["system"] == "ashby" else "not looked up in a REPLAY run"
                    value, url, method = "not listed", L["url"], f"board list, run {self.run_id}: missing from a list that passed S2; {why}, so liveness is cannot tell"
                    counts["not_listed"] += 1
                elif lk["status"] == "gone":
                    value, url, method = "gone", lk["url"], f"posting lookup, run {self.run_id}: HTTP 404"
                    counts["gone"] += 1
                elif lk["status"] == "listed":
                    value, url, method = "listed", lk["url"], f"posting lookup, run {self.run_id}: missing from the list but the posting URL answered 200"
                else:
                    value, url, method = "cannot tell", lk["url"], f"posting lookup, run {self.run_id}: {lk['reason']}"
                    counts["cannot_tell"] += 1
                counts["missing"] += 1
                old["facts"]["status"] = common.fact(value, url, at, method)
                old["history"].append({"at": at, "status": value, "method": method, "source_url": url})
                old["last_checked_at"] = at
                changes["postings"][key] = old
        # S6 and S7: claims for the shortlist, then the checks
        for score, key, d, board, system in shortlist:
            L = next(x for x in lists if x["board"] == board)
            j = L["by_id"][d.job_id]
            raw = L["raws"][d.job_id]
            stored = (L["mine"].get(key) or {}).get("claims")
            if self.no_claude:
                got = stored or {"result": "not asked", "reason": "REPLAY run without Claude", "fields": {}}
            else:
                got = claims.ask(j, self.run_dir, key, self.pol, self.budget, caller=self.caller, stored=stored, now=self.now)
            self.observe("S6", posting=key, result=got.get("result"), reused=got.get("reused"), reason=got.get("reason", ""))
            lk = lookups.get(key)
            text = checks.posting_text(j)
            pay_struct = source.structured_pay(system, raw, (lk or {}).get("body"))
            wp_value, wp_read, wp_dis = source.workplace(system, raw, j["location"]["name"])
            results = {"listed": checks.c1_listed(system, True, lk)}
            f = got.get("fields") or {}
            if f:
                results["location"] = checks.c3_location(f["location"], j["location"]["name"])
                results["remote"] = checks.c3_remote(f["remote"], wp_value, wp_read, wp_dis)
                results["sponsorship"] = checks.c4_sponsorship(f["sponsorship"], text)
                results["work_authorization"] = checks.c4_work_authorization(f["work_authorization"], text)
                results["pay"] = checks.c5_pay(f["pay"], text, pay_struct)
            for name, r in results.items():
                if name == "listed":
                    continue
                counts["claims_" + {"supported": "supported", "unsupported": "unsupported", "cannot tell": "cannot_tell"}[r["result"]]] += 1
            check_rows.append({"posting": key, "title": j["title"], "score": score, "url": j["url"],
                               "claims": got, "checks": results, "source_fields": {"workplace": wp_read, "pay": pay_struct}})
            entry = changes["postings"].get(key)
            if entry is not None:
                entry["claims"] = {k: v for k, v in got.items() if k not in ("fields", "reused")} | {
                    "fields": {name: {**f[name], "check": results[name]["check"], "result": results[name]["result"],
                                      "reason": results[name]["reason"],
                                      "method": f"Claude claim ({got.get('asked_at', '?')}), checked by {results[name]['check']}"}
                               for name in f}}
                entry["shortlisted_in"] = sorted(set(entry.get("shortlisted_in", [])) | {self.run_id})
            self.observe("S7", posting=key, results={k: v["result"] for k, v in results.items()})
        common.write_json(self.pol, self.run_dir / f"checks-{self.name}.json", check_rows)
        common.write_json(self.pol, self.run_dir / f"claims-{self.name}.json", {r["posting"]: r["claims"] for r in check_rows})
        # The status counts this watcher believes, from its own changes (S9 gets these; C6 recomputes from memory).
        tally = {"listed": 0, "gone": 0, "not listed": 0, "cannot tell": 0}
        for entry in changes["postings"].values():
            tally[entry["facts"]["status"]["value"]] += 1
        counts.update(listed=tally["listed"], gone=tally["gone"], not_listed=tally["not listed"],
                      cannot_tell=tally["cannot tell"],
                      new=sum(e.get("first_seen_run") == self.run_id for e in changes["postings"].values()),
                      new_proven=sum((e.get("new_check") or {}).get("result") == checks.SUPPORTED
                                     for e in changes["postings"].values() if e.get("first_seen_run") == self.run_id))
        # S8
        if self.budget.past_deadline():
            return self.pending(n, changes, counts, shortlist, "budget-exhausted", "past the deadline before S8 (stop R5)")
        return self.save(n, state, changes, counts, [k for _, k, *_ in shortlist], at)

    def note(self, key, kind, text, flags, at):
        return {"by": self.name, "run": self.run_id, "at": at, "posting": key, "kind": kind, "text": text, "flags": flags}

    def apply(self, base, changes, counts, shortlist, at):
        new = copy.deepcopy(base)
        new["written_at"] = at
        new["run"] = self.run_id
        new["boards"].update(changes["boards"])
        new["postings"].update(changes["postings"])
        new["notes"] = new["notes"] + changes["notes"] + [self.note(None, "run", f"watcher {self.name} saved its boards: "
                                                                     + ", ".join(self.boards), [], at)]
        new["runs"].setdefault(self.run_id, {})[self.name] = {"counts": counts, "shortlist": shortlist, "boards": self.boards}
        return new

    def own(self, state):
        """This watcher's part of a memory version: its boards and their postings."""
        return ({b: state["boards"].get(b) for b in self.boards},
                {k: p for k, p in state["postings"].items() if p["board"] in self.boards})

    def save(self, n, state, changes, counts, shortlist, at):
        info = {"version_read": n, "stale_rejections": []}
        new = self.apply(state, changes, counts, shortlist, at)
        try:
            path, digest = memory.write_next(self.pol, self.memory_dir, n, new, self.name,
                                             pause_before_link=self.hooks.get("before_link"))
        except memory.StaleWrite as e:
            info["stale_rejections"].append(str(e))
            self.observe("S8", decision=str(e), version_read=n)
            m, latest = memory.read_latest(self.memory_dir)
            if self.own(latest) != self.own(state):
                return {**self.pending(n, changes, counts, shortlist, "pending", f"{e}; my own boards changed in version {m}"), **info}
            new = self.apply(latest, changes, counts, shortlist, at)
            try:
                path, digest = memory.write_next(self.pol, self.memory_dir, m, new, self.name)
            except memory.StaleWrite as e2:
                info["stale_rejections"].append(str(e2))
                self.observe("S8", decision=str(e2), version_read=m)
                return {**self.pending(m, changes, counts, shortlist, "pending", f"stale twice: {e2}"), **info}
            self.observe("S8", decision=f"re-read version {m}, re-applied only my own changes, wrote version {m + 1}",
                         version_written=m + 1, sha256=digest)
            return {**info, "status": "committed", "version_written": m + 1, "version_sha256": digest,
                    "counts": counts, "shortlist": shortlist, "recovered_from_stale_write": True}
        self.observe("S8", decision=f"wrote version {n + 1}", version_written=n + 1, sha256=digest)
        return {**info, "status": "committed", "version_written": n + 1, "version_sha256": digest, "counts": counts,
                "shortlist": shortlist}

    def pending(self, n, changes, counts, shortlist, status, reason):
        common.write_json(self.pol, self.memory_dir / f"pending-{self.name}.json",
                          {"run": self.run_id, "version_read": n, "reason": reason, "changes": changes})
        self.observe("S8", decision=f"{status}: {reason}; changes saved to pending-{self.name}.json")
        return {"status": status, "reason": reason, "counts": counts, "shortlist": [k for _, k, *_ in shortlist] if shortlist and isinstance(shortlist[0], tuple) else shortlist}


def classify_lookup(status, body, job_id):
    """Listed: 200, the JSON parses and its id is the requested id. Gone: 404. Anything else: cannot tell."""
    if status == 404:
        return "gone", "HTTP 404"
    if status == 200:
        try:
            got = json.loads(body)
        except (ValueError, TypeError):
            return checks.CANNOT_TELL, "HTTP 200 but the body is not JSON"
        if isinstance(got, dict) and str(got.get("id")) == str(job_id):
            return "listed", "HTTP 200 with the same id"
        return checks.CANNOT_TELL, f"HTTP 200 but the id is {got.get('id') if isinstance(got, dict) else '?'!r}, not {job_id}"
    return checks.CANNOT_TELL, f"no clear answer: {status}"
