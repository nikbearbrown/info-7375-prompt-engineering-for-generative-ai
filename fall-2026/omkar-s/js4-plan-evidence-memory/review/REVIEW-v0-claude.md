# Review of PLAN v0 — by Claude (first reviewer)

**Who:** a fresh Claude Code subagent (model claude-opus-5-5, the same model family as the author session), read-only, given only PLAN.md v0, plan/plan.json v0, the assignment text, Chapters 10 and 12, and the JS3 code/README for context. It was **not** given the author's reasoning or any conclusion.
**When:** started 2026-11-28 16:38:00 UTC (its own `date -u`), returned ~16:41 UTC.
**Independence, honestly:** this reviewer is the same model as the author. It fails *somewhat* differently (it did not share my context, and it read code I had not re-read), but it is not a second person. Every criticism below was checked against the code and data, not accepted on its say-so: see `review/VERIFY-v0.md`. Omkar's own check of the criticisms is in PLAN.md §10.

The text below is the reviewer's answer **as it was delivered to the author session**, pasted without edits. No separate raw transcript of the subagent was kept, so "unedited" can be checked only against that session.

---

REVIEW of PLAN v0. Date: Sat Nov 28 16:38:00 UTC 2026 (from `date -u`). Reviewer: Claude subagent, read-only, acting as first reviewer.

## COUNTEREXAMPLE (headline)
Day 2 runs live on 2026-11-28. The memory holds the 1,142 seeded postings from 2026-11-17. `greenhouse:datadog` answers HTTP 200 with `{"jobs":[]}`, which is exactly what `greenhouse:webflow` returns today and the same kind of change Webflow made when it moved to Ashby.

1. S3 records status `empty`. The S3→S4 edge only tests hash and count `if ok`, so `empty` passes.
2. S4 gets 0 records from 0 postings and passes.
3. S5: new 0 + still listed 0 = 0 ✓. Not listed = 382 − 0 = 382 ✓. Passes.
4. S6 needs 382 per-job GETs. The budget is 60, and 16 is already reserved for collection (8 boards × 2 attempts).
5. Result: either the run Defers, or S9 writes from S5's diff. Nothing in §4 stops S9 from storing 382 postings as "gone" with no lookup at all. The S8→S9 edge only guards Claude's claims, not liveness.
6. "Resume" in §5 uses the same budget and gets the same 382, so it is an identical retry.

Plan change that rejects it:
- (a) `empty`, or a count drop of more than 50% against the last complete observation of that board, makes the board **suspect**. It stops before S5, and its memory records are left untouched.
- (b) S9 may write `gone` only with a per-posting row: 404/410 from a per-job endpoint, dated this run. Absence from the list alone is stored as `not_listed_unverified`.
- (c) Liveness gets its own budget. It is capped per board, and the overflow is reported as "not checked", not deferred.

## Criticisms, most severe first

**1. Critical. The budget cannot cover the worst case the plan itself sets up, and preflight cannot check it.**
- S6 makes one GET per not-listed posting plus one per kept posting.
- Worst case on day 2: 16 + 1,142 + 15 = 1,173 requests. With the one-retry rule it is about 2,330. The cap is 60.
- What fits: 60 − 16 − 15 = 29 not-listed lookups. That is about 2.5% churn over 11 days.
- §3 check 3 runs "before any network call", but the not-listed count and kept count are unknown until S5 and S4.
- So the check either halts every honest day-2 run or tests a made-up number.
- *Verify:* compute 29/1142. Then ask what number `budget_ok` would compute at S1 on day 2.

**2. Critical. Ashby liveness cannot be checked with the stated tools.**
- Ashby has no per-job endpoint on an allow-listed host, and `jobUrl` (jobs.ashbyhq.com) is not allow-listed.
- So for linear and webflow (61 postings on 11-17), S6 can only re-read the board list. That is the same evidence S3 already used, so "live" just means "listed".
- Also, `ats._ashby` silently drops `isListed: false` jobs. Unlisted jobs that are still live show up as "not listed", and could be recorded as gone.
- The S6→S7 edge needs "an HTTP status" for every kept posting. That gets you one of two failures:
  - Ashby kept postings never reach S7, or
  - the board's own 200 is reused as the "liveness" status, which passes the edge on non-independent evidence.
- *Verify:* `js3/js2/ats.py` `_ashby` (the `isListed` line) and the `ALLOWED_HOSTS` set in `policy.py`.

**3. Critical. The compare-and-swap design rejects a watcher on every normal run, and the plan's own edge accepts a lost write.**
- Both watchers do S2 right after S1, long before either reaches S9. So both read the same `base_version`, and whoever writes second is always rejected.
- Its result is "kept as a proposal" with no owner and no resume condition. Completion needs both writes accepted, so it is unreachable.
- That end state is not one of the three exits in §5.
- The conflict is not real: the watchers cover disjoint boards. The version guards the whole file, and Ch. 12 says the revision boundary is a choice. Version per board key instead, or on a stale write re-read, re-diff only your own boards, and write again. That is a different input, not an identical retry.
- The CAS mechanism across two processes is not named (lock file, `O_EXCL`, or `os.replace` under `fcntl.flock`). Without one, both can compare against v3 and both "accept" v4.
- The S9→S10 edge then passes on two rows that both say `accepted 3→4`.
- *Verify:* trace the §3 diagram with two processes. Require that accepted versions in `writes.jsonl` are unique and consecutive.

