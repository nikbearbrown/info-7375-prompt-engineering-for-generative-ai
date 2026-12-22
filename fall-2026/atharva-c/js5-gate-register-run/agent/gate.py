"""The approval gate (APPROVAL.md section 2, predicate P1-P10; section 4, four decisions).

    python3 -m agent.gate out/<run> --batch 1                 # decide with the latest recheck on file
    python3 -m agent.gate out/<run> --batch 1 --recheck       # fresh GET of each item first (<= 8 requests)
    python3 -m agent.gate out/<run> --batch 1 --accept-simulated   # demos/tests only; printed on the decision

decide() never trusts the proposal's copy of the items: it rebuilds them from the
run's raw files (ctx["rebuild"]) and recomputes the fingerprint itself.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from agent import fingerprint as FP
from agent import propose as PR
from agent import screen as S
from agent.policy import Policy, guarded_write

MAX_ITEMS = 8
RANK = {"APPROVED": 0, "DEFERRED": 1, "ESCALATED": 2, "REFUSED": 3}


def decide(prop: dict, batch_no: int, approval: dict | None, ctx: dict) -> dict:
    reasons = []

    def why(code, decision, detail):
        reasons.append({"code": code, "decision": decision, "detail": detail})

    b = prop["batches"][batch_no - 1]
    uids = list(b["uids"])
    created, expires, now = prop["created_at"], prop["expires_at"], ctx["now"]

    # P7 pause / revocation, P8 the run's own verification
    if ctx.get("paused"):
        why("P7", "REFUSED", "PAUSE file present: the agent is paused by its owner")
    if b["fingerprint"] in ctx.get("revoked", set()):
        why("P7", "REFUSED", f"fingerprint {b['fingerprint'][:12]} was revoked")
    if ctx.get("verify_status") != "verified":
        why("P8", "REFUSED", f"run verification status is {ctx.get('verify_status')!r}, not 'verified'")
    # P5 attention budget
    if len(uids) > MAX_ITEMS:
        why("P5", "REFUSED", f"batch has {len(uids)} items; one review covers at most {MAX_ITEMS}")

    # P2 recompute from raw
    rebuilt = ctx["rebuild"](uids)
    missing = [u for u in uids if u not in rebuilt]
    if missing:
        why("P2", "REFUSED", f"not found in the run's raw files: {missing}")
    items_now = [rebuilt[u][0] for u in uids if u in rebuilt]
    fp_now, hashes_now = FP.batch(prop["scope"], expires, items_now)
    changed = FP.changed(b["item_hashes"], hashes_now) if not missing else sorted(missing)
    if fp_now != b["fingerprint"]:
        detail = (f"items changed since the proposal was built: {changed}" if changed else
                  "the proposal's stored fingerprint does not match its own items (proposal file edited)")
        why("P2", "REFUSED", f"recomputed {fp_now[:12]} != proposal {b['fingerprint'][:12]}; {detail}")

    # P2 (v1.2, after reviewer finding 1): the items a person reads are the proposal's stored copy;
    # it must equal the rebuild from raw, field by field, or a doctored copy could ride on a true fingerprint.
    stored = {i["uid"]: i for i in prop["items"]}
    for u in uids:
        if u in rebuilt and stored.get(u) != rebuilt[u][0]:
            fields = sorted(k for k in set(rebuilt[u][0]) | set(stored.get(u) or {})
                            if (stored.get(u) or {}).get(k) != rebuilt[u][0].get(k))
            why("P2", "REFUSED", f"{u}: the proposal's stored item differs from the raw files ({', '.join(fields)})")

    # P10 who may hold the job, screened again on the raw text
    for u in uids:
        if u in rebuilt:
            s = S.screen(rebuilt[u][1], ctx["persona"])
            if s:
                why("P10", s["decision"], f"{u}: {s['reason']} — \"{s['quote'][:160]}\"")

    # P3 expiry
    if now >= expires:
        why("P3", "REFUSED", f"now {now} is at or past expiry {expires}")

    # P9 recheck after the proposal, inside the window
    rows = ctx.get("recheck")
    if rows is None:
        why("P9", "DEFERRED", "no recheck on file: run `agent.gate --recheck` first")
    else:
        # v1.1 (2026-12-07, after the trigger): any recheck made after the proposal counts as evidence.
        # Past expiry P3 refuses anyway; v1.0 also dropped rows made after expiry, which hid what changed.
        valid = {r["uid"]: r for r in rows if created <= r["at"]}
        for u in uids:
            r = valid.get(u)
            if r is None:
                why("P9", "DEFERRED", f"{u}: no recheck made after the proposal was built")
            elif r["result"] == "gone":
                why("P9", "REFUSED", f"{u}: gone at recheck (HTTP {r['http']}, {r['at']})")
            elif r["result"] != "live":
                why("P9", "DEFERRED", f"{u}: recheck result {r['result']} (HTTP {r['http']})")
            elif u in rebuilt:
                it = rebuilt[u][0]
                diffs = [f for f, now_f in (("text", "text_sha256_now"), ("title", "title_now"),
                                            ("location", "location_now"))
                         if r.get(now_f) != it["text_sha256" if f == "text" else f]]
                if diffs:
                    why("P9", "REFUSED", f"{u}: live but changed since the proposal ({', '.join(diffs)})")

    # The approval itself: P1 P2 P3 P4 P5 P6
    simulated = False
    if approval is None:
        why("-", "DEFERRED", "no approval yet")
    else:
        if approval.get("approver") not in ctx["owners"]["approvers"]:
            why("P1", "REFUSED", f"approver {approval.get('approver')!r} is not in owners.json")
        if approval.get("simulated"):
            if ctx.get("accept_simulated"):
                simulated = True
            else:
                why("P1", "REFUSED", "simulated approval (demo/test only); not accepted outside --accept-simulated")
        if approval.get("fingerprint") != b["fingerprint"] or approval.get("fingerprint") != fp_now:
            why("P2", "REFUSED", f"approval is for {str(approval.get('fingerprint'))[:12]}; this batch is "
                                 f"{b['fingerprint'][:12]} (recomputed {fp_now[:12]})")
        at = approval.get("at", "")
        if not (created <= at < expires):
            why("P3", "REFUSED", f"approval time {at} is outside [{created}, {expires})")
        sc = approval.get("scope") or {}
        if sc.get("run_id") != prop["scope"]["run_id"] or sorted(sc.get("boards") or []) != sorted(prop["scope"]["boards"]):
            why("P4", "REFUSED", f"approval scope {sc} != proposal scope run {prop['scope']['run_id']}")
        not_rev = sorted(set(uids) - set(approval.get("reviewed") or []))
        if not_rev:
            why("P5", "REFUSED", f"approver did not mark as reviewed: {not_rev}")
        if approval.get("decision") != "approve":
            why("P6", "REFUSED", f"decision is {approval.get('decision')!r}")

    decision = max((r["decision"] for r in reasons), key=RANK.get, default="APPROVED")
    return {"decision": decision, "batch": batch_no, "fingerprint": b["fingerprint"], "fingerprint_recomputed": fp_now,
            "changed_items": changed if fp_now != b["fingerprint"] else [], "reasons": reasons,
            "simulated": simulated, "at": now, "approval": approval, "gate_version": "v1.2",
            "items_from_raw": items_now}


# ---- files -------------------------------------------------------------------

def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()] if path.exists() else []


def latest_recheck(run_dir: Path):
    """Every recheck on file for this run, latest row per uid (batches are rechecked separately)."""
    files = sorted(run_dir.glob("recheck-*.jsonl"))
    if not files:
        return None
    best = {}
    for f in files:
        for r in read_jsonl(f):
            if r["uid"] not in best or r["at"] >= best[r["uid"]]["at"]:
                best[r["uid"]] = r
    return list(best.values())


def verification(run: Path) -> tuple[str, str]:
    """(status, file). v1.1: a re-verification by a newer verifier (reverify-v1.4.json) is used when present;
    the run's own verify.json is never overwritten, so both stay on file."""
    for name in ("reverify-v1.4.json", "verify.json"):
        f = run / name
        if f.exists():
            return json.loads(f.read_text())["status"], str(f)
    return "missing", ""


