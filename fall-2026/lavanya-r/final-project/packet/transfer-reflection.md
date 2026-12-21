# Transfer reflection

## What I will hand to an agent more readily

I would ask an agent to turn my written verdict cases into test code again. I wrote the expected behavior in [cases 1–10](../notes/2026-12-14-signals-and-cases-v1.md) and [cases 11–13](../notes/2026-12-15-cases-v2-and-decisions.md). Claude encoded them in [tests/test_verdicts.py](../tests/test_verdicts.py). The saved [test run](../evidence/test-runs/2026-12-19-tests-after-recovery-and-d04-fix.txt) reports 126 tests passing. I would still read the assertions against my cases, especially the difference between fail and blocked.

## What I will keep practicing

I want to keep practicing how to tell whether a failure comes from the README or the environment. In the first dev run, d04 was blocked because Claude could not see that `calculator.py` existed. My [recovery decision](../notes/2026-12-19-recovery-and-d04-decisions.md) gave the judge file names and the working directory. The outage in f16 also taught me that a failed install alone does not prove the README is wrong. I need to make that judgment because I wrote the answer key and decide what counts as a documentation defect.

## What decision stays human

I keep the decision to approve a run. I refused the first dev screen because it listed Python requirements as steps. The [refusal](../out/dev-2026-12-19/REFUSED.md) and [gate record](gates.md) show why the screen had to change before I approved the next batch. Claude can prepare the list, but I decide whether the commands and permissions are acceptable. I also approved the three new signal phrases in the [recovery note](../notes/2026-12-19-recovery-and-d04-decisions.md).

## Decision: narrow

I would keep the checker for a small, supervised Python evaluation using synthetic fixtures. The [results](../eval/RESULTS.md) show 5 of 5 held-out problems caught with 0 false alarms. The baseline also caught 5 of 5 with 0 false alarms. On the failure set, the checker scored 4 of 4 against the baseline's 1 of 4. That set included the outage, missing promised output and unsupported sudo step, where an exit code alone was less useful.

The [controlled failure](../evidence/controlled-failure/README.md) showed the code overriding a seeded fail after recovery. All six real Claude judgments were blocked, so I cannot say Claude naturally made the predicted mistake. The [audit report](../evidence/audit/2026-12-20-reviewer-report.md) found nine issues, including uncaught CLI timeouts, incomplete approval binding, weak citation checks and indirect sudo commands passing preflight. The results stand for these runs, but those findings limit what I would trust in a wider setting.

I would not **ship** broadly because the gate and safety checks have gaps. I would not **defer** the limited demonstration because the saved runs show a useful distinction on the failure cases. I would not **stop** the project because the report and receipts give a basis for investigating mistakes.

Before expanding it, I would want fixes reviewed and a new evaluation on independently selected READMEs, with consent from their owners and a comparison against the baseline. I would revisit the decision after that evaluation and before any wider use. The project owner and affected repository owners should approve the scope.

This packet does not establish reliable performance on real READMEs, other machines or adversarial commands.

## Driver's seat

| Task | What Claude did | What I did | Why my part stays mine |
|---|---|---|---|
| Verdict rules and test cases | Turned them into test code and checked for gaps | I wrote the verdict cases ([1–10](../notes/2026-12-14-signals-and-cases-v1.md), [11–13](../notes/2026-12-15-cases-v2-and-decisions.md)) and decided that an unsupported citation should lead to blocked ([cases 1–10 note](../notes/2026-12-14-signals-and-cases-v1.md), first line and case 10). | I define what evidence is enough to blame a README. |
| Fixtures and answer key | Built the fixture folders from the table | I wrote the [fixture table](../notes/2026-12-15-fixture-plan-v1.md) and decided the flag lines and false-alarm rules in the answer-key decisions ([first](../notes/2026-12-19-answer-key-decisions.md), [second](../notes/2026-12-19-answer-key-decisions-2.md)). | I own the scoring rules and should not move the goalposts after seeing results. |
| Gate decisions | Built the screens | I refused the first screen and approved the revised runs, as recorded in [gates](gates.md). | I am responsible for which commands get permission to run. |
| Signal list changes | Pointed out that pip words outages differently from the npm-style list, showed the real outage output and added the approved phrases | I approved the exact phrases after reviewing the controlled failure in the [recovery note](../notes/2026-12-19-recovery-and-d04-decisions.md). | A new signal changes verdicts, so I need to own the tradeoff. |
| Ship/narrow/defer/stop | Drafted nothing | I choose narrow, based on [the comparison](../eval/RESULTS.md) and [the audit findings](../evidence/audit/2026-12-20-reviewer-report.md). | I have to decide what use the evidence supports and answer for that decision. |
