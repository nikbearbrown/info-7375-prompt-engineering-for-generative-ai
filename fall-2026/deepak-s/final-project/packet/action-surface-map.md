# Action surface map

INFO 7375 final project packet, document 3 of 10. It describes branch `final/info7375`.
Started Dec 17, 2026 and written by Claude Code. Every claim and line number was checked against
the files on Dec 19, 2026, at commit `5ada1d8`; app code is unchanged since `0cef1f3`. Whether
Deepak read this document himself is recorded in [audit-note.md](audit-note.md).

What the system can read, write and send, the authority each action needs, what Explore does
with no network, and what the system must never do, each tied to the code or test that enforces
it or marked "not enforced in code".

Related: [gates.md](gates.md), [data-boundary.md](data-boundary.md), [plan.md](plan.md)
(contracts 2 and 3).

## Model calls

Every model call goes from the backend to the Meta Model API (`https://api.meta.ai/v1`). The
browser never holds the key and never calls Meta.

| Action | Model and endpoint | Caller | Gate |
|---|---|---|---|
| Read the figure and plan its parts (S1) | `muse-spark-1.3`, `POST /v1/chat/completions` | `s1` | allowlist, `LIVE=1`, run cap |
| Segment each planned part (S2) | `sam-3.1`, `POST /v1/responses` | `s2` | allowlist, `LIVE=1`, per job cap |
| Fix outline preview | `sam-3.1`, `POST /v1/responses` | `fix` | allowlist, `LIVE=1`, fix cap |
| Transcribe a spoken question | `muse-voice-transcribe-1.0`, `POST /v1/asr/transcribe` | `ask` | allowlist, `LIVE=1`, question cap |
| Answer a question from the figure | `muse-spark-1.3`, `POST /v1/chat/completions` | `ask` | allowlist, `LIVE=1`, question cap |
| Append one line per live call to `eval/live/ledger.jsonl` | none | `LiveCaller` | runs with every live call |
| Publish a version, read-only, never overwritten | none | the teacher, "Publish for students" | the publish gates in [`gates.md`](gates.md) |

Development tools also call the live client, with the callers `smoke`, `latency_spike`,
`s2_bakeoff` and `sam_diagnostic` (Phase 2 mapping, Dec 17, 2026). Since code change 3,
`LiveCaller` refuses any (caller, model id, endpoint) that is not a row of the table in
`services/api/app/meta/permissions.py`: the five product rows above and eight dev rows for
these four tools (`packet/plan.md`, Contract 3).

**Gap: direct calls outside the live client.** Four pre-event spike files, written Oct 24,
2026, reach the Meta API outside `LiveCaller`: `spikes/meta_common.py` reads the key and the
base URL and makes no call itself; `spikes/spark_spike.py`, `spikes/sam_spike.py` and
`spikes/voice_spike.py` call it with their own `httpx.Client`, and `voice_spike.py` also opens a
websocket to the realtime endpoint (`spikes/voice_spike.py:99`). A run of one of them, without `--dry-run`,
skips the permission table, the budget stop and the ledger. They need the key in
`services/api/.env` and are kept as a stated gap (Deepak, Dec 17, 2026), with a do-not-run note
in [`spikes/README.md`](../spikes/README.md). Nothing runs them (code inspection, Dec 17, 2026,
at `0cef1f3` plus step 7):

- `Makefile` targets (checked Dec 18, 2026): `install`, `dev`, `api`, `web`, `test`,
  `test-api`, `test-web`, `lint`, `typecheck`, `eval`, `synthetic-sheet`, `heldout`,
  `controlled-failure`, `check`, `final-verify`, `preflight`, `demo-live`, `demo-sheets`,
  `demo-mock`, `results`: none names `spikes/`.
- The pre-commit hook: its only `spikes/` path is `spikes/tracking`
  (`scripts/hooks/pre-commit:72`), the touch test.
- CI: `.github/workflows/tests.yml:51` is `spikes/tracking` too; `.github/workflows/pages.yml`
  runs `scripts/test_site.py` only (`:34`).
- `scripts/demo.sh:26` starts `spikes/tracking/serve.py`; `scripts/preflight.py` names no
  spike.
