# Approvals · Job-Search Agent 5

Every live step and every gate decision in JS5 needs the student's approval. The approval is given in the chat, before the step runs, and covers what the request names and nothing more. This file quotes each request as Claude Code sent it and each reply as the student sent it, then records what ran under it. The approvals are the student's; Claude Code keeps this record.

## 2026-12-10 · R1 and R2: the live download, and the rule change and run for own-URL lookups

**Asked** by Claude Code in the chat on 2026-12-10, about 21:35 EST. The question box read: "Do you approve live requests R1 and R2 as written?" The two requests, word for word:

> - **R1 `2026-12-10-live-1`:** one live download of the three boards, using the exact addresses from JS2.
>   - Read-only requests: 3 in total, 30 seconds overall, 5 seconds each, one attempt per board.
>   - No change to the agent's memory file. JS2's code reports a run like that as "incomplete", by design.
>   - The downloaded data is saved in the JS5 folder.
> - **R2 `2026-12-10-lookups-1`:** one rule change and one run.
>   - **The rule change:** the agent may also read a single posting's own address on the Anthropic and Databricks boards. Today it may read only the three full board lists.
>   - **The run:** look up postings that your JS4 memory listed on Nov 24 but that are missing from today's download. That's up to 15 per board, picked at random with seed 20261210.
>   - **Controls:** one posting per board that is in today's download, which should come back as still open.
>   - **Limits:** at most 32 read-only requests, one per second, 5 seconds each, one attempt each.
>   - Linear is left out, because its job board has no single-posting address.
>
> The shortlist lookups on Friday and the Saturday recheck will each get their own request later.

**The student's reply**, received by 21:36 EST on 2026-12-10:

> Approved

**What the reply covers.** R1 and R2 exactly as written: the run IDs, the boards, the addresses, the counts and the time limits. On the command line, R2's approval is `--approve 2026-12-10-lookups-1:32`. The reply does not cover the Friday shortlist lookups, the Saturday recheck, or any write to the memory file. Each of those needs its own request.

**How R2's rule is enforced.** `jobwatch/lookup.py` is built test-first: the failing tests in `7cb8c370` and `b18e1ff4`, the code that passes them in `5d98a1ae` and `aa9cbbaa`. Before its first request, it checks four things:
- the approval names this run ID;
- the plan is no longer than the approved count;
- every address in the plan matches `https://boards-api.greenhouse.io/v1/boards/{anthropic|databricks}/jobs/{numeric id}` for the posting it names;
- no address appears twice.

Once running, it waits at least one second between requests, gives each one five seconds, follows no redirect, and stops at the first HTTP 429.

**Ran:** nothing yet. The student's failure prediction comes first; the brief asks for it before the run.
