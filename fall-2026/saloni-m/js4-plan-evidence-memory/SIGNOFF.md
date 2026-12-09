# Sign-off — Job-Search Agent 4

**Drafted by Claude Code, 2026-12-09. Withheld until Saloni reads, edits and signs it.**

```text
Sign-off — Job-Search Agent 4

Checked:      - the plan is executable, not just acyclic: plan_check's five checks on PLAN.md, and
                each check catching a broken plan (TestPlanIsExecutable; test_item1_* degraded path)
              - the Mermaid graph in PLAN.md is the plan block's (test_item7_mermaid_*)
              - a stale write is rejected and logged (test_stale_write_is_rejected_and_logged; and
                live on day 2: rejected_writes.jsonl, expected 2 / found 3)
              - a failed or truncated fetch marks nothing gone (test_premortem_*, test_item4_*; and
                three triggered runs: 0 gone each time, vs 1,534 under PLAN v0.1's rule)
              - fresh is not true: 2 remembered-live postings returned HTTP 404 (liveness.jsonl)
              - every remembered fact has a source and a time (test_every_remembered_fact_*)
              - a planted "99" against a trace of 52 is caught (plant_error.py; test_42_in_trace_*)
              - a planted pay number is caught (plant_error.py; test_planted_pay_number_*)
              - posting text cannot close the data tag, names no fetchable URL, and is stored as data
                (TestInjectionIsData; injection_demo.py, memory version unchanged)
How:          - tests: written by Claude Code in the same session as the code, NOT before reading it
              - review criticisms: checked by Claude Code against the code and saved data;
                [Saloni: by hand, PLAN.md section 8 last column]
              - C9 (isRemote wrong): by reading three postings' text and fields
              - run numbers: by recomputation from files on disk (trace_check.py)
Not checked:  - run-to-run variation of Claude: each reading ran once
              - Ashby liveness by an independent means (same endpoint as discovery)
              - an Ashby list truncated by less than 50% (no total field to compare)
              - pay in GBP, EUR, CAD
              - the claim checks against a hand-labelled set of real postings
              - the merge rule when a weaker source overwrites a stronger one with the same value
              - each company's site terms beyond the APIs being public
Not claiming: that a live posting is worth Priya's time; that Claude resists injection in general
              (one SEEDED test); that the two watchers are two opinions (same filter, prompt and
              model); that day 1 ran on 2026-11-26 (it was SEEDED from saved responses on 12-09);
              that "live" in memory means live now.
Saloni Mathure (12/08/2026)
```

## Driver's seat

| Part                       | What Claude should do                                               | What I should do                                 | Why that part stays mine                                                                                                                                                                                                                                                                                                   |
| -------------------------- | ------------------------------------------------------------------- | ------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| The plan                   | draft it; review it from a fresh context; find counterexamples      | check each criticism myself; decide what changes | a plan I did not check is a plan I cannot defend when a run goes wrong                                                                                                                                                                                                                                                     |
| Collecting and remembering | run the GETs, version the state, reject stale writes, label sources | decide what "gone" and "new" are allowed to mean | memory decides what I believe without looking again                                                                                                                                                                                                                                                                        |
| Reading postings           | read the text and quote it                                          | —                                                | —                                                                                                                                                                                                                                                                                                                          |
| Checking claims            | run the lookups; plant errors; recompute numbers                    | **decide which check counts as independent**     | C9 showed it: the check I picked for being independent of Claude was wrong and Claude was right. Whether a check fails _differently enough_ is a judgement about sources and their failure modes, and it decides what I trust. Claude proposing its own checker as independent is the same model marking its own homework. |
| Injection and boundaries   | flag, escape, refuse                                                | keep the agent without tools that act            | a refusal by Claude is one observation; the structure is my decision                                                                                                                                                                                                                                                       |
| Whether to apply           | summarise the evidence                                              | decide                                           | it depends on things in no posting                                                                                                                                                                                                                                                                                         |
