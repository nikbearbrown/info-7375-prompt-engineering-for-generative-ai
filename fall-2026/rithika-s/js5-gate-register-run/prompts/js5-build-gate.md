# JS5 build prompt: approval gate, independent verifier, tests (sent to Claude Code 2026-12-08)

You are working in fall-2026/rithika-s/js5-gate-register-run/. Read APPROVAL.md, config/gate.json,
config/owners.json and eval/EVAL_SET.json first. APPROVAL.md is the specification and is already
committed. Do NOT edit APPROVAL.md, config/*.json, eval/, or anything under js3/, js4/, agent/, checks/independent_check.py.
If a rule in APPROVAL.md is ambiguous, STOP and ask me. Do not choose an interpretation yourself.

Constraints: Python 3.11, standard library only, fully offline (no network calls in code or tests).
PEP 8. Do not write any file under out/js5/approvals/ outside of temporary test directories.

## Order of work (commit nothing; I review and commit)
1. Write tests/test_js5_gate.py with tests T1-T12 exactly as named in APPROVAL.md section 8,
   plus one test per pre-screen check G1-G4. Run them and show me they FAIL (modules missing).
2. Implement, then run the new tests, then the FULL suite: python3 -m unittest discover -s tests
   (393 inherited tests must still pass). Paste both outputs verbatim.

## Files to create
- js5/__init__.py
- js5/proposal.py
  - build_proposal(raw_path, filter, gate_cfg, now) -> dict with fields items, scope, created_at,
    expires_at, fingerprint, exactly as APPROVAL.md section 1. Items = filter v1.1 kept postings
    (reuse js4.postings.parse_raw and js4.workers.load_filter/worker_a; do not reimplement the filter).
    Each item: id, title, location, updated_at, absolute_url, content_sha256 (js4.postings.content_sha256),
    score, fired, prescreen (see below). scope: board "scaleai", source_raw path, its SHA-256,
    fetched_at, filter_version "1.1", persona "priya-nair (fictional)".
  - fingerprint(proposal) -> SHA-256 hex of json.dumps(proposal minus "fingerprint",
    sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8").
  - prescreen(posting, snapshot_ids, gate_cfg) -> {"result": "pass"|"REFUSE"|"DEFER"|"ESCALATE",
    "checks": {G1..G4: {"result", "reason"}}, "flags": [...]}. Run ALL four checks and record each,
    never stop at the first failure. Combine: any REFUSE -> REFUSE; else any ESCALATE -> ESCALATE;
    else any DEFER -> DEFER; else pass.
    G1: id in snapshot_ids (ids of the scope raw file) else REFUSE "dead". No live re-fetch in this build.
    G2: split location on ";" and strip. Pass if any part contains a gate_cfg["pass_location_terms"] term.
        Else ESCALATE if any part ends with ", XX" where XX is in us_state_codes, or contains a us_names
        term. Else REFUSE.
    G3: lowercased, HTML-stripped, unescaped text contains a g3_refuse_terms term -> REFUSE.
    G4: g4_refuse_terms present -> REFUSE; else g4_escalate_terms present -> ESCALATE;
        else pass with flag "sponsorship_unstated".
  - Attention budget (gate_cfg["attention_budget"]): order items by score desc, updated_at desc, id asc;
    items beyond the budget get proposal-level status DEFER "over attention budget".
  - write_proposal(proposal, out_dir) -> out_dir/<proposal_id>.json, proposal_id = first 16 hex of fingerprint.
- js5/gate.py
  - check_approval(approval, proposal_path, owners_cfg, root, now) -> {"counts": bool,
    "outcome": "APPROVED"|"REFUSED", "failed": [list of predicate numbers 1-7 from APPROVAL.md section 3
    with a reason each]}. Evaluate all 7 predicates and report every failure. Recompute the fingerprint
    from the proposal file. Never trust approval["fingerprint"] alone.
  - revoke(fingerprint, root, by, reason) writes out/js5/revocations/<fingerprint>.json.
- js5/approve.py (CLI, python3 -m js5.approve)
  - args: --proposal PATH --approver NAME --confirm FIRST12HEX --approve ID... --refuse ID=REASON...
    --defer ID=REASON... --escalate ID=REASON... [--root DIR]
  - --confirm must equal the first 12 hex of the recomputed fingerprint, else exit 2 without writing
    (this proves the approver had the exact proposal open).
  - writes out/js5/approvals/<fingerprint>.json with fingerprint, approver, approved_at, decisions,
    reviewed_ids, reason per non-approve decision. Then runs check_approval and prints the result.
- checks/verify_approval.py: INDEPENDENT verifier. It must import ONLY the standard library
  (no js3, js4, js5, agent). It re-reads the proposal and approval JSON, recomputes the fingerprint with
  its own code, checks predicates 1-5 itself, and prints PASS/FAIL per predicate.
  T12 enforces this by parsing the file's imports with ast.
- tools/run_eval.py: runs prescreen over every eval/EVAL_SET.json item (snapshot ids = the Dec 6 raw
  file), compares with expected_outcome, prints a per-item table, the skip rate
  (REFUSE+DEFER+ESCALATE / evaluated), and lists every disagreement BY ID. Writes
  evidence/js5/eval-run-<UTC>.txt.

## Tests: use real data where it exists
Build test fixtures from the real raw files (out/raw/20261206T213058Z-live_scaleai.json and
out/raw/20261110T183029Z_scaleai_a1.json) and real eval ids: 4609736005 dead (G1), 4631848005 clearance (G3),
4751149005 Kuwait (G2 REFUSE), 4534631005 US-not-Boston (G2 ESCALATE). Use small constructed postings ONLY
for cases with no real example (G2 pass on "Boston, MA", G4 refuse/escalate), and name those fixtures
CONSTRUCTED_* so nobody mistakes them for board data. Inject the clock; never use the real time in tests.

## Report back
Files created, line counts, test outputs verbatim, and a list of anything in APPROVAL.md you found
ambiguous or could not implement exactly as written.
