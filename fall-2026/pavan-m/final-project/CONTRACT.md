# CONTRACT — Cite-the-Line

Written and approved **before any implementation** (approved by Pavan Majji, 2026-12-15).
It turns the decisions in [DECISIONS.md](DECISIONS.md) into rules the code must obey. The tests in `tests/` check each rule;
they were committed while every function was still a stub, so they failed first.

## 1. Incidents
One folder per incident under `incidents/<id>/`:
- `log.txt` — the captured log. Lines are numbered from 1.
- `answer.json` — the answer key:
  ```json
  {"cause": "db_slow", "decisive_lines": [41], "symptom_lines": [12, 13, 14],
   "split": "dev", "kind": "hard"}
  ```
  `split` is `dev` or `heldout`. `kind` is `normal`, `hard` (the loudest error is not the cause), or `ablated`
  (a held-out incident with its decisive lines removed; its cause is `insufficient_evidence`).

Cause categories: `db_slow`, `bad_config`, `dependency_failure`, `resource_exhaustion`, `insufficient_evidence`.

## 2. Prompt contract (what the model must return)
```json
{"cause": "<one category>", "cited_lines": [12, 15], "reason": "<one sentence>"}
```
- Exactly these three keys. `cause` is one of the categories. `reason` is a non-empty string.
- `cited_lines`: whole numbers, at most 5. It may be empty only when `cause` is `insufficient_evidence`.
- Raw JSON only; one surrounding ``` fence is tolerated. Anything else **breaks the contract**.

## 3. Checker (plain Python, no model; each check scored separately)
| Check | Rule |
|---|---|
| format | the answer obeys section 2 |
| grounding | every cited line number exists in the log; one invented line fails |
| support | for a real cause: the cited lines include at least one **decisive** line (citing only symptoms fails) |
| cause | the cause matches the answer key |
| abstention | when the key says `insufficient_evidence`, the answer must say it too |

A run **passes** only if every check that applies passes. Support needs the answer key, so it is only
checkable in evaluation; on a real incident only format and grounding are checkable (a stated limit).

## 4. The loop and its budget
For each incident: up to **3 runs**; a run whose answer breaks the contract gets **at most 1 retry**.
Before **every** model call the budget is checked: **40 calls** and **15 minutes** per loop run.
Every loop run ends with one recorded stop reason: `completed`, `budget_calls`, or `budget_time`.
Each call is appended to `trace.jsonl`; there is no memory across loop runs (so one incident's answer cannot leak into another).

## 5. Permission policy (enforced in code)
- The model is called with all of its own tools turned off; it receives the log text in the prompt.
- Reads only from `incidents/`; every write goes through one function that refuses any path outside `results/`.
- Nothing restarts, rolls back, changes, or contacts any system.

## 6. Human gate
An incident goes to the review queue if any run abstains, any run fails the checker, any run breaks the
contract after its retry, or the 3 runs name different causes. The reviewer sees an **evidence card** (claimed
causes, cited lines printed from the log, checker verdicts) and chooses `approve`, `refuse`, or `defer`.
The decision record stores the **SHA-256 of the card shown**. If the card no longer matches that hash when the
decision is recorded, the decision is **rejected**.

## 7. Baseline
A keyword script answers in the same format and is scored by the same checker.
