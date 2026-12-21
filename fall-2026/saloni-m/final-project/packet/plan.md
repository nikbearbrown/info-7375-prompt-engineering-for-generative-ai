# 4. Plan

prev: [action-surface map](action-surface-map.md) · next: [gates](gates.md)

## The run, as the agent executes it

```mermaid
flowchart TD
  S[start: persona, rules, budget] --> RW{runway > 0?}
  RW -- no --> H[stop: runway-halt, 0 requests]
  RW -- yes --> P{PAUSED? time or request budget left?}
  P -- paused / spent --> STOP[stop: paused / budget-*]
  P -- ok --> O[observe: fresh memory, or GET the API + the posting's own page]
  O -- 3 tool errors in a row --> E[stop: errors]
  O --> D[decide: rules R1-R10 + R4b, flip flag]
  D --> A[act: write the decision record to out/]
  A --> R[record: trace line]
  R --> MORE{more postings?}
  MORE -- yes --> P
  MORE -- no --> DONE[stop: done → proposal]
  DONE --> G{human gate A1-A7}
  G -- refuse / defer --> LOG[decision logged, nothing exported]
  G -- approve --> X[export: verify again, re-check both liveness sources, write shortlist]
```

## Build steps, dependencies, and the evidence on each edge

| step                                                                                                      | depends on | evidence that it holds (the edge)                                                                                   |
| --------------------------------------------------------------------------------------------------------- | ---------- | ------------------------------------------------------------------------------------------------------------------- |
| P1 choose 40 postings mechanically and freeze the split                                                   | —          | commit `f07b345e`; `scripts/collect.py`                                                                             |
| P2 write the labelling rule before any rule                                                               | P1         | `eval/LABELING-RULE.md` in `f07b345e`                                                                               |
| P3 contract and tests before implementation                                                               | P1         | `a362a8ba`: 49 of 56 tests error ([raw](../evidence/raw/01-contract-tests-before-implementation.txt))               |
| P4 implement; tune on **dev only**                                                                        | P3         | `c61790cb`; tests pass; the change log is in [CONTRACT.md](../CONTRACT.md#changes-after-the-contract-was-committed) |
| P5 Saloni reviews and corrects the 40 labels (draft made with AI assistance; see [SOURCES](../SOURCES.md#what-i-did-saloni)) | P2         | `eval/labels.csv` commit ([evidence §2](evidence.md#2-labels))                                                      |
| P6 dev evaluation, any number of times                                                                    | P4, P5     | [evidence §2](evidence.md#2-labels)                                                                                 |
| P7 freeze `config/rules.json`, then the held-out run **once**                                             | P6         | the program refuses an uncommitted rules file or a second run; [evidence §4](evidence.md#4-held-out-evaluation)     |
| P8 controlled failure: predict, commit, trigger, catch, recover, review                                   | P4         | [CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md)                                                                   |
| P9 a live run, then a real gate decision                                                                  | P4         | [gates](gates.md), [evidence §5](evidence.md#5-live-run-and-gate)                                                   |
| P10 audit: my predictions, then the Claude review, then my verdicts                                       | P1–P9      | [audit note](audit-note.md)                                                                                         |
| P11 clean-clone run (no stranger was available)                                                           | all        | [STRANGER-RUN.md](../STRANGER-RUN.md)                                                                               |

## Stop and refusal paths

- **Agent stops:** `runway-halt`, `paused`, `budget-requests`, `budget-seconds`, `errors`, `done`. All
  are tested (`TestLoop`), and none of them is "a model said it was done".
- **Agent refuses:** any tool call outside the policy (`PolicyRefused`, logged).
- **Gate refuses:** A1–A7. Export refuses: E1.
- **Evaluation refuses:** a held-out run on uncommitted rules, or a second held-out run without a recorded reason.
- **Scripts refuse:** the controlled-failure trigger without a committed prediction, and the audit review without committed predictions.
