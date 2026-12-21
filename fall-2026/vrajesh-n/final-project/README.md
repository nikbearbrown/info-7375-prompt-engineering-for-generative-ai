# Proxa

A resume for every job, built only from your own. By Vrajesh Nasit, 2026.

You sign in with Google and upload your resume once. Proxa turns it into a **master resume** that you check and
confirm. Then one flow, in five tabs:

1. **Jobs.** Proxa reads public job boards (Greenhouse, Lever, Ashby) on your search and ranks the jobs by how many of
   the skills they name are in your master. No model is used yet.
2. **Create resume.** You pick a job. An **Agent** session starts: your model writes a resume from master facts only, code
   (not the model) checks every line against the master, and the session logs every step, including the exact prompt
   and answer. You can ask follow-up questions in the session's chat.
3. **Approve, then Apply with autofill.** The application form opens and the Proxa extension fills it with your
   details and that exact resume when you click Fill. Proxa never submits or applies: you check the form and press
   Submit yourself. What it does send: your master resume and the posting go to your model's provider (Anthropic or
   OpenAI) through your own CLI, and each field Fill sets is visible to the site before you press Submit.
4. **Tracker.** Where each application stands, and which resume went with it.

**Home** shows what needs you; **Profile** holds the master resume, the answers forms ask for, your models and settings.
There is no Proxa server. The web app is static files; your data stays in your browser; the model is one you already
use on your computer, signed in with your own account: Claude Code or Codex CLI (ChatGPT), reached through the
Proxa extension and a small local connector. You pick a default and a backup. Gemini CLI is listed as coming soon.

## Requirements

- Node.js 22 or newer, Git, Chrome 116 or newer.
- For a real model: Claude Code (`claude auth login`) or Codex CLI (`codex login`) installed and signed in.
  Not needed for local test mode.

## Run it locally

```
git clone https://github.com/Vrajesh-works/agent-proxa.git
cd agent-proxa
npm test            # no network
npm run eval        # 26 deliberate failure cases, no network
npm run serve       # http://localhost:8080
```

Sign in with Google (below), or open http://localhost:8080/app/#/home?e2e=1 for **local test mode**: a local test user
and the **Replay model**, a seeded stand-in for a real model, labeled on every screen, that copies master lines without
rewording. Test mode exists only on http://localhost; the E2E scripts use it. **Profile, Models** can switch the test
user to the real models on your computer.

Google sign-in needs a Google OAuth client ID in `proxa-web/js/config.js` (Google Cloud Console, APIs and Services,
Credentials, OAuth client ID, Web application, authorized JavaScript origins `http://localhost:8080` and
`https://proxafor.me`). Without one, the sign-in page says it is not set up. The consent screen's privacy policy link is
`https://proxafor.me/privacy.html` (`proxa-web/privacy.html`), which states what Proxa keeps and sends. The hosted copy is https://proxafor.me/
(GitHub Pages). The extension never trusts the shared github.io origin (S12).

## Connect a model

1. `chrome://extensions`, turn on Developer mode, **Load unpacked**, choose the `proxa-extension` folder.
2. Install the connector once, then restart Chrome:
   - Windows: download `ProxaConnector.exe` from the latest release (Profile, Models links it) and open it once. It
     copies itself to `%LOCALAPPDATA%\Proxa\Connector` and registers with Chrome, Edge, Brave and Chromium for
     this Windows user; `ProxaConnector.exe --uninstall` removes it. It is not code-signed yet, so SmartScreen asks:
     More info, Run anyway. From then on it keeps itself up to date (C17): every 6 hours at most it checks the
     latest release and installs a newer version only if it is signed with the Proxa release key (ECDSA P-384; the
     private half is the repository secret `CONNECTOR_SIGNING_KEY`). Built from `proxa-connector/host.js` by `node scripts/build-connector.mjs` (a Node single
     executable application); a `connector-v*` tag builds and releases it (`.github/workflows/connector.yml`).
   - From the repository instead: `powershell -ExecutionPolicy Bypass -File proxa-connector\install.ps1` (Windows)
     or `sh proxa-connector/install.sh` (macOS or Linux). These copies do not update themselves; run the script
     again after you pull, as Proxa reports an old connector as out of date.
