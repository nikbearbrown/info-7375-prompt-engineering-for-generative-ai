# Sign-off — Job-Search Agent 5

*Drafted by Claude (Opus 5.5) on 2026-12-07 for me to check, edit and sign or withhold. Every "How" entry says who did it. Nothing here is signed until the last line has my name.*

## Checked: which properties, by which tests

| Property | Test / evidence |
| :--- | :--- |
| A yes binds to one exact batch: any changed item changes the fingerprint and is named | `tests/test_gate.py::Fingerprint` (3), `::Gate::test_changed_posting_under_old_approval_is_refused_and_named`; seeded demo `out/gate-demo/demo.md` |
| The gate recomputes the fingerprint and the items themselves (an edited proposal file is caught) | `::Gate::test_tampered_proposal_file_is_refused`, `::Gate::test_edited_item_details_in_the_proposal_are_refused` (added after reviewer finding 1, test before fix) |
| Expiry, scope, approver, full review, decision, revocation, pause, verification (P1–P8) | `::Gate::test_expired`, `test_approval_given_before_the_proposal_existed`, `test_scope_mismatch`, `test_unlisted_approver`, `test_not_every_item_reviewed`, `test_batch_over_budget`, `test_rejection_is_a_no`, `test_revoked_and_paused`, `test_unverified_run` |
| Refuse / defer / escalate, and their order | `::Gate::test_no_approval_is_deferred`, `test_recheck_unknown_is_deferred_gone_is_refused`, `test_escalated_item_smuggled_into_a_batch`, `test_refused_beats_escalated_and_lists_both` |
| Simulated approvals count only in demo mode | `::Gate::test_simulated_approval_counts_only_in_demo_mode` |
| Citizenship and no-sponsorship restrictions escalate (real Robinhood wording); posting text is not obeyed | `::Screen` (5 tests); `tests/test_js5.py::RealDay2Proposal::test_citizenship_restricted_postings_are_held_not_proposed` |
| Attention budget: batches of ≤ 8, later batches deferred | `::Propose` (2 tests) |
| The recheck is not noisy on unchanged postings | `tests/test_js5.py::RecheckNormalisation`; live control 8/8 unchanged (`out/run-20261207-045410Z/recheck-20261207-045503Z.jsonl`) |
| The agent cannot write approvals; a paused agent does not start | `tests/test_js5.py::Boundaries` |
| Relisted postings are recounted from every earlier run | `tests/test_verify_relisted.py` (3, from the real Nov 23 / Nov 30 / Dec 7 files) |
| Evaluation-set numbers (79 → 82 of 85) | `tests/test_js5.py::EvalSet` |
| Every claim in the final report has a record | `python3 -m agent.claimgraph` (19/19); `tests/test_packet_tools.py::ClaimGraph` |
| Every packet link exists, and its says-note is true | `python3 -m agent.linkcheck`; `tests/test_packet_tools.py::LinkCheck` |
| Everything from JS4 still holds | the 62 JS4 tests, unchanged, in the same run: 108 tests in all (`evidence/test-log-2026-12-07.txt`) |

## How

- **By hand (me):** on 2026-12-11 I ran the unit tests (`OK`), `agent.claimgraph` (19 claims: 19 supported, 0 not) and `agent.linkcheck` (87 links in 20 files: 87 ok, 0 failed) myself, from inside this folder. My command showed only the last lines of the test output, so the count of 108 comes from Claude's re-run the same day. The line "refusing to start: PAUSE file present" in that output comes from the test that checks the pause; there is no `PAUSE` file in the folder.
- **By a test I wrote before reading Claude's code:** **none.** Claude wrote every test. Tests were committed before their code twice: the 31 gate tests (`3ef9edf`, before the gate code in `d44f6b1`) and the 3 relisted tests (`40d7375`, before the fix in `1b27160`). The tests in `test_js5.py` and `test_packet_tools.py` came after the code. My own advance contribution is the JS3 hand labels the evaluation set is built from.
- **By recomputation:** the gate recomputes the fingerprint from raw files, not from the proposal (`agent/gate.py`). `agent.verify` re-derives every claim from raw responses. `agent.claimgraph` re-runs a check against each claim's record. `agent.linkcheck` opens every link target.
- **With Claude's help:** Claude wrote APPROVAL.md, REGISTER.md, all JS5 code and tests, and the packet. It also ran the live run, the trigger and the demo, and launched the reviewer subagent. See `SOURCES.md`.

