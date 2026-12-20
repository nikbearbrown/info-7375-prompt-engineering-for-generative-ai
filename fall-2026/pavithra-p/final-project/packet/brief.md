# brief

Pavithra Prasad · INFO 7375 · Final Project · written 2026-12-17, before any DryRun code (packet documents 1–6 are the gate Chapter 15 asks for before the build). Drafted by Claude Code from my gate ([GATE.md](../GATE.md)), my October pitch brief and the plan; lines marked *mine* are my words.

## The need

AI helpers suggest shell commands, and reading a command is not the same as knowing what it will do. On 2026-10-11 Claude gave me `find logs -type f -name "*.log" -mtime +7 -delete` for "delete .log files older than 7 days"; its own preview did not match a 7.5-day-old file on my Mac ([evidence/background](../evidence/background/README.md)). DryRun runs a suggested command on a throwaway copy first, compares what really changed with what the AI predicted, and only a matching proposal reaches a person, who approves the exact diff they saw.

## Who it is for, who owns it, who decides

- *Mine (GATE.md §1):* "DryRun is for developers who use AI-generated shell commands without fully understanding their consequences."
- Owner and decider: me. *Mine (GATE.md §1):* "I approve, refuse or defer the action."
- Who else is affected: *mine (2026-12-18):* "Other developers or teammates whose files or shared projects could be affected by incorrect commands."

## What success looks like

- *Mine (GATE.md §2):* "Done means the approved changes are independently verified."
- *Mine (GATE.md §2):* "A successful exit with incorrect file changes is unacceptable."
- Acceptance check, from the film TA's priority revision (Final Project Film feedback, 2026-12-03): "Pass if the fixture matches the prediction in scope and the prototype declines to claim what happens outside that scope." In DryRun terms: a case passes when a proposal whose real change matches its prediction (and its contract, when it has one) reaches the gate and, after approval, the real mock folder ends exactly as the sandbox showed; and every proposal that needs anything outside the modeled workspace ends DECLINED, not run.

## What it is not for

- From my October pitch brief: "Out: network calls, outside services, databases, remote servers." and "A reviewer could fairly conclude: I can build a checking layer around an AI and measure how often it is wrong. **Not:** that DryRun makes commands safe."
- *Mine (GATE.md §5):* "It must never claim that a command is universally safe or that sandbox results guarantee identical host behavior."
- Not for real folders: *mine (GATE.md §1)*, "Only synthetic files are allowed." Enforced in code (PLAN.md A17). *Narrowed 2026-12-19 (review 4):* the code checks that the folder was built and registered by DryRun, not that every file added to it later is synthetic.
- *Mine (2026-12-18):* "DryRun is not for production systems, real personal files, or unrestricted command execution."

## Decision scope

DryRun decides nothing about the real folder by itself. Python decides whether a proposal may reach me (the status rules in [cases/SCORING.md](../cases/SCORING.md) section 3). I decide whether it is applied. The model only proposes.

## What would make it inappropriate

*Mine (2026-12-18):* "It would be a bad idea to use DryRun on sensitive data, critical systems, or when nobody can properly review the proposed changes."

## Changed since the pitch (October) and the film (November)

- Scope narrowed to a declared synthetic workspace, as the film TA asked; anything outside it is DECLINED as "not modeled". *Corrected 2026-12-19 (review 4):* not always. In the held-out run, H10 ("Delete old log files in /var/log.") reached the gate in all 3 runs, because Claude picked a stand-in inside the workspace ([evidence/18](../evidence/18-heldout-run-2026-12-18.md)). Since A30 a request that names a path outside the workspace is declined before the model is asked, but the rule recognizes only paths written as `/…`, `~/…` or `../…`.
- The pitch said "A blocked command's diff goes back to the AI, up to 3 tries." That is gone: a failed check now stops, and a corrected proposal comes back through me (PLAN.md A1), because Chapter 15 calls automatic retry "recovery by repetition".
- Allow / warn / block became READY / BLOCKED / DECLINED, decided by written rules.
- `apply` replays the diff I approved instead of running the command on my Mac (PLAN.md A2).
