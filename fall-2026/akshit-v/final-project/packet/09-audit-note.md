# 09 · Audit note

> Claude Code wrote the headings, the questions in *italics* and the "Facts" box at the end (2026-12-20). Every
> answer under a heading is written by Akshit Verma.

## 1. The unresolved audit: what I checked, and how

*How was the sample drawn, and when was it committed relative to your checking? For each company, what did you do
to look for a board? What counted as "missed", and why did you mark six as unknown rather than no?*

## 2. What the misses tell me

*Three boards were never proposed, and all three companies file under a legal name unlike the brand. What does that
say about the exact-name rule and the alias step? Two boards were proposed and refused at G1: Watershed (41 postings
at fetch) and Coursera (0 postings at fetch). Why did you refuse each one at the time, and looking back, was each
refusal right?*

## 3. Other findings a reviewer should see

*Which findings from the evaluation would you want a reviewer to see first, and what do you make of each? For
example: no held-out APPLY-TAILOR, so the pass line can't be judged; Figma's two postings that you judged right
for Jack but that the signed title rule rejects; the development APPLY-TAILOR for a posting in Tel Aviv.*

## 4. An independent review

*Did anyone other than you, or a fresh reviewer session that didn't help build it, review the packet or the run?
If yes: what did you predict they would find, what did they find (their words, saved unchanged, with the date), and
which findings do you judge genuine? If no: say so, and say what that leaves unchecked.*

## 5. The gap account: what this audit could never reach

*What could neither the audit nor the evaluation detect? Think about boards on ATSs other than Greenhouse, Lever and
Ashby, companies whose websites didn't load, postings that changed after the fetch, and whether any employer will
actually sponsor Jack.*

## 6. My decision on the audit

*Given what the audit found, what do you conclude about SponsorScout's coverage, and what, if anything, do you
change or report differently because of it?*

---

## Facts (Claude Code, from the evaluation report and the run files)

- **Sample:** 20 of the 69 development companies without an approved board, seed 7375, committed in `8c5eac1`
  before checking ([eval/audit_companies.sha256](../eval/audit_companies.sha256) <!-- says: "0e691e6cd6065134389da6c021752f203767e7ec4aa56179cb5c644da7a1ecfe" -->).
  Akshit's checks: [eval/audit.csv](../eval/audit.csv) <!-- says: "website did not load" -->.
- **Result:** checked 14, unknown 6. Boards found that SponsorScout doesn't have: 5 of 14, Wilson [0.163, 0.612],
  about 11 to 42 across the 69. Never proposed in this run: 3 of 14, Wilson [0.076, 0.476], about 5 to 33
  ([report](../out/eval/live-3/report.md) <!-- says: "## Unresolved audit (CONTRACT §9)" -->).

| Company (legal name) | Board found by hand | Proposed in live-3 | G1 | Postings at fetch |
|---|---|---|---|---|
| MANGO TECHNOLOGIES INC | jobs.ashbyhq.com/clickup | no | | |
| DEEPFRAUD TECHNOLOGIES INC | job-boards.greenhouse.io/evolutioniq | no | | |
| FUELCOMM INC | job-boards.greenhouse.io/stackline | no | | |
| WATERSHED TECHNOLOGY INC | jobs.ashbyhq.com/watershed | yes | refuse | 41 |
| COURSERA INC | job-boards.greenhouse.io/coursera | yes | refuse | 0 |

- **Other findings:** held-out APPLY-TAILOR 0 (pass line cannot judge); company agreement 29 of 30 (FIGMA INC:
  labeled APPLY-TAILOR, verdict NETWORK); the two postings labeled as qualifying, "Applied Data Researcher" and
  "Security Scientist", both fail the title rule; development APPLY-TAILOR HUMAN INC rests on a posting in Tel Aviv,
  Israel (TC-27's known limit) ([07 · Evidence](07-evidence.md) <!-- says: "## A known limit that occurred" -->).
- **Review so far:** no review by anyone outside the build is recorded in this repository yet.
