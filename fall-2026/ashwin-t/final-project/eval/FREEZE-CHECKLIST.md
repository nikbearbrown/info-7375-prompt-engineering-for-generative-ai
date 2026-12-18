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
- [—] **D6. The default prompt version is decided** on the evidence from D5. It stays `P-1` until
  then, on purpose. **Ashwin's call.** Claude's recommendation, which is not a decision: keep
  `P-1`, keep `P-2` in the file. `P-2` is worse on every machine-computable number and an unknown
  on the one that matters; and the thing D5 established is that the example is a lever, which is
  a reason to measure it further rather than to pull it the other way. The reasoning, and the two
  results that would reverse it, are in `docs/PROMPT-VERSIONS.md` under *Recommendation on D6*.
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
- [x] **E6. `scripts/claimcheck.py` is clean.** 433 links, 0 broken; 13 expected files, 0
  missing; 40 checkable command invocations, 0 unresolved.
- [x] **E7. The suite passes from outside itself.** `scripts/verify_suite.py`: 934 tests, two
  invocations.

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
- [—] **G2.** Claim-support scoring against the frozen rubric.
- [—] **G3.** Diagnosis verdicts against ground truth.
- [—] **G4.** `FRICTIONAL.md` reflections.
- [—] **G5.** Premortem confirmation.
- [—] **G6.** The stranger run (`STRANGER-RUN.md` — not yet performed).
- [—] **G7.** Ship / narrow / defer / stop, and `SIGNOFF.md`.
- [—] **G8.** The decision to run the held-out split at all, and when.

---

## The gate on the gate

Held-out may be run when **A, B, C, D and E are fully ticked** and G8 is given.

**D5 closed on 2026-12-18.** The prompt change has been measured on the development split: the
worked example moves the action distribution, and `P-2` is worse than `P-1` on every number the
harness computes without a person. **D6 is now the live one** and it is Ashwin's, not Claude's.

The cheapest wrong move available right now is to run held-out before D6 is settled, get a good
number, and have no way to say which prompt produced it. The default is still `P-1`, so a held-out
run today would measure `P-1` — that is a coherent thing to measure, but only once it is a choice
rather than an accident of what the default happened to be.
