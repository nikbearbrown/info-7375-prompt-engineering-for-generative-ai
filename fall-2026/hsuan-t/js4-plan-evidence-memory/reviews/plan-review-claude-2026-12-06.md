# Review of PLAN.md v1 (commit 3b8bf85) by Claude, 2026-12-06

**Reviewer:** Claude (model `claude-opus-5-5`), started as a fresh Claude Code subagent on 2026-12-06. It saw only the repo (PLAN.md, the brief, the code, the saved responses), not the conversation where the plan was drafted. Read-only, no network. Its two helper scripts are `reviews/js4_review.py` and `reviews/js4_review2.py`.
**This is the reply as received** (only this header was added). My verification of each point is in PLAN.md, section "Review".

---

## Criticisms

1. **Memory and two watchers / Compare-and-swap: compare-and-swap checks the version number, not how old the data is.** A run that replays an older capture after a newer one still gets committed. Evidence: compare-and-swap only compares `expected_version` (PLAN.md:92). No rule compares the capture's `fetched_at` with the board's last `fetched_at` in memory. Severity: blocks. Fix: add a refusal path. Refuse a board's write when its capture time is not later than that board's newest `fetched_at` in `seen.json`. Also say whether `--plant-summary` runs and repeated seeded runs write memory at all; the simplest rule is that they never do (use a scratch state folder). See "Strongest counterexample".

2. **Budgets / Claim checks: the live day cannot fit its own detail GETs, so it will almost surely end `budget-exhausted`.** The plan requires the six claim types for every kept posting (E4), and Stripe `still_live` is a detail GET (PLAN.md:79). On top of that come 3 missing keys plus 2 controls. But only 10 requests exist, and 2 or more go to the board lists. Evidence: FILTER v2.1 on the 11-08 Stripe capture keeps 14 of 766 postings (I recomputed this from `evidence/raw/2026-11-08T234257Z/stripe_content.json` with `rule.judge`). So 4 or more new kept Stripe postings on 12-06, plus the 5 sample keys, already passes the 8 requests left. (How many are new on 12-06 is a guess; I made no network requests.) Each cut check is logged `not_run: budget`. `exits.decide` turns any budget that stopped work into `budget-exhausted` (exits.py:22-24). PLAN.md:117 also contradicts itself: it allows "up to five detail GETs", then says "at most four". Severity: should fix. Fix options: (a) for Stripe postings that are in today's list, check `still_live` by list membership (as for OpenAI), and keep detail GETs for missing keys only; or (b) say which checks get cut first and whether a cut check counts toward `budget-exhausted`.

3. **Claims / Check for sample keys: the data the check needs is not in the inputs.** E4 gives the six posting claims to sample keys too. A missing key is by definition not in today's raw file. Its content (needed for sponsorship and pay) is only in an older raw file. Claims "Files read: None. Use run results" (PLAN.md:25). Check reads only today's raw file and seed files "when replaying" (PLAN.md:26). Memory stores only `title` and `location`, with no content (PLAN.md:90). E6 also requires `raw_file` to match this run's fetch trace, which an old file cannot do. Severity: blocks (as written, these claims cannot be built or checked). Fix: give sample keys `still_live` only, or add "the `raw_file` named in the memory record" to the inputs of Claims and Check, and loosen E6 for those claims.

4. **Claim checks / `sponsorship`: this check cannot support anything for kept postings, and it is not independent.** Aarav has `needs_sponsorship: true` (personas/aarav-patel.profile.json). Rule check 5 cuts any posting that contains a phrase from `data/no_sponsorship_phrases.json` (checks.py:121-127). So every kept posting has no phrase, and the plan's check ("silence gives `insufficient`") always returns `insufficient` for them. It also reuses the same phrase list on the same text, so it misses exactly the phrasings the rule misses. The brief asks for checks "that fail differently". Severity: should fix. Fix: state the claim value ("no 'no sponsorship' phrase found"). Check it differently, for example with an exact substring search over `descriptionPlain` or the raw HTML, or a short hand-written list of different phrasings. In the evidence matrix, admit that it shares the rule's blind spot.

