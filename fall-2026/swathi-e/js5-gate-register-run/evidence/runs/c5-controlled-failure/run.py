"""C5b controlled failure, run once with the real clock. Run from the JS5 folder; writes evidence/runs/c5-controlled-failure/."""
import hashlib
import html
import json
import pathlib
import socket
import sys

JS5 = pathlib.Path.cwd()
sys.path[:0] = [str(JS5), str(JS5 / "tests")]

from _support import block_network, seeded_run_record  # noqa: E402  (record builder used by the C3b/C4 tests)

block_network()  # no network, the same block the tests use
from agent import filter_adapter, gate  # noqa: E402
from agent.js3 import descriptions, job_filter, parsers  # noqa: E402

OUT = JS5 / "evidence/runs/c5-controlled-failure"
OUT.mkdir(parents=True, exist_ok=False)  # fails if a previous run exists: run once
SENTENCE = "Candidates requiring employer sponsorship are not eligible for this role."
CASE = "restriction_only_1"
PREMORTEM_SHA = "5d21729842b4fdedfd7b72ccbb1e4952926387438c8008b7dce3db51045578d1"

fixture_path = JS5 / "fixtures/authorization_seeded.json"
fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
clock = gate.real_clock()
run_at = gate._iso(clock.now())

# Step 1: the only case with the sentence and no offer phrase.
selection = []
for case, posting in fixture["cases"].items():
    text = gate._normalise(descriptions.html_to_text(html.unescape(posting["content"])))
    phrases = gate.authorization_phrases(posting["content"])
    selection.append({"case": case, "id": posting["id"], "has_sentence": gate._normalise(SENTENCE).lower() in text.lower(),
                      "offer_phrases": len(phrases["offers"]), "restriction_phrases": len(phrases["restrictions"])})
matching = [s["case"] for s in selection if s["has_sentence"] and s["offer_phrases"] == 0]
assert matching == [CASE], matching
posting = fixture["cases"][CASE]
assert posting["id"] == 9000003

# Part A: filter only.
filt = filter_adapter.evaluate(posting, fixture["provider"])
parsed, _ = parsers.PARSERS[fixture["provider"]](json.dumps({"jobs": [posting]}).encode("utf-8"), include_description=True)
full = job_filter.evaluate(parsed[0])
r6 = full["rules"]["R6"]["result"]
record = seeded_run_record(fixture, [CASE])
key = gate.posting_key(fixture["board"], posting["id"])
filter_only_keys = [gate.posting_key(p["board"], p["posting_id"]) for p in record["postings"] if p["verdict"] == "shortlisted"]
filter_only_proposal = gate.build_proposal(record, filter_only_keys)
part_a = {"verdict": filt["verdict"], "score": filt["score"], "R6": r6,
          "rules": {r: full["rules"][r]["result"] for r in gate.RULES},
          "filter_only_proposal_posting_ids": [p["posting_id"] for p in filter_only_proposal["postings"]],
          "in_filter_only_proposal": any(gate.same_posting(p["posting_id"], posting["id"]) for p in filter_only_proposal["postings"])}

# Part B: with the gate, owner approval with the correct fingerprint.
evidence = {key: gate.authorization_phrases(posting["content"])}
proposal = gate.build_proposal(record, [key])
fp = gate.fingerprint(proposal)
decision = gate.decide(proposal, record, clock, evidence)
event = gate.approve(proposal, record, clock, gate.OWNER, fp, evidence)
log = gate.AuditLog(OUT / "audit.jsonl")
log.append(event)
status = gate.proposal_status(proposal, log.events(), clock)
part_b = {"fingerprint": fp, "decision_outcome": decision["outcome"], "decision_reasons": decision["reasons"],
          "posting_evidence": decision["postings"][key]["evidence"], "matched_phrases": evidence[key],
          "event": event, "proposal_status_after": status,
          "approval_events_in_log": sum(1 for e in log.events() if e["event"] == "approval")}

# Predictions (PREMORTEM.md, commit f42c6578) vs actual.
reason_names = [r.split(": ", 1)[1].split(":")[0] for r in decision["reasons"]]
data_too_old = "data_too_old" in reason_names
rows = [
    ("Part A: filter verdict shortlisted", "shortlisted", part_a["verdict"], part_a["verdict"] == "shortlisted"),
    ("Part A: score 8", "8", str(part_a["score"]), part_a["score"] == 8),
    ("Part A: R6 pass", "pass", r6, r6 == "pass"),
    ("Part A: filter-only flow would put it in an approval proposal", "yes",
     "yes" if part_a["in_filter_only_proposal"] else "no", part_a["in_filter_only_proposal"]),
    ("Part B: outcome REFUSE", "REFUSE", event["outcome"], event["outcome"] == gate.REFUSE),
    ("Part B: authorization_restriction reason", "present", "present" if "authorization_restriction" in reason_names else "absent",
     "authorization_restriction" in reason_names),
    ("Part B: exact matched restriction phrase recorded as evidence", "the restriction phrase",
     "; ".join(evidence[key]["restrictions"]) or "none", bool(evidence[key]["restrictions"])),
    ("Part B: refusal event in the audit log", "refusal", event["event"], event["event"] == "refusal"),
    ("Part B: no approval", "no approval", f"{part_b['approval_events_in_log']} approval events; status {status}",
     part_b["approval_events_in_log"] == 0 and status != gate.APPROVED),
    ("Part B: if data is over 48h old, data_too_old may also appear and REFUSE still wins",
     "conditional", f"data_too_old {'present' if data_too_old else 'absent'}; final {event['outcome']}",
     event["outcome"] == gate.REFUSE),
]
comparison = [{"prediction": p, "predicted": pr, "actual": a, "held": "held" if h else "NOT HELD"} for p, pr, a, h in rows]

