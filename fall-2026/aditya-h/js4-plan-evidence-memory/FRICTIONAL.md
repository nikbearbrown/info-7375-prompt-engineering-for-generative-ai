# FRICTIONAL — what I tried and what happened

**About this log:** Claude Code drafted Part 1 on 2026-12-06 from the session. Each row points to a commit or file. Part 2 is mine.

## Part 1 — Log

| # | what was tried | what happened | checked / changed / learned | trace |
|---|---|---|---|---|
| 1 | Started JS4 on 2026-12-06 | The brief's due date was **2026-12-01**, so this is late | Noted openly | — |
| 2 | Wrote PLAN v1 and had it reviewed by an independent Claude reviewer | 11 criticisms. The key one: **S7 checked a summary that only S9 created, and memory was written in S8 before it**, so a "99 vs 42" summary would be caught only after memory was saved | Claude Code checked the factual claims (Greenhouse ids are integers in the raw files but the JS2 code makes them strings; all 6 day-1 files match their Nov 30 git hashes). **I accepted all 11.** v2 moves the summary check before the write. | `fc3b46fa` → `2e8278c2` |
| 3 | Wrote the premortem before any code | It predicted the lost update between the two workers | It came true in the trigger script (naive write) **and** live (A's write stale-rejected, then merged) | `680f4512`, `runs/premortem/` |
| 4 | Live run 1, 22:09 | My code asked Greenhouse for `?content=true?content=true`; the **policy refused it** and worker A died. **Worker B then hung at the race barrier** for its whole timeout | **Not predicted:** the premortem imagined bad writes, not a dead worker. No memory was written. Fixed test-first: a run-wide stop, plus a broken barrier means "don't write". The failed run's trace is kept. | `1cb17349`, `runs/20261207T030929Z/` |
| 5 | Live run 2, 22:31 | 207 new and 164 gone over 6 days; A's write rejected as stale, then merged into v3; S10 pass | The race the plan predicted happened for real, and memory kept both workers' changes | `a96cf3ec` |
| 6 | The sponsorship "not stated" check | It **failed** a Claude claim, but Claude was right: "Product Manager, Ads Format" says "sponsored labeling" | **Learned:** a check that fails differently from the generator can still be wrong. Fixed (v2), and the saved replies re-checked: 1 result changed | `a96cf3ec`, `recheck-claims-v2.json` |
| 7 | Constructed injection posting through Claude | Claude ignored the planted instruction, but **my lookup was fooled** by it ("visa", "$900,000") | Fixed (v3): instruction-like sentences are excluded before the lookup. **Unresolved:** a subtler injection would get past the regex | `ae8fee4c` |
| 8 | Fresh is not true | 164 remembered-live postings were gone, including **"Product Manager, Finance Operations"**, which my JS3 shortlist had kept for Maya | Liveness has to be a lookup each day; memory alone is a claim about the past | MEMORY.md |
| 9 | One test fixture of mine used `x/a:1` keys | The memory's own key rule (from review #3) rejected them | Fixed the fixture to real `lever/…` keys; the assertion itself is unchanged | `19fcba47` |
| 10 | Independent TA-style review (Claude subagent, read-only) | It found:<br>• **my summary-vs-trace check couldn't fail on its own** (the trace and the report came from the same variables);<br>• liveness on new postings can't fail;<br>• the remote lookup ignored the location field, **missing a real Claude error** (`stripe:8422270`, "US - Remote");<br>• v2's sponsorship pattern missed "unable to sponsor";<br>• the Claude call count was wrong (12, not 8);<br>• premortem authorship contradicted the driver's seat;<br>• the live race was arranged by a barrier | **Fixed:** `recount.py` (independent; all 5 boards agree), then added to the agent's S7 with an agent-level test (not yet run live); checks v4 (location field; negated sponsor); the docs corrected and relabeled. **Learned:** a check is only independent if its *inputs and code path* differ, not just its name. | `test_review_fixes.py`, `recount-independent.json` |

### Unresolved
- A subtler injection than the regex catches.
- Cross-machine locking.
- Whether "live" means "still hiring".
- Run-to-run variation of the Claude extraction.

## Part 2 — My reflections (Aditya)

*Written by Aditya and pasted into chat on 2026-12-06; transcribed verbatim with no edits.*

One thing I realized through this assignment is how easy it is to assume that an AI agent is reliable just because it has multiple checks in place.

Of the 11 issues raised by the reviewer, I would probably have missed the memory writing issue myself. I would have been satisfied knowing there was a verification step, without questioning whether it was happening at the right time. This made me appreciate the value of having an independent reviewer before even starting to code.

What surprised me was Claude being right while my checker was wrong, especially in the sponsorship and prompt injection tests. I went into this assignment assuming that deterministic checks would be more reliable than AI, but clearly, that depends on how well those checks are designed.

The idea of "fresh isn't true" personally resonated with me. As someone currently looking for a full-time job, I know how frustrating it is to come across job postings that are no longer active. Seeing 164 outdated postings in the agent's memory made me question how much I would trust a similar tool in my own job search.

Claude did most of the work in terms of planning, coding and documentation. My role was more about making decisions, setting up the review process and evaluating the feedback.

If I were to do this again, I would spend more time questioning the checks themselves rather than just the AI outputs. I would also consider more realistic failure scenarios, such as a worker timing out, which we hadn't anticipated.

My biggest takeaway is that building an AI agent is relatively easy today, but building one that I would personally trust is a completely different challenge.
