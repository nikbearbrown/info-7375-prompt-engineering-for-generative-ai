# 09 · Audit note

Packet: [01 brief](01-brief.md) · [02 data-boundary](02-data-boundary.md) · [03 action-surface map](03-action-surface-map.md) · [04 plan](04-plan.md) · [05 gates](05-gates.md) · [06 premortem](06-premortem.md) · [07 evidence](07-evidence.md) · [08 artifact](08-artifact.md) · **09 audit-note** · [10 transfer-reflection](10-transfer-reflection.md)

## 1. Predictions before the critique

Mine, in my own words, committed at 20:33:10 (`d7290699`) before the review ran: [../review/PREDICTIONS.md](../review/PREDICTIONS.md).
1. the agent may miss postings that need US work authorization or a clearance;
2. the 34 queued jobs might be treated as approved;
3. APPROVAL.md and README.md might disagree about the re-check and the fingerprint.

## 2. The review

One read-only Claude review (`claude -p`, Read/Grep/Glob only) of a frozen copy of `d7290699`, 20:33–20:41, $2.64. It
reported **10 findings**, saved verbatim before anyone judged them:
[../review/review-claude-2026-12-13.md](../review/review-claude-2026-12-13.md).

## 3. Findings, my judgments, and responses

All ten judged **genuine**; none false positive. The table and how I judged (1–4 chosen by me, 5–10 accepted from Claude
Code's checked suggestion) are in [../review/JUDGMENTS.md](../review/JUDGMENTS.md). The fixes are in
[../FINDINGS.md](../FINDINGS.md), F7, commit `c4ca1304`.

| Response | Findings |
|---|---|
| **revised code** | 1 (SEEDED proposals could reach the real list: now A4), 2 (a test for A7 CHANGED), 7 (the checker reads the gate log) |
| **corrected a claim** | 3 (8 → 7), 4 (five → four; 19/19 → 15/19), 5 (one fetch → three, amended in the open), 6 (A1 is a rule at apply, not code), 10 (C5 and "as predicted") |
| **acknowledged and added the record** | 8 (SOURCES.md now says who ran what; my fetch approvals stay only in my local chat), 9 (the files were written after the review) |

**Prediction against finding:**
- Prediction 1 was partly found (finding 4: the flag caught 15 of 19).
- Prediction 2 was not found: the reviewer checked the queue and found it sound.
- Prediction 3 hit the right seam (APPROVAL.md vs README.md) on a different point (finding 5).
- I did not predict the gate bug (finding 1) or the circular dead-posting test (finding 3).

## 4. Failed cases and corrections, from the whole run

- F1 → F2: the flag over-escalated, and the first fix under-escalated.
- F5: arrow keys broke my first decision.
- F6: an apply record was overwritten.
- F7: the ten review findings.

Each is kept in [../FINDINGS.md](../FINDINGS.md) with what changed. None is erased.

**After the fixes, the reviewed candidate is no longer the current one.** The review covered `d7290699`. The fixes in
`c4ca1304` and later were not reviewed again. They were checked only by the 16 tests, the claim checker and the link checker.

## 5. Gap Account

For each gap, one question: would a better prompt, a second run, a differently built reviewer, or more evidence close it?

### Contingent misses (a better review could close them)

| Gap | Why the review missed it | What would close it |
|---|---|---|
| The commit order ("APPROVAL.md before the gate code", "prediction before the trigger") was not verified | the snapshot was not a git repository | review inside the repo, or `git log` given to the reviewer |
| The raw board bodies were not read (`.gz`) | the Read tool cannot decompress | a reviewer allowed to run `python3 -m js5.recheck` and `js5.claims_check` |
| The fixes after `d7290699` were not reviewed | the review ran once | a second review of the current commit |

### Structural gaps for this review (owing to what kind of reviewer it is)

*In my own words:*

> The reviewer could read my records, but it could not know whether I carefully judged each job or whether those jobs would
> actually be right for a real person. I am the one who would face the consequences of using the agent. The reviewer does not
> make that decision for me.

**Would a second review close these?** No. A second read-only review of the same files, by the same kind of reviewer, sees the
same records. Evidence that could help: someone watching me review, or a real candidate's own judgment of the postings.
The person accountable for the decision now is me.

## 6. Sign-off

The sign-off is the last section of [../README.md](../README.md#sign-off--job-search-agent-5).
