# Sign-off — Job-Search Agent 5

Riya Kapadnis · 2026-12-13 · written from the record ([CLAIMS.md](CLAIMS.md), [FINDINGS.md](FINDINGS.md),
[packet/09-audit-note.md](packet/09-audit-note.md)). Claude drafted the lines from those files; the signature line and
the decision are mine.

**Checked:**
- Content binding, 24 h expiry, exact approver and decision string, single use (incl. 8 concurrent writers), budget and
  deferred items, gate v1.1 re-check rules: `tests/test_gate.py`, 29 tests.
- That the tests can tell the gate from 5 wrong versions: `tools/check_wrong_versions.py` (all caught).
- A changed posting refused at write time and nothing written: the controlled failure (`controlled-failure/3-apply.txt`),
  and separately `tools/rehash.py` (`4-rehash.txt`).
- That one yes writes once: `7-replay.txt`.
- The agent against my blind labels: `evalset/RESULTS.md` (11/21).
- The live counts and skip rate: `runs/20261213T215356Z-live/summary.json`.

**How:**
- by hand: my 21 blind labels; both review decisions; I saw the review sheet was missing years and requirements (F6).
- by a test written before reading Claude's code: **none.** The tests were written by Claude from APPROVAL.md, which I
  wrote first; the wrong versions come from APPROVAL §7, which I confirmed before any code.
- by a check that fails differently: `tools/rehash.py` (no shared code with the gate).
- with Claude's help: the code, the eval cases, the commands Claude ran in my session, the packet wording, and one
  read-only review (6 findings, judged by me).

**Cleared by:**
- APPROVAL.md and REGISTER.md: me (Riya Kapadnis).
- Eval labels frozen: me.
- The shortlist gate (decision `804d81d5…`, 1 keep) and the recovery (decision `f84d1444…`): me.
- Escalated items: nobody yet. OGS was not contacted.

**Not checked:**
1. Whether the one posting I kept is open to someone who needs sponsorship: I reviewed 10 postings in 3 min 14 s, and
   the agent cannot read "not eligible for visa sponsorship" (F7, F8, review #5).
2. Whether any of the 2,522 skips was wrong: no live skip was sampled; only 21 eval cases measure correctness, and my
   labels on 3 of them disagree with how the case was built (F4).
3. The 33 deferred-over-budget and 31 "can't tell" postings: never reviewed and not carried forward (review #4).
4. A real company edit after approval: the failure was SEEDED; `rehash.py` does not re-fetch (review #6).
5. That the real write would have been refused if I had picked a stale re-check: true only under gate v1.1, written
   after the write (F9).
6. Anything outside this code: my browser, git history copies, the boards' own terms changing.

**Not claiming:** that the agent finds good jobs, that it reads sponsorship wording correctly, that a typed name
authenticates me, that "approved" means I read every posting, that OGS was asked, or that a clean part of the Claude
review means the packet is sound.

**Signed or withheld:** Signed: Riya Kapadnis, 2026-12-13 (I chose "Sign" in my Claude Code session; the signature covers the Checked list only, with the Not-checked list above)
