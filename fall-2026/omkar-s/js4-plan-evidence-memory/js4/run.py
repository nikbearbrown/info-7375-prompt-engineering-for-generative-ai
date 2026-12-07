"""The coordinator: S1 once, the two watchers as two OS processes, then S9b and S10 once.

    python3 -m js4.run --mode seeded --seed seed/2026-11-17T06-16-31Z --label day1-seeded
    python3 -m js4.run --mode live --label day2-live
    python3 -m js4.run ... --no-claude          # skip S7 and the narrative (claims "not generated")

Exit: 0 completion · 2 halt · 3 incomplete/deferred (report still written) · 5 a proposal needs Omkar's review.
"""
import argparse
import copy
import datetime as dt
import json
import os
import re
import subprocess
import sys

from . import checks, claude, memory, plan, store
from .budget import Budget, BudgetExhausted

BASE = store.BASE
WATCHERS = ("G", "AL")


def utcnow():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _read(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _jsonl(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


class Run:
    def __init__(self, mode, label, seed=None, use_claude=True, base=BASE, state_dir=None):
        self.mode, self.seed, self.use_claude, self.base = mode, seed, use_claude, base
        self.id = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ") + (f"-{label}" if label else "")
        self.out = os.path.join("runs", self.id)
        self.state_dir = state_dir or os.path.join(base, "state")
        self.mem = memory.Memory(self.state_dir)
        self.budget = Budget.load(os.path.join(base, "config", "budgets.json"), "coordinator")
        self.halts = []

    def p(self, rel):
        return os.path.join(self.out, rel)

    def _expire_h(self):
        return _read(os.path.join(self.base, "config", "budgets.json")).get("live_fact_expires_hours", 72)

    # ---------- S1 ----------
    def s1_preflight(self):
        if os.path.exists(os.path.join(self.base, self.out)):
            raise SystemExit(f"run {self.id} exists; refusing to reuse it")
        pc = plan.check(base=self.base)
        probe_status, probe = ("skipped", None)
        if self.use_claude:
            try:
                probe_status, probe = claude.probe(self.budget, self.p("claude/00-probe.json"))
            except BudgetExhausted as e:
                probe_status, probe = "failed", {"error": str(e)}
        pre = {"run": self.id, "mode": self.mode, "seed": self.seed, "utc": utcnow(), "plan_version": pc["plan_version"],
               "plan_ok": pc["plan_ok"], "order": pc["order"], "problems": pc["problems"], "budget_ok": pc["budget_ok"],
               "budget": pc["budget"], "claude_probe": probe_status,
               "claude_probe_reply": (probe or {}).get("text"), "approval": _approval(self.base)}
        store.write_json(self.p("preflight.json"), pre, self.base)
        expanded = len(plan.expand(_read(os.path.join(self.base, "plan", "plan.json"))))
        ok = pc["plan_ok"] and pc["budget_ok"] and pc["order"] and len(set(pc["order"])) == len(pc["order"]) == expanded
        self.pre = pre
        if not ok:
            self.halts.append({"step": "S1->S2", "why": "plan not runnable", "evidence": pc["problems"],
                               "resume": "fix plan/plan.json or config/budgets.json by hand, then run again"})
        return ok

    # ---------- watchers ----------
    def watchers(self):
        claude_ok = self.use_claude and self.pre["claude_probe"] == "ok"
        procs = {}
        for w in WATCHERS:
            args = [sys.executable, "-m", "js4.watcher", "--run", self.id, "--watcher", w, "--mode", self.mode]
            if self.seed:
                args += ["--seed", self.seed]
            if not claude_ok:
                args.append("--no-claude")
            procs[w] = subprocess.Popen(args, cwd=self.base, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        self.wres = {}
        for w, pr in procs.items():
            so, se = pr.communicate()
            store.write_text(self.p(f"{w}/stdout.txt"), so + ("\n--- stderr ---\n" + se if se else ""), self.base)
            rp = os.path.join(self.base, self.p(f"{w}/result.json"))
            self.wres[w] = _read(rp) if os.path.exists(rp) else {"exit": "crashed", "returncode": pr.returncode,
                                                                    "stderr": se[-2000:]}
            if self.wres[w]["exit"] in ("halt", "crashed"):
                self.halts.append(dict(self.wres[w].get("halt") or {"step": f"watcher {w}", "why": "crashed",
                                                                     "evidence": se[-500:], "resume": "fix and rerun"},
                                       watcher=w))

    # ---------- S9 -> S9b edge, S9b ----------
    def s9b(self):
        rows = [r for r in _jsonl(os.path.join(self.state_dir, "writes.jsonl")) if r.get("run") == self.id]
        acc = [r for r in _jsonl(os.path.join(self.state_dir, "writes.jsonl")) if r["result"] == "accepted"]
        vs = [r["new_version"] for r in acc]
        consecutive = vs == list(range(1, len(vs) + 1)) and all(r["new_version"] == r["base_version"] + 1 for r in acc)
        rejected_ok = all(os.path.exists(os.path.join(self.state_dir, "proposals", r["proposal"] + ".json"))
                          for r in rows if r["result"] == "rejected_stale")
        self.edge_s9 = {"edge": "S9->S9b", "ok": consecutive and rejected_ok,
                        "detail": f"{len(rows)} write attempt(s) this run; all accepted versions ever: {vs}; "
                                  f"unique and consecutive: {consecutive}; every rejected write has a proposal file: {rejected_ok}"}
        if not self.edge_s9["ok"]:
            self.halts.append({"step": "S9->S9b", "why": "accepted versions are not unique and consecutive",
                               "evidence": vs, "resume": "inspect state/writes.jsonl; a version was written twice"})
        self.reconciled = []
        for prop in self.mem.pending():
            if prop.get("run") != self.id or prop["status"] != "pending":
                continue
            r = self.mem.reconcile(prop["id"], coordinator="coordinator-S9b")
            self.reconciled.append(dict(r, proposal=prop["id"], writer=prop["writer"]))

    # ---------- S10 ----------
    def counts(self):
        c = {}
        allb = [b for w in WATCHERS for b in self.wres.get(w, {}).get("boards", [])]
        c["boards"] = len(allb)
        for h in ("ok", "suspect", "incomplete"):
            c[f"boards_{h}"] = sum(1 for b in allb if b.get("health") == h)
        c["postings_collected"] = sum(b.get("count") or 0 for b in allb)
        diffs = [d for w in WATCHERS for d in self.wres.get(w, {}).get("diff", {}).values()]
        for k in ("new", "first_observed", "relisted", "still_listed", "not_listed"):
            c[k] = sum(d.get(k, 0) for d in diffs)
        c["kept"] = sum(len(self.wres.get(w, {}).get("kept", [])) for w in WATCHERS)
        live = [r for w in WATCHERS for r in self.wres.get(w, {}).get("liveness", {}).values()]
        c["lookups"] = sum(1 for r in live if r.get("method") == "lookup" and r.get("status") != "not_checked")
        c["lookups_not_checked"] = sum(1 for r in live if r.get("status") == "not_checked")
        c["gone_confirmed"] = sum(1 for r in live if r.get("status") == "gone")
        c["live_confirmed"] = sum(1 for r in live if r.get("status") == "live")
        ch = [x for w in WATCHERS for x in _jsonl(os.path.join(self.base, self.p(f"{w}/checks.jsonl")))
              if not x.get("canary")]
        c["claims_checked"] = len(ch)
        for res in ("verified", "contradicted", "not_checkable"):
            c[f"claims_{res}"] = sum(1 for x in ch if x["result"] == res)
        rows = [r for r in _jsonl(os.path.join(self.state_dir, "writes.jsonl")) if r.get("run") == self.id]
        c["writes_accepted"] = sum(1 for r in rows if r["result"] == "accepted")
        c["writes_rejected_stale"] = sum(1 for r in rows if r["result"] == "rejected_stale")
        c["memory_version_after"] = self.mem.read()[0]
        return c

    def narrative(self, counts):
        if not (self.use_claude and self.pre["claude_probe"] == "ok"):
            return None, {"result": "not_checkable", "why": "narrative not generated (Claude unavailable)"}, None
        try:
            r = claude.call(claude.narrative_prompt(counts), self.budget, self.p("claude/01-narrative.json"), "narrative")
        except BudgetExhausted as e:
            return None, {"result": "not_checkable", "why": f"budget: {e}"}, None
        try:
            nar = claude.parse_json(r["text"]) if r["ok"] else None
        except ValueError:
            nar = None
        if not nar:
            return None, {"result": "not_checkable", "why": "narrative malformed or failed"}, None
        c6 = checks.check_report_numbers(nar, counts)
        planted = plant(nar, counts)
        pc6 = checks.check_report_numbers(planted["narrative"], counts) if planted else None
        planted2 = plant(nar, counts, also_declared=True)
        pc6b = checks.check_report_numbers(planted2["narrative"], counts) if planted2 else None
        if planted:
            store.write_json(self.p("c6-planted.json"), {"label": "PLANTED (constructed by js4.run.plant): one prose "
                             "number changed so it differs from the trace; C6 must say contradicted",
                             "planted": planted, "c6_on_planted": pc6, "c6_on_real": c6,
                             "planted_declared_too": planted2, "c6_on_planted_declared_too": pc6b}, self.base)
            if pc6["result"] != "contradicted" or (pc6b and pc6b["result"] != "contradicted"):
                self.halts.append({"step": "S10", "why": "C6 did not catch the planted number", "evidence": pc6,
                                   "resume": "fix js4/checks.check_report_numbers"})
        return nar, c6, pc6

    def report(self):
        counts = self.counts()
        nar, c6, pc6 = self.narrative(counts)
        bases = [self.wres[w].get("base_version") for w in WATCHERS if self.wres[w].get("base_version") is not None]
        snap_before = self.mem.read_version(min(bases)) if bases else self.mem.read()[1]
        after_v, after = self.mem.read()
        L = []
        seeded = self.mode == "seeded"
        L.append(f"# REPORT — run `{self.id}`\n")
        L.append(f"**Mode: {'SEEDED (saved board responses of ' + self.seed + '; observation clock 2026-11-17, ingested ' + self.pre['utc'] + ')' if seeded else 'LIVE (' + self.pre['utc'] + ')'}** · "
                 f"plan {self.pre['plan_version']} · approval: {self.pre['approval']} · Claude probe: {self.pre['claude_probe']} · "
                 f"memory v{snap_before.get('version', 0)} → v{after_v}\n")
        L.append("Generated by `python3 -m js4.run`. Every number below is recomputed from the run's files "
                 "(`runs/<run>/<watcher>/`, `state/writes.jsonl`). Nothing here applies, emails, messages or logs in.\n")
        status = ("HALTED" if self.halts else "NEEDS REVIEW" if any(r["result"] == "needs_review" for r in self.reconciled)
                  else "INCOMPLETE" if any(self.wres[w].get("incomplete") for w in WATCHERS) else "COMPLETE")
        self.status = status
        L.append(f"## Status: {status}\n")
        for h in self.halts:
            L.append(f"- **Halt at {h['step']}**{' (' + h['watcher'] + ')' if h.get('watcher') else ''}: {h['why']}. "
                     f"Evidence: `{str(h.get('evidence'))[:300]}`. To resume: {h.get('resume')}.")
        for w in WATCHERS:
            for i in self.wres[w].get("incomplete", []):
                L.append(f"- Incomplete ({w}): {i}")
        L.append("\n## Counts (from the trace)\n\n| count | value |\n|---|---:|")
        L += [f"| {k} | {v} |" for k, v in counts.items()]
        L.append("\n## Boards\n\n| board | watcher | status | health | count | still listed | last complete look | why |\n|---|---|---|---|---:|---:|---|---|")
        for w in WATCHERS:
            for b in self.wres[w].get("boards", []):
                prev = b.get("prev_complete") or {}
                L.append(f"| {b['source']} | {w} | {b['status']} | {b.get('health')} | {b.get('count')} | {b.get('still_listed')} | "
                         f"{(str(prev.get('count')) + ' @ ' + str(prev.get('observed_utc'))) if prev else '—'} | {b.get('health_why')} |")
        L.append("\n## Memory writes this run (state/writes.jsonl)\n\n| utc | writer | read v | current v | result | new v / proposal |\n|---|---|---:|---:|---|---|")
        for r in _jsonl(os.path.join(self.state_dir, "writes.jsonl")):
            if r.get("run") == self.id or r.get("writer", "").startswith("coordinator"):
                if r.get("run") != self.id:
                    continue
                L.append(f"| {r['utc']} | {r['writer']} | {r['base_version']} | {r['current_version']} | {r['result']} | "
                         f"{r.get('new_version') or r.get('proposal')} |")
        L.append(f"\nEdge S9→S9b: {'ok' if self.edge_s9['ok'] else 'FAILED'} — {self.edge_s9['detail']}")
        for r in self.reconciled:
            L.append(f"\nS9b reconcile: proposal `{r['proposal']}` ({r['writer']}): **{r['result']}**"
                     + (f" as v{r['version']}" if r.get("version") else "") + (f"; overlap {r.get('overlap')[:5]}" if r.get("overlap") else ""))
        L.append("\n## Kept postings and their claims\n")
        L.append("`verified` = the claim agrees with the employer's own bytes, by a check from a different route than "
                 "the one that made the claim (EVIDENCE.md). It does not mean true in the world.\n")
        for w in WATCHERS:
            ch = _jsonl(os.path.join(self.base, self.p(f"{w}/checks.jsonl")))
            summ = {}
            sp = os.path.join(self.base, self.p(f"{w}/summaries.json"))
            if os.path.exists(sp):
                summ = _read(sp)
            for key in self.wres[w].get("kept", []):
                rec = after["records"].get(key) or {}
                f = rec.get("facts") or {}
                st = f.get("status") or {}
                so = memory.source_of(after, st) or {}
                L.append(f"### {_md(f.get('title', {}).get('value', key))} — `{key}`\n")
                shown, _ = memory.shown_status(after, st, self.pre["utc"], self._expire_h())
                L.append(f"- status in memory v{after_v}: **{shown}** — from `{st.get('src')}` "
                         f"({so.get('obs_kind')}, HTTP {so.get('http_status')}, observed {so.get('observed_utc')}"
                         f"{', SEEDED' if so.get('seeded') else ''})")
                s = (summ.get(key) or {})
                if s.get("summary") is None:
                    L.append(f"- Claude summary: {s.get('why') or 'not summarized'}")
                elif s.get("injection_seen"):
                    L.append("- Claude flagged text in this posting that looks like instructions (treated as data).")
                L.append("\n| claim | check | result | basis / why |\n|---|---|---|---|")
                for c in ch:
                    if c.get("key") == key:
                        L.append(f"| {_md(c['claim'])} | {c['check']} | **{c['result']}** | {_md(c['basis'])}{' — ' + _md(c['why']) if c['why'] else ''} |")
                L.append("")
            can = [c for c in ch if c.get("canary")]
            if can:
                L.append(f"Canary ({w}, planted claims): " + "; ".join(f"{c['key']} → **{c['result']}**" for c in can) + "\n")
        L.append("## Fresh is not true\n")
        L.append("Postings the memory listed as live/listed when this run started, that the per-posting lookup now says are gone:\n")
        n = 0
        for w in WATCHERS:
            for key, r in self.wres[w].get("liveness", {}).items():
                if r.get("status") != "gone":
                    continue
                old = (snap_before.get("records") or {}).get(key)
                if not old or old["facts"]["status"]["value"] not in ("listed", "live"):
                    continue
                n += 1
                os_ = memory.source_of(snap_before, old["facts"]["status"]) or {}
                L.append(f"- `{key}` ({_md(old['facts']['title']['value'])}): memory v{snap_before.get('version')} "
                         f"(written {snap_before.get('written_utc')}, i.e. a fresh file) said **{old['facts']['status']['value']}**, "
                         f"but that fact was observed {os_.get('observed_utc')}{' (SEEDED)' if os_.get('seeded') else ''}. "
                         f"Lookup {r.get('observed_utc')}: HTTP {r.get('http_status')} → **gone**.")
        if not n:
            L.append("- none this run" + (" (seeded day: no lookups)" if seeded else ""))
        L.append("\n## Narrative (written by Claude from the counts; published only if C6 passes)\n")
        if nar and c6["result"] == "verified":
            L += [f"> {_md(s)}" for s in nar["sentences"]]
            L.append(f"\nC6: **verified** — {c6['basis']}.")
        elif nar:
            L.append(f"**Refused to publish the narrative.** C6: {c6['result']} — {_md(c6['why'])}")
        else:
            L.append(f"Not generated: {c6['why']}")
        if pc6:
            L.append(f"\nC6 on a PLANTED copy (one number changed; `c6-planted.json`): **{pc6['result']}** — {_md(pc6['why'])}")
        store.write_text(self.p("REPORT.md"), "\n".join(L) + "\n", self.base)
        store.write_json(self.p("counts.json"), counts, self.base)
        return status

    def go(self):
        if not self.s1_preflight():
            store.write_text(self.p("REPORT.md"), f"# REPORT — {self.id}\n\n## Status: HALTED at S1\n\n"
                             + json.dumps(self.halts, indent=1) + "\n", self.base)
            return "HALTED"
        self.watchers()
        self.s9b()
        return self.report()


def plant(nar, counts, also_declared=False):
    """The '42 in the trace, 99 in the claim' case: change ONE prose number so it differs from the trace.
    also_declared=True changes the matching numbers_used value too, so C6 can catch it ONLY by comparing the
    claim with the trace (not because the number is undeclared)."""
    nar = copy.deepcopy(nar)
    for i, s in enumerate(nar.get("sentences") or []):
        for m in checks.NUM.finditer(s):
            v = int(m.group(1).replace(",", ""))
            if 1990 <= v <= 2100 or v == 0:
                continue
            new = v + 57
            nar["sentences"][i] = s[:m.start()] + str(new) + s[m.end():]
            if also_declared:
                for n in nar.get("numbers_used") or []:
                    if int(n["value"]) == v:
                        n["value"] = new
                        break
            return {"narrative": nar, "changed": {"sentence": i, "from": v, "to": new, "declared_too": also_declared}}
    return None


def _md(s):
    return str(s).replace("|", "\\|").replace("\n", " ").replace("<", "&lt;").replace(">", "&gt;")


def _approval(base):
    try:
        with open(os.path.join(base, "PLAN.md"), encoding="utf-8") as f:
            t = f.read()
    except OSError:
        return "unknown"
    m = re.search(r"\| Plan approved to run by \| (.+?) \|", t)
    v = (m.group(1).strip() if m else "")
    return "pending (Omkar has not signed PLAN.md §11)" if (not v or v.startswith("*[")) else v


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mode", choices=["live", "seeded"], required=True)
    ap.add_argument("--seed")
    ap.add_argument("--label")
    ap.add_argument("--no-claude", action="store_true")
    a = ap.parse_args(argv)
    if a.mode == "seeded" and not a.seed:
        ap.error("--mode seeded needs --seed")
    r = Run(a.mode, a.label, a.seed, use_claude=not a.no_claude)
    status = r.go()
    print(f"run {r.id}: {status}  ->  {os.path.join(r.out, 'REPORT.md')}")
    return {"COMPLETE": 0, "HALTED": 2, "INCOMPLETE": 3, "NEEDS REVIEW": 5}[status]


if __name__ == "__main__":
    sys.exit(main())
