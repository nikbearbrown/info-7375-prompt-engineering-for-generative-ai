# EVIDENCE — the tool evidence matrix and the checks that ran (Chapter 11)

All results come from runs on 2026-12-06. The day-2 data is **LIVE**: `runs/2026-12-06T213154Z-live`. The claims came from **real Claude calls**; the raw replies are saved in `out/claims/` and `out/judge/`.

## 1. The matrix

These are the claims the agent makes about a posting that I would rely on. "Generator" is what produced the claim; "check" is what supports it.

| Claim | Generator | Check | What failure the check catches | Why it fails differently from the generator | Ran? |
|---|---|---|---|---|---|
| **Still live** | memory (`status: live`, from the last run that saw it) | **C1a**: the id is in **today's** raw listing (ids read straight from the raw JSON, not by the parser) | memory remembering "live" for a posting that is gone (fresh ≠ true) | memory is a copy of an earlier observation; C1a reads the source today | **yes**: all 3,117 day-1 postings, plus the shortlist |
| **Still live** | memory, and C1a | **C1b**: `GET` the per-posting URL (Greenhouse/Lever) | a listing glitch, a partial listing, or a posting that is listed but closed | a different endpoint and a different request from the listing; each response is saved with its sha256 | **yes**: 10 GETs |
| **New** | memory diff (`v1-to-v2`) | **C2**: the id is absent from the **day-1 raw** file; a gone posting with the same title and locations is flagged as a possible repost | a memory bug (e.g. a key format change making old postings look new); reposts counted as new | C2 recounts from the two raw files without the memory code | **yes**: all 288 new, plus the shortlist |
| **Location** | Claude (S6, `prompts/claims-v1.md`) | **C3**: Claude's value must match a **structured** location field of the ATS (`location`, `offices`, Lever `allLocations`, Ashby `secondaryLocations`) | Claude reading a location from body text that isn't the job's (e.g. an office list in "About us") | a model's reading is compared with a field the ATS stores separately; no model is involved | **yes**: 1 claim |
| **Remote / hybrid / onsite** | Claude (S6) | **C3**: Ashby `isRemote`, Lever `workplaceType`, or "Remote" in a structured location | Claude inferring remote from wording ("travel", "distributed") | a structured field, not text | **yes**: 1 claim, **unchecked** (Greenhouse has no structured hybrid field) |
| **What the employer says about sponsorship / work authorization** | Claude (S6) | **C4**: `offers`/`does_not_offer` need a quote found in the posting that contains a sponsorship word; `not_stated` needs **none** of `sponsor`, `visa`, `work authorization`, `authorized to work`, `immigration` in the whole posting | an invented sponsorship statement; a wrong "not stated" | an exact string lookup over the posting; it can't be persuaded | **yes**: 1 claim |
| **Pay** | Claude (S6) | **C5**: the quote is found, and every number in the claim appears in the posting after numeric normalization (`$180K` = `180,000`); `not_stated` needs no `$` amount anywhere | invented or altered numbers; a missed pay range | arithmetic on the source text | **yes**: 1 claim, plus a **planted** error |
| **The summary's numbers** (live / new / absent per board) | the report writer, from memory | **C6**: recount each number from the **two days' raw JSON**, not from memory | a number in the summary that differs from the trace ("42 in the trace, 99 in the claim") | an independent recount from the source files, without the memory code that produced the numbers | **yes**: 18 numbers, plus a **planted** error |
| B's `yes` (the Claude judge) | Claude (S5) | the S5→S6 edge: a non-empty quote, found in the posting, and **not board boilerplate** (a line in ≥ 50% of that board's postings that day) | a `yes` resting on nothing, or on the Databricks footer (CE4) | an exact lookup plus a count over the board's postings | **yes**: 12 judgments (1 yes, which passed) |

