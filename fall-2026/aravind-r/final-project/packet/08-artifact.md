# 08 · Artifact

I built Readback as a Python 3.9+ CLI with a static HTML report and standard-library dependencies. Start from the [README](../README.md). FIXTURE mode runs offline. LIVE mode needs the Claude CLI and authenticated access. The checked CLI exposes `convert-ami`, `run`, `gate`, `eval` and `report`. [Entry point](../readback/__main__.py).

| Module | Role |
|---|---|
| [`ami`](../readback/ami.py), [`inputs`](../readback/inputs.py) | Convert and load corpus inputs and rubric variants. |
| [`policy`](../readback/policy.py), [`grounding`](../readback/grounding.py) | Restrict access and check source quotes and shared spans. |
| [`providers`](../readback/providers.py), [`prompts`](../readback/prompts.py) | Define model and fixture calls and prompt content. |
| [`loop`](../readback/loop.py), [`attribution`](../readback/attribution.py) | Score, probe, classify and stop. |
| [`ledger`](../readback/ledger.py), [`canon`](../readback/canon.py) | Record events and compute canonical hashes. |
| [`gate`](../readback/gate.py) | Bind decisions to a card and create rubric versions. |
| [`planted`](../readback/planted.py), [`heldout`](../readback/heldout.py) | Score planted cases and the authorized rubric pair. |
| [`report`](../readback/report.py) | Render the ledger as static HTML. |

I separate the fixture and live checks in [Evidence](07-evidence.md). At `7f8193dae`, the report added a plain-language summary, glossary, side-by-side readings and a [Start here index](../out/index.html). Run `python3 -m readback report --index out` in a clone if you want to regenerate the tracked index. Commit `cf8b158ab` made refusal messages project-relative and anchored the live counter to the project. I did not build the contract's `serve --run DIR [--demo]` command or an interactive gate. I did not verify Windows or measure C1 judge-versus-human agreement.

## Where the five required elements live

| Element | Implementation | Evidence |
|---|---|---|
| Loop and budget | `run()` calls `survey()`. The orchestrator scores, orders splits and decides whether to regrade or create a card. `Engine` meters calls. | `run.start`, `agreement`, `probe`, `attribution`; [LIVE dev ledger, seq 130–131](../out/dev-live-1/ledger.jsonl) · [FIXTURE budget case](../evidence/failure-cases/budget-exhausted/case.json). |
| Tools and enforced policy | The orchestrator invokes `GuardedReader.read()` and `GuardedWriter.write()`. The Claude CLI runs with provider tools disabled. The judges return verdicts and citations, while the loop decides which actions to take. | `policy.deny`; [FIXTURE denial](../evidence/failure-cases/policy-deny/case.json) · [escape case](../evidence/failure-cases/path-escape/case.json). |
| State and resume | `Ledger.append()` records run state. `Engine` restores completed work and uses its cache. `run(resume=True)` verifies input continuity. | `run.start`, `stop`, `gate.decision`; [unit test](../tests/unit/test_step3.py) covers resume after a budget stop. P6's abrupt-interruption scenario was not run. |
| Stop condition | `survey()` and `run()` stop from coverage, split attribution, budget or gate state. | `stop`; [FIXTURE done-text case](../evidence/failure-cases/done-text/case.json) · [LIVE dev ledger](../out/dev-live-1/ledger.jsonl). The held-out label defect is explained in the [README](../README.md#what-ran-and-what-didnt). |
| Human gate | `Gate.decide()` verifies the current display digest and recorded answer before writing v1. It cannot establish what a person read. | `card.created`, `gate.decision`; [wrong-hash case](../evidence/failure-cases/wrong-hash/case.json) · [LIVE, SEEDED C2 approval, seq 92](../out/planted-dev/vague-C2/ledger.jsonl). |

## Known defects

- The rewrite gate checks that the edit stays inside the allowed phrase boundary. It does not check whether the replacement is meaningful. Cards `r0-C2-2` and `r0-C2-3` accepted unfilled template text as rewrites. Neither was approved. An approval using `PASTE_HASH` was refused at seq 87. [Gate code](../readback/gate.py) · [Gate ledger, seq 85–89](../out/planted-dev/vague-C2/ledger.jsonl).

[← Previous: Evidence](07-evidence.md) | [Next: Audit note →](09-audit-note.md)
