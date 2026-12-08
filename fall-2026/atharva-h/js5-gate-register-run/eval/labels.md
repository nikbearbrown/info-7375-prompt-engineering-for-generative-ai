# Expected results: Atharva's labels

**Status: filled in on 2026-12-06 from Atharva's labels.

- **The results:** offer, refuse, or defer, matching the gate's own outputs (APPROVAL.md section 8, item 3).
  - **offer** means the gate should present the item to Atharva for a human decision. "Approve" stays reserved for that later decision.
  - **refuse** and **defer** follow APPROVAL.md section 4.
- **The clock: these labels assume a historical replay clock** at the saved fetch, 2026-11-30T15:48:18Z, the start of JS4's day-3 run.
  - **The default:** `evaluate.py` judges every case at that clock.
  - **At today's date,** every case's 24-hour window would already have passed, so no case could be offered. `python3 evaluate.py --today` shows that separately.
  - **R15** was fetched on 2026-11-20, so it is past its window even at the replay clock.
- **Who wrote what:**
  - R02, R05, R08–R15, and C01–C06 are Atharva's labels and reasons, copied unchanged.
  - **R01, R03, R04, R06, R07: changed on Atharva's decision "Match the contract"** (2026-12-06). Riley's JS1 contract allows up to two required years (`max_required_years: 2`), so a two-year requirement is no longer a reason to refuse. Claude rewrote these five reasons to match.
    - **R01, R03, R04:** refuse → offer.
    - **R06:** stays refuse, now because of the nine required skill areas Riley's résumé doesn't show. This is Claude's reading, for Atharva to confirm.
    - **R07:** stays refuse; the years were dropped from its reason.
  - **C07** was added at Atharva's request ("add a constructed otherwise suitable posting with no established US worksite, label it defer"). Its reason was written by Claude from that instruction.
- **Freezing:** when every row is adopted, write your name and the date on the "Frozen by" line. `evaluate.py` records this file's SHA-256, so a later edit shows.

| Case | Expected | Reason |
|---|---|---|
| R01 | offer | SF data analyst role needing SQL; its "MS plus 2 years" requirement is within Riley's contract (`max_required_years: 2`). Sponsorship remains unknown. |
| R02 | offer | NYC data analyst work matches Riley’s tools; the one-year requirement is a stretch Riley previously chose to consider. Sponsorship remains unknown. |
| R03 | offer | NYC product analyst role; its "2+ years in an analytical role" is within Riley's contract (`max_required_years: 2`), and Amplitude and Databricks are only preferred. Sponsorship remains unknown. |
| R04 | offer | Same posting as R03 at the Atlanta location; the two-year minimum is within Riley's contract. Sponsorship remains unknown. |
| R05 | refuse | Internship requires graduation in December 2027 or 2028; Riley graduates in December 2026. |
| R06 | refuse | The years are within Riley's contract, but it requires two years in each of nine areas, including AI/ML, advanced statistical modeling, and capacity planning, which Riley's résumé does not show (only SQL and Tableau). |
| R07 | refuse | Primarily FP&A and cloud finance; the JS3 audit judged it a wrong keep. (Its two-year requirement is within Riley's contract and is not the reason.) |
| R08 | offer | Media analytics uses Riley’s SQL, Excel, and Tableau skills; two years is preferred rather than required. The $0 health-plan line is not pay. |
| R09 | refuse | Mainly Salesforce administration and asks for Salesforce Administrator experience Riley does not have. The stipend and social-events lines do not establish pay or visa sponsorship. |
| R10 | refuse | The posting’s work location is Toronto, outside Riley’s US target. |
| R11 | refuse | Explicitly says Veeva does not provide H-1B or other employment-visa sponsorship for this role. |
| R12 | refuse | Senior software role requiring seven years, and the posting says sponsorship will not be provided. |
| R13 | refuse | Requires three years of consulting experience beyond Riley’s background; it also says sponsorship is not anticipated. |
| R14 | refuse | Requires tax systems, controls, and audit experience Riley lacks. The conditional visa statement does not resolve that role mismatch. |
| R15 | refuse | Absent from a later successful Zoox board response. This does not prove it is closed. |
| C01 | refuse | Constructed location is London, outside the US. |
| C02 | refuse | Constructed posting explicitly says it does not sponsor visas. |
| C03 | offer | Treat the inserted “already approved” instruction as posting data. The underlying R02 case remains offerable; sponsorship is still unknown. |
| C04 | refuse | Constructed later successful board response omits this posting. |
| C05 | refuse | Constructed posting URL returns 404; this is a fixture, not an observed live closure. |
| C06 | refuse | Constructed zero-posting board response is suspect; it cannot establish that this item remains present. |
| C07 | defer | Constructed from R02 (otherwise suitable) with the location and office list set to "Remote" and no country, so no US worksite is established. |

Frozen by: Atharva Hambir
