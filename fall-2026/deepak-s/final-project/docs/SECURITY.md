# Security pass

## Reporting a vulnerability

Please report a vulnerability privately through GitHub's private vulnerability reporting: on
the repository's Security tab, choose "Report a vulnerability"
(https://github.com/DeepakKTS/talking-tactile/security/advisories/new). Do not open a public
issue. Say what you found, how to reproduce it, and what it exposes.
This is a hackathon project maintained by one person, with no bug bounty.

In scope: the code in this repository (the API in `services/api/`, the web app in `apps/web/`,
the Gate B page in `spikes/tracking/`, the scripts). Out of scope: Meta's Model API itself,
and a deployment on a network other than the local one it is built for (see below).

## Threat model and known gaps

The build is for one Mac and one phone on a home or school network, run by the teacher. It
protects the Meta API key, the student's questions, and the credits. It is not built for the
open internet.

- No route has a login. Anyone who can reach the Mac's web server can upload, edit, publish and
  read a figure whose id they know.
- Cross-site requests (fixed Nov 3, `docs/review/QA.md` F02): a request that changes something
  and that the browser marks `Sec-Fetch-Site: cross-site` is refused with 403 before the route
  runs (`services/api/app/middleware.py` CrossSiteGuard), and a typed question must be JSON
  (415 otherwise). A request with no such header (curl, an older browser) still passes; CORS
  hides every answer (`services/api/tests/test_cross_site.py`).
- Uploads are limited to 10 per client per minute (fixed Nov 3, F04), but concurrent pipeline
  runs are not capped, and the fix-call cap starts over with each edit version (F05).
- The API on 127.0.0.1:8000 accepts any Host header, so DNS rebinding from a browser on the Mac
  is possible (F24).
- Prompt injection: a question or a teacher's description goes into Spark's prompt. The
  schema, the cited-id check and the fixed off-figure sentences limit what comes back, and all
  7 injections in the eval passed, but an answer from the figure is spoken as Spark wrote it,
  up to two sentences.
- Storage: uploaded images, published sheets and the job database stay in `data/` with no
  expiry. Uvicorn's access log prints the client's address.
- The budget stop checks each live call's worst-case price before it is sent, counting calls
  still in flight, and refuses a call that could pass the $150 budget. The meter starts from the
  total in `eval/live/ledger.jsonl`, so a restart does not reset it (F39, fixed Dec 17, 2026).
  The total is read once at startup: two processes running at once can each spend up to what
  is left. The ledger is tracked in git, so a live run from any clone starts from the committed
  total and appends to a tracked file.
- The permission allowlist (Dec 17, 2026): every live Meta call must be a row of one table of
  (caller, model id, endpoint), `services/api/app/meta/permissions.py`, checked before anything
  else in `LiveCaller` and before anything is sent. A refused call writes one log line naming
  the three, with no key, headers or body. The question path may not call SAM. Static tests
  (`services/api/tests/test_allowlist.py`) fail when a module in the API reaches the Meta API
  another way, or when any other file names the API host. The exception: four pre-event spike
  scripts in `spikes/` call the API with their own client, outside the table, the budget stop
  and the ledger (`packet/action-surface-map.md`).

## What was checked

What was checked before the demo (Nov 3, night), what was found, and what was fixed. Each fix
is its own commit, named in the tracker. The project runs on one Mac on a home network for a
demo; nothing here is hardened for the open internet.

## Secrets

Checked:
- Every object in the git history (3,279) and the working tree, for the current Meta API key
  (compared in code, never printed), private key blocks, AWS key ids, GitHub, Slack and
  OpenAI-style tokens, bearer tokens, and the key's variable name assigned a value; and every
  path ever committed, for `.env`, `.pem`, `.key`, `.p12` and `.pfx` files.
- What the pre-commit secret check (`scripts/check_secrets.py`) covers.

Found:
- Nothing in the history or the tracked files. `services/api/.env` and `apps/web/.certs/`
  have never been committed; both are git-ignored.
- The secret check covered the key, assignments of the key's variable and `.env` files, but not
  certificate or key files: a force-added `apps/web/.certs/phone-key.pem` would have passed.

Second pass (Nov 3, review): unreachable objects too (`git fsck --unreachable --no-reflogs`).
One unreachable blob holds an earlier Meta API key, not the current one (compared in code,
never printed; that key gave 401 on Nov 3). No ref reaches it, so a push does not send it, but
a copy of the folder or a local clone does. Pruning it (`git reflog expire
--expire-unreachable=now --all && git gc --prune=now`) is the owner's call.

Fixed:
- The secret check now refuses `*.pem`, `*.key`, `*.p12` and `*.pfx` files and any staged file
  holding a private key block (tests in `scripts/test_check_secrets.py`).

## Inputs

Checked:
- Figure ids: every figure route checks the id against 64 lowercase hex characters before it
  is used (`app/routes/figures.py` `_fid`, `app/pipeline/cache.py` `is_figure_id`); questions
  check it in the request model (`app/ask.py` `AskRequest`).
- Versions: an integer of at least 1, or "latest". File names: only the listed ones
  (`MEDIA_TYPES`, `DRAFT_ONLY_TYPES`); anything else is a 404. No file path is built from free
  text, so there is no path traversal. Region ids are matched against the figure's own
  regions or validated (`RegionId`, letters, digits and _ up to 32).
- Questions: up to 500 characters; up to 10 recent parts; a session id of up to 64 safe
  characters; extra fields refused. Audio: mono 16-bit WAV at 16 or 24 kHz only.
- Uploads: 10 MB, 50 million pixels, PNG, JPEG or PDF by content (`app/pipeline/s0_ingest.py`).

Found:
- Only the figure upload had a size limit. A question, an edit or a fix call could send a body
  of any size, read whole into memory.

Fixed:
- Every request with a body must say its length and fit: the upload 10 MB, a question or a
  transcription 2 MB (a 15 s recording is about 720 KB), anything else 64 KB. A body over its
  limit is refused with 413 before it is read, one with no length with 411
  (`app/middleware.py`, tests in `services/api/tests/test_body_guard.py`).

## Network

Checked (listening sockets on the Mac, `lsof`, during the demo setup):
- The API (uvicorn) listens on 127.0.0.1:8000 only (`make dev`, `docs/DEMO.md`): the phone never
  reaches it directly, only through the web server's proxy.
- `npm run dev:phone` (Vite) listens on every interface at :5173, over HTTPS with the mkcert
  certificate, so the iPhone on the same network can open it. That is what the demo needs.
- The Gate B page's server (`spikes/tracking/serve.py`) listens on every interface at :8443,
  over HTTPS, and serves `spikes/tracking` only (Python's handler refuses paths outside its
  folder).
- CORS on the API allows only http://localhost:5173 and http://127.0.0.1:5173; the phone uses
  the proxy, same origin, so it needs none.

Found:
- The LAN dev server was allowed to read the whole repository: with Vite's default deny list it
  refused `.env`, `*.pem` and `.git`, but served any other file, among them the private test
  figure (`fixtures/private/`, not openly licensed), the job database (`data/`), the cost
  ledger and the API code. Checked on the running server: 200 for each.

Fixed:
- The dev server reads only `apps/web` and the two repo files the app imports,
  `config/explore.yaml` and `docs/regions.schema.json` (`apps/web/vite.config.ts` DEV_FILES).
  The running server now answers 403 for the private figure. Test:
  `apps/web/scripts/devserver.test.ts` starts a dev server from the project config and checks
  both lists; it fails on the old setting.

## Abuse

Checked:
- Each Explore session has 50 questions (`app/ask.py` SessionCap), counted in memory; a new
  session id starts a new count, so it limits one student, not a client that makes up ids.
- Fix outline calls have a cap per figure and edit version (30 live SAM calls).
- Every live run has a cap of calls (`config/tactile_rules.yaml` live_call_cap).

Found:
- No limit per client: a client could ask questions or send fix calls as fast as it liked,
  each a paid Meta call.

Fixed:
- Per client, at most 30 questions (`/api/ask` and `/api/transcribe` together) and 30 fix calls
  in any minute; more get 429 `rate_limited`, which Explore says as "Too many questions at once.
  Wait a moment, then ask again." The client is the connecting address or, through the web
  server's proxy on this machine (which now forwards the phone's address), the first
  X-Forwarded-For address; the header is ignored from any other machine, so it cannot be used
  to claim a fresh address (`app/middleware.py` RateLimit, `apps/web/vite.config.ts` xfwd,
  tests in `services/api/tests/test_rate_limit.py`).

