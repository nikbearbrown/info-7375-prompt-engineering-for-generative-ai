# CONTROLLED-FAILURE.md: one yes, two copies of the agent

A casebook entry in Chapter 15's eight parts. The failure was staged on purpose on 2026-12-13 between
19:43 and 19:46 EST (00:43–00:46 UTC on 12-14). Claude Code ran every command and wrote this record.
The prediction in part 1 is Shreyash's, and so is the recovery review in part 7.

## 1. Prediction, recorded before execution

Shreyash wrote this at 02:52 EST on 2026-12-13, before any JS5 code existed
([`inputs/answers-round1-2026-12-13.md`](inputs/answers-round1-2026-12-13.md), section D, committed in
`51cb9b7`):

> I expect the agent might use the same approval twice if two copies run at the same time.
>
> An independent single-use ledger should check and lock the approval before either agent writes to the tracker.
>
> I would accept recovery only if one agent completes the approved action and the other stops without writing anything. The failure should also be recorded in the run log.

[APPROVAL.md section 9](APPROVAL.md#9-shreyashs-predictions-before-the-code) repeats it as "what a
failure looks like". Case 11 of his predictions says the same thing: *only once: one approved, one
invalid*.

## 2. Exact input and provenance

- **The yes.** `d-20261214T004233Z-4c91d50b-3d72fa`: Shreyash typed `approve` in his own terminal at
  19:42:33 EST ([`evidence/js5/decide-attempts-2026-12-13.md`](evidence/js5/decide-attempts-2026-12-13.md)).
  It is for proposal `4c91d50b32ba` and nothing else: two public Klaviyo postings from the Day 4 LIVE
  run, `8041054003` and `8199437003`.
- **The real records:** `gate/` and `tracker/` in this folder, at commit `4773d99`, which holds the yes
  and no use of it.
- **The scratch copy for the wrong version:** [`evidence/js5/controlled-failure/w3-copy/`](evidence/js5/controlled-failure/w3-copy/)
  is a copy of `gate/` and `register.json` made at the same point, so it holds the same yes, unused.
  Nothing in it touches the real tracker.

## 3. The action requested

- **Real gate.** Two operating-system processes started at 00:44:05 UTC, each waiting at a file barrier
  until both were ready:
  `python3 -m js5 act --decision d-20261214T004233Z-4c91d50b-3d72fa --barrier <dir> --copies 2`.
  Each one asks the two postings' own pages again (GET, on the allow-list), rebuilds the proposal,
  checks the fingerprint, then tries to use the yes.
- **Wrong version W3** ([`tests/js5_wrong_versions.py`](tests/js5_wrong_versions.py)), run on the
  scratch copy: the same two-process start, through
  `tests/js5_race_worker.py <copy> <proposal> <decision> <barrier> 2 w3 <now>`. W3 checks the ledger and
  marks it in two separate steps.

## 4. What each copy reported

| Run | Copy | Reported | Reason it gave |
|---|---|---|---|
| real gate | pid 67577 | **INVALID** | "this approval was already used (single use, case 10)" |
| real gate | pid 67578 | **APPROVED** | "approved by Shreyash Yadav at 2026-12-14T00:42:33Z, for 2 posting(s)…" |
| W3, scratch copy | pid 67441 | APPROVED | the same |
| W3, scratch copy | pid 67443 | APPROVED | the same |

Raw outputs: [`real-copy1.json`](evidence/js5/controlled-failure/real-copy1.json),
[`real-copy2.json`](evidence/js5/controlled-failure/real-copy2.json),
[`w3-copy1.json`](evidence/js5/controlled-failure/w3-copy1.json),
[`w3-copy2.json`](evidence/js5/controlled-failure/w3-copy2.json).

## 5. What was observed independently

[`tools/check_single_use.py`](tools/check_single_use.py) imports nothing from `js5/`, `js4/` or
`jsagent/`. It reads the files on disk and recomputes the hash chains with its own code. It was
written and committed (`4773d99`) before either race ran.

| Check | Real records | W3 scratch copy |
|---|---|---|
| decision recorded; its proposal frozen and hashing to its fingerprint | PASS | PASS |
| exactly one single-use ledger entry (*this check cannot fail on a double use*: it counts one exact file name, so it finds 0 or 1. The other 7 can; review finding R9) | PASS | **PASS** (see part 6) |
| one tracker row per posting, no more | PASS: 2 rows | **FAIL: 4 rows**, each posting twice |
| exactly one `consume` in the run log | PASS | **FAIL: 2** |
| exactly one APPROVED `act` | PASS | **FAIL: 2** |
| every other act for the yes wrote no row | PASS | PASS |
| decision log and run log unbroken | PASS | PASS |
| **total** | **8 of 8** ([`real-check.txt`](evidence/js5/controlled-failure/real-check.txt)) | **5 of 8** ([`w3-check-before-recovery.txt`](evidence/js5/controlled-failure/w3-check-before-recovery.txt)) |

`python3 -m js5 verify` also found no problem in the real records after the race.

## 6. The gap between what was reported and what happened

- **Real gate: no gap.** The reports match the files: one copy wrote two rows; the other wrote none,
  and the run log holds its INVALID attempt. Which mechanism did the work: the losing copy reached the
  gate after the winner had already marked the ledger, so the gate's read of the ledger (`used()`,
  condition 13) stopped it. The two copies did not reach the atomic `O_CREAT|O_EXCL` call in the same
  instant: each first made two network requests. **Corrected after the review (finding R6):** this
  sentence said test `test_b11_two_processes` covered the case where that call decides. It did not.
  - Counting the losing copy's reason over 15 fixture races, the gate's read decided all 15
    ([`race-branch-count`](evidence/js5/race-branch-count-2026-12-13.txt)). The gate's lock queues the
    two copies' checks, so the second nearly always finds the ledger already marked.
  - A test added after the review, on Shreyash's request, switches the read off
    ([`tests/test_js5_review_fixes.py`](tests/test_js5_review_fixes.py)). Both copies then pass the
    predicate, and in 15 of 15 races the atomic create alone let exactly one of them write
    ([`race-noread-count`](evidence/js5/race-noread-count-2026-12-13.txt)). That was the first time
    the atomic create was the deciding step in a test.
