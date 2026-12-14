# EVIDENCE — the tool evidence matrix of JS4

*Drafted by Claude Code from the saved run `runs/2026-12-06T230929Z/` (`claims.json`, `checks.json`, `summary-check.json`, `summary-planted-check.json`). Every number below is in those files.*

## The rule

Every claim the agent makes about a shortlisted job is checked by **separate code** (`js4/checker.py`, which shares no parsing code with the claim maker `js4/claims.py`). Each check is labeled with **one of four kinds** (PLAN.md section 5):

| Kind | What it is | It catches | It cannot catch |
|---|---|---|---|
| **consistency** | the same field of the same source, read again by separate code | a copying, parsing or code error between the claim and the source | anything wrong in that field itself |
| **cross-check** | a different field of the same source, for the same fact | a claim resting on one field that the source contradicts elsewhere | an error the source makes in both fields |
| **independent recomputation** | the same number rebuilt from different inputs or by different code | a bug in the memory, the diff or the summary writer | an error already in the raw bodies |
| **not a check** | a format check on a model's reply (the JS1 validator) | a reply in the wrong format | whether the reply is right |

**None of these is independent of the employer.** Every board is the employer's own data, and no outside source is used.

## The matrix, with this run's results

45 shortlisted jobs (44 Palantir, 1 Anthropic), 5 claims each, 225 claims in all. **No claim in the matrix is made by a model.** All five kinds are made by code (`js4/claims.py`) from the source, so every check is a lookup against the source by separate code. The only model output is Worker B's opinion, and it is not checked for correctness.

| Claim kind | Evidence form | Check | Kind of check | Why the check fails differently from what made the claim | Result (of 45) |
|---|---|---|---|---|---|
| **live** (Day 2) | the id equals a decoded top-level `id` in the Day 2 body, named by its hash | exact equality on decoded ids, never a text search | consistency | The claim comes from JS2's reader (`agent/boards.py`) through S3. The check decodes the body with its own code and compares ids exactly. A parsing or copying bug fails one and not the other. A list that still shows a closed job fools both, because both read the same list. | 45 supported |
| **new** | absent from the full decoded Day 1 id set, with its size and hash | rebuilt from the **two raw bodies**, not from the memory or the diff | independent recomputation | The claim uses S3's Day 1 id set. The check rebuilds both id sets from the raw bodies and never reads the memory, the diff or the parser's output. A bug in any of those fails differently. An error already in a body does not. | 45 supported. All 45 claims say **not new**: every shortlisted job was already in the Day 1 list. |
| **location / remote** | the decoded value at a named path | (a) the same path read again; (b) for Lever and Ashby, a second field (`categories.location`; `workplaceType`) | (a) consistency; (b) cross-check | (a) Separate code reads the same field: it catches a wrong path or a copying error, not a wrong field. (b) A **different field** of the employer's data: it fails when the employer's two fields disagree, which the claim maker never looks at. | 45 supported (44 with the cross-check, the Anthropic job with consistency only). 0 claim remote. |
| **sponsorship / authorization** | a verbatim quote from the posting text, or "not stated" with the pattern searched | the quote is found in the text the checker rebuilds from the body; "not stated" is searched again | consistency | The claim maker picks a sentence from the parser's text. The check rebuilds the text from the raw JSON with its own code and needs the exact quote. A paraphrased, altered or invented quote fails. A quote that is real but misread (for example, "eligible to obtain" read as "must hold") passes, because the check reads words, not meaning. | 45 supported: 36 quotes, 9 "not stated" |
| **pay** | a verbatim quote with the amounts, or "not stated" | the quote is found, **and** the checker's own parser gets the same amounts from the quote | consistency + independent recomputation | Two different amount parsers (`claims.amounts_in`, `checker.dollar_amounts`). A changed amount fails, which is what X7b showed. A range the employer wrote wrongly passes. | 45 supported: all 45 state a dollar amount |
| Worker B's verdict | the saved raw reply | the JS1 validator | **not a check** of correctness | It does not fail differently: the validator checks the reply's format, never whether Claude's reading is right. A model's reading is not a check on itself. | 45 accepted (format only) |
| summary numbers | the trace, the diff, `checks.json`, the notes, the memory history, the replies | S11 (`js4/summary_check.py`, separate code) recomputes all 58 numbers | independent recomputation (of the summary writer) | S11 imports nothing from the summary writer, the parser, the claim maker or the claim checker, and rebuilds the counts from the raw bodies named in the trace. A wrong number in the summary fails S11, which is what X7 showed. | **accepted** |

**One worked example (Anthropic, job `5440427008`, Day 2 body `d064fc20…`):**

| Claim | Claimed | Checked |
|---|---|---|
| live | true | id found among the 666 decoded Day 2 ids |
| new | false | recomputed from the Day 1 body `ff2a4167…` (677 ids): not new |
| location | "San Francisco, CA \| New York City, NY \| Seattle, WA", not remote | `jobs[496].location.name` read again: the same |
| sponsorship | quote: "Visa sponsorship: We do sponsor visas! However, we aren't able to successfully sponsor visas for every role and every candidate." | quote found in the rebuilt text |
| pay | $320,000 and $485,000, quote "…Annual Salary: $320,000 — $485,000" | quote found; the checker's parser gets [320000, 485000] |

## The planted errors

| # | What was planted | Expected | What happened |
|---|---|---|---|
| **X7** (the "42 vs 99" case) | a copy of the summary, `summary-planted.md`, with `new.greenhouse/anthropic` changed from **152** to **209** (+57) | S11 refuses it and names that number | **refused**: "new.greenhouse/anthropic: written 209, recomputed 152" (`summary-planted-check.json`) |
| **X7b, real data** | the first shortlisted job with a dollar amount (`lever/palantir/ab7e3425-…`): pay claim [135,000, 200,000] copied with the largest amount raised to 210,000 | not supported | **not supported**: the quote "…estimated to be $135,000 - $200,000" is found, but it parses to [135000, 200000] |
| **X7b, fixture** | `tests/fixtures/planted-pay.json`, a **constructed** posting: "Annual Salary: $150,000—$200,000 USD", with a claim saying $210,000 | not supported | **not supported** |

If any planted error had been accepted, the run would have stopped (section 8). None was.

## What "all supported" does and does not mean

- **It means:** the claim maker and separate checking code agree, on the same bodies, for all 225 claims. The planted errors show that the checks do refuse a wrong value.
- **It does not mean the claims are true.** "Live" means "in today's list", not "open". A posting's pay range is what the employer wrote. And 44 of the 45 jobs come from one board, so the cross-check was tried almost only on Lever's fields.
- **The Lever cross-check is one-sided** (a detail of the code, not of the plan): it flags a disagreement only when `categories.location` names "Remote" and `workplaceType` is not remote. A location that does not mention remote says nothing either way.
