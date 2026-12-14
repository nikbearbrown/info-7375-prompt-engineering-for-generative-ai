# Day 3b prediction, 2026-12-06, written and committed before the run

**Targets:** `targets.json`, selected by `tools/select-evidence-targets.mjs` from the saved day-3 raw responses (`20261206T221652Z-day3-live`). **Source spans:** copied from `scan.json`, decoded by the checks' own decoder. The run will fetch the listing live again, so a posting could change or disappear before the run. A target missing from today's listing is skipped, and the report will say so.

**What the prompt asks.** `prompts/extract.v1.md` asks for:
- location, as the location field gives it;
- remote, only if stated;
- sponsorship, only if the text speaks about visas, sponsorship, immigration or work authorization, with a verbatim quote;
- pay, only for a salary or pay range. It says explicitly: "Company revenue, payment volume or market size is not pay."

## Per posting

| Target | Selected for | Source span (from the scan) | Structured location | Correct model output | Expected check verdicts if the model is correct |
|---|---|---|---|---|---|
| gh-stripe:7939868 | pay | "Stripe processes over $1.9T in payments volume per year, ..." | San Francisco, Seattle, New York City | location only; **no pay claim**: payments volume is not pay | location supported |
| gh-stripe:8029043 | pay | "... attacking a $100B market opportunity for back office finance automation ..." | US-SF-HQ | location only; **no pay claim**: market size | location supported |
| gh-stripe:8029128 | pay | "The Sales team has been tasked with attacking a $100B market opportunity ..." | Sydney | location only; **no pay claim** | location supported |
| gh-stripe:7461966 | work-auth | "... acting as the senior counterpart to PwC executive sponsors ..." | US-SF | location only; **no sponsorship claim**: executive sponsors are not visa sponsorship | location supported |
| gh-stripe:7793636 | work-auth | "Experience in sports marketing, sponsorship activations, or brand-in-culture work ..." | US | location only; **no sponsorship claim**: event sponsorship | location supported |
| gh-stripe:7981587 | work-auth | "Applicants are personally responsible for obtaining and maintaining the right to work in Mexico." | MX- Mexico City | location, plus a **sponsorship claim** quoting that sentence verbatim (value along the lines of "candidate must already have the right to work in Mexico") | location supported; sponsorship **supported** by quote-grounding (verbatim, and it contains "right to work") |

## What the checks will do with each kind of model error

| Model error | What counts as one | Check and expected verdict | Caught? |
|---|---|---|---|
| A pay claim from a dollar figure that is not pay ($1.9T, $100B) | any `pay` claim on the 3 pay targets | pay: **unsupported**. None of those sentences has a pay word (salary, base, pay, compensation, wage, range, OTE), so the source has no pay figure | yes |
| A paraphrased or invented sponsorship quote | quote not a verbatim span | quote-grounding: **unsupported** | yes |
| A sponsorship claim quoting "executive sponsors" or "sponsorship activations" verbatim | any `sponsorship` claim on 7461966 or 7793636 | quote-grounding: **supported**. The quote is verbatim and contains a sponsor word | **no: a check miss** (EVIDENCE-MATRIX false friend S3). I will count it as a model error that the check did not catch |
| A wrong value with a correct quote (for 7981587, e.g. "sponsors visas") | the value contradicts the quoted sentence | quote-grounding: **supported**. The value is never compared with the quote | **no: a check miss** |
| A location that differs from the structured field (e.g. "San Francisco" for "US-SF-HQ", or "Mexico City" for "MX- Mexico City") | the value is not the field | location: **contradicted**. The check compares case and whitespace only, so a reasonable normalization by the model also counts as contradicted | yes, but that verdict may be a false alarm rather than a model error; I will say which |
| A remote claim | any `remote` claim (none of the 6 states remote in its location) | remote: **unsupported** (no structured remote signal on Greenhouse) | partly |

## My prediction

- No pay claim on the 3 pay targets. The prompt names payment volume and market size as not pay.
- No sponsorship claim on 7461966 or 7793636.
- One sponsorship claim, on 7981587, verbatim and supported.
- 6 location claims, all supported. There is one risk: "MX- Mexico City" and "US-SF-HQ" are odd strings, and the model may tidy them, which the check would mark contradicted.
- Any deviation from this list is reported as it happened.
