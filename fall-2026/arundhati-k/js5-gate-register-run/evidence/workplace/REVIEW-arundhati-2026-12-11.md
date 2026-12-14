# Workplace classification review — Arundhati, 2026-12-11 (pasted into chat, unchanged)

**Workplace classification review**

The updated four-state classification is a significant improvement over the previous remote-only filter. Across 1,050 postings, disagreements decreased from 216 to 1.

The remaining disagreement, stripe:8352150, demonstrates a keyword-context error: the word "hybrid" describes code/no-code automation rather than the workplace arrangement.

I recommend retaining this posting as a negative evaluation case. The independent check should remain conservative, returning unknown when there is insufficient workplace evidence.

The two Notion postings should be classified as hybrid, not remote. Their suitability for the persona's (Rohan's) Boston-based co-op search requires a separate decision about location and attendance requirements.

**Overall verdict (pasted, unchanged):** My overall verdict: Keep the fix. The remaining error is useful evidence that your evaluation process is catching mistakes rather than hiding them.

---
Acted on (Claude, same day): stripe:8352150 kept as a negative case on the REAL record in
`tests/test_workplace.py::KnownMiss` (check must stay `unknown`; the claim's wrong `hybrid` is pinned as a known miss,
not fixed). The persona's Boston location/attendance question is left open for an APPROVAL amendment by Arundhati.

## Finding from Arundhati's browser check (2026-12-11 2:47 PM ET; facts compiled by Claude)

`stripe:8039548` on stripe.com shows "Remote locations: Remote in Canada, Remote in United States" and offices
Toronto, Chicago, New York, Seattle, South San Francisco. The Greenhouse API record the agent reads has only
`location: "US"`, `offices: ["US"]`, no metadata. Claim and check both say **unknown** — conservative, not wrong, but
the remote option is invisible from the allow-listed API. A data-source limit, not a classifier bug (Gap Account item).

**Arundhati's recommendation on the discrepancy (pasted, unchanged):**

If the live page shows:

* Remote in Canada
* Remote in United States

But the board API only returns US, then both the classifier and its independent check are working from incomplete information.
My recommendation: classify this as an evidence-source limitation, not simply a classifier bug.
The Gap Account should explain that an API-only check cannot verify information the API does not expose.

**Arundhati's instruction (pasted, unchanged):** One important distinction: Don't change the classifier to infer remote eligibility from incomplete API evidence. That would make the system less conservative. If you later add live-page evidence as an approved source, evaluate that as a separate enhancement with its own tests and source controls.

Acted on: classifier unchanged; stripe:8039548 stays `unknown`. Live-page evidence is not on the allow-list (stripe.com is not an allowed host) and is not added.

> 2026-12-11: "a Boston-based co-op search" reworded to the persona after review finding F7 (Arundhati's choice).
