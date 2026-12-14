# 07 · Evidence from the supervised run

**JS5 excluded two of the four leads that survived the earlier filter and were still present on November 29.** Both excluded postings explicitly ruled out sponsorship. The [two cards I reviewed](ARTIFACT.md) both had unresolved sponsorship.

## C1–C2 · Where the skips came from

|Population|Earlier rejects|Absent keeps|Sponsorship conflicts|Queued|Skipped|
|---|---:|---:|---:|---:|---:|
|Present on November 29|179|0|2|2|181/183 (98.91%)|
|Entire historical snapshot|238|1|2|2|241/243 (99.18%)|

The [run report](runs/probes/2026-12-13T04-04-47Z/report.json) counts each row once. Of the 60 absent records, 59 were already rejects. The remaining one, Klaviyo 7855793003, disappeared from the listing. Its closure remains unverified. The earlier filter alone cleared the 50% threshold, so the high skip rate tells me little about the new rules.

## C3 · What fooled the screen

The six [synthetic cases](EVALUATION.md) all entered as stipulated keeps. S1, S2 and S3 were skipped for closure, location and sponsorship. S5 correctly queued. Two false positives brought agreement with the [expected labels](seeded_review.json) to **4/6**.

- S4 had the same visible fields as S5 apart from its ID. Only its hidden description revealed sales duties.
- S6 showed US remote. The Colorado-only restriction disappeared when the description was omitted.

The gate skipped 3/6. The other three exceeded the two-card budget. This was a screening run, so the report records overflow without an actual owner decision. All six mechanical predictions held, including both predicted mistakes. These probes measure the limits of the [projected fields](seeded.jsonl). They do not evaluate the original JS3 filter.

## C4–C7 · What the failure demonstrated

The [prediction](PREMORTEM.md) called for changing A07's title while retaining its ID. In the [December 12 simulation](runs/f1/2026-12-13T03-58-09Z/report.json), the altered card failed before a console prompt. Supplying the old digest in a separate simulated trial exposed two failures. The fingerprint and the source title both disagreed. With the altered digest, only the source mismatch remained. The [independent reader](js5_independent.py) still caught it.

The [rebuild](runs/f1/2026-12-13T03-58-09Z/rebuilt_proposal.json) matched the clean proposal byte for byte. Compared with the [earlier run](runs/f1/2026-12-13T03-18-30Z/rebuilt_proposal.json), only the policy hash changed after wording revisions. The run report preserved the pending state at rebuild time. My [later review](runs/f1/2026-12-13T03-58-09Z/RECOVERY_REVIEW.md) covers the second fingerprint. The private log corroborates that decision locally. The public packet alone cannot authenticate the operator.

## Claim graph and limits

Each row in [CLAIMS.csv](CLAIMS.csv) connects one claim to records and a check. The [verification instructions](README.md) distinguish packet checks from full-source checks. C8–C10 cover test history, reproducibility and the window. The [audit](AUDIT.md) compares the original predictions with the reviewer’s findings. C11–C14 cover the post-review checks, chronology, review scope and my decision.

**U1 · Removed during AI-assisted drafting.** “The two shortlisted jobs are still open.” The only status available was present_at_fetch on November 29. The supported statement is that both appeared in that saved listing. No current availability check ran. No saved draft contains this sentence, so the row records a claim I excluded, not a diff that proves its removal.
