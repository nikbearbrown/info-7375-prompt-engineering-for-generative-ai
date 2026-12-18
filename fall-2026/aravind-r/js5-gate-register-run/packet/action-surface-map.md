# Action-surface map

| Actor/component | May do | Boundary/check | Observed JS5 execution |
|---|---|---|---|
| Public-board runner | HTTPS GET listings and bounded single-posting checks | src/policy.mjs rejects other methods, credential headers, redirects and invalid path shapes; configured board tokens only in runner | Public run: Stripe 730, Spotify [] rejected by inherited edge; initial sandbox network attempt failed |
| Relevance scorer | Read source, persona and FILTER.md; emit keep/reject/cannot_tell | JS3 score specification and uncertainty intervals | 722 reject, 5 keep, 3 uncertain |
| Extractor | Return claims from posting data, no tools | Escaped posting JSON; deterministic source/meaning checks | Zero live model calls; rule extraction only |
| Shared memory | Compare-and-swap under a lock; provenance and content hash | Reject stale version; timestamp-aware merge preserves newer facts | Actual two-process synthetic-data experiment caught stale write and kept gone |
| Proposal builder | Create at most 3 exact records for review | Board/date/expiry, source IDs and hashes; does not approve | 3-item Stripe proposal; 2 kept items in overflow |
| Approval checker | Return REFUSE, DEFER, ESCALATE or APPROVE for private research | Digest, time, scope, item evidence, actor record, revocation | Live proposal ESCALATE; synthetic mutation REFUSE |
| Human owner | Inspect sources, decide reliance, issue/revoke a yes | Owner controls OS/files; no identity service exists | Aravind signed off on the recovery review only. He withholds live release pending his sponsorship check. |

No component applies, emails, messages or logs in. Displayed employer URLs are not fetch permissions. The approved action is bounded by [contract](../APPROVAL.md); authority and data rules are in [register](../REGISTER.md). This map extends JS1's distinction among chat advice, assistant drafts and agent actions; see [lineage](../prior/LINEAGE.md).