3. Sign in from the app (C16): on **Profile, Models**, a tool that is installed and not signed in has **Sign in with
   Claude** or **Sign in with ChatGPT**. The connector starts the tool's own sign-in and the extension opens its own
   Proxa sign-in tab with the link (and, for ChatGPT, the one-time code to type there); the web page never sees
   either. The card turns Ready when you finish. A tool already signed in is not signed in again. You sign in on
   Anthropic's or OpenAI's own page; Proxa never sees the password or the tool's saved sign-in. The terminal still
   works: `claude auth login` or `codex login`.
4. In the app, **Profile, Models**: Claude is connected to start with; **+ Connect a model** adds ChatGPT (Codex CLI);
   Gemini is shown as coming soon and cannot be connected yet. Pick a **default** and, if you like, a **backup**: a call that fails on the default (not
   installed, not signed in, an error) goes once to the backup, and the Agent session says so. Each card says how
   that tool is locked down: Claude Code runs with every tool off; Codex runs with each acting feature turned off by
   name in a read-only sandbox. The connector refuses Gemini CLI for now: it keeps read-only tools on and can load
   the user's own MCP servers and GEMINI.md, so it is not yet locked down as tightly as the other two.
5. The side panel (the Proxa toolbar icon) shows the same account and the same models; it has nothing to sign in to.
   Upload your resume in **Profile, Master resume**, check it, Confirm.

## Find jobs and create a resume

On **Jobs**, open **Search** to set the titles, words that rule a job out, location, how recent, years asked and the
company boards, then click **Find jobs**. Each row shows the skill overlap, the skills you have and, dashed, the ones
the posting names that your master does not show: gaps for you to judge, never added to a resume. **Create resume**
opens the job's Agent session, where each step appears as it happens: the overlap, the prompt sent, the answer
received, the truthfulness check, one repair if needed, and the result. Your decisions, autofill and tracker moves are
added to the same log. The **Chat** tab answers questions about the job and your resume from those two sources only,
and flags anything in an answer that your master does not hold.

## Apply with autofill

Works on any https application form, with the extension loaded. Draft answers also needs a connected model.

1. Once, in **Profile, Application answers**, answer what a resume cannot: work authorization, sponsorship,
   relocation, start date, salary, and the voluntary self-identification questions (each stays "Decline to answer"
   until you change it).
2. In the resume's Agent session, after you approve it, click **Apply with autofill**. Proxa hands the extension the
   approved PDF, your contact details, history and answers, and opens the application form (or the posting).
3. Open the Proxa side panel on that tab. It shows what it will fill; **View resume** opens the exact PDF. The first
   click asks Chrome to allow Proxa on https sites; Proxa reads a page only when you click.
4. Optional: click **Draft answers**. Your default model (or the backup) drafts the open questions on the page from your master resume only, and
   each draft goes through the truthfulness check. A flagged draft cannot be kept until you rewrite it.
5. Click **Fill this tab**. Proxa checks the page is the job's form (or names the job's company), fills only empty
   fields, picks an option only when exactly one matches, never ticks a checkbox, attaches the resume, outlines what it
   filled, and lists what it left for you.
6. Answer the rest yourself, check every field, and press Submit yourself. Proxa never submits.
7. Back in Proxa, the resume's Agent session shows what the side panel did with it: the fill, the drafted answers and
   your "I submitted it", in the same log.

## Send a job from any page

With the extension loaded and your master confirmed, open any job posting, open the Proxa side panel and click **Read
this job**: it shows the skill overlap and the screen notes, with no model call. **Tailor in Proxa** saves the job in
the app and starts its Agent session. A job your search would skip is saved, and its session offers **Create resume**.

## Track your applications

The **Tracker** shows every job whose resume you approved, in columns: Approved, Applied, Interviewing, Offer and
Closed, each card linking to the resume you used. Proxa never applies, so a job moves only when you move it: with the
menu on its card, in its session (which also keeps notes), or with **I submitted it: mark as applied** in the side
panel after Fill. An applied job with no news for 14 days is marked Follow up; that is a note for you, and Proxa sends
nothing. **Download CSV** exports the list.

