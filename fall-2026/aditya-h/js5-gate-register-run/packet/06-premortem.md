# 6. Premortem

- **JS4's premortem**, written before any code: two workers would [lose an update](../../js4-plan-evidence-memory/PREMORTEM.md) <!--says: lost update-->. It was triggered on purpose, and compare-and-swap kept both changes.
- **JS5's controlled failure**, predicted before the run: [a stale shortlist would contain postings that are dead today](../CONTROLLED-FAILURE.md) <!--says: dead today-->.
  - **Attempt 1:** 7 items, all still live, so the prediction wasn't triggered.
  - **Attempt 2:** the full Dec 6 shortlist, 65 items. **6 were dead**. All 7 batches were refused, because each test approval failed on channel `test`; the dead-posting reason **also** fired in 4 of them, so it never decided an outcome alone (audit finding 4).
