# 09 Audit note (with the Gap Account)

Packet document 9 of 10.

## 1. Predictions, recorded before the review

My three predictions are in [../review/PREDICTIONS.md](../review/PREDICTIONS.md), committed before the review ran
(review started 2026-12-13 22:29:27 UTC, `review/started-at.txt`).

## 2. The review

- Reviewer: headless `claude -p`, model **claude-opus-5-5** (from `modelUsage` in the raw JSON), Claude Code 2.1.345,
  2026-12-13 22:29:27 → 22:31:46 UTC, 30 turns, USD 0.92.
- **Read-only:** `--allowedTools "Read,Grep,Glob"`, `--disallowedTools "Bash,Edit,Write,NotebookEdit,WebFetch,WebSearch"`.
  `git status` after the review showed no modified tracked files; the only new files were the review's own outputs
  (written by my shell command, not the reviewer) and an empty `.Rhistory` dated 2026-12-11, before the review. It edited nothing.
- Prompt: [../review/prompt.md](../review/prompt.md). Raw response: [../review/claude-review-1.json](../review/claude-review-1.json)
  (`result` field). Review candidate: the commit before the review (`6c459e6`).
- Shared blind spot: **the same model family built this packet with me and reviewed it.** Its agreement is not a
  second, independent opinion (Gap Account G4).

## 3. Each finding, located and judged (judgments are mine)

| # | Finding (short) | Located? | Genuine / false positive | My reasoning | Action |
|---|---|---|---|---|---|
| 1 | The gate accepts any re-check file; my refused yes was approved 3 minutes later with an older re-check | yes: `js5/gate.py` re-check block; `state/gate-log.jsonl` lines 1 to 3 | **genuine** | v1.0 let the caller (here Claude, running the commands) pick which re-check to hand over. APPROVAL §3 said "at the moment of the write". | **Revised:** gate v1.1 (live, after the decision, ≤ 10 min), 4 tests ([FINDINGS F9](../FINDINGS.md)) |
| 2 | REGISTER §5 says the agent escalates; it never did | yes: REGISTER §5, `evalset/RESULTS.md` S1, `summary.json` | **genuine** | I confirmed the register after the eval and did not reconcile it. | **Revised** REGISTER §5 wording |
| 3 | Most of the agent's keeps are wrong by my judgment (4 of 11 eval keeps match; I kept 1 of 10 live) | yes | **genuine** | The queue ranks by the same keyword score that makes the mistake. | **Acknowledged**: the main reason for NARROW ([10](10-transfer-reflection.md)) |
| 4 | Deferred postings never come back | yes: `js5/cli.py` propose, `gate.py` write | **genuine** | APPROVAL §6 promised "wait for the next review"; the code has no memory of it. | **Acknowledged**, wording corrected in [07 §4](07-evidence.md); not fixed in JS5 |
| 5 | My one keep was approved at skim speed; nobody read its sponsorship wording closely | yes: decision record, F8 | **genuine** | Same as my P3. | **Acknowledged**: in the sign-off "Not checked"; Arya reads it before applying |
| 6 | The "independent" check compares saved folders and does not re-fetch | yes: `tools/rehash.py` docstring vs APPROVAL §8 | **genuine** (wording) | It is separate code (no shared imports), but it read the same staged files as the gate. | **Narrowed** CLAIMS C3 |

I accepted all six. Accepting every finding is a risk the chapter names; I checked each one's location myself before
judging it, and none was a misreading. The review also said C1, C3 (within finding 1), C4, C5, C7 and C8 are well
supported; I did not take that as proof (§5).

## 4. Scoring the reviewer against my predictions

| My prediction | Result | Note |
|---|---|---|
| P1 eval labels unreliable | **missed** (touched once: "F4 questions S4 itself") | it reported the agent's keep accuracy using my labels as truth, without questioning them |
| P2 recovery not fully real | **partly matched** | it found the sharper version: the gate let a refused yes through with a different re-check (#1) |
| P3 human gate was a rubber stamp | **matched** (#5) | |

What it found that I did not predict: #1 (the most serious), #2, #4, #6. What it overlooked that is visible in the
packet: my labeling problems (F4, F5).

## 5. Gap Account

| Gap | Contingent or structural (for this review) | Would a better prompt / second run / more evidence close it? | Who can, and who is accountable now |
|---|---|---|---|
| G1 Whether my labels or the agent are wrong on S4, S6, S1 (F4) | **contingent** | yes: a prompt asking it to audit the labels, or a second labeler | a second person (classmate or TA) relabeling blind; me |
| G2 Whether the code behaves as read: the reviewer could not run anything | **contingent** | yes: a review allowed to run the tests | me (I ran them: [07 §1](07-evidence.md)) |
| G3 What I actually read in my 3 min 14 s review | **structural** | no: only I was there; the record has timestamps, not attention | me |
| G4 Errors Claude made while building that Claude would also not see (same model family, same context style) | **structural** | a second Claude pass would share them | a human reviewer outside this session; me until then |
| G5 Whether "needs sponsorship" plus these postings is a real dead end for a student on F-1/STEM OPT | **structural** | no: domain and legal knowledge the packet never states | OGS; me |
| G6 What it costs Arya if the agent hides a good job (the 64 deferred and 2,522 skips) | **structural** (stakes) | no: the reviewer bears none of the cost | me, as the owner who chose the filter |

## 6. Sign-off

The sign-off is the last thing this note says: [../SIGNOFF.md](../SIGNOFF.md).
