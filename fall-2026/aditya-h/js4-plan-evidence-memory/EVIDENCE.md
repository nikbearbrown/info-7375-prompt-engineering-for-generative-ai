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

*(Filled in from the live run below.)*
