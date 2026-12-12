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

**When.** At 21:48 EST the student wrote "Lets do it today only after 12 AM", so nothing ran that evening. By 23:33 EST, asked whether the run IDs should carry the Dec 11 date, the student wrote "Do both dec 10th and dec 11th". Claude Code read this as R1 and R2 tonight, before midnight, under the approved IDs, plus the same pair again on Dec 11 (R3 and R4, below), and said so in its reply. The student's next reply approved R3 and R4.

**Ran:** nothing. R1 and R2 needed the student's failure prediction first, and it had not arrived by midnight, so they did not run on Dec 10. Claude Code's 23:34 message said that in that case only the Dec 11 pair would run. R1 and R2 will not run under their Dec 10 IDs; R3 and R4 take their place.

## 2026-12-10 · R3 and R4: the same download and lookups again, on Fri 2026-12-11

**Asked** by Claude Code in the chat on 2026-12-10, about 23:35 EST. The question box read: "Approve the Dec 11 pair (R3, R4) as written?" The two requests, word for word:

> - **R3 `2026-12-11-live-1`:** the same live download as R1, on Fri 2026-12-11.
>   - It reads the three boards at the exact addresses from JS2.
>   - Read-only requests: 3 in total, 30 seconds overall, 5 seconds each, one attempt per board.
>   - No change to the agent's memory file. The data is saved in the JS5 folder.
> - **R4 `2026-12-11-lookups-1`:** the same lookup run as R2, under the same rule.
>   - It looks up postings your JS4 memory listed on Nov 24 that are missing from the Dec 11 download: up to 15 per board, picked at random with seed 20261210.
>   - It also looks up one control per board, taken from the Dec 11 download.
>   - Limits: at most 32 read-only requests, one per second, 5 seconds each, one attempt each.
>   - Linear is left out.

The same message advised running R3 and R4 later on Friday rather than right after midnight. That advice is not part of the request.

**The student's reply**, received by 23:36:49 EST on 2026-12-10:

> Approved

**What the reply covers.** R3 and R4 exactly as written, on Fri 2026-12-11: the run IDs, the boards, the addresses, the counts, the seed and the time limits. On the command line, R4's approval is `--approve 2026-12-11-lookups-1:32`. The reply does not cover the Friday shortlist lookups, the Saturday recheck, or any write to the memory file. Each of those needs its own request.

**Ran** on Fri 2026-12-11, after the student's prediction was committed (`7e6fbb72`, 09:42:07 EST). Data and logs: commit `a334c0db`.
- **R3**, 09:42:38–09:42:40 EST: 3 requests, one per board, all HTTP 200 and usable: Anthropic 707 postings, Databricks 809, Linear 31. The memory file was not written, so the runner reported "incomplete" (exit 3), as the request said. Log `evidence/live/2026-12-11-R3-live-1.txt`; data `runs/2026-12-11-live-1/`.
- **R4's plan**, 09:42:55 EST, offline, with the network blocked: 32 lookups, 15 remembered-missing and 1 control per Greenhouse board, seed 20261210. Before R4 ran, Claude Code checked plan.json against the raw R3 bodies: every address is on the approved route and names its own posting, none appears twice, each control is in the Dec 11 download, and each remembered posting is absent from it. Log `evidence/live/2026-12-11-R4-plan.txt`.
- **R4**, 09:43:15–09:43:46 EST: 32 requests over 31 seconds, no redirect. Both controls returned HTTP 200, and each raw body names the posting asked for. All 30 remembered postings returned HTTP 404 with the body `{"status":404,"error":"Job not found"}`. Log `evidence/live/2026-12-11-R4-lookups-1.txt`; data `runs/2026-12-11-lookups-1/`.

## 2026-12-11 · R5 and R6: the first batch checked at its own addresses, then rechecked

**Asked** by Claude Code in the chat on 2026-12-11, about 08:13 EST, in a list of every live run left. The question box read: "Approve R5 and R6 as written?" The two requests, word for word:

> - **R5 `2026-12-11-shortlist-1`:** one read-only request to each Anthropic or Databricks posting in the gate's first batch, at its own address, to check it's still open.
>   - At most 10 requests: one per second, 5 seconds each, one attempt each.
>   - Linear postings are checked against today's download instead, because Linear has no single-posting address.
>   - No change to the agent's memory file.
> - **R6 `2026-12-11-recheck-1`** (or `2026-12-12-recheck-1` if it runs Saturday): the same requests as R5, once more, at least 3 hours after your gate decision. Same limits.

**The student's reply**, received by 08:40:16 EST on 2026-12-11:

> Approved

**What the reply covers.** R5 and R6 exactly as written: the run IDs, the two Greenhouse boards, one request per posting in the gate's first batch, at most 10 requests each, the time limits, and for R6 the wait of at least 3 hours after the student's gate decision. On the command line, the approvals are `--approve 2026-12-11-shortlist-1:10` and `--approve 2026-12-11-recheck-1:10` (or `2026-12-12-recheck-1:10`). The reply does not cover any other posting, a second recheck, or any write to the memory file.

**Ran:**

- **R5**, 11:27:38–11:27:46 EST: 8 requests (the 7 Anthropic and 1 Databricks postings of batch 1 in `proposals/queue-2026-12-11-live-1.json`, planned offline by `lookup plan-batch`), no redirect. All 8 returned HTTP 200, and each body names the posting asked for. Log `evidence/live/2026-12-11-R5-shortlist-1.txt`; plan log `evidence/live/2026-12-11-R5-plan.txt`; data `runs/2026-12-11-shortlist-1/`.
- **R6**, 16:06:44–16:06:51 EST, 4 h 29 min after the student's gate decision (D-2026-12-11-2, 11:37:09 EST): 8 requests, the same 8 addresses as R5 in the same order (plan made offline by `lookup plan-batch` at 16:06:37 and compared with R5's plan before the run), no redirect. All 8 returned HTTP 200, and each body names the posting asked for. Log `evidence/live/2026-12-11-R6-recheck-1.txt`; plan log `evidence/live/2026-12-11-R6-plan.txt`; data `runs/2026-12-11-recheck-1/`. The independent lookup check passes it (`evidence/live/2026-12-11-lookup-check-R6.txt`). This was the one recheck the approval covers.
