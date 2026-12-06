# Job-Search Agent 5 — The Gate, the Register, and the Supervised Run

An approval gate, an AI-use register and a supervised run for the job-search agent built in JS1–JS4. The gate reviews the agent's November 28, 2026 shortlist offline; JS5 makes no live network request.

## Language and toolchain

- **Language:** Python 3, standard library only (no third-party packages). `agent/js3/rule.py` imports a `persona` module only inside a function nothing in JS5 calls; that module is not in JS5 (ACTION-SURFACE.md).
- **Python:** 3.12.2 (all saved test runs).
- **Test runner:** `unittest` from the standard library.
- **Version control:** git 2.54.0 (Apple Git-157), on macOS 26.7.3.
- **Assistants:** Claude Code (Opus 5.5) and Claude Chat; see SOURCES.md.

## Commands

From the repository root:

```bash
cd fall-2026/swathi-e/js5-gate-register-run
```

Run the full suite (144 tests, offline; `tests/_support.py` blocks network access):

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests
```

The same, listing each test:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests -v
```

Saved test logs are in `evidence/test-runs/` (home path replaced with `~`).

**Local-file dependency (review finding 8):** `test_evaluation_set.Case12DescriptionTests` reads the November 28 raw Stripe listing from the JS4 folder (`js4-plan-evidence-memory/evidence/live-raw/`), which is local only and never committed (REGISTER.md section 1). Where that file is absent, on another machine or after the planned December 28, 2026 deletion, the test skips, and the run reports it as skipped rather than passed. All saved runs above were made with the file present.

The C5 and C7b scripts (`evidence/runs/*/run.py`) each ran once and refuse to overwrite their own folders. They are not commands to re-run; PACKET.md describes the C5 reproduction in a separate worktree.

## What ran

