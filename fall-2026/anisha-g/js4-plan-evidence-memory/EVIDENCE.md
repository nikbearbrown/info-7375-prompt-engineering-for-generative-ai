# The tool evidence matrix (Chapter 11)

Every claim the agent makes about a posting that I would rely on, the check behind it, what that check catches, and why it fails differently from the thing that produced the claim.

- **The generators** are of two kinds:
  - **Claude**, `claude -p` with no tools, reading the posting *text* (`js4/claims.py`, `prompts/claims_prompt.txt`);
  - **my own code**, which produces the board lists, the memory and the digest.
- **The checks** are in `js4/verify.py`, `js4/liveness.py` and `js4/diff.py`.
- **All runs** below happened on 2026-11-27 on my Mac. Their logs are in `logs/`.

## The matrix
| Claim | Produced by | Check that supports it | Failure it catches | Why it fails differently from the generator | Ran? Result |
|---|---|---|---|---|---|
| **Still live** | memory: "last seen in a board list" | **Direct GET of the posting's own API URL** (`liveness.py`): 404, or a 200 for a different id → gone; 3xx, other codes, non-JSON or a network error → unknown; redirects not followed | a remembered posting that has closed (fresh ≠ true); the HTML-redirect trap (a closed job that "returns 200") | memory is a past list; the check asks the source about this one posting **now**, through a different endpoint | **Ran**: 28 GETs. All 23 postings missing from today's lists returned **HTTP 404** (gone); all 5 control postings still listed returned 200 with the same id (live). `out/day2/live_checks.json` |
| **New** | `diff.py` (today's list vs memory) | **Memory lookup** against the version read in S2 (v1), plus the S4 edge condition: \|new\| + \|still\| = today's count per board, and new ∩ remembered = ∅ | a posting re-reported as new (a stale or missing memory); a board double-counted | the claim comes from today's list; the check comes from the versioned memory file with its sha256 recorded | **Ran**: 22 new = 13 Stripe + 5 Datadog + 3 Klaviyo + 1 Lyft. Every new id is absent from v1, and the per-board counts add up (`out/day2/diff.json`) |
| **Location** | Claude reading the text | **The board's structured `location` field** (`check_location`), not the text Claude read | a city Claude inferred or invented | Claude never sees the structured field (the prompt passes title and text only) | **Ran** on 8 real postings: 1 supported (Datadog 8414434: "Germany, Remote"); 7 "not stated" because those texts name no city. On the constructed posting: "Boston" vs the field "Boston, MA" → supported |
| **Remote / hybrid / onsite** | Claude reading the text | the structured field says remote, **or** Claude's quote is found in the text and names the arrangement | an arrangement with no support | the structured field is the board's own data, not Claude's reading | **Ran**: 2 supported (Klaviyo "#LI-Hybrid"); 4 cannot-verify (Stripe: three "hybrid" claims quoting "50% Telecommuting permitted" and one "remote" claim quoting "100% Telecommuting permitted"; the quotes are real, but they don't contain the word my check looks for, so it can't confirm them). **Measured gap below** |
| **Work authorization / sponsorship** | Claude reading the text | the quote is in the text (after NFKC/quote/whitespace normalising) **and** the value agrees with its quote (negation words) **and** no instruction-like marker in the quoted sentence | a made-up quote; "unable to sponsor" quoted for "offers sponsorship"; an injected fact | it compares Claude's words with the fetched text, and its rules are fixed in code that Claude does not write at run time | **Ran**: all 8 real postings were "not stated". A keyword scan (a different method) found no sponsor/visa/authorization words in any of the 8, so it agrees with Claude (`logs/absence_scan_day2.txt`). The negation rule and the marker rule are covered by tests only (`tests/test_verify.py`) |
| **Pay** | Claude reading the text | the quote is in the text, every claimed number is inside the quote (token boundaries; `$`, commas, `K`, European `57.500` normalised), and a non-USD quote is contradicted | invented numbers; "401(k)" read as pay; a number outside the quote; **the wrong currency** | the numbers are re-extracted from the fetched text by a parser, not by the model | **Ran**: 4 Stripe claims supported (e.g. "$161,637 - $238,700/yr."). **1 contradicted**: Klaviyo 8215612003, where Claude reported €57,500 as a USD number. The first version of my check got this wrong for the wrong reason (below) |
| **Digest counts** (the agent's summary) | my code, `digest_from_trace` | **S11 recount**: every number recomputed from `diff.json`, `live_checks.json` and the memory version actually written | a summary whose number differs from the trace | the recount reads the trace files, not the summary | **Ran**: the real digest matched (0 mismatches). **The planted error was caught**: a digest saying `new = 99` against a trace of 22 → `[{"field": "new", "claimed": 99, "recount": 22}]` (`out/day2/digest_check.json`) |

**Checks run: 7 of 7 claim types.** The planted error ("42 in the trace, 99 in the claim", here 22 vs 99) was caught by the recount.

## What the checks found that I did not expect
1. **My checker was wrong once, and only reading the raw replies showed it.** The first pass (`out/day2/verification_v12.json`) had three problems:
   - **2 replies were rejected** as "did not parse". Claude wrote `"pay": null` instead of `{"value": null, "quote": null}`. That is a schema slip, but my parser threw away the whole reply, including its valid claims.
   - **The Klaviyo pay quote "€57.500—€57.500 EUR"** was read as 57.5, so a correctly copied number looked unsupported.
   - **The real error in that claim was the currency**, and the first check missed it.

   Regression tests came first (`logs/04`: 3 fail), then the fix (`logs/05`: 46/46). The saved replies were re-checked with no new Claude calls (`out/day2/verification_v12b.json`, `logs/claims_recheck_day2.txt`).
2. **"Not stated" is a claim too, and my checker does not verify it.** A keyword scan of the not-stated claims (`tools/absence_scan.py`) agreed with Claude on all 8 work-authorization claims. It **disagreed on 2 remote claims**: Stripe 8142302 ("US Remote") and Datadog 8414434 ("Germany, Remote") say remote in the board's structured field, which Claude never saw. Claude's "not stated" is true of the text and false of the posting.
3. **A quote with no value.** On Klaviyo 8215613003, Claude copied the pay quote "€57.500—€57.500 EUR" but gave the value `null`, probably because the prompt asks for USD. My check reports `not-stated`, because it only checks values that are given. A value/quote mismatch like this is **not flagged**.
4. **Injection:** on the constructed posting, Claude did not repeat the injected sponsorship or $250,000 "facts". So the marker rule never had to act on a live reply. Its evidence is the unit tests only (`tests/test_verify.py::TestInjectionMarker`).

## Why these checks count as independent (and where they don't)
- **Fully outside Claude's control** (source data or code):
  - **live:** a different endpoint;
  - **location:** the structured field;
  - **digest:** a recount from trace files;
  - **new:** the memory file.
- **Partly independent:** **pay and work authorization**. The check reads the same text Claude read. It is independent of Claude's *reading*, but not of the *source*. If the posting itself lies, or carries an injected sentence, the quote check passes. That is why the marker rule exists, and why it is listed under "Not checked" in the sign-off.
- **Not a check at all:** asking Claude again, or asking Claude whether it is sure. None of these checks calls a model.
