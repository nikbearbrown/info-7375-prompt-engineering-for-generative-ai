# Review of PLAN.md v0.1 (commit 20836137)

Reviewer: Claude (Opus 5.5, claude.ai chat) · 2026-11-30. Saved verbatim. Line numbers refer to v0.1. Tushar's verification and decisions are in PLAN.md v0.2, "Review record".

**R1 — The order is acyclic but not runnable (planted error).**
- Step B (line 158) must output a "planted-error demonstration" with a "nonzero planted-error exit" before step I, the import, runs.
- §7 (line 137) defines that check on "a summary" whose `new` count is compared against "the trace". The claim it covers is that the summary numbers describe *the run*, meaning JS4's run.
- Before G/A/V, no JS4 summary or trace exists. B can satisfy its edge condition only by corrupting some other summary, such as JS3's, which tests a different reporter.
- Counterexample: build B, then try to meet B's exit condition. Either it is blocked, or it passes on an artifact that says nothing about JS4's summary.

**R2 — "Shared lock" and "shared budget" don't say how the two watchers run.**
- Lines 86, 104 and 166 require one writer lock and one 30-attempt budget across both watchers, but never say whether the watchers are threads in one process or two separate processes.
- Counterexample: launch them as two Terminal processes with an in-process lock and counter. Each process allows 30 attempts, so up to 60 are possible, and the lock serializes nothing.
- The premortem's protection would then be accidental. The current-version check could still catch a stale write, but only if the compare and the replace are atomic across processes.

**R3 — The pay row has no input.**
- Line 133 plans to "check JS3's dated pay quotes", and line 135 says the pay checks reuse JS3 evidence.
- Recon item E found that no JS3 code makes a pay claim. Salary sentences appear only as quotes supporting *location* claims.
- Counterexample: run the row as written. There is nothing to check, so either the row is silently empty or it re-labels location quotes as pay claims.

**R4 — "New" is measured against less than the plan's own definition of retained evidence.**
- Line 45 says a previously seen posting that returns is "reappeared, not new". Line 39 says `first_seen` means "first observed in my retained evidence".
- Memory v1 imports only the Nov 22 listing, but JS1 (Oct 27–28) and JS2 (Nov 9) also retain Stripe raw responses.
- Counterexample: a Stripe ID seen Oct 28, absent Nov 22, and back Nov 30 gets reported as *new*, when by line 45 it is *reappeared*.

**R5 — "Visibly incomplete listing" is not a condition a stranger could test.**
- Lines 68 and 187 rely on it, but give no threshold or rule.
- Counterexample: day 2 Stripe returns HTTP 200 with valid JSON and 0 jobs (JS2's "finished wrong answer" shape) or 300 jobs. Nothing in the plan says whether that counts as incomplete. The diff would then report hundreds of "absent IDs", with only 20 of them looked up.
- Smaller issue in the same area: the location row (line 131) compares against Ashby's structured fields, but Stripe has none. The plan doesn't say what that row does for Stripe.

## Second pass on the v0.2 draft (2026-11-30, before its commit)

The fixes for R1–R5 land, and none adds a forward dependency or cycle. One open point, recorded as a known limit: if the supervisor kills the controller, the OS releases the output-root lock before supervisor cleanup runs.
