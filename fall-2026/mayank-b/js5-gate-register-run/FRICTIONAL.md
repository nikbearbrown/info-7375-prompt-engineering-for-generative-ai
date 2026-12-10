# FRICTIONAL.md: JS5 honest log

*Entries 1–4 are Mayank's, chosen or written by him: _pending_ ([notes/DECISION-OPTIONS.md](notes/DECISION-OPTIONS.md) §F). The trace below lists what happened, with commits and files. Claude Code compiled it from the records; it holds no feelings or judgments on Mayank's behalf.*

### 1. What I expected vs what happened
_pending (Mayank)_

### 2. Friction and what I did about it
_pending (Mayank)_

### 3. Accepted / modified / rejected from Claude
_pending (Mayank)_

### 4. What I still don't understand, and what is unresolved
_pending (Mayank)_

### 5. Trace (dates ET, 2026-12-10)

| Time (ET; bounds from `date -u` records and commit times) | What happened | Evidence |
|---|---|---|
| after 03:41 | Claude Code sent the question sheet G1–G9, R1–R5, F1, A1 | [notes/JS5-QUESTIONS.md](notes/JS5-QUESTIONS.md) |
| before 03:57:35 | I answered `all★` | [notes/answers-chat-2026-12-10.txt](notes/answers-chat-2026-12-10.txt) |
| before 04:13:45 | Claude Code found that G1's rule would drop about 20 research roles, and that its E7 example was wrong; I chose "Need Engineer/Scientist" and accepted the 5 fill-ins | same file, second exchange |
| 04:13:51 / 04:20:14 / 04:20:59 | CP1 `58b2c9e4`: docs locked before code; CP2 `15753338`: code + 33 tests (the H-1B gap found by the first test run); CP3 `ea471901`: stale proposal + eval 9/10 | `git log` |
| 04:39:38 | I ran `decide` in my terminal: the F1 trigger | [decisions/D-20261210T093938Z-8216816a.json](decisions/D-20261210T093938Z-8216816a.json) |
| 04:41:32 | execute: REFUSED, 63/63 changed, 9 dead, the 10 approved changed only a timestamp | [CONTROLLED-FAILURE.md](CONTROLLED-FAILURE.md) |
| 04:39:38–04:41:32 (with the message saying I had run decide) | I asked: "fix H-1B gap now"; "NYC jobs are fine as relocation is fine" | [notes/f1-chat-2026-12-10.txt](notes/f1-chat-2026-12-10.txt) |
| 04:41–04:48:47 (CP5) | Tests first: 4 failed → fix → a second bug ("No visa sponsorship" read as mixed) → fixed → I chose to drop `updated` from the fingerprint and keep SF/Boston | [notes/fixes-tests-before-2026-12-10.txt](notes/fixes-tests-before-2026-12-10.txt) |
| 05:03:33 (sheet built 04:48:26) | I read the review sheet and ran `decide` (approve) | [decisions/D-20261210T100333Z-cfcc24f7.json](decisions/D-20261210T100333Z-cfcc24f7.json) |
| 05:03:49 / 05:04:07 | execute: WRITTEN; a second use was REFUSED | CP7 `5ceb2bf4` |
