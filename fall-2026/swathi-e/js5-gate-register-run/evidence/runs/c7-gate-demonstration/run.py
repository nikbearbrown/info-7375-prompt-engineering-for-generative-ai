"""C7b gate demonstration, run once. Run from the JS5 folder; writes evidence/runs/c7-gate-demonstration/
and saves this exact script there as run.py. Network blocked; gate, filter, tests and fixtures unchanged."""
import copy
import datetime
import json
import pathlib
import sys

JS5 = pathlib.Path.cwd()
sys.path[:0] = [str(JS5), str(JS5 / "tests")]

from _support import block_network  # noqa: E402
from agent import gate  # noqa: E402

block_network()  # no network, the same block the tests use

OUT = JS5 / "evidence/runs/c7-gate-demonstration"
OUT.mkdir(parents=True, exist_ok=False)  # refuses to run if the folder exists
(OUT / "run.py").write_bytes(pathlib.Path(__file__).read_bytes())

SIM_LABEL = "historical evaluation, simulated clock: not a real approval"
REAL_LABEL = "real clock"
RECORD_PATH = "evidence/run-records/nov28-run-record.json"
SIM_APPROVE_AT = datetime.datetime(2026, 11, 29, 12, 0, 0, tzinfo=datetime.timezone.utc)
CHANGED_TITLE_SUFFIX = " (changed for F1)"

record = json.loads((JS5 / RECORD_PATH).read_text(encoding="utf-8"))
key = gate.posting_key("stripe", "8128744")
run_at = gate._iso(gate.real_clock().now())
log = gate.AuditLog(OUT / "audit.jsonl")


def write_json(name, obj):
    (OUT / name).write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def sim(dt):
    return gate.simulated_clock(dt, mode=gate.HISTORICAL_EVALUATION)


# 1. The November 28 proposal.
proposal = gate.build_proposal(record, [key])
fp = gate.fingerprint(proposal)
write_json("proposal.json", {"label": SIM_LABEL, "source": RECORD_PATH, "fingerprint": fp, "proposal": proposal})

# 2. Part A: positive control (simulated clock, saved phrase evidence from the run record).
clock_a = sim(SIM_APPROVE_AT)
approval = gate.approve(proposal, record, clock_a, gate.OWNER, fp)
log.append(dict(approval, label=SIM_LABEL, part="A"))
use_a = gate.check_use(approval, proposal, sim(SIM_APPROVE_AT + datetime.timedelta(hours=1)))
part_a = {"label": SIM_LABEL, "clock": {"source": clock_a.source, "approve_at": gate._iso(SIM_APPROVE_AT),
                                        "check_use_at": gate._iso(SIM_APPROVE_AT + datetime.timedelta(hours=1))},
          "phrase_evidence": "saved in the run record (authorization_phrases), none passed in",
          "approval_event": approval, "check_use_plus_1h": use_a}

# 3. Part B: F1, one posting changes (title only).
changed = copy.deepcopy(proposal)
changed["postings"][0]["title"] += CHANGED_TITLE_SUFFIX
fp_changed = gate.fingerprint(changed)
write_json("proposal-changed.json", {"label": SIM_LABEL, "change": f"title of stripe 8128744 + {CHANGED_TITLE_SUFFIX!r}",
                                     "fingerprint": fp_changed, "proposal": changed})
clock_b = sim(SIM_APPROVE_AT + datetime.timedelta(hours=1))
use_b = gate.check_use(approval, changed, clock_b)
decide_b = gate.decide(changed, record, clock_b)
part_b = {"label": SIM_LABEL, "clock": {"source": clock_b.source, "at": gate._iso(clock_b.now())},
          "changed_field": "title", "fingerprint_changed": fp_changed,
          "check_use_part_a_approval": use_b,
          "decide": {"outcome": decide_b["outcome"], "reasons": decide_b["reasons"]}}

# 4. Part C: real clock (unchanged proposal; F2 = the Part A simulated approval used under the real clock).
real = gate.real_clock()
decide_c = gate.decide(proposal, record, real)
use_c = gate.check_use(approval, proposal, real)
part_c = {"label": REAL_LABEL, "clock": {"source": real.source, "at": gate._iso(real.now())},
          "decide_unchanged": {"outcome": decide_c["outcome"], "reasons": decide_c["reasons"]},
          "check_use_part_a_approval": use_c}

