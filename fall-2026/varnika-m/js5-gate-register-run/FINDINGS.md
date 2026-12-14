# FINDINGS — what went wrong or surprised me while building JS5, in order

Each finding says who found it, when, what changed, and the evidence. Times are Eastern, 2026-12-13.

## F1. The escalation flag escalated postings that say a clearance is *not* needed (found ~20:05, before any decision)

- **Found by:** Claude Code, in the first dry run of `js5/propose.py` (nothing written): **all 10** batch items and 35 of 44
  shortlisted were flagged.
- **What the text said:** three of the ten say "Active US Security clearance, or eligibility and willingness to obtain a
  US Security clearance **is beneficial but not necessary**". With every item flagged, I could not have approved
  anything: the gate would refuse by accident, not by judgment.
- **Change:** `js5/flags.py` v2 ignores a match when the next 120 characters, up to a full stop, say beneficial / not
  necessary / not required / a plus / preferred.

## F2. The F1 fix dropped a real requirement (found ~20:08, before any decision)

- **Found by:** Claude Code, by reading the two postings that lost their flag between v1 and v2.
- **What the text said:** rank 26, "Forward Deployed Software Engineer - Warp Speed": "What We Require **U.S. Person
  Required** 1+ years ... Strong engineering background, **preferred** in fields such as ...". The posting's list items
  have no full stops, so the window ran into the next line's "preferred".
- **Change:** v3 also ends the window at "require..." or "what we ...". Rank 26 is flagged again; rank 33 ("is beneficial
  but not necessary") stays unflagged, which is right.
- **Result:** 7 of the 10 batch items and 31 of 44 shortlisted carry a flag.
- **Still open:** the flag is a word pattern. It will miss a requirement phrased in words it does not know, and it may
  still drop one that has "a plus" nearby. The must-skip set (`eval/`) tests it on real postings.

## F3. The first re-check in the smoke test was refused, correctly (found ~20:15, scratch copy, stub answers)

- In a scratch copy with stub answers (not kept), `apply` refused on **A7**: the re-check used the proposal's own fetch,
  which started *before* the decision. That is APPROVAL.md A7 working: a re-check must be a new fetch, after my decision.
- The same run showed that the re-check's own parser and the agent's parser give the **same** `raw_job_sha256` for the
  three postings, so a "CHANGED" result later would mean the board changed, not that the two programs disagree.
