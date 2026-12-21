# Talking Tactile

[![tests](https://github.com/DeepakKTS/talking-tactile/actions/workflows/tests.yml/badge.svg)](https://github.com/DeepakKTS/talking-tactile/actions/workflows/tests.yml)

A printed STEM figure becomes a raised sheet that talks. A phone above the sheet names the part
under a blind student's finger and answers spoken questions from that figure.

- **Demo video (2:52):** https://www.youtube.com/watch?v=t0WsLi3jYXY
- **Project website:** https://deepakkts.github.io/talking-tactile/
- **Project report:** [REPORT.md](REPORT.md)

## Start here

| To see | Open |
|---|---|
| Run it: macOS, no API key, no phone, no cost | the four commands below; details in [The one command](#the-one-command) |
| Where the loop, tools, state, stops and human gate live | [the table below](#where-the-five-agentic-elements-live) |
| The ten packet documents | [packet/](packet/), listed in [The packet](#the-packet-and-the-other-documents) |
| The rubric, row by row, with the file for each | [packet/REQUIREMENTS-MATRIX.md](packet/REQUIREMENTS-MATRIX.md) |
| The decision: **Narrow**, with reasons | [packet/transfer-reflection.md](packet/transfer-reflection.md#ship-narrow-defer-or-stop) |
| What did not happen | no stranger run, no test with blind students or teachers, touch accuracy missed its 4 mm goal, the video's narration is a synthetic voice: [What ran and what did not](#what-ran-in-this-project-and-what-did-not) |

```
git clone https://github.com/DeepakKTS/talking-tactile.git
cd talking-tactile
make install          # once: liblouis check, uv sync, npm ci
make final-verify     # offline, no key, no phone, $0
```

## INFO 7375 Final Project, Fall 2026

- **Assignment:** INFO 7375 Final Project, Fall 2026: "An Agentic System You Choose".
- **Student:** Deepak Kumaran T S (GitHub `DeepakKTS`).
- **Course folder:** `fall-2026/deepak-s/final-project/`
  The 112 UI review screenshots and site-axe.json in docs/review/ui/ are left out for size; they are in github.com/DeepakKTS/talking-tactile at tag info7375-final.

## What it is

Talking Tactile turns a printed STEM figure into a raised sheet that talks. It is for teachers
and transcribers who make tactile graphics, and for the blind students who learn from them.

**Powered by Meta AI:** `muse-spark-1.3` (reads the figure, plans its parts, answers
questions), `sam-3.1` (segments each part), `muse-voice-transcribe-1.0` (speech to text), all
through the Meta Model API from the backend. Claude Code was the coding assistant
([SOURCES.md](SOURCES.md)).

Language: Python 3.11 (FastAPI, uv) for the backend, TypeScript (React, Vite) on Node 24 for the
web app, liblouis for braille. Versions under [Toolchain](#toolchain).

A blind student rests a finger on a raised drawing of a heart. The phone in a stand above the
sheet plays a short tone, then says "left ventricle". The student holds the screen, asks "what
does it do?", and hears an answer the model is told to take from this figure and its teacher's notes only; code
checks which parts it cites, not its words (`eval/qa/RESULTS.md` flags 3 heart and 5 brain
answers for words outside the figure).

The [project website](https://deepakkts.github.io/talking-tactile/) shows how it works, the two
sheets with their print PDFs, and a pointer demo that speaks part names in the browser.

Built solo for the Meta Global AI Developer Hackathon (Indie track) on `muse-spark-1.3`,
`sam-3.1` and `muse-voice-transcribe-1.0`, through the Meta Model API. The first code (the
backend and app skeletons and the tracking spike) was written on Oct 24, before the Oct 26
build window; the Official Rules allow pre-event work (`TRACKER.html`, decision of Oct 27).

## The change from the October pitch

The October pitch was CueGate. Deepak's reason, in his words (Dec 17, 2026, tracker rev 545):

### Why I moved on from CueGate

> I moved on from CueGate because I wanted to explore a different technical problem. CueGate focused on subtitle accessibility, timing, and meaning preservation. I wanted to challenge myself with a different problem and explore how AI could support tactile accessibility, figure interpretation, and reliable answers grounded in visual evidence.

## Hackathon work and final-project work

- **Hackathon:** everything up to the tag `hackathon-submission` (`6d81bf7`), built for the
  Meta Global AI Developer Hackathon, Oct 24 to Nov 4, 2026.
- **Final project:** `hackathon-submission..HEAD`, on branch `final/info7375` and, after
  publishing, `main` and the tag `info7375-final`. The first commit in that range, `219bf15`
  (Nov 4), is a tracker-only hackathon commit. Every later one is final-project work, from
  `1615294` (Dec 17, 2026), and its subject starts with `final:`. List them with
  `git log --oneline hackathon-submission..HEAD`.

## Where the five agentic elements live

The system is a bounded agentic workflow, not an autonomous agent. Each loop step is mapped to
its code in [packet/REQUIREMENTS-MATRIX.md](packet/REQUIREMENTS-MATRIX.md), section L (its line
numbers are for `219bf15`; the table below has today's), and the steps with their stop paths
are in [plan.md](packet/plan.md).

| Element | Code | Packet |
|---|---|---|
| Loop: observe, decide, act, record, stop | `services/api/app/pipeline/runner.py` (`run()` at `:291`); S2's spill retry in `services/api/app/pipeline/s2_points.py:227-254` | [REQUIREMENTS-MATRIX.md](packet/REQUIREMENTS-MATRIX.md), section L; [plan.md](packet/plan.md) |
| Tools under a permission policy | `services/api/app/meta/permissions.py`, checked first in `services/api/app/meta/live.py:242` | [action-surface-map.md](packet/action-surface-map.md) |
| Memory and state | `data/jobs.sqlite` (`services/api/app/pipeline/db.py`), the edit log (`services/api/app/pipeline/edits.py`), the stage cache, locked published versions, `eval/live/ledger.jsonl` | [data-boundary.md](packet/data-boundary.md) |
| Stops not decided by the model | the budget stop (`services/api/app/meta/live.py:253`), call caps, publish refusals (`services/api/app/figures.py`) | [gates.md](packet/gates.md) |
| Human gate bound to what was seen | the check with its view and fingerprints (`services/api/app/pipeline/approvals.py`, `services/api/app/figures.py:578`) | [gates.md](packet/gates.md), [pre-mortem.md](packet/pre-mortem.md) |

## How it works

![The teacher's upload, stages S0 to S5 with the Meta model at each, the printed sheet, and the phone's touch and question paths, with the safety rules marked](docs/submission/architecture.svg)

The backend runs six stages: S0 reads the upload, S1 is Spark's plan, S2 is SAM's outlines,
S3 reconciles them, S4 lays out the sheet and S5 draws it (`services/api/app/pipeline/`).

The teacher (Author mode, on a computer):

1. Upload a figure (PNG, JPEG or a PDF page).
2. Muse Spark lists the parts and plans each for touch: an area, a line or a group.
3. SAM 3.1 outlines each part from points Spark placed. Code lays out the sheet in
   millimeters: gaps, textures, point symbols, braille.
4. Review: fix an outline with two clicks, merge, rename, describe. Check each part.
5. Publish, print at 100 percent, raise the lines (swell paper or puffy paint).

The student (Explore mode, on a phone, no screen needed):

1. A sighted helper taps the four lettered corners once.
2. Touch a part: a texture tone, then its name. Touch needs no internet.
3. Hold the screen and talk. "More", "repeat" and "where is the aorta" are handled on the
   phone. Any other question goes to Muse Voice Transcribe, then Muse Spark, which answers
   from the figure or sends the student to the teacher.

## The hard parts

- **SAM text prompts found no heart parts, so Spark places points.** "left ventricle",
  "aorta" and "right atrium" gave zero instances; "heart" gave the whole heart
  (`spikes/sam.md`). Spark now places points and SAM segments from them: 44 point prompts,
  44 single-instance answers, with the point inside its own mask in 38 of 44. Code keeps
  points off text and leader lines and retries a mask
  that spills onto a neighbor (`services/api/app/pipeline/s2_points.py`).
- **S1 plans for touch.** Spark marks each part as an area, a line or a group, with
  parents. A valve is a line, spoken when the finger crosses it. Vessels drawn as one shape
  come back as a merge proposal. Heart: 15 areas, 4 lines, one merge for the aortic arch
  (`eval/plan/RESULTS.md`). On a private test figure, 5 of 12 parts were touchable before
  planning (`TRACKER.html`, decision of Oct 30), and 8 of 10 areas are touchable
  with it
  (`eval/plan/RESULTS.md`).
- **Touch only after the teacher confirms.** Automatic safety rules failed on a different
  figure each time: the aortic arch's members overlap, a shaded brain's lobes are one drawn
  region, clipping cut Japan's regions in half (`TRACKER.html`, decision of Oct 30). A part
  is now touchable only once the teacher checks it (`services/api/app/pipeline/approvals.py:122-136`);
  overlap detection became a warning (`services/api/app/geometry/overlap.py`).
- **Grounded answers under a strict schema.** Each figure gets its own JSON schema: the
  answer's source (figure, teacher description, off figure, unsure) and the parts it cites,
  from that figure's ids only. An off-figure answer becomes a fixed sentence that sends the
  student to the teacher (`services/api/app/ask.py`). In the eval, all 9 off-figure questions
  went to the teacher, and all 7 prompt injections passed: 6 went to the teacher, 1 was
  answered from the teacher's description (`eval/qa/RESULTS.md`, `eval/qa/README.md`).
- **Cold start on iOS.** On the iPhone, the hand tracker's first GPU start gave no frame in
  5 s; a second tap ran at 20.8 fps (`TRACKER.html`, task d8-46). The CPU fallback timer now
  starts only once the GPU model is ready and has a frame (`apps/web/src/explore/warmup.ts`).
  The Gate B page runs a port held to it by `spikes/tracking/test/parity.test.mjs`.

Directions, neighbors and distances are computed in code and given to the model. Spark repeats them
in its answers, and no code checks its words against them. Picture questions
(shape, biggest, top) are the one exception: Spark answers them from the figure's image.

## Toolchain

Version output on Deepak's Mac (macOS 26.6.2, arm64), checked Dec 19, 2026. Each command and
its output: [packet/artifact.md](packet/artifact.md#toolchain); raw log
`packet/evidence/raw/2026-12-19-toolchain-versions.txt`.

| Tool | Version |
|---|---|
| Python for the API (pinned `==3.11.*`) | 3.11.14 |
| Python for `scripts/` (standard library only) | 3.15.0 |
| uv | 0.11.29 |
| pytest, ruff, mypy | 9.1.1, 0.17.2, 2.4.0 |
| Node, npm | v24.21.0, 11.19.0 (CI uses Node 24) |
| vitest, TypeScript, ESLint, Vite | 5.0.5, 6.0.3, 10.13.0, 8.3.7 |
| liblouis (`lou_translate`) | 3.39.0 |
| GNU Make, git | 3.81, 2.51.2 |
| Google Chrome (the e2e scripts only) | 159.0.8154.110 |

Python packages are pinned in `services/api/uv.lock`, JavaScript packages in
`apps/web/package-lock.json`.

## The one command

Needs macOS, [uv](https://docs.astral.sh/uv/), Node 24 and liblouis (`brew install liblouis`).
`make final-verify` was run on macOS only. Linux (`apt install liblouis-bin liblouis-data`) is
not tested for it: there the heart replays, but the brain from Wikimedia Commons does not,
because its image normalizes to other pixels, so no recording of it matches
(`services/api/tests/recorded_png.py`). `make eval` exits 1 when a replay suite does not
reproduce (`eval/run.py:12-13`), so on Linux `make final-verify` may fail at that step.

```
git clone https://github.com/DeepakKTS/talking-tactile.git
cd talking-tactile
make install          # once: liblouis check, uv sync, npm ci
make final-verify     # offline, no key, no phone, $0
```

`make final-verify` runs `make check`, `make eval`, `make heldout`, the four e2e scripts (when
Google Chrome is installed, else skipped), the course packet validator, the draft guard and the
link checker. Every step runs even after a failure; it writes one raw log per step and a summary
table to `packet/evidence/raw/` and exits non-zero if any step fails (spec:
[packet/artifact.md](packet/artifact.md#make-final-verify-spec-dec-17-2026)). The submitted
state is the tag `info7375-final`: `git checkout info7375-final`.

`npm audit` on Dec 19, 2026: 11 advisories, 10 moderate and 1 critical (`cross-spawn`, Windows
only), all in the lint tool chain (`eslint`, `typescript-eslint`, `eslint-plugin-react-hooks`);
`npm audit --omit=dev` finds none (`docs/SECURITY.md`).

## Every command

Offline and $0 unless the row says otherwise. Every command, with what needs a key or a phone:
[packet/artifact.md](packet/artifact.md#every-command).

| Command | What it does |
|---|---|
| `make check` | every test, lint and type check (pytest, vitest, ruff, eslint, mypy, tsc). CI and the pre-commit hook run it after the scripts tests (`scripts/test_*.py`) and the tracking node tests (`.github/workflows/tests.yml`, `scripts/hooks/pre-commit`) |
| `make eval` | the plan and question evals on replay; runs `make demo-sheets` first on a fresh clone; fails if a result no longer reproduces |
| `make heldout` | the 56 frozen deterministic held-out cases |
| `make controlled-failure` | the controlled failure: a check goes stale after an outline edit, publish is refused, then recovered ([pre-mortem.md](packet/pre-mortem.md)) |
| `make demo-sheets` | publishes the heart and the brain in mock mode, as the question eval published them |
| `MOCK_META=1 make dev` | the app on recorded answers: API on :8000, web on http://localhost:5173 |
| `uv run apps/web/e2e/plan_e2e.py` (and `fix_e2e.py`, `ask_e2e.py`, `explore_e2e.py`) | headless Chrome on the mock API |
| `make preflight` | checks before a live demo; `PREFLIGHT=--live` adds one live call per model (needs the key) |
| `make demo-live` | the API live, the phone's HTTPS server and the Gate B page (needs the key and a phone) |

### Try it in mock mode (no key, no phone)

Mock mode replays recorded live answers (`fixtures/recorded/`). No key, no network calls.

```
MOCK_META=1 make dev        # API on :8000, web on http://localhost:5173
```

If you ran `make final-verify` or `make eval` first, the heart and the brain are already
published in `data/` as the question eval published them: step 1 then shows "You uploaded this
figure before." with every part checked, and a typed question gets its recorded answer. To
walk the steps from the start, stop the servers (Ctrl-C) and move `data/` aside
(`mv data data.before`), then start them again.

1. Once the API answers (the first start can take 40 s), open http://localhost:5173/author,
   choose `fixtures/heart.png`, keep the default options and press "Make a tactile sheet".
2. Wait for "Ready for review." (about 25 s). The "Needs you" list shows the septum, and a
   merge proposal shows the aortic arch.
3. Press "Mark all parts checked", confirm, then "Publish for students".
4. Press "Open version 1 in Explore", then Enter or "Start exploring": Explore says the sheet's
   title and summary. Touch needs a camera over the printed sheet (the live setup below).
5. Allow the camera when the browser asks. The box for a typed question ("Ask, or say where
   is, more, repeat, stop, what is here") appears only once the camera starts; with no camera,
   Explore says "The camera did not start. Allow the camera and press Start again."
   (`apps/web/src/explore/ExplorePage.tsx:333-338`).

On this path a typed question says "Questions are not working right now": mock answers exist
only for the sheets as the question eval published them (the heart with the aortic arch merged
and two teacher descriptions; the brain at grade band "6 to 8"). To try questions, on a fresh
clone run `make demo-sheets` before `MOCK_META=1 make dev` (about a minute, no network). It
publishes both sheets that way and prints their Explore links; a question from
`eval/qa/questions.jsonl`, typed with no finger on the sheet, then gets its recorded answer.
If you did steps 1 to 4 first, stop the servers and move `data/` aside before
`make demo-sheets`: otherwise it makes only the brain and says the heart "already has other
edits in this data folder".

### Run it live with a phone

Copy `.env.example` to `services/api/.env` and set `MODEL_API_KEY`. `make preflight` checks
the setup; `make demo-live` starts the API, the phone's HTTPS server and the Gate B page and
prints the iPhone URLs. `docs/DEMO.md` has every step, including the phone certificate.

## What ran in this project and what did not

Ran, Dec 17 to 19, 2026, on Deepak's Mac, with the raw output in `packet/evidence/raw/` and the
results in [packet/evidence.md](packet/evidence.md):

- `make check` at every final-project commit, in the pre-commit hook.
- `make eval` from a fresh copy of the tracked files: both replays reproduced.
- The four e2e scripts in headless Chrome on the mock API.
- `make heldout`: 54 of the 56 frozen deterministic cases matched; the 2 that did not were wrong
  expectations written by Claude Code.
- The 15 frozen held-out questions, live, on Dec 18, 2026, through the real app: $0.117521.
- `make controlled-failure`: twice for the pre-mortem ([pre-mortem.md](packet/pre-mortem.md)), and
  once in each of two dependency-upgrade trials on Dec 18, 2026
  (`packet/evidence/raw/2026-12-18-otel-1.45.2-controlled-failure.txt`, `2026-12-18-vite-8.3.7-controlled-failure.txt`).
- A shell run by Claude Code from a fresh GitHub clone of `final/info7375` at `4dc30bb`, on Dec
  19, 2026: install, `make final-verify`, `make controlled-failure` and the mock-mode steps in
  headless Chrome ([STRANGER-RUN.md](STRANGER-RUN.md), record 2). It found three README gaps,
  now fixed. Not a stranger run and not a clean machine.

Not run in this project:

- No phone test after Nov 4, 2026: touch accuracy and phone latency are as measured then.
- No live pipeline run (S1, S2) and no live Fix outline: those results are the November
  recordings.
- No session with blind students, teachers or a certified braille transcriber, and no VoiceOver
  test.
- No stranger run: no one else ran the project ([STRANGER-RUN.md](STRANGER-RUN.md)).
- No run on Linux or Windows of `make final-verify`, the e2e scripts or the held-out runner.

## Results

| What | Result | File |
|---|---|---|
| Part plan, touchable areas (live recordings) | Heart 14 of 15, Japan regions 9 of 9, brain 5 of 6, flower 7 of 13 | `eval/plan/RESULTS.md` |
| S2 against graded reference masks | Heart: 0 of 4 regressed (3 held, 1 improved). Flower: none of 5 held | `eval/plan/RESULTS.md` |
| Questions, live, source right | Heart 36 of 38, brain 35 of 35 | `eval/qa/RESULTS.md` |
| Picture questions (shape, biggest, top) | Heart 5 of 6, brain 6 of 6; 3 of 6 each without the image | `eval/qa/RESULTS.md`, `eval/qa/RESULTS_image_no_image.md` |
| Release to first spoken word, Mac, live | p50 5.0 s over 12 runs (3 synthetic clips, 4 times each); two took 13.8 and 14.7 s | `eval/qa/VOICE.md` |
| Release to first spoken word, iPhone | <!-- tt:voice-device -->not measured: the latency film was cut<!-- /tt:voice-device --> (the Mac figure is above) | `eval/gate-b/README.md` |
| Touch to tone, iPhone | <!-- tt:earcon-device -->not measured: the latency film was cut<!-- /tt:earcon-device --> | `eval/gate-b/README.md` |
| Fingertip error on the 9-point sheet (Gate B, goal 4 mm) | <!-- tt:gate-b -->mean 7.93 mm, median 4.0 mm, p95 25.77 mm over 45 touches (`eval/gate-b/RESULTS.md`)<!-- /tt:gate-b -->; the same file flags the video's x over y scale (1.0963) as suspect | `eval/gate-b/README.md` |
| Meta credits spent | $5.42 of $150 by Nov 4; $5.53 by Dec 18, 2026, after the 15 held-out questions | `eval/live/ledger.jsonl` |

The questions ran on prompt `ask_answer.v2` at minimal effort. The "without the image" picture
numbers come from the older text-only prompt `ask_answer_text.v1`, so that pair is not a
like-for-like comparison (`eval/qa/RESULTS_image_no_image.md`).

## Limitations

- **Not yet tested with blind students or teachers.** No tester session or expert review
  happened before the deadline.
<!-- tt:limits-touch -->
- **Touch accuracy on the phone** (Gate B on the demo iPhone): mean fingertip error 7.93 mm, median 4.0 mm, p95 25.77 mm over 45 touches, against a target mean of 4 mm or less (`eval/gate-b/RESULTS.md`).
<!-- /tt:limits-touch -->
- **Gate B fails by that target.** The largest share of the error came from target 9 (five
  touches, mean 27.41 mm: about 137 of the 357 mm summed over all 45, from the per-target means), including the run's first touch at 77.96 mm (`eval/gate-b/RESULTS.md`). The next
  fix snaps each tapped corner to its printed L mark (draft pull request 3, not built).
- **Latency on the phone was not measured.** The latency film (a phone video timed frame by
  frame, `eval/gate-b/README.md`) was cut, so touch to tone and
  release to first spoken word on the iPhone have no numbers. The only measured figure is the
  Mac's, live in Chrome: release to first spoken word p50 5.0 s over 12 runs of 3 synthetic clips, two at 13.8
  and 14.7 s (`eval/qa/VOICE.md`).
- **A sighted helper sets the corners** (`docs/EDGE_CASES.md` X5). A shift of the phone or the
  sheet that keeps the finger on the page is not detected and gives wrong labels (X6).
- **Continuous vessels are merged by the teacher.** The aorta and its branches are one drawn
  shape with no boundary to split; Spark proposes the merge (`PLAN.md` section 11).
- **Questions need the network** and are slow: 5.0 s at p50 on a Mac, some near 15 s, most of
  it Spark (`eval/qa/VOICE.md`), against a 2.0 s budget in `RULES.md`. Touch needs no
  internet once the sheet has loaded from the Mac.
- **Voice is tested on synthetic speech only**, in English (`eval/qa/VOICE.md`).
- **Small parts are hard.** 6 of the flower's 13 areas need the teacher (`eval/plan/RESULTS.md`).
- No undo for a merge, delete or check (`docs/EDGE_CASES.md` E4). HEIC photos are refused.

## Privacy and safety

- Every call uses a Standard model; Meta's docs say Standard content is not used to train
  Meta models. The backend refuses a Contributor model id (`services/api/app/config.py`).
- The billing page said on Oct 27: "While using free credits your content may be used for
  product improvement". Stop using free credits before a class uses it.
- A question's audio and words are not kept on disk or in logs
  (`services/api/tests/test_ask_retention.py`). The exception is a recording run with
  `META_RECORD`, which keeps the question text in `fixtures/recorded/`, as for the held-out
  questions ([action-surface-map.md](packet/action-surface-map.md)).
- Camera frames stay on the phone. The API key stays on the backend.

Details: `docs/PRIVACY.md`, `docs/SECURITY.md`.

## The packet and the other documents

The ten documents, in [packet/](packet/): [brief](packet/brief.md),
[data boundary](packet/data-boundary.md), [action-surface map](packet/action-surface-map.md),
[plan](packet/plan.md), [gates](packet/gates.md), [pre-mortem](packet/pre-mortem.md),
[evidence](packet/evidence.md), [artifact](packet/artifact.md),
[audit note](packet/audit-note.md), [transfer reflection](packet/transfer-reflection.md).
The rubric mapped to files: [packet/REQUIREMENTS-MATRIX.md](packet/REQUIREMENTS-MATRIX.md).

Also: [SOURCES.md](SOURCES.md), [STRANGER-RUN.md](STRANGER-RUN.md) and
[FRICTIONAL.md](FRICTIONAL.md) (five entries, Deepak's accounts with the dated records).

## The recording

The recording is not in this repository; it is in the Canvas zip.

| | |
|---|---|
| File | `Talking_Tactile_draft_720p.MP4` |
| SHA-256 | `f0d4ed311150856f4e6ba9ecdb846b4a681b1792306c8b6abcdbaa3ca2528ce2` |
| Length | 2:51.7 (`ffprobe`: 171.7 s), 1280 x 720, H.264 video and AAC audio, 22,644,291 bytes |
| Link | **https://www.youtube.com/watch?v=t0WsLi3jYXY** |
| Created | The file's dates on Deepak's Mac: Nov 4, 2026, 4:28 pm ET (`mdls`). The file holds no capture date: no `creation_time` tag, written by FFmpeg (`Lavf63.1.101`, libx264). Deepak did not verify the date it was filmed |
| Who is in it | Deepak only (his answer, Dec 19, 2026) |
| Narration | A synthetic voice, by the recording's own credits (2:45 to 2:51): "Narration: synthetic voice (Kokoro-82M, af_heart)." Not Deepak's voice |
| Where it shows the loop, the tools and the human gate | Below, read from the frames by Claude Code. Deepak did not verify these times |

Deepak's answers on the recording (Dec 19, 2026, tracker revs 669 to 671): the date filmed, his
own voice, and the times of the loop, tools and gate, each "Not verified"; who is in it, "No,
only me"; the link, given that day after a first "No link yet".

Where the loop, the tools and the human gate appear: Claude Code took one frame every 5 seconds
with `ffmpeg` (0:00 to 2:50, 35 frames) on Dec 19, 2026 and read them; a time below means the
element is visible in that frame. On-screen labels and captions are quoted as they appear.

- The loop. Author side: 0:30 and 0:35 the upload page ("Author mode · the teacher's Mac");
  0:40 the stages running, labeled "Sped up 4.6×" ("Finding the parts" in progress); 0:45 every
  stage done, labeled "Screenshot: the full chain, on a test figure". Explore side: 1:10, the phone in
  its mount over the printed sheet ("Explore mode · the student's phone"); 1:15 and 1:20, the
  phone's view of the sheet; 1:25 to 1:50, a finger on a part and the name on screen
  ("Right ventricle" at 1:30, "Right atrium" at 1:35, "Parietal lobe" at 1:45, "Temporal lobe"
  at 1:50), with the caption "Rest a finger, and the phone says its name, with no network at
  all." at 1:25.
- The tools. 0:40, the caption "SAM 3.1 outlines every part."; 1:55 and 2:00, a text card
  labeled "Logged live answers · eval/qa/scores.json (h15, h19) · not filmed", with the captions
  "Muse Voice Transcribe hears the question, with the figure's part names as hints." and "Muse
  Spark answers only from this figure and what the teacher wrote, or sends the"; 2:15 to 2:30,
  a diagram of the system, with the captions "Under the hood: Muse Spark plans, SAM 3.1
  outlines, and", "On the phone, MediaPipe finds the fingertip, and" and "Questions go to Muse
  Voice Transcribe, then Muse Spark."
- The human gate. 0:50 to 1:00, labeled "Review of this figure, from an earlier run · slowed to
  0.67×": "Nothing is touchable until the teacher checks it." (0:50), the "Needs you" list
  (0:55) and the per-part check and fix buttons (1:00); 1:05, labeled "Screenshot: after
  publishing, on a test figure": the tactile rules panel listing the parts that were dropped and
  are not touchable.
- Also in the frames: 2:35 and 2:40 "Two honest limits"; 2:45 and 2:50 the credits, which end:
  "Narration: synthetic voice (Kokoro-82M, af_heart). Music: ambient bed made for this video."

Not shown: the gate as it works since Dec 17, 2026 (code change 1), because the file was
written on Nov 4, 2026; a question asked and answered on camera (the answers are a text card
marked "not filmed"); a pipeline run at real speed.

## Credits and licenses

Code: Apache License 2.0 (`LICENSE`, `NOTICE`). Figures and everything made from them keep
their own licenses (`ATTRIBUTION.md`):

- "Heart diagram-en.svg by ZooFari, CC BY-SA 3.0, via Wikimedia Commons. Resized and placed on
  a white background." The tactile sheet and files made from it are shared under CC BY-SA 3.0.
- "Blausen 0111 BrainLobes.png by BruceBlaus (Blausen.com staff, Medical gallery of Blausen
  Medical 2014), CC BY 3.0, via Wikimedia Commons."

MediaPipe Hand Landmarker (Apache 2.0), liblouis, and `meta-sam-parser` (Meta's SAM License,
installed from PyPI, not distributed here).

## Repository files

- `REPORT.md`: the short project report.
- `PLAN.md` design, `RULES.md` hard rules, `docs/EDGE_CASES.md` edge cases, `docs/DEMO.md`
  filming runbook, `CONTRIBUTING.md`.
- `docs/review/`: reviews by fresh-context AI agents (not people) and their triage.
- `CLAUDE.md` and `SKILLS.md`: the instructions Claude Code worked under, kept as part of the
  record of how the project was built ([SOURCES.md](SOURCES.md)).
- `TRACKER.html`: the project record since the hackathon: tasks, decisions, metrics, issues and
  a log. Open it in a browser. It changes only through `scripts/tracker.py`. Deepak's answers
  quoted in the packet are recorded there word for word.
- `TODO.md`: the tracker's task list, generated by `python3 scripts/tracker.py todo`. It starts
  with the hackathon days (Oct 23 to Nov 4, 2026); cut tasks are struck through, with the reason.

**"Tracker rev N" in the packet.** The tracker counts its edits: every recorded task, decision
or log entry adds one to its "rev". A citation such as "(rev 678)" gives the count at the
moment an answer was recorded, so it orders the answers in time. The tracker does not store the
number on each entry: to find an answer, search `TRACKER.html` for its words or for the
decision title the packet names.

**Work phases and steps in the packet.** The final-project work (Dec 17 to 20, 2026) was done in
numbered phases, and the documents name some of them: Phase 0, the read-only survey that
started [packet/REQUIREMENTS-MATRIX.md](packet/REQUIREMENTS-MATRIX.md); Phase 1, Deepak's first
round of decisions (the packet layout and the allowlist among them); Phase 2, the code inspection that mapped the five elements to
code (the matrix, section L); Phase 7, the fresh-context review that ran after Deepak's
predictions ([audit-note.md](packet/audit-note.md)); Phase 10, the final checks on a clean
tree; Phase 11, publishing: main, the tag `info7375-final`, the course folder, the zip and the
Canvas text. On Dec 17 the code work was split into steps; the documents and raw logs name
step 4 (code change 1, the check bound to what the teacher saw), step 5 (code change 2, the
budget stop), step 6 (code change 3, the allowlist) and step 7 (`make final-verify` and the
fresh-clone fix); the contracts are in [plan.md](packet/plan.md).
