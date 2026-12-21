# Rate sources: every row of `rate_table.csv`, checked against its official source

Re-checked by Claude Code on **Dec 19, 2026**, at Hemanth's request ("yes re-check all 8 prices first"). Each value below was read from the source, not computed. All 8 match the table.

| Zone | Period | Table | Source and the exact row quoted | Match |
|---|---|---|---|---|
| National Grid (Massachusetts Electric) | Feb 1 – Jul 31, 2026 | $0.15372 | `sources/national-grid-MDPU-1-26-F.pdf` (M.D.P.U. No. 1-26-F, effective May 1, 2026, Sheet 5): Residential (R-1, R-2) "Total Billed Basic Service Rate $0.15372", Fixed Price Option | ✓ |
| National Grid | Jul 1 – Jul 31, 2026 | $0.15372 | `sources/national-grid-MDPU-1-26-G.pdf` (M.D.P.U. No. 1-26-G, cancels 1-26-F; effective Jul 1, 2026, issued May 21, 2026; fetched from nationalgridus.com/media/pdfs/billing-payments/electric-rates/ma/2026/0726meco.pdf): Residential "Total Billed Basic Service Rate $0.15372" (Base $0.14751 + Admin $0.00621 + Smart Grid $0.00000), last change 2/1/26. G changed delivery rates only | ✓ |
| National Grid | Aug 1, 2026 – Jan 31, 2027 | $0.17185 | `sources/national-grid-MDPU-1-26-H.pdf` (M.D.P.U. No. 1-26-H, cancels 1-26-G, effective Aug 1, 2026): Residential "Total Billed Basic Service Rate $0.17185" | ✓ |
| Eversource East (NSTAR) | Feb 1 – Jul 31, 2026 | $0.15629 | eversource.com/residential/account-billing/manage-bill/about-your-bill/rates-tariffs/electric-supply-rates/ema, Fixed Rate, "Residential Customers, Rates R1, R2, R3, R4, R1HP, R2HP": "February 1, 2026 through July 31, 2026 - $0.15629" | ✓ |
| Eversource East | Aug 1, 2026 – Jan 31, 2027 | $0.17323 | same page: "August 1, 2026 through January 31, 2027 - $0.17323". Also matches the Energy Switch MA screenshot for zip 02115 (Boston, Eversource), captured Nov 23, 2026: "Basic Service 17.323 ¢/kWh" | ✓ |
| Eversource West (WMECO) | Feb 1 – Jul 31, 2026 | $0.13683 | eversource.com/.../electric-supply-rates/wma: "February 1, 2026 through July 31, 2026 - $0.13683" | ✓ |
| Eversource West | Aug 1, 2026 – Jan 31, 2027 | $0.15934 | same page: "August 1, 2026 through January 31, 2027 - $0.15934" | ✓ |
| Unitil (Fitchburg Gas and Electric) | Feb 1 – Jul 31, 2026 | $0.16247 | `sources/unitil-schedule-SR-2026-11-01.pdf` (Summary of Electric Service Rates, Schedule SR, R1 Standard Residential, effective Nov 1, 2026; fetched from unitil.com/rates/resident-massachusetts-electric), Fixed Basic Service Charge: "February 1, 2026 - July 31, 2026 All kWh @ $0.16247 per kWh" | ✓ |
| Unitil | Aug 1, 2026 – Jan 31, 2027 | $0.18921 | same sheet: "August 1, 2026 - January 31, 2027 All kWh @ $0.18921 per kWh" | ✓ |

## Notes

- **Fixed, not variable.** Fair Rate compares against each utility's **fixed** basic service price. Unitil's sheet also lists a monthly *variable* price (for example $0.31010 from Jan 1, 2027). That is a different option and isn't used.
- **The Eversource pages name the region only in their address** (`/ema` and `/wma`), not in the page text. East is independently confirmed by the Energy Switch screenshot; West differs from East, so they're not the same page.
- **The sources' own caveats:** Eversource: "Final Basic Service rates are subject to change and await final regulatory approval." Unitil: the fixed and variable rates may change if projected wholesale costs move more than 20 percent.
- **What the evaluation can't catch:** the synthetic test bills use this same table, so a wrong price would never show up as a wrong answer there. This source check is the only guard.
