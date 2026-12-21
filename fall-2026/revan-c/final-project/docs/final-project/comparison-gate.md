# Comparison approval contract

Codex wrote this contract and regression tests before implementation at the user's request.
This is a separate decision from [Telegram delivery](gate-contract.md).

1. Stop before every web chat or terminal question, including examples and follow-ups.
   Dashboard filters still read the public comparison API. Automated test fixtures and evaluation runners are separate.
2. Show the question, available prior context, amount, destination, delivery method, sources and external disclosures.
   Extract hints locally. Indicate missing details. The exact conversation controls the request.
3. Refuse discards the question. Defer keeps it in memory for review during this session.
   Neither action can contact the model. Editing requires a new review. Starting over clears pending requests.
4. On explicit approval the browser registers the SHA-256 of the exact UTF-8 JSON it reviewed with Go.
   Go issues a random single-use bearer ticket for at most two minutes. Only the matching chat body can use it.
   An absent, expired, altered or reused approval must produce zero upstream requests.
   Consume the ticket before forwarding, even on mismatch or upstream failure.
5. The local CLI must prompt before invoking the agent. End of input must never approve.
6. Limitations. The public API can enforce an explicit decision and exact request binding.
   It cannot prove a human clicked in an untrusted client. Keep tickets in one API process.
   A restart requires new approval. Never store chat text or tickets in logs.

## Verification

Codex ran the initial tests before implementing the gate. Web review was absent, all five CLI cases failed
and the Go handler forwarded an unapproved question to a fake agent.
The test files and contract were written first in the working tree. There is no separate pre-implementation commit.

| Check | Result after implementation |
|---|---|
| [Go approval tests](../../backend/internal/httpapi/review_test.go) | Missing, expired, altered and replayed approvals were blocked. The approved request reached the fake agent once. |
| [Web review](../../web/tests/chat.test.tsx) and [request binding](../../web/tests/sse.test.ts) | Refusal, deferral, editing and approval passed with simulated streams. |
| [CLI tests](../../agent/tests/test_question_gate.py) | All five cases passed with model calls replaced by a test double. |

Run these commands from the repository root after installing each project's dependencies.

```bash
(cd backend && go test -count=1 ./...)
(cd agent && .venv/bin/python -m pytest -q --tb=short)
(cd web && npm test && npm run typecheck && npm run lint && npm run build)
```

The local test runs passed. Go reported 143 passing test events, Python passed 247 tests and the web suite passed 105 tests.
The web production build succeeded. A separate simulated HTTP check returned 403 for missing, altered and replayed requests.
The approved request returned 200 and a final event. No paid model call, live Telegram delivery or deployment was part of this review.
