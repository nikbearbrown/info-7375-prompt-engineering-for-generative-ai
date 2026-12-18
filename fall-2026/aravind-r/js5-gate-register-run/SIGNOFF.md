# Sign-off — Job-Search Agent 5

**Checked.** Aravind reviewed the saved title mutation and restoration in chat, ran the sponsorship replay and reproduced the earlier escalation and final refusal, and compared the premortem and plan side by side to confirm that the premortem specified the title trigger. Codex ran the proposal gate, stale merge and sponsorship regression tests, the controlled failure, the two-process stale-write exercise and the evidence recomputation. [Owner judgments](packet/audit-note.md) · [Owner terminal output](evidence/sponsorship-refusal-owner-replay.json) · [Evidence and commands](packet/evidence.md)

**How.** Aravind’s two direct checks were the sponsorship example and document comparison. He reviewed the saved recovery result in chat. Codex wrote and ran the automated suite and the independent Python recomputation. Claude reviewed the earlier 250-test ZIP and reported its observations to Aravind. [Frictional](FRICTIONAL.md)

**Cleared by.** Aravind accepted the restored synthetic proposal under its original valid approval. The updated live result lists sponsorship uncertainty for each of the three Stripe postings and returns ESCALATE. Aravind will use the agent for discovery and liveness checks. He will verify sponsorship himself and decide which jobs to pursue. [Controlled failure](CONTROLLED-FAILURE.md) · [Live gate result](evidence/final/reviewed-gate-result.json)

**Not checked.**

1. Employer confirmation of sponsorship for any shortlisted job.
2. Availability of the postings beyond the recorded liveness checks.
3. Search recall against a fresh, manually labeled set.
4. Generalization of the sponsorship parser to new employers and wording.
5. Sponsorship and pay verification against a new live model extraction.

**Not claiming.** The packet establishes the observed behavior for the saved public run and synthetic exercises. Claims about verified employer sponsorship, identity authentication and real-world release are outside the sign-off.

**Signed or withheld.** Aravind Ravi signed off on the synthetic recovery review only on December 13, 2026. He withheld release of the live shortlist until he verifies sponsorship himself. [Owner’s decision](packet/transfer-reflection.md)
