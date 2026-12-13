# 08 Artifact

Part of the Chapter 15 packet (Job-Search Agent 5, Deepak Kumaran T S). Written by Claude Code (claude-opus-5-5), 2026-12-13, from committed files. Every link carries a quoted phrase, and scripts/link_check.py opened each target and found that phrase there (result in packet/LINKS.md). A pass shows the phrase is at the target. It does not by itself show that the sentence beside the link is true.

**The artifact** is the day-3 shortlist I approved: [proposal](../proposals/20261213T205808Z-v1.json) "Machine Learning Engineer, Transaction Risk".
- greenhouse:stripe:8187574, Machine Learning Engineer, Transaction Risk, Seattle and New York City;
- greenhouse:stripe:8243617, Machine Learning Engineer, Radar, Seattle;
- lever:palantir:636fc05c-d348-4a06-be51-597cb9e07488, Forward Deployed AI Engineer, New York, NY.

**Its state now.** After the SEEDED closure, the recovery proposal holds 2 items and waits for a fresh decision: [recovery](../CONTROLLED_FAILURE.md#recovery) "The new proposal waits for a fresh decision from me". My approval was for the 3-item version only. The recovery steps themselves were reviewed and accepted: [Reviewed by](../CONTROLLED_FAILURE.md#reviewed-by) "I accept this recovery because the closed item has been removed". The dropped posting, greenhouse:stripe:8243617, is in fact still live.
- Later, at 22:09:02Z, the 3-item proposal I approved passed a real pre-action check, with fresh lookups taken after my approval: [pre-action check](../proposals/20261213T205808Z-v1/gate-pre-action-fresh.json) "approved by Deepak Kumaran T S at 2026-12-13T21:01:57Z".
- So, as of that check, the approved shortlist is all 3 postings, and the closure stays a SEEDED event.

**How to reproduce the checks.** Run these from this folder:
- `python3 scripts/claims_check.py REPORT.md`
- `python3 scripts/link_check.py`
- `python3 scripts/email_scan.py`
- `.venv/bin/python scripts/mutation_check.py`
