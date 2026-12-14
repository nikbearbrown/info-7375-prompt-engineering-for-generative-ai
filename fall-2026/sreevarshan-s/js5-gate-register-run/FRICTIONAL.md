# FRICTIONAL.md: difficulties, failed approaches, corrections and unresolved issues

Kept by Claude (Claude Code), 2026-12-07. Each item names the commit where it shows. The author has not reviewed this file.

## Failures found by tests and fixed

| # | What happened | How it was found | Fix | Commit |
|---|---|---|---|---|
| F1 | At exactly 72 h of evidence age, a proposal's `expires_at` equalled its `created_at`, and the canonical serializer raised | a gate boundary test failed | spec clarification C14: such postings defer `no_time_to_review` | 8ddd3ca |
| F2 | The supervised run left a stray `.audit.lock` file next to the audit log | `test_valid_test_approval_writes_only_the_shortlist_and_audit` listed the output folder | lock the `audit.jsonl` file itself | 1dfd5eb |
| F3 | Governance tests matched their own source text and docstrings (self-matching) | false failures | the tests skip their own file and check imports through the AST | b95ad74, e6fb8e1 |
| F4 | The register write check flagged `str.replace` as a file write | false failure | removed `replace` from the banned names; added `touch` | b95ad74 |
| F5 | `test_standalone.py` (Phase 1) banned every network import in `js5/`. That rule conflicted with APPROVAL.md 9, which allows one refresh module | the full suite failed after `js5/refresh_liveness.py` was added | The rule was **narrowed in the open**, not silently. `refresh_liveness.py` alone may import `urllib` and `http`, in both `test_standalone.py` and `test_register.py`, with the reason in a comment. The refresh module is tested only with fake HTTP | 06f589e |
| F6 | The first controlled-failure trigger called the checker through `subprocess`, which `tests/test_register.py` bans | caught before commit; the trigger had already run once | The checker's `main()` is now called in-process and the trigger was run again with the same results. CONTROLLED_FAILURE.md Part 2 records both runs | c540b48 |
| F7 | A link-checker test expected a link on line 7; it is on line 8 | the test failed | corrected the test (the code was right) | 91daacc |

## Found by the critical review (after the work was believed complete)

These are summarized here; the details are in `packet/audit-note.md`.

- **R1, the most serious.** The supervised run accepted a hand-written production record. The guards were real for the CLI but not for files, and REGISTER.md had overstated them. This is **not fixed**: it is recorded as known gap N22e, and the claims were withdrawn.
- **R3.** The documented refresh → approve path could never have succeeded, because rule 8 always re-checked against the bundled stale file. No test covered the real path end to end, because it can't run without fresh data. A synthetic refreshed-file test now covers it.
- **R4, R5, R6, R7, R8 and R14.** Crash replay, torn audit lines, the PAUSE bypass, fingerprint edge-case disagreement, the unchecked stored fingerprint and the injected production clock were all fixed. Regression tests were committed failing first (`tests/test_review_fixes.py`).
- **Two existing tests were changed by the fixes, deliberately:**
  - the audit-line count in `test_audit_is_append_only_with_basis` went from 2 to 3 lines, because of the new `executing` line;
  - the spec-version check in `tests/test_gate.py` now reads the version from APPROVAL.md instead of a literal "0.4".
  - The mechanism-case count went from 9 to 10, with N22e added. No expected outcome was changed to make a case pass. N22e's expected `approve` *records* the gap.

## After the author's NARROW decision (2026-12-08)

