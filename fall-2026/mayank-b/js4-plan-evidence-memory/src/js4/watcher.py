"""One watcher, one run day: PLAN.md steps S2-S9 for the watcher's own boards. Run as its own OS process.

W-GH = Greenhouse (anthropic, hubspotjobs, the deliberate bad board); W-AS = Ashby (notion).
Both share state/memory.json and state/notes.json through store.Store (expected-version writes).
"""
from __future__ import annotations

import gzip
import hashlib
import json
import random
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from jsa import boards
from jsa3 import filter as jfilter

from . import checks, claims, memory, notes, policy, readings
from .store import Corrupt, StaleWrite, Store, utc_now

GH_DETAIL = "https://boards-api.greenhouse.io/v1/boards/{slug}/jobs/{id}?pay_transparency=true"


class Watcher:
    def __init__(self, root, run_id, name, cfg, *, mode, fetch=None, call_claude=None, hold_writes=False,
                 check_version=True, sleep=time.sleep, clock=time.monotonic, replay_dir=None):
        self.root, self.run_id, self.name, self.cfg, self.mode = Path(root), run_id, name, cfg, mode
        self.boards = [b for b in cfg["boards"]["plan"] if b["watcher"] == name]
        self.budget = cfg["budgets"]
        self.fetch, self.call_claude = fetch, call_claude
        self.hold_writes, self.sleep, self.clock = hold_writes, sleep, clock
        self.replay_dir = replay_dir
        self.memory = Store(root, "memory", check_version=check_version)
        self.notes = Store(root, "notes", check_version=check_version)
        self.out = f"runs/{run_id}/{name}"
        self.trace, self.requests, self.detail_requests, self.claude_calls = [], 0, 0, 0
        self.t0 = clock()

    # ---- small helpers ------------------------------------------------------------------
    def log(self, step, event, **kw):
        row = {"n": len(self.trace) + 1, "at": utc_now(), "watcher": self.name, "step": step, "event": event, **kw}
        self.trace.append(row)
        policy.append_line(self.root, f"{self.out}/trace.jsonl", json.dumps(row, ensure_ascii=False), run_id=self.run_id)

    def put(self, rel, obj):
        text = obj if isinstance(obj, str) else json.dumps(obj, indent=1, ensure_ascii=False)
        policy.write_text(self.root, f"{self.out}/{rel}", text, run_id=self.run_id)

    def put_jsonl(self, rel, rows):
        policy.write_text(self.root, f"{self.out}/{rel}", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), run_id=self.run_id)

    def seconds_left(self):
        return self.budget["seconds_per_watcher"] - (self.clock() - self.t0)

    # ---- S2 fetch -------------------------------------------------------------------------
    def s2_fetch(self) -> list[dict]:
        results = []
        for b in self.boards:
            bk = boards.board_key(b["ats"], b["slug"])
            url = boards.board_url(b["ats"], b["slug"], bool(b.get("content")))
            if self.mode == "replay":
                results.append(self._replay_one(b, bk, url))
                continue
            res = {"board": bk, "ats": b["ats"], "slug": b["slug"], "url": url, "attempts": []}
            for attempt in (1, 2):
                if self.requests >= self.budget["list_requests"]:
                    self.log("S2", "budget", cap="list_requests")
                    res.update(result="budget-exhausted")
                    break
                self.requests += 1
                status, body, kind, err = None, None, None, None
                try:
                    status, body = self.fetch(url, self.budget["request_timeout_seconds"])
                    kind = "ok" if status == 200 else ("http-5xx" if 500 <= status < 600 else "http-4xx")
                except policy.PolicyError as e:
                    kind, err = e.reason, str(e)
                except Exception as e:                       # Timeout / NetError from jsa.net
                    kind, err = ("timeout" if "Timeout" in type(e).__name__ else "network"), str(e)
                at = utc_now()
                obs = {"attempt": attempt, "status": status, "kind": kind, "observed_at": at}
                if body is not None:
                    raw_rel = f"raw/{b['ats']}__{b['slug']}__a{attempt}__{status}.json.gz"
                    policy.write_bytes(self.root, f"{self.out}/{raw_rel}", gzip.compress(body, mtime=0), run_id=self.run_id)
                    obs.update(raw=raw_rel, bytes=len(body), sha256=hashlib.sha256(body).hexdigest())
                if kind == "ok":
                    try:
                        jobs = boards.parse(b["ats"], body)
                        obs["postings"] = len(jobs)
                        res.update(result="ok", body=body, jobs=jobs, observed_at=at, source_kind="board-list")
                    except boards.Malformed as e:
                        kind = obs["kind"] = "malformed"
                        obs["error"] = str(e)
                if err:
                    obs["error"] = err
                res["attempts"].append(obs)
                self.log("S2", "observation", board=bk, url=url, **obs)
                if kind == "ok":
                    break
                if attempt == 1 and kind in ("timeout", "network", "http-5xx"):
                    self.log("S2", "retry", board=bk, because=kind)
                    continue
                res.update(result="error", error_kind=kind, error=obs.get("error") or f"HTTP {status}")
                break
            results.append(res)
        return results

    def _replay_one(self, b, bk, url):
        """Day 1: read the response JS3 saved; refuse if its SHA-256 differs from the JS3 trace (PLAN §2, cond. 5)."""
        trace = [json.loads(line) for line in policy.read_bytes(self.root, f"{self.replay_dir}/trace.jsonl").decode().splitlines() if line.strip()]
        obs = [t for t in trace if t.get("event") == "observation" and t.get("board") == bk]
        if not obs:
            res = {"board": bk, "ats": b["ats"], "slug": b["slug"], "url": url, "result": "error",
                   "error_kind": "not-in-replay", "error": "board not in the replayed run", "attempts": []}
            self.log("S2", "observation", board=bk, replay=True, kind="not-in-replay")
            return res
        last = obs[-1]
        at = self.cfg["replay"]["observed_at"]
        o = {"attempt": last["attempt"], "status": last["status"], "kind": last["kind"], "observed_at": at,
             "observed_at_source": self.cfg["replay"]["observed_at_source"], "replay": True,
             "raw": f"{self.replay_dir}/{last['raw']}" if last.get("raw") else None, "sha256": last.get("sha256")}
        res = {"board": bk, "ats": b["ats"], "slug": b["slug"], "url": url, "attempts": [o]}
        if last["kind"] != "ok":
            res.update(result="error", error_kind=last["kind"], error=last.get("error") or f"HTTP {last['status']}")
            self.log("S2", "observation", board=bk, **o)
            return res
        body = policy.read_bytes(self.root, o["raw"])
        got = hashlib.sha256(body).hexdigest()
        if got != last["sha256"]:
            raise Corrupt(f"replayed raw {o['raw']}: SHA-256 {got} != JS3 trace {last['sha256']}")
        jobs = boards.parse(b["ats"], body)
        o.update(postings=len(jobs), bytes=len(body), sha256_checked=True)
        res.update(result="ok", body=body, jobs=jobs, observed_at=at, source_kind="board-list-REPLAYED")
        self.log("S2", "observation", board=bk, **o)
        return res

    # ---- S3 parse + filter -------------------------------------------------------------
    def s3_records(self, fetched) -> tuple[list[dict], dict]:
        rows, rawjobs = [], {}
        for res in fetched:
            if res.get("result") != "ok":
                continue
            raw = {str(j["id"]): j for j in json.loads(res["body"].decode("utf-8"))["jobs"]}
            for j in res["jobs"]:
                rj = raw[j["id"]]
                rec = jfilter.evaluate(dict(j, board=res["board"]), self.cfg["filter"])
                rec.update(ats=res["ats"], slug=res["slug"], text_present=bool(j["text"]),
                           published=rj.get("first_published") or rj.get("publishedAt"),
                           updated=rj.get("updated_at"),
                           structured={"location_type": readings.greenhouse_location_type(rj) if res["ats"] == "greenhouse" else None,
                                       "isRemote": rj.get("isRemote"), "workplaceType": rj.get("workplaceType")})
                rows.append(rec)
                rawjobs[memory.key(res["board"], j["id"])] = (dict(j, ats=res["ats"], board=res["board"]), rj, res)
        self.put_jsonl("records.jsonl", rows)
        self.log("S3", "records", rows=len(rows), keep=sum(r["verdict"] == "keep" for r in rows))
        return rows, rawjobs

    # ---- S4 diff -----------------------------------------------------------------------
    def s4_diff(self, fetched):
        doc, raw = self.memory.read()
        self.read_version, self.read_doc = doc["version"], doc
        mem = {"boards": doc["boards"], "postings": doc["postings"]}
        out = {"memory_version_read": doc["version"], "memory_sha256_read": hashlib.sha256(raw).hexdigest(), "boards": {}}
        for res in fetched:
            if res.get("result") == "ok":
                out["boards"][res["board"]] = memory.diff(mem, res["board"], [j["id"] for j in res["jobs"]])
            else:
                out["boards"][res["board"]] = {"board": res["board"], "fetch_failed": True, "new": [], "missing": [],
                                               "still_listed": [], "reappeared": [], "note": "a failed fetch marks nothing missing"}
        self.put("diff.json", out)
        self.log("S4", "diff", memory_version=doc["version"],
                 **{b: {k: len(v) for k, v in d.items() if isinstance(v, list)} for b, d in out["boards"].items()})
        return mem, out

    # ---- S5 liveness -------------------------------------------------------------------
    def s5_liveness(self, fetched, dif, mem) -> list[dict]:
        rows = []
        rng = random.Random(f"{self.cfg['seeds']['controls']}|{self.run_id}|{self.name}")
        for res in fetched:
            d = dif["boards"].get(res["board"], {})
            missing = d.get("missing", [])
            if res.get("result") != "ok" or d.get("baseline"):
                continue
            if self.mode == "replay":
                rows += [{"board": res["board"], "id": i, "result": "unchecked", "reason": "replay day: no live check"} for i in missing]
                continue
            if res["ats"] == "greenhouse":
                controls = rng.sample(d["still_listed"], min(self.budget["liveness_controls"].get(res["board"], 0), len(d["still_listed"])))
                for pid, role in [(i, "missing") for i in missing] + [(i, "control") for i in controls]:
                    rows.append(self._detail(res, pid, role))
            elif missing:
                rows += self._list_recheck(res, missing)
        self.put("liveness.json", rows)
        self.log("S5", "liveness", **{k: sum(r["result"] == k for r in rows) for k in ("listed", "gone", "uncertain", "unchecked")})
        return rows

    def _detail(self, res, pid, role):
        base = {"board": res["board"], "id": pid, "role": role, "source_kind": "detail-get"}
        if self.detail_requests >= self.budget["detail_requests"] or self.seconds_left() <= 0:
            return dict(base, result="unchecked", reason="cap: detail_requests" if self.detail_requests >= self.budget["detail_requests"] else "cap: seconds")
        if self.detail_requests:
            self.sleep(self.budget["detail_spacing_seconds"])
        self.detail_requests += 1
        url = GH_DETAIL.format(slug=res["slug"], id=pid)
        try:
            status, body = self.fetch(url, self.budget["request_timeout_seconds"])
        except Exception as e:
            return dict(base, result="uncertain", reason=f"{type(e).__name__}: {e}", at=utc_now(), url=url)
        at = utc_now()
        row = dict(base, url=url, status=status, at=at, sha256=hashlib.sha256(body).hexdigest())
        if status in (404, 410):
            row["result"] = "gone"
        elif status == 200:
            try:
                j = json.loads(body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                j = None
            if isinstance(j, dict) and str(j.get("id")) == str(pid):
                row["result"] = "listed"
                pr = [p for p in j.get("pay_input_ranges") or [] if isinstance(p, dict)]
                if pr:
                    row["pay_input_ranges"] = [{k: p.get(k) for k in ("min_cents", "max_cents", "currency_type", "title")} for p in pr]
            else:
                row.update(result="uncertain", reason="200 but not this posting")
        else:
            row.update(result="uncertain", reason=f"HTTP {status}")
        self.log("S5", "detail", board=res["board"], id=pid, role=role, status=status, result=row["result"])
        return row

    def _list_recheck(self, res, missing):
        """Ashby: no per-posting endpoint on the allow-listed host, so a second list fetch (NOT independent)."""
        base = {"board": res["board"], "source_kind": "list-recheck"}
        if self.requests >= self.budget["list_requests"]:
            return [dict(base, id=i, result="unchecked", reason="cap: list_requests") for i in missing]
        self.requests += 1
        try:
            status, body = self.fetch(res["url"], self.budget["request_timeout_seconds"])
            ids = {j["id"] for j in boards.parse(res["ats"], body)} if status == 200 else None
        except Exception as e:
            status, ids, body = None, None, b""
            self.log("S5", "recheck-failed", board=res["board"], error=str(e))
        at = utc_now()
        if body:
            policy.write_bytes(self.root, f"{self.out}/raw/{res['ats']}__{res['slug']}__recheck__{status}.json.gz", gzip.compress(body, mtime=0), run_id=self.run_id)
        self.log("S5", "recheck", board=res["board"], status=status, postings=None if ids is None else len(ids))
        if ids is None:
            return [dict(base, id=i, result="uncertain", reason=f"recheck HTTP {status}", at=at) for i in missing]
        return [dict(base, id=i, status=status, at=at, result="listed" if i in ids else "gone",
                     sha256=hashlib.sha256(body).hexdigest()) for i in missing]

    # ---- S6 claims ---------------------------------------------------------------------
    def select_for_claims(self, records, dif, mem):
        cap = self.budget["claude_calls"][self.name]
        have = {k for k, p in mem["postings"].items() if any(f in p["facts"] for f in ("sponsorship_claim_checked",))}
        rng = random.Random(f"{self.cfg['seeds']['claims']}|{self.run_id}|{self.name}")
        new = {memory.key(b, i) for b, d in dif["boards"].items() for i in d.get("new", [])}
        withtext = [r for r in records if r["text_present"] and memory.key(r["board"], r["id"]) not in have]
        chosen, why = [], {}
        for r in sorted((r for r in withtext if r["verdict"] == "keep" and memory.key(r["board"], r["id"]) in new), key=lambda r: r["id"]):
            chosen.append(r); why[memory.key(r["board"], r["id"])] = "new and kept"
        for board, n in self.cfg["claims_sample"][self.name].items():
            pool = sorted((r for r in withtext if r["board"] == board and r not in chosen
                           and (r["verdict"] == "keep" or not self.cfg["claims_sample"].get("kept_only_boards", {}).get(board))), key=lambda r: r["id"])
            for r in rng.sample(pool, min(n, len(pool))):
                chosen.append(r); why[memory.key(r["board"], r["id"])] = f"seeded sample of {board} (sample, not the kept set)"
        return chosen[:cap], [memory.key(r["board"], r["id"]) for r in chosen[cap:]], why

    def s6_claims(self, records, dif, mem, rawjobs):
        chosen, over_cap, why = self.select_for_claims(records, dif, mem)
        if self.call_claude is None:
            self.log("S6", "skipped", reason="claude not runnable (probe failed or --no-claude)")
            return [], [{"key": memory.key(r["board"], r["id"]), "result": "call-failed", "error": "claude not runnable"} for r in chosen]

        def one(r):
            k = memory.key(r["board"], r["id"])
            posting = rawjobs[k][0]
            text = claims.prompt(posting)
            called = utc_now()
            resp = self.call_claude(text)
            return k, r, text, called, resp

        out, failed = [], []
        with ThreadPoolExecutor(max_workers=self.budget["claude_parallel"]) as ex:
            for k, r, text, called, resp in ex.map(one, chosen):
                self.claude_calls += 1
                fname = f"claims/{k.replace('/', '__')}.json"
                self.put(fname, {"called_at": called, "route": "claude -p (Claude Code CLI), --tools '', JSON schema",
                                 "model_requested": claims.MODEL, "model_used": claims.model_used(resp),
                                 "prompt_sha256": hashlib.sha256(text.encode()).hexdigest(), "why_selected": why[k],
                                 "response": resp})
                status, c = claims.parse(resp)
                if status != "ok":
                    failed.append({"key": k, "result": "call-failed", "file": fname,
                                   "error": str(resp.get("cli_error") or resp.get("result") or "")[:300]})
                    self.log("S6", "call-failed", key=k)
                    continue
                out.append({"key": k, "board": r["board"], "id": r["id"], "file": fname, "called_at": called,
                            "why_selected": why[k], "claims": c})
        self.put_jsonl("claims.jsonl", out)
        self.log("S6", "claims", called=self.claude_calls, ok=len(out), failed=len(failed), over_cap=len(over_cap))
        self.over_cap = over_cap
        return out, failed

    # ---- S7 checks ---------------------------------------------------------------------
    def s7_checks(self, claim_rows, rawjobs, liveness):
        pay_struct = {}
        for lv in liveness:
            pr = lv.get("pay_input_ranges")
            if pr:
                p = pr[0]
                pay_struct[memory.key(lv["board"], lv["id"])] = {"min": (p["min_cents"] or 0) / 100, "max": (p["max_cents"] or 0) / 100,
                                                                "currency": p.get("currency_type"), "source": "detail-get pay_input_ranges"}
        rows = []
        for c in claim_rows:
            posting, rj, _ = rawjobs[c["key"]]
            for chk in checks.check_all(c["claims"], posting, rj, self.cfg["claim_rules"], pay_struct.get(c["key"])):
                rows.append({"key": c["key"], "claim_file": c["file"], "field": chk["field"],
                             "claim": c["claims"][chk["field"]], "verdict": chk["verdict"], "evidence": chk["evidence"]})
        self.put_jsonl("checks.jsonl", rows)
        counts = {}
        for r in rows:
            counts.setdefault(r["field"], {}).setdefault(r["verdict"], 0)
            counts[r["field"]][r["verdict"]] += 1
        self.log("S7", "checks", **counts)
        return rows

    # ---- S8 memory ---------------------------------------------------------------------
    def updates(self, fetched, dif, liveness, check_rows):
        ups = []
        for res in fetched:
            if res.get("result") != "ok":
                continue
            a = res["attempts"][-1]
            src = {"kind": res["source_kind"], "run": self.run_id, "file": a.get("raw"), "sha256": a.get("sha256")}
            if res["source_kind"] == "board-list-REPLAYED":
                src["observed_at_source"] = self.cfg["replay"]["observed_at_source"]
            at = res["observed_at"]
            ups.append({"board_fact": res["board"], "field": "last_ok_fetch", "fact": memory.fact(len(res["jobs"]), src, at)})
            raw = {str(j["id"]): j for j in json.loads(res["body"].decode("utf-8"))["jobs"]}
            for j in res["jobs"]:
                k = memory.key(res["board"], j["id"])
                base = {"key": k, "board": res["board"], "id": j["id"]}
                rj = raw[j["id"]]
                ups += [dict(base, field="status", fact=memory.fact("listed", src, at)),
                        dict(base, field="title", fact=memory.fact(j["title"], src, at)),
                        dict(base, field="first_seen", fact=memory.fact(at, src, at)),
                        dict(base, field="published_at", fact=memory.fact(rj.get("first_published") or rj.get("publishedAt"), src, at))]
        list_at = {r["board"]: r.get("observed_at") for r in fetched if r.get("result") == "ok"}
        list_kind = {r["board"]: r.get("source_kind") for r in fetched if r.get("result") == "ok"}
        for lv in liveness:
            if lv["result"] == "unchecked" or (lv.get("role") == "control" and lv["result"] in ("listed", "uncertain")):
                if lv["result"] == "unchecked" and lv.get("role") != "control":
                    k = memory.key(lv["board"], lv["id"])
                    ups.append({"key": k, "board": lv["board"], "id": lv["id"], "field": "status",
                                "fact": memory.fact("missing-unconfirmed", {"kind": list_kind.get(lv["board"], "board-list"), "run": self.run_id,
                                                                            "note": f"missing from the list observed at {list_at.get(lv['board'])}; liveness {lv['reason']}"},
                                                    list_at.get(lv["board"]) or utc_now())})   # the list's time, not now (a replayed old list must not win)
                continue
            k = memory.key(lv["board"], lv["id"])
            src = {"kind": lv["source_kind"], "run": self.run_id, "url": lv.get("url"), "http_status": lv.get("status"), "sha256": lv.get("sha256")}
            value = {"gone": "gone", "listed": "listed", "uncertain": "missing-unconfirmed"}[lv["result"]]
            ups.append({"key": k, "board": lv["board"], "id": lv["id"], "field": "status", "fact": memory.fact(value, src, lv.get("at") or utc_now())})
        for c in check_rows:
            if c["verdict"] != "supported":
                continue
            b, pid = c["key"].rsplit("/", 1)
            fetched_at = next(r["observed_at"] for r in fetched if r["board"] == b)
            ups.append({"key": c["key"], "board": b, "id": pid, "field": f"{c['field']}_claim_checked",
                        "fact": memory.fact(c["claim"], {"kind": "claude-claim-checked", "run": self.run_id, "claim_file": c["claim_file"],
                                                        "check": "S7 " + c["field"], "verdict": "supported"}, fetched_at)})
        return ups

    def s8_commit(self, mem_at_read, ups):
        """Expected-version write; on a stale write reread, reconsider, re-merge ONCE (PLAN §4)."""
        mine = memory.boards_touched(ups)
        expected = self.read_version
        if self.hold_writes:
            self.log("S8", "hold", reason="P1 trigger: wait until another writer has written", expected=expected)
            t0 = self.clock()
            while self.memory.read()[0]["version"] == expected and self.clock() - t0 < self.budget["hold_seconds"]:
                self.sleep(0.2)
            self.log("S8", "hold-released", found=self.memory.read()[0]["version"])
        result = {"expected": expected, "attempts": []}
        base = mem_at_read
        for attempt in (1, 2):
            new, refused = memory.apply(base, ups)
            try:
                doc = self.memory.write(new, expected=expected, who=self.name, run=self.run_id,
                                        note=f"attempt {attempt}")
                result.update(result="written", version=doc["version"], parent_version=doc["parent_version"],
                              refused_older_facts=len(refused), refused_examples=refused[:5])
                result["attempts"].append({"attempt": attempt, "expected": expected, "result": f"accepted as v{doc['version']}"})
                self.log("S8", "memory-written", version=doc["version"], expected=expected, attempt=attempt, refused_older_facts=len(refused))
                break
            except StaleWrite as e:
                result["attempts"].append({"attempt": attempt, "expected": expected, "found": e.found, "result": "rejected: stale"})
                self.log("S8", "stale-write-rejected", expected=expected, found=e.found, attempt=attempt)
                if attempt == 2:
                    result.update(result="refused", reason="second stale write")
                    self.put("proposed-memory.json", new)
                    break
                doc, _ = self.memory.read()
                newer = {"boards": doc["boards"], "postings": doc["postings"]}
                if not memory.same_boards(base, newer, mine):
                    result.update(result="refused", reason=f"another writer changed my boards {sorted(mine)} between v{expected} and v{doc['version']}")
                    self.put("proposed-memory.json", new)
                    self.log("S8", "refused", reason=result["reason"])
                    break
                self.log("S8", "re-merge", from_version=doc["version"], reason="other writer touched only other boards; my updates re-applied to the newer version")
                base, expected = newer, doc["version"]
        self.put("memory-write.json", result)
        return result

    # ---- S9 notes ----------------------------------------------------------------------
    def s9_notes(self, fetched, liveness, check_rows, failed):
        es = []
        for res in fetched:
            at = res.get("observed_at") or (res["attempts"][-1]["observed_at"] if res["attempts"] else utc_now())
            es.append(notes.entry(res["board"], "-", "fetch", at, res["result"] if res.get("result") != "ok" else len(res["jobs"]),
                                  self.name, self.run_id, "board-fetch"))
        for lv in liveness:
            es.append(notes.entry(lv["board"], lv["id"], "liveness", lv.get("at") or "unchecked", lv["result"], self.name, self.run_id, lv.get("source_kind", "-")))
        for c in check_rows:
            b, pid = c["key"].rsplit("/", 1)
            es.append(notes.entry(b, pid, f"claim:{c['field']}", self.run_id, c["verdict"], self.name, self.run_id,
                                  "claude-claim + S7 check", quote=c["claim"].get("quote")))
        for f in failed:
            b, pid = f["key"].rsplit("/", 1)
            es.append(notes.entry(b, pid, "claim:*", self.run_id, "call-failed", self.name, self.run_id, "claude-claim"))
        result = {"attempts": []}
        for attempt in (1, 2, 3):
            doc, _ = self.notes.read()
            new, counts = notes.apply({"entries": doc["entries"], "conflicts": doc["conflicts"]}, es)
            try:
                d = self.notes.write(new, expected=doc["version"], who=self.name, run=self.run_id, note=f"attempt {attempt}")
                result.update(result="written", version=d["version"], **counts)
                result["attempts"].append({"attempt": attempt, "expected": doc["version"], "result": f"accepted as v{d['version']}"})
                break
            except StaleWrite as e:
                result["attempts"].append({"attempt": attempt, "expected": doc["version"], "found": e.found, "result": "rejected: stale; reread"})
        else:
            result["result"] = "refused"
        self.put("notes-write.json", result)
        self.log("S9", "notes", **{k: v for k, v in result.items() if k != "attempts"})
        return result

    # ---- the watcher ---------------------------------------------------------------------
    def run(self) -> dict:
        self.log("S2", "start", mode=self.mode, boards=[b["slug"] for b in self.boards], budgets=self.budget)
        fetched = self.s2_fetch()
        records, rawjobs = self.s3_records(fetched)
        mem, dif = self.s4_diff(fetched)
        live = self.s5_liveness(fetched, dif, mem)
        claim_rows, failed = self.s6_claims(records, dif, mem, rawjobs)
        check_rows = self.s7_checks(claim_rows, rawjobs, live)
        mw = self.s8_commit(mem, self.updates(fetched, dif, live, check_rows))
        nw = self.s9_notes(fetched, live, check_rows, failed)
        report = {"watcher": self.name, "run": self.run_id, "mode": self.mode,
                  "boards": [{"board": r["board"], "result": r.get("result"), "postings": len(r["jobs"]) if r.get("result") == "ok" else None,
                              "error": r.get("error"), "attempts": [{k: v for k, v in a.items()} for a in r["attempts"]]} for r in fetched],
                  "requests": self.requests, "detail_requests": self.detail_requests, "claude_calls": self.claude_calls,
                  "claims_over_cap": getattr(self, "over_cap", []), "call_failed": len(failed),
                  "memory_write": mw, "notes_write": nw, "seconds": round(self.clock() - self.t0, 1)}
        self.put("report.json", report)
        self.log("S9", "stop", memory=mw.get("result"), notes=nw.get("result"))
        return report
