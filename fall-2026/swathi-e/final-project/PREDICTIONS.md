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
| P4a | I expect the seeded Northstar employer pair to produce an incorrect match during the controlled failure before recovery. | 95% | The live smoke test selected the correct Northstar entity. The incorrect match is deliberately included in the SEEDED fixture. Controlled failure demonstration pending. | December 17, 2026 (partial) |
| P4b | I expect the independent check to catch the incorrect Northstar match. | 90% | | |
| P5 | I expect the keep-list test to confirm that no personal columns are present in the saved DOL extract. | 95% | | |
| P6 | I expect the project to run successfully from a fresh clone on the first attempt using the README instructions. | 75% | | |
| P7 | I expect the first Frictional audit to identify 0 P0 issues and 1–3 P1 issues related to documentation or verification evidence. | 60% | | |
| P8 | I expect the stranger to need clarification on how to review a proposed match and record a decision at the human gate. | 65% | | |
