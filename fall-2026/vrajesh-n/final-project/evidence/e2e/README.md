# E2E screenshots, 2026-12-20

Taken by Claude (Opus 5.5) driving the real app with Playwright against `npm run serve` (http://localhost:8080/app/),
Chromium 1360x860 and 390x844. The demo account was used, with the **Replay model** (a seeded stand-in, not Claude).
The jobs are real public postings read live from the Greenhouse and Ashby boards at the time of the run.

| File | What it shows |
|---|---|
| e2e-01-signin.png | Sign-in screen. GOOGLE_CLIENT_ID was still empty, so the Google button is replaced by a notice |
| e2e-02-home.png | Demo home after sign-in: master confirmed, Replay on, nothing run yet |
| e2e-03-run.png | Find and tailor: criteria and run limits |
| e2e-04-run-done.png | First run: 61 boards read, 3 jobs passed the screens, 2 skipped for low skill overlap, 1 tailored, stop: no more matching jobs |
| e2e-05-job.png | The job page before a decision: Download PDF disabled, C1 passed |
| e2e-06-approved.png | After Approve: Download enabled, the three hashes shown |
| e2e-08-master-warn.png | Editing the master: a number and a tool typed in that are not in the uploaded text are flagged |
| e2e-09-voided.png | After the master changed: "Approval no longer valid: your master resume changed", Download disabled again |
| e2e-10-settings.png | Settings: model choice and the seeded-fabrication switch |
| e2e-11-run-fabricate.png | Run with seeded fabrication on: C1 found a new-term on each of 4 drafts, one repair each, 8 calls |
| e2e-13-sources.png | Where each line came from: every bullet shown next to its master line |
| e2e-14-job-dark.png | Job page, dark theme, showing what the first draft got wrong |
| e2e-21-upload-check.png | The sample PDF (proxa-web/sample) uploaded: pdf.js read it in the page, the Replay model returned the master, and the source check found nothing missing |
| e2e-16-home-mobile.png, e2e-18-run-mobile.png, e2e-19-jobs-mobile.png | Mobile layout |
| e2e-22-landing.png, e2e-23-landing-mobile-dark.png | The landing page (light, full page; mobile, dark). Its board mock-up is labeled as sample data |
| e2e-28-profile.png | C7: the Profile page with answers set (authorization, sponsorship, start date, salary, veteran) and the history autofill reads from the master |
| e2e-29-sidepanel-drafts.png | C7: Draft answers. One draft passes and is kept; the other has an invented number and tool, is flagged, and cannot be kept as written |
| e2e-30-form-filled.png | C7: the invented Acme form (`c7-form.html`) after Fill: contact, both experience blocks, education selects, profile questions, kept answers; how-did-you-hear, referrer, the picker and every checkbox left |
| e2e-33-sidepanel-confirm-site.png | C7b: a site that is not a known form address is shown by its host name and must be confirmed before Proxa reads or fills it (added after the security review of 2742b7f) |
| e2e-31-sidepanel-report.png, e2e-32-sidepanel-report-dark.png | C7: the report: fields filled, fields left by label, the click-only picker, required fields still empty |

The C7 shots come from `autofill-everywhere-e2e.mjs` (log: `evidence/15-e2e-c7.txt`), with two test shims described at
the top of that script. "Not allowed" under the Claude connection is one of them: the side panel is opened as a tab,
and the extension refuses connection calls from tabs.

Defects found while taking these, and fixed before the commit that added them:
- The resume preview was laid out 1.25x wider than its frame (clipped on the right). An opaque-origin sandboxed iframe was
  laid out at a different scale; the preview now uses `sandbox="allow-same-origin"` (still no scripts).
- Editing a master field then clicking Confirm redrew the whole editor on blur, replacing the button mid-click
  (console: NotFoundError). Only the warning banner is redrawn now.
- Pages waited up to 1 s for the extension check before drawing; they now draw first (about 85 ms).
- On phones, long job titles widened the page (grid `1fr` minimum); fixed with `minmax(0,1fr)`. The demo banner and the
  Jobs filter bar now wrap or scroll.
- Light theme secondary text measured 3.4:1 against the page, below WCAG AA (4.5:1); `--text-3` and `--accent-ink`
  were darkened, now 4.8:1 or more. The landing install cards overflowed on phones (an inline 3-column grid).
- The sample PDF first lost the end of its long skills line: text past the page edge is not extracted by pdf.js. The generator now wraps lines.

Autofill (C6), run by Claude on 2026-12-20, fictional data only:

- `e2e-24-autofill-fixture.png`: `proxa-extension/fill.js` run on `tests/forms/application-form.html`, a fixture form that imitates Greenhouse and Lever markup (not a real site). It filled first and last name, phone, location and GitHub, and attached the PDF (`%PDF-1.4`, 2586 bytes). It kept the email the user had typed. It left the cover letter, current company, referrer, "how did you hear", "why us" and the work-authorization radios empty, and reported 3 required fields left. It never submitted.
- `e2e-25-job-autofill-button.png`: the job page after Approve in the Playwright browser, which has no extension, so Autofill is disabled with the reason. Download PDF saved `Alex Rivera - Robinhood.pdf`, and pdf.js read it back.
- `e2e-26-autofill-sent.png` and `e2e-27-sidepanel-autofill.png`: the real unpacked extension (v0.7.0) in Chromium, using script `autofill-extension-e2e.mjs`, with output in `../11-autofill-e2e.txt`.
  - After Approve, Autofill was enabled. It handed off to the extension and opened `https://jobs.lever.co/acme/abc-123/apply`.
  - The extension stored the record: the PDF, its SHA-256 and the contact fields, valid for 24.00 hours.
  - The side panel listed the record.
  - Refuse in the app removed it from the extension.
- Not covered by these runs: Chrome's permission prompt, and a fill on a live job site. Both need a person at a real Chrome.

Job page panel (C8), run by Claude on 2026-12-20 with `job-panel-e2e.mjs` (log: `../18-e2e-c8.txt`), fictional data only, against the invented
posting `c8-job.html` and three variants of it. The same two shims as the C7 run. The side panel shots show only its This job section,
because the Connection card below it names the Claude account of whoever runs the script.

| File | What it shows |
|---|---|
| e2e-34-sidepanel-job-empty.png | C8: the master is synced, no job read yet |
| e2e-35-sidepanel-job.png, e2e-36-sidepanel-job-dark.png | C8: Read this job on a page with schema.org JobPosting data: 73% skill overlap (8 of 11), the screen notes, the skills in the master and the three it lacks |
| e2e-37-app-job-from-page.png | C8d: after Tailor in Proxa, the app took the job at #/inbox, tailored it with the Replay model and opened it for the gate |
| e2e-38-sidepanel-job-screened.png | C8b: a posting that asks for a clearance shows why the criteria would skip it |
| e2e-39-app-job-skipped.png | C8d: that posting saved as skipped with its reason and a Tailor this job button; nothing was tailored until it was clicked |

Defects found while taking these, and fixed before the commit that added them:
- Tailor in Proxa did nothing when the panel was opened as a tab: the background refused the panel's own ops from any tab. It now
  recognizes its own pages by the sender address Chrome sets (`allowed`, C8e), which also ends the "Not allowed" artifact above.
- The "Sent to Proxa" line vanished at once: the app's sync on start re-rendered the panel. It now re-renders only when the master,
  criteria or banned words change.
- Job descriptions lost their list bullets, then showed a blank line between bullets; list items are now "- " lines.
- The skipped job's screenshot caught the page mid fade-in; the script now waits for it.

Application tracker (C9), run by Claude on 2026-12-20 with `tracker-e2e.mjs` (log: `../21-e2e-c9.txt`). The demo account with seeded
jobs at fictional companies (Northwind Labs, Contoso Data, Fabrikam, Litware, Tailspin Toys), then a real approval of the invented Acme job,
Fill on `c7-form.html` and "I submitted it" in the side panel. Same shims as the C7 run.

| File | What it shows |
|---|---|
| e2e-40-tracker.png, e2e-42-tracker-dark.png | C9: the board (light; dark after moving Northwind to Applied): stats, five columns, Follow up on the job applied 18 days ago |
| e2e-41-tracker-mobile.png | C9: the tracker on a phone; the columns scroll sideways, and the tab bar uses short labels |
| e2e-43-job-tracker-card.png | C9: a job page's Tracker card: stage, the history of moves and notes |
| e2e-44-sidepanel-mark-applied.png | C9c: the side panel's Fill report with "Marked as applied" |

Defects found while taking these, and fixed before the commit that added them:
- CSV dates were UTC, so a move on a US evening was dated the next day; they are now the user's local day.
- The stage menus on the cards clipped their text, and the five columns did not fit a 1360 px window.
- With seven items, the phone tab bar wrapped "Find and tailor"; the tab bar now shows Tailor and Master.

Seen and not fixed (recorded for the evaluation): "Remote - Estonia" passed the US-only screen, the same gap as "Belgrade, Serbia" in the eval snapshot. Fixed later in C14 (eval case F17 now caught).

Agent feed (C10), run by Claude on 2026-12-20 with the feed E2E script (log: `../24-e2e-c10.txt`; the script was removed in C14, when the Feed page it drove had been replaced by Jobs in C12; `jobs-e2e.mjs` covers the page now). The demo account; the Lever and Ashby
answers for two fictional companies (Acme Labs, Globex) are invented in the script and served by Chromium's request routing, so no
real board is read. One senior title and one clearance posting are in the answers and must not appear.

| File | What it shows |
|---|---|
| e2e-45-feed.png, e2e-47-feed-dark.png | C10: the feed ranked 100%, 80%, 40% with matched and dashed missing skills (light; dark after the top job was tailored, so it shows Open) |
| e2e-46-feed-tailored.png | C10b: Tailor from the feed opens the job ready for review; approval stays with the user |
| e2e-48-feed-mobile.png | C10: the feed on a phone, and the tab bar with seven items; Profile and Settings moved to the top bar |

Defects found while taking these, and fixed before the commit that added them:
- With nine items the phone tab bar overlapped its labels; Profile and Settings are now icons in the phone top bar.
- On a phone the feed row squeezed the title into a narrow column; the row now wraps under the score.
- The legend called the matched skills green; they are blue, and the legend now says filled.

One pipeline in five tabs (C12), run by Claude on 2026-12-20 with `pipeline-e2e.mjs` (log: `../28-e2e-c12.txt`). Local test
mode on http://localhost (`#/home?e2e=1`): a local test user and the labelled Replay model. The sample resume is the fictional
Alex Rivera; the Lever and Ashby answers for Acme Labs and Globex are invented in the script. The demo account was removed in
C12, so the scripts above that open `?demo=1` no longer run as written; `pipeline-e2e.mjs` covers the same app paths.

| File | What it shows |
|---|---|
| e2e-50-sign-in.png | C12e: sign-in is Google only; with no client ID the page says it is not set up |
| e2e-51-profile-master.png | C12a: Profile with its four sections; the master resume confirmed |
| e2e-52-jobs.png | C12b: Jobs with the search folded, matches ranked, Create resume on each |
| e2e-53-agent-log.png, e2e-57-agent-dark.png | C12c: an Agent session's log, with the exact prompt sent opened (light; dark after approval) |
| e2e-54-agent-chat.png | C11, C12c: the chat inside the session, answered from master lines and labelled as the Replay model |
| e2e-55-tracker.png | C12: the tracker card links to the resume used; moved to Applied |
| e2e-56-home.png, e2e-59-home-mobile.png | C12d: Home with the setup step left, the stage counts and the queue |
| e2e-58-jobs-mobile.png | C12: Jobs on a phone with the five-tab bar |

Defects found while taking these, and fixed before the commit that added them:
- The Home tile "Ready to apply" wrapped onto two lines and pushed its number down; it is now "To apply".
- The tracker card's "Resume approved" link with its date wrapped; it is now "View resume".
- The sign-in page still described the old automatic loop; it now describes picking a job.


## C13: any local model, one account, one session

Run by Claude on 2026-12-20 with `models-e2e.mjs` (first log: `../31-e2e-c13.txt`; after Gemini became Coming soon:
`../33-e2e-c13-gemini-soon.txt`): the real app, the real unpacked extension and the real Proxa Connector in Chromium.
Codex CLI is the real, signed-in tool; Claude Code is replaced by a stand-in that says it is signed in and fails every
call (a controlled outage), so with Claude as the default every call falls back to Codex (ChatGPT). The
script points Chromium's own native-host key (HKCU\Software\Chromium) at this repo's connector for the run and puts the old
value back; Google Chrome's key is not touched. Screens show plans, never an email.

| File | What it shows |
|---|---|
| e2e-60-models-connect.png | C13a, C13b: Profile, Models in test mode; + Connect a model lists ChatGPT (found on this computer) and Gemini (Coming soon, cannot be picked) |
| e2e-61-models.png, e2e-66-models-dark.png | C13a, C13b: Claude default and ChatGPT backup, each with its status and its lock stated |
| e2e-67-models-mobile.png | C13b: the same on a phone |
| e2e-62-sidepanel-account.png | C13c: the side panel shows the app's account and models; no sign-in, API key or model picker of its own |
| e2e-63-agent-fallback.png | C13b: the session asks Claude, records its failure with the reason, and records ChatGPT's answer |
| e2e-64-sidepanel-filled.png | C13d: Fill, two drafted answers (by the backup), and "I submitted it" |
| e2e-65-agent-same-session.png | C13d: back in the app, the fill, the drafts and the submission are steps in the same session; the job is Applied |

Defects found while taking these, and fixed before the commit that added them:
- Coming back to the app after filling a form did not show the new steps: the events were taken only when the app
  loaded, and the open session was not redrawn. Now they are taken when the Proxa tab is shown again, and the page redraws.
- The Models header buttons dropped below the long lead text; they now sit beside it.
- On a phone the test mode banner squeezed its text beside its button; the button now wraps below. The Profile section
  strip now scrolls the open section into view.
- The side panel said "Ready enterprise plan" and left a dangling "then" before Check again.
- A failed default read "computer.)," with the tool's full stop inside the parenthesis.

## C14: Jobs that filter like filters

Run by Claude on 2026-12-20 with `jobs-e2e.mjs` (log: `../36-e2e-c14.txt`): the real app in Chromium with the local test
account (Replay model). Greenhouse, Lever and Ashby answers for three fictional companies (Initech, Acme Labs, Globex) are
invented in the script; Greenhouse descriptions answer after 1.5 s so the reading state shows. The script counts board
requests to prove that no filter change searches again, and Greenhouse description requests to prove only shown jobs are read.

| File | What it shows |
|---|---|
| e2e-70-jobs-reading.png | C14b: right after Find jobs, the Greenhouse rows are being read: no score, Create resume not yet available |
| e2e-71-jobs.png | C14a: the default filters (past 3 days, up to 3 years, United States, defense hidden) once every row is read |
| e2e-72-jobs-filtered.png | C14a: six filters changed, Search in results narrowing to one job, Reset filters (6) |
| e2e-73-jobs-mobile.png, e2e-74-jobs-dark.png | C14c: the search bar, every job title chip shown, on a phone and in dark mode |
| e2e-75-settings-job-search.png | C14c: Profile, Settings, Job search: excluded title words, companies to skip, the career pages folded away |

Defects found while taking these, and fixed before the commit that added them: jobs in Estonia, Greece and other countries
passed "United States" (the non-US list was short, and the US-name check was case-sensitive, so "United States" never
counted); the Job search card made the right column of Settings much taller than the left; Reset filters wrapped onto a
line of its own under the filter pills; toasts covered the pipeline's Jobs screenshot.

## C15: One-click connector

Run by Claude on 2026-12-20 with `connector-e2e.mjs` (log: `../40-e2e-c15-connector.txt`): the built
`dist/ProxaConnector.exe`, the real extension and the real app in Chromium with the local test account. The script backs up
the four browser registry keys, points LOCALAPPDATA at a temporary folder, runs the installer, checks the extension reaches
the installed copy (version 0.6.0), runs `--uninstall`, and restores the keys.

| File | What it shows |
|---|---|
| e2e-80-models-connector-installed.png | C15a: once the program is installed, Models has no setup card and Claude shows its real status |
| e2e-81-models-setup-download.png | C15b: with no connector, the setup card's Download the connector button and the SmartScreen note |

Defects found while taking these, and fixed before the commit that added them: `--uninstall` left its folder behind because
Node quoted the cleanup command for cmd.exe; a store install would have trusted the `http://localhost:8080` app page (the
store package now drops it, and the extension trusts only the app sites its manifest lists).

Rerun with connector 0.6.1 (log: `../43-e2e-c15-connector-args.txt`), after `--version` on the released 0.6.0 program
installed it: any argument it does not know now prints its version and usage and changes nothing (`../42-red-connector-args.txt`).

## C16: Sign in to a model from Proxa

Run by Claude on 2026-12-20 with `signin-e2e.mjs` (log: `../51-e2e-c16-signin-review.txt`; the first version's run is
`../46-e2e-c16-signin.txt`): the real app, the real unpacked extension and this repo's connector in Chromium, with
stand-ins for Claude Code and Codex CLI that print what the real tools print and finish when the script approves them
(the step a person takes on Anthropic's or OpenAI's page). The connector was also run against the real tools in
throwaway config folders (log: `../47-signin-real-tools.txt`), and the installer run was repeated on connector 0.7.1
(`../52-e2e-connector-0.7.1.txt`).

A security review of the first version found that the web page received the link and the code and could pass a code
back, so any script on a trusted app page could sign the user's tool in to its own account. In this version only the
extension's own sign-in tab sees them; the run checks that the app page holds neither, that a page asking for them or
passing a code is refused, and that a tool already signed in cannot be signed in again.

| File | What it shows |
|---|---|
| e2e-82-signin-chatgpt.png | C16b: the Proxa sign-in tab for ChatGPT: OpenAI's page, the one-time code (copied), waiting, Cancel |
| e2e-83-signin-chatgpt-mobile.png | C16b: the same tab on a phone |
| e2e-84-signin-claude.png | C16b: the tab for Claude: Anthropic's page and a field for a code if the page shows one |
| e2e-85-signin-failed.png | C16b: a wrong code: Claude's own reason, and Try again |
| e2e-86-signin-both-ready.png | C16c: both signed in, nothing left to sign in to |
| e2e-87-signin-app-waiting.png | C16c: the app card while the tab is open: no link, no code, Cancel |

Defects found while taking these, and fixed before the commits that added them: the failure message showed the tool's
whole transcript instead of only why it failed; on a phone Copy wrapped under the code; the side panel hid Sign in until
the app had synced a master; a relayed Claude link handed over unquoted would have been cut at its first "&" and still
passed the site check (the connector now takes only a whole authorize link); after a failed sign-in the app card stopped
following the tab (Try again or closing it there left the card on Try again); the tab's failed and stopped titles lost
their colour to the box's paragraph style.

## C15c: An old connector gets the Download button

Run by Claude on 2026-12-20 with `update-e2e.mjs` (log: `../55-e2e-update-connector.txt`): the real app and the real
unpacked extension in Chromium, with a stand-in connector that answers like connector 0.7.0, one release before the
sign-in ops this Proxa needs. The script backs up the Chromium connector key and restores it. Before this change such a
connector counted as installed, so Models offered a sign-in that would fail and showed no Download button
(`../54-red-connector-min.txt`; green: `../56-green-connector-min.txt`).

| File | What it shows |
|---|---|
| e2e-88-models-update-connector.png | C15c: Models with an old connector: one Update the Proxa Connector card with the Download button |
| e2e-89-sidepanel-update-connector.png | C15c: the side panel says the same, with a link to the download |

Defects found while taking these, and fixed before the commit that added them: the side panel printed the download address
as plain text instead of a link; Models showed the long first-time setup card and a red banner with the raw address
instead of one short update card.

## C17: The connector updates itself

Run by Claude on 2026-12-21 with `self-update-e2e.mjs` (log: `../58-e2e-c17-self-update.txt`): two real programs
built from this repo's `host.js` by `scripts/build-connector.mjs` (0.8.0 and a copy that says 0.8.1, both with a test
release key made by the script; the real private key is only in the repository secret), 0.8.0 installed by opening
it as a user does into a temporary LocalAppData, and the real extension in Chromium. A local web server plays the
GitHub releases page at the real paths. The four browser registry keys are backed up and restored. The installer run
was repeated on the real 0.8.0 build (`../59-e2e-connector-0.8.0.txt`), whose first check against the real GitHub
found no `latest.json` yet and changed nothing; the old-connector run was repeated with `CONNECTOR_MIN` 0.8.0
(`../60-e2e-update-connector-0.8.0.txt`). Tests: red `../57-red-self-update.txt`, green `../61-green-self-update.txt`.

