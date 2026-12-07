# Checking the reviewer's criticisms (PLAN v0.1)

**Reviewer:** Claude Opus 5.5, via `claude -p` with read-only tools, 2026-11-30T09:25Z. The review is verbatim in `claude-review-v0.1.md`.

The brief says to verify the review's criticisms myself.
- **"Claude's check"** is what Claude Code ran against the files on 2026-11-30. The commands are in `review/verify-commands.sh`.
- **"My verdict"** is mine: agree, partly, or disagree, plus one line.

A criticism only changes the plan if I agree with it.

| # | Criticism (short) | Claude's check against the files | My verdict |
|---|---|---|---|
| C1 | "We do sponsor visas!" boilerplate makes a wrong *will sponsor* claim pass a quote lookup | The phrase is in 635 of 635 Anthropic postings. The next sentence hedges it: "we aren't able to successfully sponsor visas for every role and every candidate". A substring check would mark "will sponsor" supported. **Holds** | agree (my choice: ★ "all ★", chat 2026-11-30) |
| C2 | Two refusal rows conflict: "SHA changed → refuse" fires before "stale → reread and re-merge", so P1 ends in a refusal, not at N+2 | Rows 5 and 6 of §4 do both match the P1 sequence. **Holds** | agree (my choice: ★ "all ★", chat 2026-11-30) |
| C3 | The Claude cap (30) is below the keep count, and "stop at the cap" skips S7–S11 every day | v0.2 keeps 77 Anthropic postings, 0 HubSpot and 0 Notion on the day-1 data. **Holds.** Notion's "won't sponsor" text never reaches S6 | agree (my choice: ★ "all ★", chat 2026-11-30) |
| C4 | A failed Claude call could be recorded as "not stated" | JS3's API run returned 401 on all calls (`runs/…-shortlist-api-401`). The plan has no rule for a failed call. **Holds** | agree (my choice: ★ "all ★", chat 2026-11-30) |
| C5 | Quotes won't match the raw text (escaped HTML, dashes) | Partly. `html_to_text` already decodes `aren't`, but pay reads "$190,000 — $230,000" with an em-dash, so an en-dash or hyphen quote would fail. The plan never names a normalization. **Partly holds** | partly (my choice: ★ "all ★", chat 2026-11-30) |
| C6 | The reused JS2 policy refuses `state/memory.json`, the notes, and the read of `../js3-…` | `policy.authorize` allows writes only in `runs/<id>/` plus `state/seen-ids.json` with approval; reads only under config, persona, state and runs. **Holds.** v0.1 also silently dropped JS2's human approval for state writes | agree (my choice: ★ "all ★", chat 2026-11-30) |
| C7 | Missing edges S4→S6 and S2→S6; S11 can't see liveness or checks | §1 and §2 as written. **Holds** | agree (my choice: ★ "all ★", chat 2026-11-30) |
| C8 | A posting already gone is re-reported as gone every later day | v0.1 never states the merge rule. **Holds** (a gap, not yet a bug) | agree (my choice: ★ "all ★", chat 2026-11-30) |
| C9 | Notion's liveness check is not independent and has no budget | `jobs.ashbyhq.com` is not allow-listed, and a second list fetch is the same source. The 8 list requests are already used by 4 boards plus retries. **Holds** | agree (my choice: ★ "all ★", chat 2026-11-30) |
| C10 | "Remote" for Notion comes from the parser's "; Remote", not the employer's "Hybrid" | Notion day 1: 100 postings are `isRemote: true` **and** `workplaceType: Hybrid`; 73 have neither field; 1 is Remote. **Holds** | agree (my choice: ★ "all ★", chat 2026-11-30) |
| C11 | The P4 duplicate key `(watcher, run, posting, field)` keeps cross-watcher duplicates and drops corrections | It follows from the key. **Holds** | agree (my choice: ★ "all ★", chat 2026-11-30) |
| C12 | The gate hashes only PLAN.md §0–§7: budgets and plan.json can drift, and the section-range hash can never equal the whole-file hash | **Holds** | agree (my choice: ★ "all ★", chat 2026-11-30) |
| C13 | The day-1 date is "wrong" and cannot be checked | Partly. The run id `2026-11-26T02-20-27Z` is UTC, which is 21:20 on 2026-11-25 Eastern, so the date is right. But the trace has no wall-clock field, and the plan never names a time zone. **Partly holds** | partly (my choice: ★ "all ★", chat 2026-11-30) |
| C14 | A board first seen on day 2 would report every posting as new | v0.1 makes the baseline per day, not per board. **Holds** | agree (my choice: ★ "all ★", chat 2026-11-30) |
| §2 | The edge conditions name unit tests, not checks on a run's files | **Holds.** v0.2 adds `js4.py verify-run`, which checks each edge on a run's own files | agree (my choice: ★ "all ★", chat 2026-11-30) |
| §3 | Files described in the present tense don't exist yet (EVIDENCE-MATRIX, plan-check) | True at CP1: no code existed by design. v0.2 must say "will" | agree (my choice: ★ "all ★", chat 2026-11-30) |

**Which counterexample changed the plan (the brief asks for one):** ★ **C1.**

It is the most consequential one for Priya, who needs sponsorship. It changed S7: a sponsorship claim is now checked by a separate phrase-rule reading of the whole posting, not by "is the quote in the text". C2 is the runner-up, because it falsified my own premortem prediction.

My choice: **C1** (★, "all ★" in chat, 2026-11-30 about 05:20 ET; `notes/approval-chat-2026-11-30.txt`).
