# The tool evidence matrix and the checks that ran: Job-Search Agent 4

Every JS4 run's summary makes the claims below, and the checker, `tools/check_claims.py`, checks each one from the
saved files alone. It imports only the standard library and nothing from the agent; its readers, sentence splitter,
state table and patterns are its own, and it never reads `diff.json`. The first five columns are PLAN.md's matrix,
shortened; it was written before any JS4 run (v1.0 `dca35b1`, which I approved in `cc7c956`). The last column is my
call on each check's independence, made on 2026-11-28 after both live runs, word for word (the dash after each call is
written as a colon).

"Blocking" means a failure, or no result, refuses the run before it writes anything (exit refused-evidence, code 5).

## The matrix

| # | Claim (made by) | The check | The failure it catches | Why it fails differently | Blocking | Independent? My call |
|---|---|---|---|---|---|---|
| 1 | Each board was read or unverified (S2) | its own reading of each saved answer: the status, the JSON, a postings list with ids | a board reported read whose answer could not have been read | its own parser on the raw bytes, not the loop's | yes | Partly: The checker reads the saved answer independently, but it relies on the agent's recorded status code and cannot fetch the board again. |
| 2 | The counts: postings, new, gone (S3, summed by S5) | recounted from the raw answers and the memory version read, never from `diff.json` | a summary whose number differs from the trace, and a diff bug that `diff.json` and the summary share | it counts from the sources the agent started from | yes | Independent: It recounts directly from the saved answer and memory instead of trusting the agent's numbers. It also caught the planted 99-versus-0 error. |
| 3 | The counts: kept, rejected, I cannot tell (S4, summed by S5) | compared with `verdicts.json`; the three must add up to the postings | a copying error between S4 and S5, and a lost "I cannot tell" posting | a copying check only: it cannot re-run FILTER.md, so a wrong verdict passes | yes | Not: It only checks whether the filter's decisions were copied correctly. It cannot catch a wrong filter decision. |
| 4 | A posting is new (S3) | the id is in today's answer and not in the memory version read | a diff bug, a memory read from the wrong version, an id listed twice | it reads the version file and the answer directly | yes | Independent: It independently compares today's answer with the saved memory to determine whether a posting is new. |
| 5 | A posting is gone (S3) | the id is listed in the memory version read and missing from today's answer | a gone posting reported live, or a live one reported gone | the same direct reading, in the other direction | yes | Partly: It checks the comparison independently, but both treat a temporary disappearance as a gone posting. |
| 6 | A posting is live (S3) | the id is in today's answer, and on Ashby `isListed` is true there | a line built from memory alone | it reads today's answer, not the memory | yes | Partly: It checks the posting against the answer and the board's listed status, but neither can detect a closed job that is still listed. |
| 7 | The location (S4, rule R2) | its own reading of the raw location fields, with its own state table and the persona's places | a misread or invented place, a wrong category | its own table and lookup, not R2's parser | no | Partly: It uses its own location checker, but shares the same persona, location fields, and field assumptions. |
| 8 | The work-authorization wording (S4, rule R5) | lists every sentence matching its own broader pattern; the claim fails if one is not on the line | a status sentence R5's phrases miss, and a quote cut short or made up | its own pattern over the raw text, not R5's phrase lists or sentence splitter | no | Partly: Its sentence splitter and word list are separate, but both can miss authorization wording that matches neither list. |
| 9 | The pay (S4, from the description) | the sentence is in the posting's text, matches its own pay pattern, and its amounts equal the line's, with units | a misread amount, a range from another posting, a dollar sentence that is not pay | number-for-number comparison with a pay pattern of its own | no | Partly: It uses a separate pay pattern, but pay missing from the posting text remains invisible to both. |

**10. The two watchers as checks on each other.** My call: Not: Both watchers use the same program, laptop, internet
connection, and rules. They cannot independently validate each other, and one outage stopped both.

By my calls, 2 of the 10 are independent (rows 2 and 4), 6 are partly independent, and 2 are not.

## What no check here catches

From PLAN.md, written before the runs: a closed job its board still lists; a job reposted under a new id; a memory
that was wrong before the run; wording in neither the agent's nor the checker's patterns; pay published outside the
description; FILTER.md's own verdicts; text that is true on the board and false in the world. These are in the
sign-off's "Not checked" (`js4/SIGNOFF.md`).

## The checks that ran

Each run folder holds the checker's output as `evidence.json`.