What it checks: the first start answers as 0.8.0 without waiting for the check; a hidden copy reads `latest.json`,
then that version's own program, checks the signature and the SHA-256 and swaps itself, with no click and no update
file left behind; the next start is 0.8.1; no second check within 6 hours; the program moved aside is removed once
nothing runs it; Profile, Models has nothing for the user to do; a later release signed with another key is refused
before its program is downloaded; each outcome is one line in the connector log; the updated program still uninstalls.

| File | What it shows |
|---|---|
| e2e-90-models-after-self-update.png | C17d: Models after the connector updated itself: no setup or update card, Claude Ready |

Found while building it, and fixed before the commit that added it: the unit tests wrote their update outcomes into
the real `~/.proxa-connector.log` (the test now gets its own home folder); the first key was Ed25519, replaced before
anything depended on it by ECDSA P-384, the curve current US guidance names until post-quantum signatures are
available in Node.

Rerun on 2026-12-21 for C17e (log: `../63-e2e-c17e-store-id.txt`; tests red `../62-red-store-id.txt`, green
`../65-green-store-id.txt`): the script now builds this repo's connector (0.8.1) and a copy one patch newer, and after
the install sets the manifest back to what connector 0.8.0 wrote (the unpacked extension only). Once Chromium starts
the connector, the manifest allows the Chrome Web Store extension again, with its path unchanged. The installer run on
the real 0.8.1 build: `../64-e2e-connector-0.8.1.txt`.

