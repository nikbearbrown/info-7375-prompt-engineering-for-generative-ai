# 06 · Premortem

| When | Predicted failure | Triggered? | What caught it | Record |
| :--- | :--- | :--- | :--- | :--- |
| JS4, Nov 29 | Two workers lose each other's notes (lost update) | yes, Nov 29 | compare-and-swap version check | [JS4 PREMORTEM](../../js4-plan-evidence-memory/PREMORTEM.md#the-prediction) <!-- says: "I predict a lost update." --> |
| JS5, Dec 6–7 | A stale shortlist is treated as today's; the agent's own verification passes it | yes, Dec 7 04:55 UTC | expiry (P3); on today's list, fingerprint, scope and review coverage (P2, P4, P5). The content recheck (P9) found nothing to catch | [CONTROLLED_FAILURE.md](../CONTROLLED_FAILURE.md#judged-against-the-prediction) <!-- says: "wrong." --> |
| JS5, Dec 11 (my prediction) | A persona swap between gate runs is caught by nothing, and both runs come back APPROVED | yes, Dec 11 (simulated approval and clock) | nothing caught the swap itself; P10 escalated in run A only, and P9 deferred both because of a setup error | [CONTROLLED_FAILURE.md](../CONTROLLED_FAILURE.md#second-controlled-failure-my-own-prediction-reviewer-finding-4) <!-- says: "Run B came back DEFERRED" --> |
| (unpredicted) | Verify cannot recount a relisted posting, so a correct run is withheld | yes, by the world: affirm:8012584003 came back | gate P8 refused; fixed with tests first | [CONTROLLED_FAILURE.md](../CONTROLLED_FAILURE.md#an-unplanned-failure-on-the-way-and-how-it-was-caught) |

**Still predicted, not triggered:**

- A posting that is live but closed for applications. The API says 200, but the apply form is shut. Nothing here can see that ([JS4 SIGNOFF](../../js4-plan-evidence-memory/SIGNOFF.md#not-checked) <!-- says: "means the application is open" -->).
- An approval typed by someone who is not me. Nothing authenticates `--approver` ([approve.py](../agent/approve.py) <!-- says: "Nothing checks that the person typing is who --approver says" -->).
