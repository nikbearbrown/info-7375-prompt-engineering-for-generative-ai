# SOURCES — DayThread final project

What was used, what Aditya wrote, what Claude contributed, and the third-party licenses. Drafted by
Claude (Opus 5.5) on 2026-12-18 from the repository, the installed package metadata and the commit
history. Aditya's own words are quoted from [CONTRIBUTIONS.md](CONTRIBUTIONS.md). Related:
[README.md](README.md) · [LICENSE](LICENSE).

## What Aditya wrote or decided

Quoted from the record; a summary of his account, not a substitute for it.
- **The acceptance tests**, 19 tests in [tests/acceptance/](tests/acceptance/README.md), committed
  as `c70c8019` before any implementation. In his words: "I wrote the test myself". Three methods
  were added by Claude at his request and are marked "Added by Claude" in the files.
- **The contract:** the H1–H5 conditions, the gate rules, expiry, loop budgets, the labelling
  rules, the case types, the metrics, the D4 and D6 pass marks and the split protocol
  ([packet/gates.md](packet/gates.md)). Transcribed verbatim from his worksheet.
- **The predictions** P-01 to P-03, and his marks for all three
  ([PREDICTIONS.md](PREDICTIONS.md)), and the pre-mortem PM-1 ([packet/pre-mortem.md](packet/pre-mortem.md)).
- **Reviews:** the brief and data-boundary judgments, review round 1 of the training sample, the
  label review of the held-out set, and the decisions D-01 and D-02.
- **Reflection and decision (drafts, 2026-12-20, pending his review):** his two retrospective
  FRICTIONAL entries, transfer reflection 10.1, 10.2 and Memo B (NARROW), and his sign-off position
  (audit note 9.6). The first-person text is his; Claude placed it and added marked evidence links.
- **After R2:** his judgments on all 14 findings, his prediction results, his PM-5 hand comparison
  and his Gap Account decisions ([packet/audit-note.md](packet/audit-note.md)).
- **By his account:** the training run, and the controlled-failure demonstration as the fictional
  coordinator.
- **The earlier films:** the October pitch and the November plan ([final-project-film/ (course base 5a2d1cb)](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c/fall-2026/aditya-r/final-project-film/README.md),
  [final-project-film-2/ (course base 5a2d1cb)](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c/fall-2026/aditya-r/final-project-film-2/README.md)).

## What Claude contributed

Claude Opus 5.5 (`claude-opus-5-5`) in Claude Code (VS Code extension), 2026-12-16 to 2026-12-20.
Commits that Claude made carry a `Co-Authored-By: Claude` trailer.
- **Code:**
  - the `daythread/` core;
  - the data generator and leakage checks (`data/`);
  - the training pipeline (`train/`);
  - the evaluation code (`eval/`), including the frozen final pipeline;
  - the FastAPI server (`server/`) and the React dashboard (`web/`);
  - `start.sh` and `scripts/model_package.py`.
- **Tests:** the AI-authored reference suite (`tests/claude/`, 67 tests), the unit and server
  tests, and the three marked methods in the acceptance tests.
- **Data:** all training and development sentences, generated from templates written by Claude
  and revised after Aditya's review.
- **Documents:** the drafts of the packet documents, with Aditya's judgments transcribed and his
  fields left blank; the README, VERIFICATION, FRICTIONAL entries labelled as Claude's
  observations, and this file.
- **Not Claude's:** the held-out sentences. A separate, isolated Claude Code session generated
  them, started by Aditya, from a prompt Claude drafted. The development session never saw them
  before the final evaluation.
- **Also not this session's:** the stranger-run observations report
  ([runs/stranger-run/2026-12-19/STRANGER-RUN-OBSERVATIONS.md](runs/stranger-run/2026-12-19/STRANGER-RUN-OBSERVATIONS.md)).
  A separate Claude Code session (Claude Opus 5.5) wrote it on the tester's machine, after running
  the installation, the model check and the four test suites there. It is copied unchanged. The
  development session wrote the index, STRANGER-RUN.md and the README changes that followed.

