# Workplace classification review — Arundhati, 2026-12-11 (pasted into chat, unchanged)

**Workplace classification review**

The updated four-state classification is a significant improvement over the previous remote-only filter. Across 1,050 postings, disagreements decreased from 216 to 1.

The remaining disagreement, stripe:8352150, demonstrates a keyword-context error: the word "hybrid" describes code/no-code automation rather than the workplace arrangement.

I recommend retaining this posting as a negative evaluation case. The independent check should remain conservative, returning unknown when there is insufficient workplace evidence.

The two Notion postings should be classified as hybrid, not remote. Their suitability for a Boston-based co-op search requires a separate decision about location and attendance requirements.

**Overall verdict (pasted, unchanged):** My overall verdict: Keep the fix. The remaining error is useful evidence that your evaluation process is catching mistakes rather than hiding them.

---
Acted on (Claude, same day): stripe:8352150 kept as a negative case on the REAL record in
`tests/test_workplace.py::KnownMiss` (check must stay `unknown`; the claim's wrong `hybrid` is pinned as a known miss,
not fixed). The Boston location/attendance question is left open for an APPROVAL amendment by Arundhati.
