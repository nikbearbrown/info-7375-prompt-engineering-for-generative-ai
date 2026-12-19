# FRICTIONAL (JS5)

JS4's entries are in [`JS4-FRICTIONAL.md`](JS4-FRICTIONAL.md).

## Shreyash's entries, in his own words

**Entry 1, 2026-12-13, 02:52 EST**, before any JS5 code. Pasted as section G of
[`inputs/answers-round1-2026-12-13.md`](inputs/answers-round1-2026-12-13.md), unchanged:

> I expect JS5 to give me more control over what the agent can do after finding jobs. Day 3 showed me
> that matching keywords does not always mean a job is suitable. I am unsure whether the approval gate
> will handle every failure, especially when two agents run at the same time or a posting changes
> after approval.

**Entry 2, 2026-12-13, 19:56 EST**, after the controlled failure and before the review. Pasted
([`inputs/answers-round2-2026-12-13.md`](inputs/answers-round2-2026-12-13.md)), unchanged:

> I expected the approval gate to stop the agent from using my approval twice. What surprised me was
> that deleting duplicate rows did not fix the wrong version because the log still showed two uses. I
> accepted the recovery because all eight independent checks passed. I am still unsure whether every
> possible failure is covered.

*Claude Code's note, not his words:* the eight-of-eight result is the real run's check
([`real-check.txt`](evidence/js5/controlled-failure/real-check.txt)). The W3 copy passed 6 of 8 after
its recovery ([`w3-check-after-recovery.txt`](evidence/js5/controlled-failure/w3-check-after-recovery.txt)).

**Entry 3, 2026-12-13, about 21:41 EST**, after the review, his judgments and the three checks he ran
himself. Pasted under his heading "Final Frictional entry and sign-off"
([`inputs/answers-round6-2026-12-13.md`](inputs/answers-round6-2026-12-13.md)), unchanged:

> I expected the reviewer to confirm my predictions, but it found problems I had missed. I learned that passing tests is not enough if the claims are stronger than the evidence. I accept the documented limitations and approve the assignment submission, but not full operation of the agent.

*Links added by Claude Code, not his words:*

- the review and his predictions: [audit note sections 1–4](packet/audit-note.md);
- the claims that were stronger than the evidence: findings R1, R5, R6 and R9, revised in `353e8aa`;
- the test he asked for: [`tests/test_js5_review_fixes.py`](tests/test_js5_review_fixes.py);
- the checks he ran: [`commands-run-by-shreyash`](evidence/js5/commands-run-by-shreyash-2026-12-13.md);
- his earlier mix-up of the 8/8 and 6/8 results: R3 in the audit note, and `703203a`.

**Entry 4, 2026-12-13, about 22:02 EST** ([`inputs/answers-round7-2026-12-13.md`](inputs/answers-round7-2026-12-13.md), "3. Frictional"), unchanged:

> My first two approval attempts failed, so I checked the instructions and entered the correct proposal fingerprint before completing the approval.

*Claude Code's link, not his words:* the attempts are in [`evidence/js5/decide-attempts-2026-12-13.md`](evidence/js5/decide-attempts-2026-12-13.md).

---

Claude Code's own log of what went wrong or changed during the work is a separate file,
[CLAUDE-CODE-LOG.md](CLAUDE-CODE-LOG.md). It is not part of these entries.
