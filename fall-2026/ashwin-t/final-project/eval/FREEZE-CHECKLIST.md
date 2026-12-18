# Freeze checklist

**Written 2026-12-17, before the held-out split has been run.**

What must be true before `--split held-out` is invoked. The held-out scenarios are the one thing
in this project that cannot be re-done: once they have been run and looked at, they are
development data, and no amount of care afterwards makes them held-out again.

Status markers: **[x]** done and checked · **[ ]** not done · **[—]** reserved for Ashwin, not
mine to tick · **[!]** blocked or in flight.

---

## A. The scoring machinery is fixed

- [x] **A1. The freeze fingerprint is computed from files, not asserted.**
  `harness.freeze_stamp()` hashes `eval/RUBRIC.md`, `eval/harness.py`, `eval/baseline.py`. Two
  result files with different fingerprints were not produced by the same evaluation and their
  numbers do not compare.
- [x] **A2. The fingerprint deliberately excludes the agent.** The agent is the thing being
  measured; its configuration is recorded per run in `run-config.json` (adapter, `num_ctx`,
  `prompt_version`, budgets). Folding it into the scoring fingerprint would mean every agent
  change invalidated the comparability of scores, which is not what the fingerprint is for.
  Stated here so the omission is a decision rather than an oversight.
- [x] **A3. The rubric is frozen and claim support is not computed by anything.** Three numbers,
  never merged: citation validity (code), claim support (human, frozen rubric), diagnosis
  accuracy (ground truth).
- [—] **A4. Ashwin has read `eval/RUBRIC.md` as it now stands** and is content to be bound by it
  on scenarios he has not seen.

## B. The run manifest says which runs count

- [x] **B1. `eval/RUN-MANIFEST.json` exists and the harness reads it.** Policy RM-1,
  `eval/RUN-POLICY.md`.
- [x] **B2. Nothing is selected by accident.** With no manifest every run is `undeclared`, never
  `selected` (`tests/test_api.py::WithNoManifestNothingIsSelected`).
- [x] **B3. The console does not present 18 run folders as 18 evaluation scenarios.** C-016.
- [x] **B4. The new arms are registered.** 44 entries: agent and baseline, experiments A and B,
  eleven scenarios each. Nothing on disk is undeclared except runs still in flight.
- [x] **B5. A run declared for another experiment is not reported as undeclared.** `select_runs`
  scoped its accounted-for set to the current arm, so scoring experiment B flagged all eleven
  experiment-A runs with the same wording used for a genuinely undeclared run. A warning that
  fires on correct states stops being read. Fixed; the unaccounted check now consults every
  manifest entry while selection stays scoped.

## C. The development arms are complete

- [x] **C1. A / baseline, 11 scenarios, `num_ctx` 8192.** Matches the settings of the
  experiment-A agent runs already on disk. All 11 exit 1 (partial): the full bundle truncates at
  8192, which is the finding experiment B exists to address, not a fault in the arm.
- [x] **C2a. B / baseline, 11 scenarios, `num_ctx` 32768.** Complete; 7 of 11 clean results.
  Restarted once after the first attempt lost `bad-config-deploy-02` to the 300s per-call
  deadline. Per-call deadline now uniform at 600s across arms (C-017.4); overall investigation
  deadline unchanged at 900s.
- [x] **C2b. B / agent, 11 scenarios, same subset bytes.** Complete. The first attempt ran zero
  scenarios: `--write-subset` appends the scenario id itself, so passing `.../B/$s` wrote
  `.../B/$s/$s` and the agent arm found nothing where it looked. **The script caught this and
  exited 1** rather than reporting eleven skips as a success — the guard added in C-017.4 doing
  exactly what it was added for. No baseline work was lost; the path was corrected and the
  existing subsets flattened.
- [x] **C3. Both B arms read the same bytes.** `--write-subset` writes once; the agent arm is
  pointed at the same folder. A missing subset now fails the whole script rather than printing
  "SKIPPED" and exiting 0.
- [x] **C4. Every scenario appears in every arm.** Four arms, eleven scenarios each, same set;
  checked set-wise, not by count. Both experiment-B arms read the same bytes.
