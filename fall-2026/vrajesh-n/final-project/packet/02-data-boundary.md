# 02 Data boundary

Drafted by Claude (Opus 5.5) on 2026-12-20 from the code; Vrajesh reviews it. Every row names the code that makes it true.

Proxa has **no server**. The web app is static files (GitHub Pages or `npm run serve`). Data lives in the user's
browser, and the only parties that receive anything are Google (sign-in), Anthropic (through the user's own Claude
account) and the public job boards (read only).

## What data, where it lives, who sees it

| Data | Kind | Where it is kept | Leaves the browser to | Kept until | Code |
|---|---|---|---|---|---|
| Google sign-in: account id (`sub`), name, email, picture | Personal | `localStorage` key `proxa-session`; the ID token itself is not stored | Nobody (Google issued it) | Sign out, Delete all data, or 30 days | `proxa-web/js/auth.js` |
| Uploaded resume file | Personal | Not kept. Read in the page (pdf.js, a DOCX unzip, or text) | Nobody | Discarded after text extraction | `proxa-web/js/upload.js` |
| Resume text extracted from the upload | Personal | IndexedDB `proxa-<user id>`, key `master` | Anthropic, **once**, whole, to build the master | Delete all data | `app.js` master page, `core/master.js` `masterPrompt` |
| Master resume (structured, confirmed by the user) and its SHA-256 | Personal | Same database | Anthropic, on each tailoring call: summary, skills, employers, titles, bullets, projects. **Not** name, email, phone, links or locations | Delete all data | `core/agent.js` `forModel` |
| Job criteria and run budget | User settings | Same database | Nobody | Delete all data | `app.js` run page |
| Job postings | Public | Same database (`jobs` store) | Anthropic, as job text in each tailoring call | Delete all data | `finder.js` `searchBoards` |
| Tailored resumes, check results, decisions and their hashes | Personal | Same database | Nobody | Delete all data | `app.js` job page, `core/gate.js` |
| Autofill handoff: contact details from the master (name, email, phone, location, links), the profile (work history and education from the master, plus the Profile answers: authorization, sponsorship, relocation, start date, salary, self-identification), the master and the job's text for drafting, the banned words, answers the user kept, the approved resume as a PDF and its SHA-256, the job's title, company and form URL | Personal, and for self-identification sensitive (it defaults to decline) | The extension's `chrome.storage.local`, key `fills` | Claude (the master, the non-self-identification Profile answers, the job text and the page's questions) when the user clicks Draft answers. The employer's application site, only when the user clicks Fill on that job's form (or a page that names the company). The fields go into the form; the PDF is attached, and some sites read it at once, before Submit | The approval's 24-hour expiry, a new decision on that job, a newly confirmed master, Clear all in the side panel, or Delete all data | `core/handoff.js`, `proxa-extension/background.js` `handoff`, `fill.js` |
| Run logs (tool calls, allowed or denied; stop reason) | Operational | Same database, last 50 runs | Nobody | Delete all data | `app.js` `startRun` |
| Theme | Preference | `localStorage` `proxa-theme` | Nobody | Browser data cleared | `boot.js` |
| Demo account data | Synthetic (fictional Alex Rivera) | IndexedDB `proxa-demo` | Nobody: the demo uses the Replay model | Reset demo | `demo.js`, `replay.js` |
| Eval postings | Public | `eval/data/jobs-2026-12-20.json` in the repo | Anthropic, during `npm run eval:live` | In git | `scripts/snapshot.js` |
| Test and eval resumes | Synthetic | `tests/fixtures.js`, `proxa-web/js/demo.js` | Anthropic, during live eval | In git | |

## How Claude is reached

The page never holds a Claude credential. It posts a request to the Proxa extension (`proxa-web/js/bridge.js`), which
accepts it only from the two Proxa app origins (`proxa-extension/background.js` sender check, S1). The extension
passes it to the user's own Claude Code through the connector (`proxa-connector/host.js`), which runs `claude -p` with
all tools turned off in a private temporary folder that is deleted after each call (S4). An Anthropic API key, if the
user chooses that instead, is stored only in the extension's storage.

## Deletion

Settings, **Delete all data**, removes the user's whole IndexedDB database, tells the extension to drop every
autofill handoff, and signs them out (`proxa-web/js/db.js` `wipeAll`, `app.js`). Nothing exists elsewhere to delete,
except what Anthropic keeps under the user's own account terms, and what an employer's site keeps from a form the user
filled or submitted.

## Limits stated plainly

- Sign-in is identity **for this browser**, not a security boundary. The token's audience, issuer and expiry are
  checked, but its signature is not verified, because there is no backend. Someone with access to the same browser
  profile can read its data. (`auth.js` header comment.)
- Data is not encrypted at rest beyond what the browser and operating system do.
- There is no export or backup; clearing site data loses the master and decisions (premortem item 10).

## Addendum: C12 to C17, 2026-12-21

Drafted by Claude (Opus 5.5) from the code after Vrajesh's decisions of 2026-12-20 and 2026-12-21 (five tabs, any local
model, sign-in from Proxa, the one-click and self-updating connector, the Chrome Web Store). Rows above still hold
except where a row here replaces them.

| Data | Kind | Where it is kept | Leaves the computer to | Kept until | Code |
|---|---|---|---|---|---|
| Sign-in (C12) | Personal | As above. The demo account was removed; the only other account is **local test mode** (`?e2e=1`, only on `http://localhost`): a synthetic Test User and the Replay model, labeled on every screen | Nobody | As above | `auth.js`, `app.js` |
| Model requests (C13) | Personal (master, answers) and public (job text) | Not kept by the connector | The provider of the model the user picked: Anthropic (Claude Code) or OpenAI (Codex CLI, ChatGPT), under the user's own account. If the default model's call fails, the same request goes once to the backup, which may be the other provider. Gemini CLI is refused | The provider's own terms | `core/models.js`, `proxa-extension/background.js`, `proxa-connector/host.js` `ask` |
| Model sign-in (C16) | Authentication, held by the tool, not by Proxa | The tool's own usual place (Claude Code's or Codex CLI's config folder); Proxa stores nothing of it | The user signs in on Anthropic's or OpenAI's own page. The sign-in link and one-time code exist only in the connector and the extension's own sign-in tab, which web pages cannot read | The tool's own sign-out | `host.js` `startSignin`, `background.js` `signinOp`, `signin.html` |
| Connector update check (C17) | Operational | `update.json` beside the program (time and result of the last check) | github.com: a plain HTTPS request for `latest.json` at most every 6 hours, then that version's program if it is newer. No user data is sent; GitHub sees the computer's IP address | Next check; removed by `--uninstall` | `host.js` `maybeStartUpdate`, `runUpdate` |
| Connector log | Operational, can hold model tool error text | `~/.proxa-connector.log` | Nobody | Until the user deletes it (no rotation) | `host.js` `log` |
| Job search (C14) | Public | Browser IndexedDB (results and the career-page list in Settings) | The job boards' public APIs, read only | Delete all data | `finder.js` |
| Web Store listing (C15d) | Disclosure | Google's dashboard | Google | The listing | `docs/webstore/README.md` (matches `proxa-web/privacy.html`) |

Changed since the first version: the connector now also writes its own update record and, on each start, its host
manifest (C17e). The privacy page states the update check (`proxa-web/privacy.html`, updated 2026-12-21).
