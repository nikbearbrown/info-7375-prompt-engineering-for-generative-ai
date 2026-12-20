# Final Project — Predictions

**Date:** December 10, 2026  
**Author:** Swathi Baba Eswarappa

These are my predictions before implementing and testing the sponsorship matcher. I will record the actual outcomes after running the system and keep my original predictions unchanged.

An incorrect match means the system links an employer to a filing that belongs to a different legal entity.

| ID | Prediction | Confidence | Outcome | Date checked |
|---|---|---:|---|---|
| P1 | I expect at least 36 of the 40 held-out employer cases to be classified correctly. | 75% | Not met. 31 of 40 cases were classified correctly (77.5%) in HELDOUT-1 (34682bfb). | December 17, 2026 |
| P2 | I expect 1–3 incorrect matches out of the 40 held-out cases. | 70% | Met. The system made 1 incorrect legal-entity match. | December 17, 2026 |
| P3 | I expect 4–8 of the 40 held-out cases to be sent to the human gate because of employer or occupation ambiguity. | 65% | Not met. 10 cases were referred to the human gate because of model ambiguity. | December 17, 2026 |
| P4a | I expect the seeded Northstar employer pair to produce an incorrect match during the controlled failure before recovery. | 95% | Met in the SEEDED replay. FAILCASES-1 input 002 produced the incorrect Northstar match from a hand-written fixture, not the live model. The live model selected the correct entity during the smoke test (426eec77). Smoke-run record added December 18: evaluation/SMOKE-LIVE-RESULTS.md (bd5f31ea). | December 17, 2026 |
| P4b | I expect the independent check to catch the incorrect Northstar match. | 90% | Met. The independent check caught the incorrect match with SEEDED_UNEXPECTED_ENTITY. However, this check relies on synthetic expected entities. One incorrect legal-entity match passed the independent checks in HELDOUT-1 (426eec77; HELDOUT-1 results 34682bfb). | December 17, 2026 |
| P5 | I expect the keep-list test to confirm that no personal columns are present in the saved DOL extract. | 95% | Not verifiable as written. No automated test checks the saved DOL extract. The audit reported no keep-list test, but tests/test_retrieve.py checks keep-list columns on synthetic filings passed to the model. The keep-list is enforced in tools/build_slim.py, and the slim file built on December 15 contains 17 columns (16 selected columns and SOURCE_QUARTER). This does not establish that the predicted automated test passed. | December 18, 2026 |
| P6 | I expect the project to run successfully from a fresh clone on the first attempt using the README instructions. | 75% | Met for technical reproducibility. Sachin successfully cloned the repository, passed all 204 tests, reproduced the expected synthetic demo results and recorded a REFUSE decision. He requested clarification during the demo and human review, so the run was not completely unassisted. | December 18, 2026 |
| P7 | I expect the first Frictional audit to identify 0 P0 issues and 1–3 P1 issues related to documentation or verification evidence. | 60% | Not met. The first independent audit identified 1 P0, 7 P1 and 5 P2 findings. The original P0 documentation issue and the P1 conflict-blocking issue were subsequently fixed and independently verified during the re-audit. The re-audit found one new P0 issue (the outdated README test count after the fix), which was corrected in 1fa69e3b. | December 18, 2026 |
| P8 | I expect the stranger to need clarification on how to review a proposed match and record a decision at the human gate. | 65% | Met. Sachin asked which decision to select and whether every proposal needed to be reviewed. His final feedback also identified uncertainty about the Reason field and the purpose of confirming the full fingerprint. | December 18, 2026 |
