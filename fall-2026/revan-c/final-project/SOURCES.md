# Sources and contributions

## 1. Who did what

This submission builds on the [October project brief](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/fall-2026/revan-c/final-project-film/PROJECT-BRIEF.md) and the [Reminx development repository](https://github.com/revan1010/reminx/tree/40645836825d1ec68c8ccde037ba685e80959eb2).

- **Revan C.** chose the remittance problem, expanded the Mexico-only scope, prioritized historical comparisons, tried map and flowchart alternatives and limited the alert feature to local Telegram testing and received an alert. Revan accepted Claude’s implementation and testing help, changed the proposed UI, supplied the retrospective judgments and chose a read-only pilot. The [implementation log](docs/implementation-log.md) also records choices about sources, hosting, paid runs and the default model.
- **Claude Code** assisted with implementation and tests. Claude drafted the [alert contract](docs/final-project/gate-contract.md), [controlled-failure prediction and recovery](docs/final-project/controlled-failure.md), original packet and log structure. Claude performed the [AI rehearsal](docs/final-project/stranger-run-form-ai-rehearsal.md). The original packet records Opus 5.5. Claude Haiku 5.5 ran inside Reminx for the [saved evaluations](docs/final-project/evidence/README.md).
- **OpenAI Codex** wrote the [comparison review contract and tests](docs/final-project/comparison-gate.md), contributed [agent hardening](docs/final-project/review-evidence.md) and [timing work](docs/final-project/route-timing.md), revised the demo and organized this export. It edited responses supplied by Revan, ran the offline checks, and added an independent check of the scripted example. Exact authorship of every line is not tracked.
- **Recording.** The original demo used the [Brutalist toolkit](https://github.com/nikbearbrown/brutalist.art). The [revised walkthrough](demo/README.md) uses Reminx dashboard captures, saved evaluation answers and scripted terminal output. Codex assembled the visuals with Pillow, Playwright, FFmpeg, Inter and Lato. The voice is Kokoro am_onyx. The [Central Bank of Ireland overview](https://www.centralbank.ie/docs/default-source/publications/quarterly-bulletins/quarterly-bulletin-signed-articles/money-and-payments-infrastructure.pdf#page=40) describes the stablecoin sandwich.

## 2. Data sources

Full list with endpoints: [source register](docs/source-register.md). Labels and terms status:
[data boundary](docs/final-project/packet/02-data-boundary.md).

| Source | Use | Terms / license status |
|---|---|---|
| Wise, Western Union quote endpoints | Remittance quotes | **unknown** (not reviewed in writing) |
| exchangerate.fun, open.er-api.com | Reference FX rates | **unknown** |
| Bitso, Mercado Bitcoin, CoinDCX, Coins.ph Pro, Indodax, BtcTurk, Luno, Quidax | Stablecoin bids | **unknown** per exchange |
| PublicNode, Solana RPC, TronGrid, mempool.space | Network fees | **unknown** |
| MIT DCI Money Map static data and method catalog (timing data at revision `9d8894b`, see [route timing](docs/final-project/route-timing.md); other files see [static data](docs/m4b-static-data.md)) | Route fees, bank schedules, chain support, timing estimates | **No license file** in that repository ([prior-art review](docs/prior-art-payments-dashboard.md), section 1). Reminx wrote new code. It uses facts from the static files. Permission for further reuse has not been established. |

Reviewed and not used for terms reasons: Kraken, Coinbase Exchange ([source register](docs/source-register.md)).

## 3. Third-party software (direct dependencies)

Versions and licenses read from the installed packages on 2026-12-20.

| Package | Version | License | Where |
|---|---|---|---|
| anthropic (Python SDK) | 2.22.0 | Apache-2.0 | agent |
| httpx | 0.29.0 | BSD-3-Clause | agent |
| starlette | 1.10.0 | BSD-3-Clause | agent |
| uvicorn | 0.58.0 | BSD-3-Clause | agent |
| pytest (dev) | 9.2.0 | MIT | agent |
| github.com/jackc/pgx/v5 | 5.13.0 | MIT | backend |
| pg | 8.23.1 | MIT | ingestion |
| decimal.js | 10.6.0 | MIT | ingestion, web |
| @electric-sql/pglite (dev) | 0.6.3 | Apache-2.0 | ingestion |
| next | 16.5.3 | MIT | web |
| react, react-dom | 19.3.1 | MIT | web |
| react-markdown | 10.1.0 | MIT | web |
| remark-gfm | 4.0.1 | MIT | web |
| vitest (dev) | 5.1.2 | MIT | web |
| typescript (dev) | 6.0.3 (web), 7.0.2 (ingestion) | Apache-2.0 | web, ingestion |

Transitive dependencies are pinned in `agent/uv.lock`, `backend/go.sum`, `ingestion/package-lock.json`
and `web/package-lock.json`. Their licenses were not checked one by one.

Hosting and services: Railway (Postgres, services, cron), Anthropic API, Telegram Bot API.

## 4. Project license

The Reminx development repository contains no separate license file. This export makes no additional license grant. Third-party terms continue to apply.
