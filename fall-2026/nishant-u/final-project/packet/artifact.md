# artifact — Final Project (nishant-u)

*Final project: see [Final project update (2026-12-18)](#final-project-update-2026-12-18) at the end. The sections before it are the JS5 record of 2026-12-12, kept as committed.*

Part of the ten-document packet. Drafted by Claude on 2026-12-12 for Nishant U to review.

## The usable output
[`approved/d-2026-12-12-02.md`](../approved/d-2026-12-12-02.md): the approved shortlist of 8 postings
([approved file: "Fingerprint: 77cf7f644b57d4ecb656918761817d3419ddb4f18794cf33d554f78b553adb7b"](../approved/d-2026-12-12-02.md#L8)),
approved by Nishant U and written by the gate at 15:40:25Z on 2026-12-12. Each row lists the claims and
their verdicts. The full claims with evidence are in the proposal it was built from:
[`approved/proposals/2026-12-12-r7-live-f915046f2508.json`](../approved/proposals/2026-12-12-r7-live-f915046f2508.json).

## How to reproduce it (offline, no network)
```bash
# shows the same 8 entries and the same batch fingerprint prefix, 77cf7f644b57
python -m agent5 review --proposal approved/proposals/2026-12-12-r7-live-f915046f2508.json
# all tests
python -m unittest discover -s tests -t .
```
Rebuilding the proposal needs memory v8 (`memory/memory.json` at commit 8633b6eb) and the r7 run folder.

## How it is meant to be used, and its limits
- Nishant U reads it and decides what, if anything, to do. The agent sends nothing.
- **It expires** at 2026-12-14T15:34:29Z
  ([approved file: "expires: 2026-12-14T15:34:29+00:00"](../approved/d-2026-12-12-02.md#L11)), or earlier
  under [APPROVAL: "or earlier if a later run changes the memory record of any posting on it"](../APPROVAL.md#the-proposal).
  Any later live run changes `last_seen`, so the next run ends it. After that it is a record, not a current approval.
- "live" in its Status column means "on the published list at the r7 run". None of the 8 had a per-job
  check ([CLAIMS: "Every one was on its list in r7"](../CLAIMS.md#the-graph)).
- **Every faire row has a known defect.** All three carry a contradicted sponsorship claim
  ([FINAL-REPORT: "sponsorship claim of"](../FINAL-REPORT.md#the-approved-shortlist)). Two of them
  (8618124002 and 8660923002) may be one opening
  ([FINAL-REPORT: Duplicate titles](../FINAL-REPORT.md#duplicate-titles)). Two (8660923002 and 8396231002)
  were JS3 audit cases of weak skill support (below), the same kind of weakness as E9, which was expected
  to be deferred. No re-review of these rows is recorded.

## Earlier artifacts it replaces
JS3's shortlist, with its audit cases ([SHORTLIST](../SHORTLIST.md#relevance-is-not-entailment)). Two of
its cases name postings on this shortlist: faire:8660923002 under "one option among several", and
faire:8396231002 under "SQL or Excel"
([SHORTLIST: "faire:8396231002"](../SHORTLIST.md#case-3-a-skill-offered-as-one-option-among-several-c2-faire8660923002-and-faire8856357002)).

## Revisions after the audit (2026-12-12)
Made on Nishant U's verdicts in [audit-note.md](audit-note.md#findings-and-my-judgments). Text as first committed is in commit 91368ec9.
- **C9.** Before: the limits named the duplicate titles and the sponsorship claims, not the JS3 weak-support cases, and did not say that every faire row has a known defect.
- **B1.** Added APPROVAL's "or earlier" expiry clause.

## Final project update (2026-12-18)

*Drafted by Claude Code on 2026-12-18 from the records, for Nishant U to review.*

- **The usable output is still `approved/d-2026-12-12-02.md`, as a record.** It expired at
  2026-12-14T15:34:29Z. **The final project's usable output is `approved/d-2026-12-17-01.md`**: 2 postings
  (faire 8618124002, instacart 7793089), approved by Nishant U and written by `apply --live` at
  2026-12-18T04:46:21Z after the live re-check (commit `bc15696e`;
  [CONTROLLED-FAILURE-FINAL.md](../CONTROLLED-FAILURE-FINAL.md#results-written-after-the-trigger)).
  *(Revised 2026-12-18 (final audit B2, Nishant U's verdict: genuine, revise) B2. Before: "No shortlist has been approved in the final project yet. The next one would come
  from the controlled-failure steps")*
- **How to run the system:** [README.md](../README.md#commands-from-a-fresh-clone), tested from a clean clone
  ([STRANGER-RUN.md](../STRANGER-RUN.md)).
- **Also usable:** the review page (`python -m agent5 review-page --proposal <file>`), and the held-out result
  ([EVALUATION-FINAL.md](../EVALUATION-FINAL.md)).
