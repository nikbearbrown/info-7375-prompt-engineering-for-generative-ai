# Sources

Drafted by Claude (Opus 5.5) on 2026-12-20; Vrajesh checks it against what they did.

## Who wrote what

| Part | Written by |
|---|---|
| Product decisions: Proxa as the project, Google sign-in, master resume, criteria, tailoring per job, removing the browser agent, using the user's own Claude plan, public repo, the extension filling application forms including the resume file | Vrajesh (recorded in the conversation of 2026-12-20) |
| Baseline (`badf31a`): proxa-web, proxa-extension, proxa-connector as they were in Vrajesh's earlier JobHunt project | As in that project; not re-attributed here |
| Everything after `badf31a`: contract, tests, core modules, app flow, security fixes, extension and connector changes, eval runner and cases, controlled-failure trigger, scripts | Claude (Opus 5.5) in Claude Code, from Vrajesh's decisions and instructions. Each commit is listed in `git log` |
| Independent review 1 (`audit/review-1-core-2026-12-20.md`) | A separate Claude subagent given the code, not the builder's conclusions |
| Automated security findings S1 to S12 | The Claude Code security-guidance plugin, reviewing commits |
| Autofill (contract C6, `core/pdf.js`, `core/handoff.js`, `proxa-extension/fill.js`, side panel, `tests/autofill.test.js`, `tests/forms/application-form.html`) | Claude (Opus 5.5), 2026-12-20, from Vrajesh's decision. Helvetica glyph widths in `pdf.js` are Adobe's published standard font metrics |
| Packet documents 01 to 08, README, this file, `eval/README.md`, `controlled-failure/PREDICTION.md` (draft) | Drafted by Claude, each marked as such; Vrajesh reviews and edits |
| FRICTIONAL.md, SIGNOFF.md, the audit judgments and predictions, STRANGER-RUN.md, the transfer decision, the gate decisions, the human labels, the demo narration | Vrajesh, in their own words |
| Autofill everywhere (contract C7, `core/profile.js`, `checkAnswer` in `core/trace.js`, `proxa-extension/core/trace.js` (a copy), `fill.js`, side panel Draft answers, the app's Profile page, `tests/autofill-everywhere.test.js`, `evidence/e2e/c7-form.html`, `evidence/e2e/autofill-everywhere-e2e.mjs`) | Claude (Opus 5.5), 2026-12-20, from Vrajesh's decision to work like a full job autofill while he keeps pressing Submit. The fixture form is invented, not copied from any site |
| Job page panel (contract C8, `core/match.js`, `core/skills.js`, `tailorOne` in `core/agent.js`, `proxa-extension/job.js`, the copies in `proxa-extension/finder.js` and `proxa-extension/core/`, the side panel's This job section, the app's `#/inbox`, `tests/job-panel.test.js`, `evidence/e2e/c8-job.html`, `evidence/e2e/job-panel-e2e.mjs`) | Claude (Opus 5.5), 2026-12-20, from Vrajesh's decision to add a job page panel like a full job assistant's. The skills list is written for Proxa; the fixture posting is invented, not copied from any site |
| Application tracker (contract C9, `core/tracker.js`, the app's Tracker page and job page card, the side panel's mark as applied, `tests/tracker.test.js`, `evidence/e2e/tracker-e2e.mjs`) | Claude (Opus 5.5), 2026-12-20, from Vrajesh's decision to add an application tracker like a full job assistant's. The companies in the E2E are fictional |
| Any local model, one account, one session (contract C13, `core/models.js` and its extension copy, the connector's Codex and Gemini support, the extension's ask and events ops, the side panel's account and models, the app's Models page, `logEvents` in `core/session.js`, `tests/models.test.js`, `evidence/e2e/models-e2e.mjs`) | Claude (Opus 5.5), 2026-12-20, from Vrajesh's request for any model with a default and a backup, one account across website and extension, and autofill in the same session |
| Sign in to a model from Proxa (contract C16, the `signin`, `signinCode` and `signinCancel` ops in `proxa-connector/host.js`, the sign-in port and `cleanSignin` in `proxa-extension/background.js`, `signinLink` and `cleanSigninCode` in `core/models.js` and its extension copy, the extension's sign-in tab (`proxa-extension/signin.html`, `signin.js`), the sign-in state on the Models cards, `tests/signin.test.js`, `evidence/e2e/signin-e2e.mjs`) | Claude (Opus 5.5), 2026-12-20, from Vrajesh's request that every model connect with a "Connect with" sign-in and a code, as other assistants do; built on each tool's own official sign-in (`claude auth login`, `codex login --device-auth`) |
| The connector updates itself (contract C17, `installedDir`, `updateDue`, `maybeStartUpdate`, `checkRelease` and `runUpdate` in `proxa-connector/host.js`, `scripts/sign-connector.mjs`, the Sign step of `.github/workflows/connector.yml`, `CONNECTOR_MIN` 0.8.0, `tests/connector-update.test.js`, `evidence/e2e/self-update-e2e.mjs`) | Claude (Opus 5.5), 2026-12-21, from Vrajesh's request that the connector be downloaded by hand only once; ECDSA P-384 with SHA-384 signatures, as current US guidance names until post-quantum signatures are available in Node |
| One-click connector and the Web Store package (contract C15, `install`/`uninstall` modes in `proxa-connector/host.js`, `scripts/build-connector.mjs`, `.github/workflows/connector.yml`, `scripts/package-extension.mjs`, `scripts/webstore-assets.mjs`, `docs/webstore/`, the download links in the app, landing page and extension, `tests/connector-setup.test.js`, `evidence/e2e/connector-e2e.mjs`) | Claude (Opus 5.5), 2026-12-20, from Vrajesh's request that connecting a model not need a terminal script, then "build the installer, then web store"; the store screenshots are cropped from this repo's own E2E screenshots |
| Jobs that filter like filters (contract C14, `core/jobfilter.js`, `fetchBoards` and the wider US-only location screen in `finder.js` and its extension copy, the Jobs page search bar and filters, Settings, Job search, `tests/jobfilter.test.js`, `evidence/e2e/jobs-e2e.mjs`) | Claude (Opus 5.5), 2026-12-20, from Vrajesh's request that the Jobs filters work like filters and the job boards stay out of sight |
| E2E screenshots (`evidence/e2e/`) the autofill extension check (`evidence/11-autofill-e2e.txt`), the C7 run (`evidence/15-e2e-c7.txt`), the C8 run (`evidence/18-e2e-c8.txt`) and the C9 run (`evidence/21-e2e-c9.txt`) | Taken by Claude driving Playwright, 2026-12-20 |
| Visual redesign of the landing page, app and extension side panel on Vrajesh's brand (`proxa-web/index.html`, `css/landing.css`, `js/landing.js`, `css/style.css`, `proxa-extension/sidepanel.*`), and the landing screenshots in `proxa-web/media/` (demo account, taken with Playwright) | Claude (Opus 5.5), 2026-12-20, from Vrajesh's brand kit and instruction |

## Third-party code and assets

| What | Where | License or terms |
|---|---|---|
| pdf.js 4.10.38 (Mozilla), vendored unmodified | `proxa-web/vendor/pdfjs-4.10.38/` (with `LICENSE` and `SHA256SUMS`) | Apache-2.0 |
| Google Identity Services (Sign in with Google), loaded at runtime | `https://accounts.google.com/gsi/client` | Google APIs Terms of Service |
| Inter and Inter Display (Rasmus Andersson), self-hosted, subset to Latin with fontTools | `proxa-web/fonts/`, `proxa-extension/fonts/` (with `OFL.txt`) | SIL Open Font License 1.1 |
| Solar icon set (linear style) by 480 Design, fetched from the Iconify API and inlined | `proxa-web/js/icons.js` (each icon names its Solar source) | CC BY 4.0, credited in the landing page footer |
| GSAP 3.15.1 and ScrollTrigger (GreenSock), vendored unmodified | `proxa-web/vendor/gsap-3.15.1/` (with `LICENSE.txt` and `SHA256SUMS`) | GSAP Standard "no charge" license |
| Lenis 1.3.32 (darkroom.engineering), vendored unmodified | `proxa-web/vendor/lenis-1.3.32/` (with `LICENSE` and `SHA256SUMS`) | MIT |
| The Proxa brand: Stand-in mark, wordmark, colours, favicons and app icon | `proxa-web/brand/`, `proxa-web/js/brand.js`, `proxa-extension/icons/` | Vrajesh's own brand kit (kept outside this repo); exported files copied unmodified, the extension icons rendered from the kit's app icon |
| Claude (Anthropic), used at runtime through the user's own Claude Code | `proxa-connector/host.js` | Anthropic's terms for the user's plan |
| Codex CLI (OpenAI) and Gemini CLI (Google), used at runtime only if the user installed and signed in to them; not bundled | `proxa-connector/host.js` | OpenAI's and Google's terms for the user's plan |

## Data

| What | Source | Terms |
|---|---|---|
| Job postings in the app | Public Greenhouse, Lever and Ashby job-board APIs, read live | Public postings, read only |
| Eval snapshot, 40 postings | Same APIs, saved 2026-12-20 by `scripts/snapshot.js` | Public postings |
| Alex Rivera, Northwind Labs, Contoso Data, Example University | Invented for this project | Synthetic; any resemblance is accidental |
| Acme Labs, Globex, Initech board answers in `evidence/e2e/pipeline-e2e.mjs`, `models-e2e.mjs` and `jobs-e2e.mjs` | Invented for the E2E runs | Synthetic |

## Course material

The project follows a final project assignment (Fall 2026). The October pitch (Early Bird) lives outside this repo.
