# 5. Gates

*Packet document 5 of 10. Previous: [plan](plan.md "says: JS5 adds four steps"). Next: [pre-mortem](pre-mortem.md "says: Pre-mortem"). Written by Claude Code, 2026-12-12.*

The gate's specification is [APPROVAL.md](../APPROVAL.md "says: What a yes is a yes to"). It was written and frozen before the gate code existed ([frozen copy](../evidence/APPROVAL-v0-frozen.md "says: Version v0, written 2026-12-12")). This page lists the gates the agent passes through, earliest first.

| gate | binds | refuses / defers / escalates when | code · tests · shown in |
|---|---|---|---|
| **network policy** (JS2) | every request | off-allow-list host, non-GET, credentials, redirect ([JS2 POLICY](../../js2-loop-tools-diff/POLICY.md "says: Boundary cases: predicted before the policy code existed")) | `js3/js2/policy.py` |
| **plan check** (JS4) | a run | the plan is cyclic or not executable, or over budget | `js4/plan.py` |
| **board health** (JS4) | a board's diff | empty, or under 50% of the last look, makes the board suspect, and its records are not changed ([JS4 PREMORTEM P2](../../js4-plan-evidence-memory/PREMORTEM.md "says: Datadog's 382 in one run")). **Fired for real on day 5:** Spotify's board answered 200 with 0 postings | `js4/watcher.py` · [day 5 report](../runs/2026-12-12T09-57-52Z-day5-live/REPORT.md "says: HTTP 200 with 0 postings; last complete look had 110") |
| **claim checks** (JS4) | each Claude claim | C1–C6 contradict it | `js4/checks.py` |
| **the approval gate** (JS5) | a whole proposal, by fingerprint | see below | `js5/gate.py` · `tests/test_gate.py` · [demo](../evidence/outputs/gate-demo.txt "says: ONE posting changes") |

## The approval gate, rule by rule

| rule | verdict | shown in a run (REAL unless marked CONSTRUCTED) | shown in tests |
|---|---|---|---|
| A3 fingerprint, file and records | REFUSED | the day-5 proposal `a8be…` after the builder changed, and a hand edit in the demo §4 | `test_hand_edited_file_is_refused` |
| A6 scope and allow-list | REFUSED | — (tests only) | `test_item_off_the_allow_list_is_refused` |
| A7 recheck: gone | REFUSED | the stale day-1 list: 3 × 404 | `test_gone_posting_refuses_…` |
| R-closed-text | REFUSED | REAL: 0 hits on 1,515 postings; CONSTRUCTED: evaluation item `9000000001`. **Gap found by Omkar's S6 (2026-12-13), fixed in v2 the same day at his request (APPROVAL §8, §10 item 5):** v1 read only the `closed_text` saved at run time, so a posting that turned to "no longer accepting" after the run got DEFERRED by A7 (content changed), not REFUSED. v2 also reads the text fetched at recheck (`tests/test_gate.py` `test_closed_text_that_appears_only_at_recheck_refuses`) (`js5/gate.py:146`, `:164`; [S6 output](../evidence/outputs/omkar-scenarios-2026-12-13T20-31-48Z.txt "says: S6")) | `test_closed_text_refuses_…` |
| A2 not an approver | ESCALATED | CONSTRUCTED: demo §5 ("Claude Code", blank); not seen on real data | `test_blank_or_agent_approver_never_counts` |
| E-owner-fact (work authorization) | ESCALATED | CONSTRUCTED: evaluation item `9000000003`; never the deciding layer on real data (REGISTER §5) | `test_authorisation_text_escalates_…` |
| A1 no or other decision; A4 expiry; A7 changed or unknown; A5 attention; R-paused | DEFERRED | the fresh proposal `4aae…` before Omkar's decision (A1), and after its expiry (A4); demo §3, §6, §7 | several |
| all of A1–A8 hold | APPROVED | real: `4aae…`, Omkar's `approve` at his terminal 2026-12-13T07:44:32Z, released 07:45:17Z ([release log](../gate-log/4aae4cb3bfe7fccc-2026-12-13T07-45-17Z-release-live.json "says: APPROVED")); demo §2 and §7 (CONSTRUCTED approver) | `test_valid_yes_is_approved` |

**Who clears it:** Omkar only, by `decide` ([APPROVAL.md §2](../APPROVAL.md#2-the-approval-predicate "says: Who may give it:")). What happens while review is pending: nothing. A proposal waiting for a decision is DEFERRED, and it expires at the earlier of 24 h after it is built and 72 h after its oldest item's liveness observation ([APPROVAL.md §1](../APPROVAL.md "says: the earlier of (a)")); wording corrected 2026-12-13 (review R-5).

**Rollback limits:** a release writes one local file and can be deleted. Nothing external happened, so there is nothing to roll back outside the folder.
