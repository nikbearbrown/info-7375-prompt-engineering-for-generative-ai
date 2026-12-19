# Three Audit Predictions — JSA5

These are my three predictions about what a fresh, independent reviewer may find. They are predictions, not conclusions. The reviewer should assess the evidence independently.

### Prediction 1 — The original controlled failure did not block approval

I predict the reviewer will find that the original pre-registered controlled-failure experiment did not produce the expected approval block. The stale Ramp posting remained eligible but was placed in `NOT REVIEWED`, rather than appearing in the proposal. Although the independent checker flagged the posting as missing, the overall verification outcome remained `ok` because liveness was evaluated against proposal postings. The gate therefore allowed approval.

I expect the reviewer may identify this as a gap between the intended failure prediction and the actual behavior. The later isolated-trigger experiment demonstrated that a stale posting included in a proposal could be detected and refused, but it does not change the outcome of the original experiment.

### Prediction 2 — Per-posting refusal decisions may not be visible in the status summary

I predict the reviewer will find a visibility gap between the decision log and the user-facing status output. The per-posting human `REFUSE` decision is recorded in `decisions.jsonl`, but the status summary may not surface that decision clearly. This could make it harder for a human operator to understand the complete decision state from the status command alone.

I expect the reviewer to distinguish between a decision being correctly recorded in the underlying evidence and that decision being sufficiently visible to the operator.

### Prediction 3 — Approval does not establish that every proposed job is suitable

I predict the reviewer will find that a valid human approval confirms authorization for an exact proposal fingerprint, but does not guarantee that every posting is suitable for the user's circumstances.

In particular, the approved proposal contains postings with C4 experience contradictions and C5 sponsorship status of `UNKNOWN`. These conditions may remain present in an approved proposal. Sponsorship silence being classified as `UNKNOWN` is not itself proof of sponsorship eligibility.

I expect the reviewer to assess whether the approval interface and evidence make these limitations sufficiently clear, rather than treating approval as a guarantee of job suitability.
