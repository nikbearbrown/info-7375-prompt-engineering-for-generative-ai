# FRICTIONAL.md – Where the Build Pushed Back

## Job-Search Agent 5

**Student:** Shubham Bagwe

> Structure prepared by Claude on 2026-12-13. The entries record my decisions, judgments, evidence checks and reflections. Claude supplied evidence checklists and checked the entries against the records. An AI assistant also helped with some reflection wording. I reviewed and finalized the entries.

### 1. The pre-registered failure didn't fail as predicted

**Date:** December 13, 2026

**Trace**

* Prediction: `FAILURE_PREDICTION.md`, course commit `60b636a8` (C-07).
* Run 1: `data/js5/failure/2026-12-13T04-33-19Z/record.json` (C-08).
* Isolated run: `data/js5/failure/2026-12-13T21-36-22Z/record.json` (C-10).
* Isolated trigger note: `docs/js5/ISOLATED_TRIGGER.md`.
* Relevant commits: `35daf0d3`, `5a9c5649`, `a508c5d1`.
* Decisions: `data/js5/decisions.jsonl`, lines 2–3.

**What happened and what I learned**

* Run 1 placed the stale Ramp posting in the NOT REVIEWED queue, not the proposal. The checker found it missing, but returned `ok`, and the gate allowed approval.
* I ran the isolated test to determine whether the checker and gate would catch the stale posting when it was actually included in the proposal.
* The isolated run returned `contradicted` and blocked approval.
* What I learned: distinguish the agent's selection behaviour from the gate's ability to block an unsafe proposal.

**Claude's contribution and my decision**

* Claude implemented `trigger` and `--isolated`, and saved my supplied note text.
* I kept the original prediction, judged F7 genuine, and changed C-09 to state that the note's timing was not checkable from the submitted history.
* I recorded the two REFUSE decisions.

**Still unresolved**

* Recovery step 11 was only partly completed; step 12 was not demonstrated live; step 13 was not run.
* The gate did not consume my REFUSE decisions at the time (F2).
* The isolated fixture retained live-run provenance (F6).
* The submitted course history cannot establish that the isolated trigger note preceded the run (Gap 1).

### 2. REFUSE, DEFER and ESCALATE blocked nothing

**Date:** December 13, 2026

**Trace**

* Original gate implementation: `src/job_search_agent/js5/gate.py`, course commit `0cd3c398`.
* Gate implementation was Claude's, committed in `35daf0d3`.
* Review finding: `docs/js5/REVIEW_2026-12-13.md`, F2.
* My judgment: `packet/audit-note.md`, lines 41–45.
* Fix: course commit `a5ee0d7e`.
* Rules: `packet/gates.md`, line 43.
* Tests:
   * `test_owner_refusal_of_a_proposed_posting_blocks_approval`
   * `test_owner_defer_blocks_approval`
   * `test_owner_escalation_after_approval_invalidates_it`
   * `test_escalation_blocks_until_the_owner_resolves_it`
   * `test_a_refusal_cannot_be_resolved`
   * `test_revoke_takes_no_key`
   * `test_decision_log_is_hash_chained`

**What happened and what I learned**

The original `blockers()` implementation did not read `decisions.jsonl`, while `status()` only considered APPROVE and REVOKE. Claude's scratch-copy experiment showed that approval could still succeed after ESCALATE and that status remained VALID after REFUSE.

I inspected the implementation and experiment, then judged F2 genuine. This mattered to me because the purpose of the approval gate was to enforce my decisions, not simply record them. A decision that appears in an audit log but does not affect whether approval is allowed provides no actual protection.

I wanted the rules to be explicit and auditable:

* ESCALATE: approval remains blocked until I explicitly resolve the issue.
* DEFER: follows the same hold-until-resolved rule as ESCALATE.
* REFUSE: cannot be resolved or overridden; the way forward is a new proposal.
* After approval: a new hold invalidates the existing approval, even after the hold is later resolved. I must approve again.