- **R1, fail closed.** Rule 16 refuses every production record. The earlier N22e expectation (`approve`, recording the gap) became `refused_by_gate`, rule 16 only, *because the author decided so*, not to make a test pass. `tests/test_approval.py::test_production_shaped_record_without_tty_marker_refused` now expects rules [5, 16] instead of [5]. This is not human authentication, and it means there is currently no real authorization path at all.
- **R9.** "Security clearance is a plus" was a hard skip (D1, conservative). By the author's R9 instruction ("ambiguous wording should remain unverified") it is now a flag; `tests/test_title_rules.py` was changed with a comment.
- **R9, a bug found while fixing.** The first clause splitter split "U.S." at its periods, so "Must be a U.S. citizen." stopped matching. Two tests caught it, and the splitter now ignores periods after single letters.
- **R10.** `tests/test_gate.py::test_unknown_sponsorship_and_clearance_are_flags_not_confirmations` expected supported labels to clear the flags on a text-less Greenhouse posting. Under C24 they no longer do; the test now checks both cases.
- **Unchanged outcomes.** No real posting's outcome changed: the 47 real-clock outcomes are identical before and after.
- **Unresolved and for the author, as of the NARROW decision** (kept as written):
  - FN-1: "must be authorized to work" is still a skip;
  - whether to approve a Greenhouse description fetch;
  - any mechanism that could ever lift rule 16.
- **Later the same day, the author's policy decisions D5 settled all three:**
  - FN-1 became a hedge (C25). One test expectation changed by the decision, and its tests were committed failing first (86cb7f1, 1eab2b4);
  - no Greenhouse requests now;
  - rule 16 stays enabled until human-authenticity verification exists.

  What remains open is the implementation of such a verification mechanism, which nobody has designed.

## Rubric correction pass (2026-12-13)

These entries were written on 2026-12-13. Where an entry describes something that happened earlier, it is marked *retrospective*.

- **R16, found by a read-only Claude subagent.** `output/audit.jsonl` holds 8 lines, not the one line `packet/evidence.md` reported.
  - *Retrospective:* lines 2–5 were written to the production audit log on 2026-12-07 by test runs, before the R6 and R14 fixes. They were committed in 32c4833 without anyone noticing.
  - The lines were **kept and documented**, not deleted, because the log is append-only. Deleting them would rewrite evidence.
  - Since the fixes, a full test run leaves the file unchanged (`git status` clean).
- **A sentence I broke.** My own edit in a7788e2 garbled a sentence in `packet/brief.md` ("The specification and the data register is…"). The subagent caught it, and it was fixed in e9d5469. `js5.check_links` checks links, not grammar.
- **Stale current-tense statements.** The following were wrong as current statements:
  - README said the real run "deferred every posting" (it was 40 skip, 6 defer, 1 escalate);
  - README described the spec as v0.4, and gates.md and plan.md stopped at v0.4;
  - `packet/evidence.md` said 9/9 mechanism cases (now 10/10);
  - REGISTER.md said `output/runs/**` and `packet/*` contain the author's name (they do not), and described PAUSE as stopping "the agent" (it stops the supervised run only).

  Historical rows were kept, and current-status notes were added (a7788e2, e9d5469).
- **A miscount.** The first version of AUTHOR_REVIEW_DECISIONS.md said 11 GENUINE. The table has 12, and the count was corrected before release (R1–R15 give 12 GENUINE and 3 PARTIALLY GENUINE).
- **A network contact to GitHub.** While locating the course repository on 2026-12-13, Claude ran `git fetch --dry-run` in the local course checkout. It contacted github.com (not a job board) and updated no refs. It was not needed and was not repeated. No job-board request was made.
- **Recommendations accepted, modified or rejected.**

| Recommendation | By | Outcome | Why |
|---|---|---|---|
| R1: bind records to a key or signed commit the agent cannot reach | Claude's review | **Not implemented**; replaced by fail-closed rule 16 | The author decided NARROW (D4) and kept rule 16 (D5.1). No authentication mechanism was built |
| R9: treat pattern changes as the author's call | Claude's review | **Accepted, then decided by the author**: negation handling (D4) and generic wording as a hedge (D5.2) | Policy, not code |
| R10: fetch Greenhouse descriptions | Claude (FN-3) | **Rejected for now** by the author (D5.3) | A new network scope; the limitation is documented instead |
| Delete the test-residue audit lines | considered by Claude | **Rejected** | The log is append-only; the lines are documented instead |
| Bundle `.git` in the ZIP so the 3 Git tests do not skip | considered by Claude | **Rejected** | It would ship the author's email address and full history; the skips are documented |
| A first-person reflection | the author's request | **Modified**: written as a marked sample with questions | Claude cannot state the author's conclusions |