## C13e: Test mode reaches the extension

Run by Claude on 2026-12-21 with `test-mode-e2e.mjs` (log: `../72-e2e-c13e-test-mode.txt`; tests red
`../71-red-test-mode-extension.txt`, green `../73-green-test-mode-extension.txt`), after the demo dry run
(`../69-demo-dry-run.txt`, script `demo-dry-run.mjs`) found that in local test mode the side panel showed the real model
and its Draft answers would have called it. The real app and the real unpacked extension in Chromium.

| File | What it shows |
|---|---|
| e2e-91-sidepanel-test-mode.png | C13e: the side panel's account card in test mode: the Replay model, and Draft answers off |

## C18: Review 2 fixes (2026-12-21)

- `review2-e2e.mjs` (`evidence/77-e2e-review2.txt`): the real app in local test mode and the real extension in Chromium.
  The app page reaches the extension and the landing page does not (V9). The side panel lists every Profile answer Fill
  may pick and says the site sees a filled field before Submit (V4, `e2e-92-sidepanel-will-fill.png`). On an invented
  form, Fill sets the visible fields, leaves "authorized to work in the US without visa sponsorship" for the user (V2) and
  does not touch a `display:none`, off-page or `aria-hidden` field (V4, `e2e-93-form-after-fill.png`); nothing is
  submitted. Removing a role from the master sends the approved resume back to check-failed, with Approve off (V1).
  Shims: `https://*/*` as a host permission (Chrome's prompt cannot be clicked here) and the side panel's tab query.
- `self-update-e2e.mjs` gained a third real build, correctly signed, that fails `--selftest`
  (`evidence/80-e2e-c18-self-update-rollback.txt`): it is put back, recorded as bad, and skipped at the next check
  without being downloaded again (V6).
- Found on the way, still stale: `autofill-everywhere-e2e.mjs`, `autofill-extension-e2e.mjs`, `job-panel-e2e.mjs` and
  `tracker-e2e.mjs` sign in the way the app did before C12 and use selectors from before the Profile tab. Their manifest
  shim was fixed (C13b removed `host_permissions`), but they do not run through; `pipeline-e2e.mjs`, `test-mode-e2e.mjs`
  and `review2-e2e.mjs` cover the same paths on the current app.
