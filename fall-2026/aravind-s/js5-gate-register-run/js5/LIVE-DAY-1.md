# Live day 1: Tuesday 2026-12-08

The first supervised sitting, step by step as [packet/plan.md](../packet/plan.md) lays it out. Claude Code ran the
watchers, `propose`, `use` and the independent check; I ran `review` and `decide` in my own terminal. Every time
below is from the records in this repo.

| Step | When (ET) | What happened | Record |
|---|---|---|---|
| 1. watchers | 4:58 PM | W1 (OpenAI) finished; W2 ended incomplete, as designed: Verkada and Palantir were read, and the made-up board that fails on purpose answered HTTP 404 | `runs/2026-12-08T215833.719420Z-W1/`, `runs/2026-12-08T215843.221260Z-W2/` |
| 2. propose | 4:58 PM | 5 postings, 5 more waiting; fingerprint `769922e0...` | `js5/approvals/p-2026-12-08T215854Z/proposal.json` |
| 3. review and decide | 5:03 to 5:07 PM | approve 4, defer 1 (Palantir "Software Engineer - Environment Platform"); measured review time 3 min 58 s | `REVIEW.md`, `review.json`, `decision.json` in the same folder |
| 4. use | 5:09 PM | fresh fetch of the two scope boards; all 5 postings present and unchanged; 4 written to Jane's queue; the decision closed | `js5/runs/2026-12-08T220935Z-gate-use/`, `js5/queue/queue.v1.json`, `closed.json` |
| 5. independent check | 5:09 PM | 6 passed, 0 failed, 1 informational | `independent-check.txt` in the proposal's folder |

After the use, 6 postings wait for a decision (the deferred one first), under the 15 that would pause intake.

**A failing test I did not see during the run** (added 2026-12-09, after the outside review, finding 13): from this
day's commit (5fb0149, 5:10 PM) the test suite's privacy scan failed, because the gate's saved answers in `js5/runs/`
hold Palantir's public accommodations address, which the scan allowed only under `runs/`. All 308 hits were that one
listed address; no private data was in the repo. It was found
and fixed on 2026-12-09 (11cd57a, 2:24 AM), about 9 hours later. The run's own records are unaffected.

## My review time

- **Measured:** 3 minutes 58 seconds, from `review_started_at` to `decided_at`.
- **What there was to read:** the five descriptions hold 4,920 words. 3,304 of them are not shared with another
  posting in the proposal: the four OpenAI postings repeat the same company text.
- **How I read them, in my words:** "I read them fully" (2026-12-08).
- **Added 2026-12-09, in my words, when I revised rule 5:** my 3 minutes 58 seconds "does not prove that I read
  every posting fully, especially since I used AI assistance to review the postings." Rule 5 now holds 3 postings a
  sitting, and I review each full posting myself before approving (APPROVAL.md 1.3).
- **What the clock can show:** time, not reading. Nothing in the gate can confirm how closely a posting was read; that
  stays a "Not checked" item.
- **Rule 5:** its 25 minutes for 5 postings was an estimate until this measurement. One sitting is one measurement;
  any change to rule 5 goes through a new version of APPROVAL.md with my decision.
