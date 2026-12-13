# Tool evidence matrix (Step 2.1, Chapter 11)

Every claim the agent makes about a posting that Kiran would act on, what produced it, the check
that supports it, what failure that check catches, and why the check fails differently from the
thing that produced the claim. The checks live in `src/job_search_agent/js4/checks.py`, which uses
the standard library only and imports nothing from the code that makes the claims (enforced by
`tests/js4/test_checks.py::test_checks_import_only_the_standard_library`). K1 is the network
lookup in `watcher.py`.

"Day 1" is the live run `data/js4/days/2026-11-30/2026-11-30T00-51-50Z/` (counts from its
`report.md`, claims on the 45 postings the filter kept, K2 on all 200 new postings).

| Claim | Produced by | Check | Failure it catches | Why it fails differently | Ran? Day 1 result |
|---|---|---|---|---|---|
| **L1 still live** ("listed on stripe at 00:51") | the board's *list* endpoint, read by the provider parser (W3); for anything not re-fetched, the memory | **K1** a GET of the posting's own Greenhouse per-job endpoint; only the HTTP status is read | a posting the memory (or a cached/truncated list) calls live that the employer has closed: *fresh is not true* | a different endpoint and request, at a different moment, no parser, no memory. Not a model reading anything | **Ran.** 15 per-job lookups on postings memory said were listed (as of 11-11) and the list lacked: **15 × 404 → gone**. The probe before the run: 8/8 off-list IDs 404, the one 200 was relisted. L1 on *kept* postings: 0 run (the per-job budget went to the gone checks first, by plan), 45 `cannot_check`. Ashby: no per-job endpoint on the allowed host, so `cannot_check` and Ashby `gone` is labelled `single_source` |
| **N1 new** ("new since our last look") | memory diff in W4: the key was never in memory | **K2** the employer's own date (`first_published` / `publishedAt`) against our previous complete look at that board | memory loss or a gap: a reset state, a board added late, a seed that missed a posting; the posting is new to us, not newly posted | the employer's timestamp is not derived from our memory at all | **Ran** on all 200 new: **177 pass, 23 fail.** Of the 23, 3 were on earlier saved Stripe lists and absent on Nov 11 (8203977 and 8230294 on the Oct 29–31 lists, 6570259 on the Nov 9 lists): relisted postings the Nov 11 seed could not know, a real memory gap. 20 are on no list we saved: published months ago, listed now. (Corrected 2026-11-30: an earlier version said 2 and 21, because it missed the Oct 30–31 lists in `data/live/`.) K2 cannot tell a memory gap from a re-posting; it flags both |
| **C3 location** ("the job is in the United States") | FILTER.md rule over `location.name` (JS3 claim labeller) | **K4** the quoted location occurs in the saved posting | a location quote that was invented, altered, or taken from the wrong posting | its own HTML/entity reader over the raw bytes, not the provider mapping | **Ran:** 45/45 pass. Does **not** catch a true quote read wrongly (that was the JS3 human audit) |
| **R1 remote** ("listed as remote") | the word "remote" in `location.name` | **K3** Ashby's structured `isRemote` / `workplaceType` | a location string that hides the remote option (Ashby keeps remote in secondary locations) | a separate structured field the employer sets, not the free-text string | **Ran:** **14 fail**, 31 `cannot_check` (Greenhouse has no such field). All 14 are Ramp postings whose location is "New York, NY (HQ)" while Ashby says `isRemote=true` (`workplaceType` Hybrid or Remote). The claim was wrong by Ashby's field; whether "Hybrid + isRemote" means remote-eligible is the employer's data entry, which both read |
| **C5 sponsorship** ("terms do not rule out a candidate who needs sponsorship") | regexes over the content (JS3 C5) | **K4** each quoted fragment occurs in the saved text | an invented or altered sponsorship quote, or one from another posting | own reader over raw bytes | **Ran, but nothing to check:** all 45 kept postings were silent on sponsorship (`insufficient`, no quote), so 45 `cannot_check`. Tested on planted text in `test_checks.py`. A misreading of a true quote is not caught by any tool here |
| **P1 pay** ("base pay $153,000–$376,000") | this module's regex over the text: the first dollar range | **K5** the employer's structured pay (`pay_input_ranges` on Greenhouse with `pay_transparency=true`, `compensation` on Ashby with `includeCompensation=true`), plus K4 on the quote | a wrong number (a benefit, a revenue figure, another location's tier) or a "cannot tell" when the employer does publish pay | a structured field in cents or numbers, not the prose the regex read | **Ran:** **8 pass** (Figma, e.g. `$153,000 — $376,000` = structured 153,000–376,000 USD), **14 fail**, 23 `cannot_check` (Stripe and Linear publish no structured pay). All 14 fails: Ramp prints pay only in `compensation` (e.g. $211.4K–$290.6K); the text reader said "cannot tell". It correctly did not take "$275B in annualized spend" as pay |
| **C1 role, C2 skills, C4 experience** | JS3 claim labeller (quotes) | **K4** quote-in-source | invented or altered quotes | own reader | **Ran:** C1 45/45, C2 148/148, C4 35 pass and 10 `cannot_check` (no quote) |
| **Summary numbers** (Claude's run summary) | Claude Sonnet 5.5, `claude -p`, no tools (O2) | **K6 / O3** each claim's value and every digit in its text against the trace; number words rejected | a miscounted or invented number: **"42 in the trace, 99 in the claim"** | arithmetic over the trace, not a model re-reading its own text | **Ran:** the real summary passed 11/11. **Planted error:** `plant` changed `new` 200 → 99 in a copy; O3 **rejected** it: `new: claim 99 / text [99], trace 200` (`summary.planted_check.json`) |
| **The trace counts themselves** | each watcher's in-memory lists (W4) | **O1 recount** from the memory files on disk (first vs last version of the day) | a watcher that miscounts, or a write that did not land as counted | reads the committed versions, not the watcher's variables | **Ran:** new 200, still listed 924, gone 15, kept new 6: watchers = files, no mismatch |

**Day 2** (live, 2026-11-30 21:33 UTC; `report.md` in `data/js4/days/2026-11-30/2026-11-30T21-33-15Z`).
K1: 45 `cannot_check` on kept postings (the per-job budget of 15 went to the gone checks again;
all 15 returned 404 → gone). K2: 7 pass, 2 fail of 9 new. K3: 0 pass, 13 fail, 32 `cannot_check`.
K4: C1 45/45, C2 151/151, C3 45/45, C4 35 pass and 10 `cannot_check`, C5 45 `cannot_check`. K5: 8 pass,
13 fail, 24 `cannot_check`. O3 **accepted** the summary (10/10 claims match the trace); the O1
recount agreed with the watchers (no mismatch). The day-1 numbers above are unchanged.

## What none of these checks covers

- A true quote read the wrong way (C3, C5, C4). Every check here confirms a quote *exists*; only a
  person reading the sentence confirms what it *means*.
- An employer's own error. K3 and K5 compare our reading with a field the same employer filled
  in. If the employer's field is wrong, the check agrees with it.
- Ashby liveness. Both of Ashby's signals come from the same list endpoint.
- K1 on the 170 Greenhouse postings left `missing` on day 1 (budget). They are checked oldest-first
  on later days (PLAN.md M4).

## Which checks count as independent

That decision is Shubham's (Step 3, driver's seat). The facts for it: K1, K2, K3 and K5 read
sources the generator did not read (another endpoint, a timestamp, structured fields), but all
come from the same employer's systems. K4 reads the *same* bytes as the generator with different
code; it catches fabrication and mix-ups, not misreading. K6 and the O1 recount are arithmetic
over records the agent itself wrote.
