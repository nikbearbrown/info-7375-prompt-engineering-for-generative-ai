# Day 3 result, point by point against `PREDICTION_day3.md` (committed `3d43b24`, before the run)
**Run:** `python3 -m js4.run --run day3`, live, 2026-11-30 15:21 ET (`logs/run_day3.txt`, commit `b009688`). Claims: `python3 -m js4.claims_run --run day3`, 15:22:50–15:23:32 ET. Written by Claude Code; the "read by hand" checks below were done by Claude Code. My own checks are in `MY_CHECKS.md`.

| # | Prediction | What happened | Held? |
|---|---|---|---|
| P1 | 5/5 ok, none suspect, 5 requests | 5/5 `ok`; n = Klaviyo 124, Datadog 392, Stripe 765, Lyft 141, Palantir 299 | **held** |
| P2 | no pending replay | "pending deltas replayed first: none" | **held** |
| P3 | new 5–80; missing = 23 already gone + 5–80 newly missing; not compared 0 | **new 17** (Stripe 9, Datadog 6, Klaviyo 1, Palantir 1); **newly missing 30** (Stripe 16, Palantir 7, Datadog 4, Lyft 2, Klaviyo 1); not compared 0. But missing = **22** already gone + 30, not 23 + 30: one day-2 `gone` posting was **listed again** (the surprise below) | **held, except the 23** |
| P4 | edge check holds | "edge check (PLAN §3): holds" | **held** |
| P5 | every checked missing posting → 404; 5 controls live; gone ones not re-checked | **30 of 30 → HTTP 404**, including **7 on Lever** (the first Lever 404s; on day 2 only Greenhouse had any). 5/5 controls 200 with the same id. Budget: 30 of 35 needed, so none skipped | **held** |
| P6 | memory v2 → v3 by `js4.run day3` | v2 → **v3** (1,773 postings), attempt 1 | **held** |
| P7 | worker B StaleWrite, notes v3 → v5 | A wrote v4; **B: StaleWrite** (expected 3, found 4), re-read, wrote **v5**. All 5 notes kept (`logs/workers_day3_events.json`) | **held** |
| P8 | recount from files: 0 mismatches; planted 99 caught | **0 mismatches** from the saved files (`out/day3/digest_check.json`); planted `new = 99` → `{"what": "digest.new", "claimed": 99, "recount": 17}` | **held** |
| P9 | filter keeps 0–2 | kept **0** of 17 | **held** |
| P10 | claims < $0.25, all parse, no `unsupported`, ≥ 1 pay supported, work auth mostly not stated | **$0.184** for 8 calls; 8/8 parse; 0 `unsupported`; **2 pay supported** (Datadog $110,000–$135,000; Klaviyo $140,000–$210,000); work authorization 8/8 `not-stated`, and a keyword scan of the 8 texts finds no sponsorship words, so it agrees | **held** |

## The surprise: a "gone" posting came back
- **Stripe `8387820`, "Deal Pricing":**
  - **Day 2 (2026-11-27 21:22 ET):** missing from Stripe's list, and its own URL returned **HTTP 404**, so memory v2 marked it `gone`.
  - **Day 3 (2026-11-30):** it is **in Stripe's list again**, so memory v3 has it `live` (board-list source, 15:21:28).
  - **A direct GET at 15:22:05** returned **HTTP 200 with the same id** (`logs/check_one_stripe_8387820.txt`).
- **What it means:**
  - "Fresh is not true" runs both ways. A 404 is also a dated observation, not a permanent fact. A posting can be taken down and put back.
  - The merge rule handled it as planned: newer source wins, and listed again → live (PLAN §10.6).
  - **What the design does not do:** S5 never re-checks a `gone` posting. A gone posting that came back on its own URL, but not in the list, would stay `gone`. Here the list caught it.
- **Related, not proven:** two of day 3's "new" Stripe postings have much lower ids (7600792, 8076652) than the rest. They were not in the 2026-11-25 collection either. They may also be older postings put back. Memory cannot say: "new" means only "not in memory v2".

## A bug the run exposed (fixed tests-first; the run's own output kept as it was)
- **The bug:** the S5 log line and `out/day3/report.md` say "missing from list 52 (checked 30, **unchecked 22**)" and "missing but unchecked (**budget**) 22".
  - All 22 were **already `gone` in memory**. S5 does not re-check those, and only 30 of the 35 missing GETs were needed.
  - So "unchecked (budget)" was false. Day 2 could not show this, because nothing was gone yet.
- **The fix:** `tests/test_regression_day3.py` first (`logs/09`: 2/2 fail), then `liveness.split_unchecked` (`logs/10`: 69/69). Future logs say "already gone in memory (not re-checked) 22; unchecked (budget) 0".
- **What I kept:** the day-3 log and report, unedited, as the evidence.

## The v1.3 checker rules, on their first fresh data
**Claude Code read all 8 raw replies against the posting texts.**
- **No verdict is wrong.** Two are weaker than they should be:
  - **Klaviyo 8214069003, remote = hybrid,** quoting "You can be in our Boston office at least 3 days per week." That is hybrid, but the quote never says the word, so the result is `cannot-verify`.
  - **Datadog 8413335 (Tokyo), remote = hybrid,** quoting the Japanese "ハイブリッド・ワークプレイス" (hybrid workplace). The check looks for the English word, so the result is `cannot-verify`. **A new gap: non-English postings.**
- **The rules that fired:**
  - location on word boundaries ("Bangalore" vs "Bangalore"; "Boston" vs "Boston, MA": both supported).
  - **Did not fire, because nothing triggered them:** telecommuting, not-stated vs a structured remote (no day-3 board location says remote), the null-value pay quote, and the negation in remote.
  - **So day 3 does not yet test those four rules.**
- **Location "not stated" while the board has a structured location** (6 of 8): Claude reads only the text, so this is true of the text. The checker does not flag it; for remote, v1.3 does. Not changed.

## Liveness GETs on 2026-11-30
- **35 in the run, plus 2 by `tools/check_one.py`.** The second of those was a mistake (a repeated command, output discarded).
- **Total 37**, within the 40 in `budgets.json`.