| When (2026) | Step | What ran | Result | Commit | Record |
|---|---|---|---|---|---|
| Dec 3, 22:57 UTC | C3b red | full suite against gate stubs | 95 tests: 12 pass, 83 `NotImplementedError` | `aed97bf7` | `evidence/test-runs/C3b-red-run.txt` |
| Dec 3, 23:17 UTC | C4 red run 2 | full suite after the decision tests, before gate code | 123 tests, failing before the gate code (errors=117 in unittest's count) | `69cc4f1c` | `evidence/test-runs/C4-red-run-2.txt` |
| Dec 4, 00:16 UTC | C4 green | full suite after the gate code | 130/130 pass | `69cc4f1c` | `evidence/test-runs/C4-green-run.txt` |
| Dec 4, 00:47 UTC | C5 | controlled failure, real clock, SEEDED posting 9000003, run once | filter shortlisted it; gate REFUSED; owner review recorded | `044593d8` | `evidence/runs/c5-controlled-failure/` |
| Dec 4, 21:25 UTC | C7b | gate demonstration on the November 28 proposal, run once | simulated-clock approval; F1 and F2 refused; real-clock DEFER | `72f6000a` | `evidence/runs/c7-gate-demonstration/` |
| Dec 4, 21:53 UTC | Review | independent review in a fresh Claude Code session (read-only, offline; one in-memory probe) | 10 findings | `c59b1b64` | `evidence/review/REVIEW-2026-12-04.md` |
| Dec 6, 02:32 UTC (Dec 5 ET) | C9 red | full suite with the new run-record tests | 140 tests: 7 failures, 2 errors, all new | `4269d560` | `evidence/test-runs/C9-red-run.txt` |
| Dec 6, 02:33 UTC (Dec 5 ET) | C9 green | full suite after the gate change | 140/140 pass | `9886fccb` | `evidence/test-runs/C9-green-run.txt` |
| Dec 6, 02:38 UTC (Dec 5 ET) | C9b red | full suite with missing-source and required-run-record tests | 144 tests: 4 failures, all new | `173c22f0` | `evidence/test-runs/C9b-red-run.txt` |
| Dec 6, 02:42 UTC (Dec 5 ET) | C9b green | full suite after the gate change and run-record-only test call updates | 144/144 pass | `dc30f6a6` | `evidence/test-runs/C9b-green-run.txt` |

Exact run times are in each log's header. **Network:** JS5 made no live request. The only live GET requests behind this work were JS4's single November 28 run (8 requests to `boards-api.greenhouse.io`; ACTION-SURFACE.md).

## What I found when I tried to fool my own agent (results)

The predictions for F1 and F2 remain as written in [APPROVAL.md](APPROVAL.md) section 5.1, before the gate was built. These are the observed results.

- **F1, one posting changed:** the C7b demonstration changed the title of Stripe 8128744. The fingerprint changed. Reusing the old approval was REFUSED (`fingerprint_mismatch`), and the changed proposal itself was REFUSED (`field_mismatch`). Evidence: [evidence/runs/c7-gate-demonstration/report.md](evidence/runs/c7-gate-demonstration/report.md), commit `72f6000a`.
- **F2, a simulated-clock approval used under the real clock:** REFUSED (`clock_mismatch`). Evidence: [evidence/runs/c7-gate-demonstration/report.md](evidence/runs/c7-gate-demonstration/report.md), commit `72f6000a`.
- **R6 restriction-phrase miss** (found December 2, [APPROVAL.md](APPROVAL.md) section 5.3): in the C5 controlled failure, the unchanged JS4 filter shortlisted the SEEDED restriction-only posting 9000003 with score 8, and the gate REFUSED it (`authorization_restriction`). Evidence: [evidence/runs/c5-controlled-failure/report.md](evidence/runs/c5-controlled-failure/report.md), commit `044593d8`.
- **What the independent reviewer found that I had missed:** altered source timestamps and K2/K3 values let stale data be approved under the real clock (review finding 1). It was fixed test-first in C9 and C9b (commits `4269d560`, `9886fccb`, `173c22f0`, `dc30f6a6`). Account: [AUDIT-NOTE.md](AUDIT-NOTE.md) Part 3; review: [evidence/review/REVIEW-2026-12-04.md](evidence/review/REVIEW-2026-12-04.md).

## Packet documents

[PACKET.md](PACKET.md) indexes the ten Chapter 15 documents:

1. Brief: [BRIEF.md](BRIEF.md)
2. Data-boundary: [REGISTER.md](REGISTER.md) section 1
3. Action-surface map: [ACTION-SURFACE.md](ACTION-SURFACE.md)
4. Plan: [JS4 PLAN.md](https://github.com/BESWATHI/info-7375-prompt-engineering-for-generative-ai/blob/07bf7f9a75a7af3095df42b7bf2f8b67fe0f9e7f/fall-2026/swathi-e/js4-plan-evidence-memory/PLAN.md) and the JS5 steps in PACKET.md
5. Gates: [APPROVAL.md](APPROVAL.md)
6. Pre-mortem: [PREMORTEM.md](PREMORTEM.md)
7. Evidence: [CLAIM-EVIDENCE.md](CLAIM-EVIDENCE.md), [evidence/runs/](evidence/runs/), [evidence/test-runs/](evidence/test-runs/)
8. Artifact: [evidence/runs/c7-gate-demonstration/proposal.json](evidence/runs/c7-gate-demonstration/proposal.json) and [evidence/runs/c5-controlled-failure/](evidence/runs/c5-controlled-failure/)
9. Audit note: [AUDIT-NOTE.md](AUDIT-NOTE.md) and [evidence/review/REVIEW-2026-12-04.md](evidence/review/REVIEW-2026-12-04.md)
10. Transfer reflection: [TRANSFER-REFLECTION.md](TRANSFER-REFLECTION.md)

Also: [PROVENANCE.md](PROVENANCE.md) (files reused from JS4) and [SOURCES.md](SOURCES.md) (contributions).

## Implementation choices (2026-12-03)

APPROVAL.md (commit `9bbce585`) was silent or ambiguous on the fourteen points below, which surfaced while the gate tests were written (step C3b). Claude Chat suggested defaults 1-13, which I approved. Decision 14 is my own.

1. **Owner:** the only approver is `Swathi (project owner)`.
2. **Oldest relevant source:** both board listings of the run count as relevant sources for the 48-hour data-age limit.
3. **Boundaries:** an approval is expired at exactly 24 hours; data exactly 48 hours old is still valid.
4. **Outcome names:** use after 24 hours -> `EXPIRED`; a non-owner approver or missing information -> `REFUSE`; new 404 evidence -> `REFUSE`; after revocation -> `REVOKED`; data over 48 hours old at use -> `DEFER`.
5. **Phrase evidence:** section 5.5 phrase evidence is saved into the run record before the raw files are deleted; a proposed posting with no phrase evidence -> `DEFER`.
6. **Phrase matching:** case-insensitive, on the description's plain text, with whitespace collapsed and curly quotes normalised.
7. **Employer:** taken from the board name (`databricks` -> Databricks, `stripe` -> Stripe).
8. **Offer phrase only:** neither refused nor escalated; the phrase is recorded as evidence.
9. **Order:** by board name, then numeric posting ID, ascending.
10. **Revocation:** only the owner can revoke; anyone else -> `REFUSE`.
11. **Escalation response:** records the reviewer's role, the date, a summary and the decision.
12. **PAUSED file:** in the JS5 folder root; status `started` when not paused.
13. **Audit log:** JSON lines; `expiry` is null on non-approval events.
14. **Independent field check:** the gate independently checks posting ID, board, title, location, score and R1-R7 against the saved run record; any mismatch -> `REFUSE`. The fingerprint separately protects the exact proposal after approval.

## Test changes after the red run

One test written before the gate code was changed after the C4 red run. Only its setup changed.

- **Test:** `tests/test_approval_lifecycle.py`, `PendingTests.test_approving_another_proposal_leaves_this_one_pending` (APPROVAL.md 3.3: approving another proposal does not approve the pending one).
- **Reason:** the original setup (C3b) made the "other" proposal by appending " (other run)" to the recorded title of posting 8128744. Decision 14, made after C3b, correctly refuses any proposal whose title differs from the saved run record, so that setup could no longer produce an approval.
- **Change:** the other proposal is now built, unaltered, from a different valid SEEDED run record (`no_phrase_control` from `fixtures/authorization_seeded.json`, a different run_id) and approved at its own fixture time plus one hour. The import line gained the SEEDED helpers it needs. The test's purpose and both assertions are unchanged, and no other existing test was changed (at C4; see the Dec 5 subsection below).

Decision 11 had no test in C4's first pass. Its tests were added afterwards, before its gate code, in a new file `tests/test_decision11.py`; they failed (missing functions) and then passed after the implementation.

### Dec 5, 2026 (C9b, review finding 1)

**Reason:** check_use and proposal_status now require the run record (review finding 1, expected value 7); assertions unchanged.

**Change:** each call below gained only the argument `run_record=self.record` (or `run_record=record` where the test builds its own record in a local variable). No assertion, expected result or setup changed. Line numbers are in the changed files.

- `tests/test_approval_lifecycle.py`: `check_use` at lines 123, 127, 148, 149, 162, 177, 186, 195, 202, 266; `proposal_status` at lines 85, 115, 172, 216, 223, 254, 272.
- `tests/test_decisions.py`: `check_use` at lines 65, 74 and 75 (`run_record=record`), 85, 105, 111, 116, 222.
- `tests/test_decision11.py`: `proposal_status` at lines 67, 79.

**Committed run scripts:** `evidence/runs/c5-controlled-failure/run.py` and `evidence/runs/c7-gate-demonstration/run.py` reflect the gate at their own commits (`044593d8` and `72f6000a`) and are not re-run. They call `proposal_status` or `check_use` without a run record, so they would not run unchanged against the current gate.
