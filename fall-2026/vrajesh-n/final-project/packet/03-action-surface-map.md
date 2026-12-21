# 03 Action-surface map

Drafted by Claude (Opus 5.5) on 2026-12-20 from the code; Vrajesh reviews it. The autofill rows were added later the
same day, after Vrajesh decided the extension should fill application forms (contract C6), and updated again when he
decided it should fill every field on any application site, with the user still pressing Submit (contract C7).

Everything the system can do, sorted by what it touches, with the code that enforces each limit. "Enforced" means a
line of code refuses it, not a prompt asking the model to behave.

## The loop's tools

The loop (`proxa-web/js/core/agent.js`) holds no references to fetch, storage or the extension. It reaches the world
only through `invoke`, which `guard()` (`proxa-web/js/core/policy.js`) builds from an allow list
(`proxa-web/js/app.js` line 211: `search_jobs, read_job, ask_claude, save_local`). Every call, allowed or denied, is
logged and shown in the run's policy log.

| Tool | Kind | What it touches | Limits and where they are enforced |
|---|---|---|---|
| `search_jobs` | Read | Public Greenhouse, Lever and Ashby job-board JSON | Only these hosts can be fetched: page CSP `connect-src` (`app/index.html`) |
| `read_job` | Read | One Greenhouse posting's JSON, when the list had no description | Same CSP; counted against `maxReads` (`agent.js`) |
| `ask_claude` | Send | The user's Claude, via the extension and connector | Counted against `maxCalls`; the page can call only `ping`, `claude`, `handoff` and `unstage` (`proxa-extension/bridge.js` OPS, `background.js` `PAGE_OPS` and sender check `fromApp`); the request is rebuilt from known fields and capped (S7); Claude Code runs with `--tools ''` (no tools) in a private temp folder (`proxa-connector/host.js`) |
| `save_local` | Write | This user's IndexedDB only | `db.js` opens `proxa-<user id>` only |

## Never

| Action | Enforced by |
|---|---|
| Apply, submit, send, email, mail, message, post, reply, publish, upload, log in, delete (as a tool) | `policy.js` never-list: refused even if put on the allow list (failure case F26) |
| Submit any web form from the app | Page CSP `form-action 'none'` |
| Submit, or click anything on, an employer's application form | `proxa-extension/fill.js` sets values and dispatches only `input` and `change` events. It has no click, submit, `requestSubmit` or key event, and a test scans its source for them (`tests/autofill.test.js` C6c, `tests/autofill-everywhere.test.js` C7d). Submitting is the user's own click |
| Autofill from the loop | Not a tool: the loop's allow list has no fill or handoff tool, and `apply`, `submit` and `upload` are on the never-list. Autofill starts only from two user clicks: Autofill in the app, then Fill in the side panel |
| Read or script a page without the user's click | No standing host access except `api.anthropic.com`, and no content script on job sites. `https://*/*` is an `optional_host_permission` that Chrome's own prompt asks the user to grant at the first Fill, Draft answers or Read this job click (`manifest.json`, C7b, C8a). Read this job only reads the current tab (`job.js`, no clicks or typing) and stores nothing until the user clicks Tailor in Proxa. It cannot be one site at a time: a side panel cannot read the tab's address otherwise. The script runs only on those clicks, only in the current tab, and only when that tab is the approved job's own form or names the job's company and is a site the user confirmed by its host name for that approval (`sidepanel.js` `target`, `askOrigin`, `fill.js` `sameForm`, `sameCompany`; security review of 2742b7f) |
| Fill another company's form with this job's resume | With a known form address, `sameForm(tabUrl, formUrl)` must match the board, company and job id. Without one, `sameCompany` must find the company's name as whole words in the page's host name, title or main heading, otherwise Fill is refused; and because a page controls its title and heading, the user confirms the site's host name once, binding the approval to that origin (another origin asks again) (C6c and C7b tests, E2E `evidence/15-e2e-c7.txt`) |
| Mark a job as applied, or contact an employer about it | A stage changes only on the user's own move in the app, or their "I submitted it" click in the side panel after Fill; nothing is inferred from a page. A mark holds only the job id and time, and the app applies it only to a job whose resume the user approved (`core/tracker.js` `moveTo`, `applyMarks`; `background.js` `addMark`). Follow up is a label for the user; nothing is sent (C9 tests, E2E `evidence/21-e2e-c9.txt`) |
| Overwrite what the user typed, or answer questions for them | `plan` fills only empty fields, one resume input at most, and never a checkbox. Values come only from the master and the user's own Profile answers (`core/profile.js`, nothing guessed; self-identification defaults to decline). A select or radio group is set only when exactly one option matches (`choose`). Referral, reference, recruiter, emergency, manager, supervisor, preferred-name, pronoun and how-did-you-hear fields are never filled. A free-text question is filled only with an answer the user kept in the side panel; a Claude draft that fails the C1 check (`checkAnswer`) cannot be kept as written (C7c tests) |
| Run shell commands, read or write files through Claude | Connector passes `--tools ''`, `--safe-mode`, `--strict-mcp-config`, `--disable-slash-commands` (`host.js`) |
| Use a resume without the user's approval | Download and Autofill re-check the approval at click time (`app.js` job page, `core/gate.js` `check`, `core/handoff.js` `handoff`). The extension drops a handoff when the approval expires, when the user decides again on that job, or when a new master is confirmed |
| Keep going because the model said so | Stops come only from budget and state (`agent.js` `end(...)`); model text is parsed as JSON data only |

