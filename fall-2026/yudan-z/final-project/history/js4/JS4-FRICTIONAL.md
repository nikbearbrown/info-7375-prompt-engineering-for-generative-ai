# FRICTIONAL — Job-Search Agent 4

Yudan Zhou (@yudanzhou) · INFO 7375 · 2026-12-05

*Drafted with Claude from this session's record (2026-12-05).*

Where the work did not go as planned: who found it, what was decided, where it shows.

| # | What happened | Who found it | What was decided or changed | Where it shows |
|---|---|---|---|---|
| 1 | The Claude CLI said "OAuth session expired". Pasting the login code into PowerShell did nothing, and the first `claude` start was in `C:\Windows\System32` | me | I exited the System32 trust prompt, started `claude` from the JS4 folder, and ran `/login` there. Login worked. I pasted a login code into the chat once; Claude told me never to share such codes and did not use it | — |
| 2 | The review found 26 problems in PLAN v1. The worst: a failed or empty board would turn all its postings into "gone", and the next day into "new" | the separate Claude session | Finding 1 became the counterexample; v2 changes S4, S8 and the stop paths. Of 26 findings, 23 accepted, 3 modified (4, 6, 25), none rejected; #21 later turned out not to be met (row 3) | PLAN §7, `review/RESPONSE.md` |
| 3 | PLAN v2 promised to honour `Retry-After`. JS2's `http_get` returns no headers, so it cannot. Claude's first code read a header that never exists | Claude, while building S2 | Removed the dead code. **The promise is not met**; a 429 gets the same single retry as a 5xx | PLAN R1 |
| 4 | The first day-1 replay withdrew 14 location claims. All 14 were correct: the check was wrong ("Toronto, ON, CA" as California; "Remote - Washington D.C." not recognised) | Claude, reading the 14 | Fixed the check and its tests; moved the attempt to `runs/discarded/`; ran day 1 again. The checks are now tuned on day-1 data | PLAN R2, R4; EVIDENCE §3 |
| 5 | 198 "rules out sponsorship" claims cite a phrase list, so the quote check never ran on them | Claude, same run | Added a phrase-exists check | PLAN R3 |
| 6 | The two workers never collided in a real run | the traces | The lost update was triggered deliberately on copies; WORKERS and PREMORTEM say so | PREMORTEM §4, WORKERS §2 |
| 7 | My premortem said nothing reads injected text "for anything but display". Filter v4 does, and believed "this posting sponsors visas" | the injection trigger | No fix; recorded as a limit of every source-grounded check | PREMORTEM §4, PLAN R5 |
| 8 | All 6 lookups landed on Databricks; Lever's lookup was never exercised | the day-2 trace | Not changed; next time, draw per board | PLAN R6 |
| 9 | Only one sponsorship quote existed each day, so the quote check ran on real data only once per day | the check counts | Stated in EVIDENCE §1; the check is mostly exercised by its tests | EVIDENCE §1 |
| 10 | The run files are large (`worker-*.json` 3.5–6 MB each; memory versions about 4 MB) | packaging | Raw responses are not committed (hashes are); see README "What is not in the upload" | README |

## What I accepted, modified and rejected from Claude

- **Accepted:** the review handling as Claude proposed it; finding 1 as the counterexample; the store design; the checks.
- **Modified:** findings 4, 6 and 25 of the review (see `review/RESPONSE.md`).
- **Rejected:** none. In this assignment I accepted every proposal Claude made, including its handling of the review findings.