- `eval/run.py` and `make final-verify` (`scripts/final_verify.py`, `steps()`): no spike.
- Other mentions are comments or docs, not runs: `services/api/app/meta/latency_spike.py:14`,
  `s2_bakeoff.py:48`, `types.py:2` and `:93`, `spikes/tracking/lib/touchtest.js:58`,
  `.env.example:4`. The static test `test_no_module_calls_the_meta_api_directly`
(`services/api/tests/test_allowlist.py`) lists them by name as the only exception, so any other
file it scans that names the Meta API host or its base fails it (it scans `services/api/app/`,
every `.py` file under `scripts/`, `spikes/`, `eval/` and `apps/web/`, and every `.ts*` file
under `apps/web/src/`, skipping `test_*` files, dot paths and `node_modules`;
`services/api/tests/test_allowlist.py:440-449`), and
`test_the_known_direct_callers_still_exist_and_still_name_the_host` fails when one of them is
removed or changed, so the list cannot go stale.

## Reads

| What | Who reads it | Authority needed |
|---|---|---|
| The uploaded figure (PNG or JPEG) | the backend, S0 (`services/api/app/pipeline/s0_ingest.py`) | the teacher uploads it on the Author page |
| The Meta API key in `services/api/.env` (git-ignored) | the backend only (`services/api/app/paths.py:15`) | file access on the Mac that runs the API |
| `config/tactile_rules.yaml`, `config/explore.yaml`, the prompts in `services/api/app/prompts/` | the backend | none; committed files |
| `fixtures/recorded/` and `fixtures/recorded/replays.json` | the mock client (`MOCK_META=1`) and replay | none; committed files |
| The camera image | the Explore page, in a Web Worker (`apps/web/src/workers/hand.worker.ts`) | the browser's camera permission, given by the person holding the phone |
| The microphone, while the question control is held | the Explore page | the browser's microphone permission |
| A published sheet (`regions.json`) | the Explore page, from the backend; then a copy in `localStorage` (`apps/web/src/explore/loader.ts:3`) | none |

## Writes

| What | Where | Written by | Authority needed |
|---|---|---|---|
| Stage outputs and the per-stage cache | `data/figures/` (git-ignored, `services/api/app/paths.py:16-17`) | the pipeline | an upload or a teacher edit |
| Jobs, stage runs, teacher edits, publications | `data/jobs.sqlite` (`services/api/app/pipeline/db.py`) | the backend | an upload, an edit or a publish |
| A published version, read-only, never overwritten | `data/published/<figure_id>/<n>/` with `approvals.json` (`services/api/app/figures.py:129-160`) | the backend | the teacher presses "Publish for students", and every publish gate passes ([gates.md](gates.md)) |
| One line per live Meta call | `eval/live/ledger.jsonl` | `LiveCaller` (`services/api/app/meta/live.py:280`, `:289`, `:317`, `:323`) | runs with every live call. The line describes a question by its length only ("question of N characters", `services/api/app/meta/live_client.py:415`) and a spoken question as "question audio" (`:384`) |
| A recording of a live call | `fixtures/recorded/<NAME>_*.json`, never overwritten (`services/api/app/meta/record.py:136-138`) | `LiveCaller` | `META_RECORD=NAME` set by the person running it, with `LIVE=1`. Headers are dropped and data URIs and uploads are replaced by a hash (`record.py:3-5`). The question text is kept in the request |
| Eval results | `eval/*/RESULTS.md` and similar | the eval scripts | a person runs them |
| A sheet copy for offline use | the phone browser's `localStorage` | the Explore page | none |

## Sends

