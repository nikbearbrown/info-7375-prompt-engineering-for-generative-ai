# 10 · Transfer reflection and the decision

*Claude drafted the evidence summary below. **The decision and the reflection are Atharva's to write.** Claude has not filled them in.*

## What the evidence supports (Claude's summary; Atharva to check every line)

- **Supported.** The gate holds against the tampering tried:
  - no approval
  - edit after approval
  - data change after approval
  - simulated approval
  - model text that claims approval

  Sources: FC06–FC08, FC11, `ExportGate` tests.
- **Supported.** The loop stops on its own terms. Every run so far ended `plateau`, and an empty or prose reply never ended `complete` (FC04).
- **Supported.** The evaluation can say no. Held-out faults on held-out data: 1/8 for the heuristic suite.
- **Not supported.** That the generated suite is useful as is: 1/8 on held-out faults, and 3 noisy tests.
- **Not tested.** Whether a model proposer does better than the heuristic. No claude run yet.
- **Not tested.** Whether a stranger can run it.

## The decision: ship / narrow / defer / stop

*TODO-ATHARVA: choose one and give your reasons, citing the evidence above. Claude's reading of the options, for you to accept or reject:*

- **ship:** not supported. The only generated suite generalises to 1/8.
- **narrow:** use it as a **scorer** for suites a person writes (the evaluation and the gate work), not as a generator.
- **defer:** run the claude proposer and the recovery first, then decide on the reserve number.
- **stop:** not indicated. The scoring and gating parts did what they were built for.

## Transfer

*TODO-ATHARVA, in your own words:*

- **What I will hand to an agent more readily:**
- **What I will keep practising myself:**