- [x] **C5. The results are written up.** `eval/DEV-RESULTS.md`. Experiment A's comparison does
  not hold — 11 of 11 baseline prompts were silently cut by the provider — and that is reported
  as the finding rather than worked around. Experiment B's does hold: given identical bytes the
  baseline produced seven diagnoses and **zero citations in any run**, the agent produced five
  conclusions with 6/6 citations verified, and abstained four times. The cost of the matched
  design is stated: the agent concludes less on the subset than on the full bundle.

## D. The anchoring question is settled, or declared open

- [x] **D1. Counts recomputed from the manifest, not from a glob.** `scripts/anchoring_counts.py`.
  The "ten rollback actions" figure was wrong: nine actions, all `revert_deploy`, plus one
  conclusion with no action.
- [x] **D2. Historical runs are separated from selected ones.** `live-06` is excluded from the
  scored evaluation and no count in `eval/ANCHORING.md` spans the two sets.
- [x] **D3. The action-level claim was withdrawn in writing, and D5 then established it.**
  12 of 18 catalogue causes are deploy-caused and the gate declares two actions, so 9-of-9
  `revert_deploy` is not by itself evidence of anchoring — that part stands. But the withdrawal
  also argued the claim was *untestable* on this catalogue, which was wrong: the variable can be
  moved in the prompt instead of the fault set. `eval/ANCHORING.md` §3 now carries both the
  withdrawn text and what overturned it.
- [x] **D4. The leak is removed from the prompt and the change is versioned.** `P-1` → `P-2`,
  `docs/PROMPT-VERSIONS.md`, C-017.1.
- [x] **D5. The `P-1` vs `P-2` comparison** on the 11 selected development scenarios, at `P-1`'s
  settings exactly — experiment A, `num_ctx` 8192, per-call 240s, step budget 8, time budget 900s.
  Run 2026-12-18 (`scripts/run_p2_comparison.sh`); 11 runs `dev-<scenario>-p2`, declared in
  `eval/RUN-MANIFEST.json` under experiment `P2`, declared but not scored. The per-call deadline
  is deliberately 240s and not experiment B's 600s: a kinder deadline would mean a P-2 run
  surviving a slow call that its P-1 counterpart was killed by, which is a difference in method
  masquerading as a difference in prompt. **Result:** `revert_deploy` 9→2, `restart_worker` 0→4,
  conclusions 10→6, abstentions 1→4, claims 18→7, gate-acceptable actions 8→4. Full table and
  caveats in `docs/PROMPT-VERSIONS.md`.
- [x] **D6. The default prompt version is decided. CLOSED by Ashwin, 2026-12-18: `P-1` stays
  the default; `P-2` is preserved as a documented alternative.** In his words, the decision is
  *"based on operational reliability and consistency across the existing experiments"*, and he
  stated explicitly: *"I am not claiming that P-1 has better diagnostic accuracy."* That
  distinction is load-bearing and is reproduced wherever the decision is cited — the decision
  rests on reliability and on comparability with experiments A and B, not on accuracy, which
  nobody has scored. Two limitations are recorded as conditions of the decision rather than
  footnotes to it: the anchoring limitation (§3c of `eval/ANCHORING.md` — which part of the
  worked example moved the action is not isolated, and a primacy effect is not ruled out), and
  the fact that **P-2 changed several variables at once** (demonstrated action, both thoughts,
  and the ordering of the conclude examples). See `docs/PROMPT-VERSIONS.md` → *D6, decided*.
- [x] **D7. A pre-registered prediction exists** for the three unanswerable held-out scenarios,
  written before they run (`eval/ANCHORING.md` §7).

## E. Reported numbers mean what they say

- [x] **E1. Test-written gate entries are not counted as gate activity.** 22 entries on disk, 18
  genuine; 8 refusals in the file, 5 genuine. C-017.2.
- [x] **E2. Nothing is deleted from the append-only log** to achieve E1.
- [x] **E3. No API response and no screen carries a home directory.** C-017.3, asserted in
  `web/e2e/console.spec.ts`.
- [x] **E4. Submitted documents have sanitized presentation copies** and the originals are
  unmodified. `scripts/sanitize_presentation.py --check` exits 0.
- [x] **E5. Evidence the agent did not read is reported as unread, not as absent.** The
  0 / 39 warning-record gap, C-016.2.
- [x] **E6. `scripts/claimcheck.py` is clean.** 446 links, 0 broken; 13 expected files, 0
  missing; 57 checkable command invocations, 0 unresolved.
