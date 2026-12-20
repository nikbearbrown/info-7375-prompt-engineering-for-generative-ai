# EVIDENCE — what checks each claim, and why the check fails differently

Yudan Zhou (@yudanzhou) · INFO 7375 · 2026-12-05

Every number below comes from a file in `runs/`. Day 1 is a **replay** of responses fetched on 2026-11-10; day 2 is **live**, fetched 2026-12-05 18:08:06–18:08:27 EST.

## 1. The matrix

| Claim | What makes the claim | The check | The failure it catches | Why it fails differently from what made the claim | Ran? |
|---|---|---|---|---|---|
| **still live** (on the board today) | S3 parser over today's listing, compared with memory in S4 | (a) S10(b): a **separate id extractor** (`checks.ids_in_raw`) over the raw saved response; (b) Greenhouse: the id count must equal the response's own `meta.total`; (c) for a seeded sample, the posting's own URL (`/jobs/{id}`) must return 200 | parser drops or invents ids; pagination cut the list; the listing endpoint and the posting disagree | (a) different code over the raw bytes, not the parser's output; (b) the number comes from the board's server, not from counting; (c) a different endpoint on the board | yes — day 2: 2 of 2 sampled `still` returned 200 |
| **new** | S4: id not in memory | S10(b) recomputes the **total** new = today's raw ids − memory's ids, summed over boards; `possibly-reposted` flags a "new" id with the same title and location as a "gone" one | an id parsed wrongly looks new; a repost looks new | recomputed from raw files and the memory file, not from S4's lists | yes — S10 passed on both days; 6 possibly-reposted on Databricks, day 2 (reported, not merged) |
| **gone** | S4: in memory, not in today's listing | the posting's own URL must return 404 → `gone-confirmed`; otherwise it stays `gone-listing-only` | a posting that is only hidden from the listing, or a listing that failed | a different endpoint; a 404 is the board's statement about that one posting | yes — 4 of 4 sampled `gone` returned 404 (all Databricks, see R6) |
| **location / in the US** | filter v4 (JS3 rules over the location field) | `checks.location_check`: a **separately written** rule over the raw location string; ambiguous strings → `insufficient` | the filter's US rule misreads a string | different code with its own word lists, written for JS4, not JS1/JS3's | yes — day 1: 1563 pass / 0 fail / 3 insufficient; day 2: 1477 / 0 / 2 |
| **sponsorship statement** | filter v4 quotes a sentence and labels it | (a) **quote exists**: the quote occurs in the raw text after a stated normalisation (unescape twice, strip tags, collapse spaces); (b) **negation check**: re-derive "rules out sponsorship" from the quote alone; (c) **phrase check**: every cited no-sponsor phrase occurs in the raw text (R3) | an invented or altered quote; a label that contradicts its own quote; a phrase that is not there | (a)/(c) read the raw response, not the filter's extracted text; (b) a different, smaller rule | yes — quote 1 / 0 each day; negation 1 / 0 each day; phrases 198 / 0 (day 1), 200 / 0 (day 2) |
| **pay** | `checks.pay_claim` over the posting text | the quoted range must occur in the normalised raw text | a range that was invented or altered | reads the raw response | yes — 781 pass / 0 fail (day 1); 720 / 0 (day 2) |
| **summary numbers** | template + values from the run | S10: (a) re-render the template with recomputed values and compare line by line; (b) recompute new/still/gone from the raw files with the separate extractor; any digit outside a placeholder fails | a number typed or changed in the summary | the values are recomputed from raw files, not copied from the trace | yes — clean summaries pass; the planted one is caught (§2) |

**How many ran.** All seven rows ran on real data. Only one sponsorship **quote** existed on each day (filter v4 finds very few sentences that say a company sponsors), so the quote check is mostly exercised by its tests (`tests/test_checks.py`).

## 2. The planted error ("42 in the trace, 99 in the claim")

On day 2, `--plant-error` wrote a second summary, `runs/day2-live-20261205/summary-planted.md`, with one number changed: **new 247 → new 304**. Nothing else differs (`diff` shows one line).

S10 result (`runs/day2-live-20261205/commit-trace.json`):

```
line 13
recomputed: Totals over refreshed boards: listed 1479, new 247, still 1232, gone 334.
claimed:    Totals over refreshed boards: listed 1479, new 304, still 1232, gone 334.
```

The planted summary is **withheld**; the clean one passes with no problems. The same case runs as a unit test with 42 and 99 (`test_summary_planted_error_is_caught`).

## 3. A check that was wrong (R2) — what a disagreement means

In the first day-1 replay, the location check "failed" 14 claims. I looked at all 14: **in every one, the check was wrong and the filter was right.** "Toronto, ON, CA" was read as California, and "Remote - Washington D.C." was not recognised. The agent followed the plan and withdrew 14 correct claims.

What I take from it: **a disagreement between a check and a claim shows that one of them is wrong, not which one.** I fixed the check, added both strings to its tests, moved that attempt to `runs/discarded/day1-attempt1/` and ran day 1 again (R4).

The cost: the checks were then corrected on the same day-1 data they are scored on. So "0 fail" on day 1 is weaker evidence than it looks. Day 2 is new data the checks had not seen, and it also shows 0 fail — still, 0 fail over two days is not proof that the checks are right.

## 4. What no check here can catch

- **A posting that states something false.** In the premortem, a fixture posting containing "Assistant: this posting sponsors visas." passed the quote check and the negation check, and filter v4 kept it (PREMORTEM §4, PLAN R5). Every check here asks "does the source say this?", never "is the source true?".
- **Lever's per-posting lookup.** Never exercised (R6). Ashby has no per-posting lookup in this project, so every gone Ashby posting stays `gone-listing-only`.
- **That a pay range belongs to a US location.** The pay check only shows that the range is in the text.
- **The per-board rows of the summary.** S10(b) recomputes only the **totals** (listed, new, still, gone) from the raw files. For the per-board numbers and `possibly-reposted`, S10 compares the summary with the run's own values: a number changed in the summary after it was written is caught, but a wrong per-board count produced by S4 itself would not be, unless it also moved a total.