## Cleared by: who cleared which gate

| Gate | Cleared by | On this run |
| :--- | :--- | :--- |
| Permission policy, budgets | code (`agent/policy.py`, `budget.json`) | cleared: 3 board GETs, 20 liveness, 8 + 14 recheck GETs, all allow-listed |
| Plan check | code (`agent.plan_check`) | cleared |
| Claim verification | code (`agent/verify.py`) | **WITHHELD** first. Cleared by v1.4, which Claude wrote; **I read the diff (`1b27160`) on 2026-12-07 and accepted it with a reservation** (see "Not checked" #4) |
| Screen for who may hold the job | code (`agent/screen.py`) | 2 held ESCALATED. **Not cleared: needs a person who knows the applicant's authorization** |
| Human approval (P1–P10) | **me, through `agent.approve`** | **batch 1 cleared** (`APPROVED` 05:57:41 UTC, after I opened all 8 postings). Batches 2 and 3 not reviewed |
| Audit | a Claude subagent (`review/`) | rulings on its findings are mine (`AUDIT_NOTE.md`) |

## Not checked

1. **Who typed the approval.** `agent.approve` records whatever `--approver` says. Nothing authenticates it.
2. **The attention budget.** One real review of 8 items took about 25 minutes, by my estimate, not a stopwatch. One sitting is not a measurement of what 8 items costs in general.
3. **Batches 2 and 3 of Dec 7** were never rechecked (10 of 18 items). 4 of the 18 have no liveness result at all.
4. **What the gate trusts for P8.** I reviewed the verify v1.4 fix and accepted it with a reservation. The gate trusts `reverify-v1.4.json` by its file name, with no check of which verifier wrote it or whether it matches the run (no provenance, no run hash).
5. **Personal names in posting text.** I scanned for email addresses only (none found).
6. **The boards' terms of use.** I use the public APIs as published, read-only and within budget. I have not read each company's or each ATS's terms in full.
7. **Fields the parser does not read** (Lever `allLocations` and `workplaceType`, the application form). A change there changes no hash, so the recheck cannot see it.
8. **Whether "live" means the application is open** (carried over from JS4).
9. **The evaluation-set categories** were assigned by a rule over my JS3 reasons, not re-sorted by hand. Its dead rows never reached the liveness path.
10. **The persona at decision time.** `agent.gate --persona` takes any file, and persona authorization is not in the fingerprint. A different persona file silently clears an escalation (reviewer finding 4, not fixed).

## Not claiming

- That the shortlist fits me or Sam. 3 postings I rejected by hand still reach a batch.
- That anyone is eligible for any job. Eligibility is escalated, never decided.
- That one real approval tests the gate broadly. It has seen one real yes (batch 1, Dec 7). Every other approval is simulated and labeled.
- That 14 of 14 postings surviving 6.5 days says anything about other boards or other weeks.
- That the reviewer was independent of the author in any way except a fresh context: both are Claude.

## Before I sign (my to-do)

- [x] Run `python3 -m unittest discover -s tests -t .`, `python3 -m agent.claimgraph` and `python3 -m agent.linkcheck` myself. *(done 2026-12-11)*
- [x] Review batch 1 of Dec 7 for real (open each of the 8 postings) and run `python3 -m agent.approve out/run-20261207-045410Z --batch 1 --approver atharva` **before 2026-12-08 04:54 UTC** (11:54 pm Boston, Dec 7), then `python3 -m agent.gate out/run-20261207-045410Z --batch 1`. Time myself.
- [x] Read the verify v1.4 diff and accept or reject it (2026-12-07: accepted with reservation).
- [x] Rule on each reviewer finding in `AUDIT_NOTE.md` (column "My ruling"). *(done 2026-12-11; my draft, phrasing cleaned up by Gemini, see `SOURCES.md`)*
- [x] Make the decision and write the transfer reflection in my own words (`packet/10-transfer-reflection.md`). *(done 2026-12-11: narrow)*
- [x] Write my own entries in `FRICTIONAL.md`. *(entries of 2026-12-07 and 2026-12-11)*

**Signed or withheld:** Signed: Atharva, 2026-12-11
