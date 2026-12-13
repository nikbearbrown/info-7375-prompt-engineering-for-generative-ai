# 06 · Premortem

## My premortem (written by me)
*Label added by Claude Code: written on 2026-12-14 at about 04:05 IST, **after** the failure was triggered, so it is a retrospective. My prediction written **before** the trigger is [FAILURE_PREDICTION.md](../FAILURE_PREDICTION.md), which says: "This file is committed before anything is triggered".*

*In your own words: before this assignment's runs, what did you fear could go wrong with relying on this agent, and why? Name 2–3 failures. Then say which one you chose to trigger (FAILURE_PREDICTION.md) and why that one.*

**My premortem:**
- I was worried that the agent might keep irrelevant jobs because it relies on keyword matching.
- I was worried that a job could close after being checked, but the agent might still report it as live.
- I was worried that the agent might misunderstand work authorization requirements and make a wrong decision.

I chose failure (d) because a report could say that all shortlisted jobs are live even when one is closed. I wanted to check whether the claim checker could catch this mistake and whether the report could be corrected without breaking my approval rules.

## Facts and links (by Claude Code)
*Written by Claude Code from the files it links (facts only). Every link names a phrase its target must contain; `python3 tools/check_links.py` opens each target and confirms it.*

- **This assignment's premortem is my controlled-failure prediction,** written before the trigger: [FAILURE_PREDICTION.md](../FAILURE_PREDICTION.md), which says: "I expect the final report might say all shortlisted jobs are live even when one is closed".
- **What happened:** the stale report was caught, in [out/failure/claims/graph.md](../out/failure/claims/graph.md), which says: "CONTRADICTED".
- **The recovery:** [out/failure/recovered/claims/graph.md](../out/failure/recovered/claims/graph.md), which says: "SUPPORTED". My review of it is in [FAILURE_PREDICTION.md](../FAILURE_PREDICTION.md), which says: "My review of the recovery" (written at 04:11, after the recovery, in answer to a self-audit question), and briefly in [FRICTIONAL.md](../FRICTIONAL.md), which says: "Sitting 3".
- **From JS4:** [the JS4 PREMORTEM.md](../../js4-plan-evidence-memory/PREMORTEM.md), which says: "Shared memory will fail by a lost update". **That premortem was written by Claude Code.** This one is mine.
