# Commands and observed results by evidence type

**Date:** December 18, 2026

Facts only. Each entry gives the command that was actually run (or the documented
configuration), the observed result, the date and the committed record. Commands
were run from the `final-project` folder. Where the exact command is not recorded,
this file says so instead of reconstructing it.

Placeholders: `<DATA>` is the private data folder outside the repository (slim
extract, selection files, run folders, evaluation results, pre-flight record);
`<NOTES>` is the author's private notes folder (label files). Neither is in the
repository.

The five evaluation and replay runs (SMOKE-LIVE, DEV-1, HELDOUT-1, FAILCASES-1,
RECOVERY-1) were started by Claude Code with short Python scripts in its session
scratch folder. Those scripts were not committed; their configurations are given
below as they were run.

## A. Code inspection and tests

| Command | Observed result | Date | Record |
|---|---|---|---|
| `python3 -m unittest discover -s tests` | `Ran 204 tests`, `OK` (frozen implementation and later documentation commits, before the post-freeze fix) | December 17, 2026 | README.md history (`ce9c79b8`, `e1f54967`); STRANGER-RUN.md section 3 (204/204 on the participant's Mac) |
| `python3 -m unittest discover -s tests` with `tests/test_conflict_release.py` added, before the fix | `Ran 219 tests`, `FAILED (failures=10)`; the original 204 tests passed | December 18, 2026 | evaluation/POST-FREEZE-CHANGES.md; commit `275c5668` |
| `python3 -m unittest discover -s tests` after the fix | `Ran 219 tests`, `OK` (Python 3.12.2) | December 18, 2026 | evaluation/POST-FREEZE-CHANGES.md; commit `64d45abb` |
| `/usr/bin/python3 -m unittest discover -s tests` | `Ran 219 tests`, `OK` (Python 3.9.6) | December 18, 2026 | SOURCES.md section 3 |
| `python3 -m unittest discover -s tests -p "test_symlink_writes.py" -v`, in a `git archive` copy of commit `320cb417` (before the symlink fix) | 5 tests: 4 failed, 1 passed | December 18, 2026 (re-run of the original red state) | EVIDENCE.md claim 4; commits `320cb417`, `2d6b9f38` |
| `python3 -m unittest discover -s tests -p "test_gates.py"`, in `git archive` copies of commits `ed737834` and `183485ab` | `ed737834`: 19 tests, 19 failures; `183485ab`: 19 tests, `OK` | December 18, 2026 (re-run) | FRICTIONAL.md (December 16 entry) |

Code inspection without a committed command:

- Frozen-file hash check: before HELDOUT-1, FAILCASES-1 and RECOVERY-1, an inline
  Python script in the Claude Code session compared the 14 SHA-256 values in
  evaluation/IMPLEMENTATION-FREEZE.md with the files; no mismatches. The script is
  not committed. Record: evaluation/HELDOUT-1-RESULTS.md, evaluation/FAILURE-CASES.md.
- README agentic-element map: an inline Python script imported each module and
  confirmed every named file, function, class and constant exists (December 18).
  Not committed. Record: README.md, "Where each agentic element lives".
- Commit references, record counts and hashes in EVIDENCE.md, AUDIT-NOTE.md,
  FRICTIONAL.md, TRANSFER-REFLECTION.md and SOURCES.md were checked with `git log`,
  `git show`, `shasum -a 256` and inline Python in the Claude Code session
  (December 18). The individual commands are not recorded in the repository.

## B. Fixture output (SEEDED replay, FIXTURE responses, no model call)

### README demo (DEMO-1)

- **Command:** the `bash` block in README.md section 5 (it runs `loop.run` with
  `mode: "replay"` on `fixtures/synthetic/`), then
  `python3 -m agent.review_cli --run-dir "$DEMO/DEMO-1"` (section 6).
- **Observed** (December 18, 2026, in a new temporary folder): stop reason
  `all_processed`; 12 inputs processed; referred 002, 003, 004, 005, 007, 009,
  011, 012; blocked 002 and 003; one conflict, SYN-NSG-0001 (inputs 002 and 003);
  `8 pending proposal(s)`. Opening DEMO-1-002 and giving a blank decision printed
  `No decision recorded.`; no receipt was saved.
- **Record:** README.md sections 5 and 6; STRANGER-RUN.md section 4 (the same
  result on the participant's Mac).

### FAILCASES-1

- **Command:** session script (not committed) calling `loop.run` with
  `run_id: "FAILCASES-1"`, `runs_root: <DATA>/runs`, `mode: "replay"` and the
  `fixtures/synthetic/` inputs, slim file, responses and seeded expectations with
  the SHA-256 values from `fixtures/synthetic/manifest.json`.
- **Observed** (stopped 2026-12-17T23:28:13Z): `all_processed`, 12 of 12;
  14 replay model calls (010 and 011 retried once), 18 retrieval queries;
  referred 002, 003, 004, 005, 007, 009, 011, 012; blocked 002 and 003; four of
  the five deliberate failure cases caught (case 4, occupation mismatch, was not).
- **Record:** evaluation/FAILURE-CASES.md.

### RECOVERY-1

- **Command:** the FAILCASES-1 session script with `run_id: "RECOVERY-1"` and
  `fixtures/synthetic-recovery/` (not committed).
- **Observed** (stopped 2026-12-17T23:45:29Z): `all_processed`, 2 of 2; both
  inputs passed the independent check as `match`; no conflicts, no referrals,
  nothing blocked; 2 replay model calls, 4 retrieval queries.
- **Record:** evaluation/FAILURE-CASES.md ("Recovered", "RECOVERY-1 hashes").

## C. Model output (live `claude -p`)

These runs require the Claude Code CLI 2.1.308, the owner's explicit `--live`
go-ahead, the private PASS pre-flight record (run `20261217T031005Z`, summary
SHA-256 `7ec4d157b4e68864c96952f93cefeb9a4394858fbbb83473aa4485fad7c4a09c`) and,
for DEV-1 and HELDOUT-1, the private slim extract and selection files. They cannot
be rerun from the repository.

### SMOKE-LIVE-20261217T214845Z

- **Command:** session script (not committed) calling `loop.run` with
  `mode: "live"`, `live: True`, `runs_root: <DATA>/runs`, the `fixtures/synthetic/`
  inputs and slim file with seeded expectations, the pre-flight summary path and
  SHA-256 above, and `limits: {"employers_per_run": 5}`.
- **Observed** (2026-12-17, 21:48:45 to 21:49:01 UTC): `budget_exhausted` after
  5 inputs (the configured limit); 5 model calls, 9 retrieval queries; all
  independent checks passed; no referrals.
- **Record:** evaluation/SMOKE-LIVE-RESULTS.md.

### DEV-1

- **Command:** session script (not committed) calling `loop.run` with
  `run_id: "DEV-1"`, `mode: "live"`, `live: True`, `runs_root: <DATA>/runs`,
  `inputs_path: <DATA>/selection/dev.csv` with `dev_sha256` and
  `slim_path: <DATA>/slim/lca_fy2026_slim.csv` with `slim_sha256` from
  `config/manifest.json`, and the pre-flight summary path and SHA-256 above. No
  `limits` override (PLAN.md section 3 defaults).
- **Scoring command:**
  `python3 -m evaluation.score --run-dir <DATA>/runs/DEV-1 --inputs <DATA>/selection/dev.csv --labels <NOTES>/labels-split/labels_dev.csv --labels-sha256 ab5da53f4b92299bc849697776c0785c652b3c14b9317789d1b36279fe3f466f --results-root <DATA>/evaluation-results`
- **Observed** (model calls 2026-12-17, 21:54:10 to 21:56:26 UTC):
  `all_processed`, 20 of 20; 20 model calls, 20 retrieval queries, 146.6 s; P1
  15/20, P2 0.
- **Record:** evaluation/DEV-1-RESULTS.md.

### HELDOUT-1 (run once)

- **Command:** the DEV-1 session script with `run_id: "HELDOUT-1"`,
  `<DATA>/selection/heldout.csv` and `heldout_sha256` (not committed). Before the
  run, the 14 frozen file hashes, the slim and `heldout.csv` hashes, the pre-flight
  record and `claude --version` were checked.
- **Scoring command (run once):**
  `python3 -m evaluation.score --run-dir <DATA>/runs/HELDOUT-1 --inputs <DATA>/selection/heldout.csv --labels <NOTES>/labels-split/labels_heldout.csv --labels-sha256 43f6a7867aeb5ee7699f4a6d3198c98b1cbed5ab528d80014827e4a1a5e51a48 --results-root <DATA>/evaluation-results`
- **Observed** (model calls 2026-12-17, 22:18:35 to 22:23:27 UTC):
  `all_processed`, 40 of 40; 40 model calls, 40 retrieval queries, 303.4 s; P1
  31/40, P2 1, occupation errors 1, P3 10; `score.json` SHA-256
  `e3a65880dddf069ea97b04ed18d3d274ae26a09574c9f5a9caaa1e53ed6114bb`.
- **Record:** evaluation/HELDOUT-1-RESULTS.md; error analysis in EVIDENCE.md
  section 5.

## D. Human observation

| What was observed or decided | By whom | How | Record |
|---|---|---|---|
| APPROVE on HELDOUT-1-017 (2026-12-17T22:51:15Z), DEFER on HELDOUT-1-022 (22:54:20Z), REFUSE on HELDOUT-1-031 (22:56:03Z) | Swathi | `agent/review_cli.py` (review CLI), after reading each full proposal and typing the full fingerprint; the exact commands typed are not recorded | evaluation/GATE-DECISIONS.md (receipts with `decision_source: "human"`) |
| REFUSE on FAILCASES-1-002 (2026-12-17T23:31:06Z), receipt `e67caeb58f6f4e01bd552fe899f61d89` | Swathi | review CLI; exact command not recorded | evaluation/FAILURE-CASES.md |
| Both RECOVERY-1 evidence files cite only their own legal entity's filings | Swathi | opened the files in the Terminal; exact command not recorded | evaluation/FAILURE-CASES.md ("Recovered") |
| Fresh clone, 204/204 tests (0.494 s), the README demo with the expected results, and a REFUSE on DEMO-1-002 (2026-12-18T17:12:51Z, receipt `bf815d5f29ba4628a8c6736be5192e41`) | Sachin Baraddi Dae, on his own Mac | the README instructions (commit `e1f54967`); Terminal output and feedback shared with Swathi | STRANGER-RUN.md |
| Personal checks: keep-list column choice, two posting links opened, label-split hashes compared, SPLIT-FREEZE commit time compared with the TA's message, review of reported results before each commit | Swathi | stated by Swathi; commands not recorded | EVIDENCE.md section 4 |
