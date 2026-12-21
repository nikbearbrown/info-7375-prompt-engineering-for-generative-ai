# Data boundary

INFO 7375 final project packet, document 2 of 10. It describes branch `final/info7375`. Drafted
by Claude Code on Dec 18, 2026 at commit `d338fef` from the files in the repository, and checked
against the files on Dec 19, 2026 at `5ada1d8` (none of the files it describes changed between
the two) and again at `4dc30bb`. The People rows use Deepak's answers of Dec 19, 2026 (tracker
revs 603, 604 and 608). Every source and file the system reads, stores or sends, with its
label, license, retention and deletion. Licenses are copied from
[`ATTRIBUTION.md`](../ATTRIBUTION.md). Where a fact is not in the repository, the entry says
unknown.

Labels: the assignment's five (public, synthetic, internal, personal, unknown), plus two this
document adds to be exact: credential (the API key) and generated (files the system makes).

Related: [action-surface-map.md](action-surface-map.md) (what is read, written and sent),
[brief.md](brief.md).

## Figures

| Source | Label | License (from `ATTRIBUTION.md`) | In the repo | Retention and deletion |
|---|---|---|---|---|
| `fixtures/heart.png` (Heart diagram-en.svg, ZooFari, Wikimedia Commons) | public | CC BY-SA 3.0. Share-alike applies to every sheet, regions file and recording made from it | yes | kept in git |
| `fixtures/eval/brain_lobes.png` (Blausen 0111 BrainLobes.png, BruceBlaus) | public | CC BY 3.0 | yes | kept in git |
| `fixtures/eval/flower.png` (Mature flower diagram.svg, Mariana Ruiz) | public | Public domain | yes | kept in git |
| `fixtures/eval/japan_regions.png` (Eight regions of Japan (en).svg, Bigmorr) | public | CC BY-SA 4.0, share-alike | yes | kept in git |
| `fixtures/control/banana.png` (Banana-Single.jpg, Evan-Amos), SAM diagnostic only | public | CC BY-SA 3.0 | yes | kept in git |
| `eval/heldout/heart.heic`: `fixtures/heart.png` converted to HEIC by macOS `sips` on Dec 18, 2026, for held-out case H-S0-2 | public (derived from the heart) | CC BY-SA 3.0, as the heart (`ATTRIBUTION.md`, "eval/heldout/heart.heic") | yes, since `d338fef` | kept in git |
| The 17 other eval figures in `spikes/eval-figures.md` | public | listed there by URL with their licenses | no, URLs only | not stored |
| The private test figure | unknown license: "not openly licensed" (`ATTRIBUTION.md`, "Not stored here") | not openly licensed | no. Git-ignored as `fixtures/private/` and `fixtures/recorded/private_*` (`.gitignore:27-28`). `git log --all` on those paths shows no commit (checked Dec 18, 2026). They exist in the local working tree as ignored files, so a Canvas zip must be built from git, not from the folder. `eval/plan/` keeps its counts only | local only |
| `fixtures/synthetic/` (figure, 26 masks, regions, truth) | synthetic | own work, the project's license | yes | kept in git |
| `fixtures/regions/golden.json`, `cases.json` | synthetic | own work | yes | kept in git |
| `spikes/tracking/test-sheet.pdf` | synthetic | own work | yes | kept in git |
| A teacher's uploaded figure, in use | unknown (depends on the figure; the teacher is responsible for its license) | n/a | no: `data/figures/` is git-ignored (`.gitignore:10`) | until someone deletes `data/` by hand. No delete route exists (`services/api/app/routes/figures.py`) |

Derived files carry their figure's license (`ATTRIBUTION.md`, "Derived from the figures above"):
the S2 reference masks in `eval/s2-bakeoff/*/reference/`, the regions files in
`fixtures/pipeline/` and `fixtures/qa/`, the screenshots in `docs/submission/screenshots/`, and
the published sheets in `site/sheets/`. Of the UI review screenshots in `docs/review/ui/`, the
`app-*` ones show the synthetic figure (own work) and the `site-*` ones carry what the site's
pages carry: the heart, the brain and the Vignette Bloom background (MIT) (`ATTRIBUTION.md`,
"The UI review screenshots").

## Model outputs and logs

| Source | Label | License or terms | Retention and deletion |
|---|---|---|---|
| `fixtures/recorded/` (437 tracked files, Dec 18, 2026: 435 recordings and 2 index files, `png_pixels.json` and `replays.json`): real Meta responses on the public figures, with headers dropped and images replaced by a hash (`services/api/app/meta/record.py:3-5`) | internal (model output on public figures) | each carries its figure's license (`ATTRIBUTION.md`, "Recorded model answers"). The 15 `heldout_ask_*` files (Dec 18, 2026) are on the heart and the Commons brain, and `ATTRIBUTION.md` names them | kept in git, never overwritten (`record.py:136-139`) |
| `eval/live/ledger.jsonl`: one line per live Meta call, 1,053 lines on Dec 18, 2026 | internal | none | kept in git. A question is described by its length only (`services/api/app/meta/live_client.py:415`) |
| Server logs (JSON lines on stderr, `services/api/app/logs.py:46-50`) | internal | none | not written to a file by the app |

