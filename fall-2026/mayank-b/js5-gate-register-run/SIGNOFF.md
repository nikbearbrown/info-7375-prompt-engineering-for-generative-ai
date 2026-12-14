# Sign-off: Job-Search Agent 5

*Checked, How, Cleared by, Not checked and Not claiming were compiled by Claude Code from the records (2026-12-10, updated 2026-12-13 after the review). The signature line is Mayank's, verbatim from [notes/answers-chat-2026-12-13.txt](notes/answers-chat-2026-12-13.txt) message 5. Ch15: "Claude can write the words of a sign-off fluently, and they will be empty"; the account behind them is [CLAIMS.md](CLAIMS.md) and [packet/evidence.md](packet/evidence.md).*

```text
Sign-off — Job-Search Agent 5
Checked:      - the gate binds the exact proposal: tests/test_gate.py (20 tests) and
                scripts/wrong_versions.py (WV1-WV3 each caught);
              - the stale approval was refused and a changed posting shown: the F1 run,
                runs/2026-12-10T09-41-32Z-f1-execute-stale/execute.json;
              - one write, then a refused second use, on a real decision: runs/…recovery-execute, …replay-attempt;
              - the locked evaluation set: 9/10 as locked, gate 11/11 (runs/…eval-locked, …eval-post-fix);
              - every number in claims/REPORT.md: scripts/recompute_claims.py.
How:          by recomputation (recompute_claims.py reads the JSON records and imports no agent code);
              by tests written before the fix for the H-1B, city-name and timestamp changes
              (notes/fixes-tests-before-2026-12-10.txt shows them failing first);
              by hand: Mayank typed both decisions in his terminal; in his words, "I skimmed through the listings",
                "i did review the sheets but not all the times";
              with Claude's help: Claude Code wrote all the code and tests. Its tests were not written
              before Claude's code, so they share its author.
Cleared by:   G-shortlist, the F1 trigger: Mayank Bhadrasen (decision D-20261210T093938Z-8216816a, 09:39:38Z);
              G-shortlist, the recovery: Mayank Bhadrasen (D-20261210T100333Z-cfcc24f7, 10:03:33Z);
              every approval in tests/: SIMULATED, not a person;
              OGS and TA escalation routes: listed, nobody cleared them.
Not checked:  1. whether a 404 means the job is closed: Mayank checked 1 of the 9 (5161402008) in a browser, "this link is no longer active";
              2. text normalization shared by the builder and the fresh check: a bug there is invisible to both;
              3. rule 5 "does not sponsor → skip" on a real posting: it never fired (E3/E4 were skipped earlier);
              4. the 61 queued postings and 2 known false keeps in them ("People Research Scientist, Recruiting",
                 "Recruiting Analytics Data Engineer");
              5. person names inside posting text; board terms of use for JS5; Anthropic's retention of claude -p prompts;
              6. who typed the decision: recorded_by is a string the code cannot verify;
              7. review findings acknowledged, not fixed: 1, 3, 4, 5, 7, 8, 11 (same-day second approval crashes), 12 (editable
                 decided_at); see packet/audit-note.md.
Not claiming: that any approved posting is a good fit for Priya or for me; that any sponsorship reading is true;
              that the rules generalize to other boards; that a clean review means a sound packet.
Signed or withheld: Mayank Bhadrasen Dec 13. 2026, There are a few gaps and I've listed those, im gonna ifx those
                    before i ship it or start using it for my own job search
Decision:     Defer (packet/transfer-reflection.md)
```
