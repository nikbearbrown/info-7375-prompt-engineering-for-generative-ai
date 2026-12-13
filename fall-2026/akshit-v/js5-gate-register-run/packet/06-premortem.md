# 06 · Premortem

> Drafted by Claude Code from the files it links (2026-12-13). Every link names, in a comment, a phrase its target must contain; `scripts/check_links.py` opens each target and checks it (`packet/LINKS.md`).

**JS5's controlled failure:** predicted before it was triggered, caught by an independent check, recovered with my review: [CONTROLLED_FAILURE.md](../CONTROLLED_FAILURE.md) <!-- says: "## 1. The prediction (written and committed before the trigger)" -->. The prediction ("a posting I never reviewed, one the agent should have skipped, ends up on the list I approved") held, and the fingerprint comparison caught it.

**JS4's premortem:** the lost update on shared notes, predicted in the plan, triggered with two real processes ([JS4 TWO_WORKERS.md](../../js4-plan-evidence-memory/TWO_WORKERS.md) <!-- says: "## The premortem: predicted, then triggered on purpose" -->).

**What both show:** the failure I predicted was real, and in JS4 the design meant to prevent it would itself have caused it, until a reviewer's counterexample changed the plan.
