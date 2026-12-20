# 4. Plan

Previous: [action-surface map](03-action-surface-map.md) · Next: [gates](05-gates.md)

## Steps for one question

Each edge names the evidence that the next step depends on.

| # | Step | Depends on | Evidence on the edge | Stop or refusal path |
|---|---|---|---|---|
| 1 | A person types a question (web or terminal) | — | the exact question text and earlier turns | empty or too long: refused (2,000 characters, 20 questions) |
| 2 | **Gate 1:** the person reviews and approves | 1 | the SHA-256 of the exact request that was shown ([gate 1](05-gates.md)) | `refuse`: discarded. `defer`: kept in memory. End of input: never approval. No model call on any of these. |
| 3 | Observe: the loop sends the question and tool list to Claude | 2 | a valid, unused, unexpired ticket (web) or a typed `approve` (terminal) | absent, altered, expired or reused ticket: zero upstream requests |
| 4 | Decide: Claude answers or asks for tools | 3 | model response `stop_reason` | `refusal`, `max_tokens`: stop with a message |
| 5 | Act: the loop checks the policy, then runs at most 4 tools at the same time | 4 | the tool name has a `read` or `propose` entry | unknown or `write`/`send` name: error result, nothing runs. Bad input: refused before HTTP. API error: `ToolError` to the model |
| 6 | Record: tool results go back to Claude; usage, tokens and cost are counted | 5 | tool results (data only; the prompt says not to follow instructions in them) | — |
| 7 | Repeat 4–6 | 6 | counters | 6 passes, 8 tool calls or 60 s: stop with `limit_*` and a short message |
| 8 | Check: the number checker compares the final answer with all tool results | 7 | `unmatched_numbers` ([grounding.py](../../../agent/reminx_agent/grounding.py)) | numbers found and a pass and 15 s left: one repair pass. Still found, or no time: visible warning |
| 9 | Show the answer and the stats line (`check: ok / repaired / warning`) | 8 | the checked text | Claude API failure: plain answer from `compare_routes` with no AI text ([fallback.py](../../../agent/reminx_agent/fallback.py)) |
| 10 | Terminal only: if Claude proposed an alert, **gate 2** | 9 | the full proposal and its SHA-256 | `refuse`, `defer`, wrong hash, replay: no alert |
| 11 | `alerts check` (started by a person) reads data again and sends at most one message | 10 | approved hash, decision log, expiry, currency, allow-list | any mismatch: no send. Uncertain delivery: `delivery_unknown`, no retry |

## Stop conditions that are not "the model said it was done"

- The pass, tool-call and time limits in [loop.py](../../../agent/reminx_agent/loop.py) (`MAX_PASSES`, `MAX_TOOL_CALLS`, `MAX_SECONDS`).
- The daily spend limit of the agent service (`AGENT_DAILY_BUDGET_USD`, $0.50) and at most 8 answers at the same time.
- A 20 s gap in the model stream ends the pass. Each web stream stops after 85 s.
- The repair pass happens at most once.

## Memory and state

- **Within a question:** the message list in `Agent.ask` (tool calls, results, usage).
- **Across questions:** the terminal keeps the conversation until `/new` or 20 questions. The web client sends earlier turns as text; the service keeps nothing ([M5 plan 12.3](../../m5-plan.md)). Reason: no store of personal data on the server.
- **Alerts:** append-only `agent/state/alerts.jsonl` and `decisions.jsonl`.
- **Not kept:** deferred questions (memory only), approval tickets (2 minutes, memory only).
- Known gap: the agent is not told the alert decision in the next question ([agent README](../../../agent/README.md)).
