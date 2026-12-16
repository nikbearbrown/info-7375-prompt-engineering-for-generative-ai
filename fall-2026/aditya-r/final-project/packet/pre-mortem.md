# 6. Pre-mortem

Status: pre-build skeleton, 2026-12-16. **The dated predictions are Aditya's** and must be committed
before the build. Claude (Opus 5.5) listed candidate failure modes as prompts. They are not
predictions. Links: [brief](brief.md) · [plan](plan.md) · [gates](gates.md) · predictions:
`PREDICTIONS.md` at the project root (not created yet; it is added with the first real prediction).

## PM-1 — Lead entry: the forced summary omission (Aditya)

History (recorded): in October Aditya predicted a constrained summary would drop the tumble in at
least 3 of 5 trials. It dropped it in 0 of 5
([replay RESULTS](../../final-project-film/replay/RESULTS.md)). Because omission never happened on
its own, Film 2 committed to forcing it.

| Field | Value |
|---|---|
| Date written | **OPEN (Aditya)** |
| Prediction (what each mechanism will do with a summary that omits "just a little tumble" from an unchanged raw record) | **OPEN (Aditya)** |
| Detection (which check should catch it, and why it is independent of the summary) | **OPEN (Aditya)** |
| Containment (what must not happen while it is undetected) | **OPEN (Aditya)** |
| Recovery criteria | **OPEN (Aditya)** |
| Owner | **OPEN (Aditya)** |
| Residual risk | **OPEN (Aditya)** |

## Other failure modes to predict or reject (candidate prompts from Claude, not predictions)

Each needs Aditya's prediction, detection, owner and residual risk, or a reason to leave it out.

| ID | Candidate | Why it fits this project |
|---|---|---|
| PM-2 | Stale approval executed after the evidence or action changed | the core H4/H5 risk |
| PM-3 | Negation or other-speaker fall attributed to the client | the professor's acceptance check |
| PM-4 | Unfamiliar wording missed ("took a spill", "my legs gave out") | a known weakness of keyword lists, possibly of the model too |
| PM-5 | Meaning drift: a matching quote certifies a wrong paraphrase (the daughter case) | the October finding |
| PM-6 | Transcript text acting as an instruction (injection) | transcript is data |
| PM-7 | Duplicate or replayed execution | H5 |
| PM-8 | Misleading success: the demo looks right while a component failed and a rule rescued it | professor wants failures reported even when rescued |
| PM-9 | Held-out contamination (overlap with training families) | the evaluation's credibility |
