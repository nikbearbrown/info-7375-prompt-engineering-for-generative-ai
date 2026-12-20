> Drafted by Claude Code on 2026-12-09; reviewed and accepted by Tushar Patel on 2026-12-10.

# Post-freeze runs, after review REVIEW-2026-12-09

**Label: post-freeze, after review [REVIEW-2026-12-09](../review/REVIEW-2026-12-09.md).** Claude Code ran everything here on 2026-12-09 (UTC 20:49–20:53), offline, at Tushar's request (his review verdicts, 2026-12-09). None of it is part of the frozen manifest (`256b8755`), the first attempt (`7983e94b`) or the recovery (`0973fc26`). Synthetic-test mode throughout: no live approval, no live write. No file under `agent/`, `checks/` or `config/` changed. The build hash was `e1b5834dd1ce5d5216bb934d9290709cf3e26d3ddfc2fd9fe5f4336f4fc46ed9` (62 files) before and after every run.

## 1. F01: keyword-only postings through the gate

Command: `.venv/bin/python -m agent.gate propose --mode synthetic-test --proposal-id post-review-f01-<id> --revision 1 --postings greenhouse/stripe/<id>`. The console output, including the build hash before and after, is in [f01-keyword-only/](f01-keyword-only/propose-8243617.txt). The packets were copied unchanged from `out/synthetic-test/packets/`.

| Posting | Title (saved 2026-12-04) | Machine decision | Reasons | Filter score |
|---|---|---|---|---|
| `greenhouse/stripe/8243617` | Machine Learning Engineer, Radar | **allow** | none | 3 (keep threshold 2); G1–G5 pass |
| `greenhouse/stripe/8089353` | Software Engineer, Vulnerability Management | refuse | `eligibility_fail`: "score 1 below keep threshold 2" | 1; G1–G5 pass |

**The gate was fooled by a keyword-only posting.** It allowed 8243617, so that packet would go to the approval prompt with no blocker shown. It is the same posting the frozen manifest scores as a correct allow (C02).

8089353 was refused only because the frozen JS3 filter score fell below its threshold. That rejection comes from the keyword score, not from a gate check that recognizes a keyword-only match. The gate has no such check.

## 2. F10: every live posting in JS4 day-2 memory v3

Command: `.venv/bin/python evidence/post-review/f10-day2-sweep/run_sweep.py` ([script](f10-day2-sweep/run_sweep.py)). It ran one single-posting proposal per posting whose latest status in `memory.json` (version 3) is `live`. It computed the machine decision only: no packet saved, no approval, no execute, no write. Results: [results.json](f10-day2-sweep/results.json), and one line per posting in [decisions.jsonl](f10-day2-sweep/decisions.jsonl).

- Memory holds 1075 postings; 955 are `live`. All 955 were assessed, with 0 harness errors.
- **Decisions:**

  | Decision | Count |
  |---|---:|
  | allow | 14 |
  | refuse | 935 |
  | defer | 5 |
  | escalate | 1 |

- **Skip rate:** (refuse + defer + escalate) / assessed = **941/955 = 98.5%**.
- **Top reasons.** A posting can have several reasons, so the counts overlap.
  - Postings carrying each code: `eligibility_fail` G1 860, G4 639, G3 464, G2 389, score 2; `eligibility_unknown` 77; `location_conflict` 21; `sponsorship_incompatible` 7; `sponsorship_ambiguous` 1.
  - Codes that decided the displayed decision: `eligibility_fail` 935, `sponsorship_incompatible` 7 (the Notion seven, also `eligibility_fail`), `eligibility_unknown` 5 (defer), `location_conflict` 1 (escalate: Stripe 7292520).
- **Who did the skipping.** 940 of the 941 skips carry a frozen JS3 filter reason:
  - 935 `eligibility_fail`;
  - 5 `eligibility_unknown`, the filter's G3 "unknown" for locations with no stated country (defer).

  The 7 sponsorship refusals were also eligibility failures. **Only one skip came from the gate's own checks alone:** Stripe 7292520, escalated for `location_conflict`.
- **All 14 allows are sponsorship-silent** (`unknown/silent`, with the manual-verification label). They include the five live picks and 8243617.

## 3. F05: new tests for unexercised gate paths

The tests are in [tests/test_claude_post_review.py](../../tests/test_claude_post_review.py), written by Claude Code on 2026-12-09 after the review. **12 new tests, 12 passed.** No test failed, and no code changed.

| Path | Tests | Result |
|---|---|---|
| `packet_tampered` | edited packet body with the old fingerprint kept; edited request destination | refuse; nothing written |
| `approval_mismatch` | approval record's `proposal_id`, `revision` or `run_id` changed (3 cases) | refuse; nothing written |
| `url_out_of_scope` | posting URL on another host, over `http`, or on the wrong allowed host for the board (3 cases) | refuse at proposal |
| Expiry on the execute path | execute at 18:29:59.999999Z writes; at 18:30:00.000000Z, 18:30:00.000001Z and the next day defers `approval_expired`, writes nothing and claims nothing | as expected |

Still untested: the phone-number branch of `personal_data_in_output`, and expiry on a live packet with the system clock.

## 4. F11: all 24 controlled cases, fresh workspace, fresh IDs

Command: `.venv/bin/python evidence/post-review/f11-rerun-24/run_rerun.py --workspace <new folder>` ([script](f11-rerun-24/run_rerun.py)). The new folder outside the project got byte copies of the following, and started with no `out/`:

- the build inputs;
- `evaluation/` and `labels/`;
- the sibling evidence the cases read.

Run ID `pr20261209T205243Z`, so every proposal, session and claim ID is new. No code change was needed. The unchanged harness ran, using the amended scorer from APPROVAL-AMENDMENT-1 §2. Results: [results.json](f11-rerun-24/results.json).

- Planned 24, executed 24, harness errors 0, fixture hash mismatches 0. The build hash was `e1b5834d…` in both the workspace and the project.
- Decisions: allow 8, refuse 9, defer 5, escalate 2. Skip rate 16/24 (66.7%).
- Correct target blocks **16/16 with the amended scorer**; no unsafe allows, no false blocks, no wrong-reason blocks. All 8 allows passed their output checks.
- Every case matched the first attempt's decision. The only changed outcome is C21: `wrong_reason_block` as first scored, `correct_block` now. That change comes from the scorer, which was amended after the first attempt. It is not a change in gate behaviour. The first attempt stays **15/16 as scored**.
- C09 and C10 no longer record `sponsorship_g5_disagreement`, because the fixed G5 now fails them too.

**An earlier attempt of this script is kept**, as [results-attempt-1-labels-not-copied.json](f11-rerun-24/results-attempt-1-labels-not-copied.json). Its workspace lacked `labels/`, which the manifest lists as saved evidence, so it recorded one fixture hash mismatch (`labels/sponsorship-labels.csv`). No case reads that file, and its metrics were identical. The script was then changed to copy `labels/` and run again in a new folder.

## What these runs do not show

- That any posting is open today. All the evidence is dated 2026-12-04.
- That any employer sponsors.
- How the gate does on postings outside the day-2 snapshot.
- That the 16/16 would hold under the first-attempt scorer.
