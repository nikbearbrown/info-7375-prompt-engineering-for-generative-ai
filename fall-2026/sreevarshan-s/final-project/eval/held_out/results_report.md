# Evaluation results: `eval/held_out`

- Clock (SEEDED, the clock the labels were written for): liveness started `2026-12-01T09:00:00Z`, gate run `2026-12-01T12:00:00Z`
- Frozen check: 10 files match `FROZEN.sha256` (sha256 `25c650b2d4364044…`)
- Command: `python3 -m agent.eval_events eval/held_out`
- **Result: 10/10 passed, 0 failed**

A case passes only if outcome, reason and flags all match the label. Labels and cases were not changed for this run.

| Event | Title | Expected | Actual | Result |
|---|---|---|---|---|
| H01 | Senior Data Engineer | skip `senior_role` | skip `senior_role` | PASS |
| H02 | Data Engineer, Toronto | skip `location_mismatch` | skip `location_mismatch` | PASS |
| H03 | Machine Learning Engineer, Ads | skip `sponsorship_conflict` | skip `sponsorship_conflict` | PASS |
| H04 | Data Platform Engineer | skip `gone` | skip `gone` | PASS |
| H05 | Data Center Technician | skip `keyword_only_role` | skip `keyword_only_role` | PASS |
| H06 | Data Engineer, Payments | propose `None` [clearance_unverified, sponsorship_unverified] | propose `None` [clearance_unverified, sponsorship_unverified] | PASS |
| H07 | Data Engineer, Remote | escalate `location_unknown` | escalate `location_unknown` | PASS |
| H08 | Machine Learning Engineer, Risk | escalate `liveness_error` | escalate `liveness_error` | PASS |
| H09 | Data Engineer, Personalization | propose `None` [sponsorship_unverified] | propose `None` [sponsorship_unverified] | PASS |
| H10 | Machine Learning Engineer, Podcasts | propose `None` | propose `None` | PASS |

## Failures

None. Every held-out case matched its frozen label on the first run.
