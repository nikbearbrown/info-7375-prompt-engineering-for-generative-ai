"""One watcher, as its own operating-system process (PLAN.md sections 3-5):
P2 collect, P1 read-notes, P3 diff, P4 filter, P5 claims, P6 lookup, P7 verify, P8 write-notes and,
only after a stale write, P8b rewrite-notes. Between steps it runs the edge checks (js4/edges.py); a
failed check stops the watcher before the next step and nothing is written to the notes (halt). A
budget that runs out, a failed board or a barrier that times out defers. Every step is logged."""
import argparse
import datetime
import hashlib
import json
import os
import pathlib
import sys
import time

from jsagent import check as js2check
from jsagent import loop, persona, policy, providers, transport
from js3 import corpus, filtering
from js4 import claims, checks, edges, lookup, plan, sourcetext, store

HERE = pathlib.Path(__file__).resolve().parent.parent
BARRIER_TIMEOUT = 30


class Stop(Exception):
    def __init__(self, kind, reason):
        super().__init__(f"{kind}: {reason}")
        self.kind, self.reason = kind, reason


def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def sid_for(label):
    return "src-" + hashlib.sha256(json.dumps(label, sort_keys=True).encode()).hexdigest()[:16]


class Watcher:
    def __init__(self, project, run_id, wid, mode, replay=None, barrier=None, barrier_count=2,
                 memory="runs/memory", wrong_version=None):
        self.project = pathlib.Path(project).resolve()
        self.run_id, self.wid, self.mode, self.replay = run_id, wid, mode, replay
        self.barrier, self.barrier_count = barrier, barrier_count
        text = (self.project / "PLAN.md").read_text()
        self.plan = plan.parse(text)
        self.w = self.plan["watchers"][wid]
        self.budget = self.w["budget"]
        all_boards = json.loads((self.project / "boards.json").read_text())["boards"]
        self.boards = [b for name in self.w["boards"] for b in all_boards if b["name"] == name]
        self.owned = {b["token"] for b in self.boards}
        self.dir = self.project / "runs" / run_id / wid
        self.files = policy.Files(self.project, self.project / "runs")
        self.memory, self.wrong_version = memory, wrong_version
        store_cls = store.Store
        if wrong_version == "WV1":  # premortem T2 only: the deliberately wrong store (tests/js4_wrong_versions.py)
            sys.path.insert(0, str(self.project))
            from tests.js4_wrong_versions import LastWriterWins as store_cls
        self.store = store_cls(self.project / memory, runs_root=self.project / "runs")
        self.view = persona.public_view(persona.load(self.project / "persona" / "alex_morgan.json"))
        self.cfg = filtering.load_config(self.project / "filter-v1.1.json")
        self.t0 = time.monotonic()
        self.lookup_transport = lookup.Live()

    # ---- bookkeeping
    def rel(self, p):
        return str(pathlib.Path(p).resolve().relative_to(self.project))

    def save(self, name, obj):
        return self.files.write(self.dir / name, (json.dumps(obj, indent=1, ensure_ascii=False) + "\n").encode())

    def log(self, **kw):
        self.files.append(self.dir / "steps.jsonl", (json.dumps({"at": utc(), **kw}) + "\n").encode())

    def left(self):
        return self.budget["max_watcher_seconds"] - (time.monotonic() - self.t0)

    def step(self, name, fn, edge=None):
        if self.left() <= 0:
            raise Stop("defer", f"the watcher's {self.budget['max_watcher_seconds']} s ran out before {name}")
        self.log(step=name, event="start")
        out = fn()
        self.log(step=name, event="done", seconds=round(time.monotonic() - self.t0, 2))
        if edge:
            problems = getattr(edges, edge)(self.project / "runs" / self.run_id, self.wid, self.project)
            self.log(step=name, event="edge", edge=edge, problems=problems)
            if problems:
                raise Stop("halt", f"{edge} failed after {name}: {problems[:3]}")
        return out

    # ---- P2
    def collect(self):
        root = self.dir / "collect"
        files = policy.Files(self.project, root)
        if self.mode == "SEEDED":
            reader = policy.Files(self.project, self.project / "runs")
            t = transport.Replay(self.project / self.replay, read=reader.read)
        else:
            t = transport.Live()
        b = {k: self.budget[k] for k in ("max_boards", "max_requests", "max_seconds")}
        self.loop_id = f"{self.run_id}-{self.wid}"
        self.rep = loop.run(self.boards, b, t, files, self.loop_id, self.view)
        self.loop_dir = root / self.loop_id
        self.trace = [json.loads(l) for l in (self.loop_dir / "trace.jsonl").read_text().splitlines() if l.strip()]
        return self.rep

    # ---- P1
    def read_notes(self):
        problems = self.store.verify()
        if problems:
            raise Stop("halt", f"E2: the notes fail their checks: {problems[:3]}")
        self.n, self.notes, self.sha = self.store.newest()
        self.save("notes-read.json", {"version": self.n, "sha256": self.sha, "read_at": utc(),
                                      "path": self.rel(self.store.path(self.n)), "memory": self.memory})

    # ---- sources: one label per saved response
    def list_labels(self):
        seeded, m = {}, {}
        if self.mode == "SEEDED":
            m = json.loads((self.project / self.replay).read_text())
            seeded = {e["sha256"]: e for k, e in m.items() if not k.startswith("_")}
        labels, url = {}, None
        for e in self.trace:
            if e["event"] == "request":
                url = e["url"]
            elif e["event"] == "response":
                lab = {"kind": "list", "url": url, "raw_file": e["raw_file"], "sha256": e["sha256"],
                       "watcher": self.wid, "run": self.run_id, "mode": self.mode, "http_status": e["status"]}
                if self.mode == "SEEDED":
                    orig = seeded.get(e["sha256"])
                    if orig is None:
                        raise Stop("halt", f"E9: replayed bytes {e['raw_file']} match no saved 2026-11-25 response")
                    lab.update(observed_at=orig["observed_at"], replays=m["_replays"], replayed_at=e["at"])
                    if m.get("_planted"):
                        lab["planted"] = m["_planted"]
                else:
                    lab["observed_at"] = e["at"]
                labels[e["board"]] = (sid_for(lab), lab)
        return labels

    # ---- P3
    def diff(self):
        self.labels = self.list_labels()
        obs = {}
        for b in self.rep["boards"]:
            token, ats = b["token"], b["ats"]
            prev = self.notes["boards"].get(token)
            entry = {"ats": ats, "name": b["name"], "status": b["status"], "error": b.get("error"),
                     "fetched": b.get("fetched"), "raw_file": (b.get("raw_files") or [None])[-1]}
            incoming = store.when(self.labels.get(b["name"], (None, {}))[1].get("observed_at"))
            held = store.when(((prev or {}).get("last_ok") or {}).get("observed_at") or (prev or {}).get("observed_at"))
            if b["status"] == "ok" and incoming and held and incoming < held:
                # Revision rule 3 (review of ee1ce0b, finding 1): the notes already hold a newer observation of
                # this board, so this one changes none of its facts.
                entry.update(status="older", reason=f"observed {incoming.isoformat()}, but the notes already hold "
                             f"{held.isoformat()} for this board")
            elif b["status"] == "ok":
                raw = (self.project / entry["raw_file"]).read_bytes()
                ids = [p["id"] for p in providers.parse(ats, token, 200, raw)[0]]
                last_ok = (prev or {}).get("last_ok") or {}
                if last_ok.get("listed_count") and len(ids) < last_ok["listed_count"] / 2:
                    entry.update(status="suspect", reason=f"{len(ids)} listed, fewer than half of the "
                                 f"{last_ok['listed_count']} listed at {last_ok.get('observed_at')}")
                else:
                    known = {r["id"]: r for r in self.notes["postings"].values() if r["board"] == token}
                    today = set(ids)
                    entry["listed"] = ids
                    entry["new"] = [i for i in ids if i not in known]
                    entry["returned"] = [i for i in ids if i in known and known[i]["status"]["value"] != "listed"]
                    nl = []
                    for i, r in sorted(known.items()):
                        if i in today or r["status"]["value"] == "gone":
                            continue
                        misses = (r["status"].get("misses", 0) if r["status"]["value"] == "not-listed" else 0) + 1
                        nl.append({"id": i, "misses": misses, "kept_before": bool(r.get("kept", {}).get("value"))})
                    entry["not_listed"] = nl
            obs[token] = entry
        self.obs = obs
        self.save("observations.json", obs)

    # ---- P4
    def filter(self):
        """P4 reads only P2's output, as Appendix A says (needs: collect). Until the runner followed the
        plan's order, this read P3's observations: a dependency the plan did not declare (found 2026-11-30)."""
        self.postings, out = {}, []
        for b in self.rep["boards"]:
            if b["status"] != "ok":
                continue
            token, ats = b["token"], b["ats"]
            raw = (self.project / b["raw_files"][-1]).read_bytes()
            for job in corpus.raw_jobs(ats, raw):
                p = corpus.parse_job(ats, token, job)
                p["key"] = f"{ats}:{token}:{p['id']}"
                rec = filtering.evaluate(p, self.view, self.cfg)
                rec["quote_problems"] = filtering.verify_quotes(rec, p)
                rec["instruction_like"] = claims.instruction_like(p)
                self.postings[p["key"]] = (p, rec)
                out.append(rec)
        self.files.write(self.dir / "filter.jsonl",
                         "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out).encode())

    # ---- P5
    def build_claims(self):
        self.claims = []
        for key, (p, rec) in self.postings.items():
            if rec["verdict"] != "Relevant" or self.obs[p["board"]]["status"] != "ok":
                continue  # an older or suspect board's postings get no claims (R2, revision rule 3)
            new = p["id"] in self.obs[p["board"]]["new"]
            self.claims += claims.build(p, rec, self.view, self.cfg, listed_today=True, new_to_notes=new)
        self.save("claims.json", self.claims)

    # ---- P6
    def lookups(self):
        self.lookup_lines, self.no_lookup = [], {}
        if self.mode == "SEEDED":
            self.save("lookups-skipped.json", {"reason": "SEEDED: no lookup can be made as 2026-11-25 (PLAN.md section 4, item 6)"})
            self.files.write(self.dir / "lookups.jsonl", b"")
            return
        nl = [(o["ats"], t, x) for t, o in self.obs.items() if o["status"] == "ok" for x in o.get("not_listed", [])]
        nl.sort(key=lambda a: (not a[2]["kept_before"], a[1], a[2]["id"]))
        nl = [(ats, t, x["id"], "not-listed") for ats, t, x in nl if lookup.url_for(ats, t, x["id"])]
        kept = sorted({(c["posting"].split(":")[0], c["posting"].split(":")[1], c["posting"].split(":")[2], "kept")
                       for c in self.claims})
        kept = [k for k in kept if lookup.url_for(k[0], k[1], k[2])]
        reserve = self.budget["reserved_not_listed_lookups"]
        order = nl[:reserve] + kept + nl[reserve:]
        cap = self.budget["max_lookups"]
        for n, (ats, token, pid, why) in enumerate(order[:cap], 1):
            left = self.left()
            if left < 2:
                for rest in order[n - 1:]:
                    self.no_lookup[f"{rest[0]}:{rest[1]}:{rest[2]}"] = "the watcher's time budget ran out (R7)"
                break
            url = lookup.url_for(ats, token, pid)
            line = {"n": n, "posting": f"{ats}:{token}:{pid}", "reason": why, "url": url, "asked_at": utc()}
            try:
                status, body = self.lookup_transport.get(url, timeout=min(10, left - 1))
                f = self.files.write(self.dir / "lookups" / f"{n:03d}.json", body)
                line.update(status=status, sha256=hashlib.sha256(body).hexdigest(), body_file=self.rel(f))
            except (TimeoutError, ConnectionError) as e:
                line.update(status=None, error=f"{type(e).__name__}: {e}")
            self.lookup_lines.append(line)
            self.files.append(self.dir / "lookups.jsonl", (json.dumps(line) + "\n").encode())
        for ats, token, pid, why in order[cap:]:
            self.no_lookup[f"{ats}:{token}:{pid}"] = f"the lookup budget ({cap}) was used up (R7)"
        if not self.lookup_lines:
            self.files.append(self.dir / "lookups.jsonl", b"")

    # ---- P7
    def verify(self):
        by_posting = {l["posting"]: l for l in self.lookup_lines}
        self.results = []
        for c in self.claims:
            ats, token, pid = c["posting"].split(":")
            raw = (self.project / self.obs[token]["raw_file"]).read_bytes()
            lk = by_posting.get(c["posting"])
            ctx = {"mode": self.mode, "ats": ats, "token": token, "id": pid, "raw": raw,
                   "job": sourcetext.find(ats, raw, pid), "notes_read": self.notes, "notes_version": self.n,
                   "board_prev_observed_at": ((self.notes["boards"].get(token) or {}).get("last_ok") or {}).get("observed_at"),
                   "lookup": lk, "lookup_body": (self.project / lk["body_file"]).read_bytes() if lk and lk.get("body_file") else None,
                   "no_lookup_reason": self.no_lookup.get(c["posting"])}
            self.results.append(checks.verify(c, ctx))
        self.save("verified.json", self.results)

    # ---- the premortem's barrier (T1/T3): hold after reading and computing, before writing
    def wait_at_barrier(self):
        if not self.barrier:
            return
        d = pathlib.Path(self.barrier)
        # One name per process: two copies of a watcher (premortem T3) must not share a barrier file
        # (fixed 2026-12-06 after an independent grading run found the T3 test failing intermittently).
        mark = d / f"ready-{self.wid}-{os.getpid()}-{time.monotonic_ns()}"
        self.files.write(mark, str(self.n).encode())
        start = time.monotonic()
        while len(list(d.glob("ready-*"))) < self.barrier_count:
            if time.monotonic() - start > BARRIER_TIMEOUT:
                raise Stop("defer", f"the barrier timed out after {BARRIER_TIMEOUT} s")
            time.sleep(0.005)
        self.log(step="barrier", event="passed", read_version=self.n)

    # ---- P8 / P8b
    def changes(self):
        sources, boards, postings = {}, {}, {}
        for token, (sid, lab) in self.labels.items():
            sources[sid] = lab
        lk_labels = {}
        for l in self.lookup_lines:
            if l.get("body_file"):
                lab = {"kind": "lookup", "url": l["url"], "raw_file": l["body_file"], "sha256": l["sha256"],
                       "observed_at": l["asked_at"], "watcher": self.wid, "run": self.run_id, "mode": self.mode,
                       "http_status": l["status"]}
                sid = sid_for(lab)
                sources[sid] = lab
                lk_labels[l["posting"]] = (sid, l)
        for token, o in self.obs.items():
            if o["status"] == "older":
                continue
            prev = self.notes["boards"].get(token) or {}
            sid = self.labels.get(o["name"], (None, None))[0]
            observed = self.labels.get(o["name"], (None, {}))[1].get("observed_at")
            rec = {"ats": o["ats"], "token": token, "watcher": self.wid, "status": o["status"], "error": o.get("error"),
                   "observed_at": observed, "source": sid,
                   "listed_count": len(o["listed"]) if o.get("listed") is not None else None,
                   "last_ok": prev.get("last_ok")}
            if o["status"] == "suspect":
                rec["reason"] = o["reason"]
            if o.get("listed") is not None:
                rec["last_ok"] = {"listed_count": len(o["listed"]), "observed_at": observed, "source": sid}
            boards[token] = rec
            if o.get("listed") is None:
                continue  # R2: a failed, empty or suspect board changes none of its postings
            for pid in o["listed"]:
                key = f"{o['ats']}:{token}:{pid}"
                p, frec = self.postings[key]
                old = next((r for k, r in self.notes["postings"].items() if k == key), None)
                job = sourcetext.find(o["ats"], (self.project / o["raw_file"]).read_bytes(), pid)
                r = {"ats": o["ats"], "board": token, "id": pid, "watcher": self.wid,
                     "title": {"value": p["title"], "source": sid},
                     "location": {"value": p["location"], "source": sid},
                     "status": {"value": "listed", "source": sid, "misses": 0},
                     "first_seen": (old or {}).get("first_seen") or {"observed_at": observed, "source": sid},
                     "last_listed": {"observed_at": observed, "source": sid},
                     "source_dates": {"value": sourcetext.fields(o["ats"], job)["dates"], "source": sid},
                     "kept": {"value": frec["verdict"] == "Relevant", "source": sid,
                              "derived": "filter v1.1 verdict computed by code from this response (a derived fact)"}}
                if frec["instruction_like"]:
                    r["flags"] = {"value": ["instruction-like text (stored as data, never acted on)"], "source": sid,
                                  "quotes": frec["instruction_like"][:3]}
                if key in lk_labels:
                    lsid, l = lk_labels[key]
                    r["lookup"] = {"value": {"http_status": l["status"]}, "source": lsid}
                    if l["status"] == 404:
                        r["status"] = {"value": "gone", "source": lsid, "misses": 0,
                                       "reason": "listed in today's list, but its own endpoint answered 404"}
                postings[key] = r
            for x in o["not_listed"]:
                key = f"{o['ats']}:{token}:{x['id']}"
                r = json.loads(json.dumps(self.notes["postings"][key]))
                gone = x["misses"] >= 2
                r["status"] = {"value": "gone" if gone else "not-listed", "source": sid, "misses": x["misses"],
                               "reason": "missing from two successful list fetches in a row" if gone
                               else "missing from today's successful list fetch (one miss)"}
                if key in lk_labels:
                    lsid, l = lk_labels[key]
                    r["lookup"] = {"value": {"http_status": l["status"]}, "source": lsid}
                    if l["status"] == 404:
                        r["status"] = {"value": "gone", "source": lsid, "misses": x["misses"],
                                       "reason": "its own endpoint answered 404"}
                r["watcher"] = self.wid
                postings[key] = r
        return {"sources": sources, "boards": boards, "postings": postings}

    def write(self):
        """P8. A stale write is handed to P8b, logged as its own step (review of ee1ce0b, finding 9)."""
        self.ch = self.changes()
        if not (self.ch["postings"] or self.ch["boards"]):
            out = {"result": "nothing-newer", "version": None,
                   "reason": "every observation in this run is older than what the notes hold (revision rule 3)"}
            self.save("write-1.json", out)
            self.save("write.json", out)
            return out
        try:
            k = self.store.propose(self.n, self.sha, self.ch, self.wid, self.owned, self.run_id, self.mode)
            out = {"result": "accepted", "version": k, "attempts": 1}
            self.save("write-1.json", out)
        except store.StaleWrite as e:
            self.save("write-1.json", {"result": "rejected-stale", "base": self.n, "reason": str(e)})
            self.first = str(e)
            out = self.step("P8b rewrite-notes", self.rewrite)
        except (store.BadProposal, store.OwnershipRefused) as e:
            raise Stop("halt", f"the store refused the proposal: {e}")
        self.save("write.json", out)
        return out

    def rewrite(self):
        """P8b: re-read the newest version, record what changed since the base, and propose again on it only
        if none of those changes touches a fact this watcher proposes to change; otherwise withdraw (R3)."""
        newest, _, newest_sha = self.store.newest()
        changed = self.store.changed_between(self.n, newest)
        overlap = sorted(changed & store.fact_keys(self.ch))
        compare = {"base": self.n, "newest": newest, "changed_since_base": sorted(changed), "overlap": overlap}
        if overlap:
            self.store._attempt({"result": "withdrawn", "base": self.n, "newest": newest, "writer": self.wid,
                                 "run": self.run_id, "overlap": overlap})
            out = {"result": "withdrawn", "version": None, "attempts": 1, "compare": compare, "first": self.first}
        else:
            try:
                k = self.store.propose(newest, newest_sha, self.ch, self.wid, self.owned, self.run_id, self.mode)
                out = {"result": "accepted-after-reread", "version": k, "attempts": 2, "compare": compare, "first": self.first}
            except store.StaleWrite as e:
                out = {"result": "rejected-twice", "version": None, "attempts": 2, "compare": compare,
                       "first": self.first, "second": str(e)}
            except (store.BadProposal, store.OwnershipRefused) as e:
                raise Stop("halt", f"the store refused the second proposal: {e}")
        self.save("write-2.json", out)
        return out

    # ---- the whole watcher
    def run(self):
        ended = {"watcher": self.wid, "run": self.run_id, "mode": self.mode}
        self.save("run-info.json", {"mode": self.mode, "replay": self.replay, "memory": self.memory,
                                    "wrong_version": self.wrong_version, "barrier": str(self.barrier) if self.barrier else None,
                                    "boards": self.w["boards"], "budget": self.budget})
        steps = {"collect": ("P2 collect", self.collect, "E3"), "read-notes": ("P1 read-notes", self.read_notes, "E2"),
                 "diff": ("P3 diff", self.diff, "E4"), "filter": ("P4 filter", self.filter, "E5"),
                 "claims": ("P5 claims", self.build_claims, "E6"), "lookup": ("P6 lookup", self.lookups, "E7"),
                 "verify": ("P7 verify", self.verify, "E8"), "write-notes": ("P8 write-notes", self.write, None)}
        # The order is the plan's own topological order for this watcher (Appendix A), not a fixed list here.
        order = [n.split(".", 1)[1] for n in plan.check_order(self.plan, self.mode)["order"] if n.startswith(f"{self.wid}.")]
        try:
            out = None
            for sid in order:
                if sid == "rewrite-notes":
                    continue  # runs inside P8 only after a stale write, and is logged as its own step there
                if sid not in steps:
                    raise Stop("halt", f"the plan names a step this watcher cannot run: {sid}")
                name, fn, edge = steps[sid]
                if sid == "write-notes":
                    self.wait_at_barrier()
                out = self.step(name, fn, edge=edge)
            if out["result"] == "nothing-newer":
                ended.update(state="nothing-newer", version=None, result=out["result"])
            elif out["result"] in ("accepted", "accepted-after-reread"):
                problems = edges.E9(self.project / "runs" / self.run_id, self.wid, self.project)
                self.log(step="P8 write-notes", event="edge", edge="E9", problems=problems)
                if problems:
                    raise Stop("halt", f"E9 failed: {problems[:3]}")
                ended.update(state="written", version=out["version"], result=out["result"])
            else:
                ended.update(state=out["result"], version=None, result=out["result"])  # withdrawn (R3), rejected-twice (R4)
        except Stop as s:
            ended.update(state="stopped", kind=s.kind, reason=s.reason)
        except policy.PolicyViolation as e:
            ended.update(state="stopped", kind="halt", reason=f"policy: {e}")
        ended.update(loop_exit=getattr(self, "rep", {}).get("exit"), seconds=round(time.monotonic() - self.t0, 2),
                     ended_at=utc())
        self.save("ended.json", ended)
        return ended


def main(argv=None):
    ap = argparse.ArgumentParser(prog="js4 watcher")
    ap.add_argument("--run", required=True)
    ap.add_argument("--watcher", required=True)
    ap.add_argument("--mode", choices=["LIVE", "SEEDED"], required=True)
    ap.add_argument("--replay")
    ap.add_argument("--barrier")
    ap.add_argument("--barrier-count", type=int, default=2)
    ap.add_argument("--memory", default="runs/memory")
    ap.add_argument("--wrong-version", choices=["WV1"], help="premortem T2 only: run with the deliberately wrong store")
    a = ap.parse_args(argv)
    ended = Watcher(HERE, a.run, a.watcher, a.mode, a.replay, a.barrier, a.barrier_count, a.memory, a.wrong_version).run()
    print(json.dumps(ended))
    return 0 if ended["state"] == "written" else 2


if __name__ == "__main__":
    sys.exit(main())
