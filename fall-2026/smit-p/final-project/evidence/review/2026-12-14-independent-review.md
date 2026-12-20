# Independent review, 2026-12-14

**Reviewer:** a Claude subagent (Claude Opus 5.5), started by Claude in Smit's session. It had no part in this
conversation's reasoning and was given only the project's claims and the code. It read the code; it did not run
anything, call the network, or open the `.env` files. **It is a model, not a person**, and it is not independent of the
model that wrote most of the code.

**Reviewed:** working tree at commit `b175ac9`. **Brief given:** try to break six claims (loop with exits and budget;
tool policy enforced in code; state; stop condition not "the model said done"; gate bound to what the approver saw;
checks enforced before the gate and at approval) and "prices and hours are never invented". Line numbers are the
reviewer's, approximate to ±2.

## Final technical verdicts · December 20, 2026

All ten findings identified a genuine issue in the reviewed version. None was entirely a false positive. The last column assesses the original code. The follow-up below records what changed in commit `3db83ef`. Finding 1 had a real enforcement gap, although the $1 example alone didn’t demonstrate it.

| # | Finding (reviewer's words, shortened) | Claim challenged | Where | Reviewer confidence | Final verdict and evidence |
|---|---|---|---|---|---|
| 1 | The legacy offline routes skip the checks: when `check_edit` keeps failing, the offline loop stops `budget_exhausted` but leaves a proposal; `/api/plan/{pid}/edit` opens a gate for any proposal, and `/api/gate/{gid}/decide` applies it with no re-check. Scenario: `POST /api/plan {budget:1}`, edit day 2 "relax", approve by curl. The frontend does not use these routes, but they are live. | checks enforced (6) | `backend/waypoint/agent.py:49-63`, `loop.py:17-24`, `api.py:89-120` | high | Genuine. The legacy handler accepts any remaining proposal. Require a passing result and recheck at approval, or retire both routes. |
| 2 | The model can choose any place as lodging: `lodging_id` is not checked to be `kind == "sleep"`, so a free park or a $4 café can price the nights, with a basis that says "median-priced lodging listing". Only when there are no Google Hotels options. | prices never invented; budget | `planner.py:~222`, `planner.py:128-134`, `claude_agent.py:64` | high (code); how often: not verified | Genuine. The guide lookup accepts any matching ID. Require a sleep listing before costing rooms. |
| 3 | The price parser maps `$` to USD whatever the local currency (CAD, ARS, MXN), and "Free for children; adults $25" parses as $0. | prices never invented | `money.py:4, 6, 31-36` | high (code); frequency not verified | Genuine. Reproduced with CAD defaults. $15 became USD and the children’s offer became zero. Keep ambiguous prices unknown. |
| 4 | The hash proves the client held the server's response, not that a person saw it: the UI echoes `sha256` back; any HTTP client can approve without the UI; no authentication; `by` is free text; a wrong hash pops the gate, so anyone with a `gate_id` can discard a proposal. The budget before/after shown in the UI is not covered by the hash. | gate bound to what was seen (5) | `GatePanel.tsx:31`, `trips.py:136-137` | high | Genuine. The hash covers the proposal. The name is unrestricted and the budget comparison sits outside it. Bind decisions to a user and preserve gates on mismatches. |
| 5 | Most tool and network calls never reach `authorize`: `tripdata.gather` calls providers directly; MCP `guarded()` passes a constant name, so it can never deny; the policy is a name allow-list, and free and paid searches share one name. | policy enforced in code (2) | `claude_agent.py:169`, `loop.py:27`, `tools.py:33`, `mcp/transport/server.py:101-116` | high | Genuine. Direct provider calls bypass tool authorization. Enforce spending rules where searches run. A fixed MCP name still limits what that wrapper exposes. |
| 6 | The first plan is stored without checks or a gate: `status` becomes "done" when the code ran, not when checks passed; errors only show as issues. | stop condition (4), checks (6) | `trips.py:47-51` | high | Genuine. Rules drafts can be stored with issues. Separate draft creation from validation. Initial approval is a product choice. |
| 7 | The hours parser invents windows: "5-11" becomes 05:00-11:00 and "6-2" becomes 06:00-14:00, status `open`, no caveat; the validator then accepts a 10:00 visit to a bar. | hours never invented | `hours.py:~127-133` | medium | Genuine. Reproduced both windows. Ask for clearer hours or return unknown. |
| 8 | The budget limits API calls (10), not tokens or cost; each call may use up to 16,000 output tokens and many tools; no rate limit or auth on the API, so every request starts a new budget and may spend SerpApi searches. | loop budget (1) | `claude_agent.py:142-147` | medium | Genuine. Ten calls bound one loop. Add per-user quotas and a spending cap before hosting. |
| 9 | User numbers are unchecked: `mpg=0` gives a 500 (ZeroDivisionError), `mpg=-30` gives a negative fuel cost that can hide `over_budget`; `budget` can be negative or huge. | budget arithmetic | `api.py:149-150`, `tripdata.py:58, 233` | high | Genuine. Fuel divides by unchecked mpg. Require positive finite mpg and bounded nonnegative budget and gas prices. |
| 10 | Smaller: GSA per-diem ceiling counted as an `ok` price (labelled ESTIMATE); host allow-list checked on the first URL only, redirects not re-checked (not verified any provider redirects); `quote(city)` leaves `/` unescaped (GSA path only). No path found that prints secrets. | prices; network | `planner.py:136-141`, `net.py:84,112`, `perdiem.py:11` | low | Genuine. The ceiling is labeled but counted as ok. Separate estimates, encode city segments and recheck redirect destinations. No live redirect was established. |

## What the reviewer said reading code cannot settle
- Whether a person actually read the diff before approving: the hash shows the client had the response, not that
  anyone looked at it.
- How often real Wikivoyage text triggers findings 3 and 7, and whether Claude ever picks a non-lodging `lodging_id`.
- How the app is deployed (reachable beyond localhost, or behind a proxy with auth), which decides how serious findings
  1, 4 and 8 are.
- What the live services actually do: SerpApi price meaning, redirects, real token cost per run.

## Follow-up on December 15

The rows above assess the original review. The changes below are covered by `backend/tests/test_review.py` and the existing backend suite.

| Finding | Change and remaining limit |
|---|---|
| 1 | Reject exhausted or invalid proposals and recheck offline approval. The original $1 example allows a cheaper edit under the existing overrun rule. The test forces a failed proposal instead. |
| 2 | Reject a non-sleep ID and let the model retry. |
| 3 | Treat conditional free offers and ambiguous dollar signs in non-USD locations as unknown. |
| 4 | Require the creating session, hash both totals with the proposal, serialize decisions and keep gates open on hash mismatch. Session possession cannot prove someone read the drawer. |
| 5 | Separate airport lookup from fare search. Check provider destinations and paid engines on direct requests and through MCP. |
| 6 | Mark initial plans with validation errors as drafts. Initial creation still needs no approval. |
| 7 | Return unknown for ambiguous bare hours, including 9-5. |
| 8 | Limit model output, tool calls and daily attempts. Optional shared password and loopback Docker ports. No exact bill cap or individual accounts. |
| 9 | Reject out-of-range mileage, fuel prices, budgets and party sizes at the API. |
| 10 | Exclude GSA ceilings from known costs, encode city slashes and refuse redirects. A provider requiring redirects will be unavailable. |

On December 20, all 88 backend tests passed, including the [review regression tests](../../backend/tests/test_review.py). These tests cover specific examples. They don’t establish how often the problems occur in live listings.
