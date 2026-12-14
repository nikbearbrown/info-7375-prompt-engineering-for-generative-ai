# Tool evidence matrix — Job-Search Agent 4

**Claude's draft, reviewed by me on 2026-12-06.** Every number below was read from the saved run files named in each row. The reasons in the "fails differently" column follow PLAN.md §7, which I wrote at `5c89148`, and add what the code actually does. My sign-off records the checks I accept and their limits.

**Runs it draws on:**
- Day 1, seeded replay of the 2026-11-10 JS2 response: `runs/js4/2026-11-29T04-05-43Z_day1-seeded_*`.
- Day 2, live: `runs/js4/2026-11-29T04-07-22Z_day2-live_*`.
- Planted-error check: `runs/js4/planted/`.

**Claim lists:** every claim and its check result is in each run's `_checks.json`.

## The matrix

| # | Claim the agent makes about a posting | Produced by | Check (name in the code) | Failure the check catches | Why it fails differently from the producer | Run? |
|---|---|---|---|---|---|---|
| 1 | **Present at fetch** ("live"), with an observation time | The memory record's `status`, or the parser's ID list | `raw_id_presence`: is the ID in a fresh `json.loads` of the saved 200 body (`claims.raw_index`) | Memory saying a posting is present when the response no longer lists it | It reads the response bytes saved at fetch time, not memory. It uses its own parse, not `jsfilter.load_board`, and the run fails the board if the two ID sets differ. It cannot show that the posting is still open after the fetch time. | **Yes.** All current IDs were supported (215 on day 1, 183 on day 2). The day-2 diff separately contradicts 60 prior memory statuses; these are not failed day-2 S5 claims. |
| 2 | **Gone from listing** | Memory's diff (S6: a record present before, absent now) | `raw_id_presence` on the day-2 body, plus the S8 recount | A posting marked gone while it is still listed, or a missed disappearance | Same reasoning as row 1. "Gone" means absent from this board's listing, not that the employer closed the role. | **Yes.** 47 Klaviyo, 13 Duolingo, 0 Patch My PC. An independent recount (no `jsmemory` import) matched the ID lists exactly. |
| 3 | **New** since 2026-11-10 | Memory: day-2 IDs not already in the memory records | `raw_set_difference`: day-2 raw IDs minus seeded raw IDs, from both bodies | A lost or stale memory write that makes an old posting look new, or hides a new one | It never reads memory. It recomputes from the two saved response bodies (the two-day check runs after the S6/S7 memory writes). | **Yes, day 2.** Supported on all 3 boards: 22 new on Klaviyo, 6 on Duolingo, 0 on Patch My PC. |
| 4 | **Title** (which posting it is) | JS3 filter v1's normalized view (`_greenhouse_posting` / `_lever_posting`) | `raw_field_lookup` on `title` (Greenhouse) or `text` (Lever) | A field mix-up or a title altered by the normalizer | It is an exact lookup of the raw field, not the normalized string. The test `test_contradicted_claim_refuses_before_memory` plants a misread title, and the run refuses before memory is written. | **Yes.** 215 of 215 and 183 of 183 supported. |
| 5 | **Location / remote** | The same normalized view. For Lever, `categories.location` and `workplaceType` are kept as separate values | `raw_field_lookup` on `location.name`, or on `categories.location` plus `workplaceType` | A remote overclaim, or the JS2 bug where `workplaceType` was dropped | It compares the raw fields themselves, not the combined location string the JS2/JS3 filter used. | **Yes.** 215 and 183 supported. **Not caught:** every Lever posting limits remote work to residents of listed U.S. states (in `additional`), and no field check sees that. |
| 6 | **Employer's work authorization / sponsorship statement** | A sentence classifier over JS1's `strip_html` text. Values: `not_eligible_for_sponsorship`, `requires_existing_authorization`, `employer_states_supports_work_authorization`, `will_sponsor`, `unknown` | `source_sentence_polarity`. The excerpt must appear in the source field, read another way (Python's `HTMLParser`; Lever's `*Plain` fields). The negation and "sponsor" words in the excerpt must agree with the value | An invented quote, or "not eligible" turned into "will sponsor" | It re-reads the source text by a different route and tests polarity on the quoted words. **It still reads the same employer sentence and uses keyword rules**, so it cannot catch a misreading of scope (for example, whose authorization a sentence means). Mutant M12 showed the "different route" is not pinned by any test. | **Yes, on probes only.** 8 supported, 9 unknown (day 1). 8 supported, 10 unknown (day 2). Details below. |
| 7 | **Pay** (min, max, currency, period) | Lever `salaryRange`. For Greenhouse, a `$`-digit scan that is only ever `unknown` | `raw_salary_range`: re-read the raw `salaryRange` for that posting ID and compare all four keys | A wrong number, the wrong posting's pay, or hourly versus annual confusion | It looks up the posting's own raw field by ID, so pay borrowed from another posting fails (`test_pay_from_a_different_posting_is_contradicted`). Greenhouse has no structured pay field, so nothing is claimed there. | **Yes.** 3 Lever ranges supported on each day. Greenhouse pay was `unknown` for every probe. |
| 8 | **Summary counts** (postings / new / gone / retained per board) | `summary.build_summary` from the trace | `raw_recount`: the summary's boards must equal the trace's successful boards (added after the runs, PLAN.md §11b); for each board, re-read its saved raw body, recount, recompute the sets, and require the text to match | **The planted error:** a wrong number for a board, and (since §11b) a traced board left out of the summary or an extra board added | It does not use the trace's counts or memory (`test_check_recomputes_from_raw_not_from_the_trace_count`). Before §11b it took the board list from the summary itself. | **Yes.** Both real three-board summaries passed, and the labeled 149→99 copy was refused. A review check omitted Patch My PC and the **pre-fix** check wrongly accepted it. The saved runs used the pre-fix code. `test_post_run_summary_rejects_omitted_trace_board` fails on that code and passes after the fix, which accepts the saved day-2 summary. |
| 9 | **Seeded input is the 11-10 response** | The JS2 trace (path and byte count only) | SHA-256 pins in PLAN.md §11a, plus the byte count and raw path in the JS2 trace | A changed or substituted seeded file | The pins are a separate record written 2026-11-28. They are not a hash from 11-10, which JS2 never recorded. | **Yes.** All three pins matched (day 1 S1 and day 2 S0). |
| 10 | **Kept by filter v1** (stored as `filter.fate`) | JS3 filter v1 | **None in JS4** | — | — | **Not checked in JS4.** The JS3 audit found 2 of 4 kept postings were wrongly kept. JS4 stores the fate as derived data, not as a checked fact. |