- [x] **E7. The suite passes from outside itself.** `scripts/verify_suite.py`: 949 tests, two
  invocations, passing on both Python 3.12 and 3.15.
- [x] **E8. Quotation, citation, verified citation and human-assessed support are four numbers,
  not one.** Raised by Ashwin 2026-12-18 against a wrong sentence in `eval/DEV-RESULTS.md`
  (*"cited nothing, in any run, not once"*). Measured: **11 of 11** experiment-B baseline
  responses carry a non-empty evidence array — 27 distinct quotations, 26 of them in the bytes
  that arm was given. `claims: 0` was true; the reading of it was not. C-020.1,
  `scripts/citation_ladder.py`, `docs/BASELINE-CITATION-CORRECTION.md`.
- [x] **E9. A parse failure reports what actually failed.** Four experiment-B baseline records
  carry `diagnosis: null` with a reason the raw text beside it disproves. `diagnosis: null` was
  right in all four; only the reason strings were wrong. Fixed in code, **preserved records not
  edited**, and a test asserts every stored diagnosis still reproduces exactly. C-020.2.
- [x] **E10. The matched-evidence premise is reported per scenario, not assumed.** `slow-query-01`
  lost 380 characters of 54,398 (0.70%) from the baseline prompt, so on that one scenario the two
  arms did not read the same bytes. `eval/DEV-RESULTS.md` now reports the **ten fully comparable
  scenarios** as the matched comparison and `slow-query-01` on its own. C-020.3.
- [x] **E11. The published diagnosis count for the experiment-B baseline is corrected.**
  Was 7, which counted an explicit abstention as a diagnosis. Correct figures: **6 substantive,
  1 abstention, 4 unparseable.**
- [x] **E12. A run that produced no diagnosis is not reported as unscored.** C-021. `unscored`
  means a person has not judged something they still could; two `tool_error` runs can never be
  judged. New outcome `no_answer`, counted separately, never folded into abstentions. Diagnosis
  buckets now sum to the scenario count in every arm, asserted in both the Python suite and the
  end-to-end suite.
- [x] **E13. The console shows the scored numbers, and stops claiming they are unscored.**
  The evaluation page carried the hard-coded sentences *"Ten diagnoses await a human verdict"*
  and *"{n} claims await a human label"* — true when written, false the moment the pass
  completed. It now renders real figures when every label is in and falls back to the
  `UNSCORED` chip when any is missing. Two e2e tests that pinned the unscored **state** were
  rewritten to pin the **property**: an unjudged number is never drawn as a zero.

## F. The controlled failure stands as evidence

- [x] **F1. The planted change was live, and is now restored.** Restored by Ashwin at
  2026-12-18T01:37:57Z. Both states are evidence: `history.jsonl` holds the plant and the restore,
  and the screenshots taken while it was planted are preserved in
  `docs/screenshots/2026-12-17-planted/`.
- [x] **F2. The spent approval is spent** and derived from the log, not stored (C-015). Now
  demonstrated rather than argued: `ap-0001` is spent **with its fingerprint matching**.
- [x] **F3. Ashwin has personally verified** that the approval remains invalid after restoration.
  Done 2026-12-18. Two refusals recorded, with different reasons — `fingerprint_changed`, then
  `approval_spent` once the evidence was back. Ruling at
  `evidence/controlled-failure/dev-stale-cache-01-live-06/RULING.md`.
- [—] **F3b. The fresh review, approval and sandbox release.** Commands at
  `docs/SANDBOX-RELEASE.md`; not run by me.
- [x] **F4. The gate log is unmodified** — appended to, never edited. 22 entries → 23; both
  refusals present and neither superseded.
- [x] **F5. The console does not show a spent approval as a live one.** C-018. This was broken
  until the restore exposed it, and no test could have caught it earlier because the state was
  unreachable.

## G. Reserved for Ashwin — none of these may be filled in by me

- [—] **G1.** The six audit rulings (`RULING: [ ]`).
- [x] **G2.** Claim-support scoring against the frozen rubric. **Done by Ashwin 2026-12-18:
  24 of 24.** 8 supported, 8 partial, 7 unsupported, 0 unscorable, 0 unscored. Rules cited:
  R3 ×10, R5 ×9, R7 ×2, R4, R6, R8.