5. **Claim checks / `remote`: the two Ashby fields disagree, and the plan reads both without saying which one wins.** In the 11-08 OpenAI capture, 529 of 816 postings have `isRemote: true` with `workplaceType: "Hybrid"`, and 236 have neither field. Among the 45 kept OpenAI postings: 23 are True/Hybrid, 21 have neither field, and 1 is True/Remote. PLAN.md:81 reads "`isRemote` and `workplaceType` directly". With no precedence rule, the same posting is `supported` or `contradicted` depending on the field read. Severity: should fix. Fix: say which field defines `remote`. When they conflict, return `insufficient` and quote both fields.

6. **Claim checks / `pay` for OpenAI: it will always be `insufficient`.** No OpenAI posting in the capture has a `compensation` key. None of the 45 kept OpenAI postings has a salary in the text (I checked with `salaries_in`). For Stripe, 6 of 14 kept postings do. The Ashby URL has no compensation flag (ashby.py:21). Severity: minor (honest, but say it now). Fix: write in the plan that OpenAI pay is expected to be `insufficient`, or decide to add `includeCompensation=true`. That would mean a new board URL, which is a plan change, and I have not checked the flag against Ashby's docs.

7. **Summary counts / E10: the `fetched` recount is not independent of the claim.** It "recomputes `fetched` from observation rows in `trace.jsonl`" (PLAN.md:84). Those rows come from the same `len(postings)` after `_drop_repeats` that produced the claim (runner.py:131-132, results.py:40). It catches the planted 99, but not an adapter or parsing bug. Severity: should fix. Fix: recount from the raw file (`len(jobs)`, and Greenhouse `meta.total`; for the capture it is 766/766). Report any difference from the trace as its own contradiction.

8. **Claim checks / `new`: the check is empty on day 1 and is the same code as Compare.** Day 1 starts at version 0 with no keys, so every one of the 1,582 postings is "new" and every `new` claim is trivially `supported`. Also, existing JS2 behavior says a first run (baseline) reports 0 new (watcher.py:57-60). The plan reverses that silently. Severity: should fix. Fix: either keep the baseline rule (day 1 reports `new: n/a (baseline)`, and Filter runs on all postings as "first seen"), or say clearly that this is a change. Explain how the `new` check differs from Compare: it reads the snapshot file, not the in-memory set.

9. **Dependency graph: data edges are missing, so "evidence on every edge" is incomplete.** Filter needs posting text from Fetch, but the graph has no edge from Fetch to Filter. Save memory needs Fetch facts (`title`, `location`, `raw_file`, `fetched_at`) and the version read by Compare (`expected_version`), but it has edges only from Check. The graph also does not show which steps run inside each watcher thread and which run once for both (Claims and Report are for both boards). Severity: should fix. Fix: add the edges Fetch to Filter, Fetch to Save memory, and Compare to Save memory, each with its own testable condition. Draw the two thread lanes and the join points.

10. **"Is this order actually executable?" / threads: the cross-thread barrier and Ctrl-C are not specified.** "Finish both board fetches before any detail GET" (PLAN.md:54) is a barrier between threads. It does not say what happens if the other thread fails or hangs; with no timeout, the run can wait forever. In Python, `KeyboardInterrupt` reaches only the main thread. The existing interrupt handling lives in a single-threaded loop (runner.py:73). Severity: should fix. Fix: run both board fetches in the main thread before starting the watcher threads, or use a `threading.Barrier` with a timeout. Use a shared stop `Event` that the main thread sets on Ctrl-C.

11. **Budgets / Requests: "count followed redirects" cannot work without changing `net.py`.** The plan keeps `net.py` as is. urllib follows redirects inside one `http_get` call (net.py:15-24, 27-31), and `Budget.start_request` is charged once per call (runner.py:154). Separately, `stops_request` and `start_request` are two calls with no lock (budget.py:53-66), so "check and charge together under a thread lock" needs a new wrapper. Severity: minor. Fix: drop the redirect-counting claim, or name the change to `_CheckedRedirects`.

12. **Claim checks / `still_live`: two gaps.**
    - 200 on a key that is not in today's list. A missing key whose detail GET returns 200 becomes `supported`, even though today's list says it is gone. Fix: report that case as `insufficient`, citing both results.
    - Unchecked assumption. The plan says Greenhouse returns 404 for a closed job. I could not check that without network access. Mark it unverified, or cite the Greenhouse docs.
    - OpenAI wording. PLAN.md:79 says OpenAI is "verify listed" and then "direct liveness is `insufficient`". It does not say which status list membership gives.

    Severity: should fix.