def find_approval(approvals: list[dict], prop: dict, batch_no: int, fingerprint: str | None = None):
    """The approval to judge: one for this exact fingerprint if any, else the latest for this run and batch
    (so an old yes presented for a changed batch is judged, and refused, rather than silently ignored)."""
    fp = fingerprint or prop["batches"][batch_no - 1]["fingerprint"]
    exact = [a for a in approvals if a.get("fingerprint") == fp]
    if exact:
        return exact[-1]
    same = [a for a in approvals if (a.get("scope") or {}).get("run_id") == prop["scope"]["run_id"]
            and a.get("batch") == batch_no]
    return same[-1] if same else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 -m agent.gate")
    ap.add_argument("run")
    ap.add_argument("--batch", type=int, default=1)
    ap.add_argument("--proposal", help="default out/<run>/proposal.json")
    ap.add_argument("--approval-file", default="approvals/approvals.jsonl")
    ap.add_argument("--use-approval", help="judge the approval with this fingerprint (prefix ok), from any run")
    ap.add_argument("--recheck", action="store_true", help="fresh GET of each batch item before deciding")
    ap.add_argument("--accept-simulated", action="store_true")
    ap.add_argument("--now", help="override the clock (seeded demos only; printed)")
    ap.add_argument("--persona", default="examples/persona.example.json")
    a = ap.parse_args(argv)

    root, run = Path.cwd().resolve(), Path(a.run)
    pol = Policy(root)
    prop = json.loads(Path(a.proposal or run / "proposal.json").read_text())
    if a.recheck and (root / "PAUSE").exists():
        print("PAUSE file present: no recheck (no network while paused)")
    elif a.recheck:
        from agent import recheck as RC
        RC.main([str(run), "--batch", str(a.batch)] + (["--proposal", a.proposal] if a.proposal else []))
    approvals = read_jsonl(Path(a.approval_file))
    if a.use_approval:
        approval = next((x for x in reversed(approvals) if x["fingerprint"].startswith(a.use_approval)), None)
    else:
        approval = find_approval(approvals, prop, a.batch)
    persona = json.loads(Path(a.persona).read_text())
    ctx = {"now": a.now or PR.now_iso(), "owners": json.loads(Path("owners.json").read_text()),
           "revoked": {r["fingerprint"] for r in read_jsonl(Path("approvals/revocations.jsonl"))},
           "paused": (root / "PAUSE").exists(),
           "verify_status": verification(run)[0],
           "persona": persona, "accept_simulated": a.accept_simulated,
           "rebuild": lambda uids: PR.rebuild_items(run, uids), "recheck": latest_recheck(run)}
    res = decide(prop, a.batch, approval, ctx)
    res["verification_file"] = verification(run)[1]
    res["clock_overridden"] = bool(a.now)
    res["accept_simulated_flag"] = a.accept_simulated
    log = run / "gate-decisions.jsonl"
    prior = log.read_text() if log.exists() else ""
    guarded_write(pol, log, prior + json.dumps(res, ensure_ascii=False) + "\n")
    tag = " [SIMULATED APPROVAL, judged only because of --accept-simulated]" if res["simulated"] else ""
    tag += f" [CLOCK OVERRIDDEN: {a.now}]" if a.now else ""
    print(f"batch {a.batch} [{res['fingerprint'][:12]}]: {res['decision']}{tag}")
    for r in res["reasons"]:
        print(f"  {r['code']:>3} {r['decision']:<9} {r['detail']}")
    if res["decision"] == "APPROVED":
        items = res["items_from_raw"]          # v1.2: what was rebuilt from raw, never the proposal's copy
        dest = Path("approved") / f"{res['fingerprint']}.json"
        guarded_write(pol, dest, json.dumps({"decision": res, "items": items}, indent=2, ensure_ascii=False) + "\n")
        print(f"  -> {dest} (the agent does nothing further; applying is mine to do by hand)")
    return {"APPROVED": 0, "DEFERRED": 10, "ESCALATED": 11, "REFUSED": 12}[res["decision"]]


if __name__ == "__main__":
    sys.exit(main())
