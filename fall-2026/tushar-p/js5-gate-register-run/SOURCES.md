> DRAFT by Claude Code, for Tushar's review

# SOURCES.md: Job-Search Agent 5

Compiled by Claude Code on 2026-12-09 from the git history and the files, and updated the same day after the review. The authorship and review statements below, and the Claude chat entries, come from Tushar's statements on 2026-12-09. No chat transcript is saved in this folder.

## What Tushar wrote or decided

**Tushar's statement (2026-12-09, after the review):** "My APPROVAL.md, the amendment, the labels and RECOVERY-REVIEW were written by me. Claude Code drafted the rest, which I reviewed in chat on 12-09." Claude chat reviewed the APPROVAL.md drafts and the amendment (see below). The commits below have no Claude co-author line. That alone does not show who typed the text: `b3da3ac6` (no co-author) and `3f16e448` (co-authored) share the commit second 22:40:08 (REVIEW F07).

- [APPROVAL.md](APPROVAL.md): gate rules, the 24-case set, the controlled-failure prediction and the attention budget. `ee1a32ae`, 2026-12-08 22:24 EST, before any JS5 code.
- [labels/sponsorship-labels.csv](labels/sponsorship-labels.csv): the frozen labels and quotes. `b3da3ac6`, 2026-12-08 22:40 EST, before any code.
- [REGISTER.md](REGISTER.md) as first committed (`b3da3ac6`, the same commit as the labels): **authorship to confirm.** Tushar's 2026-12-09 statement does not name it, and an earlier version of this file listed it as his. The 2026-12-09 additions and corrections were drafted by Claude Code on his instructions (below).
- [APPROVAL-AMENDMENT-1.md](APPROVAL-AMENDMENT-1.md): recovery decisions, the rejected location exception, the correction to APPROVAL.md's "G1 or G2" claim and the five live picks. `a95cb2c1`, 23:36 EST, before any fix.
- [RECOVERY-REVIEW.md](RECOVERY-REVIEW.md): acceptance of R1–R4, the missing-office reading and the "Not checked" list. `280514f9`, 23:55 EST.
- The review verdicts (F02 false positive by timing, F12 partly false positive, F11 partly genuine, all others genuine), the post-freeze runs to make, and the decision Narrow. 2026-12-09, recorded in [AUDIT-NOTE.md](AUDIT-NOTE.md#my-verdicts) and [DECISION.md](DECISION.md#decision).
- The live review, 2026-12-09 17:43–17:50Z, in an interactive terminal (`input_mode: interactive-terminal`). The text entered is recorded in [evidence/live-run/](evidence/live-run/LIVE-RUN.md).
- Still to come from Tushar: his approval of the DECISION.md draft, the reflection, the SIGNOFF.md signature or withholding, the blanks in the Gap Account, and his own edit of the FRICTIONAL.md draft.

## Claude Code (Claude Opus 5.5)

| Date | Contribution | Record |
|---|---|---|
| 2026-12-08 | Sponsorship evidence sheet (read-only extract from saved text) | `3f16e448` (co-authored) |
| 2026-12-08 | The gate build: `agent/gate/`, `checks/sponsorship_check.py`, 55 tests, evaluation fixtures, BUILD-NOTES.md including the choices where the contracts are silent and CONFLICT-1 | `ba68c179` (co-authored) |
| 2026-12-08 | The frozen evaluation manifest | `256b8755` (co-authored) |
| 2026-12-08 | The first-attempt run, RESULTS.md and CONTROLLED-FAILURE.md, including the post-run notes on C21 | `7983e94b` (co-authored) |
| 2026-12-08 | The recovery: G5 and check fixes, the C21 scorer, the location rule, the recovery runner, 30 more tests (85 total), RECOVERY.md and its post-run notes | `0973fc26` (co-authored) |
| 2026-12-09 | Copied the live records to `evidence/live-run/` with a sha256 manifest. Identified `f724adeb…` as the Stripe source-file hash | committed with the documents below |
| 2026-12-09 | **Drafted:** the REGISTER.md additions, CLAIM-EVIDENCE.md, the ten `packet/` documents, the AUDIT-NOTE.md predictions, the DECISION.md options, SIGNOFF.md, README.md and SOURCES.md. Also drafted: LIVE-RUN.md, REGISTER-REVIEW.md, `packet/LINK-CHECK.md`, FRICTIONAL-FACTS.md and `evidence/register-deferral/RESULT.md`. Tushar states he reviewed these in chat on 2026-12-09; there is no other record of that review, so the files keep their DRAFT banners | the two 2026-12-09 commits |
| 2026-12-09 | **Review:** a fresh Claude Code session reviewed the folder read-only and wrote [REVIEW-2026-12-09](evidence/review/REVIEW-2026-12-09.md) (17 findings). It is model output; Tushar judged each finding | `evidence/review/` |
| 2026-12-09 | **After the review, on Tushar's instructions:** the post-freeze runs and their scripts ([evidence/post-review/](evidence/post-review/RESULTS.md)); 12 new tests (`tests/test_claude_post_review.py`); the CONTROLLED-FAILURE timeline; the REGISTER.md, CLAIM-EVIDENCE, packet, LIVE-RUN, FRICTIONAL-FACTS and README fixes; the AUDIT-NOTE findings, verdict table, Gap Account draft and scorecard; and the DECISION.md, SIGNOFF.md and FRICTIONAL.md drafts. No file under `agent/`, `checks/` or `config/` changed | the post-review commit |
| 2026-12-09 | On Tushar's instruction: applied the eight REGISTER.md additions with the changes Tushar stated; ran Stripe 7981587 through the gate as a post-freeze synthetic-test case (no code change, build `e1b5834d`); corrected the network-block wording in BUILD-NOTES item 18; removed two claims from SIGNOFF, CLAIM-EVIDENCE and the RESULTS.md C21 note; added the live-outcome statement to LIVE-RUN.md and the packet | the two 2026-12-09 commits |
| 2026-12-09 | Reran the 85 tests and `build-hash`, recomputed the live fingerprint, and ran `git grep` for home paths (results in CLAIM-EVIDENCE.md; not saved as files) | — |

Every test file is Claude Code's (`tests/test_claude_*.py`). The JS4 modules under `agent/` and `checks/` were copied unchanged from JS4 `925ef2c2`. Their sources are in [JS4 SOURCES.md](../js4-plan-evidence-memory/SOURCES.md).

**Review.** Per Tushar, he reviewed the drafted documents in chat on 2026-12-09 and chose the decisions applied in the rows above. The audit reviewer was a fresh Claude Code session (REGISTER.md, People; [REVIEW-2026-12-09](evidence/review/REVIEW-2026-12-09.md)).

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
