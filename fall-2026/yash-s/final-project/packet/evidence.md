# Evidence

*Packet document 7 of 10 (Chapter 15). Exact commands and observed results, separated by kind: code inspection, fixture output, model output and human observation. Drafted by Claude Code on 2026-12-18 from runs made that day; it is updated as later steps run. Commands are run from the `final-project` folder. "Printed" means the result was printed and not saved to a file.*

## 1. Code inspection

| Check | Command | Observed on 2026-12-18 | Saved? |
|---|---|---|---|
| Reuse: every copy equals its source, every adaptation equals its source plus its recorded diff, every source hash matches git history | `python3 -B check_reuse.py --strict` | 44 passed, 0 failed, 0 skipped | Printed |
| Static checks inside the suite: no sending, login or model API; network calls only in `liveness.py`; only the review page decides or revokes; record files opened create-only | Part of the test suite below ([tests/test_gate_regressions.py](../tests/test_gate_regressions.py)) | Pass | Printed |
| Privacy: no real personal data in the folder | A grep of the folder for my e-mail address, my home-directory path and my machine's user name | 0 matches | Printed |

## 2. Fixture output (SYNTHETIC, HISTORICAL or SIMULATED data; no network)

| Check | Command | Observed on 2026-12-18 | Saved? |
|---|---|---|---|
| The test suite, network blocked | `python3 -B -m unittest discover -s tests` | 212 tests, OK, on Python 3.9.6 and 3.13.5 (2026-12-18). In a sparse clone without the JS folders: 204 run, 8 skipped (2026-12-18). Again with the tuned patterns: 212 OK on both. On 2026-12-19, after the card-page fix and its regression test: 213 OK on both | Printed |
| Planted wrong versions | `python3 -B wrong_versions.py` | 107 of 107 caught, each by at least one failed assertion; 1 of 1 known gap still open (GAP15); 0 blocked network attempts; exit 0. Again with the tuned patterns (`04610dd0`): the same result | Printed |
| Deliberate failure cases D1–D5 ([EVALUATION-DESIGN.md §4](../evaluation/EVALUATION-DESIGN.md)) | `python3 -B evaluation/failure_cases.py` | D1–D4 met. D5: all three postings skipped with a reason and evidence; whether each reason explains why keyword overlap is insufficient is my judgment, recorded below. None of the 26 postings used is in the evaluation pool. Three runs (Python 3.9.6 and 3.13.5) gave identical results | [failure-cases-20261218T070659Z.json](../evaluation/results/failure-cases-20261218T070659Z.json) |
| The 10 new development cases (HISTORICAL postings; my finalized labels, `bb84b5d1`) | `python3 -B evaluation/evaluate.py --set dev` | Before the tuning and after it: 10 of 10 agree. All 10 are labeled drop and all 10 were skipped; misses 0 of 0 labeled keep; wrong keeps 0; reasons with evidence 10 of 10. With no keep label, this set cannot show a miss | Before: [dev-20261219T041720Z.json](../evaluation/results/dev-20261219T041720Z.json); after: [dev-20261219T044217Z.json](../evaluation/results/dev-20261219T044217Z.json) |
| JS5's 53 development cases (a regression check, not new evidence) | `python3 -B evaluation/evaluate.py --set js5` | Before the tuning and after it: 53 of 53 agree; misses 0 of 17 labeled keep; wrong keeps 0 of 17 proposed; reasons with evidence 53 of 53 | Before: [js5-20261219T041721Z.json](../evaluation/results/js5-20261219T041721Z.json); after: [js5-20261219T044218Z.json](../evaluation/results/js5-20261219T044218Z.json) |
| The development rewording variants RD01–RD10 (a SYNTHETIC base posting; my expected outcomes, `23729089`) | `python3 -B evaluation/rewording.py run --split dev` | Before the tuning: 3 of 10 agree (RD06, RD07, RD10). RD01–RD04 and RD09 expected escalate and got none; RD05 expected skip and got none; RD08 expected skip and got escalate. After the tuning (`04610dd0`): 10 of 10; the changed variants are exactly RD01–RD05, RD08 and RD09 | Before: [rewording-dev-20261219T041721Z.json](../evaluation/results/rewording-dev-20261219T041721Z.json); after: [rewording-dev-20261219T044218Z.json](../evaluation/results/rewording-dev-20261219T044218Z.json) |
| The tuning's effect on real postings outside the pool | `python3 -B evaluation/js5_agreement.py` | Before the tuning and after it: 1,090 of 1,090 removed postings get the same outcome as the JS5 agent; 0 pool postings classified | Printed |
| **The 30 held-out cases, once** (HISTORICAL postings; an ENRICHED sample, [§3.2](../evaluation/EVALUATION-DESIGN.md); my labels, sealed in `20cccf28`, unsealed in `113243cf`) | `python3 -B evaluation/evaluate.py --set heldout` | **21 of 30 agree.** Misses 0: no case is labeled keep, so a miss could not occur. Wrong keeps 2 of 8 proposed (B-19, B-29). Reasons with evidence 30 of 30. Label → outcome: drop → skip 21, drop → propose 2, needs_advice → propose 6, needs_advice → skip 1 (B-28); the agent escalated none. **By stratum (the main result):** S1 0 of 8 (all eight were JS5 proposals); S2 15 of 16; S3 6 of 6. The file lists each disagreement with the agent's reason and mine | [heldout.json](../evaluation/results/heldout.json) |
| **My 10 held-out rewording variants, once** (a SYNTHETIC base posting; sealed in `1f582733`, unsealed in `113243cf`) | `python3 -B evaluation/rewording.py run --split heldout` | JS5's patterns: 2 of 10 agree. The tuned patterns: **3 of 10**. Only RH08 changed (export control, expected skip: escalate → skip). Still wrong: RH01 and RH02 (no sponsorship; expected escalate, got none), RH03 and RH04 (citizenship required; expected skip, got none), RH06 and RH07 (clearance eligibility; expected escalate, got none), RH09 (export control; expected escalate, got none) | [rewording-heldout.json](../evaluation/results/rewording-heldout.json) |
| The evaluation pool | `python3 -B evaluation/build_pool.py` | 1,622 postings, 1,090 removed, 532 left: S1 8, S2 187, S3 337 | Printed |
| One offline run of the agent (SIMULATED), in a scratch copy of the folder | `python3 -B agent.py --offline --run-id cf-1` | 76 evaluated: 36 proposed (10 in batch 1, 26 deferred by the attention budget), 39 skipped, 1 escalated; nothing approved | Printed |
| **The controlled failure** ([pre-mortem.md, Results](pre-mortem.md#results)), in this folder, SIMULATED, 2026-12-19 05:16 UTC | The procedure in [pre-mortem.md](pre-mortem.md); `independent_check.py snapshot` and `check` | The approval was refused with `card_changed`. The independent check exited 1 (the raw file's SHA-256 no longer matched the one in the card shown), and 0 after the raw file was restored; the card hash was the same before and after; no decision or shortlist file was written by the refused approval. My recovery decision: `needs_advice` (05:30 UTC), [decisions/prop-cf-1/1.json](../simulated/decisions/prop-cf-1/1.json), bound to the same card hash; no shortlist file | [transcript.txt](../simulated/controlled-failure/transcript.txt), [check-after-trigger.json](../simulated/controlled-failure/check-after-trigger.json), [check-after-restore.json](../simulated/controlled-failure/check-after-restore.json), [gate-log.jsonl](../simulated/logs/gate-log.jsonl) |
| The review page's forms in a real browser: headless Chrome 159, scratch script, SYNTHETIC project | Not part of the repository ([README, Known limitations](../README.md#known-limitations-on-2026-12-18)) | Before the Referrer-Policy fix: approve, refuse, revoke and pause from the page refused (`Origin: null`). After: all four recorded; the same form posted from another local port or a `data:` page refused (`bad_origin`) | Printed |

**Which code each result used.** Every result file records the SHA-256 of `proposal.py`. The three "before" files were computed at 04:17 UTC on 2026-12-19 (20:17 PT on 2026-12-18) with the pre-tuning file (`11f0b783fe9e`, as committed in `7f35e895`). They were committed after the tuning commit `04610dd0`, so git's order alone does not show that they came first; the recorded hash does. The "after" files record the tuned file (`b41d755e27d9`).

**The held-out runs.** Both ran once, at 04:52 UTC on 2026-12-19 (20:52 PT on 2026-12-18), with the tuned `proposal.py` (`b41d755e27d9`, recorded in each file). Before they ran: the commit order was tuning `04610dd0`, development results `b969b5a7`, documentation `96bbfb66`, unsealing `113243cf`; no code or rule changed after `04610dd0`; the three unsealed files first appear in `113243cf`; each seal file is unchanged since it was made (`fa26a07c`, `20cccf28`, `1f582733`); and `seal.py check` and `rewording.py check` reported `matches` for all of them. A second run is refused.

## 3. Model output

**None.** The system calls no model at runtime ([N3](../CONTRACT.md)). Claude Code's part in building it is described in the README and in [FRICTIONAL.md](../FRICTIONAL.md).

## 4. Human observation

| What | Recorded where |
|---|---|
| My judgment of D5: whether each recorded reason explains why keyword overlap is insufficient (H16–H18), from [d5-evidence.md](../evaluation/d5-evidence.md) | **D5 only partially satisfied**: H16 and H17 partial (correctly skipped, but the reasons do not explain why the AI keyword matches were insufficient); H18 not demonstrated as a keyword-only test (the rules found no matching topics or skills) ([FRICTIONAL.md](../FRICTIONAL.md), 2026-12-19 entry) |
| My recovery decision on the controlled-failure card (`anthropic:4613568008`, SIMULATED) | `needs_advice`, 2026-12-19 05:30 UTC, with my reason ([pre-mortem.md, Results](pre-mortem.md#results)) |
| A real decision at the gate | None made yet |

## 5. Not run yet

The supervised live run, the independent review, and the stranger run.
