# Artifact

*Packet document 8 of 10 (Chapter 15). What was built and what it has produced so far. Drafted by Claude Code on 2026-12-18 from the repository. How to run everything from a fresh clone is in the [README](../README.md#running-it-from-a-fresh-clone).*

## What was built

| Part | Files | Built |
|---|---|---|
| The agent loop | [agent.py](../agent.py), [proposal.py](../proposal.py), and the reused JS2–JS4 modules it calls: [job_filter.py](../job_filter.py), [postings.py](../postings.py), [claims.py](../claims.py), [fingerprint.py](../fingerprint.py), with [rules/](../rules/) ([REUSE-MAP.md](../REUSE-MAP.md)) | 2026-12-17 |
| The network policy and the liveness check | [policy.py](../policy.py), [liveness.py](../liveness.py). Only the network half of `policy.py` is used; its file read and write class is not (audit F7) | 2026-12-16 |
| The review card and the gate | [review_card.py](../review_card.py), [gate.py](../gate.py), [reasons.py](../reasons.py), [pause.py](../pause.py), [gate_cli.py](../gate_cli.py) | 2026-12-16, amended 2026-12-17 and 2026-12-18 |
| The local review page | [server.py](../server.py), [app.py](../app.py), [pages.py](../pages.py) | 2026-12-17; browser form fix 2026-12-18 |
| The evaluation | [evaluation/](../evaluation/): the pool, the draw, the labeling page, the seal, `evaluate.py`, the failure cases D1–D5, the rewording tests | 2026-12-17 and 2026-12-18; corrected denominators and the re-read of saved results, 2026-12-19 (audit F9) |
| The tests | [tests/](../tests/): my G01–G10 and Y01–Y03, and 205 tests written by Claude Code (218 in all on 2026-12-19); [wrong_versions.py](../wrong_versions.py) (109 planted wrong versions) | 2026-12-16 to 2026-12-19 |
| The reuse check | [check_reuse.py](../check_reuse.py), [reuse/](../reuse/), [REUSE-MAP.md](../REUSE-MAP.md) | 2026-12-18; partial-clone detection fixed 2026-12-19 (found by the stranger-run preflight) |
| The controlled failure's check | [independent_check.py](../independent_check.py) | 2026-12-18 |
| The independent review's runner | [review/](../review/) | 2026-12-19 |
| The verification tools | [verification/](../verification/): the recorder, the link checker, the browser scripts as they ran, the stranger-run preflight scripts and the demo rehearsal | 2026-12-19 (the browser scripts ran on 2026-12-18 and 2026-12-19) |

The system is Python 3 standard library only. It runs on Python 3.9 and 3.13.

## What it has produced

- **Offline (SIMULATED) runs only.** Every run so far used the saved listings in [fixtures/listings/](../fixtures/listings/) or synthetic test data. Nothing has run against the live boards, and no real decision has been made at the gate.
- **Saved results** ([evaluation/results/](../evaluation/results/)): the development and JS5 results before and after the tuning, the rewording results, the one-time held-out results, the D1–D5 report, and the re-read of the held-out counts with corrected denominators. Also the controlled-failure records ([simulated/](../simulated/)), the independent review ([review/](../review/)), and the saved verification runs ([verification/results/](../verification/results/)).
- **The evaluation sample:** drawn, labeled and sealed ([README, my steps](../README.md#the-draw-the-labels-and-the-seal-my-steps)), unsealed after the tuning, and evaluated once on 2026-12-19 at 04:52 UTC.

The observed results and their commands are in [evidence.md](evidence.md).
