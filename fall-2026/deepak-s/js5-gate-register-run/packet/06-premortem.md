# 06 Premortem

Part of the Chapter 15 packet (Job-Search Agent 5, Deepak Kumaran T S). Written by Claude Code (claude-opus-5-5), 2026-12-13, from committed files. Every link carries a quoted phrase, and scripts/link_check.py opened each target and found that phrase there (result in packet/LINKS.md). A pass shows the phrase is at the target. It does not by itself show that the sentence beside the link is true.

**JS5's premortem** is the Prediction section of [CONTROLLED_FAILURE.md](../CONTROLLED_FAILURE.md#prediction) "A posting on an approved shortlist is closed by the employer between my approval and the action".
- It was committed before any gate code and before the trigger (commit be66970).
- It came true as predicted: [Caught by](../CONTROLLED_FAILURE.md#caught-by) "this matches the expected observation word for word".
- That match is weaker than it sounds. The gate's reason text was written after the prediction and copied from it, and the closure was SEEDED by replacing one network response. [Notes after the review](../CONTROLLED_FAILURE.md#notes-added-after-the-review-finding-f3) "It is not an independent confirmation of the reason text".

**JS4's premortem** came before its trigger too: [JS4 premortem](../evidence/workers/premortem.md) "written before the failure was triggered".

**Failures I can still name that were not triggered:**
- an endpoint that answers 200 for a closed posting;
- an Ashby posting checked only by list membership;
- the 86 JS4 gone-candidates left unverified by the lookup budget ([JS4 liveness](../runs/20261206T190004Z/js4/liveness.json) "unverified (budget)").
