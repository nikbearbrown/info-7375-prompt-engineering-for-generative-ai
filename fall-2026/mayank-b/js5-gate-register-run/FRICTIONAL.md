# FRICTIONAL.md: JS5 honest log

The narrative below is Mayank's own words only. Claude Code asked each question as an open question, without options, and pasted his reply verbatim with the UTC time it recorded it. Spelling is left as he typed it.

## Mayank's account

### a. The gate refused your F1 approval: 63/63 changed, and all 10 approved items changed only their timestamp. What did you expect, and what did you think?
_pending_

### b. You opened 5161402008 in a browser and it was gone. What did that tell you that the API's 404 didn't?
_pending_

### c. Before typing the approve command, what did you actually read on the review sheet, and for how long? The --confirm value was already in the command Claude gave you: does typing it prove you read anything?
_pending_

### d. Where did working with Claude Code slow you down or feel wrong this week?
_pending_

### e. What would you NOT let this agent do in your own job search, and why?
_pending_

### f. One thing you'll do differently for the final project.
_pending_

## Facts table (compiled by Claude Code from commit times, `date -u` records and run files; no feelings or judgments)

Dates ET, 2026-12-10 unless noted.

| Time (ET; bounds from `date -u` records and commit times) | What happened | Evidence |
|---|---|---|
| after 03:41 | Claude Code sent the question sheet G1–G9, R1–R5, F1, A1 | [notes/JS5-QUESTIONS.md](notes/JS5-QUESTIONS.md) |
| before 03:57:35 | Mayank answered `all★` | [notes/answers-chat-2026-12-10.txt](notes/answers-chat-2026-12-10.txt) |
| before 04:13:45 | Claude Code found that G1's rule would drop about 20 research roles, and that its E7 example was wrong; Mayank chose "Need Engineer/Scientist" and accepted the 5 fill-ins | same file, second exchange |
| 04:13:51 / 04:20:14 / 04:20:59 | CP1 `58b2c9e4`: docs locked before code; CP2 `15753338`: code + 33 tests (the H-1B gap found by the first test run); CP3 `ea471901`: stale proposal + eval 9/10 | `git log` |
| 04:39:38 | Mayank ran `decide` in his terminal: the F1 trigger | [decisions/D-20261210T093938Z-8216816a.json](decisions/D-20261210T093938Z-8216816a.json) |
| 04:41:32 | execute: REFUSED, 63/63 changed, 9 dead, the 10 approved changed only a timestamp | [CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md) |
| 04:39:38–04:41:32 (with the message saying I had run decide) | Mayank asked: "fix H-1B gap now"; "NYC jobs are fine as relocation is fine" | [notes/f1-chat-2026-12-10.txt](notes/f1-chat-2026-12-10.txt) |
| 04:41–04:48:47 (CP5) | Tests first: 4 failed → fix → a second bug ("No visa sponsorship" read as mixed) → fixed → Mayank chose to drop `updated` from the fingerprint and keep SF/Boston | [notes/fixes-tests-before-2026-12-10.txt](notes/fixes-tests-before-2026-12-10.txt) |
| 05:03:33 (sheet built 04:48:26) | Mayank ran `decide` (approve); what he read is his answer c above, not a record | [decisions/D-20261210T100333Z-cfcc24f7.json](decisions/D-20261210T100333Z-cfcc24f7.json) |
| 05:03:49 / 05:04:07 | execute: WRITTEN; a second use was REFUSED | CP7 `5ceb2bf4` |
| 2026-12-13, before 20:08 ET | Mayank opened https://job-boards.greenhouse.io/anthropic/jobs/5161402008 in a browser: "this link is no longer active" | [notes/browser-check-mayank-2026-12-13.txt](notes/browser-check-mayank-2026-12-13.txt) |
