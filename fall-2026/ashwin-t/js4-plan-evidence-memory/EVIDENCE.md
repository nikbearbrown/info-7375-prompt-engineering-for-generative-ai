# Tool evidence matrix (Chapter 11)

**Written by Claude Code on 2026-12-06** from the code and from runs that actually happened. It states mechanisms and
results only. **Whether each check counts as independent is Ashwin's judgment, in `MY-DECISIONS.md` Part D**, not
this file's. The "failure it catches" and "what it cannot catch" wording comes from the `catches` / `residual` fields
the checker writes into `checks.json` (code by Claude Code).

Runs referred to:
- **Live run** `runs/2026-12-06T18-57-28Z-live/`, triggered by Ashwin, exit 0, audit passed, approved by Ashwin.
- **Planted-error demo** `evidence/planted-2026-12-06T18-57-28Z-live/`, run by Ashwin; an earlier invalid attempt is
  kept in `evidence/planted-2026-12-06T18-57-28Z-live-attempt-1-INVALID/` with `NOTE.md`.
- **SEEDED replay** `seeded-memory-nov9-dec6/`, run by Claude Code, approved by Ashwin (both days).

## 1. The matrix

The producer is S3 (`compare.py`, which uses `greenhouse.py` and `textnorm.py`). The checks are S4
(`checks.py` + `rawread.py`) and S6 (`audit.py`, which reads the rendered report). `rawread.py` must not import the
producer modules; `tests/test_checks.py::test_checker_does_not_import_the_producer` enforces that.

