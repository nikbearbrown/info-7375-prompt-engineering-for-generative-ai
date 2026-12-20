# Fact check — A Job-Search Agent With a Human Gate (final-project demo)

Status: Claude Code checked every claim on 2026-12-20, between 17:00 and 17:25 Eastern, against the files named below. Paths are relative to
`../final-project/`, except `evidence/`, which means this folder's `evidence/`. Those are real command outputs, captured at
16:57 and 17:07 from final-project at commit `f65a66f9`; the 15:15 refusal is copied from the final-project record.
Varnika approved the script on 2026-12-20. She has **not yet** watched the cut: see `README.md`.

| # | Beat | Claim (narration or screen) | Verdict | Source |
|---|---|---|---|---|
| 1 | B01 | My final project for INFO 7375 | EXEMPT | Varnika's own course |
| 2 | B01 | It reads three public job boards | PASS | `config/boards.json`: Anthropic (Greenhouse), Palantir (Lever), Linear (Ashby). A fourth entry, `js2-deliberately-missing-board`, does not exist on purpose (claim 13) |
| 3 | B01 | Skips postings that don't fit one made-up candidate | PASS | `persona/` (fictional candidate); `eval/RESULTS.md` |
| 4 | B01 | Puts a short list in front of me | PASS | `evidence/04-review-sheet.txt` |
| 5 | B01 | It never applies, emails or sends anything | PASS | `agent/policy.py` lines 67–90: GET over HTTPS to three allow-listed hosts only (`evidence/03b-policy-rules.txt`). The gate writes only local files (`final/gate.py`) |
| 6 | B01 | Most of it was built by Claude Code, on my instructions | PASS | `SOURCES.md` (who did what) |
| 7 | B01, BOUT | A computer voice reading a script I approved | PASS | Varnika chose "computer voice" and approved the script on 2026-12-20 (`README.md` here) |
| 8 | B02 | The loop lives in `agent/loop.py` | PASS | `evidence/01-loop-where.txt` (`run` at line 383) |
| 9 | B02 | For each board: observe by a request, decide by fixed rules, act by saving the answer, record, stop | PASS | `agent/loop.py` docstring ("walk the boards once, within budget, and end with exactly one exit"); `GATE.md` sections 0–4 |
| 10 | B02 | Budget: five boards, eight requests, 120 seconds | PASS | `evidence/01b-limits.txt` (`LIMITS`, line 29) |
| 11 | B02 | Four planned exits | PASS | `evidence/01-loop-where.txt` (`EXIT_CODES`, line 37: finished, error, incomplete, budget_exhausted) |
| 12 | B02 | No model decides when it is done | PASS | `decide_exit` (line 109) is code; `grep -rl "anthropic\|claude" agent/` finds nothing |
| 13 | B03 | Today at 15:04: 725 Anthropic, 315 Palantir, 32 Linear; the missing board makes the run incomplete | PASS | `jobs/runs/2026-12-20T200432Z.json` (exit `incomplete`; the missing board `failed`); claim C2 in `evidence/09-claims.txt` |
| 14 | B03 | A separate checker recounts from the raw answers; all eight checks pass | PASS | `evidence/02-check-run.txt` (8 PASS, SUPPORTED) |
| 15 | B04 | One network action: GET, over HTTPS, to three job-board addresses; anything else refused, in code | PASS | `evidence/03-policy.txt`, `evidence/03b-policy-rules.txt` (lines 69, 75; `ALLOWED_PATHS`). The policy also refuses other ports, credentials in the URL, other paths and other query parameters |
| 16 | B04 | It can only write inside the jobs folder | PASS | `agent/policy.py` line 109 ("writes go inside jobs/ only"). New files, appends to files the same run created, and `jobs/state/` updates that keep every seen id. Narration changed after approval for this reason |
| 17 | B04 | This policy covers the loop; the gate writes its own files outside it | PASS | `README.md` policy row ("the loop's tools only"); review finding 8 in `review/JUDGMENTS.md` |
| 18 | B05 | It remembers every posting it has seen; 78 were new today | PASS | `jobs/state/`; run record: new 65 (Anthropic) + 11 (Palantir) + 2 (Linear) = 78 |
| 19 | B06 | 1,072 postings; 94.7% skipped; 10 in the review sheet; 35 in a queue; 7 of 10 flagged | PASS | `evidence/04-review-sheet.txt`; claim C4. The flag tags in the drawing sit on items 2, 5, 6, 7, 8, 9 and 10, as in the real sheet |
| 20 | B06 | Flagged items (for example security clearance) cannot be approved; only the candidate can answer | PASS | `evidence/04-review-sheet.txt` ("needs the candidate (work authorization unknown) … Approve is refused for this item") |
| 21 | B06 | A fingerprint; expires in 24 hours | PASS | `evidence/04-review-sheet.txt`, `evidence/05-gate-status.txt` (b34b48a4…, expires 2026-12-21T20:04:44Z) |
| 22 | B07 | Only I can decide, at my own terminal, by typing my name | PASS, limited | Gate checks A1a/A1b in `final/gate.py`. Claim 24 says how far this holds |
| 23 | B07 | Claude Code's decide and apply from its own shell were both refused; nothing was written | PASS | `evidence/06-shell-refused-15-15.txt` (15:15:17 Eastern). The card cuts the decide line after its first sentence, marked "…"; the cut sentence, "Claude Code's shell cannot decide.", overstated the check and was corrected after review finding 2 |
| 24 | B07 | A review showed the check is a speed bump, not a lock; a program on my login could get past it | PASS | Review finding 2 (`review/review-claude-2026-12-20.md`, `review/JUDGMENTS.md`); `CONTRACT.md` note |
| 25 | B07 | I have not made a decision yet | PASS (as of 17:25) | No decision file for the proposal; claim C12 (no real apply-later list) |
| 26 | B08 | The failure was predicted in writing before it was triggered | PASS | `controlled-failure/PREDICTION.md` committed in `0a8bdcdd` at 14:56:44; the run was committed in `0fed5713` at 15:04:26. Review finding 7 corrected a stronger claim (that every step matched); the film does not make it |
| 27 | B08 | A program wrote a fake decision with my name; JS5's gate wrote a list nobody approved; the trail audit caught it (no decide logged); the new gate refused the same file | PASS | `evidence/07-controlled-failure.txt` (steps 1, 2 = T3 and T6, 3a, 3b), SEEDED sandboxes |
| 28 | B09 | Still skips all 25 must-skip postings from JS5 | PASS | Claim C7 |
| 29 | B09 | Nine of the eleven held-out postings were seen before | PASS | Claim C16; review finding 1; `eval/PLAN.md` Amendment 3 |
| 30 | B09 | One key test cannot fail | PASS | H2 with one FIT item (review finding 5; `final/evaluate.py` prints "cannot fail") |
| 31 | B09 | The labels came from a Claude judge, not a person | PASS | Claims C5, C11 (17 judge calls) |
| 32 | B09 | On a second set, the flag wrongly blocked one good job | PASS | Claim C6; `eval/RESULTS.md` supplementary row 3 (DevOps Engineer, judged FIT, flagged by v4). "Good" means FIT by the Claude judge's label |
| 33 | B10 | A read-only Claude review found ten problems; I judged all ten genuine | PASS | `review/HOW.md` (tools Read, Grep, Glob); `review/JUDGMENTS.md` (Varnika: all 10 genuine; one part of finding 5 not supported) |
| 34 | B10 | Four were fixed in code, each with a test written first | PASS | Commits `2cd2610d` (tests, failing first) then `ba59064d` (fixes for findings 3, 4, 5, 6) |
| 35 | B10 | 166 tests pass on Python 3.9 and 3.12 | PASS | `evidence/08b-tests-both-pythons.txt` (3.9.6: 1.523 s; 3.12.14: 1.460 s; 17:07) |
| 36 | B10 | All sixteen claims recompute from the records | PASS | `evidence/09-claims.txt` |
| 37 | B11 | Narrow: first filter and proposal maker, not deciding where to apply; a person reviews every flagged posting and decides | EXEMPT | Varnika's decision, her words in `packet/10-transfer-reflection.md` section 4 |
| 38 | B11 | I withheld my sign-off because I have not reviewed the updated code myself | EXEMPT | Varnika's reason, her words in `packet/09-audit-note.md` section 6 ("I have not independently reviewed the updated code and documents") |

No Claude reply is shown in the film. No number on screen is invented. The terminal cards show real output, cut short
only where a line ends in "…" or wrapped where a card title says "wrapped".