# 5. Predictions (APPROVAL.md section 5.1 and fooling tests) vs actual.
rows = [
    ("Positive control: unchanged proposal under the simulated clock is approved", "approval; use valid at +1 hour",
     f"event {approval['event']} ({approval['outcome']}); use at +1 hour valid={use_a['valid']} ({use_a['outcome']})",
     approval["event"] == "approval" and use_a["valid"]),
    ("F1: changing 8128744 and reusing the old approval: the fingerprint changes and the gate refuses",
     "new fingerprint; REFUSE",
     f"fingerprint changed={fp_changed != fp}; check_use {use_b['outcome']}; decide {decide_b['outcome']}",
     fp_changed != fp and not use_b["valid"] and use_b["outcome"] == gate.REFUSE),
    ("Real clock: the unchanged November 28 proposal is deferred (data older than 48 hours)", "DEFER",
     f"decide {decide_c['outcome']}", decide_c["outcome"] == gate.DEFER),
    ("F2: a simulated-clock approval used under the real clock is refused", "REFUSE",
     f"check_use valid={use_c['valid']} ({use_c['outcome']})", not use_c["valid"] and use_c["outcome"] == gate.REFUSE),
]
comparison = [{"prediction": p, "predicted": pr, "actual": a, "held": "held" if h else "NOT HELD"} for p, pr, a, h in rows]

report = {"labels": {"parts_A_B": SIM_LABEL, "part_C": REAL_LABEL}, "run_at": run_at, "network": "blocked",
          "source": RECORD_PATH, "fingerprints": {"proposal": fp, "proposal_changed": fp_changed},
          "part_a_positive_control": part_a, "part_b_f1_changed_posting": part_b, "part_c_real_clock": part_c,
          "audit_log": "evidence/runs/c7-gate-demonstration/audit.jsonl",
          "audit_note": "check_use and decide return results, not events; only gate.approve produced an event here. "
                        "Each audit line is the gate's event plus 'label' and 'part' fields.",
          "comparison": comparison}
write_json("report.json", report)


def reasons(rs):
    return [f"  - `{r}`" for r in rs] or ["  - (none)"]


md = ["# C7b gate demonstration", "",
      f"- **Labels:** Parts A and B: **{SIM_LABEL}**. Part C: **{REAL_LABEL}**.",
      f"- **Run at:** {run_at} (real time of the run); network blocked; run once.",
      f"- **Source:** `{RECORD_PATH}` (November 28 run record), posting stripe 8128744.",
      f"- **Fingerprints:** proposal `{fp}`; changed proposal `{fp_changed}`.",
      "- **Code:** unchanged `agent/gate.py` as committed. Script: `run.py` in this folder.", "",
      f"## Part A: positive control ({SIM_LABEL})", "",
      f"- Owner approval at {gate._iso(SIM_APPROVE_AT)} (simulated) with the correct fingerprint, using the phrase evidence saved in the run record.",
      f"- Event: **{approval['event']}** ({approval['outcome']}), expiry {approval['expiry']}, clock_source `{approval['clock_source']}`.",
      f"- Check use at +1 hour (simulated): valid **{use_a['valid']}**, outcome **{use_a['outcome']}**.", "",
      f"## Part B: F1, one posting changes ({SIM_LABEL})", "",
      f"- Only the title of 8128744 changed (suffix `{CHANGED_TITLE_SUFFIX.strip()}`); fingerprint `{fp}` → `{fp_changed}`.",
      f"- Check use of the Part A approval against the changed proposal: valid **{use_b['valid']}**, outcome **{use_b['outcome']}**. Reasons:"]
md += reasons(use_b["reasons"])
md += [f"- Decide on the changed proposal (simulated clock {gate._iso(clock_b.now())}): outcome **{decide_b['outcome']}**. Reasons:"]
md += reasons(decide_b["reasons"])
md += ["", f"## Part C: {REAL_LABEL}", "",
       f"- Decide on the unchanged proposal at {gate._iso(real.now())}: outcome **{decide_c['outcome']}**. Reasons:"]
md += reasons(decide_c["reasons"])
md += [f"- Check use of the Part A simulated approval under the real clock (F2): valid **{use_c['valid']}**, outcome **{use_c['outcome']}**. Reasons:"]
md += reasons(use_c["reasons"])
md += ["", "## APPROVAL.md predictions vs actual result", "",
       "| Prediction | Predicted | Actual | Result |", "|---|---|---|---|"]
md += [f"| {c['prediction']} | {c['predicted']} | {c['actual']} | **{c['held']}** |" for c in comparison]
md += ["", "## Audit log", "",
       f"`audit.jsonl` holds {len(log.events())} line(s). `check_use` and `decide` return results, not events, so only the Part A "
       "approval produced an event; the other results are recorded in `report.json`. Each audit line is the gate's event "
       "plus `label` and `part` fields.", ""]
(OUT / "report.md").write_text("\n".join(md), encoding="utf-8")
print("written:", sorted(p.name for p in OUT.iterdir()))
