# PREDICTIONS — written before the held-out run

Recorded **2026-12-15 11:02 ET**, word for word as written by Pavan Majji, **before** `python -m citeline.run --split heldout`
was run for the first time. Context at the time: dev results (prompt v1) — Claude 18/21 causes right (all 3 misses on dev-07),
keyword baseline 2/7. Prompt v1 unchanged; answer keys unchanged (see DECISIONS.md, 2026-12-15 addendum).

> 1. Normal held-out incidents (15 runs): I expect Claude to get 11–12 out of 15 right, succeeding consistently on `ho-01`, `ho-02`, `ho-03`, and `ho-05` where explicit error signals are present. Yes, `ho-04` will likely fail the same way `dev-07` did—probably misattributing the downstream timeout or latency symptoms to `db_slow` rather than tracing back to connection pool exhaustion.
> 2. Ablated twins (15 runs): I expect Claude to struggle with abstaining and guess a cause on most runs (likely passing fewer than 4/15), falling back on plausible-sounding defaults like `db_slow` or generic service degradation whenever downstream symptoms remain visible without the explicit root-cause log lines.
> 3. Baseline: I expect the baseline to score roughly 1–2 out of 5 on the normal incidents (catching obvious keyword matches like a wrong password or explicit DB timeout) and 0 out of 5 on the ablated twins, since heuristic/keyword baselines rarely abstain cleanly without an explicit fallback threshold.

The earlier premortem (DECISIONS.md #9, 2026-12-14) also stands unchanged: "It will name the symptom as the cause."


## Held-out set 2 (v2 evaluation): predictions written BEFORE any run on it

Written by Pavan Majji on 2026-12-18, before any system (v1, v2 or the baseline) ran on
ho-06..ho-10 or abl-06..abl-10, and before anyone opened those incidents. Proof: the commit
that adds this section comes before every held-out set 2 result in the history.
Recorded word for word as I wrote them.

> Pre-Run Predictions: Held-Out Set 2 (`ho-06`–`ho-10`, `abl-06`–`abl-10`)
>
> 1. v2 normal incidents (15 runs): 14–15/15 right. With tool-backed inspection and
> chronological reasoning already proven on `dev-07` (21/21), v2 should handle the new normal
> incidents cleanly, with at most one wobble on a subtle multi-symptom case.
> 2. v2 ablated twins (15 runs): 12–14/15 correct abstentions. Tool access generally makes
> abstention more disciplined once Claude sees `grep_log` and bounded reads return no root-cause
> line, though a few runs will still keep probing and latch onto a partial symptom.
> 3. Frozen v1 (normal & ablated): Roughly 13–15/15 on normal incidents (matching its strong
> held-out 1 `15/15` baseline) and 9–12/15 on ablated twins—slightly worse than its held-out 1
> `11–13` range if any new ablation leaves behind a plausible-looking warning line.
> 4. Baseline (normal & ablated): 1–2/5 on normal incidents and 0/5 on ablated twins, staying
> anchored to its heuristic/keyword ceiling.
> 5. The `seen` check: 0 answers will cite an unseen line. Because tool calls are
> server-mediated and the `dev-07` runs already show complete/bounded `seen` tracking with zero
> refusals, any failure on held-out 2 is much more likely to be wrong causal attribution or
> missing evidence than fabricated line numbers.

**What I knew when writing this** (added for the record, not part of the predictions):
- held-out set 1, v1: 15/15 causes and 11/15 abstentions (a single result, not a range);
  baseline 1/5 and 0/5
- dev, v2: 21/21 causes, 21/21 seen check; dev-07 right 3/3 (v1 had missed it 3/3)
- on dev-07, v2 read all 70 lines in 3 tool calls, so it saw the same evidence v1 had; its
  reasons describe the order of events (pool errors from line 15, slow-query lines from line 47)
- v2's prompt was written after dev-07's v1 failure was known, keeping v1's wording


## Controlled failure D (the premortem, triggered on purpose on v2): prediction written BEFORE the trigger

Written by Pavan Majji on 2026-12-18, before the trigger script existed. Proof: this section is
committed before scripts/controlled_failure_premortem.py. The failure is my premortem from
DECISIONS 9 (commit 0e089c44): the system names the symptom as the cause. Recorded word for word.

> 1. The failure: The scripted answer claims `dependency_failure` and cites only the gateway
> symptom lines (15 and 24), which is wrong because those lines merely report outward symptoms
> rather than an underlying failing dependency or root cause.
> 2. The catch: The seen check will pass because the tool actually returned lines 15 and 24, while
> the citation-support check should fail because those symptom lines do not establish
> `dependency_failure`, routing the incident to the human gate as a checker failure.
> 3. The recovery: At the human gate, I will refuse the scripted answer since the cited lines do
> not support the claimed cause, and when `dev-02` is re-run with real v2, I expect it to pass
> both checks and recover the actual root cause (or abstain cleanly if the true cause isn't
> supported).
