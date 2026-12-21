# Sign-off: Final Project, Ground Truth SQL agent

**Checked** (which properties, by which test or record):
- The agent cannot write to the database: contract tests T1, T2, T12; SEEDED policy runs (DELETE and `; DROP` refused, database sha256 unchanged).
- The loop stops only on its own rules, never on "done": test `test_done_text_stops_nothing`; wrong version W2 caught.
- The answer key: 30/30 agree with the plain-Python recompute; I hand-checked 8 against raw rows (eval/hand-check.md).
- The controlled failure: predicted in CONTRACT §7, triggered (SEEDED), caught by `tools/independent_check.py` (4.62×), recovered with v1.1 and checked again (controlled-failure/).
- The gate: test T9; real use on the held-out card (approve published once; replay and wrong card refused).
- Runs from a fresh clone on Python 3.9.6 and 3.13.7 (STRANGER-RUN.md).

**How:**
- by hand: the 8 raw-row spot checks; reading the D10 review page for the recovery review; reading the held-out review page before approving.
- by tests written before Claude's code: CONTRACT §8 tests (committed `7e82f39`, before `a97e910`) and the 6 wrong versions.
- by recomputation: `eval/recompute.py` and `tools/independent_check.py`, which share no code with the agent.
- with Claude's help: Claude wrote all the code, the gold SQL, the recompute and the packet drafts, ran every run, and explained fan-out to me.

**Cleared by:**
- CONTRACT.md before code: Riya (approved 2026-12-16).
- Recovery fix (v1.1): Riya chose warning + code check (2026-12-20).
- Held-out report card: Riya approved through the gate (decision `20261220-heldout-live-3attempts-1dli7rgk`).
- Audit findings: judged by Riya (1–7 genuine, 8 false positive) in packet/09-audit-note.md.
- Claims graph: "all supported" (Riya, one line, CLAIMS.md).

**Not checked:**
1. **No stranger ran the README, and nobody but me checked the answer key** (the planned second-person check of 5 gold answers was not done; STRANGER-RUN.md).
2. **22 of 30 gold answers were not hand-checked**; they rest on the gold SQL and the recompute agreeing, and both were drafted with Claude, so they can share a mistake.
3. **Whether the retry loop helps**: Claude never failed a question, so retries were never used live (F9).
4. **Whether the prompt warning changes live Claude's behavior**: live Claude never made the fan-out mistake, so it could not be measured (F8).
5. **The fan-out code check's false positives on unseen queries**: measured only on 33 live and 30 gold queries (0 flagged).
6. **Silent truncation at 200 rows** (F4) is reported, not fixed.
7. My gate review of the held-out card: I compared results with the gold result; I did not re-derive every answer.

**Not claiming:** that the agent is safe or accurate on any other database, other questions or another model; that
Claude's SQL is reliable in general; that the gold answers are beyond error; that the evaluation could say no to Claude
(it did not, F9); that my approval means I re-derived every answer.

**Signed or withheld:** Signed: Riya Kapadnis, 2026-12-20 (typed by me in my Claude Code session; it covers the Checked list only, with the Not-checked list above)