| Run | When (ET) | Checks | Passed | Failed | The run's exit |
|---|---|---:|---:|---:|---|
| The outage attempt, W1 (`runs/2026-11-26T051113.853509Z-W1`) | 2026-11-26 12:11 AM | 1 | 1 | 0 | incomplete (1): OpenAI unverified, no answer from the board |
| The outage attempt, W2 (`runs/2026-11-26T051113.854261Z-W2`) | 2026-11-26 12:11 AM | 3 | 3 | 0 | incomplete (1): all three boards unverified |
| Live day 1, W1 (`runs/2026-11-26T054502.389948Z-W1`) | 2026-11-26 12:45 AM | 176 | 176 | 0 | finished (0) |
| Live day 1, W2 (`runs/2026-11-26T054502.390755Z-W2`) | 2026-11-26 12:45 AM | 31 | 31 | 0 | incomplete (1): only the fake board, HTTP 404 |
| Live day 2, W1 (`runs/2026-11-28T235430.917309Z-W1`) | 2026-11-28 6:54 PM | 6 | 6 | 0 | finished (0) |
| Live day 2, W2 (`runs/2026-11-28T235430.917309Z-W2`) | 2026-11-28 6:54 PM | 12 | 12 | 0 | incomplete (1): only the fake board, HTTP 404 |
| The planted error (`runs/demos/js4-planted-error/run`) | staged 2026-11-25 | 11 | 9 | **2** | **refused-evidence (5)** |
| The stale write, run A (`runs/demos/js4-stale-write/runs/2026-11-25T104844.526954Z-W2`) | staged 2026-11-25 | 11 | 11 | 0 | refused-stale (6), by the memory's exclusive create |
| The stale write, run B (`runs/demos/js4-stale-write/runs/2026-11-25T104846.367297Z-W2`) | staged 2026-11-25 | 11 | 11 | 0 | incomplete (1) |
| The injection (`runs/demos/js4-injection/runs/2026-11-25T104927.685037Z-W2`) | seeded 2026-11-25 | 16 | 16 | 0 | incomplete (1) |
| The premortem, run 1 (`runs/demos/js4-premortem/runs/2026-11-26T042801.373555Z-W1`) | staged 2026-11-25 | 119 | 119 | 0 | none: stopped on purpose between the notes and the memory |
| The premortem, run 2 (`runs/demos/js4-premortem/runs/2026-11-26T042823.814434Z-W1`) | staged 2026-11-25 | 119 | 119 | 0 | finished (0) |

On the six live runs, 229 checks ran and all passed:

| Claim | Board status | Postings | New (count) | Gone (count) | Kept, rejected, cannot tell | New | Gone | Live | Location | Work authorization | Pay |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Checks | 12 | 6 | 6 | 6 | 6 | 7 | 158 | 7 | 7 | 7 | 7 |

On day 1, the 7 posting lines (OpenAI's new kept postings) were all in a preferred place, none had work-authorization
wording by either side's patterns, and none had pay in its text by either side's patterns.

### The planted error, caught

A copy of the code with the summary's new-postings count fixed at 99 replayed the saved answers of
`runs/2026-11-20T114036Z` as W2. The checker, unchanged, recounted from the saved answers and memory version 0, and
failed both blocking claims (`runs/demos/js4-planted-error/run/evidence.json`, word for word):

- counts.new on greenhouse-verkada: "the summary says 99, but 0 ids in the answer are not seen in memory version 0"
- counts.new on lever-palantir: "the summary says 99, but 0 ids in the answer are not seen in memory version 0"

The run was refused (refused-evidence, code 5), and nothing was written to that sandbox's memory or notes.

### What the output looks like (live day 1, W1, OpenAI, word for word)

| Claim | The checker's reason |
|---|---|
| Board status | read: HTTP 200, JSON, 876 postings, each with an id (attempt 1) |
| Postings | the saved answer lists 876 postings |
| New (count) | 195 ids in the answer are not seen in memory version 0 |
| Gone (count) | 136 ids listed in memory version 0 are not in the answer |
| Kept, rejected, cannot tell | a copying check only (the checker cannot re-run FILTER.md, so a wrong verdict passes): the summary's 87 kept, 789 rejected and 0 cannot tell match verdicts.json and add up to 876 |
| New | the id is in the answer and not seen in memory version 0 |
| Live | the id is in the counted answer with isListed true |
| Location | preferred (San Francisco: preferred) |
| Work authorization | every one of the 0 sentence(s) the checker's pattern finds is on the line, and every claimed sentence is in the text |
| Pay | no pay in the claim and none in the text by the checker's pattern |
| Gone | listed in memory version 0 and not in the answer |

## My recomputation

On 2026-11-28 at 8:26 PM ET I reran the checker myself on both day 2 runs and compared its output with the saved
files. Both were byte for byte the same:

```bash
for r in W1 W2; do python3 -I tools/check_claims.py runs/2026-11-28T235430.917309Z-$r | cmp - runs/2026-11-28T235430.917309Z-$r/evidence.json && echo "$r: same as the saved check output"; done
```

```text
W1: same as the saved check output
W2: same as the saved check output
```
