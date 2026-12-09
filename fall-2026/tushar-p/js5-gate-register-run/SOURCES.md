> DRAFT by Claude Code, for Tushar's review

# SOURCES.md: Job-Search Agent 5

Compiled by Claude Code on 2026-12-09 from the git history and the files. The Claude chat entries come from Tushar's statement on 2026-12-09, because no chat transcript is saved in this folder.

## What Tushar wrote or decided

The commits below have no Claude co-author line. A commit shows who committed, not who typed the text. Claude chat reviewed the APPROVAL.md drafts and the amendment (see below).

- [APPROVAL.md](APPROVAL.md): gate rules, the 24-case set, the controlled-failure prediction and the attention budget. `ee1a32ae`, 2026-12-08 22:24 EST, before any JS5 code.
- [REGISTER.md](REGISTER.md) and [labels/sponsorship-labels.csv](labels/sponsorship-labels.csv): the frozen labels and quotes. `b3da3ac6`, 2026-12-08 22:40 EST, before any code.
- [APPROVAL-AMENDMENT-1.md](APPROVAL-AMENDMENT-1.md): recovery decisions, the rejected location exception, the correction to APPROVAL.md's "G1 or G2" claim and the five live picks. `a95cb2c1`, 23:36 EST, before any fix.
- [RECOVERY-REVIEW.md](RECOVERY-REVIEW.md): acceptance of R1–R4, the missing-office reading and the "Not checked" list. `280514f9`, 23:55 EST.
- The live review, 2026-12-09 17:43–17:50Z, in an interactive terminal (`input_mode: interactive-terminal`). The text entered is recorded in [evidence/live-run/](evidence/live-run/LIVE-RUN.md).
- Still to come from Tushar: the DECISION.md choice, the reflection, the SIGNOFF.md signature or withholding, the audit verdicts and Gap Account, and FRICTIONAL.md.

## Claude Code (Claude Opus 5.5)

| Date | Contribution | Record |
|---|---|---|
| 2026-12-08 | Sponsorship evidence sheet (read-only extract from saved text) | `3f16e448` (co-authored) |
| 2026-12-08 | The gate build: `agent/gate/`, `checks/sponsorship_check.py`, 55 tests, evaluation fixtures, BUILD-NOTES.md including the choices where the contracts are silent and CONFLICT-1 | `ba68c179` (co-authored) |
| 2026-12-08 | The frozen evaluation manifest | `256b8755` (co-authored) |
| 2026-12-08 | The first-attempt run, RESULTS.md and CONTROLLED-FAILURE.md, including the post-run notes on C21 | `7983e94b` (co-authored) |
| 2026-12-08 | The recovery: G5 and check fixes, the C21 scorer, the location rule, the recovery runner, 30 more tests (85 total), RECOVERY.md and its post-run notes | `0973fc26` (co-authored) |
| 2026-12-09 | Copied the live records to `evidence/live-run/` with a sha256 manifest. Identified `f724adeb…` as the Stripe source-file hash | committed with the documents below |
| 2026-12-09 | **Drafted:** the REGISTER.md additions, CLAIM-EVIDENCE.md, the ten `packet/` documents, the AUDIT-NOTE.md predictions, the DECISION.md options, SIGNOFF.md, README.md and SOURCES.md. **All reviewed and approved by Tushar.** Also drafted: LIVE-RUN.md, REGISTER-REVIEW.md, `packet/LINK-CHECK.md`, FRICTIONAL-FACTS.md and `evidence/register-deferral/RESULT.md` | the two 2026-12-09 commits |
| 2026-12-09 | On Tushar's instruction: applied the eight REGISTER.md additions with the changes Tushar stated; ran Stripe 7981587 through the gate as a post-freeze synthetic-test case (no code change, build `e1b5834d`); corrected the network-block wording in BUILD-NOTES item 18; removed two claims from SIGNOFF, CLAIM-EVIDENCE and the RESULTS.md C21 note; added the live-outcome statement to LIVE-RUN.md and the packet | the two 2026-12-09 commits |
| 2026-12-09 | Reran the 85 tests and `build-hash`, recomputed the live fingerprint, and ran `git grep` for home paths (results in CLAIM-EVIDENCE.md; not saved as files) | — |

Every test file is Claude Code's (`tests/test_claude_*.py`). The JS4 modules under `agent/` and `checks/` were copied unchanged from JS4 `925ef2c2`. Their sources are in [JS4 SOURCES.md](../js4-plan-evidence-memory/SOURCES.md).

**Review.** Tushar reviewed and approved the drafted documents on 2026-12-09 and chose the decisions applied in the row above. The audit reviewer will be a fresh Claude Code session (REGISTER.md, People).

## Claude chat (claude.ai)

Claude chat (claude.ai, Claude Opus 5.5), 2026-12-08 and 2026-12-09, per Tushar:

- gave the assignment requirements;
- reviewed Tushar's APPROVAL.md drafts and APPROVAL-AMENDMENT-1.md;
- wrote all the Claude Code prompts for JS5.

No chat transcript is saved in this folder.

## Other AI tools

None reported by Tushar, and none appear in the record.

## Data and external sources

- Saved public job-board responses: Greenhouse `stripe`, Ashby `notion` and `linear`, from JS3 (2026-11-22) and JS4 (2026-12-04). They are read from the sibling folders, not re-fetched.
- [NIST Privacy Framework 1.0](https://www.nist.gov/privacy-framework/privacy-framework), cited in REGISTER.md. Not reopened on 2026-12-09 (no network).
- Course: [AI policy](../../../prerequisites/ai-policy.md) and [AI Policy for Professor Bear's Courses | Using AI Responsibly in Class](https://youtu.be/8Ut0Cdl6vMw?si=9w3aEpt1ZyAR4Kiz).
