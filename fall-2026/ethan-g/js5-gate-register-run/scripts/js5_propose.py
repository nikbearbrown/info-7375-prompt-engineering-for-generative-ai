"""JS5: collect a snapshot (optional), build the proposal, and measure it (APPROVAL.md sections 1, 5 and 6).

    /usr/bin/python3 -B scripts/js5_propose.py --run 2026-12-10 --collect     # network: ≤30 list requests, then ≤60 lookups
    /usr/bin/python3 -B scripts/js5_propose.py --run 2026-12-06 --dry-run     # no network: every lookup answers "live" (a copy only)

Writes out/<run>/proposal.json, lookups_proposal.jsonl, skip_rate.json, evaluation.json, and out/seeded/fool/result.json.
Refuses to overwrite any of them.
"""
import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from jsagent import pause  # noqa: E402
from jsagent import collect, gate, js4edges, js5run, net, policy, providers, snapshot  # noqa: E402
from jsagent import filter as flt  # noqa: E402


def write_new(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "x") as f:
        f.write(text)


def scope_of(snap):
    m = snapshot.manifest(snap)
    return {"snapshot": f"snapshot/{snap.name}", "manifest_sha256": hashlib.sha256((snap / "manifest.json").read_bytes()).hexdigest(),
            "filter_version": flt.FILTER_VERSION, "gate_rules": gate.GATE_RULES, "collected_at": m["started"],
            "boards": {r["board"]: r["outcome"] for r in m["boards"]}}


class Lookups:
    """Liveness at check time: 200 live, 404 gone, anything else cannot tell. Each answer is recorded once per key."""

    def __init__(self, dry, budgets, js4, log):
        self.dry, self.log, self.seen = dry, log, {}
        self.counter, self.retries = collect.Counter(js4["s6_max_requests"]), {"left": js4["s6_max_retries_total"]}
        self.timeout = budgets["request_timeout_s"]
        self.fetcher = None if dry else net.LiveFetcher(policy.load_allowlist(), budgets["max_redirect_hops"],
                                                        on_hop=lambda *x: None, before_wait=lambda s: None)

    def __call__(self, key, timeout=None):
        if key in self.seen:
            return self.seen[key]
        prov, board, pid = key.split(":", 2)
        url = collect.liveness_url(prov, board, pid)
        rec = {"key": key, "url": url, "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        if self.dry:
            rec.update(status=None, outcome="live", note="DRY RUN: no request made")
        elif not self.counter.can(1):
            rec.update(status=None, outcome="cannot tell", note="request budget reached")
        else:
            res = collect.get_with_retries(self.fetcher, url, self.timeout if timeout is None else timeout, time.sleep, self.counter, max_retries=self.retries["left"])
            self.retries["left"] -= max(0, len(res.attempts) - 1)
            r = res.response
            rec.update(status=r.status if r else None, attempts=res.attempts,
                       body_sha256=hashlib.sha256(r.body).hexdigest() if r is not None and r.body is not None else None,
                       outcome="live" if r and r.status == 200 else "gone" if r and r.status == 404 else "cannot tell")
        self.seen[key] = rec["outcome"]
        with open(self.log, "a") as f:
            f.write(json.dumps(rec, sort_keys=True) + "\n")
        return rec["outcome"]


def main():
    pause.refuse_if_paused(ROOT)
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--collect", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out", help="output folder name under out/ (default: the run date)")
    a = ap.parse_args()
    budgets = json.loads((ROOT / "config" / "budgets.json").read_text())
    js4 = json.loads((ROOT / "config" / "js4_budgets.json").read_text())
    snap, out = ROOT / "snapshot" / a.run, ROOT / "out" / (a.out or a.run)
    if a.collect:
        if a.dry_run:
            sys.exit("refused: --collect needs the network; it can't be combined with --dry-run")
        boards = json.loads((ROOT / "config" / "boards.json").read_text())["boards"]
        fetcher = net.LiveFetcher(policy.load_allowlist(), budgets["max_redirect_hops"], on_hop=lambda *x: None, before_wait=lambda s: None)
        deadline = collect.Deadline(time.monotonic, budgets["max_seconds"], js4["worst_case_action_s"], js4["offline_reserve_s"])
        m = collect.collect(boards, snap, fetcher, budgets["request_timeout_s"], time.sleep, js4["s2_max_requests"], deadline,
                            what="JS5 snapshot for the proposal (APPROVAL.md section 1)")
        print(json.dumps({"collected": m["status"], "requests": m["requests"], "boards": {b["board"]: b["outcome"] for b in m["boards"]}}))
    ok, detail = js4edges.integrity(snap)
    if not ok:
        sys.exit(f"refused: snapshot integrity failed: {detail['failures']}")
    out.mkdir(parents=True, exist_ok=True)
    for f in ("proposal.json", "skip_rate.json", "evaluation.json", "lookups_proposal.jsonl"):
        if (out / f).exists():
            sys.exit(f"refused: {out / f} exists")
    lookup = Lookups(a.dry_run, budgets, js4, out / "lookups_proposal.jsonl")
    items = js5run.make_items(snap, lookup)
    prop = gate.build_proposal(items, scope_of(snap), created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    if a.dry_run:
        prop["DRY_RUN"] = "every lookup answered live without a request; this proposal must never be approved"
    write_new(out / "proposal.json", json.dumps(prop, indent=1, sort_keys=True) + "\n")
    skip = js5run.pool_skip_rate(snap, prop)
    write_new(out / "skip_rate.json", json.dumps(skip, indent=1) + "\n")
    entries = json.loads((ROOT / "eval" / "should_skip.json").read_text())["entries"]
    older = [d for d in (ROOT / "snapshot" / "2026-12-06", ROOT / "snapshot" / "2026-11-25") if d != snap]
    ev = js5run.evaluate_set(entries, [snap] + older, lookup)
    write_new(out / "evaluation.json", json.dumps(ev, indent=1) + "\n")
    seeded = js5run.run_seeded(json.loads((ROOT / "eval" / "seeded_fool.json").read_text())["postings"])
    sp = ROOT / "out" / "seeded" / ("fool" if not a.out else f"fool_{a.out}") / "result.json"
    if not sp.exists():
        write_new(sp, json.dumps({"SEEDED": True, "results": seeded}, indent=1) + "\n")
    print(json.dumps({"fingerprint": gate.fingerprint(prop), "shortlist": len(prop["shortlist"]), "review": len(prop["review"]),
                      "next_review": len(prop["next_review"]), "escalated": len(prop["escalated"]), "skipped": len(prop["skipped"]),
                      "deferred": len(prop["deferred"]), "pool": skip["pool"], "skip_rate": round(skip["skip_rate"], 3),
                      "eval_not_skipped": ev["not_skipped"], "seeded_fooled": [s["id"] for s in seeded if s["fooled"]],
                      "lookups_used": lookup.counter.used}, indent=1))


if __name__ == "__main__":
    main()