**4. High. The JS2 policy, which §1 says is "unchanged", denies S9.**
- `Policy.check_write` denies anything outside one `out` folder. `state/` and `runs/` are siblings.
- It only allows overwriting files named `*.state.json`. `seen-postings.json` does not match.
- Appending to an existing `writes.jsonl` is an overwrite, so it becomes ASK, and with no approver that means not granted.
- Also, `external:state/seen-postings.json` does not exist before the first run, so §3 check 1 fails on day 1.
- *Verify:* `policy.py` `check_write`, and `ls state/`.

**5. High. Several edge conditions are tautologies that pass on bad data.**
- S3→S4: the sha256 and the "recorded count" come from the same bytes and the same parse in the same step. They only catch disk corruption.
- S5→S6 is plain set arithmetic. Example: memory keys are Greenhouse int ids from raw JSON, but `ats.parse` gives str ids.
  - Toast then shows new 331 + still listed 0 = 331 ✓, and not listed 331 − 0 ✓.
  - The diff is 100% wrong, and it also blows the budget.
- Fix: a cross-check that comes from a different source. Options:
  - an overlap floor (if the board count is stable, still-listed must be ≥ X%);
  - a known continuing ID;
  - the posting's own dates (Greenhouse `updated_at`/`first_published`, Lever `createdAt`, Ashby `publishedAt`).
- *Verify:* `ats._greenhouse` uses `str(j["id"])`. Check what type S9 writes.

**6. High. "new" and "live" can be recorded without supporting evidence.**
- "New" is checked in S8 against S5, which is the generator itself (memory minus corpus). That is not a check that fails differently.
- A board that errored on day 1 never entered memory, so on day 2 every posting on it is "new" (e.g. 382 for Datadog).
- Constraint C only requires *a* dated observation. "Live, observed 2026-11-17" passes C for Toast 8334794, which was gone by 11-25.
- Boards that errored or were skipped on day 2 keep their old "live" status.
- Fix:
  - "live" only with an observation from this run, otherwise "last seen <date>";
  - "new" only for boards with a prior complete observation, otherwise "first observed".
- *Verify:* read constraint C literally against a record dated 11-17.

**7. High. The seeded day is undefined at S6.**
- On the seeded day S6 either does live GETs on 11-28 against the 11-17 corpus, or it is skipped.
- If it does the GETs: Toast 8334794 is marked gone on *day 1*, and prediction 1 / "fresh is not true" can no longer be shown on day 2.
- If it is skipped: the S6→S7 edge fails for every kept posting, so nothing is summarized on day 1.
- No clock is named (observation, run, or ingestion; see Ch. 12), and both "days" execute on 11-28.
- *Verify:* walk S6 with `seeded: true`.

**8. Medium. The Claude preflight is too weak, and S7 failures have no route.**
- "`claude` on PATH" passed on 2026-11-25 while the login was expired; see the JS3 README run at 22:21:59. All S7 calls would then fail, and no row in §4 or §5 routes that.
- `max_claude_usd` needs a per-call cost (`--output-format json`). The plan doesn't say where that number comes from.
- Arithmetic: JS3 spent about $0.026 per call ($2.57 / 100), so 15 calls ≈ $0.39. That is fine, but it is per run or per watcher? The plan doesn't say. The same question applies to `max_requests`.

**9. Medium. `plan.json` cannot express what §3 promises.**
- S10 has `after: ["S9"]` and no per-watcher instances, so the topological sort cannot see the "S9(G) and S9(AL) → S10" dependency.
- S10's inputs leave out `writes.jsonl`, `diff`, `records`, `liveness` and the trace. Yet its edge reconciles counts against those.
- S4 does not list the filter or persona. The seeded raw files are not an input anywhere.
- So check 1 ("every input produced or on disk") passes while S10 lacks what it needs.
- *Verify:* diff the S10 `inputs` list in `plan.json` against the §4 S9→S10 and S10→Aarav rows.

**10. Medium. No canary for S8.**
- S8→S9 ("exactly one verdict per claim") passes if S8 marks everything `verified`.
- The assignment's planted error (42 in the trace, 99 in the claim) is not in the plan.
- S7→S8 checks that a quote exists, not that it appears in the source.
- Fix: plant a contradicted claim every run, and halt if it does not come back as `contradicted`. Require each quote to be a substring of the raw text.

## How to check these yourself
- **Budget:** recompute 60 − 16 − 15.
- **Ashby/Lever listing gaps:** count `isListed: false` jobs in the 11-17 Ashby raw files, and `lever:spotify` postings that are unlisted in the board feed.
- **Policy:** run `Policy.check_write` (state_dir defaults inside `out`; its `.state.json` rule) on `state/seen-postings.json` with `out=runs/`.
- **ID mismatch:** make a two-record memory with int ids and confirm the S5→S6 identities still hold.