**What none of these can catch:**
- A quote that is really in the posting but doesn't mean what the claim says. C4 checks a sponsorship *word* is in the quote, not that the sentence says "we sponsor".
- A structured ATS field that is itself wrong.
- The injection demo showed a third case: a planted instruction whose suggested quote ("perfect fit") is real text in the posting would **pass** the quote check (see MEMORY.md §5).

## 2. What ran: real data (day 2)

**Command:** `python3 -B -m agent.checks --diff v1-to-v2`. Output: `out/summary-checked.md`, `out/checks.json`, `out/liveness/`.

**The shortlist is one posting.** Of 288 new postings:
- worker A kept 2;
- worker B said `yes` to 1 of them, `greenhouse/databricks/8910846002`, "Associate Forward Deployed Engineer";
- so S6 generated 4 claims about it.

| Claim (8910846002) | Value (Claude) | Check | Verdict | Detail |
|---|---|---|---|---|
| location | "Mountain View, California; Remote - California (Hub Cities: NYC \| Mountain View)" | C3 | **checked (partly)** | "Mountain View, California" and "Remote - California" match structured fields; **"Hub Cities: NYC" does not**. It comes from the text, and no structured field confirms it. |
| remote | "hybrid" | C3 | **unchecked: no source to look up** | Greenhouse has no structured hybrid/onsite field |
| sponsorship | "not_stated" | C4 | **checked** | none of the five sponsorship words occur anywhere in the posting |
| pay | "not_stated" | C5 | **checked** | no `$` amount anywhere in the posting |
| live | true (memory v2) | C1a | **checked** | the id is in today's raw listing |
| live | true (memory v2) | C1b | **checked** | direct GET → HTTP 200, same id |
| new | true (memory v2) | C2 | **checked** | the id is absent from the day-1 raw listing |

The 18 summary numbers (6 boards × live/new/absent) are **all checked** by C6.

**Total:** 25 claims, 24 checked, 0 withdrawn, 1 unchecked. Because one claim is unchecked, the report says *"This summary is NOT fully checked."*

**C1b, 10 direct GETs** (`out/liveness/_index.json`, each body saved with its sha256). They were chosen as: the shortlisted posting, 2 still-listed controls, and 7 absent postings drawn with the committed seed.

| Listing says | Direct GET | Count | Verdict |
|---|---|---|---|
| live | 200, same id | 3 | checked |
| gone | 404 | 7 | checked |

The listing and the direct lookup agreed in all 10.

## 3. What ran: the planted errors (SEEDED)

**Command:** `python3 -B -m agent.checks --diff v1-to-v2 --planted`. Output: `out/planted/`.

Each planted error is a copy of a real output with **one fact changed**, run through the same check function as the real one.

| Planted | Changed | Check | Result |
|---|---|---|---|
| `out/planted/summary-planted.md` | Notion "**16** new" → "**99** new" | C6 | **withdrawn**: "summary says 99, raw recount 16" |
| pay claim | `not_stated` → `{min 42000, max 99000}` with quote "$42,000 - $99,000" | C5 | **withdrawn**: "quote not found in the posting" |
| location claim | → "Austin, Texas" | C3 | **withdrawn**: "no part matches structured locations ['Mountain View, California', 'Remote - California']" |

This is the "42 in the trace, 99 in the claim" case. The trace and the raw file say Notion had 16 new postings; the planted summary says 99. C6 recounted from the raw files and caught it.

## 4. Tests for the checks

`tests/test_checks.py` (6) and `tests/test_workers.py` (11) use constructed postings only. They cover:
- C4 and C5 catching a wrong `not_stated`;
- an invented quote;
- an empty-quote or footer-quote `yes` (CE4);
- numeric normalization;
- C6 on a planted 99.

**These tests were written together with the code, not before it.** So were `tests/test_js4.py` (`4bb7b37`) and `tests/test_claude_call.py`.

Only the memory tests came first:
- `tests/test_memory.py` before `agent/memory.py`: `e7edfa5` before `39da73a`;
- its v1 additions before the v1 code;
- the baseline test before the equation fix.

Claude wrote all of these tests, not me.
