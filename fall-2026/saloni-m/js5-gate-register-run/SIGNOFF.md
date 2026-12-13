# Sign-off — Job-Search Agent 5

The Checked / How / Not checked / Not claiming lines are **drafted by Claude Code from the record on
2026-12-13**. Each names a test or file. Saloni edits them, fills "Cleared by", and signs or withholds.
Withholding is a legitimate result. A signature the record does not support is not.

```text
Sign-off — Job-Search Agent 5

Checked:      - a changed, added or removed posting does not ride on an old approval; a changed score
                does (test_one_changed_posting_changes_it, test_A3_changed_posting_does_not_ride_on_old_yes;
                out/demo/fingerprint-demo-20261213T151800Z.json)
              - each approval condition A1-A9 fails by name (TestGate: test_A1 ... test_A9_*,
                test_every_failed_condition_is_named)
              - the gate can say no, not yet, and "someone else" without a person
                (test_A8_*, test_defer_*, test_escalate_blocks_approval_and_names_who; the live
                proposal of 2026-12-13 was escalated by the gate itself)
              - a list longer than one review is batched and cannot be approved
                (TestAttentionBudget; 37 queued on 2026-12-13)
              - the tests fail on 6 deliberately wrong gates (out/demo/wrong-versions-*.json)
              - skip rate 97.46% live, 76.58% on the evaluation set; 13 leaks, listed by category
                (CLAIMS C2, C5-C8, recomputed by js5.claims_check)
              - no posting text or contact detail in a proposal (TestPII, test_no_posting_text_*)
              - only GETs to three hosts, and only job pages on jobs.ashbyhq.com (TestPolicy)
              - [after P7] the controlled failure: <fill from out/failure/casebook-*.json>
              - [after P8] export only after A9 passed: <fill from out/act/exported-*.json>
How:          - tests: written by Claude Code after the code, in the same session; NOT before
                reading it. [If you wrote tests/test_saloni.py from APPROVAL.md before reading js5/,
                say so here and name the tests.]
              - numbers: by recomputation from the per-row records (js5/claims_check.py)
              - the dead postings: by fresh GETs on 2026-12-13, through a different host for Ashby
              - the two defects of the first live run: by reading its review sheet
              - with Claude's help: the code, the tests, the draft documents, one draft report
                (out/claims/), one packet review (review/)
Cleared by:   SALONI-WRITES: who cleared which gate, e.g.
              G3 approval of <proposal id>: <name>, <date>;  escalation of 5183051008: <who / pending>;
              recovery after the controlled failure: <name>
Not checked:  - whether a kept posting is worth Priya's time (5 real leaks, all customer-facing roles)
              - authorization and location wording beyond the phrase lists (2 + 1 SYNTHETIC leaks)
              - personal names inside stored raw responses (REGISTER D1)
              - a real closure caught by A9 (the controlled closure was SIMULATED)
              - run-to-run variation of the boards (one live proposal run per rule version)
              - that the Ashby job page and API cannot be wrong together (same company's system)
              - that I read every item before approving (CLAIMS C17: no record can show it)
              - each company's site terms beyond their public job APIs and job pages
Not claiming: that the agent is accurate or safe; that "live" at export means live when I apply;
              that the SYNTHETIC cases resemble real postings; that Claude's review being clean
              would mean the packet is sound; that Priya's consent exists (she is fictional)
Signed or withheld: ____________ (name, date)
```
