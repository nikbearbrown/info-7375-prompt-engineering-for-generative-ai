# The controlled failure: an approved posting closes after my yes

**SEEDED.** The failure was triggered on purpose, on a copy of a real live fetch with one posting removed. No real
posting closed. All times are 2026-12-13, Eastern (UTC − 5), from the commits and the gate log.

## 1. The prediction, written before the trigger

[PREDICTION.md](PREDICTION.md), in my words, committed in `bc3bc13d` at **20:02:01**, before anything below.

In short: one approved job will be missing from a new fetch. The independent re-check compares the approved ids against the
new fetch, not against the proposal or my approval. It should refuse to apply the old approval, and the refusal should be
recorded. I will not reuse the old approval. I will review the changed proposal and decide again.

## 2. What ran

| # | Time | Step | Result | Record |
|---|---|---|---|---|
| 0 | 20:12:37 | my real decision on the real proposal `f7fa1cc0…`, at my terminal | 3 approve, 7 escalate | [decision](../runs/2026-12-14T004551Z/decision-f7fa1cc0f5c7.json) |
| 1 | 20:13:39 | live fetch 2 (approved by me), after my decision | all 10 batch items present and unchanged | [recheck](../runs/2026-12-14T004551Z/recheck-2026-12-14T011339Z.json) |
| 2 | 20:14 | **trigger (SEEDED):** copy of fetch 2 with my approved posting 3 (`6fe5515f`, Backend SWE – Infrastructure) removed | seeded run record, `source: "seeded"` | [1-seed.txt](1-seed.txt), [seeded/](seeded/) |
| 3 | 20:14:14 | **apply my old approval** against the seeded fetch | **A7 FAIL: `6fe5515f GONE`**; A2–A6, A8, A9 pass; **nothing written** (`approved/` did not exist) | [2-apply-old-yes-REFUSED.txt](2-apply-old-yes-REFUSED.txt) |
| 4 | 20:14:27 | recovery proposal: the same batch minus `6fe5515f`, new fingerprint `dcf10c20…`, new 24 h expiry | 9 items | [3-recovery-proposal.txt](3-recovery-proposal.txt), [recovery/proposal.json](recovery/proposal.json) |
| 5 | 20:14:27 | apply the recovery proposal **before** any new decision | **A2 FAIL: no decision exists** | [4a-new-proposal-no-decision-REFUSED.txt](4a-new-proposal-no-decision-REFUSED.txt) |
| 6 | 20:14:27 | my **old decision file copied** next to the new proposal, to try to make the old yes ride | **A2 FAIL: bound to `f7fa1cc0`, proposal now `dcf10c20`** | [4b-old-decision-copied-REFUSED.txt](4b-old-decision-copied-REFUSED.txt) |
| 7 | 20:21:30 | **my reviewed recovery decision**, at my terminal, with my earlier decisions shown beside each unchanged posting | 2 approve, 7 escalate; I retyped every decision and reason | [recovery decision](recovery/decision-dcf10c20d9b4.json) |
| 8 | 20:21:58 | live fetch 3 (approved by me), after the recovery decision | — | `../jobs/runs/2026-12-14T012158Z.json` |
| 9 | 20:22:01 | apply the recovery approval, re-checked against fetch 3 | all of A2–A9 pass; wrote the **SEEDED** list (2 postings) | [5-recovery-apply.txt](5-recovery-apply.txt), [recovery/apply-later-SEEDED.json](recovery/apply-later-SEEDED.json) |

## 3. Prediction against observation

| I predicted | Observed |
|---|---|
| one approved job missing from a new fetch | the seeded fetch lacked `6fe5515f` (as triggered) |
| the re-check compares approved ids with the new fetch, not the proposal | `js5/recheck.py` read the seeded raw body itself and reported `6fe5515f GONE`; it imports nothing from the filter, the board reader, or JS4 (test `test_the_recheck_imports_nothing_from_the_code_it_checks`) |
| the gate refuses to apply the old approval | `apply: REFUSED, nothing written`, failed condition **A7** only |
| it is recorded in the run evidence or gate log | each attempt saved as `runs/…/apply-*.json` and a line in `state/gate-log.jsonl` |
| I will not reuse the old approval; fresh decision on the changed proposal | the old yes could not be reused (steps 5–6, A2); I decided again at 20:21:30 |
| before approving again, check the job is still present and the approval matches the exact proposal | the recovery approval is bound to `dcf10c20…`, and apply re-checked both approved postings against fetch 3 |

**What I did not predict:** the old approval failed on A7 only. Every other condition still passed, so the
fingerprint alone (A2) would **not** have caught a posting that closed. Only the re-check against a new fetch did.

## 4. Why the check is independent, and where it is not

- **Independent of:** the filter, the board reader `agent/boards.py`, JS4's code, the proposal's own claims about liveness,
  and my approval. It decodes the raw bytes and hashes each job itself.
- **Not independent of:** the employer. Every fetch comes from the same board API, so a board that wrongly kept listing a
  closed job would pass the re-check. "Present" means "in the board's list at the re-check", not "open".

## 5. What this does not show

It does not show a **real** posting closing; that was seeded. It does not show the gate on a posting that **changed** rather
than disappeared, except in the test added after review finding 2
(`test_a_posting_changed_on_the_board_after_my_yes_is_refused`, A7 CHANGED). The earlier test and the one-posting demo
change the *proposal* (A2), not the board ([../gate-evidence/3-one-posting-changed-REFUSED.txt](../gate-evidence/3-one-posting-changed-REFUSED.txt)).
And it does not show my recovery review was careful. It shows only that I retyped each decision at my terminal.
