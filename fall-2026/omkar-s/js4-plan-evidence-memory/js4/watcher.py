"""One watcher = one OS process running PLAN.md S2-S9 on its own boards, writing the SHARED memory.

    python3 -m js4.watcher --run RUN --watcher G|AL --mode live|seeded [--seed DIR] [--no-claude]

Normally started by js4.run (the coordinator). Every edge condition in PLAN.md §4 is evaluated here and
written to runs/<run>/<watcher>/trace.jsonl as {"edge", "ok", "detail"}; a failed halting edge stops the
watcher with a refusal record (why, evidence, what would let it resume). Exit codes: 0 done · 2 halt ·
3 done but INCOMPLETE (a board suspect/incomplete, a lookup not checked, or a deferred budget) · 4 stale write.
"""
import argparse
import datetime as dt
import gzip
import hashlib
import json
import os
import sys

from js3 import scorer, textutil as tu
from js3.js2 import ats, persona as persona_mod, transport

from . import checks, claude, collect, memory, store
from .budget import Budget, BudgetExhausted

BASE = store.BASE
WATCH_ATS = {"G": ("greenhouse",), "AL": ("ashby", "lever")}
LOOKUP_ATS = ("greenhouse", "lever")


def utcnow():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Halt(Exception):
    def __init__(self, step, why, evidence, resume):
        super().__init__(f"{step}: {why}")
        self.step, self.why, self.evidence, self.resume = step, why, evidence, resume