Finding F2 reduced my confidence in the original approval mechanism. The scratch experiment showed that recording a decision was not the same as enforcing it. The fix and tests increased my confidence in the corrected logic, but I cannot claim the correction was proven in a new supervised end-to-end run.

**Claude's contribution and my decision**

* Claude implemented the original gate, which contained the defect.
* Claude built and ran the scratch experiment, then implemented the fix and tests.
* I inspected the code and experiment and judged F2 genuine.
* I specified that ESCALATE and DEFER must hold until I explicitly resolve them, and that REFUSE cannot be resolved.
* I rejected per-posting `revoke --key` because approval applies to the whole proposal.
* The corrected behavior has test coverage, but I have not demonstrated it in a new supervised run.

**Still unresolved**

* No new supervised end-to-end run has demonstrated the corrected gate.
* My original REFUSE decisions had no effect on the gate at the time.
* An empty approval reason is still accepted (`packet/gates.md:54`, Weakness 3).

### 3. Claims the submitted record couldn't support

**Date:** December 13, 2026

**Trace**

| Claim or issue | Original source | My decision | Course correction |
|---|---|---|---|
| Personal-repository hashes cited in packet, `claims.json`, REGISTER, `eval_set.json` and `gate.py` (F1) | Mostly Claude's packet drafts (`b56fa193`), claim graph (`0606a9f1`) and gate code | Replace with course-repository hashes | `a5ee0d7e`; one old ID remains in `eval_set.json` source, disclosed in `packet/gates.md:52` |
| C-09 claimed the note was committed before the run | Claude's claim graph (`0606a9f1`) | Reword to say timing is not checkable from course history | Covered in Experience 1 |
| F9(b): every supervised-run command was run by me | Claude's packet drafts (`b56fa193`) | Judged unsupported and removed | `a5ee0d7e` |
| F9(a): unsupported timing figures, including 5 min 37 sec and the 15-second lead | Packet drafts | Removed or reworded to match supported claims | `f793f234` |
| REGISTER claimed 1,215 tests and 28 passed (F5/F9) | My REGISTER (`c97ab32f`) | Removed both figures without substituting 1,223 | `62769c72` |
| C-12 claimed a Claude non-interactive-shell approval was refused | Claude's scratch folder; cited in `packet/evidence.md:9` | Removed as an orphan with no submitted evidence | `69318f42` |

**What happened and what I learned**

The submitted course repository needed to be the evidence boundary because the evaluator should be able to verify the claims using the artifacts actually included in the submission, rather than relying on my development repository or Claude's scratch workspace. The fresh reviewer identified that several claims referenced personal-repository hashes or records that were not available in the course history. I reviewed the finding against the submitted evidence, judged F1 genuine, and decided to replace those references with course-repository evidence where possible, reword claims whose timing could not be established, and remove claims that could not be supported.

This mattered to me because I wanted the submitted work to be verifiable, not just convincing. Even when I remembered performing an action or believed a claim was true, I realized that I should not present it as established fact unless the submitted evidence supported it. Removing the 1,215 and 28 figures from my own REGISTER was particularly important because I had made that claim myself. The JUnit record supported 1,223 tests with no failures, but it did not establish who ran them. I learned that remembering something and proving it are different responsibilities. I would rather disclose a limitation or leave a claim out than make the evidence appear stronger than it actually is. This also made me more careful about checking repository history, attribution and traceability before making claims in a final submission.

**Claude's contribution and my decision**

- Claude drafted most of the unsupported references and claims.
- Claude traced hashes and numbers to their available records and implemented the corrections.
- I decided which claims were unsupported, which needed rewording, and which should be removed.
- I removed the 1,215 and 28 figures from my own REGISTER rather than substituting 1,223, because the JUnit record supports the test results but does not identify the runner.
- I removed C-12 because it existed only in Claude's scratch folder.
- I changed C-09 rather than retaining an unsupported timing claim.

**Still unresolved**

- **Gap 1:** The 15-second lead cannot be established from the submitted course history.
- **Gap 2:** The records do not independently establish who physically typed each command.
- **Remaining old ID:** `eval_set.json` still contains an old source ID, disclosed in `packet/gates.md:52`.
