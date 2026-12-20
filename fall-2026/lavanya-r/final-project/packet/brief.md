# Brief

## The need

A README can look complete until someone tries the commands on a clean setup. In my October webapp, the clone URL was a placeholder, the instructions skipped creating `config/config.json`, and they did not say the app expected AWS RDS. A new developer would have to discover each problem while setting it up.

Evidence: [October brief](../../final-project-film/PROJECT-BRIEF.md).

## Who owns it, who is affected

I own the checker and decide when to approve a run. README authors receive the verdicts, and developers may rely on the report when setting up a project. An author can dispute a verdict by pointing to the README line, command and receipt, and explaining what the evidence means. I would review the dispute and require a new approval before any rerun.

Every verdict cites a receipt line and command: [artifact](artifact.md).

## What success looks like

The held-out target was at least 4 of 5 planted problems caught at the agreed lines, with at most 1 false alarm across 5 working fixtures. The checker scored 5 of 5 with 0 false alarms, and the baseline matched it. A successful result also keeps an unavailable package index classified as blocked rather than blaming the README.

Evidence: [answer key](../eval/answer-key.json), [results](../eval/RESULTS.md), [controlled failure](../evidence/controlled-failure/README.md).

## What it is not for

The checker reports what happened and never edits the README. The checker runs setup commands only after a person approves the run and does not decide whether to deploy an application. For comparison, the baseline runs only this repository's fixtures without a gate, inside the same restricted containers. This project evaluates small Python fixtures, so its results do not establish that it works for every language or project.

## What would make it inappropriate

I would not run a README that needs real credentials, cloud accounts, private networks, administrator access or changes outside the container. Those steps need a separate review in an environment authorized for them. Real project data could also reach the Claude service through prompts, so I used synthetic fixtures here.

See the [action-surface map](action-surface-map.md) and [data boundary](data-boundary.md).

## Changed since the October pitch

I chose one throwaway container per README run instead of one per step so files and installed dependencies carry forward. I narrowed the evaluation to Python fixtures using a local package index. I also changed the gate to allow one approval for a reviewed batch, with a separate container and budget for each fixture.

Decisions: [container](../notes/2026-12-15-container-decision.md), [fixture plan and batch gate](../notes/2026-12-15-fixture-plan-v1.md).