## Stranger-run evidence

[runs/stranger-run/2026-12-19/](runs/stranger-run/2026-12-19/INDEX.md) holds eight screenshots and
one report from the run on 2026-12-19, copied unchanged from the files Aditya supplied; SHA-256 in
[SHA256SUMS](runs/stranger-run/2026-12-19/SHA256SUMS).
- **The tester:** Kshitij, a friend of Aditya, who did not help build DayThread (Aditya's account).
- **The screenshots:** taken on his machine. They show his computer name, user folder and browser.
- **Who did what:** the Claude Code session on his machine did the install and the tests; by
  Aditya's account, Kshitij did the dashboard workflow.

### Rough code split (line counts, 2026-12-18)

| Part | Lines | Author |
|---|---:|---|
| Acceptance tests (`tests/acceptance/*.py`) | 552 | Aditya, with 3 methods by Claude (marked) |
| Python application, data, training, evaluation, server, scripts | 4,700 | Claude |
| Other tests (`tests/claude`, `tests/unit`, `tests/server`) | 1,746 | Claude |
| Dashboard source, excluding generated UI components | 1,325 | Claude |
| shadcn/ui component files (`web/src/components/ui/`) | 800 | generated by the shadcn CLI from its registry (MIT), adjusted by Claude |

## Third-party software and models

Licenses as recorded in the installed package metadata (2026-12-18) or the source's licence file.
Third-party code and assets **copied into this folder** (the packages bundled in `web/dist/`, the
shadcn/ui components, the Geist font and the base model inside the Drive archive) are listed with
their full license texts in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md) (generated 2026-12-20,
R2-14).

| Component | Version | License | Use |
|---|---|---|---|
| `distilbert/distilroberta-base` | revision `fb53ab88…` | Apache-2.0 (Hugging Face API, checked 2026-12-16) | base model; downloaded, never committed |
| PyTorch | 2.15.0 | Apache-2.0 (package metadata) | training and inference |
| Hugging Face Transformers, tokenizers, safetensors, huggingface_hub | 5.27.1, 0.23.3, 0.8.0, 2.7.0 | Apache-2.0 | model loading and training |
| NumPy | 2.5.5 | BSD-3-Clause (with bundled MIT, 0BSD, Zlib parts) | training |
| FastAPI, Pydantic | 0.128.0, 2.14.4 | MIT | local API |
| Uvicorn, Starlette, httpx | 0.40.0, 0.50.0, 0.29.0 | BSD-3-Clause | server; httpx in tests only |
| React, Vite, Tailwind CSS, Recharts, shadcn/ui, Base UI, lucide-react | see [web/package.json](web/package.json) | MIT / ISC | dashboard (build committed in `web/dist/`) |
| Geist font | via `@fontsource-variable/geist` | OFL-1.1 | dashboard font |
| Frictional | `nikbearbrown/frictional` @ `ad1df6f` | no licence file in that revision | external review tool only; no code copied |
| Course repository | `nikbearbrown/info-7375-prompt-engineering-for-generative-ai` | MIT | requirements, chapter and templates read; no code copied |

## Data

All sentences in this project are synthetic: fictional people, written by Claude, reviewed by
Aditya. There is no real care data, résumé, contact or conversation. The private practice set and
the held-out sentences stay outside the repository ([packet/data-boundary.md](packet/data-boundary.md)). The
stranger-run screenshots show only the synthetic client from the Controlled Failure Lab.

## This project's license

MIT for this folder's original source code: the Python files (Aditya, 2026-12-16) and the original
React and TypeScript dashboard code (Aditya, 2026-12-20, "to the extent I have the rights to license
it"). [LICENSE](LICENSE) states the scope and the exclusions. Third-party components keep their own
licenses ([THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md)).
