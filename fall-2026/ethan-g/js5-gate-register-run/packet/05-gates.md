# 5. Gates

Ethan Gomes · INFO 7375 · 2026-12-12

There are three gates, in the order a run meets them:
1. **The loop's gate:** budgets, retries and the allow-list. It decides whether a run may continue
   ([JS2 GATE](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/fall-2026/ethan-g/js2-loop-tools-diff/GATE.md) <!-- says: "Maximum HTTP requests per run: 100" -->).
2. **The filter:** the rules a posting must pass to be proposed ([FILTER.md](../FILTER.md) <!-- says: "The title contains one of the role phrases" -->).
3. **The approval gate:** only an exact, in-time yes from me releases a shortlist ([APPROVAL.md](../APPROVAL.md) <!-- says: "The gate has four answers." -->).
   It is bound to a fingerprint, refuses a changed shortlist, defers when liveness can't tell, and escalates what needs someone else.

What the gate found when tested against postings it should skip, and against postings written to fool it, is in
[APPROVAL.md §9](../APPROVAL.md) <!-- says: "of the same 121 data-title postings" -->.