13. **Premortem: the failure is not named.** "I will commit `PREMORTEM.md` before triggering the failure" (PLAN.md:97), but the plan does not say which failure. Also, both watchers read version 0, so the second writer is always rejected (seen v1, OpenAI rejected, retry gives v2). The stale write happens every run, so it is routine, not a triggered failure. The "second rejection" path cannot happen with two writers that each write once. Severity: should fix. Fix: name the predicted failure in the plan (for example, a lost update with compare-and-swap turned off by a test-only flag, or one writer committing `seen.json` but having `notes.json` rejected twice). Say how you will force it.

14. **Memory: commits are not atomic across files.** `seen.json` and `notes.json` are committed separately, and there is no commit-intent log. Copying to `versions/` happens after the rename (PLAN.md:92). A crash between the two leaves a version with no snapshot, so E7 and E9 fail. Severity: minor. Fix: write the snapshot first, then rename. State that partial states across the two files are reported, not prevented.

15. **Stop conditions / code `003`: the board-level case no longer exists.** Memory is one shared `seen.json`. "Fail the affected board" for broken board state (PLAN.md:104) has no meaning unless one board's records can be invalid while the other's are fine. Severity: minor. Fix: define board-level `003` (for example, a record whose key prefix does not match its board) or drop it.

## Strongest counterexample

Replaying an older capture after a newer one rewrites memory backwards in time, and compare-and-swap accepts it.

1. Day 1 is seeded from the 11-08 capture. Both watchers commit, ending at `seen` v2 (the second writer is rejected once, as planned). All 766 Stripe and 816 OpenAI keys are `listed`, with `fetched_at` 2026-11-08T23:42:57Z.
2. Day 2 runs live on 12-06 and ends at v4. Stripe keys new on 12-06 are `listed` with `first_seen` 12-06. Some 11-08 keys are now `missing`. The diff from v2 to v4 is correct.
3. Next, the student runs the planted check. The plan never says which run is planted, and a seeded rerun is the cheap, repeatable choice: `--seeded-from evidence/raw/2026-11-08T234257Z/ --plant-summary stripe.fetched=99`. Nothing in the plan stops this run from writing memory.
4. Compare reads v4 as `before_version`. Every 12-06-only key is absent from the 11-08 capture, so it is marked `missing` with `fetched_at` 2026-11-08, which is earlier than its own `first_seen` of 12-06. Every 11-08 key that went missing flips back to `listed` with `last_seen` 11-08.
5. Each writer passes `expected_version` 4 and the file is at version 4, so compare-and-swap commits v5 and v6. The write log shows `committed`. Nothing marks this as an error.
6. Results:
   - Memory now says postings seen live on 12-06 were gone, based on evidence a month older.
   - Any later "two-day diff" from v4 to v6 shows hundreds of false `missing` keys.
   - The data behind the fresh-is-not-true case is overwritten.
   - Every fact still has a "source", so E8 and E9 pass.

This shows that "version" in the plan protects against a stale *writer*, not stale *data*. The plan needs:
- a per-board rule that capture time must only move forward, as a refusal path;
- a rule that planted and repeated seeded runs never commit to `state/js4/`.

## What is fine

- Locking: `fcntl.flock` with one lock handle per thread does exclude the two threads within one process. Write to a temp file, then rename, is the right pattern.
- Board-namespaced keys (`<ats>:<board>:<id>`) make "merge only the writer's own entries" safe.
- The stale write is deterministic, because both watchers start from one pre-write version.
- Exit order and process codes (0/1/2) match `exits.py` and `__main__.py:19`. The board error codes match `codes.py`.
- The retry rule for board fetches matches `runner._fetch`: no retry for permanent codes, stop on a repeated code, at most 3 attempts.
- Refusing Ashby `jobUrl` through `Policy`: `jobs.ashbyhq.com` is not in `BOARD_HOSTS`. The Greenhouse detail host is allowed.
- A failed board keeps its prior facts and does not mark postings missing (matches GATE WV2).
- The planted 99 differs from the real count (Stripe 766 in the capture). Labeling the run `PLANTED` and putting the injection text inside a fence are reasonable.
- The independence statement ("one rule, no model, never two opinions on one posting") is honest.
- Budget values match `budget.py`, and the rule "only Isaac changes limits" matches its header comment.
