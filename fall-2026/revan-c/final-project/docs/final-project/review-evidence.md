# Offline review of the agent

Codex made the local changes and ran these checks on 2026-12-20 UTC. The starting revision was `e296c1c`.
These results apply to the working files after the review. They do not establish deployment or owner sign-off.

## Automated checks

The system used macOS, Python 3.12.16 and uv 0.13.17. Run the commands in `agent/`.
The initial environment blocked the local socket test. The full test run had local socket access.

```bash
.venv/bin/python -m pytest -q --tb=short
```

The repository run passed 242 tests. A second run used a separate copy with no project secrets,
alert history or previous environment. The command `uv sync --locked --offline` used cached dependencies.
The first test run in that copy passed 241 tests and failed one. The copy contained only the agent.
The test for supported quote amounts also reads [the ingestion configuration](../../ingestion/src/config.ts).
After Codex included that file, all 242 tests passed. This was an automated copy test on the same machine.

The [regression tests](../../agent/tests/test_review.py) use simulated services.
Two concurrent checks initially produced two simulated messages. After the change, the test observed one.
The other tests cover approval matching, expired approvals, currency changes, preview isolation,
recipient privacy, interrupted delivery, whole amounts, percentage sources and the web event stream.

## Seeded checks

```bash
printf 'approve\n' | .venv/bin/python -m reminx_agent.demo
.venv/bin/python -m evals.controlled_failure --offline --no-recovery
.venv/bin/python -m evals.controlled_failure --offline
```

The demo used a scripted approval, a fictional chat ID and synthetic quotes. It returned `preview` for quote 900001.
The [first scripted response](evidence/seeded-before.md) contained unsupported values 117.49 and 0.13.
The [second run](evidence/seeded-after.md) used one extra pass and removed both.
The evaluator and the runtime share the same numerical checker. The checker is independent of the model.
The two uses of that checker do not constitute independent validation of the checker itself.

## Saved model responses

Codex applied the current grading functions in memory to saved responses. The two development runs each
scored 49/50. The original held-out score was 38/42. The revised checks scored the same answers 41/42.
The historical [evaluation notes](../../agent/README.md) explain the changes. A first attempt at the
outage check rejected valid repetitions of the requested $500. The revised test permits that input
and rejects a fabricated $999 fee. No new model output was generated for this comparison.

## Not checked

- Live Telegram delivery, the deployed web application and live Claude repair.
- An independent user's installation or a machine with an empty dependency cache.
- Whether every amount belongs to the correct provider. An unmarked integer can escape the check.
- Changes by anyone with write access to both local logs. The local lock assumes cooperating processes.

The subsequent [personal decision](packet/05-gates.md) is recorded separately from this automated review.
