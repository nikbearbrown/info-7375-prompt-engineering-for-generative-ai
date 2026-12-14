# Churn figures behind the 7-day expiry (APPROVAL.md §4)

**The claim (APPROVAL.md §4):** on the verified-complete Databricks board, posting churn was:
- 75 of 902 absent after 11 days (2026-10-30 → 2026-11-10);
- 211 of 920 absent after about 26 days (2026-11-10 → 2026-12-06).

Both are about 0.75–0.9 % a day.

**What supports it, and where:**

| Figure | Supported by | Recompute |
|---|---|---|
| 75 of 902 (Oct 30 → Nov 10); also 827 in both, 93 first observed | [`js4_DIFF.md`](js4_DIFF.md): JS4's two-date diff, copied unchanged from `936294af:fall-2026/aditya-r/js4-plan-evidence-memory/out/diff/DIFF.md`. It was recomputed by JS4's verifier from the raw captures. **And** the id sets in [`databricks_ids.json`](databricks_ids.json) | `python3 scripts/check_claims.py` → `churn_rates` |
| 211 of 920 (Nov 10 → Dec 6) | **not** in DIFF.md. The original §4 link implied it was (corrected 2026-12-10). It comes from the Nov 10 id set in `databricks_ids.json` and the in-folder Dec 6 capture `raw/live/20261206T205449Z_live_W-GH_greenhouse_databricks.json.gz` (845 jobs) | same |
| 0.75–0.9 % a day | 75/902 over 11.07 days = 0.75 %; 211/920 over 25.9 days = 0.88 % | same |

**Why ids only:** Aditya decided (R1, 2026-12-10) to ask course staff before any new public republication of raw captures. The two older captures are therefore represented here by their posting ids and their capture-time sha256 alone, not by their content.

**Limit:** one board (Databricks), two intervals. Figma and Notion churn were not measured.