class Watcher:
    def __init__(self, run, watcher, mode, seed_dir=None, base=BASE, state_dir=None, get=transport.get,
                 claude_call=claude.call, use_claude=True, sources_path=None, budgets_path=None, persona_path=None):
        self.run, self.w, self.mode, self.base = run, watcher, mode, base
        self.seed_dir = seed_dir
        self.out = os.path.join("runs", run, watcher)
        self.state_dir = state_dir or os.path.join(base, "state")
        self.get, self.claude_call, self.use_claude = get, claude_call, use_claude
        with open(sources_path or os.path.join(base, "config", "sources.json"), encoding="utf-8") as f:
            self.sources = [s for s in json.load(f)["sources"] if s["ats"] in WATCH_ATS[watcher]]
        bp = budgets_path or os.path.join(base, "config", "budgets.json")
        self.budget = Budget.load(bp, watcher)
        with open(bp, encoding="utf-8") as f:
            self.bcfg = json.load(f)
        self.persona = persona_mod.load(persona_path or os.path.join(base, "persona", "aarav-patel.example.json"))
        self.cfg = scorer.load_filter(os.path.join(base, "filter", "filter-v1.6.json"))
        self.mem = memory.Memory(self.state_dir)
        self.counts = {}
        self.incomplete = []

    # ---------- trace ----------
    def p(self, rel):
        return os.path.join(self.base, self.out, rel)

    def trace(self, step, **data):
        store.append_jsonl(self.p("trace.jsonl"), dict(utc=utcnow(), watcher=self.w, step=step, **data), self.base)

    def edge(self, name, ok, detail, halt=None):
        self.trace("edge", edge=name, ok=bool(ok), detail=detail)
        if not ok and halt:
            raise Halt(name, detail, halt[0], halt[1])
        return ok

    def src(self, kind, **kw):
        return dict(kind=kind, run=self.run, watcher=self.w, seeded=self.mode == "seeded", **kw)

    # ---------- S2 ----------
    def s2_read(self):
        base, snap = self.mem.read()
        recs = snap["records"]
        bad = [k for k, r in recs.items() if not isinstance(k, str) or not provenance_ok(r, recs)]
        self.edge("S2->S3", isinstance(base, int) and base >= 0 and not bad,
                  f"memory version {base}, {len(snap['records'])} records, {len(bad)} without provenance",
                  halt=(f"records without a src block: {bad[:5]}", "repair or remove those records by hand"))
        self.base_version, self.snap = base, snap
        self.trace("S2", base_version=base, records=len(snap["records"]))

    def mem_board(self, source):
        return {k: r for k, r in self.snap["records"].items()
                if r.get("kind") == "posting" and r.get("board") == source}

    @staticmethod
    def is_listed(rec):
        return ((rec.get("facts") or {}).get("status") or {}).get("value") in ("listed", "live")

    # ---------- S3 + S3b ----------
    def s3_collect(self):
        seed_meta = None
        if self.mode == "seeded":
            with open(os.path.join(self.seed_dir, "sources.json"), encoding="utf-8") as f:
                seed_meta = json.load(f)
        self.boards = []
        for s in self.sources:
            b = collect.board(s, self.budget, self.get, self.seed_dir if self.mode == "seeded" else None, seed_meta)
            body = b.pop("body", None)
            if body is not None:
                rel = os.path.join(self.out, "raw", b["source"].replace(":", "-") + ".json.gz")
                path = store.check(rel, self.base)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "wb") as f:
                    f.write(gzip.compress(body, mtime=0))
                b["raw_path"] = rel
            self.boards.append(b)
            self.trace("S3", board=b["source"], status=b["status"], count=b["count"], http=b.get("http_status"),
                       sha256=b.get("sha256"), observed_utc=b.get("observed_utc"), reason=b["reason"],
                       attempts=b.get("attempts"))
        # edge S3 -> S3b: re-read the saved bytes; hash and count must match what was recorded
        for b in self.boards:
            if b["status"] != "ok":
                continue
            with gzip.open(store.check(b["raw_path"], self.base)) as f:
                body = f.read()
            ok = (b.get("http_status") == 200 and hashlib.sha256(body).hexdigest() == b["sha256"]
                  and len(ats.parse(b["ats"], body)) == b["count"])
            if not self.edge("S3->S3b", ok, f"{b['source']}: http {b.get('http_status')}, saved bytes hash/count "
                                            f"{'match' if ok else 'DO NOT match'}"):
                b["status"], b["reason"] = "error", "saved bytes do not match the recorded hash/count"

    def s3b_health(self):
        hc = self.bcfg["board_health"]
        for b in self.boards:
            prev = ((self.snap["records"].get("board:" + b["source"]) or {}).get("facts") or {}).get("last_complete")
            prev_count = (prev or {}).get("value", {}).get("count")
            mb = self.mem_board(b["source"])
            cur_ids = {p["id"] for p in b["postings"]}
            still = sum(1 for k, r in mb.items() if self.is_listed(r) and r["id"] in cur_ids)
            b["prev_complete"] = (prev or {}).get("value")
            b["still_listed"] = still
            if b["status"] in ("error", "deferred"):
                b["health"], why = "incomplete", f"{b['status']}: {b['reason']}"
            elif b["status"] == "empty" or b["count"] == 0:
                b["health"], why = "suspect", ("HTTP 200 with 0 postings" +
                                               (f"; last complete look had {prev_count}" if prev_count else
                                                "; no earlier look: cannot tell (AB4)"))
            elif prev_count:
                r1, r2 = b["count"] / prev_count, still / prev_count
                if r1 < hc["min_count_ratio"] or r2 < hc["min_still_listed_ratio"]:
                    b["health"], why = "suspect", (f"count {b['count']} vs last {prev_count} ({r1:.0%}); still listed "
                                                   f"{still} ({r2:.0%}); thresholds {hc}")
                else:
                    b["health"], why = "ok", f"count {b['count']} vs last {prev_count} ({r1:.0%}); still listed {still} ({r2:.0%})"
            else:
                b["health"], why = "ok", f"first complete look: {b['count']} postings"
            b["health_why"] = why
            self.edge("S3b->S4", b["health"] == "ok", f"{b['source']}: {b['health']}: {why}")
            if b["health"] != "ok":
                self.incomplete.append(f"{b['source']} {b['health']}: {why}")

    # ---------- S4 ----------
    def s4_filter(self):
        self.records = {}
        for b in self.boards:
            if b["health"] != "ok":
                continue
            recs = [scorer.evaluate(p, self.persona, self.cfg) for p in b["postings"]]
            sums_ok = all(abs(sum(l["points"] for l in r["lines"]) - r["score"]) < 1e-6 for r in recs)
            self.edge("S4->S5", len(recs) == b["count"] and sums_ok,
                      f"{b['source']}: {len(recs)} records for {b['count']} postings; points sum to score: {sums_ok}",
                      halt=("record count or score invariant broken", "fix the scorer; nothing was written"))
            for p, r in zip(b["postings"], recs):
                self.records[(b["source"], p["id"])] = r
        kept = [r for r in self.records.values() if r["verdict"] == "keep"]
        store.write_text(os.path.join(self.out, "records.jsonl"),
                         "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in self.records.values()), self.base)
        self.trace("S4", records=len(self.records), kept=len(kept), filter=self.cfg["version"])

    # ---------- S5 ----------
    def s5_diff(self):
        self.diff = {}
        for b in self.boards:
            if b["health"] != "ok":
                continue
            mb = self.mem_board(b["source"])
            mem_ids = {r["id"]: r for r in mb.values()}
            listed = {i for i, r in mem_ids.items() if self.is_listed(r)}
            cur = [p["id"] for p in b["postings"]]
            if not all(isinstance(i, str) for i in cur):
                raise Halt("S5->S6", "a posting id is not a string", cur[:3], "fix the parser")
            first_look = b.get("prev_complete") is None
            unseen = sorted(i for i in cur if i not in mem_ids)
            # PLAN §4: on a board's first complete look nothing is "new"; it is "first observed"
            new, first_obs = ([], unseen) if first_look else (unseen, [])
            relisted = sorted(i for i in cur if i in mem_ids and i not in listed)
            still = sorted(i for i in cur if i in listed)
            not_listed = sorted(listed - set(cur))
            self.diff[b["source"]] = {"new": new, "first_observed": first_obs, "relisted": relisted,
                                      "still_listed": still, "not_listed": not_listed, "first_look": first_look}
            # S5->S6 (PLAN §4, rewritten 2026-11-28 after the second TA-style review): every bucket of the diff is
            # checked id by id against the ids re-parsed from the SAVED raw bytes and against memory's records.
            # This is an internal-consistency check: it catches a diff bug, not wrong data (S3b catches that).
            raw_ids = {p["id"] for p in ats.parse(b["ats"], gzip.open(store.check(b["raw_path"], self.base)).read())}
            ok, why = diff_consistent(self.diff[b["source"]], raw_ids, mb, self.is_listed)
            ok = ok and len(raw_ids) == b["count"]
            self.edge("S5->S6", ok, f"{b['source']}: new {len(new)} + first observed {len(first_obs)} + relisted "
                                    f"{len(relisted)} + still {len(still)} = {b['count']}; not listed {len(not_listed)}"
                                    + ("" if ok else f"; {why}"),
                      halt=("diff identities do not hold", "fix the diff; nothing was written"))

    # ---------- S6 ----------
    def s6_liveness(self):
        self.live = {}
        self.recheck = {}
        if self.mode == "seeded":
            self.trace("S6", skipped="seeded day: no live lookup against saved lists (PLAN §2)")
            return
        cap = self.budget.limits["max_lookups_per_board"]
        for b in self.boards:
            if b["health"] != "ok":
                continue
            d = self.diff[b["source"]]
            if b["ats"] not in LOOKUP_ATS:
                for i in d["not_listed"]:
                    self.live[(b["source"], i)] = {"id": i, "status": "unknown", "method": "none",
                                                   "reason": "ashby: list-only; absence is not_listed_unverified"}
                for (s, i), r in self.records.items():
                    if s == b["source"] and r["verdict"] == "keep":
                        self.live[(s, i)] = {"id": i, "status": "unknown", "method": "none",
                                             "reason": "ashby: no per-posting endpoint; listed in this run's list"}
                continue
            kept_today = [i for (s, i), r in self.records.items() if s == b["source"] and r["verdict"] == "keep"]
            mb = {r["id"]: r for r in self.mem_board(b["source"]).values()}

            def was_kept(i):
                return ((mb.get(i, {}).get("facts") or {}).get("filter") or {}).get("value") == "keep"

            def published(i):
                return ((mb.get(i, {}).get("facts") or {}).get("employer_published") or {}).get("value") or ""
            # PLAN §9 2026-11-28 reopening: not-listed postings memory had as KEPT go first, then newest first.
            nl = sorted(d["not_listed"], key=lambda i: (not was_kept(i), _neg(published(i))))
            # PLAN §9 row 9 (found by day 3): postings an earlier run left not_listed_unverified / unknown and that
            # are still absent from this complete list are looked up again, after this run's own not-listed ones.
            cur_ids = {p["id"] for p in b["postings"]}
            unver = sorted((r["id"] for r in mb.values()
                            if ((r.get("facts") or {}).get("status") or {}).get("value") in ("not_listed_unverified",)
                            and r["id"] not in cur_ids),
                           key=lambda i: (not was_kept(i), _neg(published(i))))
            self.recheck[b["source"]] = unver
            queue = kept_today + nl + unver
            for n, i in enumerate(queue):
                if n >= cap:
                    self.live[(b["source"], i)] = {"id": i, "status": "not_checked", "method": "lookup",
                                                   "reason": f"over the per-board cap of {cap}"}
                    continue
                row = collect.liveness(b["ats"], b["slug"], i, self.budget, self.get)
                self.live[(b["source"], i)] = row
                self.trace("S6", board=b["source"], id=i, status=row["status"], http=row.get("http_status"),
                           reason=row.get("reason", ""), why_checked="kept today" if i in kept_today else
                           ("kept in memory, not listed" if was_kept(i) and i in d["not_listed"] else
                            "re-check of an earlier unverified posting" if i not in d["not_listed"] else "not listed"))
            if len(queue) > cap:
                self.incomplete.append(f"{b['source']}: {len(queue) - cap} lookups over the cap: not_checked")
        rows = [dict(r, board=s, job=None) for (s, i), r in self.live.items()]
        store.write_text(os.path.join(self.out, "liveness.jsonl"),
                         "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), self.base)

    # ---------- S7 + S8 ----------
    def _posting(self, source, pid):
        b = next(b for b in self.boards if b["source"] == source)
        return b, next(p for p in b["postings"] if p["id"] == pid)

    def s7_s8(self):
        self.summaries, self.checks = {}, []
        kept = [(s, i) for (s, i), r in self.records.items() if r["verdict"] == "keep"]
        n = 0
        for s, i in kept:
            b, p = self._posting(s, i)
            row = self.live.get((s, i))
            if row and row["status"] == "gone":
                self.edge("S6->S7", True, f"{s}:{i} gone (HTTP 404 this run): not summarized")
                self.checks.append(dict(checks.check_live(b["status"], True, row), key=f"{s}:{i}"))
                continue
            if self.mode == "live" and row is None:
                self.edge("S6->S7", False, f"{s}:{i} kept but has no liveness row")
                continue
            text = tu.clean(p.get("content"))
            summ, why = None, None
            if self.use_claude:
                n += 1
                try:
                    r = self.claude_call(claude.summary_prompt(p["title"], text), self.budget,
                                         os.path.join(self.out, "claude", f"{n:02d}-summary-{i}.json"), "summary")
                    if r["ok"]:
                        try:
                            summ = claude.parse_json(r["text"])
                            probs = claude.validate_summary(summ)
                            if probs:
                                summ, why = None, "malformed: " + "; ".join(probs)
                        except ValueError as e:
                            why = f"malformed: {e}"
                    else:
                        why = f"claude error: {r['error']}"
                except BudgetExhausted as e:
                    why = f"not generated: budget {e}"
                    self.incomplete.append(f"{s}:{i}: summary not generated ({e})")
            else:
                why = "not generated: Claude unavailable (S1 probe failed or --no-claude)"
            self.edge("S7->S8", summ is not None, f"{s}:{i}: " + ("summary valid" if summ else why))
            key = f"{s}:{i}"
            raw = b["raw_jobs"].get(i) or {}
            lookup_job = (row or {}).get("job")
            # C1 live
            if self.mode == "seeded":
                c1 = {"claim": "live", "check": "C1 per-posting lookup", "result": "not_checkable",
                      "basis": "seeded day", "why": "seeded day: listed in the 2026-11-17 list; no lookup (PLAN §2)"}
            else:
                c1 = checks.check_live(b["status"], True, row)
            res = [c1]
            # C2 new
            d = self.diff[s]
            prev = b.get("prev_complete")
            if i in d["new"]:  # only a "new" claim is checked (C2); first look / seen before make no such claim
                res.append(checks.check_new(True, (prev or {}).get("observed_utc"), prev is not None,
                                            checks.employer_published(b["ats"], raw)))
            elif i in d["first_observed"]:
                res.append({"claim": "first observed", "check": "C2 employer publish date vs memory's last complete look",
                            "result": "not_checkable", "basis": "first complete look at this board",
                            "why": "no claim of 'new' is made on a board's first look"})
            if summ:
                res.append(checks.check_location(summ["location"], b["ats"], raw, text))
                res.append(checks.check_sponsorship(summ["sponsorship"], text))
                res.append(checks.check_pay(summ["pay"], text, lookup_job))
            self.summaries[key] = {"summary": summ, "why": why, "injection_seen": (summ or {}).get("injection_seen"),
                                   "reply_path": os.path.join(self.out, "claude", f"{n:02d}-summary-{i}.json")
                                   if self.use_claude else None}
            for c in res:
                self.checks.append(dict(c, key=key, checks_version=checks.CHECKS_VERSION))
        # the canary (PLAN §4 S8->S9 b): a planted wrong claim must come back contradicted
        sample = next(iter(kept), None)
        text = tu.clean(self._posting(*sample)[1].get("content")) if sample else "no posting kept this run"
        canary = [dict(checks.check_pay({"min": 424242, "max": 979797, "period": "year", "quote": "planted"}, text),
                       key="CANARY-pay", canary=True),
                  dict(checks.check_sponsorship({"value": "sponsors", "quote": "We proudly sponsor every visa (planted)."},
                                                text), key="CANARY-sponsor", canary=True)]
        self.checks += canary
        one_each = len({(c["key"], c["check"]) for c in self.checks}) == len(self.checks)
        self.edge("S8->S9", one_each and all(c["result"] == "contradicted" for c in canary),
                  f"{len(self.checks) - 2} claim verdicts, one per claim: {one_each}; canary results "
                  f"{[c['result'] for c in canary]}",
                  halt=("the checker did not catch the planted claim (or a claim got two verdicts)",
                        "fix js4/checks.py; a checker that cannot say no is not used"))
        store.write_text(os.path.join(self.out, "checks.jsonl"),
                         "".join(json.dumps(c, ensure_ascii=False) + "\n" for c in self.checks), self.base)
        store.write_json(os.path.join(self.out, "summaries.json"), self.summaries, self.base)

    # ---------- S9 ----------
    def _obs(self, up, kind, **kw):
        """One observation record, stored once (key "obs:<id>"); facts point to it by id. Lineage is explicit:
        every fact names the one observation (HTTP response, computation or Claude call) it came from."""
        h = hashlib.sha256(json.dumps([kind, kw], sort_keys=True, default=str).encode()).hexdigest()[:12]
        oid = f"obs:{self.run}:{self.w}:{kind}:{h}"
        if oid not in up:
            up[oid] = {"kind": "observation", "obs_kind": kind, "run": self.run, "watcher": self.w,
                       "seeded": self.mode == "seeded", "ingested_utc": self.now, **kw}
        return oid

    def s9_upserts(self):
        up, self.now = {}, utcnow()
        for b in self.boards:
            bkey = "board:" + b["source"]
            old = self.snap["records"].get(bkey) or {"kind": "board", "board": b["source"], "facts": {}}
            rec = json.loads(json.dumps(old))
            bsrc = self._obs(up, "board_list", board=b["source"], url=b.get("url"), observed_utc=b.get("observed_utc"),
                             sha256=b.get("sha256"), http_status=b.get("http_status"), status=b["status"],
                             raw_path=b.get("raw_path"))
            rec["facts"]["health"] = {"value": b["health"], "why": b["health_why"], "src": bsrc}
            if b["health"] == "ok":
                rec["facts"]["last_complete"] = {"value": {"count": b["count"], "observed_utc": b["observed_utc"],
                                                           "sha256": b["sha256"], "run": self.run,
                                                           "seeded": self.mode == "seeded"}, "src": bsrc}
            up[bkey] = rec
            if b["health"] != "ok":
                continue  # PLAN §4: no posting record of a suspect/incomplete board changes
            d = self.diff[b["source"]]
            fsrc = self._obs(up, "computed", by="js3.scorer", filter_version=self.cfg["version"],
                             board=b["source"], observed_utc=b["observed_utc"])
            field = {"greenhouse": "first_published", "ashby": "publishedAt", "lever": "createdAt"}[b["ats"]]

            def lookup_src(row):
                return self._obs(up, "posting_lookup", url=row["url"], observed_utc=row["observed_utc"],
                                 http_status=row.get("http_status"))
            for p in b["postings"]:
                key = f"{b['source']}:{p['id']}"
                old = self.snap["records"].get(key)
                rec = json.loads(json.dumps(old)) if old else {"kind": "posting", "board": b["source"], "id": p["id"],
                                                               "facts": {}}
                f = rec["facts"]
                f["title"] = {"value": p["title"], "untrusted_text": True, "src": bsrc}
                f["url"] = {"value": p.get("absolute_url"), "untrusted_text": True, "src": bsrc}
                f["listed"] = {"value": True, "src": bsrc}
                row = self.live.get((b["source"], p["id"]))
                if row and row["status"] in ("live", "gone"):
                    f["status"] = {"value": row["status"], "src": lookup_src(row)}
                else:
                    f["status"] = {"value": "listed", "src": bsrc}
                if "first_observed" not in f:
                    f["first_observed"] = {"value": b["observed_utc"], "src": bsrc,
                                           "note": "first complete look at this board" if d["first_look"] else "new to memory"}
                f["employer_published"] = {"value": checks.employer_published(b["ats"], b["raw_jobs"].get(p["id"])),
                                           "field": field, "src": bsrc}
                r = self.records[(b["source"], p["id"])]
                f["filter"] = {"value": r["verdict"], "score": r["score"], "src": fsrc}
                cl = [c for c in self.checks if c.get("key") == key and not c.get("canary")]
                summ = (self.summaries.get(key) or {}).get("summary")
                if summ:
                    msrc = self._obs(up, "model", model=claude.MODEL, posting=key,
                                     reply_path=(self.summaries.get(key) or {}).get("reply_path"),
                                     observed_utc=self.now)
                    acc, prop = {}, {}
                    for name, chk in (("location", "C3"), ("sponsorship", "C4"), ("pay", "C5")):
                        v = next((c for c in cl if c["check"].startswith(chk)), None)
                        entry = {"value": summ[name], "untrusted_text": True, "src": msrc,
                                 "verdict": {"check": v["check"], "result": v["result"], "why": v["why"],
                                             "checks_version": checks.CHECKS_VERSION} if v else None}
                        (acc if v and v["result"] == "verified" else prop)[name] = entry
                    f["claims"] = acc            # facts: verified against the source
                    f["proposed_claims"] = prop  # not verified: kept with their verdict, never used as fact
                up[key] = rec
            rechecked = [i for i in getattr(self, "recheck", {}).get(b["source"], [])
                         if (self.live.get((b["source"], i)) or {}).get("status") in ("gone", "live")]
            for i in d["not_listed"] + rechecked:
                key = f"{b['source']}:{i}"
                rec = json.loads(json.dumps(self.snap["records"][key]))
                f = rec["facts"]
                row = self.live.get((b["source"], i)) or {"status": "not_checked", "method": "none", "reason": ""}
                f["listed"] = {"value": False, "src": bsrc, "note": "absent from this complete list"}
                if row["status"] == "gone":
                    f["status"] = {"value": "gone", "src": lookup_src(row)}
                elif row["status"] == "live":
                    f["status"] = {"value": "live_unlisted", "src": lookup_src(row)}
                else:
                    f["status"] = {"value": "not_listed_unverified", "src": bsrc,
                                   "lookup": {"status": row["status"], "reason": row.get("reason", "")}}
                up[key] = rec
        return up

    def s9_write(self):
        up = self.s9_upserts()
        self.trace("S9", base_version=self.base_version, upserts=len(up))
        hold = os.environ.get("JS4_HOLD_BEFORE_WRITE")  # premortem trigger only (PREMORTEM.md P1)
        if hold:
            import time
            time.sleep(float(hold))
        try:
            res = self.mem.commit(f"watcher-{self.w}", self.base_version, up,
                                  f"{self.mode} run {self.run}: {len(up)} records from {len(self.boards)} boards",
                                  run=self.run)
            self.trace("S9", result="accepted", version=res["version"])
            return res
        except memory.StaleWrite as e:
            self.trace("S9", result="rejected_stale", base=e.base, current=e.current, proposal=e.proposal_id)
            return {"result": "rejected_stale", "base": e.base, "current": e.current, "proposal": e.proposal_id}

    # ---------- whole ----------
    def go(self):
        out = {"run": self.run, "watcher": self.w, "mode": self.mode, "started_utc": utcnow()}
        try:
            self.s2_read()
            self.s3_collect()
            self.s3b_health()
            self.s4_filter()
            self.s5_diff()
            self.s6_liveness()
            self.s7_s8()
            out["write"] = self.s9_write()
            out["exit"] = "stale" if out["write"]["result"] == "rejected_stale" else (
                "incomplete" if self.incomplete else "done")
        except Halt as h:
            out.update(exit="halt", halt={"step": h.step, "why": h.why, "evidence": h.evidence, "resume": h.resume})
            self.trace("HALT", halt=out["halt"])
        out.update(finished_utc=utcnow(), budget=self.budget.snapshot(), incomplete=self.incomplete,
                   base_version=getattr(self, "base_version", None),
                   boards=[{k: b.get(k) for k in ("source", "status", "health", "health_why", "count", "still_listed",
                                                  "http_status", "sha256", "observed_utc", "reason", "seeded",
                                                  "prev_complete", "raw_path", "attempts")}
                           for b in getattr(self, "boards", [])],
                   diff={s: {k: (v if isinstance(v, bool) else len(v)) for k, v in d.items()}
                         for s, d in getattr(self, "diff", {}).items()},
                   kept=[f"{s}:{i}" for (s, i), r in getattr(self, "records", {}).items() if r["verdict"] == "keep"],
                   liveness={f"{s}:{i}": {k: v for k, v in r.items() if k != "job"}
                             for (s, i), r in getattr(self, "live", {}).items()})
        store.write_json(os.path.join(self.out, "result.json"), out, self.base)
        return out


def diff_consistent(d, raw_ids, mem_board, is_listed):
    """-> (ok, why). Each id in each bucket must be where its bucket says it is:
    new / first_observed: in today's raw bytes, not in memory · relisted: in raw, in memory, not listed there ·
    still_listed: in raw and listed in memory · not_listed: listed in memory and NOT in raw.
    The buckets must be disjoint and together cover raw ids plus memory's listed ids exactly."""
    mem = {r["id"]: r for r in mem_board.values()}
    listed = {i for i, r in mem.items() if is_listed(r)}
    bad = []
    for i in d["new"] + d["first_observed"]:
        if i not in raw_ids or i in mem:
            bad.append(f"new/first {i}")
    for i in d["relisted"]:
        if i not in raw_ids or i not in mem or i in listed:
            bad.append(f"relisted {i}")
    for i in d["still_listed"]:
        if i not in raw_ids or i not in listed:
            bad.append(f"still {i}")
    for i in d["not_listed"]:
        if i in raw_ids or i not in listed:
            bad.append(f"not_listed {i}")
    buckets = d["new"] + d["first_observed"] + d["relisted"] + d["still_listed"] + d["not_listed"]
    if len(buckets) != len(set(buckets)):
        bad.append("an id is in two buckets")
    if set(buckets) != raw_ids | listed:
        bad.append(f"{len(raw_ids | listed - set(buckets))} ids missing from every bucket")
    return not bad, "; ".join(bad[:5])


def provenance_ok(rec, recs):
    """Every fact names an observation that exists. 'claims' / 'proposed_claims' are GROUPS of facts (one per
    claim), so each member must name one. (2026-11-28: the first version of this gate treated a group as one
    fact, and halted day 2 on day 1's 7 kept postings; see FRICTIONAL.)"""
    for name, f in (rec.get("facts") or {}).items():
        members = f.values() if name in ("claims", "proposed_claims") and isinstance(f, dict) else [f]
        for m in members:
            if not isinstance(m, dict) or m.get("src") not in recs:
                return False
    return True


def _neg(s):
    """Sort key for newest first on ISO strings."""
    return tuple(-ord(c) for c in s)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--run", required=True)
    ap.add_argument("--watcher", choices=list(WATCH_ATS), required=True)
    ap.add_argument("--mode", choices=["live", "seeded"], required=True)
    ap.add_argument("--seed")
    ap.add_argument("--no-claude", action="store_true")
    a = ap.parse_args(argv)
    w = Watcher(a.run, a.watcher, a.mode, seed_dir=os.path.join(BASE, a.seed) if a.seed else None,
                use_claude=not a.no_claude)
    out = w.go()
    print(json.dumps({k: out.get(k) for k in ("watcher", "exit", "write", "incomplete")}, indent=1))
    return {"done": 0, "halt": 2, "incomplete": 3, "stale": 4}[out["exit"]]


if __name__ == "__main__":
    sys.exit(main())