| What | To | From | Enforced in code |
|---|---|---|---|
| Model calls ([Model calls](#model-calls)) | `https://api.meta.ai/v1` only | the backend | yes: the permission table and the static test `test_no_module_calls_the_meta_api_directly` (`services/api/tests/test_allowlist.py:430`) |
| Question audio or text | the backend's `/api/transcribe` and `/api/ask`, then Meta | the Explore page (`apps/web/src/explore/camera.ts:142-146`) | the page refuses when the browser is offline (`camera.ts:143`) |
| Upload, edits, publish | the backend's `/api/figures` routes | the Author page (`apps/web/src/author/api.ts`) | yes: the routes in `services/api/app/routes/figures.py` |
| The hand model and its wasm | served by the app itself, not a CDN (`apps/web/src/workers/hand.worker.ts:4-5`; `apps/web/src/explore/tracker.ts:10`) | the web server | code inspection only |

No code path sends email, chat or any other message, or acts outside the Mac and the phone
(code inspection on Dec 18, 2026: the only outbound host in app code is the Meta API, held by the
static test above).

## Explore with no network

Once a sheet has loaded, Explore keeps tracking, speaking part names and playing earcons from
`regions.json` alone (`CLAUDE.md`, "The contract"; `apps/web/src/explore/loader.ts:3`). The
browser's speech synthesis speaks the labels. Questions need the network and say so:
"Questions need the network. Labels still work." (`apps/web/src/explore/session.ts:99`, spoken
at `apps/web/src/explore/voice.ts:276`).

## Must never

| Must never | Enforced in code |
|---|---|
| Make a live Meta call that is not a row of the permission table (any other caller, model id or endpoint; a call sent as caller "ask" to SAM) | yes for the caller names in the table, since code change 3: `services/api/app/meta/permissions.py`, checked first in `LiveCaller._admit` (`services/api/app/meta/live.py:242`), in mock replay too. Not for the question path calling SAM through the client (review finding F10, Dec 19, 2026): the caller name comes from the client method, and `segment` sends `"s2"` (`services/api/app/meta/live_client.py:318`), so a `segment` call from `app/ask.py`, which holds the full client (`services/api/app/ask.py:319`), would pass as the s2 row. Nothing in `app/ask.py` calls it (grep, Dec 19). `test_ask_with_sam_is_refused` sends the caller name "ask" to `LiveCaller` directly (`services/api/tests/test_allowlist.py:139-149`) |
| Make a live Meta call without `LIVE=1` | yes: `services/api/app/meta/live.py:247-248` |
| Go past a run's live call cap | yes: `services/api/app/meta/live.py:249-252` |
| Spend past the $150 budget | yes, since code change 2: `services/api/app/meta/live.py:253`, `LiveCaller._admit`; `services/api/app/meta/cost.py:74-93`; the meter starts from the ledger total, `services/api/app/meta/client.py:131`. Stated limits in `packet/plan.md`, Contract 2 |
| Speak a part's label to a student before the teacher checked that part as it is now | yes, since code change 1: `services/api/app/pipeline/approvals.py`, applied in `services/api/app/render/regions_json.py` |
| Speak the subject label without approval. Stated limit, in Deepak's words (tracker rev 664): "The subject label (for example "Heart") is model-generated, is never shown to the teacher on the review screen, and is spoken without approval." (`services/api/app/render/svg.py:295`; `apps/web/src/author/Review.tsx:253`; [`gates.md`](gates.md)) | not enforced in code |
| Speak a line label without approval. Stated limit, in Deepak's words (tracker rev 664): "Line labels (for example "mitral valve") are model-generated and shown read-only under "For your information". The teacher cannot edit or refuse a line individually. The only refusal is to not publish." (`apps/web/src/author/Review.tsx:398-413` and `:236-248`; [`gates.md`](gates.md)) | not enforced in code |
| Put the Meta API key in the browser | yes, for the host and its env name: `test_no_module_calls_the_meta_api_directly` reads every `.ts*` file in `apps/web/src` (`services/api/tests/test_allowlist.py:448-449`). The pre-commit secret check refuses a staged key (`scripts/check_secrets.py`, tested by `scripts/test_check_secrets.py`) |
| Let the model work out geometry | partly. Directions, neighbors and distances are computed in code (`services/api/app/geometry/neighbors.py`, tested in `services/api/tests/test_neighbors.py`) and given to Spark in the prompt (`services/api/app/ask.py:215-230`). The prompt tells Spark not to work out directions from the image. No code checks the direction words in Spark's answer text against that list (`final()`, `services/api/app/ask.py:267-284`, checks the source and the cited ids only) |
| Redraw a science figure with an image model | yes: no row of the permission table names an image model or image endpoint (`services/api/app/meta/permissions.py:42-54`), and an unlisted call is refused (`services/api/tests/test_allowlist.py:118`) |
| Send a message (email, chat) or act outside the Mac and the phone | yes, for the backend: the only outbound host in app code is the Meta API (`services/api/tests/test_allowlist.py:430`). Not otherwise enforced |
