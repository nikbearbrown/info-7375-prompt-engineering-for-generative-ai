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
- [ ] **B4. The new arms are registered.** The baseline and experiment-B runs produced today are
  not yet in the manifest. **Required before any harness report is called a result.**

## C. The development arms are complete

- [x] **C1. A / baseline, 11 scenarios, `num_ctx` 8192.** Matches the settings of the
  experiment-A agent runs already on disk. All 11 exit 1 (partial): the full bundle truncates at
  8192, which is the finding experiment B exists to address, not a fault in the arm.
- [!] **C2. B / baseline and B / agent, 11 scenarios each, `num_ctx` 32768.** In flight.
  Restarted after the first attempt lost `bad-config-deploy-02` to the 300s per-call deadline —
  and because the baseline arm is what writes the MS-1 subset, the agent arm would have skipped
  the same scenario, leaving the two arms of a matched comparison covering different scenarios.
  Per-call deadline now uniform at 600s across arms (C-017.4); overall investigation deadline
  unchanged at 900s.
- [x] **C3. Both B arms read the same bytes.** `--write-subset` writes once; the agent arm is
  pointed at the same folder. A missing subset now fails the whole script rather than printing
  "SKIPPED" and exiting 0.
- [ ] **C4. Every scenario appears in every arm, or the gap is stated.** Check after C2.

## D. The anchoring question is settled, or declared open

- [x] **D1. Counts recomputed from the manifest, not from a glob.** `scripts/anchoring_counts.py`.
  The "ten rollback actions" figure was wrong: nine actions, all `revert_deploy`, plus one
  conclusion with no action.
- [x] **D2. Historical runs are separated from selected ones.** `live-06` is excluded from the
  scored evaluation and no count in `eval/ANCHORING.md` spans the two sets.
- [x] **D3. The action-level claim is withdrawn in writing.** 12 of 18 catalogue causes are
  deploy-caused and the gate declares two actions; 9-of-9 `revert_deploy` is not by itself
  evidence of anchoring.
- [x] **D4. The leak is removed from the prompt and the change is versioned.** `P-1` → `P-2`,
  `docs/PROMPT-VERSIONS.md`, C-017.1.
- [ ] **D5. The `P-1` vs `P-2` comparison is run on the 11 selected development scenarios** at
  `P-1`'s settings, and the result is written down whichever way it comes out. Queued behind C2.
- [ ] **D6. The default prompt version is decided** on the evidence from D5. It stays `P-1` until
  then, on purpose.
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

- [x] **F1. The planted change is still live** in `dev-stale-cache-01-live-06`. Not restored.
- [x] **F2. The spent approval is spent** and derived from the log, not stored (C-015).
- [—] **F3. Ashwin has personally verified** that the approval remains invalid after restoration,
  and has performed a fresh review. Commands supplied separately; not run by me.
- [x] **F4. The gate log is unmodified.** sha256 checked before and after every commit today.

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

Held-out may be run when **A, B, C, D and E are fully ticked** and G8 is given. D5 and D6 are the
live ones: the prompt has been changed and the change has not yet been measured, so a held-out
run today would be scored under a prompt whose behaviour is unknown on the development split.

The cheapest wrong move available right now is to run held-out before D5, get a good number, and
have no way to say whether it came from the agent or from the prompt edit.
