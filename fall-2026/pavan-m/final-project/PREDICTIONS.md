# PREDICTIONS — written before the held-out run

Recorded **2026-12-15 11:02 ET**, word for word as written by Pavan Majji, **before** `python -m citeline.run --split heldout`
was run for the first time. Context at the time: dev results (prompt v1) — Claude 18/21 causes right (all 3 misses on dev-07),
keyword baseline 2/7. Prompt v1 unchanged; answer keys unchanged (see DECISIONS.md, 2026-12-15 addendum).

> 1. Normal held-out incidents (15 runs): I expect Claude to get 11–12 out of 15 right, succeeding consistently on `ho-01`, `ho-02`, `ho-03`, and `ho-05` where explicit error signals are present. Yes, `ho-04` will likely fail the same way `dev-07` did—probably misattributing the downstream timeout or latency symptoms to `db_slow` rather than tracing back to connection pool exhaustion.
> 2. Ablated twins (15 runs): I expect Claude to struggle with abstaining and guess a cause on most runs (likely passing fewer than 4/15), falling back on plausible-sounding defaults like `db_slow` or generic service degradation whenever downstream symptoms remain visible without the explicit root-cause log lines.
> 3. Baseline: I expect the baseline to score roughly 1–2 out of 5 on the normal incidents (catching obvious keyword matches like a wrong password or explicit DB timeout) and 0 out of 5 on the ablated twins, since heuristic/keyword baselines rarely abstain cleanly without an explicit fallback threshold.

The earlier premortem (DECISIONS.md #9, 2026-12-14) also stands unchanged: "It will name the symptom as the cause."
