# FRICTIONAL — Job-Search Agent 4

An honest, dated log of 2026-12-06 (ET), including what went wrong and what is unresolved. Lavanya R.

**How this was written:**
- The dated entries below were drafted by Claude from the commits, logs and outputs they cite (commit hashes in brackets). I read them and corrected them.
- The section "In my own words" is mine.

## In my own words (Lavanya R)

*(to be written by me)*

- **What surprised me most:**
- **What was hard, and what I did:**
- **What I checked myself:**
- **What I still don't understand:**

## 15:55 — starting late, and starting from JS3

- **Situation:** the assignment was due tonight and no JS4 work existed at 15:55.
- **Slowing down:** I asked Claude to slow down and explain the assignment and the steps before doing more. It had started asking me design questions before I understood what JS4 was.
- **Start:** JS3 copied unchanged [4484358]. The first test run failed (1 failure, 17 errors) because the copy left out FILTER.md, `mcp/` and `prompts/`, which the JS3 tests read. Once those were copied, all 150 passed.

## 16:00 — the plan, and a review that couldn't run the way it was planned

- PLAN.md v0 committed before anything ran [9184382].
- **Unexpected:** the review was meant to be a tool-free `claude -p` call, saved with its envelope. It failed twice: "Invalid API key" (the desktop app's own key leaked into the command), then "OAuth session expired" [logs/js4-00].
- **Response:** the review was done by a fresh Claude subagent given only the plan, and is saved verbatim [aa71a68].
- **The review found 13 weaknesses.** I accepted Claude's recommendation on each, partly rejecting W10.
- **The counterexample I chose, CE1, is the thing that had just happened to me:**
  - `claude --version` works when no call can;
  - a plan that only checks the version would lose a whole day's new postings without any check failing.
- **It changed the gate:** a real probe call [adc8ed2].

## 16:23–16:28 — logging in was harder than expected

- **Unexpected:** after I logged in, `claude auth status` in my Terminal said `loggedIn: true`, but calls still failed. The status came from an `ANTHROPIC_API_KEY` line in my `~/.zshrc`, which is 26 characters, not a real key.
- **What I did:** `unset ANTHROPIC_API_KEY`, then `claude auth login` with my NEU account. A probe answered `PROBE-OK` at 21:28 UTC.
- **Learned:** "logged in" from a status command is not evidence that a call will work.
- **Unresolved:** the line is still in my `.zshrc`.

## 16:23 — the premortem

- I picked "lost update" from three ideas Claude offered, so the wording is Claude's.
- It was committed [61877ad] before any worker ran and before the trigger.

## 16:31 — my own check stopped my first run

- **Tried:** day 1, the replay of my real 11-24 collection.
- **What happened:** the S3 edge check refused to write memory. The plan's equation had no term for the first day, so 3,117 postings "came from nowhere" [logs/js4-01].
- **Response:** a test first [9ac8028], then the fix [e18fee1]. PLAN.md §10 records it as a decision reopened by a later finding. The v1 text was not edited to look as if we had known.

## 16:31–16:37 — the runs

- **Day 2, live:** 288 new postings and 284 absent compared with 11-24 [1e2bbab].
- **Fresh is not true:** memory said 3,117 were live, but 284 weren't listed any more. Seven of those return 404 when looked up directly.
- **Only 1 posting made the shortlist:**
  - worker A kept 2 of 288;
  - B said yes to 1 of those 2 [62ebd95];
  - so the Claude claims were checked on one posting.
- **The planted errors were all caught** (Notion 16 → 99, a fake pay range, a fake location).
- **The premortem trigger matched the prediction.** In the wrong version, B erased A's notes. In my design, B's write was rejected and B redid only its own notes.
- **The injection test:** Claude ignored the planted instruction. Claude then pointed out that if it had obeyed, its quote was real posting text and would have passed my check. I'm recording that as a gap, not a success.

## ~16:40 — the footer again

- Checking A's score on the one shortlisted posting showed that the "About Databricks" footer gives it 1 S2 point and 3 of its 6 skill matches.
- Without the footer the score is 4, below the threshold.
- I recorded this false friend in JS3 and didn't fix it, and now it decides my only shortlisted posting.

## What I accepted, modified or rejected from Claude

See SOURCES.md. *(to be completed by me)*
