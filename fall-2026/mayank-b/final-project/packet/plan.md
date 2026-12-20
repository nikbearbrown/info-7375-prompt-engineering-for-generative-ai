# Plan, and how it actually went

Compiled by Claude Code from `git log -- fall-2026/mayank-b/final-project` on 2026-12-20. The order of work was Mayank's: "go one by one … with tests written before each piece of code" (his words, FRICTIONAL.md, 2026-12-20). Every step's design decision is his, recorded verbatim in [notes/decisions-mayank.md](../notes/decisions-mayank.md) before the code that carries it out.

## The rule each step followed

1. Ask Mayank open questions (no menus of options). Record his answer word for word with a UTC time.
2. Write tests from his words and commit them. Save a run showing they fail.
3. Write the code and save a run showing the tests pass.
4. Break the code on purpose (`scripts/mutations.py`) and check that the tests catch each break.
5. Label anything that went beyond his words as EXTENSION or MECHANISM, and ask him to confirm it or change it.

## Steps, in order

| Step | His decision | Tests first | Code | Evidence |
|---|---|---|---|---|
| 0. Choose the project | D1 | — | e593c2b9 (folder started 2026-12-19) | — |
| 1. Port the October checker unchanged | — | — | fd969a1e | — |
| 2. Booking date picks the policy version | D2, D3, D4 | 76726a46 | 5f0d6af4 | `evidence/*-booking-date-tests-before.txt`, `*-after.txt` |
| 3. Gate contract, loop, store, tool map | D5 | 7f0155df | c011b7ae | `evidence/*-gate-and-loop-tests-before.txt`, `*-all-tests-after-gate.txt`, `*-mutation-run.txt` |
| 4. CLI, live extraction, first LIVE dev run, offline container run | D6, D7 | — | 8e2cd42d, cc43d9b8, d13df334 | `evidence/*-dev-run-LIVE.txt`, `*-container-run-network-none.txt` |
| 5. Loop rules and the coverage check | D8 | 6b97804c | 78212740 | `evidence/*-d8-tests-before.txt`, `*-after.txt`, `*-dev-run-LIVE-contract2.txt` |
| 6. Held-out and failure cases, locked before any run | D9, D10 | — | 84a2296a, c6f6b7e8 | `eval/HELDOUT-LOCK.txt` |
| 7. Predictions, then the held-out run, once | PREDICTIONS (before) | — | 4ae57254, aa2977bb, 113b737f | `evidence/2026-12-20T07-42-05Z-heldout-LIVE.json` |
| 8. Controlled failure (§6), then recovery by a person | §6, D11 | — | bd03e3e9, 2cd3b73a | `evidence/2026-12-20T07-42-29Z-controlled-failure*` |
| 9. Audit predictions, then an independent review | D12 | — | 82181da3, 7d8ce83b | `review/claude-review.md` |
| 10. Verdicts on the review, then fixes | D14 | d9dbe71c | ad50d1b4 | `evidence/*-review-fix*`, `*-review-fixes-*` |
| 11. Driver's seat, decision, brief, retention, cap | D15, D16 | test for $15 changed first | 8b46a414 | `evidence/*-dollar-cap-15-*` |
| 12. Stranger run (Vipul Patil), then README changes from it | D6, STRANGER-RUN.md | — | 406f6e29, 8a4aa93b | [STRANGER-RUN.md](../STRANGER-RUN.md) |
| 13. Final offline container run | — | — | d308eecc | `evidence/*-container-run-network-none-final.txt` |

## Where the plan changed

- **n8n and Slack dropped** for a local queue and a command-line gate (D7): "so the release rules, the approval hash and the log all live in code I can test."
- **"Nothing is sent" corrected** to "no new answers are processed or auto-sent until a person restarts the run" (D8.3). Otherwise the queue stop could never clear.
- **H4's expectation corrected** to HOLD before any run, instead of changing the rule (D10).
- **A review round and fixes were added** after the held-out run (D14). The held-out set was not re-run.
- **The dollar cap** went from "set after measuring" (D8.1) to $10 (D14), then $15 (D15).

## Still to do (as of this file)

Mayank's sign-off is done: [SIGNOFF.md](../SIGNOFF.md), signed 2026-12-20 with conditions.

- The demo video (5 minutes or less, narrated by Mayank). Its file name and SHA-256 are recorded; the file itself is not committed.
