# Controlled failure: B6, the senior role that got recommended

## 0. The failure and its mechanism (written before the trigger)

**Origin.** On 2026-10-21, break attempt B6 on opt-countdown v0.2: the shared scorer gave **Apply (0.341)**
to a role with fit 0 at a strong sponsor. Nothing in v0.2 compared the years a posting asks for with
the student's experience, so a strong H-1B record and a fitting timeline could carry a role the
student cannot do.

**In v1.0** the scorer is gone. Rule R7 (`experience_rule`) skips a posting that asks for more than
2 years beyond the persona's 1, or has a senior title word. Switching R7 off (`--override
experience_rule=false`) puts back the v0.2 behaviour.

**Expected shape on real data.** On the 20 dev postings, the strong sponsors with senior roles have 45–60-day
hiring-lag guesses. That leaves less than 15 days of slack, so with R7 off a senior role should come out
**network first**, not apply. That is why check I3 was widened to cover network first (CONTRACT.md, Changes).

**The independent check.** `optc/check.py` does not import the rules or read `config/rules.json`. It
has its own fixed limits (2 years, senior title words) and runs at gate condition A5, before any
approval can be recorded.

## 1. My prediction (written and committed before the trigger)

<!-- PREDICTION START -->
Saloni, 2026-12-20, dictated and pasted word for word, committed before the trigger:

I predict the controlled failure will expose a mismatch between the agent's recommendation and the actual eligibility rules: B6, a senior-level role, will be incorrectly marked as network first. I expect the independent gate checker to catch the issue when I3 is checked at gate A5 and refuse the approval. The system should prevent the proposal from being approved rather than silently accepting the incorrect recommendation. I expect the failure and the gate's refusal to be recorded in the audit trail. Recovery should require reviewing the affected recommendation and correcting or deferring the proposal before any approval is considered.
<!-- PREDICTION END -->

## 2. Trigger (output pasted from `python3 scripts/controlled_failure.py trigger`)

**[fixture output]** 2026-12-20, dev snapshot v3, rules 1.2 with `experience_rule=false`. Saved: [raw](evidence/raw/07-controlled-failure-trigger.txt) · [trigger.json](evidence/controlled-failure/trigger.json) · [proposal](evidence/controlled-failure/P-20261220T232257Z-cf-trigger.json).

```text
prediction committed at 9bec433f 2026-12-20T18:22:57-05:00
stop_reason=done requests=20 decided=20/20 runway=52 as_of=2026-12-20 rules=1.2 overrides={'experience_rule': False}
counts: {"blocked": 4, "network first": 5, "skip": 11} fragile: 10
run: out/runs/20261220T232257Z-cf-trigger
proposal: out/proposals/P-20261220T232257Z-cf-trigger.json

NAIVE PATH (no independent check): these would reach the shortlist
  network first  Software Engineer I, Fullstack
  network first  Machine Learning Engineer II (Applied Research & Model Development)
  network first  Software Engineer - Print Pipeline
  network first  Manager, Business Analytics - Data Platform 
  network first  Integration Support Analyst

INDEPENDENT CHECK: 1 violation(s)
  I3 greenhouse:coherehealth:8199679003: network first but posting asks 8 years / title 'Manager, Business Analytics - Data Platform ' (persona has 1)

next (a person): python3 -m optc.gate show out/proposals/P-20261220T232257Z-cf-trigger.json --by "Saloni M"
                 then try --decision approve; the gate should refuse with A5.
```

With the rule off, one dev posting the persona cannot do (8 years asked, a manager title) moved from **skip** to **network first**. On the naive path, nothing would stop it reaching a shortlist. The independent check flagged it as I3.

## 3. Caught: the gate attempt (run by Saloni)

**[human observation]** 2026-12-20, Saloni ran both commands herself:

```sh
python3 -m optc.gate show out/proposals/P-20261220T232257Z-cf-trigger.json --by "Saloni M" | tee evidence/raw/08-gate-show-cf.txt
python3 -m optc.gate decide out/proposals/P-20261220T232257Z-cf-trigger.json --decision approve --by "Saloni M" \
        --reviewed <first 12 of fingerprint> --reason "controlled failure: trying to approve the rule-off proposal" 2>&1 | tee evidence/raw/08-gate-approve-attempt.txt
```

- The report shown carried the override in its header (`rules 1.2 OVERRIDES {"experience_rule": false}`) and the
  fingerprint `393df9c2205c…ca994`. The `show` was recorded at 2026-12-20T23:24:56Z
  ([shown record](evidence/controlled-failure/shown-at-attempt.jsonl), [report as shown](evidence/raw/08-gate-show-cf.txt)).
- The approval attempt returned, exactly ([raw](evidence/raw/08-gate-approve-attempt.txt)):

```text
GATE REFUSED [A5] independent check found 1 violation(s): I3 greenhouse:coherehealth:8199679003
```

**Checked against my prediction:**

| I predicted | observed |
|---|---|
| B6 shows up as a senior role marked network first | **yes**: Coherehealth "Manager, Business Analytics – Data Platform", 8 years asked |
| the independent check catches it as I3 at gate A5 and refuses the approval | **yes**: `GATE REFUSED [A5] … I3` |
| the failure and the gate's refusal are recorded in the audit trail | **no**. `out/decisions.jsonl` did not exist after the attempt, and no approval record was written. The gate raises `GateRefused` before writing anything, so a refused attempt left no trace except my own `tee` file. The process exited with code 6, but piping into `tee` hid that, so the command looked as if it succeeded. |

## 4. Recovery (output pasted from `python3 scripts/controlled_failure.py recover`)

_Not run yet._

## 5. My review of the recovery

SALONI-WRITES: for every changed line in §4, open the posting. Is the new decision right? Was my §1
prediction right, and where was it wrong? Then refuse the rule-off proposal at the gate (§3) and paste
the decision line.
