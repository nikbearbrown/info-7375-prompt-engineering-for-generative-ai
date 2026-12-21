I reviewed the snapshot read-only. I had no shell, so nothing was executed: regex and test behaviour below come from reading the code, and I couldn't open the gzipped raw board bodies.

## Findings (most important first)

**1. The held-out set is mostly not held out: 9 of its 11 postings had already been fetched before flag v4 was written**
- **Where (seam):** `eval/PLAN.md:20-21` ("Its postings did not exist in this folder when v4 was written"), `CONTRACT.md:62` (W5 "caught by git order") and `packet/06-premortem.md:20` (P10 "not a leak") disagree with `jobs/runs/2026-12-20T200432Z.md:12-13`.
- **Evidence:**
  - Today's run record lists the new ids per board: 65 for Anthropic, 11 for Palantir. "New" means not already in `seen_ids` (`agent/loop.py:347-348`).
  - Of the 11 held-out keys, only `5513924008` (`:74`) and `3fad64c5` (`:105`) are new. The other 9 (8 Anthropic, plus Palantir `b5ad6660`) were returned by an earlier fetch.
  - The pool only excludes the titles of the labelled development items (`final/heldout.py:36-45`). It doesn't exclude postings from the development fetch.
  - `FINDINGS.md:19` says v4 was compared with v3 on "all 1,057 development postings" before it was committed.
- **Why it matters:** The git order proves the fetch is newer, not that the postings are. The real leak is probably small (v4 changed only 2 development postings). But the evaluation's central guarantee is false, and W5's detector can't catch this.

**2. Claude Code's own script ran `decide` and `apply` without a terminal, which the docs say can't happen**
- **Where (seam):** `CONTRACT.md:38-39` ("Claude Code's shell (no terminal) cannot run apply"), `packet/08-artifact.md:46`, `packet/10-transfer-reflection.md:12` and `README.md:27`, against `final/controlled_failure.py:179-185` and `controlled-failure/evidence/run-output.txt:95-114`.
- **Evidence:**
  - The terminal check (A1, A1b) is just a default argument: `isatty=lambda: sys.stdin.isatty()` and `ask=input` (`final/gate.py:59-66, 69, 148-149`).
  - Step 4 passes `isatty=lambda: True` and types the name itself. The gate then logs `"terminal": true, "by": "Varnika M"` (`4-recovery-sandbox/state/gate-log.jsonl:1`) and writes `approved/…json`.
  - `final.trail` passes that list on T1–T6. T3 trusts the `terminal: true` that the same function wrote.
  - `evidence/claude-shell-cannot-decide-or-apply.txt` only tried the command-line entry point.
- **Why it matters:** The documented residual risk (`CONTRACT.md:39-40`, 06 P3) is a person at the same login. The actual one is that the agent the gate is meant to stop can pass A1a and A1b with one import: no terminal and no forged log line.

**3. The trail audit passes an apply-later list that was edited after a genuine apply**
- **Where:** `final/trail.py:117-126` (T4), `:139-143` (T5), and `final/gate.py:262-264`.
- **Evidence:**
  - T4 compares posting ids only.
  - T5 compares the list's own `raw_job_sha256` with the re-check, never with the proposal's hash.
  - Nothing compares `url`, `title` or `location` with the proposal.
  - The apply log event records the path of the list it wrote, not a hash of it.
  - So if a posting's `url` is changed in a list the gate really wrote, T1–T6 all still pass, and no log line has to be forged. No test in `tests/test_final.py:169-207` covers this.
- **Why it matters:** `CONTRACT.md:47-50` says the audit traces "every written posting". As built, it traces ids, not what the candidate actually reads.

**4. Flag v4 doesn't catch "Top Secret" without "clearance", which the contract requires**
- **Where (seam):** `CONTRACT.md:42-43` against `final/flags.py:4-7, 22` and `js5/flags.py:12`.
- **Evidence:**
  - v4 only matches when "active" comes first: `active\s+(?:ts|top\s+secret|secret)`.
  - v3 only matches "top secret clearance" or "TS/SCI".
  - So a posting saying just "Must hold Top Secret." matches neither.
  - `test_v4_flags_top_secret_without_the_word_clearance_and_a_polygraph` (`tests/test_final.py:76-81`) uses case D2, whose text is "Must hold an **active** Top Secret with a Full Scope **Polygraph**" (`eval/deliberate.json:17`). Either word fires v4 on its own.
- **Why it matters:** A6 only blocks flagged items, so a posting that needs Top Secret but isn't flagged could be approved and written.

**5. The held-out H2 "PASS" can't fail, and its one FIT posting was never in front of the approver**
- **Where:** `final/evaluate.py:85-86`, against `README.md:69`, `packet/07-evidence.md:67`, `packet/01-brief.md:32` and commit `d32a2ca3`.
- **Evidence:**
  - The test is `lost <= 1`, and there is exactly 1 FIT, so losing it would also pass.
  - That FIT is in the queue (`eval/RESULTS.md:34`). `evaluate.py:46` counts queued items as approvable, but `APPROVAL.md:25-26, 116-118` says the queue is not approved in this review.
  - The item exists only because of Amendment 2, which was written after an uncommitted evaluation run showed H2 FAIL (`FINDINGS.md:28`).
  - Its label's `asked_at` (`labels-s1-amendment2/01-….json:5`, 20:08:15Z) is the same second as commit `0461697b`, so "committed before its label" can't be shown from the records.
