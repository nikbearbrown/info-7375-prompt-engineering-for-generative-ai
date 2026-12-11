Recovery review
11 December 2026
What my four checks showed

1. The lookup plan named Databricks posting `8546367002` and its Greenhouse URL.
2. The trace recorded a request to that same URL.
3. The first 160 bytes of the decompressed response showed a posting URL ending in `gh_jid=8324875002`.
4. The search for `"id":8546367002` in that response returned `0`.

That matched my prediction. The planted trace reported HTTP 200 and marked the posting `open`. The SHA-256 also matched the saved bytes. The independent checker read the actual `id`, found `8324875002`, and flagged one unsupported `open` claim. I kept `P-PLANTED-2026-12-11-1` on hold. Its gate receipt shows `DEFERRED`.
What I checked before approving
In `failure/planted/proposals/P-PLANTED-2026-12-11-2.md`, I checked that the proposal covered one posting and pointed to its genuine R5 response. The request and the saved JSON both named `8546367002`. The lookup returned HTTP 200 at 11:27:45 a.m. ET, and the independent check passed all eight R5 records. The proposal listed United States as the location and showed no sponsorship wording for this role.
The rebuilt proposal’s SHA-256 fingerprint was `e7c7be6e398ec261adc3244668df399bef8476f4e95db11112daa1b564cb775d`.
My decision
I approved the rebuilt proposal for manual review under `D-PLANTED-2026-12-11-2` at 4:24:17 p.m. ET. The saved response supported the liveness claim for the exact posting and was within the six-hour review window. I explicitly acknowledged that sponsorship remained unknown. The gate recorded `APPROVED` against the new fingerprint and wrote the review list under `failure/planted/approved/`.
Evidence in `evidence/failure/2026-12-11-trigger.txt`, `evidence/failure/2026-12-11-rebuild.txt`, and `evidence/failure/2026-12-11-recovery-decision-as-pasted.txt`.