A claim reaches memory as a fact only if its check returned `supported`. `unknown` and `contradicted` claims are left out, and any `contradicted` claim stops the run as `refused` at J0, before memory is written. Neither real run had a contradicted claim at S5.

**Historical failure and post-run correction:** On 2026-11-29, I removed `patchmypc` from a copy of the day-2 summary and regenerated its text. The old `summary.check_summary` returned `{"ok": true, "mismatches": []}` even though the trace named all three boards. The §11b regression first failed on that code. After I added board-set comparison, the same copy returned `{"ok": false, "mismatches": [{"board": "patchmypc", "field": "board", "summary": "absent", "recomputed": "present"}]}` on 2026-12-06. The original run traces were not rewritten; this is a labeled read-only recheck of saved inputs.

## Outputs of the checks that ran

| Check | Day 1 (seeded) | Day 2 (live) | Where |
|---|---|---|---|
| `raw_id_presence` | 215 supported | 183 current IDs supported; 60 prior memory statuses contradicted in the diff | `*_checks.json` (`presence`), `*_diff.json` (`fresh_not_true`) |
| `raw_set_difference` | baseline only | 3 of 3 boards supported | `*_day2-live_diff.json` (`memory_new_check`) |
| `raw_field_lookup` (title) | 215 / 215 | 183 / 183 | `*_checks.json` |
| `raw_field_lookup` (location) | 215 / 215 | 183 / 183 | `*_checks.json` |
| `raw_salary_range` | 3 supported, 14 unknown | 3 supported, 15 unknown | `*_checks.json` |
| `source_sentence_polarity` | 8 supported, 9 unknown | 8 supported, 10 unknown | `*_checks.json` |
| `raw_recount` (summary) | ok | ok | trace `summary_check` |
| `raw_recount` (planted) | **refused**: `{"board": "klaviyo", "field": "postings", "summary": 99, "recomputed": 149}` | — | `runs/js4/planted/2026-11-29T04-05-43Z_day1-seeded_{valid,planted}_check.json` |
| `raw_recount` (post-run recheck, 2026-12-06) | saved valid summary accepted; planted 99 refused again | saved valid summary accepted; copy without `patchmypc` refused with `field: board`, `summary: absent`, `recomputed: present` | `test_post_run_summary_rejects_omitted_trace_board`; read-only recheck of saved traces and summaries with the fixed checker |
| Seeded SHA-256 pins | 3 / 3 | 3 / 3 (S0) | trace `boards[].sha256` |

### The planted error ("42 in the trace, 99 in the claim")

The run's own day-1 summary said `klaviyo: 149 postings`. `tools/js4_planted_summary.py` made a labeled copy that said 99 (`"planted": true`, `"label": "PLANTED ERROR (demonstration only)…"`) and ran the same check on both. The valid summary was **accepted**. The planted one was **refused** and named both numbers, 99 claimed against 149 recounted. The paired valid case shows the checker does not refuse everything (review finding R6).

### Work-authorization probes (day 1)

Day 2 gave the same value for all 15 probes present on both days. Two day-1 probes are not in day 2's probes: Klaviyo 7855793003 (gone from the listing) and 7985568003. Three probes appear only on day 2, all `unknown`: Klaviyo 8199437003 (newly kept, no statement), and 7583994003 and 7583995003 (business-sponsor negatives).

| Posting | Probe reason | Value | Verdict | Quoted sentence |
|---|---|---|---|---|
| All 5 Patch My PC | phrase (2 of them also kept) | `not_eligible_for_sponsorship` | supported | "This position is NOT eligible for Visa sponsorship." |
| Klaviyo 8009592003 | phrase | `requires_existing_authorization` | supported | "You hold a valid work authorisation to work in Australia" |
| Klaviyo 7777369003, 8004625003 | phrase | `employer_states_supports_work_authorization` | supported | "Klaviyo supports work authorization and relocation for this position." |
| Klaviyo 8037149003, 8037134003; Duolingo 8935389002 | phrase | `unknown` | unknown | job duties in immigration teams, not a policy for the hire |
| Klaviyo 7577984003, 7577985003, 7776017003, 7985568003 | business-sponsor negative | `unknown` | unknown | "sponsor" in a sales or executive sense |
| Klaviyo 7855793003, 8041054003 (kept on day 1) | kept | `unknown` | unknown | no statement found |

"Supports work authorization" is stored as the employer's words. It is not upgraded to "will sponsor a visa".

## How well the checks themselves were tested

`tools/check_mutants_js4.py` (run 2026-11-29T04:02Z, `runs/js4/mutants/2026-11-29T04-02-00Z.json`) broke the code 13 ways. Twelve breaks made at least one test fail. **M12 survived:** the authorization check reading Lever's HTML instead of its `*Plain` fields gives the same answers on this data, so the claim that this check takes a different route rests on reading the code, not on a test.