## Questions, voice and evaluation sets

| Source | Label | Who made it | Retention |
|---|---|---|---|
| `eval/qa/questions.jsonl` (73 lines) | synthetic | authored for this project; first committed in `6648ec8` (Oct 30, 2026) with 58 questions, a commit co-authored with Claude Code. Which person or tool wrote each question: unknown | kept in git |
| `eval/heldout/model-questions.md` (15 questions) | synthetic | Deepak's words, frozen in `f1e4c39` (Dec 18, 2026) | kept in git |
| `eval/heldout/deterministic-cases.md` | synthetic | written by Claude Code from its reading of the code; D1 to D5 are Deepak's cases (`f1e4c39`) | kept in git |
| `fixtures/audio/*.wav` (4 clips) | synthetic | made with the macOS `say` command on Oct 27 and Oct 30, 2026. "The voice is Apple's macOS speech synthesis, so Apple's terms for its system voices apply." (`ATTRIBUTION.md`) | kept in git |
| `eval/voice/record-list.md` | synthetic | sentences to record; no recording of them is in the repo | kept in git |

## People

| Source | Label | Consent | Retention |
|---|---|---|---|
| Gate B touch data, `eval/gate-b/touch-test-2026-11-04T19-54-20-482Z.json` (45 touches, Nov 4, 2026) | personal: Deepak's own hand (not recorded in `eval/gate-b/`; Deepak, Dec 19, 2026, rev 603, to "Were all 45 Gate B touches your own hand?": "Yes"), human observation | Deepak's own data, given by him. On Dec 18 (rev 579) he had written: "I should not make either claim without checking the recording and test records." | kept in git. Videos are git-ignored (`.gitignore:21`, `:33`) |
| The demo recording, `Talking_Tactile_draft_720p.MP4` | personal: Deepak only (Deepak, Dec 19, 2026, rev 604, to "Is anyone other than you in the demo recording?": "No, only me"). The narration is a synthetic voice, by the recording's credits: "Narration: synthetic voice (Kokoro-82M, af_heart)." (Deepak's answer on his voice: "Not verified.", rev 670) | Deepak's own data, given by him | not in git (MP4 git-ignored, `.gitignore:33`) |
| Personas in [brief.md](brief.md) | synthetic | fictional, and said to be fictional | kept in git |

No student or teacher data is in the repository. No blind student or teacher has tested the
system (`README.md`, Limitations).

## Credentials and generated files

| Source | Label | Where | Retention |
|---|---|---|---|
| The Meta API key | credential | `services/api/.env`, git-ignored (`.gitignore:1-2`); read by the backend only (`services/api/app/paths.py:15`). The pre-commit hook refuses a staged key (`scripts/check_secrets.py`) | never shipped, never in a zip |
| `data/` (stage outputs, `jobs.sqlite`, published versions) | generated | git-ignored (`.gitignore:10`) | until deleted by hand |
| `dist/`, `node_modules`, `services/api/.venv`, caches | generated | git-ignored | rebuilt from the lock files |

## On the phone

| Source | Label | What happens to it |
|---|---|---|
| Camera frames | personal (the student's hand) | processed in a Web Worker on the phone (`apps/web/src/workers/hand.worker.ts`). No code path sends a frame anywhere (code inspection, Dec 18, 2026: the Explore page's only requests are the published sheet, `/api/transcribe` and `/api/ask`). In camera mode, `apps/web/e2e/explore_e2e.py` refuses every request that is not to this machine and prints the requests the page made by path (`:23-28`). No test asserts that no frame reaches the backend |
| Question audio | personal (the student's voice) | sent to the backend, then to Muse Voice Transcribe. Not retained: a question leaves no audio, transcript or question text in the data dir, the job database, the ledger, temporary files or the logs (`services/api/tests/test_ask_retention.py:66`, in `make check`). The ledger line holds no question content: the figure id's first 12 characters, "question audio" and the number of keywords (`live_client.py:384`). With `META_RECORD` set, a recording keeps the request with the audio replaced by a hash (`record.py:3-5`) |
| Question text | personal | sent to the backend, then to Muse Spark. Not retained (the same test). The ledger keeps its length only. With `META_RECORD` set, a recording keeps the text in the prompt |
| The published sheet | generated (derived from the figure) | kept in the browser's `localStorage` for offline use (`apps/web/src/explore/loader.ts:3`) |

The Meta Model API's own retention of what it is sent: unknown. It is not stated in this
repository.

## How someone affected can contest a result

- The teacher: every part is unchecked until the teacher checks it, and can be renamed,
  described, merged, deleted, outlined again or left unchecked before publishing
  ([gates.md](gates.md)).
- The student: a question the figure cannot answer is sent to the teacher with a fixed sentence,
  "This figure does not show that. Ask your teacher." (`services/api/app/ask.py:41`, used by `final()` at `:280`).
- A published version is never overwritten. A corrected sheet is a new version.
