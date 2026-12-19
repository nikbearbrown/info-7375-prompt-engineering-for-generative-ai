# Evidence index

[Claim graph](../CLAIMS.md) maps each report assertion to its support. [Python recomputation](../evidence/independent-evidence-check.json) checks saved counts, source hash, source IDs, liveness correspondence and process facts without importing JavaScript code.

| Episode | Kind and limits | Record |
|---|---|---|
| Regression before fixes | Synthetic tests; failures were expected | [red](../evidence/regressions-red.txt), [green](../evidence/regressions-green.txt) |
| Gate before implementation | Missing gate module produces red; later suite passes | [gate red](../evidence/gate-red.txt), [suite](../evidence/suite-green.txt) |
| First public attempt | Actual command, sandbox transport failures; no jobs evaluated | [report](../evidence/runs/20261213T231753Z-js5-public-no-model/REPORT.md) |
| Public network run | Actual public GETs; partial Stripe success, Spotify empty; no model calls | [report](../evidence/runs/20261213T231816Z-js5-public-network/REPORT.md), [trace](../evidence/runs/20261213T231816Z-js5-public-network/trace.jsonl) |
| Adversarial regression | Constructed, intentionally balanced to include hard skips and controls | [first results](../evidence/adversarial-first-results.json), [final results](../evidence/adversarial-results.json) |
| Controlled proposal mutation | Synthetic yes and source; independently rejected fingerprint | [record](../evidence/controlled-failure/record.json) |
| Shared-memory merge | Two actual processes, synthetic source observations | [record](../evidence/two-process-memory/record.json) |
| Owner sponsorship replay | Actual offline run by Aravind using a synthetic posting. The earlier version escalated the full sentence and the fixed version refused it. The saved GitHub hash identifies the code revision exercised. | [Owner terminal output](../evidence/sponsorship-refusal-owner-replay.json), [offline replay script](../JS5-replay-sponsorship.mjs) |
| Links and delivery | Structural/readability and archive checks, not factual certification | [links](../evidence/link-check.json), [owner sign-off](../SIGNOFF.md) |

Unexpected result retained: the first adversarial controls said “3 years of product management experience,” which JS3's bounded parser did not recognize. It deferred those cases. The second fixture uses the documented “3+ years of experience” form. No model/parser accuracy improvement is claimed from changing the fixtures. That natural-language limitation remains in the audit.

See [artifact](artifact.md), [controlled failure](../CONTROLLED-FAILURE.md), and [audit](audit-note.md). Development history records which predictions/tests preceded implementation.