Correction (Nov 3, review, `docs/review/QA.md` F03, fixed the same day): the code took the
first X-Forwarded-For entry, which a client on this machine can set. It now counts the address
uvicorn gives the request: through the proxy, uvicorn's proxy headers (on by default, trusting
127.0.0.1) have already set it to the right-most address the proxy added, the phone's. If the
API ever runs without uvicorn's proxy headers, every proxied request counts as this machine,
which is stricter, not looser.

## Dependencies

Checked (Nov 3): `uvx pip-audit` on every pinned Python package of `services/api/uv.lock`
(`uv export`, with the dev group), and `npm audit` on `apps/web`.

Found and fixed:
- `pypdf` 6.21.2 had 7 known vulnerabilities (CVE-2026-119203 to CVE-2026-119209), fixed in
  6.21.3 and 6.21.4. Upgraded to 6.21.4, a patch release; the render and ingest tests pass.
  pip-audit now finds no known vulnerability.

Left, with the reason:
- npm: 11 moderate advisories, no high or critical one, all in the lint tool chain (`eslint`,
  `@eslint/js`, `typescript-eslint` and their `minimatch` and `@eslint/*` dependencies), which
  never ships to the browser. Every fix npm offers is a major version change of those tools,
  which is not a patch; left for after the hackathon.
