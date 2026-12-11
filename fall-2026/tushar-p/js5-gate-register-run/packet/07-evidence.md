> Drafted by Claude Code on 2026-12-09; reviewed and accepted by Tushar Patel on 2026-12-10.

# 07 Evidence

The claim-by-claim map is [CLAIM-EVIDENCE.md](../CLAIM-EVIDENCE.md). This page lists the commands and the kind of each observation.

| Kind | What | Command | Record |
|---|---|---|---|
| Deterministic fixture output | 24 controlled cases, 3 integration tests, saved-data challenges (first attempt) | `.venv/bin/python -m agent.gate.evaluate run` | [evaluation/RESULTS.md](../evaluation/RESULTS.md), `evaluation/results.json` |
| Deterministic fixture output | Controlled failure: G5 vs the independent check vs frozen labels | `.venv/bin/python -m agent.gate.evaluate controlled-failure` | [evidence/controlled-failure/](../evidence/controlled-failure/CONTROLLED-FAILURE.md) |
| Deterministic fixture output | Recovery run | `.venv/bin/python -m agent.gate.recovery run` | [evidence/recovery/RECOVERY.md](../evidence/recovery/RECOVERY.md) |
| Test suite | 55, then 85, then 97 tests, offline | `.venv/bin/python -m pytest -v -p no:cacheprovider` | [phase B](../evidence/test-runs/js5-phase-b-suite.txt), [recovery](../evidence/test-runs/js5-recovery-suite.txt), [post-review](../evidence/test-runs/js5-post-review-suite.txt) |
| Human observation | One live review, `later` | `propose` and `review` pasted together in Tushar's Terminal; lines reconstructed from the packet ([LIVE-RUN.md, Commands](../evidence/live-run/LIVE-RUN.md#commands)) | [evidence/live-run/LIVE-RUN.md](../evidence/live-run/LIVE-RUN.md) |
| External product behavior (saved) | Greenhouse and Ashby responses from 2026-12-04, including the 404s | JS4 run `run-20261204T175113Z-77684b` | [JS4 RESULTS §3](../../js4-plan-evidence-memory/RESULTS.md#3-two-day-diff-2026-11-22-import-vs-2026-12-04-live) |
| Code inspection | Network block, G5 independence, location rule | — | `agent/gate/__main__.py`, `tests/test_claude_gate.py`, `agent/gate/location.py` |
| Model output | **None in JS5.** No Claude API call is made at runtime ([README.md](../README.md), toolchain table). Claude Code wrote the code and tests ([SOURCES.md](../SOURCES.md)) | — | — |
| Deterministic fixture and saved-data output, post-freeze | After the review: keyword-only cases, all 955 live day-2 postings assessed, 12 new tests, the 24 cases rerun in a fresh workspace | `evidence/post-review/` scripts and `propose` lines | [evidence/post-review/RESULTS.md](../evidence/post-review/RESULTS.md) |

**Re-observed by Claude Code on 2026-12-09, not saved as files:**

- 85 tests passed.
- `build-hash` = `e1b5834d…` (62 files).
- The live packet fingerprint recomputed to `da676ddd…`.

**Live outcome.** Live approval not completed; the gate did not accept APPROVE with a mismatched value (`f724adeb…`, the Stripe source-file hash), recorded LATER. No second attempt.

**Brief → evidence.** The brief's success condition ([01](01-brief.md)) needs one approved file. None exists. The evidence supports "the gate refused to write without an exact yes". It does not support "the shortlist was approved" ([CLAIM-EVIDENCE rows 25, 28](../CLAIM-EVIDENCE.md#the-live-run-2026-12-09)).
