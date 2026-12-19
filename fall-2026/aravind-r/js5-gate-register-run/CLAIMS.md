# Claim-to-evidence graph

Each supported claim below is bounded to the saved run and check named. “Supported” never means current employer truth or human clearance. Machine-readable nodes and edges are in [graph](evidence/claim-graph.json); independent recomputation is in [check](evidence/independent-evidence-check.json).

| Claim | Status | Record and check |
|---|---|---|
| Stripe supplied 730 postings in the saved public response | Supported for this run | [raw response](evidence/runs/20261213T231816Z-js5-public-network/raw/gh-stripe.json), listing trace and source hash recomputed by Python |
| Relevance scorer rejected 722/730 = 98.90%; it kept 5 and could not tell for 3 | Supported for relevance filtering, not recall/accuracy | [scores](evidence/runs/20261213T231816Z-js5-public-network/scores.json), [metrics](evidence/final/metrics.json), Python count/fraction check; Spotify excluded |
| Constructed adversarial set skipped 6/12 = 50%, deferred 3 and produced 3 candidates | Supported for these fixtures | [inputs](evidence/adversarial-input.json), [results](evidence/adversarial-results.json); all expected outcomes match |
| All three displayed proposal items received single-posting HTTP 200 at the saved check time | Supported, time-bound | [proposal](evidence/final/proposal.json), [liveness](evidence/runs/20261213T231816Z-js5-public-network/liveness.json), Python ID correspondence |
| Mutation invalidated old approval; restored bytes passed synthetic checks | Supported for controlled failure | [record](evidence/controlled-failure/record.json); Python exit 2 then 0, JS REFUSE then synthetic APPROVE |
| Two real processes encountered a stale write and preserved gone during merge | Supported with synthetic observations | [process record](evidence/two-process-memory/record.json), two distinct PIDs and stale_rejected event |
| Final Node 20 suite passed 255/255 tests | Supported for tested cases | [final output](evidence/suite-final.txt); independent record check |
| No live model extraction ran in JS5 public run | Supported | [calls](evidence/runs/20261213T231816Z-js5-public-network/claude-calls.json), empty; rule extraction only |
| Sponsorship/authorization is established for the proposal | Unsupported; not asserted | [gate result](evidence/final/gate-result.json) escalates unknown sponsorship |
| Aravind accepted the restored synthetic proposal after reviewing the saved results in chat | Supported | [Owner recovery review](CONTROLLED-FAILURE.md) |
| Aravind limits reliance to discovery and liveness checks | Supported | [Owner decision in his own words](packet/transfer-reflection.md) |
| Live shortlist release has been approved | Unsupported; not asserted | [sign-off](SIGNOFF.md) covers recovery review only; [audit](packet/audit-note.md) records the separate Claude review |
| “Every shortlisted job will still be live tomorrow” | **Orphan removed from final report** | No future liveness observation exists; source is only a bounded point-in-time 200 check |

The orphan is a deliberately considered draft claim, not a misquotation attributed to a model. Its removal is recorded in [graph](evidence/claim-graph.json). Open links were checked for existence, containment and read access; semantic evidence checks are separate. See [link record](evidence/link-check.json).