## Evaluation and evidence

| Command | What it does |
|---|---|
| `npm test` | Contract, security and web tests (`tests/`) |
| `npm run eval` | 26 deliberate failure cases (`eval/failures/cases.json`), each against the real code |
| `npm run eval:live` | The frozen prompt on the 11 held-out postings through your Claude Code; raw outputs to `evidence/raw/` |
| `node controlled-failure/trigger.js --mode seeded` (or `--mode live`) | The controlled failure, see `controlled-failure/PREDICTION.md` |

## The packet

| Document | What it holds |
|---|---|
| [packet/01-brief.md](packet/01-brief.md) | The need, owner, people affected, success, what it is not for |
| [packet/02-data-boundary.md](packet/02-data-boundary.md) | Every kind of data, where it lives, who receives it, how long it is kept |
| [packet/03-action-surface-map.md](packet/03-action-surface-map.md) | What it can read, write and send, and what enforces each limit |
| [packet/04-plan.md](packet/04-plan.md) | Steps, dependencies, stop and refusal paths |
| [packet/05-gates.md](packet/05-gates.md) | The human gates, and contract and tests before code (G0) |
| [packet/06-premortem.md](packet/06-premortem.md) | Failures predicted before the held-out run |
| [packet/07-evidence.md](packet/07-evidence.md) | Every run, its command and output, by kind of evidence |
| [packet/08-artifact.md](packet/08-artifact.md) | The working system and how to run it |
| [packet/09-audit-note.md](packet/09-audit-note.md) | Predictions, review findings and their dispositions, failed cases, the Gap Account |
| [packet/10-transfer-reflection.md](packet/10-transfer-reflection.md) | What to hand to an agent, what to keep practicing, and the decision |

