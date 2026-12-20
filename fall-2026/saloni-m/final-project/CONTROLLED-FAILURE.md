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

## 4. Recovery

**(a) The rule back on.** **[fixture output]** `python3 scripts/controlled_failure.py recover`: the same dev
snapshot, with `config/rules.json` as committed (v1.2, `experience_rule: true`). Saved: [raw](evidence/raw/09-controlled-failure-recover.txt) ·
[recover.json](evidence/controlled-failure/recover.json).

```text
stop_reason=done requests=20 decided=20/20 runway=52 as_of=2026-12-20 rules=1.2 overrides=none
counts: {"blocked": 4, "network first": 4, "skip": 12} fragile: 4
run: out/runs/20261220T232646Z-cf-recover
proposal: out/proposals/P-20261220T232646Z-cf-recover.json
INDEPENDENT CHECK after recovery: 0 violation(s)
6 decision(s) changed (before -> after):
  greenhouse:coherehealth:8199679003         network first/weak-or-tight -> skip/too-senior  Manager, Business Analytics - Data Platform 
  greenhouse:klaviyo:7695230003              skip/timeline -> skip/too-senior  Senior Software Engineer, Applied AI (Customer Agent)
  greenhouse:klaviyo:7696724003              skip/timeline -> skip/too-senior  Senior Software Engineer - Growth
  greenhouse:klaviyo:7777369003              skip/timeline -> skip/too-senior  Senior Software Engineer - Infrastructure Security
  greenhouse:toast:7735338                   skip/timeline -> skip/too-senior  Staff Software Engineer, Android
  greenhouse:ginkgobioworks:5047518007       skip/timeline -> skip/too-senior  Senior Software Engineer, Full Stack

next (a person): review every changed line above against the posting, then write §5 of CONTROLLED-FAILURE.md.
```

The posting that caused the violation went back to **skip / too-senior**, and the independent check found 0 violations.
The other five changed lines matter just as much. With the rule off, five senior roles (5–8 years, Senior/Staff
titles) were skipped **only because of the hiring-lag guess** (`timeline`: Klaviyo, Toast and Ginkgo have 60-day guesses).
With a shorter guess, they would have been recommended too. That is B6's real shape: without R7, a guess was hiding the problem.

**(b) The gap my prediction exposed: refused attempts were not in the audit trail.** Claude changed
`optc/gate.py` so that every `GateRefused` is appended to `out/decisions.jsonl` (decision `"<x> REFUSED BY GATE"`, the
code, the message, the reason) before it is raised. It added the regression test
`test_refused_attempt_is_logged_in_the_audit_trail`. Diff: [recovery-audit-log.diff](evidence/controlled-failure/recovery-audit-log.diff).
Tests after the change: 68/68 OK. Claude did not replay my approval attempt under my name; the test covers it, and
re-running the attempt is mine to do (§5).

## 5. My review and decision

**[human observation]** Saloni refused the rule-off proposal at the gate, 2026-12-20T23:28:27Z. Her reason, verbatim from
the record ([approval record](evidence/gate/P-20261220T232257Z-cf-trigger--refuse--20261220T232827Z.json),
[decisions.jsonl](evidence/gate/decisions.jsonl)):

> "I refuse this proposal because the experience rule was disabled and the independent checker identified an I3 seniority violation."

The refusal is bound to fingerprint `393df9c2205c…`, the same report she was shown in §3. The recovered proposal
([P-20261220T232646Z-cf-recover.json](evidence/controlled-failure/P-20261220T232646Z-cf-recover.json)) was not put to the gate.
The live decision in [evidence §5](packet/evidence.md#5-live-run-and-gate) uses rules 1.2 with the experience rule on.

**My prediction, scored:** two of three right (the senior role marked network first; caught by I3 at A5). Wrong on the
audit trail: the refused attempt was not recorded until the §4(b) fix.

**Saloni (2026-12-20, dictated; wording corrected with Claude's help after Claude pointed out that her first draft reversed her own prediction):**
I accept the audit-log fix because the refusal is now persisted in `out/decisions.jsonl` and the regression test verifies that behavior. My prediction that the refusal would be recorded was wrong for the original implementation and only became true after the fix. This taught me not to assume a safeguard records its own refusals without checking; the original gap and the fix both belong in the evidence.

**Still a limit (audit finding 10):** the fix is shown by a unit test. No end-to-end replay of a refused gate attempt was made after the fix.
