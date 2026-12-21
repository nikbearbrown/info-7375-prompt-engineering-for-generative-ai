# premortem

*Index page compiled by Claude on 2026-12-20. The prediction and the assessments are Siddi's, verbatim in the records
linked.*

**The failure Siddi predicted, before any final-project code changed** (D6, 2026-12-17 18:32 ET,
[DECISIONS.md](../DECISIONS.md "expects: ### D6 · Premortem")):

> I predict the agent might incorrectly reuse an old approval when a deferred posting becomes live again with changed
> requirements. I would catch this by independently comparing the current fingerprint, run ID, and evidence against
> the original approval. I want to deliberately test this scenario and make sure the agent requires fresh approval
> before release.

- **The independent check it names:** `check/fingerprint_check.py`, which recomputes the fingerprint from the
  evidence with its own copy of the rules and imports nothing from the agent
  ([check/fingerprint_check.py](../check/fingerprint_check.py "expects: imports nothing")).
- **Siddi's prediction for the reproduction, written before the trigger** (D17):
  [CONTROLLED-FAILURE.md §2](../CONTROLLED-FAILURE.md "expects: ## 2. Siddi's prediction for this reproduction").
- **Triggered, caught and recovered:**
  [CONTROLLED-FAILURE.md §4](../CONTROLLED-FAILURE.md "expects: ## 4. What happened"). Every seeded record is in
  [evidence/controlled-failure/](../evidence/controlled-failure/README.md "expects: everything here is SEEDED").
- **Against the prediction:**
  [§5](../CONTROLLED-FAILURE.md "expects: ## 5. Against the prediction"); Siddi's assessment (D20):
  [§6](../CONTROLLED-FAILURE.md "expects: ## 6. Siddi's assessment").
- **After the review:** the same R3b release, run again under review finding 1's fix, was refused, because the
  board's text no longer matched the approved text
  ([evidence 20](../evidence/implementation/20-f1-release-text-after-fix.txt "expects: its text changed since approval")).

Next: [evidence.md](evidence.md "expects: # evidence").