## Outside the loop (user actions in the UI)

| Action | Kind | Notes |
|---|---|---|
| Sign in with Google | Identity | Google Identity Services script, allowed by CSP `script-src` and `frame-src` |
| Upload a resume | Read (local file) | Read in the page; the file is not kept |
| Build the master | Send | One `ask` call with the resume text; the result is checked against the upload (`checkMasterSource`) before the user confirms |
| Approve, refuse, defer | Write (local) | Bound to the shown HTML, master and job by SHA-256 |
| Download PDF | Local file | Saves the approved resume as a PDF (`core/pdf.js`, the same words as the approved HTML, C6a); refuses if the approval no longer holds. If a character cannot be shown in the PDF font, it falls back to printing the HTML |
| Autofill | Send (to the extension) | Hands the extension the contact fields, the profile (history from the master plus the Profile answers), the master and the job's title, company and description for drafting, the banned words, the approved PDF and the approval's expiry (`core/handoff.js`), then opens the employer's form when its address is known. Refuses if the approval no longer holds |
| Draft answers (side panel) | Ask Claude, then show | On the user's click: reads the open questions on the job's form, asks Claude to draft them from the master, profile and job only, runs each draft through `checkAnswer`, and shows them for the user to edit and keep. Nothing is written into the page |
| Fill (side panel) | Write, into a third-party form | On the user's click: fills empty fields (contact, each experience and education section the form shows, Profile answers, kept answers) and attaches the PDF on the job's form, then lists what it filled and what it left. Some sites read the attached file at once, so the resume can reach the employer's site before Submit; the side panel says so before the click. The user checks the form and submits it |
| Delete all data, sign out | Delete (local) | Only the user's own database and session |

## Addendum: C12 to C17, 2026-12-21

Drafted by Claude (Opus 5.5) from the code. The loop's tools and the never-list above are unchanged; `ask_claude`
now reaches whichever model the user picked (C13).

| Action | Kind | Authority it needs | Limits and where they are enforced |
|---|---|---|---|
| Agent session chat (C12) | Send (ask) | The user's message in a session | Same `ask` path and budget as tailoring; the answer is shown, never acted on (`app.js` agent page) |
| Ask a model other than Claude (C13) | Send | The user picked it as default or backup in Profile, Models | Codex runs `codex exec --sandbox read-only`, approvals never, web search off, a long list of features off (`host.js` `CODEX_OFF`); Gemini CLI is refused until it can be locked down the same way (`usable`) |
| Start a model tool's sign-in (C16) | Run a vendor program that will write its own credential | The user's click on Sign in, then the user's approval on Anthropic's or OpenAI's page | Fixed arguments only (`claude auth login`, `codex login --device-auth`); refused when the tool is already signed in, so no page can replace the user's account; the web page has only `signinPage` (open, state, cancel) and never sees the link or the code; one at a time; stops after 15 minutes or when the tab closes (`host.js`, `background.js`; security review fix `eefec14`) |
| Install the connector (C15) | Write: a folder under `%LOCALAPPDATA%\Proxa\Connector` and four `HKCU` registry keys | The user opening the downloaded program (no administrator rights) | Any argument it does not know prints help and changes nothing (`modeOf`, connector 0.6.1); `--uninstall` removes the keys, the manifest and the folder |
| Replace its own program with a newer version (C17) | Network read (github.com) and write (its own program file, its update record, its manifest's allowed ids) | **No click each time.** The user was told at install that it keeps itself up to date | Only the installed Windows program; at most every 6 hours; only a version newer than its own, whose `latest.json` carries a valid ECDSA P-384 signature by the Proxa release key built into the program, and whose downloaded program has exactly the signed SHA-256; the old program is moved aside, and put back if the swap fails (`host.js` `checkRelease`, `runUpdate`; tests C17; E2E `evidence/58-e2e-c17-self-update.txt`, which also shows a wrongly signed release refused). This is the one action Proxa takes without a per-instance click; it touches only Proxa's own program, and uninstalling stops it |
| Allow the Web Store extension (C17e) | Write: its own host manifest | Same as above | Rewrites only `allowed_origins`, only when it differs from the program's own list (`syncManifest`) |
