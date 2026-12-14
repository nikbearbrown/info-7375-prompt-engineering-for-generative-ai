# 8. Artifact: the run report (2026-12-13)

Every number below is a claim traced in [CLAIMS.md](../CLAIMS.md) <!--says: Claim-to-evidence graph--> and recomputed from its record. 12 are supported, 1 is by construction, and 1 orphan was removed.

## Gate v1 (before the audit)
- **C1, C2:** the live run (19:24 EST) evaluated **253** postings new since Dec 6 and **skipped 97.6%**. **All** of those skips came from the filter; the gate's triage refused 0 (audit finding 8).
- **C3:** it proposed **6**, of which **2** were escalated.
- **C4:** evaluation set v1 skipped **23/23**. The audit judged this too easy (finding 2), because rows were selected by the same rules that judge them.
- **C5:** Aditya approved **5** and deferred **1**. Aditya approved #6 although it was escalated, and gate v1 allowed it (finding 1).
- **C6:** every acted-on posting was in the **fresh listing** at act time (recomputed from that listing).
- **C7 (by construction):** nothing was sent anywhere. The agent has no code path that can send.
- **C8, C9:** controlled failure. Attempt 1 found **0** dead postings; attempt 2 found **6 dead of 65**.
- **C10:** changing one posting's title voids the real approval.

## After the audit (gate v2)
- **C4b:** evaluation set v2 evaluated **28**. The **23/23** expected skips still pass, and **5 real Anthropic PM postings** that gate v1's triage passed as a sponsorship "yes" are now escalated as **conditional**.
- **C12, C13:** the recovery proposal from a fresh collection (19:37) had **6** items, **all escalated**. Aditya refused 1, deferred 1 and escalated 4, so the gate approved **nothing**, and **nothing was acted on**.

**Removed:** "the agent is right about 95% of the time" had no record ([orphan](../CLAIMS.md) <!--says: orphan claim-->).

**Not fixed:** the gate trusts the triage stored in a proposal and doesn't re-triage at act time ([APPROVAL change log](../APPROVAL.md) <!--says: Still not fixed-->).
