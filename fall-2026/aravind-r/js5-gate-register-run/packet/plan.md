# Plan — before implementation and execution

2026-12-13, Codex-authored proposal; historical pre-run plan. Claude reviewed the completed packet on December 13.

1. Preserve selected JS4 source, tests, public seeds and fictional persona under prior/js4; document inherited JS1–JS3 lineage. Read-only archive source; local writes only.
2. Write [approval contract](../APPROVAL.md) and this plan before gate code. Commit the prediction before triggering it.
3. Add regression tests for stale same-posting merges and sponsorship meaning before active fixes. Keep failing and passing outputs.
4. Implement proposal gate, conservative sponsorship checker and timestamp-aware memory repair. No network or messaging in the gate.
5. Run adversarial synthetic evaluation and the existing JS4 pipeline with zero Claude calls. Live public GETs only through inherited allow-list; no identical retries. Save raw evidence and all failure states.
6. Create a proposal and deliberately mutate one posting after a synthetic yes. An independent Python checker must reject the digest. Restore the original in a separate artifact, rerun checks and withhold real approval for owner review.
7. Recompute counts, build claim-to-evidence graph, open linked local targets, audit code and packet, produce sanitized ZIP and delivery checklist.

Dependencies: 1 → 2 → 3 → 4 → 5 → 6 → 7. Each edge requires saved files and a successful check, not a verbal summary. Step 3 may fail as predicted; its red output is the condition to begin the fix. Stop on malformed data, failed integrity, exhausted request/time budgets or untrusted scope. No identical retry on failure. Owner alone changes budgets or approves. JS4 budget/config remain inherited; JS5 adds max 3 review items, max 24h expiry/check age. Long queues defer; unknown sponsorship escalates.

Expected review counterexample, recorded before the run: a digest-only approval can remain superficially plausible after one posting's salary changes. Independent checker must reject it. Another boundary: a correctly copied sentence can still deny the sponsorship a model claims it supports. Test both positive and negative meanings.

This is acyclic; runnable status will be established by actual commands in evidence, not inferred from this graph. See [gates](gates.md) and [premortem](premortem.md).

**Post-run note.** The salary example above and the title actually changed differ. The fingerprint check caught the title edit. [Failure record](../CONTROLLED-FAILURE.md).
