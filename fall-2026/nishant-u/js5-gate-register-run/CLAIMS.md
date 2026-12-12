# CLAIMS — claim-to-evidence graph for FINAL-REPORT.md

Every claim in [FINAL-REPORT.md](FINAL-REPORT.md) is one row: the claim, the mechanism that produced it, the
record that shows it (file and line, or JSON field), who owns the decision it rests on, and what the
record does not settle. A claim with no record is marked **UNSUPPORTED**. Written 2026-12-12 by Claude.
Line numbers are for the files as committed with this one.

"Decision owner: none (computed)" means code produced the fact and no person decided anything. A
*computed* fact can still be wrong; the residual gap says how.

## The graph

| # | Claim (FINAL-REPORT.md line) | Producing mechanism | Evidence | Decision owner | Residual gap |
|---|---|---|---|---|---|
| C1 | GET only, three public boards; never applies, emails, messages or logs in (l. 8) | JS4 allow-list in code; REGISTER's Never list | `agent4/policy.py:7` (`ALLOWED`: three host and path forms); `REGISTER.md:24` (Never); `PLAN.md:54` (refusals) | Nishant U (scope, REGISTER.md:6) | The allow-list is tested offline. No network capture of a live run shows only GETs. |
| C2 | An approval counts only under the typed name "Nishant U" with the typed 12-character prefix; apply writes only if a fresh rebuild matches; the name is not authenticated (l. 12) | `gate.check` (7 conditions), `cmd_apply` rebuild | `APPROVAL.md:12-19`; `agent5/gate.py:102`, `:178`; `agent5/cli.py:93`; `tests/test_js5_cli.py:116-180` | Nishant U (APPROVAL.md) | The approver name is a string a person types. Nothing proves who was at the keyboard. |
| C3 | 7 of 12 skipped (58.3%); 8 (67%) expected (l. 16) | `python -m agent5 evaluate` on E1–E12 | `runs/2026-12-12-eval/results.json` fields `evaluated` 12, `skipped` 7, `skip_rate` 0.5833; `EVALUATION.md:43`; expected `APPROVAL.md:50` | Nishant U (expected outcomes, locked before the run) | 12 hand-picked cases (EVALUATION.md:46). Not a rate for new postings. |
| C4 | E7 kept instead of skip; E9 and E10 kept instead of defer (l. 17) | Same evaluate run, compared with the locked table | `EVALUATION.md:34`, `:36`, `:37`, `:50-52` | Nishant U (the expected outcomes are Nishant U's JS3 judgments) | The comparison is against Nishant U's table, not the world (EVALUATION.md:68). |
| C5 | E5 is constructed; FILTER v2 accepts it; only the authorization check stopped it and escalated to a DSO (l. 19) | `agent3.filter` v2; `agent5/evaluate.py:55` `check_authorization` | `EVALUATION.md:19`, `:32`, `:59`; `runs/2026-12-12-eval/E5-CONSTRUCTED.candidates.json` | Nishant U (constructed the case); a DSO for the wording question (REGISTER.md:33) | 0 of 234 real postings had such wording, so the check has never fired on real data. |
| C6 | Nishant U refused faire:8623235002; later proposals exclude it and say why (l. 23) | `refuse` (recorded); `proposal.build` exclusion | `approved/outcomes.jsonl` line 1 (`outcome` refuse, `entries`, `reason`); `approved/proposals/2026-12-12-r7-live-f915046f2508.json` field `excluded[0]`; `agent5/proposal.py:25` | Nishant U | That record predates `--by`, so it has no `decided_by` field. Its author is named only in the reason text. |
| C7 | The pay contradiction is a producer bug ("$" needed on both amounts); not fixed (l. 25) | P5 producer `PRODUCE_PAY`; checker `PAY-absent` | `agent4/claims.py:207` (pattern), `:267` (falls back to "not stated", terms `["$"]`), `:178` (contradicted); `approved/proposals/2026-11-29-r6-live-c89a63d6a944.json` `entries[4].claims[3]` (`value` "not stated", `verdict` contradicted); text "$164,000 - 225,500" in the r6 faire raw body, job 8623235002 `content` | Nishant U (chose not to fix) | Only one pay fact is known to be affected. Other one-"$" ranges would fail the same way. |
| C8 | After approving d-01 and running r7 (memory v6 → v8), faire:8610263002 left the list and its job URL returned 404 (l. 30) | P3 diff; P4 per-job GET | `runs/2026-12-12-r7-live/W-GH/diff.json` `gone_from_list[1]`; `runs/2026-12-12-r7-live/W-GH/checks.json` `[2]` (`http_status` 404, `outcome` gone); `runs/2026-12-12-r7-live/report.md:32`; `approved/decisions/d-2026-12-12-01.json` `batch_keys[3]` | none (computed); Nishant U triggered it | A 404 says the job URL is gone today, not why. |
| C9 | apply refused with `fingerprint`, no approved file; the prediction held, but `last_seen` changes alone would also have refused (l. 32) | `gate.check` condition 4 at apply | `CONTROLLED-FAILURE.md:19` (reported outcome, from Nishant U's terminal), `:25-26`; no `approved/d-2026-12-12-01.md` exists; offline rebuild reproduced `d0279f09…` (`CONTROLLED-FAILURE.md:23`) | Nishant U (ran apply; the gate refused) | No machine log of this refusal (see C11). The record is Nishant U's terminal output, as reported, plus this rebuild. |
| C10 | The rebuilt batch gained a posting Nishant U never reviewed; the gate has no check for new entries, and the fingerprint mismatch refused it (l. 33) | round-robin `attention.batch` over memory v8 | `CONTROLLED-FAILURE.md:23`, `:27`; `runs/2026-12-12-r7-live/W-ASHBY/diff.json` `new` (cf124dba) | none (computed) | That the gate "blocked" it follows from the fingerprint mismatch. No separate check exists for new entries. |
| C11 | The refusal was not logged; apply now logs every outcome; d-01 not backfilled (l. 34) | `gate.log_apply` from `cmd_apply` (added after the trigger) | `approved/outcomes.jsonl` has no d-01 record; `agent5/gate.py:198`; `agent5/cli.py:100-123`; `tests/test_js5_apply_log.py` (9 tests) | Nishant U (asked for the fix and no backfill) | The d-2026-12-12-02 apply predates the fix too. Its line is the older `approve` record, not an `apply` record. |
| C12 | Nishant U reviewed the r7 proposal and approved d-02; apply wrote the file at 15:40:25Z (l. 38) | `review`, `approve`, `apply` run by Nishant U | `approved/decisions/d-2026-12-12-02.json` (`fingerprint` 77cf7f64…, `typed_prefix`, `recorded_at`); `approved/outcomes.jsonl` line 2; `approved/d-2026-12-12-02.md:7`; `CONTROLLED-FAILURE.md:32` | Nishant U | How the review was done is not recorded; see C12a. |
| C12a | Nishant U read the new posting's full description before approving (l. 39) | Nishant U's statement, relayed by Claude | **UNSUPPORTED.** No file records the reading. | Nishant U | Nishant U's own account (audit A1, acknowledged): the reviews took about 5 minutes for 8 entries and relied partly on Claude's summaries in claude.ai; only cf124dba's full description was read. |
| C13 | 8 postings: 3 faire, 3 instacart, 2 poshmark (l. 40) | `attention.batch` (budget 8, round-robin) | `approved/d-2026-12-12-02.md:15-22`; `approved/decisions/d-2026-12-12-02.json` `batch_keys` | Nishant U (approved) | 14 more accepted entries in the proposal were not shown (budget 8 of 22). |
| C14 | Every one was on its list in r7 (15:31Z); none has a per-job check in any run (l. 42) | P2 list fetch; absence of per-job records | `runs/2026-12-12-r7-live/W-*/raw/*.body` (all 8 ids present); `memory/memory.json` `postings[<key>].status` live and `last_seen` 2026-12-12T15:31:04–07Z; no per-job record (an object with an HTTP status naming one of the 8 ids) in any tracked JSON or JSONL file in this folder, searched 2026-12-12 after audit A15; the first search covered only `runs/*/W-GH/checks.json` | none (computed) | Narrowed claim (see below). Listed is not open, and nothing checked each job directly. |
| C15 | All three faire entries carry a contradicted "offered" sponsorship claim (retirement-plan "sponsor") (l. 43) | P5 producer; checker `SP-benefit-sense` | `approved/d-2026-12-12-02.md:15`, `:18`, `:21` (`sponsorship=contradicted`); `agent4/claims.py:146`; proposal f915046f entries' `claims[claim=sponsorship]` | none (computed) | The checker shows the claim is wrong. It does not show these employers *don't* sponsor visas: that is unstated. |
| C16 | 8618124002 and 8660923002 share title, requisition id 1433 and locations, but not description; 8618151002 (Canada) has the same title and was rejected (l. 49) | Board data as saved; FILTER v2 | `runs/2026-12-12-r7-live/W-GH/raw/01-greenhouse-faire.body` jobs 8618124002, 8660923002, 8618151002 (`title`, `requisition_id`, `location.name`, `content`); `memory/memory.json` `postings["greenhouse:faire:8618151002"].filter_verdict` reject | none (computed); "same opening?" is Nishant U's to decide | Whether they are one opening is not in any record. |
| C17 | 57 of 63 left-the-list Greenhouse postings unchecked → `unconfirmed`; run exit `incomplete` (l. 53) | P4 per-job budget of 6 | `runs/2026-12-12-r7-live/report.md:5-6`; `runs/2026-12-12-r7-live/report.json` `p4_unchecked` 57; `runs/2026-12-12-r7-live/W-GH/checks.json` (63 rows) | Nishant U (set the budget, PLAN.md) | The backlog grows with each run while the budget stays at 6. |
| C18 | Ashby has no per-job check; "absent from the list", never gone (l. 54) | JS4 plan rule #17 | `PLAN.md:32-33`; `agent4/policy.py:7` (no Ashby per-job path) | Nishant U (PLAN.md) | A closed poshmark job and a delisted one look the same. |
| C19 | E7, E9, E10 weaknesses unchecked by any rule; E7 and E9 still `accept` in memory (l. 56) | absence of a rule; FILTER v2 verdicts | `EVALUATION.md:50-52`, `:60`; `memory/memory.json` `postings["greenhouse:faire:8747498002"]` and `["greenhouse:instacart:8372846"]` (`status` live, `filter_verdict` accept) | Nishant U ("don't add rules to fix disagreements") | Either could reach a future review batch. |
| C20 | apply takes `body_sha256` from the decision's run; all 8 entries of the d-01 rebuild carried r6 hashes (l. 58) | `cmd_apply` rebuild with `run_info(decision run_id)` | `agent5/cli.py:93` (`cmd_apply`, `run_info(... decision["run_id"])`); `CONTROLLED-FAILURE.md:29` and its A7 note (all 8 entries) | Nishant U (documented, not fixed) | Same-run decisions are unaffected. The gap needs a decision made before a later run. |

One claim in the final report is UNSUPPORTED: C12a, kept in the report as Nishant U's statement and marked here (revised 2026-12-12, audit A9; this line first said "No claim in the final report is UNSUPPORTED"). One claim in the first draft was also unsupported; it is shown below.

## The orphan claim, removed by narrowing

In the first draft of FINAL-REPORT.md, the shortlist section said:

> **Before:** "Every job on the approved shortlist is live."

| Claim | Producing mechanism | Evidence | Decision owner | Residual gap |
|---|---|---|---|---|
| Every job on the approved shortlist is live. | Read from the `Status` column of `approved/d-2026-12-12-02.md`, which copies `memory.json` status | **UNSUPPORTED.** No per-job check of any of the 8 keys exists in any run (C14). Status `live` in memory means "on the list at the last run" (PLAN.md:9: `last_seen` is "the last run in which it was listed"), not "open now". | — | Everything: the claim is about now, and the only record is from r7. |

"Live" is memory's word for "was on the published list at the last run". It says nothing about any job
being open today. The controlled failure showed a listed posting can be gone 13 days later. The example in the
request said 7 of the 8 had no per-job check. The records show the count is **8 of 8**: 8610263002,
the one batch posting that was checked, is not on the d-02 shortlist.

> **After:** "Every one was on its board's published list in run r7 (2026-12-12, 15:31Z). None of the 8
> has had a per-job check in any run, so whether each is still open now is unchecked." (FINAL-REPORT.md
> line 40–42, claim C14)

## Revisions after the audit (2026-12-12)
Made on Nishant U's verdicts in [packet/audit-note.md](packet/audit-note.md). Rows as first committed are in
commit a7552874.
- **C2 (A10):** the claim now says the name is typed, not authenticated.
- **C10 (A8):** "the gate blocked that too" became "the gate has no check for new entries, and the fingerprint
  mismatch refused it".
- **C12 / C12a (A9):** the reading of the new posting is split out as C12a and marked UNSUPPORTED. The closing
  line no longer says no claim is unsupported.
- **C14 (A15):** the evidence now names the wider search over all tracked JSON and JSONL files (0 per-job
  records for the 8 keys). The first search covered only `runs/*/W-GH/checks.json`. The claim is unchanged.
- **C20 (A7):** all 8 rebuilt entries carried r6 hashes, not just one.
- All "(l. N)" references now point at the revised FINAL-REPORT.md.