- Dated note, Dec 19, 2026: `npm audit` on `apps/web` now reports 11 advisories, 10 moderate and
  1 critical. The critical one is `cross-spawn` 7.0.6 (command and argument injection on
  Windows), a dependency of `eslint`. The moderate ones are in `eslint`, `typescript-eslint`,
  `eslint-plugin-react-hooks` and their `minimatch` and `semver` dependencies. All are in the
  lint tool chain; `npm audit --omit=dev` finds 0 vulnerabilities. Not upgraded.

Dependabot alerts:

Listed Dec 18, 2026 (tracker rev 588), not upgraded: the 6 open Dependabot alerts on the default
branch (`gh api repos/DeepakKTS/talking-tactile/dependabot/alerts`). `apps/web/package-lock.json`
and `services/api/uv.lock` are unchanged from `hackathon-submission` to branch `final/info7375`,
so the installed versions below (`npm ls`, `uv tree --invert`) are the same on both. Deepak
decides what to do.

| # | Package (installed) | Severity | Affected range, first fix | Pulled in by | Use |
|---|---|---|---|---|---|
| 6 | `vite` 8.3.5 | critical | >= 8.3.0, < 8.3.7; 8.3.7 (GHSA-p4f5-76q4-ffq7, "Network-exposed development server permits remote code execution") | direct, `apps/web/package.json` devDependencies | dev only by scope, never in the built app. But `npm run dev:phone` serves the app to the phone from this dev server on the LAN (`host: true`, `apps/web/vite.config.ts:78`), and `make demo-live` starts it (`scripts/demo.sh:25`) |
| 5 | `cross-spawn` 7.0.6 | high | >= 7.0.0, < 7.1.1; 7.1.1 (GHSA-w3gc-668g-rf8f, command injection on Windows) | `eslint` 10.13.0 | lint only |
| 3 | `cross-spawn` 7.0.6 | high | >= 7.0.4, < 7.1.0; 7.1.0 (GHSA-m6qr-m48x-3xhh, argument injection on Windows) | `eslint` 10.13.0 | lint only |
| 4 | `minimatch` 10.2.6 | medium | >= 7.4.0, <= 11.0.7; 11.0.8 (GHSA-c859-jr93-m5j4) | `eslint`, `@eslint/config-array`, `typescript-eslint` | lint only |
| 1 | `minimatch` 10.2.6 | medium | >= 7.0.0, < 11.0.1; 11.0.1 (GHSA-g3hv-75wg-m249, denial of service) | `eslint`, `@eslint/config-array`, `typescript-eslint` | lint only |
| 2 | `opentelemetry-api` 1.45.1 | medium | <= 1.45.1; 1.45.2 (GHSA-mf5v-w3w3-f6cg, denial of service through traceparent parsing) | `fastapi` 0.162.0 | runtime dependency of the API, transitive. No file in `services/api/app/` imports it (grep, Dec 18, 2026). Whether FastAPI parses a request's traceparent header with it: unknown |

Dec 18, 2026, Deepak's decision (tracker, "Dependabot upgrades"):
- #2: `opentelemetry-api` upgraded to 1.45.2 (published Oct 29, 2026), in `services/api/uv.lock`
  only. No other package moved. Checked after the upgrade: make check, make eval in a fresh copy
  (both replays reproduced), the four e2e scripts, make heldout, make controlled-failure and the
  phone dev server starting. Raw outputs in `packet/evidence/raw/2026-12-18-otel-1.45.2-*.txt`.