- [x] **G3.** Diagnosis verdicts against ground truth. **Done by Ashwin 2026-12-18: 21 of 21.**
  2 correct, 19 incorrect.
- [—] **G4.** `FRICTIONAL.md` reflections.
- [—] **G5.** Premortem confirmation.
- [—] **G6.** The stranger run (`STRANGER-RUN.md` — not yet performed).
- [—] **G7.** Ship / narrow / defer / stop, and `SIGNOFF.md`.
- [—] **G8.** The decision to run the held-out split at all, and when.

---

## H. The human scoring pass is prepared, not performed

Everything a person needs is generated and in place. Nothing in it is filled in, and nothing in
it may be filled in by me.

- [x] **H1. A label file exists for every declared run and for no excluded one.** 55 files,
  one per entry in `eval/RUN-MANIFEST.json`; the seven excluded runs have none. Verified by
  `scripts/scoring_progress.py`, which reports an undeclared label file as scored by nobody.
- [x] **H2. Each file is self-contained.** Claim text plus the **verbatim `content`** of every
  cited record, so a claim can be scored without opening the run — and **without** the
  scenario's `true_cause`, which rubric rule R2 forbids during pass 1.
- [x] **H3. The work is counted, so "done" is checkable.** `scripts/scoring_progress.py`:
  **24 claims** for pass 1, **21 runs** for pass 2, required. Runs with no claims and runs that
  abstained are excluded from the count rather than left to be noticed.
- [x] **H4. P2 is marked optional, with the reason.** D6 closed on operational reliability and
  consistency, explicitly not on accuracy, so no decision on record depends on scoring the
  prompt comparison. 7 claims and 6 runs, if wanted.
- [x] **H5. The workflow is written down.** `eval/SCORING-WORKFLOW.md`: order, volume, the three
  ways pass 1 goes wrong, the two cases to expect in pass 2, and the commands to pick the
  numbers up.
- [x] **H6. Pass 1 — claim support. 24 of 24, by Ashwin, 2026-12-18.** Scored in batches of
  four against `rubric-v1` with `faults/catalogue.json` closed, as rule R2 requires. Every
  label carries a rule id and a note naming the phrase relied on or the part that was missing.
  Claude presented the claims and transcribed the judgements; it suggested no label and
  prefilled nothing.
- [x] **H7. Pass 2 — diagnosis verdicts. 21 of 21, by Ashwin, 2026-12-18**, after H6 closed and
  only then with the catalogue open.
- [x] **H8. `unscored` is 0 in every arm of both experiments**, and that is a fact about the
  pass rather than a default. Finding it required C-021: two `tool_error` runs with no
  diagnosis were being reported as awaiting a human verdict, which made a finished pass look
  abandoned.

---

## The gate on the gate

Held-out may be run when **A, B, C, D and E are fully ticked** and G8 is given.

**D5 and D6 both closed on 2026-12-18.** The prompt change was measured on the development
split, and Ashwin decided the default: `P-1`, on operational reliability and consistency with
the existing experiments, explicitly not on accuracy. A held-out run would therefore measure
`P-1` — which is now a choice on the record rather than an accident of what the default happened
to be, and that was the whole reason for holding held-out behind D6.

### What is left, in order

| | | whose |
|---|---|---|
| **A–F** | **complete** | — |
| **H1–H5** | **complete** — the scoring pass is prepared | — |
| **G2–G3, H6–H8** | **complete** — 24 claims, 21 verdicts, scored by Ashwin 2026-12-18 | — |
| **F3b** | fresh review, approval, sandbox release | Ashwin |
| **G1** | the six audit rulings | Ashwin |
| **G4** | `FRICTIONAL.md` reflections | Ashwin |
| **G5** | premortem confirmation | Ashwin |
| **G6** | the stranger run | Ashwin |
| **G7** | ship / narrow / defer / stop, `SIGNOFF.md` | Ashwin |
| **G8** | authorise held-out, and when | Ashwin |

Nothing on that list is mine. **Held-out stays unrun until G8 is given.**

The condition that held G8 back is now met: the development split is fully scored, so a held-out
number would have something to be compared against. What remains before G8 is a judgement call
rather than a missing measurement — G1, G4, G5, G6 and G7 are the parts of the submission that
say what the numbers mean, and a held-out result arriving before them would be a number in
search of a reading.