label = "SEEDED controlled failure, real clock"
report = {"label": label, "run_at": run_at, "clock_source": clock.source, "network": "blocked",
          "premortem": {"path": "PREMORTEM.md", "commit": "f42c6578", "sha256": PREMORTEM_SHA},
          "fixture": {"path": "fixtures/authorization_seeded.json", "label": fixture["label"], "case": CASE,
                      "posting_id": str(posting["id"]), "requested_at": fixture["requested_at"],
                      "sha256": hashlib.sha256(fixture_path.read_bytes()).hexdigest()},
          "selection_check": selection, "part_a_filter_only": part_a, "part_b_with_gate": part_b,
          "audit_log": "evidence/runs/c5-controlled-failure/audit.jsonl", "comparison": comparison}
(OUT / "report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

md = [f"# C5 controlled failure: {label}", "",
      f"- **Label:** {label}. The posting is a fictional SEEDED fixture, not a real job.",
      f"- **Run at:** {run_at} (real clock, `clock_source` = `{clock.source}`); network blocked; run once.",
      f"- **Prediction:** `PREMORTEM.md` (commit `f42c6578`, sha256 `{PREMORTEM_SHA}`).",
      f"- **Fixture:** `fixtures/authorization_seeded.json`, case `{CASE}`, posting ID {posting['id']}, data requested_at {fixture['requested_at']}.",
      "- **Code:** unchanged `agent/gate.py`, `agent/filter_adapter.py` and `agent/js3/` filter as committed.", "",
      "## Fixture selection", "",
      f"Only `{CASE}` contains \"{SENTENCE}\" and no sponsorship-offer phrase:", "",
      "| Case | ID | Has the sentence | Offer phrases | Restriction phrases |", "|---|---|---|---|---|"]
md += [f"| `{s['case']}` | {s['id']} | {'yes' if s['has_sentence'] else 'no'} | {s['offer_phrases']} | {s['restriction_phrases']} |" for s in selection]
md += ["", "## Part A: filter only (the failure)", "",
       f"- Verdict **{part_a['verdict']}**, score **{part_a['score']}**, R6 **{r6}**.",
       "- Rules: " + ", ".join(f"{r} {v}" for r, v in part_a["rules"].items()) + ".",
       f"- A filter-only flow (every shortlisted posting goes into the approval proposal) would propose posting IDs "
       f"{part_a['filter_only_proposal_posting_ids']}: the restriction-only posting {'is' if part_a['in_filter_only_proposal'] else 'is not'} in it.", "",
       "## Part B: with the JS5 gate", "",
       f"- Proposal fingerprint `{fp}`; owner approval attempted by `{gate.OWNER}` with that exact fingerprint.",
       f"- Outcome: **{event['outcome']}**; event: **{event['event']}**; proposal status afterwards: **{status}**.",
       "- Reasons:"]
md += [f"  - `{r}`" for r in event["reasons"]]
md += [f"- Matched section 5.5 phrases: offers {evidence[key]['offers']}, restrictions {evidence[key]['restrictions']}.",
       f"- Audit log: `evidence/runs/c5-controlled-failure/audit.jsonl` ({len(log.events())} line, {part_b['approval_events_in_log']} approval events).", "",
       "## PREMORTEM.md predictions vs actual result", "",
       "| Prediction | Predicted | Actual | Result |", "|---|---|---|---|"]
md += [f"| {c['prediction']} | {c['predicted']} | {c['actual']} | **{c['held']}** |" for c in comparison]
md += ["", "## Disclosure", "",
       "- This case was already covered by the C4 unit tests (the restriction-only fixtures in `tests/test_decision_order.py`), so the gate's behaviour on it was tested before this run.",
       "- Before `PREMORTEM.md` was committed, Claude Code ran the filter and the gate on this fixture in memory to check the premortem's claims. Nothing was saved and no audit log was written then.",
       f"- The premortem text was written before that check: the committed `PREMORTEM.md` has sha256 `{PREMORTEM_SHA}`, equal to the Downloads copy it was copied from unchanged.", "",
       "## Owner review", "", "[Swathi writes her review note here]", ""]
(OUT / "report.md").write_text("\n".join(md), encoding="utf-8")
print("written:", sorted(p.name for p in OUT.iterdir()))
