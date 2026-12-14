# 6. Pre-mortem

*Packet document 6 of 10. Previous: [gates](gates.md "says: The approval gate, rule by rule"). Next: [evidence](evidence.md "says: Evidence"). Written by Claude Code on 2026-12-12. Rows 1–3 restate predictions frozen before the run, in APPROVAL.md §5 and CONTROLLED-FAILURE.md Part A. Rows 4–8 were written after the run, and say so.*

JS4's pre-mortem predicted four memory failures and triggered them on copies ([JS4 PREMORTEM](../../js4-plan-evidence-memory/PREMORTEM.md "says: The predictions I will trigger on purpose")). This one is about the **proposal and the yes**.

| # | failure | when written | detection | owner | response | residual |
|---:|---|---|---|---|---|---|
| 1 | **a stale list put forward as today's** (the lead entry; the controlled failure) | before (frozen 09:52:57Z) | A7 recheck at check and release | Omkar reviews | refuse; rebuild from a fresh run | 404 cannot tell a closed job from an ATS move |
| 2 | **a changed posting rides on an old yes** | before (APPROVAL §3) | the fingerprint over content hashes; the recheck compares hashes | Omkar | defer; rebuild; ask again | a change outside title, location and text (e.g. the pay field only) is not in the hash |
| 3 | **"200 but closed", and unusual no-sponsorship wording**, fool the agent | before (APPROVAL §5) | evaluation set | Claude Code builds, Omkar decides | closed-text rule added after run 1; the wording is still not caught | a lexicon cannot read meaning |
| 4 | **a duplicate posting under a new id** is proposed twice | after evaluation run 1 | none yet | Omkar (a filter change is his, [JS3 SCORE §4](../../js3-filter-tool-score/SCORE.md "says: I reject senior roles")) | — | open |
| 5 | **senior years written in words** ("eight (8) years") pass G3 | after evaluation run 1 | none yet | Omkar (filter) | — | open |
| 6 | **an employer leaves an ATS**, so everything reads as gone | after day 5 (Spotify) | board health marks the board suspect; the recheck still says 404 per posting | Claude Code | the gate's words are "gone: HTTP 404 from the per-posting endpoint", never "closed"; it does not yet say that the whole board went empty (Omkar's O-1, audit note §2) | the agent cannot see the new board |
| 7 | **an agent records a yes for Omkar** | before (A8) | `decide` needs a TTY and the typed fingerprint | Omkar | refuse to record | a faked TTY passes. It is a speed bump |
| 8 | **pushed data cannot be deleted** | after (REGISTER §1) | none | Omkar | push only what he would keep forever | git history |

Row 1 was triggered on purpose and observed ([CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md#part-c-the-independent-observation-and-the-gap "says: The expiry rule (A4) was fooled; the recheck (A7) was not")). Rows 3–5 were triggered by the evaluation set ([evaluation run 2](../evidence/outputs/evalset-run-2.txt "says: should-skip skipped 19/23")).
