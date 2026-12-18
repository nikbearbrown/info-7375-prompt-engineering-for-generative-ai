# FRICTIONAL

Pavithra Prasad · INFO 7375 · Final Project (DryRun)

## 2026-12-17

The most confusing part was deciding when DryRun should automatically block an action and when it should hand over the decision to me. I decided that human approval should never override safety rules.

Refs: GATE.md section 2 (76a494d), dryrun/gate.py, test Gate3WrongVersion, label review f9a10c80, Expected lines 92a81add

## 2026-12-18

I was very surprised that the correct file changes could still cause five false stops. The rerun getting 21/21 showed how much a small prompt change can matter and be impactful. I also learned that my predictions are not always reliable and need actual testing.

Refs: evidence/10 F1 (b18b29b6), fix A27 (da363b89), re-run evidence/14 (ac441976)
