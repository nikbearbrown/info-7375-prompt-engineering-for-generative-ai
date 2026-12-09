> DRAFT by Claude Code, for Tushar's review

# Job-Search Agent 5: the gate, the register and the supervised run

Tushar Patel · INFO 7375 · Fall 2026

JS5 puts a human approval gate in front of my JS4 agent's one consequential action: saving a dated shortlist of at most five postings to a local file. The persona is still Cole Palmer, the fictional job seeker from JS1, who needs sponsorship. JS5 makes **no network requests**. It reads the evidence saved by JS3 (2026-11-22) and JS4 (2026-12-04).

**What ran:**

- The gate build.
- 24 controlled cases and 3 integration tests (synthetic approvals, fixed clock).
- The controlled failure.
- A reviewed recovery.
- One live review, on 2026-12-09. **Live approval not completed; the gate refused APPROVE with a mismatched value (`f724adeb…`, the Stripe source-file hash), recorded LATER.** No second attempt, and no shortlist file was written. See [evidence/live-run/LIVE-RUN.md](evidence/live-run/LIVE-RUN.md).
- One post-freeze extra case: the REGISTER.md deferral posting, Stripe 7981587, in synthetic-test mode. See [evidence/register-deferral/](evidence/register-deferral/RESULT.md).

## Language and toolchain

| Item | Version / source |
|---|---|
| Language | Python 3.12.10 (`/Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12`) |
| Environment | `.venv` made with `--without-pip`, with packages copied from JS4's `.venv`. No network ([BUILD-NOTES, Set-up](BUILD-NOTES.md#set-up)) |
| Test runner | pytest 9.2.0 |
| Dependencies | [requirements.txt](requirements.txt) (21 pins). The gate uses the standard library; `anthropic` is installed but never imported by the gate |
| Model at runtime | None. No Claude API call is made in JS5 |

A fresh install from `requirements.txt` (`python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt`) has **not** been tried.

## Folder layout

The sibling folders `../js1-contract-and-watch/`, `../js3-filter-tool-score/` and `../js4-plan-evidence-memory/` must be present. The persona and the saved evidence are read from them ([config/gate.json](config/gate.json)).

## Commands (run from this folder, offline)

```bash
.venv/bin/python -m pytest -v -p no:cacheprovider     # 85 passed at build e1b5834d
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
```

The exact `propose` and `review` lines used for the 2026-12-09 live run were not saved. The records show proposal ID `js5-live-amend1`, revision 1, the five postings in [APPROVAL-AMENDMENT-1 §5](APPROVAL-AMENDMENT-1.md#5-use-these-five-candidates-for-the-live-proposal) and session `review-2026-12-09`.

## Results (each traced in [CLAIM-EVIDENCE.md](CLAIM-EVIDENCE.md))

- **Controlled set, first attempt (`7983e94b`):**
  - Decisions: 8 allow, 9 refuse, 5 defer, 2 escalate.
  - Skip rate 16/24 (66.7%). That rate comes from how the cases were chosen.
  - Target blocks 15/16 as scored. No unsafe allows, no false blocks.
- **Controlled failure:** as predicted, unchanged G5 passed 7/7 Notion "without employer sponsorship" postings. The independent check caught 7/7 against my frozen labels. G1 had already rejected all seven, so none was an unsafe keep.
- **Recovery (`0973fc26`, accepted in `280514f9`):**
  - G5 and the check match the labels 10/10 and 50/50. This is a development-set score.
  - The C21 scorer rerun was correct.
  - Both natural gone cases reached `status_gone`.
  - 7292520 escalates.
- **Live run:** the packet machine decision was `allow`. The text entered at the prompt was a source-file hash, not the fingerprint, so it was recorded as `later`.
- **Deferral case 7981587:** refuse (G1, G3), with `sponsorship_ambiguous` (escalate) recorded. That is blocked upstream, not an isolated escalation.

## Documents

- **Rules:** [APPROVAL.md](APPROVAL.md), [APPROVAL-AMENDMENT-1.md](APPROVAL-AMENDMENT-1.md), [REGISTER.md](REGISTER.md) and its review [REGISTER-REVIEW.md](REGISTER-REVIEW.md).
- **Build:** [BUILD-NOTES.md](BUILD-NOTES.md).
- **Results:** [evaluation/RESULTS.md](evaluation/RESULTS.md), [evidence/controlled-failure/](evidence/controlled-failure/CONTROLLED-FAILURE.md), [evidence/recovery/](evidence/recovery/RECOVERY.md), [RECOVERY-REVIEW.md](RECOVERY-REVIEW.md), [evidence/live-run/](evidence/live-run/LIVE-RUN.md).
- **Judgment:**
  - [CLAIM-EVIDENCE.md](CLAIM-EVIDENCE.md)
  - The packet ([packet/](packet/01-brief.md), with [LINK-CHECK.md](packet/LINK-CHECK.md))
  - [AUDIT-NOTE.md](AUDIT-NOTE.md)
  - [DECISION.md](DECISION.md)
  - [SIGNOFF.md](SIGNOFF.md)
  - [SOURCES.md](SOURCES.md)
  - `FRICTIONAL.md` (Tushar's; facts in [FRICTIONAL-FACTS.md](FRICTIONAL-FACTS.md))
- **Course AI policy:** [ai-policy.md](../../../prerequisites/ai-policy.md) · [AI Policy for Professor Bear's Courses | Using AI Responsibly in Class](https://youtu.be/8Ut0Cdl6vMw?si=9w3aEpt1ZyAR4Kiz)

Not included: caches, `.venv`, the ignored `out/` folder, credentials, and any real résumé.
