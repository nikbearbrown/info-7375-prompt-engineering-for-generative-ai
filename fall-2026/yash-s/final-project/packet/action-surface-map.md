# Action-surface map

*Packet document 3 of 10 (Chapter 15). It separates what the code **can** do (capability) from what it **may** do (authority), and marks every effect outside my machine and everything that cannot be undone. Drafted by Claude Code on 2026-12-18 from the code and [CONTRACT.md §11–§12](../CONTRACT.md). The stores are those in [data-boundary.md](data-boundary.md).*

## Actors

| Actor | What it is |
|---|---|
| **The agent** | [agent.py](../agent.py): observe, decide, propose, compare, record, stop |
| **The gate** | [gate.py](../gate.py), reached only through the review page's request handler ([app.py](../app.py)), plus [gate_cli.py](../gate_cli.py) for staleness and verification |
| **The review page** | [server.py](../server.py), [app.py](../app.py), [pages.py](../pages.py), on 127.0.0.1:8765 |
| **The evaluation tools** | [evaluation/](../evaluation/): the pool, the draw, the labeling page (127.0.0.1:8766), the seal, the evaluation, the failure cases, the rewording tests |
| **Me** | The operator and the only approver ([C1.1](../CONTRACT.md)). I run the commands, decide, and commit and push |

## The map

| Surface | Capability | Authority | Who | Leaves my machine? | Reversible? |
|---|---|---|---|---|---|
| **Read the two public boards** | HTTPS GET | Only the listing URLs and the Anthropic single-posting lookup ([liveness.py](../liveness.py)), through `check_request` in [policy.py](../policy.py), before every request: two hosts, GET only; the live client refuses redirects. At most 14 requests per run or check, 3 attempts per board ([C10.2](../CONTRACT.md), [C11.5](../CONTRACT.md)). With two boards, a run makes at most 6 requests, so its 14 cannot be reached (audit F11) | The agent (listings); the gate (liveness, verification) | **Yes:** each request reaches the employer's board | **No:** a request cannot be unsent. Kept minimal |
| **Start a live run** | `agent.py --live` | Refused unless `config/live-approval.json`, written by me, approves that run ID, and the held-out set has been unsealed | Me | Through the GETs above | — |
| **Read local data** | Read files | Config, rules, persona, fixtures and the project's own records. Never a real résumé or personal data ([N4](../CONTRACT.md)). Not limited at run time: the read and write class copied into `policy.py` is not used (audit F7) | All | No | — |
| **Propose** | Write `proposals/prop-<run>.json`, create-only | Proposing only. A proposal approves nothing | The agent | No | **Yes:** nothing acts on a proposal alone; it expires after 24 hours ([C7.1](../CONTRACT.md)) |
| **Save the card shown** | Write `cards/<proposal>/<hash>.json`, create-only | The only write a page view makes (AM2, [CONTRACT.md §15](../CONTRACT.md)) | The review page | No | Kept by design ([C3.5](../CONTRACT.md)) |
| **Decide on a card** | Write `decisions/<proposal>/<n>.json` | **Only a POST to the local review page** that carries the session token, an allowed Origin and an allowed Host ([A10](../CONTRACT.md)). These checks stop requests forged by other websites. They do not identify the person: a local program can send the same POST, as Claude Code did through headless Chrome in the controlled failure, under my approver name (audit F5). No other module calls the gate's `submit` (a static test checks this) | **Me** | No | **Yes:** a later refusal or a revocation removes the entry; nothing is erased ([C6.3](../CONTRACT.md), [§9](../CONTRACT.md)) |
| **Add to the shortlist** | Write `shortlist/shortlist.v<k>.json` and `current.json` | Only when A1–A10 hold at the moment of adding ([§5](../CONTRACT.md)) | The gate | No (local file) | **Yes:** a new version removes the entry; earlier versions stay |
| **Revoke** | Write `revocations/…revoked.json` and a new shortlist version | Only a POST to the local review page (the same checks), with a reason of at least 20 characters ([C9.1](../CONTRACT.md)) | **Me** | No | Kept by design |
| **Verify or mark stale** | Live check; new shortlist version | Within the GET budget; a fixture check never verifies ([C10.5](../CONTRACT.md)) | The gate, run by me through `gate_cli.py` | Through the GETs above | Versions stay |
| **Pause / resume** | Write `config/PAUSED` and `config/pause-log.jsonl` | Pausing: from the page or the command line, by an approver. Resuming: command line only, with my reason ([C11.4](../CONTRACT.md)) | **Me** | No | Yes, logged |
| **Label, seal, evaluate** | Write the label file, the seals, the results (create-only) | The labeling page writes only the label file; the held-out labels go outside the repository; held-out results are written once ([§3.3](../evaluation/EVALUATION-DESIGN.md)) | Me; the tools | No | Seals and held-out results: **no**, by design |
| **Send e-mail or messages; apply; log in; contact anyone; call a model** | **None.** No code for it exists | **Never** ([N1](../CONTRACT.md), [N3](../CONTRACT.md)) | Nobody | — | — |

## Where the boundaries are enforced

- **Network (checked at run time):** `check_request` in [policy.py](../policy.py) runs before every request the agent loop and the liveness check make, and refuses any host or method outside the allow-list; the live client refuses redirects. The tests block every socket ([tests/netguard/](../tests/netguard/)), and a static test checks that only [liveness.py](../liveness.py) opens network connections.
- **Files (not checked at run time; corrected 2026-12-19, audit F7):** record files are opened create-only, and static tests check that and the paths that matter most. The read and write limits of [CONTRACT.md §11](../CONTRACT.md) are otherwise not enforced: the `Policy` class copied from JS2 is not used.
- **Decisions:** the review page is the only code path to `decisions/` and `revocations/` (static test in [tests/test_gate_regressions.py](../tests/test_gate_regressions.py)). Who sends the POST is not checked (audit F5).
- **The local page:** it binds to 127.0.0.1, checks the Host on every request and the Origin and token on every POST, and loads nothing from outside ([C11.1–C11.3](../CONTRACT.md)). Browser form submissions were checked in headless Chrome on synthetic data ([README, Known limitations](../README.md#known-limitations)).
