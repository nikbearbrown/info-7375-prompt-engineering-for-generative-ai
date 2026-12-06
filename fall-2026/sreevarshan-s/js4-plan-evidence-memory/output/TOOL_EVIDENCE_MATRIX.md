# Tool evidence matrix — Job-Search Agent 4

One row per claim the agent makes. "Fails differently" says why the check would not repeat the same mistake as the thing that made the claim. Counts in "Result" were re-run on 2026-11-30 from the committed output files.

| # | Claim | Check | Fails differently from the generator | Check ran | Result |
|---|---|---|---|---|---|
| 1 | "This posting is still live" | HTTP 200 from the ATS API with the same id in the response body (js4/liveness.py) | The generator (js4/workers.py write_summary) reads saved JSON; this check hits the live API. A second, separate check (output/confirmation/confirm_gone.py) fetched each board's full job list. | Yes (run_1, 2026-11-30T16:59:42Z) | 35 of 35 live postings got HTTP 200 with a matching id; 35 of 35 were in their board's current list |
| 2 | "This posting is gone" | HTTP 404 from the ATS API, then confirmed absent from the board's current full job list | Same as row 1. The board list is a different endpoint from the single-job one that returned 404. | Yes (run_1; confirmed by confirm_gone.py) | 12 of 12 gone postings returned 404; 12 of 12 were absent from their board's list |
| 3 | "live_count is N" | Count live entries in liveness_results.json and compare to summary.json (js4/verify.py, claim a) | summary.json was written by the workers; this check reads liveness_results.json directly and imports no js4 code (tested) | Yes | Clean summary: pass (35 = 35). Planted error (live_count 45): fail, caught |
| 4 | "gone_count is N" | Count gone entries in liveness_results.json and compare to summary.json (claim c) | Same as row 3 | Yes | pass (12 = 12) |
| 5 | "top_5 titles are all live" | Each top_5_by_score entry must be in liveness_results.json with status live and the same board, id and title (claim b) | Same as row 3. Matching on board and id, not title alone, so two postings with the same title cannot stand in for each other. | Yes | pass (5 of 5) |
| 6 | "Posting was in the JS3 shortlist" | The id is in eng_job_3/output/filter_results.json with passed = true, and in eng_job_3/output/shortlist_packet.json | The JS3 files are read directly; nothing from js4 is used to decide it | Yes | 35 of 35 live postings found in both files |
| 7 | "This posting is new" | diff_memory puts a posting in new_postings only if its (board, id) is absent from the previous memory version (js4/memory.py) | The diff compares two saved memory versions, keyed by board and id, not by title. It does not reuse the worker or summary code. Same-title reposts with a new id would count as new, so a title match is not used as evidence. | Yes, on run_2 (seeded) | 0 new postings, as expected for identical data. Only tested on real data for the no-change case; tests/test_memory.py::test_diff_new_postings covers a new posting with fake data |

## Claims the agent does not make

The assignment lists these claims. The agent makes none of them, so none of its output should be read as supporting them. Each row says what data exists and what a check would need.

| # | Claim | Does the agent make it? | Data available | What a check would need |
|---|---|---|---|---|
| 8 | Location | No | Greenhouse has location.name (e.g. "Tokyo, Japan"); Lever has categories.location. Neither is read by js4. | Read the field from the live API response, not from the 2026-11-06 raw file, and compare to the summary |
| 9 | Remote or hybrid status | No | Lever has workplaceType (e.g. "hybrid"). Greenhouse has no structured remote field in these files. | For Lever, the live workplaceType. For Greenhouse, only the description, which these files do not include |
| 10 | Work authorization or sponsorship | No | Greenhouse postings have no description text. The Spotify (Lever) file mentions "sponsor" once and "visa" once across all 85 postings. | A quote from the employer's own posting text, with no inference. JS3 found no passed posting that states sponsorship |
| 11 | Pay | No | No structured pay field in either source (Lever salaryRange is absent). Some Lever descriptions contain "$" amounts. | A quoted range from the posting text, checked against the live posting. A model reading the text is not a check on itself |

## Limits

- Row 1's first check is the generator of the "live" claim itself: js4/liveness.py both made the request and wrote the result. The independent evidence for row 1 is the board-list check, which ran once, about a minute after the liveness run.
- Rows 1 and 2 are true as of 2026-11-30 around 17:00 UTC. A posting can close at any time afterwards.
- Run 2 (output/run_2_diff.md) is seeded from run_1's data, so it adds no new evidence for rows 1 and 2.
- The trace check (Step 5 claim d) is not a row here because it checks the agent's own log, not a claim about a posting.
