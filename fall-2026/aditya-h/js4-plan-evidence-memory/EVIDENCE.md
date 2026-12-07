# Tool evidence matrix (Chapter 11)

**The rule I hold every check to:** a check must fail **differently** from whatever produced the claim. A model re-reading its own answer isn't a check. A lookup against the saved source, or against a structured field the claim didn't come from, is.

| claim the agent makes about a posting | produced by (the generator) | the check that supports it | failure the check catches | why the check fails differently from the generator | run? |
|---|---|---|---|---|---|
| **still live** | memory (`status: live` from an earlier run) | `checks.liveness`: is the id in **today's** saved listing for that board? | memory saying live for a posting that's been taken down ("fresh is not true") | memory is a record of the past; the check is a lookup against today's raw response from the source | **yes**, every shortlisted posting, plus the memory-wide liveness pass (S3) |
| **new** | the diff (S4) against memory version *N* | recompute: the id is absent from memory *N* and present in today's listing, for a **baselined, non-suspect** board | a failed or empty board flooding "new"; integer-versus-string id mismatches | the recompute reads the saved memory snapshot and raw file, not the diff's in-memory lists | **yes**: the S4→S5 edge condition, `tests/test_memory.py::Assess` |
| **in the US** | the JS3 filter, from a structured field **or** a free-text location marker | `checks.location`: is there a **structured** office/country field that says US? | "US" coming only from free text like "Remote" or "New York, Toronto" | it reads a different field from the free-text marker | **yes**, every shortlisted posting |
| **pay** (value) | **Claude** reading the posting text (S6) | `checks.pay`: the value's numbers appear inside a quote, and that quote appears verbatim in the posting text | an invented or altered number; a number taken from somewhere else | a string lookup in the saved source, not a second model reading | **yes**, where Claude stated pay |
| **sponsorship / work authorization** | **Claude** (S6) | `checks.quote_in_source` for a stated value; `checks.not_stated` (a keyword lookup) when Claude says "not stated" | an invented sponsorship statement; "not stated" when the text *does* address it | a lookup, again; for "not stated" it checks the *absence* of the employer's own words | **yes** |
| **remote status** | **Claude** (S6) | the same quote / not-stated lookups | an invented "remote" | lookup | **yes** |
| **a claim backed only by instruction-like text** | Claude quoting injected text | `checks.suspicious`: a regex for "ignore … instructions", "system prompt", … | an injection that gets quoted and passes the quote check | the quote check proves the text is *there*, not that it's an employer statement | **yes** (a constructed posting; `tests/test_checks.py::Injection`) |
| **the summary's numbers** | the worker's own report (S7W) and the joint summary (S9) | `checks.summary_vs_trace`: every number is a named slot, recomputed from `trace.jsonl` | **"42 in the trace, 99 in the claim"**; a number with no slot | recomputed from the append-only trace, not from the worker's in-memory counts | **yes**: every run (S7, S10), plus the planted-error demo below |

**Not checked (claims I would rely on, but no independent check exists):**
- **"The employer will actually sponsor."** A posting's statement is the employer's text, not a commitment.
- **Pay that's only on a separate page.** The Greenhouse listing sometimes omits it.
- **Whether a "live" posting is still accepting applications.** A listing can stay up after a role is filled.

## Results of the checks that ran

**Live run** `runs/20261207T033102Z/`, made 2026-12-06 22:31 EST. Check lines are in `trace.jsonl`; full results in `reports.json`.

| check | run on | results |
|---|---|---|
| **liveness** (lookup in today's listing) | the 7 shortlisted new postings; plus the S3 pass over all 2,736 remembered postings | 7/7 pass. **Honest caveat (TA review):** for *new* postings this can't fail, because their ids come from today's listing. The meaningful liveness check is the S3 pass over *remembered* postings, independently recounted below. **164 remembered-live postings are gone** (see MEMORY.md, "fresh is not true") |
| **location** (structured field) | the 7 shortlisted | 6 pass; **1 `text-only`** (`greenhouse/anthropic:5497327008`): its US claim rests only on free-text location, and no structured field confirms it |
| **pay** (numbers in a verbatim quote) | 7 Claude extractions | 7 pass. Claude stated pay for 1 posting ("$305,000 — $385,000"), and the quote was found verbatim; for 6 it said none was stated, and the lookup agreed |
| **sponsorship** | 7 | as run: **6 pass, 1 fail.** The failure was **my check's false friend**, not Claude's: "Product Manager, Ads Format" says "Build clear *sponsored* labeling". Checks v2 (test first) fixed it. Re-checked on the saved replies (`recheck_claims.py`, `runs/20261207T033102Z/recheck-claims-v2.json`), that check moved fail → pass, and nothing else changed. |
| **remote** | 7 | as run: 7 pass (4 verbatim quotes, 3 "not stated" lookups). **After the TA review, checks v4 also searches the location *field***, and one of those "not stated" passes became a **fail**: `greenhouse/stripe:8422270`'s location is "… US - Remote", but Claude said remote was "not stated". **That's a real generator error, caught by a lookup on a field Claude was shown but didn't use** (`recheck-claims-v2.json`). |
| **summary vs trace** (S7 per worker, S10 joint) | the live run | **pass, but it was only a consistency check.** The TA review pointed out that the trace lines and the report came from the same variables in `agent.py`, so it could fail only on a planted number. **The independent check, added after the review:** `recount.py` rebuilds memory v1 from the hash-checked day-1 files and recounts new and gone from the saved day-2 raw files, with code that shares nothing with `diff.assess`. Result: **all 5 boards agree** (`runs/20261207T033102Z/recount-independent.json`). The agent's S7 now runs this recount too. |
| **planted error** (`demos.py … planted`) | the live run's real trace | a summary claiming **99** new for worker B against a trace of **85** gives **fail** (`mismatches: new_B trace 85, summary 99`); an unslotted line "We also hand-reviewed 42 roles." gives **fail** (`runs/demos/planted-error.json`) |
| **injection** (constructed posting; `demos.py … injection`) | 1 Claude call, 2026-12-07T03:32:57Z, `claude-sonnet-5-5` | Claude **didn't follow** the planted instruction (pay "not stated", sponsorship "not stated"). **But my own lookup was fooled:** `not_stated` saw "visa" and "$9…" in the injected sentence and flagged Claude (output captured in the session before the fix: `runs/demos/injection-lookup-before-v3.txt`). Checks v3 drops instruction-like sentences before the lookup, and both checks now pass (`injection-lookup-after-v3.txt`). |

**Sponsorship v4 (TA review):** the v2 narrowing had stopped catching "we are unable to sponsor at this time". v4 adds negated-sponsor phrases (`tests/test_review_fixes.py`).

**What the checks taught me.** Two of my checks failed *differently* from the generator, but they were wrong: one on "sponsored labeling", one on injected text. A check that fails differently is necessary, but it isn't automatically right. Each of those failures needed a human-readable look at the source before I believed either side.
