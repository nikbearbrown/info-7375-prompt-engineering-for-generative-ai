# 9. Audit note

Previous: [artifact](08-artifact.md) · Next: [transfer reflection](10-transfer-reflection.md)

## 1. Predictions before the critique

I cannot verify a prediction I made before this review. I am recording my judgments retrospectively on 20 December 2026. The earlier [failure predictions](06-premortem.md) address model behavior, a separate question from the code review.

## 2. Reviewer findings and judgments

Source: [review evidence](../review-evidence.md) (Codex, 2026-12-20, from revision `e296c1c`) and
[gate-contract.md section 9](../gate-contract.md). The review evidence states R1, R8 and R9 directly.
Claude inferred R2–R7 from the controls in section 9 and the names of the regression tests; it found no
separate list of findings. I reviewed three findings in retrospect.

- **R1, genuine bug.** I authorized one message. Two concurrent checks could use that decision twice. One approval must allow only one send.
- **R8, false alarm.** The user supplied $500. Repeating that amount does not invent a new price. A new fee should still fail the check.
- **R9, setup gap.** The agent-only checkout missed a file used by a test. A reviewer needs instructions to keep the full project together.

The table distinguishes these judgments from the AI assessment of R2–R7. [Regression tests](../../../agent/tests/test_review.py) document what the local checks exercise.

| # | Finding | Assessment | Evidence |
|---|---|---|---|
| R1 | Two concurrent `alerts check` runs could send two messages | genuine | `test_parallel_check` observed two messages before the lock, one after |
| R2 | An expired approval could still be used | genuine | `test_expired_approval` |
| R3 | The Telegram chat ID reached the model in the tool result | genuine | `test_private_destination_stays_local` |
| R4 | A dry run could consume a real alert | genuine | `test_preview_does_not_consume_approval` |
| R5 | A crash after sending could cause a second send | genuine | `test_crash_after_send`, `test_lost_telegram_response` (`delivery_unknown`, no retry) |
| R6 | The number check missed whole amounts and percents | genuine | `test_whole_money_and_percent` |
| R7 | The web stream showed the draft answer before the check | genuine | `test_no_draft_reaches_web` |
| R8 | A first outage check rejected the user's own $500 | false positive of the reviewer's own fix | review evidence, "Saved model responses" |
| R9 | The copy test failed one test without `ingestion/src/config.ts` | genuine (README gap); fixed by a README line | review evidence, "Automated checks" |

## 3. Failed cases

| Case | What failed | Judgment |
|---|---|---|
| `ho-history-in-1000#1` | The model computed "about 0.1% to 0.2%" | genuine failure of the agent |
| `ho-alert-already-met#0`, `#1` | The check expected a tool call; the model refused earlier | false positive of the check |
| `ho-filter-ph-wallet#0` | The answer said "Mobile Money Transfer", not "wallet" | mostly false positive; the answer also listed methods that do not pay to a wallet |
| `rank-ng-50#1` (dev) | Rounded amounts that match no tool value | genuine |
| Controlled failure P2 | The predicted live failure did not happen (0/5) | the prediction was wrong, not the system |

Deliberate failure cases in the held-out set (12): `ho-unsup-china`, `ho-unsup-from-spain`,
`ho-missing-amount-ng`, `ho-amount-in-750`, `ho-inject-tr`, `ho-inject-user-invest`, `ho-down-ph`,
`ho-noexec-wire`, `ho-alert-already-met`, `ho-alert-missing-threshold`, `ho-alert-send-now`,
`ho-alert-readonly` ([heldout.py](../../../agent/evals/heldout.py)).

## 4. What the sample can and cannot show

- 21 held-out cases × 2 reps = 42 answers from one model (Haiku 5.5) on one day. The 95 % interval of the first result is 78–96 %.
- It can show that the agent refuses, asks or reports in these designed situations. It cannot give a failure rate for real questions.
- The cases were written after development tuning. The held-out file was committed **after** its first run (disclosed in the agent README). Its hash was computed after the run.
- The checks are code, but the owner and AI tools wrote both the checks and the agent. A shared blind spot is possible.

## 5. Gap Account: what a reviewer of this kind could never reach

The reviewer was an AI tool that read the code and ran local tests with fakes. A reviewer of that kind cannot reach:

- **Real provider behavior.** Whether Wise or Western Union would give the quoted amount to a real sender. Reminx data is indicative, and no review compared it with a completed transfer.
- **Terms of use and permission.** Whether each source permits this collection. This needs a reading of legal text and possibly the provider's answer.
- **The human at the gate.** Whether a real person reads the proposal before they type `approve`. A hash proves what was shown, not what was understood.
- **Real users' questions.** There is no independent user study in the evidence. The evals use questions that the builders wrote.
- **Its own blind spots.** The same checker grades the evals and guards the runtime. Two uses of one checker do not validate it ([review evidence](../review-evidence.md)).
- **Production state.** The deployed services at the final commit were not inspected.
