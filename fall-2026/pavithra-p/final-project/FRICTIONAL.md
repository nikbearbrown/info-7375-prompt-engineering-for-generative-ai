# FRICTIONAL

Pavithra Prasad · INFO 7375 · Final Project (DryRun)

## 2026-12-17

The most confusing part was deciding when DryRun should automatically block an action and when it should hand over the decision to me. I decided that human approval should never override safety rules.

Refs: GATE.md section 2 (76a494d), dryrun/gate.py, test Gate3WrongVersion, label review f9a10c80, Expected lines 92a81add

## 2026-12-18

I was very surprised that the correct file changes could still cause five false stops. The rerun getting 21/21 showed how much a small prompt change can matter and be impactful. I also learned that my predictions are not always reliable and need actual testing.

Refs: evidence/10 F1 (b18b29b6), fix A27 (da363b89), re-run evidence/14 (ac441976)

## 2026-12-19

* The drill showed me that a command can execute successfully and still produce the wrong result. Comparing the actual changes matters more than trusting the exit code.
* The held-out and Ollama runs helped me understand why testing beyond the development cases matters. I wanted to see whether the same rules worked across different models.
* I accepted replaying the approved changes instead of rerunning the command on the host. What remains unresolved is whether DryRun would behave reliably beyond synthetic workspaces.

Refs: drill casebook (1c52d126), held-out evidence/18 (27aa1d41), Ollama evidence/19 (8db72985), replay PLAN.md A2 (068ed820)
