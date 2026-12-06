# EVIDENCE.md

## Purpose

This document records how JS4 checks the claims it makes about job postings. A check must use a different source, endpoint, or method from the process that produced the claim. Re-reading the same data in the same way is not independent verification.

The `Run?` column records whether a check is planned, designed but not run, or completed. A planned check must not be reported as successful until its result is recorded.

## Evidence matrix

| Claim | Produced by | Check | Catches | Why it fails differently | Run? |
|---|---|---|---|---|---|
| **Still live** | S2: posting ID appears in today's successfully fetched board list | Send a separate per-posting GET to the source. Greenhouse: `/boards/gleanwork/jobs/{id}`. Lever: `/postings/palantir/{id}`. A successful response supports that the posting is still live. **Before trusting the endpoint, validate it once: a known-gone ID (from run 1's list) must return 404, and a currently listed ID must return 200. If it cannot tell them apart, the check is not used.** | A stale, truncated, or incorrectly parsed board list that includes a posting no longer available at its individual endpoint. | This is a separate request to a separate endpoint, rather than another read of the board-list response. | Planned for selected Greenhouse and Lever postings. |
| **Still live (Ashby)** | S2: posting ID appears in today's Ashby board list | Check that the posting is present in the successfully fetched Ashby board response. | **Nothing beyond internal consistency with the diff. This row records that no independent liveness check exists for Ashby.** | This uses the same source response, so it is not an independent source lookup. It is explicitly **same-source only**. | Planned; same-source only. |
| **Gone** | S3: posting ID was in prior memory but is absent from today's successful board list | Send a per-posting GET to the original source. A 404 supports the gone claim. Do not treat timeouts, 5xx responses, or other errors as 404. | A posting incorrectly marked gone because of pagination, a truncated response, or a parsing error in the board list. | The check asks the source directly about the individual posting instead of inferring its status from absence in a list. | Planned for a selected Greenhouse or Lever posting marked gone, if one exists. |
| **New** | S3: diff code identifies an ID in today's list that is not in prior memory | Recompute the set difference using the saved raw board response and the S1 state snapshot. Compare the recomputed new-ID set with S3's output. | ID normalization and comparison bugs, including integer-versus-string ID mismatches, which were a real JS2 defect. | This is the same underlying data, but uses a separate, simpler recomputation path rather than the original diff implementation. It is a weaker check than a source lookup. | Planned. |
| **Location / remote eligibility** | S5: filter applies location aliases and remote-eligibility rules | Retrieve and quote the raw location field verbatim from the saved source response. Compare the exact source text with the filter's eligibility result. Do not apply aliases during this check. | Incorrect alias handling, such as treating bare `San Francisco` or `SF` as an eligible target location, or incorrectly treating an ambiguous remote label as US-eligible. | The check uses the original location text without the filter's alias or normalization logic. | **Planned for every KEEP posting (no network cost).** |
| **Sponsorship / work authorization** | Evidence assessment: the agent makes no positive claim; the result is `INSUFFICIENT` unless the posting explicitly supports a claim. | Search the raw posting text for visa and sponsorship phrases. Quote the exact supporting span before allowing a positive claim. | Invented sponsorship or work-authorization claims based on assumptions or unrelated wording. | The check requires a directly quoted source span, rather than relying on an inferred conclusion. | Designed; not run. No positive sponsorship claim is made. |
| **Pay / compensation** | Report or evidence assessment: compensation is reported only when supported by source data. | Search the raw posting text for dollar amounts. For Ashby, also inspect the original compensation field when available. Require exact values and preserve the source's units and range. | Incorrect, rounded, or invented salary numbers. | The check extracts the number from the original source field or text and compares it exactly, rather than trusting a formatted report value. | Designed; not run. |
| **Report numbers** | S8: report writer produces summary counts | S9 independently recomputes counts from the trace, raw responses, diff output, and filter decisions. Compare the recomputed values with the report. Include a constructed planted-error test that changes one report count to `99` while the trace supports `42`. S9 must detect the mismatch. | Incorrect summary counts, including a report value that was accidentally changed or fabricated. | S9 derives the expected count from the underlying run evidence rather than trusting the report writer's output. | Planned. The planted `99` test is constructed and must be recorded separately from a real run. |

## Model-reading limitation

A model's reading is not a check on itself. In this agent, no posting claim is produced by a model. The claims come from code:

- S2 fetches source data.
- S3 computes new, gone, and still-present IDs.
- S5 applies the filter rules.
- S8 writes the report.

The checks therefore use either **code versus source** (for example, a per-posting GET or a verbatim raw location field) or **code versus recomputation** (for example, independently recomputing the diff or report counts).

A recomputation is not automatically independent just because it runs again. It is useful only when it uses a meaningfully different code path or original evidence. Where the source or method is not independent, the matrix says so explicitly.

**Common-mode risk:** the liveness check and the board fetch share the same HTTP client (`agent/net.py`), so a client-level bug would affect both. The check is independent in endpoint and request, not in transport code.

## Planned checks to execute

The following checks are selected for the JS4 run and evaluation:

1. **Report versus trace, including the planted error.** Use a constructed report with `99` where the trace supports `42`. Confirm that S9 flags the mismatch. Do not alter the actual run report or memory state for this test.
2. **Per-posting liveness / gone lookup.** First validate the endpoint on one known-gone ID (expect 404) and one listed ID (expect 200). Then use the verified Greenhouse or Lever individual-posting endpoint for selected targets. Record the requested ID, endpoint, response status, and result. If no posting is marked gone, record that the gone check was not available to run; do not invent a 404.
3. **Location verbatim check.** Quote the original location field for every KEEP posting and compare it with the filter's eligibility result. Record the raw value and whether the filter's result is supported.

For Ashby, the plan does not assume an independent per-posting endpoint. Its liveness check must be labeled same-source only.

## Recording results

For every executed check, record:

- The posting ID or report field checked.
- The source file, endpoint, or trace used.
- The exact response, raw field, or recomputed value.
- The claim being checked.
- Whether the check passed, failed, or could not be run.
- Any limitation, such as same-source-only verification.

Do not mark a check as passed merely because the agent produced the expected claim. Preserve failed and skipped checks in the run evidence.

## Revision — November 29, 2026 (after the build)
The common-mode note above says the liveness check and the board fetch share agent/net.py. During the build, Claude Code found that net.py does not allow api.lever.co, so both use policy.make_client instead. The point is unchanged (same transport code, different endpoint and request); only the module name was wrong.
