# Sources

What this project used, who wrote what, and the licenses. Written by Claude Code on Dec 18 and
19, 2026 from the files in the repository; Deepak's words are quoted from the tracker. Full
license entries: [`ATTRIBUTION.md`](ATTRIBUTION.md) and [`NOTICE`](NOTICE). The project's code
is under the Apache License 2.0 ([`LICENSE`](LICENSE)).

## Models and services

| What | Used for | Terms |
|---|---|---|
| Meta Model API, `muse-spark-1.3` | S1 (reads the figure, plans its parts) and Explore's answers | the Meta Model API terms |
| Meta Model API, `sam-3.1` | S2 and Fix outline (segments each part) | the Meta Model API terms |
| Meta Model API, `muse-voice-transcribe-1.0` | spoken questions, speech to text | the Meta Model API terms |

All calls go through the backend, the permission table, the budget stop and the ledger
([packet/action-surface-map.md](packet/action-surface-map.md)). Spend: $5.533716 over the live
ledger by Dec 18, 2026 (`eval/live/ledger.jsonl`; `python3 scripts/tracker.py spend`).

## Libraries and assets

From [`ATTRIBUTION.md`](ATTRIBUTION.md), which holds the full entries:

| What | License |
|---|---|
| MediaPipe Hand Landmarker model (`apps/web/public/models/hand_landmarker.task`) | Apache License 2.0 |
| `@mediapipe/tasks-vision` 1.1.0 and its wasm | Apache License 2.0 |
| `meta-sam-parser` 0.1.0 (decodes SAM 3.1's masks) | SAM License (not an open-source license) |
| liblouis 3.39.0, installed on the system, run as `lou_translate` | GPL-3.0-or-later (tools), LGPL-2.1-or-later (library) |
| Literata and Atkinson Hyperlegible Next fonts | SIL Open Font License 1.1 |
| Vignette Bloom (the landing page's background art) | MIT |
| Python and JavaScript packages | pinned in `services/api/uv.lock` and `apps/web/package-lock.json`, installed from their registries, not distributed here; each under its own license (direct dependencies below) |

`meta-sam-parser` is under Meta's SAM License, which binds whoever installs it, including trade
controls and no reverse engineering; anyone who redistributes it must include its license
(`NOTICE`). liblouis is installed on the system and not distributed here (`NOTICE`).

### Direct dependencies and their licenses

Versions as installed on Dec 19, 2026; licenses from each package's own metadata
(`importlib.metadata` in `services/api`, each `node_modules/<name>/package.json` in `apps/web`).

Python, `services/api/pyproject.toml` (runtime):

| Package | Version | License |
|---|---|---|
| fastapi | 0.162.0 | MIT |
| uvicorn | 0.54.0 | BSD-3-Clause |
| pydantic | 2.14.1 | MIT |
| pyyaml | 6.0.3 | MIT |
| numpy | 2.4.6 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| opencv-python-headless | 5.0.0.93 | Apache 2.0 |
| shapely | 2.2.0 | BSD-3-Clause |
| httpx | 0.28.1 | BSD-3-Clause |
| pillow | 13.0.0 | MIT-CMU |
| python-multipart | 0.0.32 | Apache-2.0 |
| cairosvg | 2.9.1 | LGPL-3.0-or-later |
| pypdf | 6.21.4 | BSD-3-Clause |
| pypdfium2 | 5.14.0 | BSD-3-Clause, Apache-2.0, and its dependencies' licenses |
| meta-sam-parser | 0.1.0 | SAM License |

Python, dev group: pytest 9.1.1 (MIT), hypothesis 6.170.9 (MPL-2.0), jsonschema 4.26.0 (MIT),
ruff 0.17.2 (MIT), mypy 2.4.0 (MIT), types-pyyaml 6.0.12.20260906 (Apache-2.0), httpx2 2.16.0 (BSD-3-Clause),
types-shapely 2.1.0.20260728 (Apache-2.0).

JavaScript, `apps/web/package.json`:

| Package | Version | License |
|---|---|---|
| @mediapipe/tasks-vision | 1.1.0 | Apache-2.0 |
| react, react-dom | 19.3.1 | MIT |
| ajv | 8.20.0 | MIT |
| zod | 4.6.7 | MIT |

JavaScript, devDependencies: vite 8.3.7, vitest 5.0.5, eslint 10.13.0, @eslint/js 10.0.1,
typescript-eslint 8.72.0, eslint-plugin-react-hooks 7.1.1, @vitejs/plugin-react 6.1.2,
@testing-library/react 16.3.3, jsdom 30.1.3, fast-check 4.10.2, globals 17.13.0,
json-schema-to-typescript 16.0.0, @types/node, @types/react, @types/react-dom (all MIT);
typescript 6.0.3 (Apache-2.0); yaml 2.9.1 (ISC).

## Figures and data

| What | License |
|---|---|
| `fixtures/heart.png` (ZooFari, Wikimedia Commons) | CC BY-SA 3.0 |
| `fixtures/eval/brain_lobes.png` (BruceBlaus, Wikimedia Commons) | CC BY 3.0 |
| `fixtures/eval/flower.png` (Mariana Ruiz, Wikimedia Commons) | Public domain |
| `fixtures/eval/japan_regions.png` (Bigmorr, Wikimedia Commons) | CC BY-SA 4.0 |
| `fixtures/control/banana.png` (Evan-Amos, Wikimedia Commons) | CC BY-SA 3.0 |
| Synthetic figure, test sheet, golden regions | own work |
| Voice clips in `fixtures/audio/` | made with macOS `say`; Apple's terms for its system voices |

Every source, with its label, retention and consent: [packet/data-boundary.md](packet/data-boundary.md).

## Guidance and code adapted from elsewhere

| What | Source | Date |
|---|---|---|
| `scripts/course_packet_validator.py`, copied unchanged | the INFO 7375 course repository, `lessons/15-supervised-capstone/code/main.py`, commit `fa20c7084368105133747b5e04375b6d5ac1ee7b` (https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai) | Dec 17, 2026 |
| Tactile design constants in `config/tactile_rules.yaml` | the sources cited in that file and in `RULES.md` | Oct 24, 2026 |
| Meta API request shapes | the Meta Model API docs, read for the spikes in `spikes/` (`PLAN.md` section 17) | Oct 24 to Oct 29, 2026 |

## Who wrote what

What Deepak contributed, in his words (Dec 18, 2026, tracker rev 581):

> The project design, tracker decisions, review and physical testing were my contributions. Claude Code wrote most of the implementation, approximately 70 to 90 percent by my estimate.

What Claude contributed:

- **Claude Code, as the coding assistant, across the build.** Every commit in the repository
  carries the line `Co-Authored-By: Claude`, and all are authored as `DeepakKTS` (`git log`,
  Dec 19, 2026: 359 of 359 at `a7d0ad7`).
- **The AI reviews in `docs/review/`** (Nov 3, 2026): `JUDGE.md` and `QA.md`, written by
  fresh-context AI agents, not people, and `TRIAGE.md`, the main Claude Code session's triage of
  them with Deepak's calls in it.
- **This final-project session** (from Dec 17, 2026): the requirements matrix, the three
  code changes, the held-out runners, the redaction of the evidence logs and the packet drafts.
  The code changes and the held-out work were each approved by Deepak before their commit; the
  packet commits of Dec 19 were made under his instruction to commit each finished piece,
  without his review of each. Also the claim checks of the packet documents
  against the files, made by Claude Code with fresh-context subagents on Dec 19, 2026. The
  held-out questions, the decisions and every "Deepak's words" section are his. The three
  contracts and their tests were written by Claude Code from Deepak's decisions (his answer,
  "Claude typed, I decided", tracker rev 648).
- **Dec 20, 2026, after the last review:** `REPORT.md`, the README's "Start here" block and
  "Repository files" section, the layout of `packet/transfer-reflection.md` around Deepak's
  Dec 20 answers, and the move of the decision evidence and the reviewer prompt from
  `packet/drafts/` to `packet/evidence/`, under Deepak's instruction that day to apply the
  review's fixes and republish (decision "INFO 7375: Dec 20 presentation fixes and republish").
  The quotes kept are unchanged; the README's recording answers (tracker revs 669 to 671) are
  now summarized under its table instead of quoted in it.
- **`CLAUDE.md` and `SKILLS.md`**, in the repository since its first commit (`8cf10c9`, Oct 24,
  2026): the instructions and task guides the Claude Code sessions worked under.

Contribution estimate, in Deepak's words (item 14, Dec 18, 2026, tracker rev 574; one em dash
replaced with a comma at his choice, rev 583):