| Claim the agent makes | How the producer makes it | Check | How the check differs mechanically (fact) | Failure it catches | What it cannot catch | Live result |
|---|---|---|---|---|---|---|
| **Still listed** (shortlisted posting) | id appears in the board's list response | S4 per-job liveness: a separate GET to `/v1/boards/{board}/jobs/{id}`; 200 with the same id = supported, 404 = contradicted, anything else = insufficient | different request, different endpoint, different time, different parser (`json` on the per-job body) | a list response that still shows a posting the source no longer lists | same provider; a 200 means listed, not that anyone is hiring. Only 2 per run (budget), the rest stay "observed in the board list" | klaviyo 8041054003: HTTP 200, id matches → **supported**. Also hubspotjobs 5986119 (rejected by the filter; smallest id): 200 → supported |
| **New to memory** | set difference of list ids against the memory baseline, in `compare.diff_board` | S4 recomputes membership from the frozen baseline snapshot and checks the baseline revision | ids read straight from JSON by `rawread`; baseline read from the run's own snapshot | a diff computed against the wrong memory or with unqualified ids | "new to my memory" is not "newly published"; a posting first seen today may be old | baseline revision 0 → **supported** (every id new) |
| **Board counts** (observed / new / still listed / not observed) | `compare.build` from the producer parser | S4 recount from raw ids; S6 recounts again from the rendered numbers | separate id extraction (`rawread.jobs_by_id`) | a wrong count or set difference in the producer; a report number changed after S4 | both read the same list response | klaviyo 131/131/0/0, hubspotjobs 63/63/0/0 → **supported** |
| **Location** | `location.name` via the producer parser | S4 reads `location.name` from the raw JSON; S6 compares the displayed quoted string | no normalizer on the checker side | a normalizer that rewrites or drops the location | the employer's field itself may be wrong or incomplete (offices, description) | "Boston, MA" → **supported** |
| **Remote** | "remote" in the location field | S4 recomputes from the raw location field | same field, separate code | a remote flag invented or lost by the producer | remote wording in the description is not checked | no → **supported** |
| **Sponsorship / work-authorization wording** | regex over the producer's normalized text; up to 3 sentences | S4 searches the checker's own HTML-to-text (`html.parser`) for the wording; quotes must appear in the source | different text extraction | a quote the producer invented or altered; wording the producer missed | what the wording means for Supriya (human review); "none found" is unknown, not "no sponsorship" | none found → **insufficient** (stays unknown) |
| **Pay amounts** | `compare.pay_ranges`: a range regex with nearby pay words | S4: every claimed amount must be among the checker's own money tokens (`rawread.comp_amounts`); S6: every displayed `$` amount must be in the source | different money pattern and text extraction | a number misread, rounded or swapped by the producer, or changed after S4 | which location or level each range is for | $116,000–$174,000 → **supported** |
| **Pay currency** | the range regex's currency group | **not checked** by S4 or S6 | — | — | a wrong currency label would pass | "USD" shown; unverified by any check |
| **Pay unit** ("per year" / "per hour" / "unit not stated") | words within a window around the range | S6 only: fails a displayed unit if the **whole posting text** has no matching word | whole-text search, not a window | a unit invented where the posting has no such word at all | a unit invented when the word appears elsewhere in the text (**this missed a planted error**, §3) | "unit not stated" shown |
| **Remembered but not seen** (fresh is not true) | ids in memory (or the historical JS1 memory) missing from today's list | S4 per-job GET for at most 2 missing ids; 404 = contradicted (no longer listed), no response = insufficient | different request and endpoint | a remembered posting presented as current | one 404 at one endpoint at one time; a posting could be re-listed | historical klaviyo 7517734003 and 7554273003: **404 → contradicted**. Of 156 remembered ids, 67 were not in the list; 65 were not rechecked |
| **The rendered report as a whole** | S5 `render.py` from claims and checks | S6 audit of the report **text** after rendering: header, tags, every claim shown once, numbers recomputed from raw/trace/memory, qualifiers equal to S4's results, observation times | reads the output text, not the renderer's inputs | a fact changed between S4 and the report (R1 counterexample) | anything S4 itself got wrong (S6 trusts S4's qualifiers) | 8 of 8 claims displayed, **0 failures** |

## 2. Checks that ran (live run, `checks.json`, `final-audit.json`)

| Check | Ran on | Result |
|---|---|---|
| S4 count recount | klaviyo, hubspotjobs | supported, supported |
| S4 newness recomputation | klaviyo 8041054003 | supported |
| S4 raw location / remote | klaviyo 8041054003 | supported, supported |
| S4 pay amounts | klaviyo 8041054003 | supported |
| S4 sponsorship wording | klaviyo 8041054003 | insufficient (none found) |
| S4 per-job liveness | klaviyo 8041054003, hubspotjobs 5986119 | supported (HTTP 200), supported (HTTP 200) |
| S4 per-job absence recheck | klaviyo 7517734003, 7554273003 (historical JS1 memory) | contradicted (HTTP 404), contradicted (HTTP 404) |
| S6 post-render audit | `report.md` | passed, 0 failures |

Total: 6 HTTP attempts of 12, 2.2 s.

## 3. Planted errors (the "42 in the trace, 99 in the claim" case)

`python3 -m agent4 planted-demo 2026-12-06T18-57-28Z-live`, run by Ashwin on 2026-12-06 after the fix in `f3d98534`.
Each case changes one fact in a **copy**; the run folder is not modified. A case counts as caught only if the checker
reports a failure on the changed line that the unmodified control does not have.

| Case (labeled PLANTED) | Changed | Checker | Caught | Checker's reason |
|---|---|---|---|---|
| control | nothing | S6 | passed (as it should) | — |
| count | klaviyo "131 observed" → "99 observed" (raw has 131) | S6 | **yes** | displayed counts differ from the raw recount |
| pay | $174,000 → $184,000 | S6 | **yes** | displayed pay amount not in the source's compensation text |
| unit | "unit not stated" → "per year" | S6 | **no** | none: the posting text contains "annual" (in "annual cash bonus plan"), and the unit rule searches the whole text |
| qualifier | sponsorship "(check: insufficient)" → "(check: supported)" | S6 | **yes** | qualifier 'supported' but S4 recorded 'insufficient' |
| absence | 7517734003 "HTTP 404 (check: contradicted)" → "HTTP 200 (check: supported)" | S6 | **yes** | absence line differs from memory/trace; qualifier differs from the recheck |
| producer claim | pay claim max 174000 → 184000 before rendering | S4 | **yes** | control supported, planted contradicted |

**Result: 5 of 6 caught.** The miss is real and is reported as it happened (`console.txt`, `planted-results.json`).

**The first attempt was invalid** (Claude Code's bug, not the agent's): the demo audited without the historical JS1
memory that the run uses, so the control failed and two "catches" were false. See
`evidence/planted-2026-12-06T18-57-28Z-live-attempt-1-INVALID/NOTE.md` and the fix in `f3d98534`.

## 4. Known gaps (not checked, or checked too loosely)

- **Pay unit:** S6's unit rule searches the whole posting, so an invented "per year" passes when "annual" appears
  anywhere (§3). The producer's own window rule did not show a unit here.
- **Pay currency:** no check compares the displayed currency with the source.
- **Which pay range applies** to which location or level: not checked.
- **Sponsorship meaning:** never checked; wording only.
- **Liveness coverage:** 2 postings per run; all other "listed" statements are list observations only.
- **Shared source:** every check reads the same employer's data; a wrong employer statement passes all of them.
