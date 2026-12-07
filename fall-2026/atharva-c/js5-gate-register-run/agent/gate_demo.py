"""SEEDED demo: what happens to an approval when one posting changes (APPROVAL.md section 3).

    python3 -m agent.gate_demo        # no network; writes out/gate-demo/

Everything here is labeled SIMULATED: the clock is set to Nov 30 just after the
Day 2 run, the approval is a simulated one (accepted only because this demo
passes accept_simulated), and the recheck rows are synthesized from the proposal
(all live, text unchanged). The only things under test are the fingerprint and
the gate's recomputation from raw files.

  1. Build a proposal from the real Nov 30 run; approve batch 1 (simulated).  -> APPROVED
  2. Copy the run, edit ONE posting's pay text in the copied raw file
     (planted, labeled), and present the same approval.                      -> REFUSED, names the posting
  3. Present batch 1's approval for batch 2.                                  -> REFUSED (wrong fingerprint)
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from agent import gate as G
from agent import propose as PR
from agent.policy import Policy, guarded_write

SRC = Path("out/run-20261130-044309Z")
DEMO = Path("out/gate-demo")
CREATED, APPROVED_AT, NOW = "2026-11-30T05:00:00Z", "2026-11-30T05:10:00Z", "2026-11-30T06:00:00Z"
TARGET, OLD, NEW = "affirm:8016866003", "$165,000 - $225,000", "$125,000 - $150,000"


def sim_recheck(prop, n):
    return [{"uid": u, "http": 200, "result": "live", "at": "2026-11-30T05:05:00Z", "simulated": True,
             "text_sha256_now": i["text_sha256"], "title_now": i["title"], "location_now": i["location"]}
            for i in prop["items"] for u in [i["uid"]] if u in prop["batches"][n - 1]["uids"]]


def sim_approval(prop, n):
    b = prop["batches"][n - 1]
    return {"fingerprint": b["fingerprint"], "batch": n, "scope": {"run_id": prop["scope"]["run_id"],
            "boards": prop["scope"]["boards"]}, "approver": "atharva", "decision": "approve",
            "reviewed": list(b["uids"]), "at": APPROVED_AT, "simulated": True, "note": "SIMULATED (gate_demo)"}


def ctx(run, persona, prop, n):
    return {"now": NOW, "owners": json.loads(Path("owners.json").read_text()), "revoked": set(), "paused": False,
            "verify_status": "verified", "persona": persona, "accept_simulated": True,
            "rebuild": lambda uids: PR.rebuild_items(run, uids), "recheck": sim_recheck(prop, n)}


def main() -> int:
    pol = Policy(Path.cwd())
    persona = json.loads(Path("examples/persona.example.json").read_text())
    prop = PR.build(SRC, persona, persona["skills"], Path("boards.json"), created_at=CREATED)
    guarded_write(pol, DEMO / "proposal.json", json.dumps(prop, indent=2, ensure_ascii=False) + "\n")
    b1 = prop["batches"][0]
    if TARGET not in b1["uids"]:
        raise SystemExit(f"{TARGET} is not in batch 1; pick another target")
    a1 = sim_approval(prop, 1)

    r1 = G.decide(prop, 1, a1, ctx(SRC, persona, prop, 1))

    edited = DEMO / "run-edited"
    if edited.exists():
        shutil.rmtree(edited)
    pol.check_write(edited)
    shutil.copytree(SRC, edited, ignore=shutil.ignore_patterns("planted-*", "v1.3-*", "claude", "*.jsonl.bak"))
    raw = next((edited / "raw").glob("*-affirm-a1.json"))
    rec = json.loads(raw.read_text())
    body = rec["body"] if not isinstance(rec["body"], str) else json.loads(rec["body"])
    hits = 0
    for j in body["jobs"]:
        if str(j["id"]) == TARGET.split(":")[1]:
            hits += j["content"].count(OLD)
            j["content"] = j["content"].replace(OLD, NEW)
    if hits == 0:
        raise SystemExit(f"{OLD!r} not found in {TARGET}")
    rec["body"] = body
    rec["_planted"] = f"SEEDED DEMO: {TARGET} pay text {OLD!r} -> {NEW!r} ({hits} occurrence(s))"
    guarded_write(pol, raw, json.dumps(rec, indent=2) + "\n")
    r2 = G.decide(prop, 1, a1, ctx(edited, persona, prop, 1))

    r3 = G.decide(prop, 2, a1, ctx(SRC, persona, prop, 2)) if len(prop["batches"]) > 1 else None

    out = {"label": "SEEDED DEMO: simulated clock, simulated approval, simulated recheck; one planted edit",
           "batch1_fingerprint": b1["fingerprint"], "planted": rec["_planted"],
           "1_unchanged": r1, "2_one_posting_changed": r2, "3_batch1_yes_on_batch2": r3}
    guarded_write(pol, DEMO / "result.json", json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    L = ["# Gate demo — one posting changes (SEEDED)", "",
         "Simulated clock (" + NOW + "), simulated approval, simulated recheck. One planted edit. "
         "Source: the real Nov 30 run. Produced by `python3 -m agent.gate_demo`.", "",
         f"Batch 1 fingerprint: `{b1['fingerprint']}` ({len(b1['uids'])} items).", ""]
    for title, r in (("1. Unchanged run, batch 1 approval", r1),
                     (f"2. Same approval after one planted edit: {rec['_planted']}", r2),
                     ("3. Batch 1's approval presented for batch 2", r3)):
        if r is None:
            continue
        L += [f"## {title}", "", f"**{r['decision']}** — recomputed fingerprint `{r['fingerprint_recomputed'][:16]}…`"
              + (f"; changed items: {r['changed_items']}" if r["changed_items"] else ""), ""]
        L += [f"- {x['code']} {x['decision']}: {x['detail']}" for x in r["reasons"]] or ["- (no reasons: every predicate held)"]
        L += [""]
    guarded_write(pol, DEMO / "demo.md", "\n".join(L))
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