## Approaches dropped or corrected before running

- **Approval CLI, non-approve decisions.** The first draft recorded flags as acknowledged for refuse, defer and escalate without asking. That would record an acknowledgement nobody gave. Now every decision asks for each flag by name (APPROVAL.md 10, rule 9).
- **Evidence-graph git check.** The first draft had a placeholder that always passed (`or True`) and an unused `subprocess` import. Both were replaced before the first run with a reader of loose git objects, which checks that aa6a603's tree contains `CONTROLLED_FAILURE.md` and not the trigger.
- **ZIP index parser.** The first draft contained a dead expression in the entry-offset arithmetic. It was rewritten before use and is checked against the working tree.

## Test-first sequence (honest record)

- **Tests committed before their modules:**
  - the fingerprint (433e51e before 7e49b37);
  - the gate and title rules (5897453 before 8ddd3ca);
  - the approval rules (698476a before 1dfd5eb);
  - the supervised run (363fc63 before 1dfd5eb).
- **Tests written alongside or after their modules:**
  - in the same commit: the approval CLI, the refresh module, offline_run and the demos (06f589e);
  - after the module: the evidence graph (75ed39b), the link checker (91daacc) and the ZIP builder;
  - after the outcome was recorded, as ARCHITECTURE.md planned: the controlled-failure regression test.

## Unresolved

- **The Chapter 14 and 15 text was not on disk.** The register and the packet follow the author's list of required contents. They have not been compared with the chapter.
- **The valid path has not been observed.** The bundled evidence is stale, so the valid approval path exists only in SEEDED test mode. A real run needs the author's approval of a live refresh (human gate G2).
- **APPROVAL.md v0.3 and v0.4 are PENDING the author's review**, but the code implements them. *(Current-status note, 2026-12-13: v0.3–v0.7 are pending; v0.7 is current.)*
- **The expected outcomes are Claude's.** The evaluation predictions and the code are both Claude's, so the 22/22 match is self-consistency, not independent validation.
- **The critical review was Claude's.** It was done by Claude and a Claude subagent. Findings the author has not judged are in `packet/audit-note.md`.
- **Pending the author (2026-12-13).**
  - Dispositions for R1–R16 (AUTHOR_REVIEW_DECISIONS.md, packet/audit-note.md);
  - the controlled-failure recovery (CONTROLLED_FAILURE_REVIEW.md);
  - the proposed register policies (REGISTER.md Section 6);
  - the sample reflection (*answered by the author later on 2026-12-13*);
  - the ChatGPT credit line in SOURCES.md;
  - the sign-off;
  - publishing.
- **Resolved by the author later on 2026-12-13.**
  - The R1–R16 classifications: 13 GENUINE, 3 PARTIALLY GENUINE, 0 FALSE POSITIVE, based on the summaries.
  - The five reflection answers.
  - The ChatGPT credit.
  - The final sign-off: WITHHELD for production authorization.
- **Still open after that.**
  - A specific author review of the controlled-failure recovery.
  - A formal review of APPROVAL.md v0.3–v0.7.
  - The proposed register policies (REGISTER.md Section 6).
  - Publishing.
- **The official assignment text appeared on 2026-12-13.** After the authorized fast-forward pull of the course checkout, the brief and the week 15 assignment page were on disk. Claude read them and found two things:
  - the Part 6 deliverable is "the sign-off in `README.md`", so a sign-off block was added to README.md, with SIGN_OFF.md kept as the full version;
  - Part 3.4 asks for a recovery reviewed by someone other than the agent, which has not happened.
- **2026-12-13, later: the author's recovery review.**
  - The author reviewed the controlled-failure recovery summary and judged the TEST-only recovery technically appropriate. This addresses Part 3.4, which asks for review by someone other than the agent.
  - They acknowledged that the prediction was not blind, that the trigger ran twice, the limits of the Git evidence, that the recovery is not human authentication, and that rule 16 still applies.
  - They did not replay the failure or recompute the fingerprints.
  - The "Still open after that" list above is kept as written. The recovery item on it is now closed.

