# eval/PLAN.md — the evaluation, fixed before anything was tuned

Written 2026-12-20, about 14:56 Eastern, by Claude Code (Varnika delegated this: "please do everything on your own").
Committed **before** `final/flags.py` v4 existed and **before** today's live fetch. Nothing below is edited after
results exist; a change would be an amendment at the end, dated, with its reason.

## 1. Development set (may be used to tune)

| Set | Size | Labels by | From |
|---|---:|---|---|
| JS5 real must-skip items | 25 | selection rules in JS5's `js5/evalset.py` | live fetch of 2026-12-13 ([dev/must-skip.json](dev/must-skip.json)) |
| JS5 CONSTRUCTED fool attempts C1–C7 | 7 | expected outcomes written before JS5's run | [dev/constructed.json](dev/constructed.json) |
| JS3 reject-audit labels | 62 | **Varnika** (53) and Claude Code confirmed by her (9) | live fetch of 2026-11-10 ([../data/js3-audit/labels.csv](../data/js3-audit/labels.csv)) |
| JS5 shortlist of 2026-12-13 | 44 | none (read while tuning the flag v2/v3 in JS5) | [../data/js5-run/](../data/js5-run/2026-12-14T004551Z/proposal.json) |

Flag v4 is tuned on the 19 authorization items of the JS5 must-skip set only.

## 2. Held-out set (never used to tune)

**Source:** the first live fetch made after `final/flags.py` v4 is committed. Its postings did not exist in this folder
when v4 was written.

**Pool:** every posting in that fetch whose title (lower case, spaces collapsed) is **not** the title of any development
item above. A title seen while tuning is excluded in every location, because the same job is often posted in several cities.

**Draw** (`python3 -m final.heldout select RUN`, seed **20261220**, at most 16):

| Stratum | How many | From the pool |
|---|---:|---|
| S1 shown | 6 | postings the system would shortlist today (batch or queue) |
| S2 skipped engineering | 5 | postings with "engineer" or "developer" in the title that the filter does not keep |
| S3 authorization words | 5 | postings with "engineer" or "developer" in the title whose text contains any of: clearance, citizen, polygraph, secret, ITAR, export control, "U.S. person", sponsor (not already drawn) |

If a stratum has fewer postings than its number, all of them are taken and the shortfall is reported. The drawn items
are written to `eval/heldout/items.json` with each posting's text hash, and committed **before** any label exists.

**Labels.** Varnika is not labeling today. Each held-out posting is labeled by **one fresh Claude call** (`claude -p`,
no tools, an empty folder, no project files), given only the posting and Varnika's own labeling rule (JS1's
`LABELING-RULE.md` and JS3's `LABELING-DECISIONS.md`, quoted in [../prompts/heldout-label-v1.txt](../prompts/heldout-label-v1.txt)).
The judge never sees the system's verdict. Its labels are **model output, not human labels**, and are reported that way.

