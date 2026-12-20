# 5. Gates

Previous: [plan](04-plan.md) · Next: [premortem](06-premortem.md)

Reminx has two human gates. Each decision is bound to a hash of what the person saw.

## Gate 1: approve each question before the model sees it

Contract: [comparison-gate.md](../comparison-gate.md).

| Item | Content |
|---|---|
| Who decides | The person who typed the question |
| What they see | The question, earlier context, amount, destination, delivery method, sources and the disclosure that the text goes to Anthropic. Missing details are marked. |
| Choices | `approve`, `refuse`, `defer`. Editing needs a new review. |
| Binding | Web: the browser sends the SHA-256 of the exact UTF-8 JSON it showed. Go gives a single-use ticket for at most 2 minutes. Only a body with the same hash can use it. Terminal: the prompt shows the request; end of input never approves. |
| Tests | [review_test.go](../../../backend/internal/httpapi/review_test.go), [chat.test.tsx](../../../web/tests/chat.test.tsx), [sse.test.ts](../../../web/tests/sse.test.ts), [test_question_gate.py](../../../agent/tests/test_question_gate.py) |
| Limit | The API cannot prove that a human clicked in an untrusted client. It proves only that someone registered this exact request first. |
| Written before the code? | The contract says the tests and contract were written first in the working tree, but there is **no separate commit** to prove the order. |

## Gate 2: approve each price alert before it can send

Contract: [gate-contract.md](../gate-contract.md).

| Item | Content |
|---|---|
| Who decides | The terminal user (the owner) |
| What they see | The full proposal JSON: corridor, amount, provider, pay-out, threshold and currency, the current API value with quote ID and time, channel and chat ID, message template, `max_sends` = 1, expiry 7 days. Plus its SHA-256. |
| Choices | `approve`, `refuse`, `defer`. End of input is `defer`. |
| Binding | An alert is saved only when the hash of the proposal now equals the hash shown. One approval makes one alert (no replay). Before sending, `alerts check` computes the hash again and compares the decision log, expiry and currency. |
| Tests | [test_alerts.py](../../../agent/tests/test_alerts.py) (commit `b507447`, before the code in `1a5a53e`), [test_cli_gate.py](../../../agent/tests/test_cli_gate.py), [test_review.py](../../../agent/tests/test_review.py), [test_demo.py](../../../agent/tests/test_demo.py) |
| Limit | A person who can edit both local log files can forge an approval. The lock assumes cooperating processes. |

## The gate device (contract and tests before the implementation)

Gate 2 is the clearest example: commit `b507447` holds the contract and tests, and commit `1a5a53e` holds the code.
In the original [Reminx repository](https://github.com/revan1010/reminx), check the order with `git show --stat b507447 1a5a53e`.

Claude drafted the price-alert contract and tests. Codex drafted the comparison contract and regression tests. Commit order establishes the sequence of work on the alert gate. It does not establish student authorship.

## Sign-off

**Revan C. · 20 December 2026 · Signed for a limited demonstration. Production approval withheld.**

- **What I checked.** I ran the app locally and received a real Telegram alert. I also reviewed the reported before-and-after example. The original answer adds 117.49 INR and 0.13%. The revision keeps both source payouts and says the amount rose. I accept that behavior for this example.
- **How the evidence differs.** The [recorded tests](../evidence/README.md) exercise approval, refusal and deferral with sample prices. Codex ran those commands. The demo produces a preview. My Telegram observation was a separate local test.
- **What I did not check.** I did not verify production delivery, live model recovery or the final revision against a live recipient. I have no evidence that every user understands every approval screen.
- **What I am willing to claim.** I accept the local gate and scripted recovery for the classroom demonstration. I withhold approval for production use and for any claim that the live model reliably repairs its answers.
