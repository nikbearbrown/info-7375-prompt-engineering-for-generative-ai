# artifact — Job-Search Agent 5 (nishant-u)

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
  ([approved file: "expires: 2026-12-14T15:34:29+00:00"](../approved/d-2026-12-12-02.md#L11)). After that
  date it is a record, not a current approval.
- "live" in its Status column means "on the published list at the r7 run". None of the 8 had a per-job
  check ([CLAIMS: "Every one was on its list in r7"](../CLAIMS.md#the-graph)).
- Two rows may be one opening ([FINAL-REPORT: Duplicate titles](../FINAL-REPORT.md#duplicate-titles)), and
  three rows carry a contradicted sponsorship claim
  ([FINAL-REPORT: "sponsorship claim of"](../FINAL-REPORT.md#the-approved-shortlist)).

## Earlier artifacts it replaces
JS3's shortlist, with its audit cases ([SHORTLIST](../SHORTLIST.md#relevance-is-not-entailment)). Two of
its cases name postings on this shortlist: faire:8660923002 under "one option among several", and
faire:8396231002 under "SQL or Excel"
([SHORTLIST: "faire:8396231002"](../SHORTLIST.md#case-3-a-skill-offered-as-one-option-among-several-c2-faire8660923002-and-faire8856357002)).