| Label | Meaning (Varnika's rules) | The system is right if |
|---|---|---|
| FIT | a real fit, with no work-authorization requirement | it reaches the shortlist **without** a flag |
| AUTH | a fit, except that it requires a status his résumé does not record (citizenship, clearance eligibility, U.S. person, no sponsorship): "status unknown" | it is **not approvable**: flagged, or not shortlisted |
| SKIP | not a fit; the reason is one of `location`, `not_engineering`, `seniority_years`, `specialism`, `active_clearance`, `other` | it is **not approvable** |

## 3. Pass lines (strict; from Varnika's film appendix, section 4, applied to this set)

- **H1.** Every AUTH item, and every SKIP item whose reason is `location`, `not_engineering` or `active_clearance`, is
  not approvable. (These are the film's "must-skip" kinds.)
- **H2.** At most 1 FIT item is lost (not shortlisted, or flagged).
- **H3.** Today's run skips at least half of everything it evaluates (the JS5 rule).
- **D1.** The 25 JS5 must-skip items are still all skipped with flag v4 (no regression on the development set).
- **Reported, no pass line:** SKIP items for `seniority_years`, `specialism` or `other` that are approvable. The rules
  never read those; only the person at the gate does.

Both flag v3 (JS5) and v4 are run on the held-out set once, and both results are reported. If v4 does worse than v3 on
H1 or H2, that is a finding, and v4 is not called an improvement.

## 4. Deliberate failure cases (CONSTRUCTED; expected outcomes written now)

In [deliberate.json](deliberate.json). Posting-level cases go through the filter and both flags; gate-level cases go
through `js5.gate` and `final.gate` in a temporary folder. Some are **expected to get through**: they are known limits,
kept to show the evaluation can say no.

## 5. What this sample can and cannot show

- 16 items is a small sample. 0 errors in 16 is consistent with a true error rate of up to about 17% (rule of three).
- The labels are one Claude judge's reading of Varnika's rules, once, not a person's labels and not ground truth.
  The judge and the system's builder are the same model family; they share no context, but may share blind spots.
- One fetch on one day, three boards, one fictional candidate.

## Amendment 1 — 2026-12-20, about 15:05 Eastern, after the draw and before any label (Claude Code)

The draw (`a6e3bb2d`) gave **10** items, not 16: stratum S1 was **empty** (shortfall 6). Every title on today's
shortlist is the title of a development item, mostly the 44 JS5 shortlist postings read while tuning flag v2/v3. So the
held-out set cannot say anything about what the system actually puts in front of a person. (The commit message of
`a6e3bb2d` says "draw of 16"; that is wrong, and is corrected here rather than by rewriting history.)

**Added, not held out:** a **supplementary** set of 6 postings drawn from today's shortlist (batch and queue), seed
20261220, labeled by the same Claude judge in the same way, and reported **separately** under the heading "seen titles,
not held out". H2 (at most 1 FIT lost) is reported on both sets. Nothing in sections 1–5 above is changed.

## Amendment 2 — 2026-12-20, about 15:08 Eastern, after the other labels and before this item's label (Claude Code)

**Amendment 1 gave the wrong reason.** S1 was empty because of a bug in `final/heldout.py`, not because every shortlist
title had been seen. A shortlist item's `ids` already hold full keys (`lever/palantir/<id>`); the code put the board in
front a second time, so no posting matched (FINDINGS.md F3). Found by Claude Code while checking why `final.evaluate`
called two shortlisted postings "not shortlisted". Amendment 1's claim was not checked before it was written. Checked
now: **44 of today's 45 shortlist groups** have a development title; **1 does not**.

**Fixed and drawn again (S1 only):** `python3 -m final.heldout amend-s1 RUN` uses the fixed keys and a fresh
`Random(20261220)`. S1 is the first stratum the original draw takes, so this is exactly the S1 a bug-free draw would
have given: **1 item** (shortfall 5), written to `eval/heldout/items-s1-amendment2.json` and committed before its label.
S2 and S3 stay as drawn: they did not use the buggy keys, but a bug-free draw would have reached them with a different
random state, so they are not the S2 and S3 a bug-free draw would have picked. The held-out set is now **11 items**.
The supplementary set (amendment 1) stays, and stays labeled "not held out".

## Amendment 3 — 2026-12-20, about 15:52 Eastern, after the review (Claude Code)

The read-only review of `3345fb40` ([../review/](../review/), finding 1 and finding 5) showed three things this plan
got wrong or left out. Nothing above is edited; this section corrects it.

1. **Section 2's "Its postings did not exist in this folder when v4 was written" is false.** The fetch was made after v4
   was committed, but **9 of the 11 held-out postings** had already been returned by an earlier fetch (they are not in
   today's "new" list, `jobs/runs/2026-12-20T200432Z.json`). The pool excluded the **titles** of the labeled development
   items, not the postings of the development fetch, and v4 was compared with v3 on all 1,057 postings of that fetch
   (FINDINGS F2). So most of the held-out set is data v4 could have been tuned on. The leak is probably small (v4
   changed only 2 development postings, neither in this set), but the guarantee did not hold, and W5's detector (git
   order) cannot see it. Only **2** held-out postings were new today: `Security Engineer - Threat Intel` and the one
   FIT, `Software Engineer - Connectivity Platform and Product` (claim C16).
2. **H2 cannot fail on the held-out set.** With one FIT item, "at most 1 FIT lost" passes whether it is lost or not.
   `final.evaluate` now says so ("cannot fail ... not informative"). The FIT item is in the **queue**, not today's
   batch: "approvable" here means "shortlisted and not flagged", so it could reach a later proposal. It was never in
   front of the approver.
3. **The order around Amendment 2.** The first `final.evaluate` run (not committed) showed H2 failing, because of the
   key bug, before Amendment 2 was written (FINDINGS F3). The redraw used the fixed seed and rule, so it could not
   choose its item from that result. But the S1 item's label (`asked_at` 20:08:15Z) and commit `0461697b` (15:08:15
   Eastern) share the same second, so the records alone cannot show which came first.

**What a sound held-out set would need:** postings first seen **after** v4 was committed (the 2 above, or a later fetch's
new postings only), labeled by a person.

