"""One run of the JS4 plan (PLAN.md v1.1, steps S0-S9, edge checks between them).

    python3 -m agent.run --replay seed/run-20261123-185425Z   # Day 1, SEEDED (no network)
    python3 -m agent.run                                       # Day 2, live (3 board GETs + <=20 liveness GETs)
    python3 -m agent.run --replay out/<run> --as-of-version 1  # deliberate stale write (see MEMORY.md)

Writes out/<run_id>/{report.json, trace.jsonl, raw/, postings.jsonl, diff.json,
liveness.jsonl, claims.json, verify.json, summary.md, run.json}, two writes to
notes/notes.json (workers A and B), and one write to state/seen.json (or a
rejection in state/rejections.jsonl).
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from agent import claims as CL
from agent import diff as D
from agent import edges as E
from agent import liveness as L
from agent import notes as N
from agent import verify as V
from agent.loop import Loop, Response, live_fetch, replay_fetch_from
from agent.memory import Store, StaleWrite, fact
from agent.policy import Policy, PolicyViolation, guarded_write
from agent.postings import load_run

EXIT = {"finished": 0, "incomplete": 1, "budget-exhausted": 2, "error": 3, "edge-failed": 4,
        "stale-write": 5, "memory-inconsistent": 6}


class EdgeFailed(Exception):
    def __init__(self, edge, problems):
        self.edge, self.problems = edge, problems
        super().__init__(f"{edge}: {problems}")


def stamp_to_iso(name: str) -> str:
    m = re.search(r"(\d{8})-(\d{6})Z", name)
    d, t = m.group(1), m.group(2)
    return f"{d[:4]}-{d[4:6]}-{d[6:]}T{t[:2]}:{t[2:4]}:{t[4:]}Z"


def jl(rows) -> str:
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)


def safe_fetch(url, timeout):
    try:
        return live_fetch(url, timeout)
    except OSError as e:          # URLError, DNS, connection reset: a transport failure, not a 404
        raise TimeoutError(f"{url}: {e}")


class Run:
    def __init__(self, root: Path, replay: str | None, as_of: int | None, liveness_fetch=None,
                 board_fetch=None):
        self.root = root
        self.policy = Policy(root)
        self.replay, self.as_of = replay, as_of
        self.liveness_fetch = liveness_fetch or safe_fetch
        self.board_fetch = board_fetch
        self.log = []          # step / edge log -> run.json

    def edge(self, name, problems):
        self.log.append({"edge": name, "ok": not problems, "problems": problems})
        if problems:
            raise EdgeFailed(name, problems)

    def step(self, name, **info):
        self.log.append({"step": name, "at": datetime.now(timezone.utc).strftime("%H:%M:%S"), **info})

    def w(self, rel, text):
        guarded_write(self.policy, self.out / rel, text)

    def go(self) -> dict:
        root, pol = self.root, self.policy
        plan = json.loads((root / "plan.json").read_text())
        unc = E.uncovered(plan)
        if unc:
            raise SystemExit(f"refusing to start: {unc}")

        # S0 load
        boards = json.loads(pol.check_read("boards.json").read_text())["boards"]
        budget = json.loads(pol.check_read("budget.json").read_text())
        persona = json.loads(pol.check_read("examples/persona.example.json").read_text())
        skills = persona["skills"]
        self.step("S0 load", boards=len(boards))
        seeded = self.replay is not None and self.replay.startswith("seed/")
        if self.replay:
            src = pol.check_read(self.replay)
            # Unique per run (a fixed id let a second replay overwrite the first; caught by the notes edge check).
            now_st = datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%SZ')
            run_id = f"{'seeded' if seeded else 'rerun'}-{now_st}-of-{src.name}"
            captured_at = stamp_to_iso(src.name)
            fetch = replay_fetch_from(src)
        else:
            st = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%SZ")
            run_id, captured_at = f"run-{st}", stamp_to_iso(st)
            fetch = self.board_fetch or live_fetch
        self.run_id, self.out = run_id, Path("out") / run_id
        if (root / self.out).exists():
            raise SystemExit(f"refusing to start: {self.out} already exists (one folder per run)")
        self.edge("S0->S1,S2,S5,S6 config", E.check_config(boards, budget, persona, pol))

        # S1 recall
        seen = Store(root / "state", "seen", guard=pol.check_write)
        cur_v, cur = seen.read()
        probs = E.check_memory(seen, cur_v, cur)
        if probs:
            self.log.append({"edge": "S1 memory", "ok": False, "problems": probs})
            return {"exit": "memory-inconsistent", "reason": "; ".join(probs)}
        if self.as_of is not None:
            base_v = self.as_of
            mem = json.loads((seen.hist / f"seen-v{base_v:04d}.json").read_text())["data"] if base_v else {}
        else:
            base_v, mem = cur_v, cur
        mem_p = mem.get("postings", {})
        prev = (mem.get("runs") or [None])[-1]
        self.step("S1 recall", base_version=base_v, stored_version=cur_v, remembered=len(mem_p),
                  as_of=self.as_of)
        self.edge("S1->S4,S5,S7,S8,S9 memory", E.check_memory(seen, cur_v, cur))

        # S2 collect (JS3 loop, seen=None: no second "new" count, no out/seen.json)
        loop = Loop(boards, {k: budget[k] for k in budget if not k.startswith("_")}, pol, fetch,
                    sleep=(lambda s: None) if self.replay else time.sleep, seen=None)
        report = loop.run()
        report = {"run_id": run_id, "mode": "replay" if self.replay else "live", "seeded": seeded,
                  "captured_at": captured_at, **report}
        self.w("report.json", json.dumps(report, indent=2) + "\n")
        self.w("trace.jsonl", jl(loop.trace))
        for n, rec in enumerate(loop.raw, 1):
            self.w(f"raw/{n:02d}-{rec['board']}-a{rec['attempt']}.json", json.dumps(rec, indent=2) + "\n")
        self.step("S2 collect", exit=report["exit"], used=report["budget"]["used"])
        if report["exit"] == "error":
            return {"exit": "error", "reason": report["reason"]}
        self.edge("S2->S3,S4,S7,S8 raw/report/trace",
                  E.check_collect(boards, report, loop.trace, root / self.out))

        # S3 parse
        postings = [p for p in load_run(root / self.out) if p["board"] in D.ok_boards(report)]
        self.w("postings.jsonl", jl(postings))
        self.step("S3 parse", postings=len(postings))
        self.edge("S3->S4,S6,S7,S9 postings", E.check_postings(postings, report))

        # S4 diff
        diff = D.compute(mem_p, postings, report)
        self.w("diff.json", json.dumps(diff, indent=2) + "\n")
        self.step("S4 diff", **{k: len(diff[k]) for k in ("new", "relisted", "still_listed", "not_listed", "unobserved")})
        self.edge("S4->S5,S7,S9 diff", E.check_diff(diff, mem_p, postings, report))

        # S5 liveness
        lmeta = {}
        if self.replay:
            # Any replay skips live liveness. (Before this fix only seeded replays did, so the
            # stale-write demo rerun at 04:43 UTC made 20 unplanned live GETs; see FRICTIONAL.md.)
            rows, lmeta = [], {"skipped": "seeded" if seeded else "replay"}
            self.w("liveness.jsonl", jl([lmeta]))
        else:
            targets = self.liveness_targets(mem_p, diff, budget)
            rows, rest = L.check(targets, self.liveness_fetch, pol, budget["max_liveness_requests"],
                                 budget["liveness_pause_seconds"], max_seconds=budget["max_liveness_seconds"])
            lmeta = {"targets": len(targets), "checked": len(rows), "not_checked": [t["uid"] for t in rest]}
            self.w("liveness.jsonl", jl(rows))
        self.step("S5 liveness", **{k: (len(v) if isinstance(v, list) else v) for k, v in lmeta.items()})
        self.edge("S5->S7,S8,S9 liveness", E.check_liveness(rows, lmeta, budget, pol, mem_p, bool(self.replay)))

        # S6 workers -> one notes file
        notes = Store(root / "notes", "notes", guard=pol.check_write)
        src_p = f"{self.out}/postings.jsonl"
        ra = N.worker_write(notes, "A", postings, skills, run_id, src_p)
        rb = N.worker_write(notes, "B", postings, skills, run_id, src_p)
        nv, ndata = notes.read()
        self.step("S6 workers", A=ra, B=rb, notes_version=nv)
        self.edge("S6->S7,S9 notes", E.check_notes(notes, ndata, run_id))

        # S7 claims
        claims = CL.build(run_id, postings, diff, rows, ndata["notes"], report, seeded)
        self.w("claims.json", json.dumps(claims, indent=2, ensure_ascii=False) + "\n")
        self.step("S7 claims", claims=len(claims))
        self.edge("S7->S8 claims", E.check_claims(claims, root))

        # S8 verify
        prev_raw = prev["raw_dir"] if prev else None
        prev_ok = prev["ok_boards"] if prev else []
        meta = {"run_id": run_id, "prev_raw_dir": prev_raw, "prev_ok": prev_ok, "ok_boards": diff["ok_boards"]}
        earlier = [(str(root / x["raw_dir"]), x["ok_boards"]) for x in (mem.get("runs") or [])[:-1]]  # JS5 v1.4
        vrows, rc = V.verify(root / self.out, claims, rows, prev_raw and str(root / prev_raw), prev_ok,
                             diff["ok_boards"], root, earlier=earlier)
        status = "verified" if all(r["result"] == "pass" for r in vrows) else "WITHHELD"
        self.w("verify.json", json.dumps({"status": status, "recount": rc, "rows": vrows}, indent=2,
                                         ensure_ascii=False) + "\n")
        self.w("summary.md", self.summary(report, diff, rows, lmeta, claims, vrows, status, ndata["notes"]))
        self.step("S8 verify", status=status, fails=sum(r["result"] == "fail" for r in vrows))
        self.edge("S8->S9 verdict", E.check_verdict(vrows, claims, status))

        # S9 commit memory (compare-and-swap against base_v)
        nxt = self.next_memory(mem, postings, diff, rows, ndata, nv, claims, vrows, report, captured_at, seeded)
        try:
            v = seen.write(nxt, expected_version=base_v, writer=f"run {run_id}", note=run_id)
            self.step("S9 commit", version=v)
            ex = report["exit"]
        except StaleWrite as e:
            self.step("S9 commit", rejected=str(e))
            ex = "stale-write"
            meta["stale_write"] = {"expected": e.expected, "actual": e.actual}
        meta.update({"exit": ex, "log": self.log, "summary": status, "seeded": seeded,
                     "captured_at": captured_at, "base_version": base_v})
        self.w("run.json", json.dumps(meta, indent=2) + "\n")
        return meta

    def liveness_targets(self, mem_p, diff, budget):
        def t(uid, why):
            r = mem_p[uid]
            return {"uid": uid, "ats": r["ats"], "board": r["board"], "id": r["id"], "why_checked": why}
        shortlist = sorted(u for u, r in mem_p.items() if (r.get("a_keep") or {}).get("value") is True
                           and (r.get("listed") or {}).get("value") is True)
        out = [t(u, "remembered on worker A's shortlist") for u in shortlist]
        rest = [u for u in diff["not_listed"] if u not in shortlist]
        random.Random(2026).shuffle(rest)
        room = max(0, budget["max_liveness_requests"] - len(out))
        out += [t(u, "remembered as listed, missing from today's list (random sample, seed 2026)") for u in rest[:room]]
        return out

    def next_memory(self, mem, postings, diff, lrows, ndata, nv, claims, vrows, report, captured_at, seeded):
        P = {u: json.loads(json.dumps(r)) for u, r in mem.get("postings", {}).items()}
        rawf = {}
        for f in sorted((self.root / self.out / "raw").glob("*.json")):
            rec = json.loads(f.read_text())
            if rec.get("status") == 200:
                rawf[rec["board"]] = str(self.out / "raw" / f.name)

        def F(value, source, at=captured_at, **extra):
            d = fact(value, source, at)
            if seeded:
                d["seeded"] = True
            d.update(extra)
            return d

        for p in postings:
            u, src = p["uid"], rawf[p["board"]]
            r = P.setdefault(u, {"board": p["board"], "ats": p["ats"], "id": p["id"]})
            r["title"] = F(p["title"], src)
            r["location"] = F(p["location"], src)
            r["listed"] = F(True, src)
            r.setdefault("first_listed", F(captured_at, src))
            for w, key in (("A", "a_keep"), ("B", "b_keep")):
                n = ndata["notes"][u][w]
                r[key] = F(n["keep"], f"notes/notes.json v{nv} ({n['scheme']})")
        for u in diff["not_listed"]:
            P[u]["listed"] = F(False, f"absent from {rawf[P[u]['board']]}")
        for lr in lrows:
            P[lr["uid"]]["live"] = fact(lr["result"], f"GET {lr['url']} -> {lr['http'] or lr['why']}", lr["at"])
        by_id = {c["id"]: c for c in claims}
        for vr in vrows:
            c = by_id[vr["id"]]
            if "uid" not in c or c["kind"] not in ("sponsorship", "pay", "location", "live"):
                continue
            r = P[c["uid"]]
            if c["kind"] in ("sponsorship", "pay"):
                r[c["kind"]] = F(c["value"], rawf[r["board"]], quote=c.get("quote"))
            if c["kind"] not in r:          # e.g. live: no liveness row, so no fact to mark
                continue
            r[c["kind"]]["verified"] = vr["result"] == "pass"
            if vr["result"] == "fail":
                r[c["kind"]]["failed_check"] = vr["why"]
        runs = list(mem.get("runs") or [])
        runs.append({"run_id": self.run_id, "seeded": seeded, "captured_at": captured_at,
                     "raw_dir": str(self.out), "ok_boards": diff["ok_boards"],
                     "statuses": {b["board"]: b["status"] for b in report["boards"]}})
        return {"runs": runs, "postings": P}

    def summary(self, report, diff, lrows, lmeta, claims, vrows, status, notes):
        fails = [r for r in vrows if r["result"] == "fail"]
        L_ = [f"# Run summary — {self.run_id}", ""]
        if report.get("seeded"):
            L_ += ["**SEEDED RUN:** replay of responses saved on " + report["captured_at"] + "; no network.", ""]
        if status == "verified":
            L_ += [f"**Status: VERIFIED.** All {len(vrows)} claims passed their checks (`verify.json`).", ""]
        else:
            L_ += [f"**Status: WITHHELD.** {len(fails)} of {len(vrows)} claims failed their checks, so this summary "
                   "is not published as fact. Failing claims:", ""]
            L_ += [f"- `{r['id']}`: claim `{r['value']}`, re-derived `{r['rederived']}` ({r['why']})" for r in fails]
            L_ += [""]
        L_ += [f"Run exit: `{report['exit']}` ({report['reason']}).", "",
               "| Count | Value |", "| :--- | ---: |"]
        L_ += [f"| {c['name']} | {c['value']} |" for c in claims if c["kind"] == "count"]
        L_ += ["", "## Worker A shortlist", "",
               "| Posting | Title (quoted posting text) | Location | Live | New | Sponsorship | Pay |",
               "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |"]
        byk = {}
        for c in claims:
            if "uid" in c:
                byk.setdefault(c["uid"], {})[c["kind"]] = c
        for u, k in byk.items():
            pay = k["pay"]["value"]
            if pay and pay.get("tiers"):
                pay_s = "; ".join(f"${t['min']:,}–${t['max']:,} ({N.render_quote(t['label'])})" for t in pay["tiers"])
            else:
                pay_s = f"${pay['min']:,}–${pay['max']:,}" if pay else "not stated"
            title = N.render_quote(notes[u]["A"]["quoted_title"])
            L_ += [f"| `{u}` | {title} | {N.render_quote(k['location']['value'] or '')} | {k['live']['value']} | "
                   f"{'yes' if k['new']['value'] else 'no'} | {k['sponsorship']['value']} | {pay_s} |"]
        L_ += ["", "Listed means it appeared in today's board list. Live means its own API page returned 200 today. "
               "Pay lists every $ range in the posting text with its label (v1.3).", ""]
        return "\n".join(L_) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m agent.run")
    ap.add_argument("--replay", help="saved run folder (seed/... = Day 1 seeded)")
    ap.add_argument("--as-of-version", type=int, help="start from this older memory version (stale-write demo)")
    a = ap.parse_args(argv)
    if (Path.cwd() / "PAUSE").exists():           # JS5: the owner's pause (REGISTER.md > Owners)
        print("refusing to start: PAUSE file present (remove it to resume; only owners.json can_pause may)")
        return 7
    r = Run(Path.cwd().resolve(), a.replay, a.as_of_version)
    try:
        meta = r.go()
    except EdgeFailed as e:
        meta = {"exit": "edge-failed", "edge": e.edge, "problems": e.problems, "log": r.log}
        if hasattr(r, "out"):
            guarded_write(r.policy, r.out / "run.json", json.dumps(meta, indent=2) + "\n")
    except PolicyViolation as e:
        meta = {"exit": "error", "reason": str(e)}
    for item in meta.get("log", []):
        if "step" in item:
            print("  " + item["step"] + "  " + json.dumps({k: v for k, v in item.items() if k not in ("step", "at")}))
        elif not item["ok"]:
            print(f"  EDGE FAILED {item['edge']}: {item['problems']}")
    print(f"{getattr(r, 'run_id', '?')}: exit {meta['exit']}" + (f" | summary {meta['summary']}" if "summary" in meta else "")
          + (f" | {meta.get('reason')}" if meta.get("reason") else ""))
    return EXIT.get(meta["exit"], 3)


if __name__ == "__main__":
    sys.exit(main())