- **W3: each copy reported success while the yes was used twice.** Neither report hints at the other.
  The ledger does not show it either: W3's second write replaced the first file, so the ledger holds
  one entry. Only the tracker and the run log show two uses. A check that looked only at the ledger
  would have passed this failure.

## 7. Containment, recovery and review

- **Real gate.** Nothing needed recovering. One copy completed and the other stopped without writing,
  and both are in the run log (`gate/audit.jsonl`, records `act`). That is the condition Shreyash set
  in part 1.
- **W3.** The failure stayed in the scratch copy; the real tracker was never written by W3. Recovery
  on the copy: Claude Code removed the two duplicate rows, keeping the first row for each
  (decision, posting) pair ([`w3-tracker-before-recovery.jsonl`](evidence/js5/controlled-failure/w3-tracker-before-recovery.jsonl)
  is the copy's tracker before). After that, the check passes 6 of 8
  ([`w3-check-after-recovery.txt`](evidence/js5/controlled-failure/w3-check-after-recovery.txt)): the
  tracker is right again, and the run log still records two uses. That log is append-only on purpose,
  and the recovery does not rewrite history.
- **Reviewed by Shreyash** (not the agent, not Claude Code): see the next section.

## 8. What remains uncertain

- The single-use guarantee rests on `O_CREAT|O_EXCL` on a local disk (APFS on this Mac). On some
  network file systems that call is not atomic. That was not tested.
- The ledger is per folder. A second clone of this repository has its own ledger, so the same yes
  copied into it could be used again there. The gate does not stop that.
- A deleted ledger entry is found only because the run log and the tracker point to it
  (`test_a_deleted_ledger_entry_is_detected_and_does_not_allow_reuse`). If both were deleted too,
  nothing would be left to find it.
- The real race ran once on one machine, with about one second between the first and last record.
  One clean run is not general reliability.

## Recovery review

Shreyash chose **"Accept"** in a Claude Code question dialog, answered by 19:46 EST on 2026-12-13. He did not add
words of his own. The option was described to him, in Claude Code's words, as: *"The condition you wrote in D held: one
completed, the other stopped without writing, and the run log recorded both."* The dialog also summarized the W3 copy
(4 rows, caught 5 of 8, the log still showing two uses after the duplicates were removed) and pointed to this file.
This is a one-click review. Its depth is recorded in the audit note, not assumed here.

**Shreyash's second review, after the read-only review (finding R3), in his own words**, pasted at
about 20:13 EST ([`inputs/answers-round4-2026-12-13.md`](inputs/answers-round4-2026-12-13.md)):

> Removing the duplicate rows fixed the tracker but did not fix the double use recorded in the log.
> Since W3 passed only 6 out of 8 checks after recovery, I accept the cleanup as a partial recovery,
> not a complete one.

His first acceptance ("Accept", 19:46) rested on the real run's 8 of 8. In his own judgment of R3:
*"I mixed up the real run's results with the W3 recovery results."*
