# FRICTIONAL — Job-Search Agent 5

Yudan Zhou (@yudanzhou) · INFO 7375 · 2026-12-13

*Drafted with Claude from this session's record (2026-12-13).*

This log records where the work did not go as planned: who found each problem, what was decided, and where the change shows.

| # | What happened | Who found it | What was decided or changed | Where it shows |
|---|---|---|---|---|
| 1 | The first `gate propose` crashed before making any request. JS4's worker files store postings as a dict, and the gate's tests had assumed a list. | the run | Claude changed the loader to read both. The tests had passed because their fixtures used a list. | `agent/gate.py` `run_postings`; commit `6d75473` |
| 2 | Today's JS4 summary said **"gone 456"**. JS4's S4 counts postings that were already gone on 2026-12-05 again. | Claude, reading the day-3 numbers | The claim was removed from REPORT and replaced by a recomputation. **JS4's code is not fixed.** | CLAIMS X2 |
| 3 | Claude's first correction of #2 was **122**, from 456 − 334. The claim checker recomputed **127**: 5 postings that were "gone from the listing" on 2026-12-05 are listed again today. | the claim checker | Corrected to 127. This also shows why JS4 never called "gone-listing-only" confirmed. | CLAIMS C10, X2; commit `0e7f760` |
| 4 | The link checker's first run found **2 packet links whose quoted text was not in the target**. Claude had written them from memory. | the link checker | Quotes fixed; the first run is kept. | `runs/terminal/linkcheck-first-run.txt` |
| 5 | My review found 3 of 10 proposed items unsuitable, including **item 9, live but closed** (deadline 2026-12-11). | me | I refused the proposal. A deadline rule is listed as not checked. | FAILURE §4, EVAL §3 |
| 6 | I judged items 6 and 8 acceptable, though my own rule says escalate. | the reviewer (#11) | I accept this was my error. | AUDIT-NOTE #11 |
| 7 | I mainly reviewed **Claude's extracted table**, not the postings. That took about 14 minutes against a 30-minute budget. | the reviewer (#13), then my answer | Recorded. A mistake in the table would have passed me. | AUDIT-NOTE #13, DECISION §2 |
| 8 | After the fix for #2 (an approval forces a recheck), the first run of Claude's verification script **made real lookups**: about 24 requests to the allow-listed Greenhouse and Lever APIs, from three checks on approved copies. The script had used the default fetcher. | Claude, reading the result | The script now uses fake fetchers only. The extra requests are counted in REGISTER (about 50 lookups today, not the ≤ 15 I wrote). | `runs/audit/verify_findings.py`; REGISTER §4; AUDIT-NOTE #6 |
| 9 | **Claude's own process recorded `approve by yudan`** on a copy, and the gate accepted it. | Claude, testing review finding #1 | Not fixed. It is the first item under "Not checked". | `runs/audit/verify-before-fixes.txt` |
| 10 | 2 of 5 fixtures fooled the agent: the keyword-stuffed sales job, and the "no sponsorship" sentence in new wording. | the evaluation set | Not fixed; reported. | EVAL §2 |
| 11 | The 12 real evaluation cases were all also rejected by filter v4, so they tested little. | Claude, writing EVAL, and the reviewer (#16) | Stated. | EVAL §2 |
| 12 | The controlled failure was **seeded**. The seeded posting also failed two other rules, so the lookup was not the deciding check. | Claude, writing FAILURE §4, and the reviewer (#7) | Stated in FAILURE and REPORT. | FAILURE §4 |

## Unresolved

- Approver identity (#1).
- Body-level recheck (#3).
- Fingerprint coverage (#4).
- P1 refusing a new proposal (#9).
- A deadline rule; degree and years rules.
- Escalation on any authorisation sentence.
- JS4's gone double-count, and its writes outside the policy (JS4 R7).

## What I accepted, modified and rejected from Claude

- **Accepted:**
  - the gate design;
  - the evaluation set;
  - Claude's proposed judgements on 24 of the 26 findings;
  - the four fixes.
- **Modified:**
  - Claude's table of the 10 postings became **my** decision. I rejected 3 items that Claude's ranking put in the top 10.
  - On #11 and #13, the judgement rests on my own facts.
- **Rejected:** shipping the agent as it is. I chose **narrow**.