- **Why it matters:** "H2 held-out pass" carries no information. `07:73-75` is candid about this; the README, `01` and the commit message are not.

**6. The SEEDED test records say Varnika approved postings, timed inside her real decision session**
- **Where:** `controlled-failure/evidence/4-recovery-sandbox/approved/apply-later-2026-12-14T004551Z.json:2-5` and `state/gate-log.jsonl:2`.
- **Evidence:**
  - The list reads "Postings Varnika approved…", with `decided_by "Varnika M"` at 01:10:00Z on run `2026-12-14T004551Z`, 3 approved and 7 escalated. The log says `"seeded": false`.
  - The real JS5 decision on the same run was at 01:12:37Z, also 3 approved and 7 escalated (`data/js5-run/…/decision-f7fa1cc0f5c7.json:7`, `05-gates.md:25`).
  - Why the label is missing: the script builds a proposal marked as live (`run-output.txt:99`) and never passes `seeded=True`, so `gate.py:228, 243-245` never adds SEEDED. `keep()` doesn't copy the sandbox's `SEEDED.txt` marker (`controlled_failure.py:102`).
  - The step-1 list in `1-js5-sandbox` uses the same wording.
- **Why it matters:** Taken out of their folder, these files look like a real approval: a simulation presented as real.

**7. "Every step matched the prediction" is overstated, and claim C10 doesn't check it**
- **Where (seam):** `controlled-failure/README.md:42` and `packet/04-plan.md:32`, against `controlled-failure/PREDICTION.md:14, 23-28` and `final/claims.py:32-34, 136-137`.
- **Evidence:**
  - Step 3b (terminal plus the right name, refused on A1a alone) isn't in the prediction.
  - The prediction's sandbox location (`controlled-failure/sandbox/`) became `tempfile.mkdtemp` (`controlled_failure.py:40`) without a note.
  - C10 compares `outcome.json`, which the script itself rewrites, with values typed into `claims.py` after the run. It never reads `PREDICTION.md`.
- **Why it matters:** C10 only shows the script agrees with itself, not that the outcome matched what was predicted.

**8. Today's live fetch is called "supervised", but nobody watched it**
- **Where (seam):** `STRANGER-RUN.md:61` ("the supervised one at 15:04") and `CONTRACT.md:8`, against `packet/07-evidence.md:59` ("Varnika observed no run"), `05-gates.md:10` (G3) and `jobs/runs/2026-12-20T200432Z.md:8`.
- **Why it matters:** An unobserved network action that had no per-fetch approval is described as supervised. This is a separate instance from 09's P2.

**9. A committed record still contains the macOS username and home path, and the data boundary doesn't list it**
- **Where (seam):** `runs/2026-12-20T200432Z/apply-2026-12-20T201517Z.json:3,5` (`/Users/varnikam/…`) against `packet/02-data-boundary.md:20, 25`.
- **Evidence:** `FINDINGS.md:70` hides it as `<her user name>`, and `tests/test_no_absolute_paths.py:3` calls the username a privacy matter. Yet the file is kept, and `02:10` says it stays in git history for good once pushed.

**10. Small count and reference mismatches**
- `packet/10:35` says "wrote the 18 final tests failing first". `README.md:58`, `04:30` and commit `cb5c26d6` say 17; the 18th test (`test_final.py:251`) came after the F3 bug (`FRICTIONAL.md:36`).
- `packet/08:56` gives 122 + 16 + 18 = 156 tests; the README says 158 (the 2 F9 tests are missing).
- `final/gate.py:10` cites `FINAL-CHANGES.md`, which doesn't exist.

## What I checked and found sound
- **Commit order:** contract, plan and prediction (`0a8bdcdd`), then failing tests, then `final/`, then the fetch. Amendment 1 (15:05:25) came before the first label (15:05:33).
- **Gate refusals:** A1a refuses forged and edited decision files, and the 3a/3b evidence matches the code. A2–A9 follow APPROVAL.md. Seeded runs can't write to `approved/`. A refused apply writes no list, and apply records aren't overwritten.
- **Trail basics:** it imports only the standard library, and T1 and T5 recompute their hashes themselves.
- **Test count:** 158 = 138 copied + 18 + 2. I checked this against the `def test_` count and `COPIED.json`.
- **Labels:** 17 label files, all accepted, about USD 0.80, all marked as model output.
- **Refused 15:15 run:** the evidence matches `state/gate-log.jsonl`. The F8 timing is consistent.
- **Claims check:** `claims-check.json` passes 15 of 15.
- **Authorship:** labelling is clear throughout. Varnika's sections are left empty rather than filled in for her.

## On 09's predictions
- **P1 holds:** `POLICY.md:3` says everything goes through `agent/tools.py`. It doesn't cover `final/` or `js5/` writes, or the `claude -p` calls.
- **P2 holds;** finding 8 adds a second instance.
- **P3:** right that the redraw wasn't peeking. But the size problem is worse than predicted: the H2 line can't fail at all (finding 5).
- **Not predicted:** findings 1–4, 6 and 7.