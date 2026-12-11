> Drafted by Claude Code on 2026-12-09; reviewed and accepted by Tushar Patel on 2026-12-10.

# Job-Search Agent 5: the gate, the register and the supervised run

Tushar Patel · INFO 7375 · Fall 2026

JS5 puts a human approval gate in front of my JS4 agent's one consequential action: saving a dated shortlist of at most five postings to a local file. The persona is still Cole Palmer, the fictional job seeker from JS1, who needs sponsorship. JS5 makes **no network requests**. It reads the evidence saved by JS3 (2026-11-22) and JS4 (2026-12-04).

**What ran:**

- The gate build.
- 24 controlled cases and 3 integration tests (synthetic approvals, fixed clock).
- The controlled failure.
- A reviewed recovery.
- One live review, on 2026-12-09. **Live approval not completed; the gate did not accept APPROVE with a mismatched value (`f724adeb…`, the Stripe source-file hash), recorded LATER.** No second attempt, and no shortlist file was written. See [evidence/live-run/LIVE-RUN.md](evidence/live-run/LIVE-RUN.md).
- One post-freeze extra case: the REGISTER.md deferral posting, Stripe 7981587, in synthetic-test mode. See [evidence/register-deferral/](evidence/register-deferral/RESULT.md).
- A read-only review by a fresh Claude Code session, on 2026-12-09: [evidence/review/REVIEW-2026-12-09.md](evidence/review/REVIEW-2026-12-09.md), with 17 findings judged in [AUDIT-NOTE.md](AUDIT-NOTE.md#my-verdicts).
- Post-freeze runs after that review, all in synthetic-test mode with no code change. See [evidence/post-review/](evidence/post-review/RESULTS.md).
  - Two keyword-only postings.
  - All 955 live day-2 postings assessed.
  - 12 new tests.
  - The 24 cases rerun in a fresh workspace.

## Language and toolchain

| Item | Version / source |
|---|---|
| Language | Python 3.12.10 (python.org macOS installer) |
| Environment | `.venv` made with `--without-pip`, with packages copied from JS4's `.venv`. No network ([BUILD-NOTES, Set-up](BUILD-NOTES.md#set-up)) |
| Test runner | pytest 9.2.0 |
| Dependencies | [requirements.txt](requirements.txt) (21 pins). The gate uses the standard library; `anthropic` is installed but never imported by the gate |
| Model at runtime | None. No Claude API call is made in JS5 |

A fresh install from `requirements.txt` (`python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt`) has **not** been tried.

## Folder layout

The sibling folders `../js1-contract-and-watch/`, `../js3-filter-tool-score/` and `../js4-plan-evidence-memory/` must be present. The persona and the saved evidence are read from them ([config/gate.json](config/gate.json)).

## Commands (run from this folder, offline)

```bash
.venv/bin/python -m pytest -v -p no:cacheprovider     # 97 passed at build e1b5834d (85 before the post-review tests)
.venv/bin/python -m agent.gate build-hash              # e1b5834d… 62 files

# Gate CLI (exit codes: 0 allow, 3 refuse, 4 escalate, 5 defer, 2 usage)
.venv/bin/python -m agent.gate propose --postings K1,K2,... [--mode live|synthetic-test] [--proposal-id ID] [--revision N]
.venv/bin/python -m agent.gate review  --packet out/packets/<id>-r<N>.json --session <session-id>   # terminal only
.venv/bin/python -m agent.gate execute --packet out/packets/<id>-r<N>.json
.venv/bin/python -m agent.gate revoke  --packet out/packets/<id>-r<N>.json
.venv/bin/python -m agent.gate retention-report --final-grading YYYY-MM-DD [--appeal-closed YYYY-MM-DD]

# Evaluation and recovery (synthetic-test mode; each refuses to overwrite its results)
.venv/bin/python -m agent.gate.evaluate run
.venv/bin/python -m agent.gate.evaluate controlled-failure
.venv/bin/python -m agent.gate.recovery run

# Post-freeze, after review REVIEW-2026-12-09 (each refuses to overwrite its results)
.venv/bin/python -m agent.gate propose --mode synthetic-test --proposal-id post-review-f01-8243617 --revision 1 --postings greenhouse/stripe/8243617
.venv/bin/python evidence/post-review/f10-day2-sweep/run_sweep.py
.venv/bin/python evidence/post-review/f11-rerun-24/run_rerun.py --workspace <a new folder outside the project>
```

For the 2026-12-09 live run, Tushar pasted `propose` and `review` together into his own Terminal. The lines were not saved. A reconstruction from the packet's recorded request (proposal `js5-live-amend1`, revision 1, the five postings in [APPROVAL-AMENDMENT-1 §5](APPROVAL-AMENDMENT-1.md#5-use-these-five-candidates-for-the-live-proposal), session `review-2026-12-09`) is in [LIVE-RUN.md, Commands](evidence/live-run/LIVE-RUN.md#commands).

## Results (each traced in [CLAIM-EVIDENCE.md](CLAIM-EVIDENCE.md))

- **Controlled set, first attempt (`7983e94b`):**
  - Decisions: 8 allow, 9 refuse, 5 defer, 2 escalate.
  - Skip rate 16/24 (66.7%). That rate comes from how the cases were chosen.
  - Target blocks 15/16 as scored. No unsafe allows, no false blocks.
- **One changed posting (I2):** the original packet passed first; then one Notion posting (`06c2599d…`) changed, the old approval was refused with `changed_after_approval`, and nothing was written ([evaluation/RESULTS.md](evaluation/RESULTS.md#integration-tests-outside-the-24-case-rate); `evaluation/results.json` → `integration` I2).
- **Controlled failure:** as predicted, unchanged G5 passed 7/7 Notion "without employer sponsorship" postings. The independent check caught 7/7 against my frozen labels. G1 had already rejected all seven, so none was an unsafe keep.
- **Recovery (`0973fc26`, accepted in `280514f9`):**
  - G5 and the check match the labels 10/10 and 50/50. This is a development-set score.
  - The C21 scorer rerun was correct.
  - Both natural gone cases reached `status_gone`.
  - 7292520 escalates.
- **Live run:** the packet machine decision was `allow`. The text entered at the prompt was a source-file hash, not the fingerprint, so it was recorded as `later`.
- **Deferral case 7981587:** refuse (G1, G3), with `sponsorship_ambiguous` (escalate) recorded. That is blocked upstream, not an isolated escalation.
- **Post-freeze, after review** ([evidence/post-review/](evidence/post-review/RESULTS.md)):
  - **The gate was fooled by a keyword-only posting:** 8243617 allows. 8089353 refuses, but only on the filter score.
  - The 955 live day-2 postings: 14 allow, 935 refuse, 5 defer, 1 escalate (skip rate 98.5%). 940 of the 941 skips carry a JS3 filter reason.
  - 12 new tests pass.
  - The 24-case rerun in a fresh workspace: 24/24 executed, 0 errors, 16/16 under the amended scorer.

## What I found when I tried to fool my agent

I did not build a keyword-only case into the frozen 24-case set. The attempt came after the review: its finding F01 prompted it. On 2026-12-09, at my request, Claude Code ran two keyword-score postings through the gate in synthetic-test mode, with no code change ([evidence/post-review/](evidence/post-review/RESULTS.md#1-f01-keyword-only-postings-through-the-gate)):

- **8243617** (Machine Learning Engineer, Radar) was allowed with no blocker. The gate was fooled.
- **8089353** was refused, but only because the frozen JS3 filter score (1) fell below its threshold (2). No gate check recognized a keyword-only match.

The gate has no fit check. That is the first reason for my decision, Narrow ([DECISION.md](DECISION.md#decision)).

## Documents

- **Rules:** [APPROVAL.md](APPROVAL.md), [APPROVAL-AMENDMENT-1.md](APPROVAL-AMENDMENT-1.md), [REGISTER.md](REGISTER.md) and its review [REGISTER-REVIEW.md](REGISTER-REVIEW.md).
- **Build:** [BUILD-NOTES.md](BUILD-NOTES.md).
- **Labels:** the evidence sheet [labels/sponsorship-evidence-sheet.md](labels/sponsorship-evidence-sheet.md) is kept as extracted, so its MY LABEL and MY QUOTE columns are blank. The filled labels are in [labels/sponsorship-labels.csv](labels/sponsorship-labels.csv) (`b3da3ac6`).
- **Results:** [evaluation/RESULTS.md](evaluation/RESULTS.md), [evidence/controlled-failure/](evidence/controlled-failure/CONTROLLED-FAILURE.md), [evidence/recovery/](evidence/recovery/RECOVERY.md), [RECOVERY-REVIEW.md](RECOVERY-REVIEW.md), [evidence/live-run/](evidence/live-run/LIVE-RUN.md).
- **Judgment:**
  - [CLAIM-EVIDENCE.md](CLAIM-EVIDENCE.md)
  - The packet ([packet/](packet/01-brief.md), with [LINK-CHECK.md](packet/LINK-CHECK.md))
  - [AUDIT-NOTE.md](AUDIT-NOTE.md)
  - [DECISION.md](DECISION.md)
  - [SIGNOFF.md](SIGNOFF.md)
  - [SOURCES.md](SOURCES.md)
  - [FRICTIONAL.md](FRICTIONAL.md) (written by me, 2026-12-10; dated facts in [FRICTIONAL-FACTS.md](FRICTIONAL-FACTS.md))
  - The review: [evidence/review/REVIEW-2026-12-09.md](evidence/review/REVIEW-2026-12-09.md), and the post-freeze runs: [evidence/post-review/RESULTS.md](evidence/post-review/RESULTS.md)
- **Course AI policy:** [ai-policy.md](../../../prerequisites/ai-policy.md) · [AI Policy for Professor Bear's Courses | Using AI Responsibly in Class](https://youtu.be/8Ut0Cdl6vMw?si=9w3aEpt1ZyAR4Kiz)

Not included: caches, `.venv`, the ignored `out/` folder, credentials, and any real résumé.
