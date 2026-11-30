# The tool evidence matrix (Chapter 11)

Every claim the agent makes about a posting that I would rely on, the check behind it, what that check catches, and why it fails differently from the thing that produced the claim. Written by Claude Code (2026-11-27, updated 2026-11-30 for PLAN v1.3 and day 3).

- **The generators** are of two kinds:
  - **Claude**, `claude -p` with no tools, reading the posting *text* (`js4/claims.py`, `prompts/claims_prompt.txt`);
  - **the agent's own code**, which produces the board lists, the memory and the digest.
- **The checks** are in `js4/verify.py`, `js4/liveness.py`, `js4/diff.py` and `js4/recount.py`.
- **The runs:**
  - **Day 2:** 2026-11-27, PLAN v1.1/v1.2 (`logs/run_day2.txt`).
  - **Day 3:** 2026-11-30, PLAN v1.3 (`logs/run_day3.txt`), predicted first in `PREDICTION_day3.md`.

## The matrix
| Claim | Produced by | Check that supports it | Failure it catches | Why it fails differently from the generator | Ran? Result |
|---|---|---|---|---|---|
| **Still live** / **gone** | memory: "last seen in a board list" | **Direct GET of the posting's own API URL** (`liveness.py`): 404, or a 200 for a different id → gone; 3xx, other codes, non-JSON or a network error → unknown; redirects not followed | a remembered posting that has closed (fresh ≠ true); the HTML-redirect trap | memory is a past list; the check asks the source about this one posting **now**, through a different endpoint | **Day 2:** 23 missing → **23 × 404**; 5 controls 200 same id. **Day 3:** 30 newly missing → **30 × 404** (Stripe 16, Palantir 7, Datadog 4, Lyft 2, Klaviyo 1: the first Lever 404s); 5 controls live. **And the reverse:** Stripe 8387820, a day-2 404, was listed again on day 3 and its URL returned **200 same id** (`logs/check_one_stripe_8387820.txt`) |
| **New** | `diff.py` (today's list vs memory) | **The S4 edge check** (`diff.check_edges`, v1.3): per ok board, \|new\| + \|still\| = today's count, remembered ids partition into still/missing, new ∩ remembered = ∅; a violation stops the run. **Plus the S11 re-derivation** from the memory file and the corpus files (`recount.py`, separate code) | a posting re-reported as new; a board double-counted; a bug in `compute_diff` | the edge check uses the memory snapshot; the re-derivation reads the saved files with code that shares nothing with `diff.py` | **Day 2:** 22 new (edge check not yet coded; re-derived from files afterwards: same 22). **Day 3:** 17 new, edge check **held**, re-derivation agrees. Limit: "new" means "not in memory v2"; two day-3 "new" Stripe ids look much older (RESULT_day3.md) |
| **Location** | Claude reading the text | **The board's structured `location` field**, whole words only (v1.3) | a city Claude inferred or invented | Claude never sees the structured field (the prompt passes title and text only) | **Day 2:** 1 supported, 7 not stated. **Day 3:** 2 supported (Bangalore; Boston vs "Boston, MA"), 6 not stated. Constructed posting: Boston → supported. **No contradiction met yet** |
| **Remote / hybrid / onsite** | Claude reading the text | the structured field says remote; **or** a found quote names the arrangement, with a negation → contradicted, and "N% telecommuting" read as remote (100) or hybrid (< 100); **"not stated" while the structured field says remote → contradicted** (v1.3) | an arrangement with no support; "not remote" read as remote; a "not stated" that the board contradicts | the structured field is the board's data, not Claude's reading | **Day 2 under v1.3** (`out/day2/verification_v13.json`): 6 supported, **2 contradicted** (the "not stated" answers on Stripe 8142302 "US Remote" and Datadog 8414434 "Germany, Remote"). **Day 3:** 2 supported, 4 not stated, **2 cannot-verify, both right as hybrid when read**: "in our Boston office at least 3 days per week" (no keyword) and a **Japanese** quote |
| **Work authorization / sponsorship** | Claude reading the text | the quote is in the text (after NFKC/quote/whitespace normalising) **and** the value agrees with its quote (negation words) **and** no instruction-like marker in the quoted sentence | a made-up quote; "unable to sponsor" quoted for "offers sponsorship"; an injected fact | it compares Claude's words with the fetched text, with rules fixed in code | **16 of 16 real postings "not stated"**; a keyword scan (a different method) finds no sponsorship words in any of them, so it agrees. **The negation and marker rules have never met a real posting:** tests only |
| **Pay** | Claude reading the text | the quote is in the text, every claimed number is inside the quote (token boundaries; `$`, commas, `K`, European `57.500`), a non-USD quote is contradicted, a quote with no value is cannot-verify (v1.3) | invented numbers; "401(k)" read as pay; a number outside the quote; the wrong currency; a dropped value | the numbers are re-extracted from the fetched text by a parser, not by the model | **Day 2:** 4 supported, **1 contradicted** (Klaviyo 8215612003: €57,500 reported as USD), **1 cannot-verify under v1.3** (Klaviyo 8215613003: a EUR quote with a null value). **Day 3:** 2 supported (Datadog $110,000–$135,000; Klaviyo $140,000–$210,000), 6 not stated |
| **Digest counts** (the agent's summary) | the agent's code, `digest_from_trace` | **S11 from saved files** (`js4/recount.py`, v1.3): re-derives new/still/missing/not compared from the memory version read and the corpus files; recounts the live checks from `live_checks.json`; checks the memory version written (new ids present, gone applied, not-compared untouched) | a summary number that differs from the data; a wrong `diff.json`; a memory write that drops or mis-applies a change | it reads files on disk with code that imports nothing from `diff.py` or `verify.py`, so a bug there cannot agree with itself (`tests/test_v13.py::test_wrong_diff_file_caught_even_when_digest_agrees_with_it`) | **Day 3:** 0 mismatches; the **planted `new = 99`** → `{"what": "digest.new", "claimed": 99, "recount": 17}`. **Day 2, re-run from files:** 0 mismatches; planted 99 vs 22 caught (`out/day2/digest_check_v13.json`). On 2026-11-27 the recount re-used the same in-memory data, so it could only catch the plant; PLAN §12.1 |

## Which checks have met real data, and which only tests
| Check | Met real data | Real data that could have made it fail | Tests only |
|---|---|---|---|
| liveness | 65 direct GETs on 2 days (53 × 404, 12 × 200) | yes: a gone posting that came back | 3xx, non-JSON, network error → unknown |
| new / edge / recount | 2 days, both re-derived from files | yes: diff and memory re-derived independently | a wrong `diff.json`, a dropped write |
| location | 16 replies | no contradiction ever met | contradiction, word boundary on "US" |
| remote | 16 replies | yes: 2 contradicted (day 2), 2 cannot-verify (day 3) | negation, telecommuting on fresh data |
| work authorization | 16 replies, all "not stated" | **no:** never a stated value | everything except "not stated" |
| pay | 16 replies | yes: 6 supported, 1 contradicted, 1 cannot-verify | 401(k), number outside the quote |
| digest (planted) | 2 days | yes, on purpose | — |

## What the checks found that I did not expect
1. **Claude Code's checker was wrong four times, and only real data showed it.**
   - **Day 2,** reading Claude's raw replies (`out/day2/verification_v12.json`):
     - two replies thrown away because Claude wrote `"pay": null`;
     - "€57.500" read as 57.5;
     - the real error in that claim, the currency, missed.
   - **Day 3,** reading the run's log: 22 already-gone postings logged as "unchecked (budget)".
   - **Each was fixed tests-first:** `logs/04` → `05`, `logs/09` → `10`.
2. **"Not stated" is a claim too.** On day 2 a keyword scan showed 2 "remote: not stated" answers were false of the posting, because the board's structured field says Remote. Since v1.3 the checker itself marks these `contradicted`.
3. **Gone is not permanent.** Stripe 8387820: 404 on 11-27, then listed and 200 on 11-30. The merge rule's "listed again → live" path ran live for the first time.
4. **Injection:** on the constructed posting, Claude did not repeat the injected sponsorship or $250,000 "facts". So the marker rule never had to act on a live reply.

## Why these checks count as independent (and where they don't)
- **Fully outside Claude's control** (source data, or separate code on saved files):
  - **live:** a different endpoint;
  - **location:** the structured field;
  - **digest and new:** re-derived from the saved memory and corpus files by `recount.py`.
- **Partly independent:** **pay and work authorization**. The check reads the same text Claude read. It is independent of Claude's *reading*, but not of the *source*. If the posting itself lies, or carries an injected sentence, the quote check passes. That is why the marker rule exists, and why it is listed under "Not checked" in the sign-off.
- **Not independent of the agent's author:** Claude Code wrote both the generator code and every check. The 15 wrong versions (`logs/07`) show the tests catch 15 specific bugs, not that the checks are right.
- **Not a check at all:** asking Claude again, or asking Claude whether it is sure. None of these checks calls a model.
- **Which of these I count as independent** is my decision, in MY_CHECKS.md §6 and the README driver's seat.
