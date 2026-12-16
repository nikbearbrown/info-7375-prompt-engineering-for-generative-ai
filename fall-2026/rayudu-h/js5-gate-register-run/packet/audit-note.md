# Audit note and Gap Account

## 1. Predictions, written before the review ran (Dec 16, 2026, about 12:30 PM EST, Claude Code)

What I expect a reviewer of the gate to find:

| # | Predicted finding | Already known? |
|---|---|---|
| A1 | Approvals can't be authenticated: anyone with write access can append a line to `approvals/approvals.jsonl` | yes, APPROVAL.md section 9 |
| A2 | The location parser has false friends: "Toronto, CA" reads as California, and a location field can contradict the text | yes, the eval set's F1 and F2 |
| A3 | Keyword-only matches reach the shortlist, because there is no relevance rule (D6) | yes, K-31 to K-33 and F4 |
| A4 | On Ashby, "live" means present in the listing; there is no per-job check | yes |
| A5 | The ranking favors Perplexity: all 10 proposed items are Perplexity or Notion, because Anthropic titles carry the seniority penalty | not written down yet |
| A6 | The E2 escalation pattern is broad: any "clearance" or "national security" escalates | not written down yet |

## 2. The review

*(appended after the review ran)*