> My contribution was primarily in project design. I shaped the problem, defined what the system should demonstrate, and focused the design on evidence-grounded answers, appropriate refusals, and the limits of what a figure can establish.
>
> In terms of code, Claude Code wrote most of it, approximately 70 to 90 percent by my estimate. My contribution was the design, the decisions recorded in the tracker, reviewing each change before it was committed, and the physical testing.
>
> I am describing my contribution as project design, decision-making, review and testing rather than claiming that I personally wrote code I did not write.

On Dec 19, 2026 Deepak added (tracker rev 678): "Claude Code helped implement the software and a
separate Claude conversation reviewed implementation reports and helped draft instructions."

## The demo recording

Not in this repository. Its closing credits (2:45 to 2:51), as read from its frames on Dec 19,
2026:

> Muse Spark, SAM 3.1 and Muse Voice Transcribe are Meta models. Heart diagram-en.svg by ZooFari, CC BY-SA 3.0, via Wikimedia Commons. Resized and placed on a white background; the heart sheet shown is an adaptation, also CC BY-SA 3.0. Blausen 0111 BrainLobes.png by BruceBlaus (Blausen.com staff, Medical gallery of Blausen Medical 2014), CC BY 3.0, via Wikimedia Commons. Fonts: Literata and Atkinson Hyperlegible Next (SIL OFL 1.1). Narration: synthetic voice (Kokoro-82M, af_heart). Music: ambient bed made for this video.

## Course AI policy

https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/ai-policy.md
(given by Deepak, Dec 18, 2026, tracker rev 581).
