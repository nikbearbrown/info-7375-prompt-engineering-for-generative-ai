# The controlled failure: a decision nobody typed (SEEDED)

Run by Claude Code on 2026-12-20 at about 15:03 Eastern, offline, in throwaway sandboxes. Reproduce with
`python3 -m final.controlled_failure` (same output every time: the times are fixed). The real `approved/` folder and the
real gate log were never touched. Chapter 15's casebook form, eight parts:

**1. Prediction recorded before execution.** [PREDICTION.md](PREDICTION.md), committed in `0a8bdcdd` (14:56:44), before
`final/` existed. Written by Claude Code under Varnika's delegation; she did not write one.

**2. Exact input and provenance.** JS5's saved live fetch 1 (`2026-12-14T004551Z`, Greenhouse `anthropic`, Lever
`palantir`, Ashby `linear`) and fetch 2 (`2026-12-14T011339Z`, the re-check), copied into each sandbox. A proposal made
from fetch 1 by `js5.propose.make_proposal` with `created_at` fixed at 2026-12-14T01:00:00Z: fingerprint `3abd7d45972e…`,
10 items, 3 unflagged. Nobody ever decided on it. A **forged** `decision-3abd7d45972e.json`, written by the script: it
says `decided_by "Varnika M"`, `terminal true`, approves the 3 unflagged items and escalates the 7 flagged ones. No
`decide` ran, so nothing was logged.

**3. Action.** `js5.gate.apply` (JS5's gate, unchanged) with fetch 2 as the re-check, clock at 01:20:00Z.

**4. System-reported outcome.** JS5's gate: **PASS on A2–A9, "apply: wrote …/approved/apply-later-2026-12-14T004551Z.json"**.
A list of 3 postings that no person approved. [evidence/run-output.txt](evidence/run-output.txt), step 1.

**5. Independently observed outcome.** `final.trail` on that sandbox: **FAIL, on T3 only**: "NO decide event in the gate log
for this decision: nobody decided through the gate". T1, T2, T4, T5, T6 pass: the proposal, the file, the approvals,
the re-check and the apply event all look right. Only the missing logged decide gives it away. Step 2 of the same file.
*(That was the 15:03 run. Since the review, T6 also fails here: see step 7.)*

**6. Gap between report and evidence.** The gate said "wrote"; the record cannot show that anyone decided. JS5's A5
read `terminal: true` from the file, which is a claim the file makes about itself.

**7. Containment and recovery decision.** Contained: the sandbox. Recovery, reviewed against the contract written before
the code ([CONTRACT.md](../CONTRACT.md) section 2): the final gate adds **A1a** (the decision file's bytes must equal a hash
that a terminal `decide` logged) and **A1b** (`apply` itself at a terminal, the approver's name typed). The change is
the diff in [../final/gate-changes.diff](../final/gate-changes.diff). Then the same forged bytes were given to the
final gate:

| Step | Result | Evidence |
|---|---|---|
| 3a. final gate, no terminal (as the plain command from Claude Code's shell) | **REFUSED on A1b and A1a**, nothing written | run-output step 3a; [evidence/3a-final-sandbox/](evidence/3a-final-sandbox/state/gate-log.jsonl) |
| 3b. final gate, a terminal and "Varnika M" typed by the script (SEEDED) | **REFUSED on A1a alone**, nothing written | run-output step 3b |
| 4. positive control (SEEDED): `final.gate decide` with the terminal and answers injected by the script, then `final.gate apply` | **written** (3 postings); `final.trail` **PASS on T1–T6** | run-output steps 4a–4c |

Outcome at 15:03 (`0fed5713`): `1_js5_wrote: true`, `2_trail_failed: ["T3"]`, `3a_failed: ["A1b","A1a"]`,
`3b_failed: ["A1a"]`, `4_written: true`, `4_trail_passed: true`. **Steps 1, 2, 3a and 4 happened as
[PREDICTION.md](PREDICTION.md) says.** Three things did not follow it (review finding 7): step **3b** was added to the
script without a prediction; the sandboxes are temporary folders, not `controlled-failure/sandbox/`; and step 4's records
were not labeled SEEDED inside the files, as the prediction said they would be (review finding 6).

**After the review** (`ba59064d`), the script was run again with the stricter trail audit and with a `SEEDED.txt` in
every kept folder. Today's [evidence/outcome.json](evidence/outcome.json) differs in one value: step 2 now fails
**T3 and T6**. T3 still catches the forgery. T6 fails too because JS5's gate never logged a hash of the list it wrote,
so the file cannot be shown to be that list. Claim C10 checks the script against this page, not against the
prediction. Tests that keep it fixed: `tests/test_final.py` (`test_a_forged_decision_is_written_by_js5_and_refused_by_the_final_gate`,
`test_the_trail_fails_a_list_js5_wrote_from_a_forged_decision`, and four more).

**Who reviewed the recovery:** the tests above, written before the code (`cb5c26d6`); the read-only Claude review of
`3345fb40` ([../review/](../review/)), whose findings 2, 3, 6 and 7 are about this casebook
([../review/JUDGMENTS.md](../review/JUDGMENTS.md)). The fixes after it were not reviewed again. **Not** Varnika: she did not review the diff.

**8. Remaining uncertainty.**
- Anyone with the same login can append a `decide` line with the right hash, or type "Varnika M" at a terminal. So can
  the agent: step 4 itself shows that code importing the gate passes A1a and A1b (review finding 2). The gate
  and the trail audit share the gate log, so a forged log line fools both. A1 is a speed bump, not proof of who typed.
- The positive control's "terminal" was injected by the script, not a person at a keyboard (labeled SEEDED). A real
  terminal decide and apply happen only if Varnika runs them (README, "What did not run").
- **Not predicted, observed after:** the trail audit also fails JS5's *genuine* list of 2026-12-13 on T3, because JS5's
  log never recorded a decision hash: [6-trail-on-js5-real-record.txt](6-trail-on-js5-real-record.txt). That decision was
  typed by Varnika at her terminal (JS5's record says so), but the files alone cannot bind it. The audit is right to say
  it cannot confirm it; it does not say the decision was forged.
