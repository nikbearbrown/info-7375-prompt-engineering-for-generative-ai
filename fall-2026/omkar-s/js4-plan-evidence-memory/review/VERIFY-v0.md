# Checking the review of PLAN v0 (do not take the reviewer's word for it)

**By:** Claude Code (the author session), 2026-11-28 16:41:44 UTC (`date -u`), using the saved 2026-11-17 board responses and the unchanged JS2/JS3 code. The commands are the second Bash block in this session at that time. They are reproduced in short below, so anyone can rerun them. **No agent step was run.** Omkar's own check is the last column of PLAN.md §10.

| # | Reviewer's claim | What I ran / read | Result | Verdict |
|---|---|---|---|---|
| CE | An empty Datadog board leads to 382 "gone" with no lookup | read the v0 §4 rows S3→S4 ("if ok"), S5→S6, S8→S9 | No v0 edge stops S9 from writing "gone" from the diff alone. An `empty` status skips the hash/count test. | **Confirmed**: this changed the plan (R1) |
| 1 | The budget can't cover the worst case: 60 − 16 − 15 = 29 lookups ≈ 2.5% of 1,142 | arithmetic, and the seed `sources.json` total | 29 and 2.54%. The 1,142 total is right (8 boards; datadog 382) | **Confirmed** (R1, R8) |
| 2 | Ashby has no per-job endpoint on the allow-list, and `_ashby` drops `isListed: false` | `policy.ALLOWED_HOSTS`; `ats.py` line 77; counted `isListed: false` in both Ashby seeds | allow-list = 3 API hosts only, with no `jobs.ashbyhq.com`. Line 77 drops unlisted jobs. **0** of 33 (linear) and **0** of 28 (webflow) were unlisted on 11-17 | **Confirmed** for the endpoint. The unlisted part is a *risk*, not seen in the data (R2) |
| 3 | The whole-file version rejects one watcher on every normal run; the CAS mechanism is unnamed | v0 §3 diagram (S2 right after S1 in both watchers); v0 §4 S9 | Both watchers read the same base. v0 has no lock mechanism, no owner and no resume for a rejected write | **Confirmed** (R3) |
| 4 | The JS2 policy denies writes to `state/` | `Policy(base, out=runs/).check_write("state/seen-postings.json")` | **DENY**; `runs/x.json` → ALLOW. `state/` does not exist before day 1 | **Confirmed** (R4) |
| 5 | Edge conditions are tautologies; the int vs str id mismatch | raw Greenhouse `id` type vs `ats.parse` id type | raw **int**, parsed **str**. A memory keyed on raw ids would show 0 still listed | **Confirmed** (R5) |
| 6 | "New" is checked against its own generator; "live" from 11-17 passes constraint C | v0 §4 S8 inputs and §0 C | Both are true as written | **Confirmed** (R6) |
| 7 | The seeded day is undefined at S6 | v0 §2/§4 | v0 never says whether S6 runs on a seeded day, and names no clock | **Confirmed** (R7) |
| 8 | "`claude` on PATH" is a weak preflight; the budget unit is not stated | JS3 README row 2026-11-25 22:21:59 (expired login) | That row says the login expired while the CLI was installed | **Confirmed** (R8) |
| 9 | `plan.json` S10 has `after: [S9]` with no per-watcher instances, and is missing inputs | read `plan/plan.json` | `after ['S9']`, `inputs ['checks', 'memory_write']` | **Confirmed** (R9) |
| 10 | There's no canary for S8, and no planted 42/99 case in the plan | v0 §4, §7 | Neither is in v0 | **Confirmed** (R10) |

**What I disagreed with or changed from the reviewer's fixes:**
- **Its fix for #3:** "on a stale write re-read, re-diff your own boards, and write again." I did **not** take it as written. Chapter 12 says a stale write is never retried automatically, and the proposal is kept. I kept the whole-file version, because the assignment asks to *show* a stale write being rejected. I added one rebase rule, decided in advance: the coordinator may rebase a rejected proposal **only if none of its keys changed** between its base version and the current one, proven from the saved versions. Any overlap goes to Omkar (`needs_review`). That is a new write with a logged reason, not an identical retry.
- **Its counterexample fix (a):** used, with numbers: `empty`, a count below 50% of the last complete count, or still-listed below 50% of the last count makes the board *suspect*.
- **#2:** I did not add `jobs.ashbyhq.com` to the allow-list. That would widen what the agent can reach, and the allow-list is Omkar's to change. Ashby "live" is reported as *list-only evidence*, and Ashby is never marked gone.