Also: [SIGNOFF.md](SIGNOFF.md) (what was and was not checked, the driver's seat, the decision),
[STRANGER-RUN.md](STRANGER-RUN.md), [DEMO.md](DEMO.md), [FRICTIONAL.md](FRICTIONAL.md), [SOURCES.md](SOURCES.md),
[controlled-failure/](controlled-failure/PREDICTION.md) and [eval/](eval/README.md).

## What is where

| Path | What |
|---|---|
| `proxa-web/` | The product: landing page, app (`app/index.html`, `js/app.js`), core logic (`js/core/`) |
| `proxa-web/js/core/` | Pure modules shared with the tests: check (`trace.js`), gate (`gate.js`), policy (`policy.js`), loop (`agent.js`), matching (`criteria.js`), skill overlap (`match.js`, `skills.js`), tracker (`tracker.js`), job ranking (`feed.js`), Jobs filters (`jobfilter.js`), agent sessions and Home (`session.js`), session chat (`copilot.js`), default and backup model (`models.js`), master (`master.js`), renderer (`render.js`), resume PDF (`pdf.js`), autofill handoff (`handoff.js`) |
| `proxa-extension/` | Chrome extension: passes model requests from the app to the connector, shows the app's account and models, reads a job posting (`job.js`) and fills application forms (`fill.js`) on your click, in the side panel. Keeps byte-for-byte copies of the app's matching and model modules (`finder.js`, `core/`). No standing access to any site |
| `proxa-connector/` | Native messaging host: runs your own Claude Code or Codex CLI, locked down, in a temporary folder |
| `docs/CONTRACT.md` | The contract, written before the core code |
| `docs/webstore/` | The Chrome Web Store listing: text, permission and data answers, screenshots |
| `scripts/` | Local server, the connector build (`build-connector.mjs`), the store package (`package-extension.mjs`) and store images (`webstore-assets.mjs`) |
| `tests/`, `evidence/` | Tests and saved red/green runs, E2E screenshots |
| `eval/`, `controlled-failure/` | Evaluation and the controlled failure |
| `audit/` | Independent review findings |
| `packet/` | The ten course documents |

## Status, 2026-12-21

What ran:
- the tests, 217 of 217, including Fill run on a DOM (jsdom);
- the fixture eval: 26 cases, 22 caught, 4 known gaps missed (F11, F12, F13, F18; F17 caught since C14) (`evidence/37-eval-fixture-after-c14.txt`);
- the held-out live eval: 11 postings through Claude Code, 11 of 11 first drafts passed C1 with no repair, weak evidence because the drafts mostly copied the master (`evidence/12-eval-live-heldout.txt`, `eval/README.md`);
- the controlled failure, seeded and live (`controlled-failure/REVIEW.md`);
- a demo dry run on the real job boards (`evidence/69-demo-dry-run.txt`);
- an independent review of the finished system, 17 findings (`audit/review-2-system-2026-12-21.md`), all fixed (C18), with an
  E2E of the fixes in the real extension (`evidence/77-e2e-review2.txt`) and of a broken signed update being rolled back
  (`evidence/80-e2e-c18-self-update-rollback.txt`);
- a Playwright E2E run of the whole pipeline in local test mode (`evidence/28-e2e-c12.txt`);
- autofill on a fixture form, and the real extension's handoff in Chromium (`evidence/11-autofill-e2e.txt`);
- autofill everywhere with the real extension on an invented form (`evidence/15-e2e-c7.txt`);
- the job page panel with the real extension on an invented posting, through to a resume for approval (`evidence/18-e2e-c8.txt`);
- the tracker, including a mark from the side panel after Fill (`evidence/21-e2e-c9.txt`);
- any local model (C13): the real app, extension and connector in Chromium, with Codex CLI signed in and a stand-in
  Claude Code that fails every call: Claude as default fails, Codex answers as the backup and writes a resume that
  passes the check, then Fill, Draft answers and "I submitted it" join the same Agent session; Gemini is listed as
  Coming soon and cannot be picked (`evidence/33-e2e-c13-gemini-soon.txt`);
- Jobs filters (C14): one search, then every filter changes the list at once with no new board request, and Greenhouse
  descriptions are read only for the jobs shown (`evidence/36-e2e-c14.txt`);
- the one-click connector (C15): the built `ProxaConnector.exe` installs into a temporary LocalAppData, the real
  extension reaches it, Models drops its setup card, and `--uninstall` removes the keys and the folder; the real
  browser registrations are backed up and restored (`evidence/40-e2e-c15-connector.txt`);
- sign in from Proxa (C16): the real app, extension and connector with stand-ins for both tools: the Proxa sign-in tab
  with ChatGPT's link and one-time code and Claude's full link, the app page holding neither and refused when it asks,
  a signed-in tool refused, a wrong code, closing the tab, Cancel and a good code, each card turning Ready without a
  reload (`evidence/51-e2e-c16-signin-review.txt`); and the connector against the real Claude Code and Codex CLI in throwaway
  config folders, link and code found, cancel leaves nothing running (`evidence/47-signin-real-tools.txt`);
- the connector updates itself (C17): two real builds (0.8.0 and 0.8.1, with a test key), 0.8.0 installed as a user
  does, Chromium starts it through the extension, it finds 0.8.1 on a local stand-in for the releases page, checks the
  signature and the SHA-256 and swaps itself with no click; the next start is 0.8.1, it does not check again within 6
  hours, and a later release signed with another key is refused without downloading it
  (`evidence/58-e2e-c17-self-update.txt`); rerun on 0.8.1, where the updated connector also puts the Chrome Web Store
  extension back into a manifest that allowed only the unpacked one (`evidence/63-e2e-c17e-store-id.txt`);
- one dev-split live call through the connector.

Not run yet, each recorded in its own file once it runs:
- a stranger run of this version (two people ran the earlier version: `STRANGER-RUN.md`);
- Google sign-in with a real client ID;
- autofill and Read this job on a live job site, through Chrome's permission prompt;
- Gemini CLI (refused by the connector until it can be locked down; not installed on the build machine).

## Changed since the October pitch

The pitch described Early Bird. The final project is Proxa instead: Vrajesh's decision on 2026-12-20, building on an
app they had started before the course project. The baseline import is commit `badf31a`; everything after it was built
for this project.

## Credits

See `SOURCES.md`. Proxa is not affiliated with Anthropic, OpenAI or Google.
