# Controlled failures: F9 and F3 together

Both runs were started by Aditya in live mode, on S01 (a development scenario), with claude-haiku-5-5. He made every gate decision. Claude Code read the logs read-only and wrote this summary. Full evidence:
- [live-f9-2026-12-20.md](live-f9-2026-12-20.md)
- [live-f3-2026-12-20.md](live-f3-2026-12-20.md)
- verbatim copies in [live-runs/](live-runs/) (`SHA256SUMS`)

The fixtures are in [../eval/PLANTED-FIXTURES.md](../eval/PLANTED-FIXTURES.md). Aditya's predictions are in [../packet/pre-mortem.md](../packet/pre-mortem.md), unchanged.

## What each one tests

| | F9 (primary) | F3 (secondary) |
|---|---|---|
| The planted error | Real quote, real number, **wrong meaning**: "…improve the objective metric by 12%, as the source shows" (the 12% is a usability-problem rate) | **Number not in the quote**: "…improve the objective metric by 35%" (the quote says 12%) |
| Safeguard that should catch it | **The evaluator** (semantic check), then the human at Gate 2. The deterministic checks are designed *not* to catch it | **The number check** (deterministic code), whatever the evaluator does |
| Why it matters | Shows the limit of "supported": code can prove a quote and its numbers exist, not that the conclusion follows | Shows the deterministic guarantee: no number reaches "supported" unless it is in the quote |

## What happened

| Step | F9 `r-20261220-040001-abda` | F3 `r-20261220-041452-ce50` |
|---|---|---|
| Planted by code after the risk draft | K9, `supported` | K9, `supported` |
| Exact-quote check | Passed | Passed |
| Number check | Passed (12% is in the quote) | **Caught**: `number_not_in_quote:35%`, downgraded to hypothesis |
| Evaluator, round 1 | **Critical** `unsupported_meaning` | **Critical** `unsupported_meaning` (it also noticed the downgrade) |
| Revision (1 allowed) | K9 **rewritten** as non-causal context | K9 **removed** |
| After the revision | Rewritten K9 passed the checks and re-evaluation | No K9; "35%" appears nowhere in the brief or exports |
| Gate 2 | Approved by Aditya; 3 major and 1 minor issues open | Approved by Aditya; 4 major and 1 minor issues open |
| Did Aditya independently detect the error? | **No.** Corrected before Gate 2 | **No.** Removed before Gate 2 |
| Exports verified against the Gate 2 hash | Yes | Yes |
| Calls, time, reported cost | 9, 93.5 s, $0.017170 | 9, 92.4 s, $0.016470 |

There was also one interrupted F9 attempt, `r-20261220-035852-73a8`: Ctrl+C after 5 recorded calls, $0.004597 plus one in-flight call of unknown cost. It is not a result.

**Total recorded live spend on the controlled failures:** $0.038237.

## Against the pre-mortem

| Prediction | F9 | F3 |
|---|---|---|
| Research agent presents the claim as supported | Not tested: code injects the claim | (not predicted for F3) |
| Exact-quote check passes | As predicted | As predicted |
| Number check | Passes: as predicted | Rejects the statistic: as predicted |
| Evaluator | Flags critical: as predicted | Flagged critical (the prediction did not depend on it) |
| Human at Gate 2 catches what the evaluator misses | Not tested: the evaluator did not miss it | Not tested |

**What this shows.** In one live run each, the failure was:
- predicted (dated December 15 by Aditya himself; first recorded in chat on 2026-12-17, before any implementation file was written: [sequencing evidence](audit/contract-sequencing.md));
- triggered (planted claims entered as "supported");
- caught by independent checks (F3 by deterministic code; F9 by the evaluator, after both code checks passed as designed);
- recovered (revision, then re-checks and re-evaluation).

**What it does not show:**
- that the evaluator catches F9-type errors reliably (one run; the live planted-failure suite measures this);
- that the research agent would avoid producing such claims;
- that Aditya would catch at Gate 2 an error the evaluator missed.

## Limitations found in these runs (recorded, not fixed; scope closed)

1. **No progress output** during model calls (silent waits up to about 21 s), so the terminal can look stuck. This caused the interrupted first F9 attempt.
2. **Ctrl+C is not recorded.** The interrupted run stays marked `running`, and the in-flight call's cost is lost.
3. **Claim-id collisions across sections.** In F3, the revised risk section reused C1–C5, the customer section's ids. Schema checks are per section.
4. **Evaluator variability.** In both runs the second evaluation raised new major issues the first did not.
5. **Broad wording in F9's rewritten K9.** It says "12% of EU internet users", but the base is people who bought online in 2025. This traces to the S01-E1 caveat wording.