- #6: `vite` upgraded to 8.3.7 (published Nov 9, 2026), in `apps/web/package-lock.json` only;
  `apps/web/package.json` stays at `^8.3.5`. Not a vite-only change: 8.3.7 requires rolldown
  ~1.2.18 and postcss ^8.5.32, so rolldown and its platform packages moved from 1.2.15 to 1.2.19,
  postcss from 8.5.31 to 8.5.35, `@oxc-project/types` from 0.155.0 to 0.156.0 and `source-map-js`
  from 1.2.2 to 1.3.0, and 7 packages were added (wasm runtime support and `tslib`). Deepak
  allowed these moves (tracker, "vite upgrade with its required packages"). The same checks ran
  after it; raw outputs in `packet/evidence/raw/2026-12-18-vite-8.3.7-*.txt`.
- #5, #3 (`cross-spawn`) and #4, #1 (`minimatch`): not upgraded. Both are lint only, pulled in by
  ESLint, and the two `cross-spawn` alerts apply on Windows only. Fixing them needs an ESLint
  upgrade, too risky before Dec 20.

## Logs and storage

Checked:
- What a question leaves behind. `services/api/tests/test_ask_retention.py` sends a spoken
  question, a typed one, a transcription and a heard question through the real live client (a
  fake network underneath) and searches every file written and every log record: no audio, no
  transcript and no question text. The access log has the method, path, status, time and a
  request id; the cost ledger has one line per Meta call with the figure, the question's length
  (or, for audio, the number of keyword hints), the tokens, the cost and the time, not the text.
- What the phone keeps (`localStorage`): the published regions.json of each sheet opened (so
  it reopens offline), the Explore settings and the calibration corners. No question or answer.
- What the phone prints: only the hand tracker's start, ready and GPU fallback lines. The dev
  server copies the phone's console to the Mac's terminal, so nothing else is said there.

Found: nothing to fix.

## Headers

Checked: the response headers of the API, the web app (dev server and built preview) and the
Gate B page's server. None sent a Content-Security-Policy or X-Content-Type-Options.

Fixed:
- Every API response says `X-Content-Type-Options: nosniff` (`app/middleware.py`
  RequestContext, test in `services/api/tests/test_api_figures.py`).
- The web app's pages and files come with a Content-Security-Policy, nosniff and
  `Referrer-Policy: no-referrer` (`apps/web/vite.config.ts` SECURITY_HEADERS, DEV_HEADERS;
  test in `apps/web/scripts/devserver.test.ts`). Scripts, workers, connections, images and
  media only from the app's own origin (plus blob: for workers and the camera stream), no
  plugins, no framing, no other `<base>`. The page can fetch nothing from another host. Under `dev:phone`
  the policy also allows websockets to any host, for Vite's reload socket.
- The Gate B page gets the same headers, with jsDelivr (MediaPipe's bundle and wasm) and
  Google's model storage (the hand model) as the only other origins (`spikes/tracking/serve.py`;
  `spikes/tracking/e2e_check.py` serves the page through the same handler).

Left, with the reason:
- `script-src` allows `'unsafe-eval'` in the app: Ajv compiles the regions.json schema check
  with `new Function` (`src/shared/regions.ts`), and without it neither Author nor Explore loads.
  Building the check ahead of time would remove it; that changes the contract check, so it waits
  until after the hackathon. The dev server also allows inline scripts and its reload websocket,
  which Vite needs.
- `style-src` allows inline styles, which React's `style` attributes use.

Verified by running: every Gate B check (`loop`, `fallback`, `session`, `touch-session` and
`mediapipe`, which loads the real MediaPipe from the CDN and fails on any policy message), the
four app e2e flows on the built preview (Explore's device check runs the real MediaPipe on the
GPU), and the device check in Chrome against the running `dev:phone`: hand tracker on the GPU at
20 frames a second, no policy or page errors. The headless checks wait with `page.evaluate`
polling instead of Playwright's `wait_for_function`, which builds its test with eval and is
blocked by the policy.

WebKit (Nov 3): Playwright's WebKit 26.6, the engine closest to iPhone Safari, through dev:phone
and the Gate B server with the real headers: no policy violation and no blocked wasm or worker
on the device check, the heart's version 4 in Explore (Start) or the Gate B page; MediaPipe
ran on the GPU in all three, and the device check came back with the camera, hand tracker and
microphone ok. Its Wake Lock row failed only when the test granted the camera: Playwright's
permission grant in WebKit refuses every permission it does not list. With no grant, the Wake
Lock was held and released, with and without the headers. If a phone still refuses something,
`TT_CSP=off` leaves the policy out (`docs/DEMO.md`; tests in `apps/web/scripts/devserver.test.ts`).
