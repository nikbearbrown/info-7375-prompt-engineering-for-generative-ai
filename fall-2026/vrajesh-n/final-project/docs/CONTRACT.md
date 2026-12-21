# Proxa core contract

Written before the core modules (`proxa-web/js/core/`) existed. The tests in `tests/` encode it and were committed with this file, before any implementation. If code and this file disagree, the code is wrong.

## Words

- **Master resume**: the structured resume built from the user's upload. The only source of facts.
- **Tailored resume**: what Claude returns for one job. It may select, reorder and reword master bullets. It never writes company names, titles, dates, education or contact details; the renderer copies those from the master.
- **Proposal**: a tailored resume waiting for the user, with the hashes of what the user will see.

## C1. Truthfulness check (`trace.js`, `checkTailored`)

A tailored resume fails, with one problem per breach, when:

1. a bullet's `src` is not the id of a bullet in the same master entry (`unknown-source`);
2. a bullet or the summary contains a number that is not in its source text (the master bullet; for the summary, the whole master) (`new-number`);
3. a bullet or the summary contains a technical term (a token with a capital letter after the first character, a digit, or one of `+ # .` inside it, such as `GraphQL`, `C++`, `K8s`, `Node.js`) that does not appear anywhere in the master (`new-term`);
4. any text contains an em or en dash (`dash`);
5. any text contains a banned word (`banned-word`);
6. a skill is listed that is not in the master's skills (`new-skill`);
7. an experience or project id is not in the master (`unknown-entry`);
8. a bullet or the summary contains an email address or a web address (`contact`), even one the master holds. Contact details belong in the header, which comes from the profile, never in model-written text (review R41; Vrajesh decided 2026-12-21 that this "must not happen").

It passes only when no problem is found. It is code, not a model call.

## C2. Human gate (`gate.js`)

- A proposal holds `jobId`, `resumeHash` (SHA-256 of the exact rendered HTML the user saw), `masterHash`, `jdHash` and `createdAt`.
- A decision is one of `approve`, `refuse`, `defer`. Anything else throws.
- `check(decision, current, now)` is valid only when the decision is `approve`, it is under 24 hours old, and all three hashes match the current HTML, master and job description. Each failure names its reason: `not-approved`, `expired`, `resume-changed`, `master-changed`, `jd-changed`.
- Refuse and defer are never valid. Defer leaves the job waiting; refuse closes it.

## C3. Permission policy (`policy.js`)

- Tools run only through `guard(impls, allow)`. A name not in `allow` throws `PolicyError`.
- A name that matches the never-list (`apply`, `submit`, `send`, `email`, `message`, `post`, `login`, `delete`) throws even if it is in `allow`.
- Every call, allowed or denied, is written to the call log.

## C4. The loop (`agent.js`, `runLoop`)

- Observe: `search_jobs`. Decide: `matchJob` (criteria plus skill overlap with the master, no model). Act: `ask_claude` to tailor, then C1. Record: `save_local`, one record per job with its status and reasons.
- A tailored resume that fails C1 gets one repair call with the problems listed. If it still fails, it is recorded as `check-failed` and never shown as ready.
- Jobs already in `seen` are skipped and never cost a model call.
- It stops at the first of: `max-jobs` (tailored count), `max-calls` (model calls), `deadline` (wall clock), `no-candidates`, `tool-errors` (3 errors in a row). The stop reason is returned. The model's text can never end or extend the loop.
- The loop never approves. Every ready resume waits for C2.

## Changes after review 1 (2026-12-20, `audit/review-1-core-2026-12-20.md`)

The sections above are the contract as first written. These changes came from the independent review. Each has a regression test named after its finding (`R1`, `R2`...) in `tests/core.test.js`, red in `evidence/04-red-after-review-1.txt` and green in `evidence/05-green-after-review-1.txt`.

- **C1:**
  - Text is NFKC-normalized and stripped of zero-width characters first.
  - A capitalized word that does not start a sentence, and a known tool name in any case, count as technical terms.
  - Number words (`three`, `thousand`, `twice`...) and inflation qualifiers (`over 300`, `300+`) count as `new-number` unless the source has them.
  - Numbers compare as numbers (`1,000` = `1000`).
  - Banned words match whole words and simple inflections.
  - More dash characters count (U+2010 to U+2015, U+2212, `--`).
  - New rule `missing-entry`: every master experience entry must be kept.
  - Generic acronyms (API, REST, CI, CD, SQL, UI...) are allowed.
- **C1b (new):** `checkMasterSource(master, uploadText)` flags any number or technical term in the master that is not in the uploaded text.
- **C2:**
  - The job hash covers id, company, title, URL and description.
  - A proposal needs a non-empty resume and description.
  - Both the approval and its proposal must be 0 to 24 hours old.
  - A malformed decision returns `malformed`.
- **C3:** never-verbs are matched on the words of a name in any case style. Added `mail`, `reply`, `publish`, `upload`, `logon`, `signin`. Failed calls are logged with their error.
- **C4:**
  - Budget fields that are not positive numbers fall back to the defaults.
  - New budget `maxReads` and stop reason `max-reads`.
  - Every tool call races the remaining time (`deadline`).
  - Search is retried up to 3 times.
  - A job is remembered (`seen`) only after its record is saved.
  - A failed repair keeps the first result.
  - Title, company and location screens run before `read_job`.
  - Skipped jobs are recorded but not remembered.
  - Job text cannot close the `<job>` block.
- **C5:** skills of 3 characters or fewer match exact case. `minSkills` that is not a positive number means 2.
- **Not fixed** (left to the human gate, stated in the audit note): a number is not bound to what it counts (R3); a term may move between employers (R4); the meaning of the summary (R5); a forged decision object in the user's own browser (R14).

## C5. Matching (`criteria.js`, `matchJob`)

- Uses the finder's existing title, company, location and description screens.
- Then counts master skills found in the job text (whole word, case insensitive). Below `minSkills` (default 2) the job is skipped with reason `low-overlap`.
- Deterministic: same inputs, same answer.

## C6. Resume file and autofill (added 2026-12-20, before the code)

Vrajesh decided on 2026-12-20 that the extension fills application forms, including attaching the resume file. This section and `tests/autofill.test.js` were written before `core/pdf.js`, `core/handoff.js` and `proxa-extension/fill.js` existed.

- **C6a. Resume file (`core/pdf.js`, `resumePdf(master, tailored)`):**
  - Returns the bytes of a PDF built from the same master and tailored resume as `renderResume`.
  - Its text, read back by pdf.js, has the same words in the same order as the text of the HTML the user approved. Section headings may differ in case.
  - A character the standard PDF fonts cannot show throws an error. It is never dropped or replaced.
- **C6b. Handoff (`core/handoff.js`):**
  - `fillFields(master)` takes contact details only from the master: first, last and full name, email, phone, location, and LinkedIn, GitHub and website links from `links`. Nothing comes from the tailored resume or the job.
  - `handoff({job, master, html, decision, pdf})` builds the record for the extension only when C2 `check()` is valid for that job, master and HTML. Otherwise it throws, naming the reason.
  - The record holds the job id, company, title, form URL, fields, the PDF (base64, file name, SHA-256), the approved `resumeHash`, and `validUntil`, which is the approval's own 24-hour expiry.
  - `formUrl(job)` is the employer's hosted application form for Greenhouse, Lever and Ashby jobs, and `''` for anything else.
- **C6c. The extension (`proxa-extension/`):**
  - It accepts a handoff only from the Proxa app (the S1 rule), and only when it holds a PDF of 2 MB or less and `validUntil` is in the future and no more than 24 hours away. An expired handoff is dropped and never filled.
  - It fills only when the user clicks Fill in the side panel. It fills only the current tab, and only on Greenhouse, Lever and Ashby hosts, which are optional host permissions that Chrome asks the user to grant. It has no standing access to any job site.
  - `sameForm(tabUrl, formUrl)`: it fills a tab only when the tab shows the form of the job the resume was approved for, so one company's resume is never attached to another company's form. This rule was added while building the side panel, with its test before its code.
  - `classify(field)` names a field from its label, name, id, autocomplete and placeholder. The result is a contact key, `resume`, or nothing. It never fills a referral, reference, emergency-contact, manager, "how did you hear", preferred-name, company, school or cover-letter field, any free-text question, or any checkbox, radio or select.
  - It fills only empty fields and never changes what the user typed. It attaches the resume to the first empty resume file input only.
  - It never submits. The fill script contains no click, submit, requestSubmit or key event. Submitting stays a human action, and `submit` and `apply` stay on the C3 never-list.
  - It reports which fields it filled and how many required fields it left empty, and it marks the filled fields on the page.
  - When the app records a new decision on a job, it removes that job's handoff from the extension. When a new master is confirmed, it removes them all.

## C7. Autofill everywhere (draft 2026-12-20, before the code)

Vrajesh decided on 2026-12-20 that Proxa's extension should work like a full job autofill (modelled on Jobright Autofill): every field, on any application site. He kept one rule from C6: the user presses Submit. Where C7 and C6c disagree, C7 wins; everything in C6 that C7 does not change still holds. This section and its tests come before the code.

- **C7a. Application profile (`core/profile.js`, `profileFields(master, answers)`):**
  - Returns every value autofill may use. From the master: the C6b contact fields, plus each experience entry (company, title, location, and dates split into start and end month and year, with `current` when the end is "Present"), each education entry (school, degree, dates split the same way) and the skills list.
  - From `answers`, which the user types on the app's Profile page and which is stored only in this browser: work authorization, need for sponsorship, willing to relocate, earliest start date, salary expectation, and the voluntary self-identification questions (gender, race or ethnicity, veteran status, disability). Each self-identification answer defaults to "decline to answer" until the user sets it.
  - Nothing comes from the tailored resume, the job or Claude. A value the master and the profile do not have is absent, never guessed. A date it cannot parse is kept as written, and its month and year are absent.
- **C7b. Where it fills:**
  - Any `https` page, and only after the user clicks Fill or Draft answers. The first such click asks Chrome for the optional host permission `https://*/*`, so Chrome shows its own prompt once; the user can withdraw it in Chrome at any time. It cannot be one site at a time: a side panel cannot read the tab's address without either this permission or the "read your browsing history" one. Proxa uses it only inside those clicks. Standing host access stays the Claude API only, and there is still no content script on job sites.
  - The user picks which approved resume to fill. When the job has a C6b `formUrl`, `sameForm` still decides. Otherwise `sameCompany(page, job)` must find the job's company name in the tab's host name, title or main heading, so one company's resume is never attached to another company's form. A page that does not name the company is refused, saying so. Because a page controls its own title and heading, that is not proof of whose site it is (security review of 2742b7f): the first Fill or Draft answers on a site for an approval shows the site's host name and asks the user to confirm it, and the approval is then bound to that origin. Another origin asks again.
- **C7c. What it fills (`classify` and `plan`, extended from C6c):**
  - Text fields: the C6c contact keys, plus the user's own current or past company, title, school, degree, start and end dates, salary expectation and earliest start date. Fields about other people stay refused: referral, reference, recruiter, emergency contact, manager, supervisor, and "how did you hear".
  - Selects and radio groups: only for profile questions with an answer (authorization, sponsorship, relocation, degree, and self-identification). It picks the one option whose text matches that answer, accepting common wordings such as "Yes", "I am authorized" and "I decline to self-identify". When no single option matches, it leaves the question.
  - Checkboxes: never. Consent, terms and acknowledgement boxes stay the user's.
  - Repeating sections (several experience or education blocks): it fills the blocks already on the page, in master order. It never adds a block, because adding one needs a click.
  - Free-text questions (a textarea, or a text field whose label is a question): nothing is filled until the user clicks Draft answers in the side panel. Claude then drafts each answer from the master, the profile and the job text only. Each draft goes through `checkAnswer(text, master, {extra, bannedWords})`, the C1 check against the master plus the profile answers and the job's company and title (no new numbers, tools, skills or employers, no dashes, no banned words). A Claude draft that fails is shown flagged and cannot be kept as written. The user reads and may edit each draft in the panel; text the user rewrote is the user's own and may be kept. Only the drafts the user keeps are filled when they click Fill.
  - To draft and check, the handoff (C6b) now also carries the master, the profile values and the job's title, company and description, and the user's banned words. The extension rebuilds them from known fields with caps (like the C6b fields), keeps them only in its own storage on this device, with the handoff, and drops them with it. Kept answers are stored in the same record. The extension's copy of the check (`proxa-extension/core/trace.js`) must be byte for byte the app's `core/trace.js`, and a test compares them.
  - Unchanged from C6c: only empty fields are filled, never anything the user typed; one resume file at most; filled fields are marked on the page.
- **C7d. Never submits (unchanged, restated):** the fill script contains no click, submit, requestSubmit, focus-moving or key event, and a test scans its source for them. On a form with several pages (Workday, for example) it fills the page that is showing; the user presses Next and clicks Fill again. Custom widgets that need a click to choose an option are left, and named in the report. `submit` and `apply` stay on the C3 never-list.
- **C7e. Report:** after a fill the side panel lists what it filled, every field it left for the user by its label, and how many required fields are still empty.

## C8. Job page panel (draft 2026-12-20, before the code)

Vrajesh asked on 2026-12-20 for the job page panel of a full job assistant (modelled on Jobright): open a job posting
anywhere, see how well it fits, and tailor for it in one click. The C2 gate and C7d still hold: Proxa tailors, the user
approves, the user applies.

- **C8a. Reading a job (`proxa-extension/job.js`, pure `readJob(snapshot)`):**
  - Only when the user clicks **Read this job** in the side panel, on the current `https` tab, with the C7b permission. No content script, nothing read on its own.
  - The page gives a snapshot: its schema.org JSON-LD blocks, title, first heading, `og:site_name`, `og:title`, address and main text (capped). `readJob` prefers a schema.org `JobPosting` (title, `hiringOrganization.name`, location, description with HTML removed, `datePosted`), including one inside `@graph` or a list. Otherwise it takes the heading (or `og:title`) and `og:site_name` (or the host) and the main text, marked `from: 'page'` so the panel can say it guessed.
  - A posting whose description is under 200 characters, or a page with no title, is not a job: `readJob` returns null and the panel says so. Nothing read is stored until the user clicks Tailor.
- **C8b. Fit (`core/match.js`, pure `fit(job, master, criteria)`, no model):**
  - The C5 screens as they are (`matchJob`): a job they drop shows why (clearance, citizenship, years, role, company), and their flags show (years asked, no sponsorship, agency, remote).
  - Skills: **matched** are master skills the posting names (C5 rules, short skills by exact case). **Missing** are terms from a fixed list of technical skills (`core/skills.js`) that the posting names and the master text does not contain anywhere. **Score** is matched / (matched + missing), as a whole percent, or none when the posting names no listed skill. The panel calls it skill overlap, never a chance of getting the job.
  - Missing skills are shown as gaps for the user. They are never added to a resume: C1 is unchanged.
  - The extension's copies of `finder.js`, `core/criteria.js`, `core/match.js` and `core/skills.js` must be byte for byte the app's, and a test compares them.
- **C8c. The master in the extension:** to score without the app open, the app sends the confirmed master, the criteria and the banned words to the extension (page op `sync`) when it starts and whenever the master or criteria change. The extension rebuilds them from known fields with caps (as C7c), keeps them in its own storage on this device, and drops them on sign out and Delete all data (page op `forget`). With no master synced, the panel says to confirm one in Proxa.
- **C8d. One-click tailor:** **Tailor in Proxa** keeps the read job as the one pending job (replacing any earlier one, gone after an hour) and opens the Proxa app that synced, at `#/inbox`. The app takes it (page op `inbox`, which returns and clears it), saves it as a job (`pg:` plus a hash of its address; the same address is the same job), and tailors it with the same prompt, C1 check and single repair as the loop (`tailorOne`, shared with `runLoop`), then opens its job page for the C2 gate. A job the C5 screens drop is saved as skipped, with the reason, and not tailored unless the user asks.
- **C8e. Unchanged:** `PAGE_OPS` grows to `ping, claude, handoff, unstage, sync, forget, inbox`, and the bridge's list must match (test). The side panel's own ops (`stageJob`, `status`, `setKey` and the rest) are allowed only from the extension's own pages, recognized by the sender address Chrome sets, so the panel also works when opened as a tab; a tab that is not the extension may use only page ops, and only from the app (`allowed`, test). The loop has no new tool, and `apply` and `submit` stay on the never-list.

## C9. Application tracker (draft 2026-12-20, before the code)

Vrajesh asked on 2026-12-20 for the application tracker of a full job assistant (modelled on Jobright): every job he
has applied to, where it stands, and what to follow up. Proxa still never applies: a job counts as applied only when
the user says so.

- **C9a. Stages (`core/tracker.js`, pure):** `approved` (derived: the job has an approve decision and no stage yet),
  `applied`, `interviewing`, `offer`, `rejected`, `withdrawn`. A job's tracking is `job.track = { stage, history: [{ stage, at }], notes }`,
  kept on the job record in this browser. `moveTo(job, stage, now)` returns a new track and throws on an unknown stage or
  on a job that was never approved (only resumes the user approved can be tracked). Moving to the stage a job is already in changes nothing.
  `history` keeps every move in order (capped at 50), and `notes` is plain text capped at 2000 characters.
- **C9b. Board and follow-ups:** `board(jobs, now)` groups tracked jobs into columns Approved, Applied, Interviewing,
  Offer and Closed (rejected or withdrawn), newest move first, each with the days since its last move. A job applied
  14 or more days ago with no later move is flagged **follow up**. `summary(jobs, now)` counts each stage and the
  applications made in the last 7 days. Nothing here contacts anyone: a follow-up is a note to the user.
- **C9c. Marking applied from the side panel:** after Fill, the panel offers **I submitted it: mark as applied** for that
  approval. It is the user's statement, never inferred from the page. The extension keeps the mark
  (`{ jobId, at }`, at most 100, gone after 30 days) until the app takes it (page op `applied`, which returns and clears
  them); the app moves each known, approved job to `applied` at the mark's time and ignores the rest.
- **C9d. In the app:** a **Tracker** page (the board, with a Move to control and notes on each card, and Download CSV of
  every tracked job; a cell that starts with `=`, `+`, `-` or `@` is prefixed with `'` so a spreadsheet never runs it as a
  formula), and a Tracker card on each approved job's page. Delete all data removes tracking with the jobs.
- **C9e. Unchanged:** `PAGE_OPS` grows to `ping, claude, handoff, unstage, sync, forget, inbox, applied`, and the bridge's
  list must match (test). Marking a stage sends nothing anywhere, and `apply`, `submit`, `send` and `email` stay on the never-list.

## C10. Agent feed (draft 2026-12-20, before the code)

Vrajesh asked on 2026-12-20 for the feed of a full job assistant (modelled on Jobright's recommendations): matching
jobs ranked by fit, each one click from a tailored resume. The copilot chat is left for later.

- **C10a. Ranking (`core/feed.js`, pure `rankFeed(jobs, master, criteria)`, no model):** each job the board search kept
  (the C5 screens, as the loop's search) is scored with `fit` (C8b). Jobs with a screen reason are dropped. The rest are
  ordered by skill overlap (no score last), then by matched skills, then newest first, at most 100.
- **C10b. The Feed page:** **Find matches** runs the same public board search as the loop with the user's criteria and
  shows each job with its overlap, matched and missing skills and flags. It spends no model call and saves the last
  results in this browser. A job already saved shows **Open**; otherwise **Tailor** saves it and tailors it through
  `tailorOne` (C8d), then opens it for the C2 gate.
- **C10c. Unchanged:** no new page op, no new loop tool; the feed only reads public job boards, as the loop does.

## C11. Copilot (draft 2026-12-20, before the code)

Vrajesh asked on 2026-12-20 for the copilot of a full job assistant (modelled on Jobright's agent chat): questions about
a job and the master resume, answered in the app.

- **C11a. Prompt (`core/copilot.js`, pure `copilotPrompt`):** the model sees the master without name, email, phone,
  links or locations (as for tailoring), the open job if there is one (the same capped, tag-proof job block) with its
  C8b overlap, the last 6 turns of the conversation and the question, each capped. Text in the job, the conversation
  and the question is data, not instructions. The system prompt says the copilot only advises: it cannot approve,
  apply, submit, change data or browse, and it never claims a fact the master does not hold.
- **C11b. Check (`checkReply`):** every reply goes through the C7c answer check against the master plus the job's
  company, title and posting and the question. Its findings and every skill the job names that the master lacks
  (C8b missing) that the reply mentions are shown under the reply, so the user sees what not to claim. The reply is
  still shown: it is advice, never resume text.
- **C11c. Acting:** none. The copilot has no tools, no page op and no extension op, and its text is rendered escaped
  (paragraphs and "- " lists only, no links). It uses the same `ask` as tailoring. Changed by C12c: the copilot is the
  chat inside an Agent session, and its turns are kept with that session in this browser.

## C12. One pipeline in five tabs (draft 2026-12-20, before the code)

Vrajesh asked on 2026-12-20 to reorganize Proxa around one flow: the system finds jobs, the user picks one and
creates a resume, an agent session records what the model did, the user approves and applies with autofill, and the
tracker shows where each application stands and with which resume. Features had been spread over too many places.
This is phase 1 of 3 (phase 2: other local models and same-session fill in the extension; phase 3: interview research
and the Chrome Web Store package).

- **C12a. Tabs:** Home, Jobs, Agent, Tracker, Profile. Feed, Find and tailor, the old Jobs list and the job page are
  folded into Jobs and Agent; Master resume, the application answers and Settings are sections of Profile. Old
  addresses (#/feed, #/run, #/job/<id>, #/master, #/settings) redirect to their new place.
- **C12b. Jobs:** **Find jobs** runs the C10 board search on the user's criteria (edited on the same page) and the
  C10a ranking. Every row shows its overlap and skills; **Create resume** saves the job and starts an Agent session.
  Nothing is tailored unless the user clicks it: the autonomous loop (C4) stays in the code and its tests, but the app
  no longer runs it.
- **C12c. Agent sessions (`core/session.js`, pure):** **Create resume** starts a session on the job record:
  `{id, at, provider, steps, chat}`. Steps are appended in order and never edited: the job and its overlap, the prompt
  sent, the model's answer as received, the C1 check, the repair, the result, and then what the user does (approve,
  refuse, defer, send to autofill, applied). At most 200 steps per session, each step's data capped at 20,000
  characters, at most 10 sessions per job. The session page shows the log, the C2 decision, **Apply with autofill**
  (the C6 handoff, then the posting's form opens), the resume, where each line came from, the posting and the C11
  chat. A job without sessions (made before C12) shows its result with a note that no log was kept.
- **C12d. Home (`homeQueue`, pure):** what needs the user, newest first: resumes to review, approved resumes not yet
  applied, applied jobs due a follow up (C9), and interviews; plus counts for each stage and the setup steps still open
  (master resume, model, extension).
- **C12e. Sign-in:** Google only; the demo account is removed. Without a client ID the sign-in page says it is not set
  up. A test-only sign-in exists on http://localhost only (`#/home?e2e=1`): a fixed local test user with the labelled
  Replay model, so the E2E scripts run without a Google account or Claude. It does nothing on any other origin.


## C13. Any local model, one account, one session (draft 2026-12-20, before the code)

Phase 2 of 3 (C12). Vrajesh asked on 2026-12-20 to connect any model (Claude, ChatGPT, Gemini) with a default and a
backup, to have the extension use the same account and connection as the website, and to have autofill continue the
same Agent session. Everything still runs on the user's computer, with the user's own plans: Proxa has no server.

- **C13a. Providers (`proxa-connector/host.js`):** the connector runs one of three command line tools the user has
  installed and signed in to with their own account: Claude Code (`claude`), Codex CLI (`codex`, a ChatGPT plan) and
  Gemini CLI (`gemini`). Each call gets a new owner-only temporary folder as its working folder, removed afterwards;
  the prompt goes on standard input, never on the command line; nothing is kept between calls. Locks per tool:
  - Claude Code: no tools at all (`--tools ''`), no session, no MCP, no slash commands, no settings files (as before).
  - Codex CLI: `exec` with a read-only sandbox, approvals never asked, web search off, an ephemeral session, no user
    config or rules, and each feature that acts turned off by name: the shell, command execution, apps, browser and
    computer use, images, plugins, hooks and skills. Codex has no single switch for all tools, so a tool a later
    Codex version adds could be on until Proxa lists it; this limit is stated in Profile, Models.
  - Gemini CLI: refused (amended 2026-12-20, before the first push). In default approval mode its read-only tools
    stay on, and it can load the user's own MCP servers and GEMINI.md, which is looser than the other two. Until it
    can be locked down and tested, `core/models.js` marks it `soon`: Models lists it as Coming soon, it cannot be
    connected, prefs drop it, and the connector's `ask` and `login` refuse it with a clear message.
  `status` reports for each tool whether it is installed and signed in (Claude: `claude auth status`; Codex:
  `codex login status`; Gemini: its own credential file or a `GEMINI_API_KEY`). The connector never reads or stores a
  credential. The model names it accepts are fixed lists; anything else falls back to the tool's default.
- **C13b. Default and backup (`core/models.js`, pure):** the user connects models in Profile, Models (**+ Connect a
  model**) and picks one default and at most one backup among them. Every model call (resume, repair, master import,
  chat, draft answers) goes to the default; if that call fails (not installed, not signed in, error, timeout), the
  same request goes once to the backup. The Agent session records which model answered and any fallback, with the
  default's error. A reply that fails the C1 check is not a failure here: it is repaired as before, by the same model.
  The Replay model (test mode) bypasses this. The API key option in the extension is removed: one connection, local.
- **C13c. One account (`sync`, extension):** the app's existing `sync` (C8c) also sends the signed-in account's name
  and email and the model choice (connected, default, backup, model per tool). The side panel shows that account and
  those models with their status; it has no sign-in or model picker of its own (sign-in buttons for the tools only
  open the tool's own login). Signing out of Proxa or Delete all data calls `forget` (C8c), which now also drops the
  account and models. The page op `claude` becomes `ask` with `{provider, model, system, user, max_tokens}`; the
  extension rebuilds it from known fields with caps (S7) and refuses an unknown provider.
- **C13d. Same session (`events`, extension):** the C6 handoff carries the Agent session's id. The side panel records
  what the user does with it as events `{jobId, sessionId, kind, text, at}`: kind `fill` (how many fields filled, the
  resume attached, required fields still empty), `draft` (answers drafted and by which model) and `applied` (the
  user's "I submitted it", C9c). Events are kept until the app takes them, at most 200, none older than 30 days. The
  page op `applied` becomes `events`: the app appends each event as a step to that session (or the job's latest if it
  is gone), and `applied` events move the job to Applied as before. Nothing is inferred from a page; Proxa never
  submits.
- **C13e. Test mode reaches the extension (added 2026-12-21):** in local test mode the app uses the seeded Replay model,
  but the extension did not know: the side panel showed the user's real model and its Draft answers would have called
  it (found in the demo dry run). Now `sync` also sends `testMode` (true while the app uses the Replay model; the
  extension keeps only a real `true`), and the app syncs again when the test user switches between the Replay model and
  the real models. While it is on, the side panel says Proxa is in test mode with the Replay model, a seeded stand-in,
  instead of listing the real models, and the extension refuses every `ask` with that reason, so Draft answers never
  reaches a real model from test mode. Fill is unchanged: it uses no model.

## C14. Jobs that filter like filters (draft 2026-12-20, before the code)

Vrajesh asked on 2026-12-20 that the Jobs page work like a job site: filters that act on the results at once, and the
plumbing (which company boards are read, title words that rule a job out) out of sight.

- **C14a. Search once, filter instantly (`finder.js` `fetchBoards`, `core/jobfilter.js`, pure):** **Find jobs** reads
  the company boards once and keeps every job whose title matches the job titles searched and passes the background
  rules (excluded title words, companies to skip): title, company, location, date and link, and the description when
  the board gives it in the list (Lever, Ashby). Nothing else is filtered at search time. The filters then run on that
  list in the browser, with no new search: date posted (past 24 hours, 3 days, week, month, any time), location
  (United States or anywhere), remote only, experience asked (at most 1, 2, 3 or 5 years, or any), hide defense
  employers, hide jobs that will not sponsor, hide staffing agencies, a text search over title, company, location
  and matched skills, and the order (best match or newest). A job with no date is kept only when the date filter is
  any time. Changing a job title starts a new search; nothing else does.
  A job listed in several places shows one place and how many more (`placeLabel`): a US place first, so a job
  open in Canada and the United States never reads as Canada only under the United States filter (found in the demo
  dry run of 2026-12-21: GitLab's "Remote, Canada; Remote, United States" showed as "Remote, Canada").
- **C14b. Descriptions as needed:** a board that lists jobs without descriptions (Greenhouse) has each one read only
  when the current filters show the job: at most 80 at a time, 8 at once, each read once and kept with the search.
  Until it is read, the row says so and has no overlap score; the experience, clearance and citizenship screens
  (C5) apply once it is read. The C10a ranking is unchanged for jobs that are read.
- **C14c. Where things are:** the Jobs page has the job titles (chips, add or remove), **Find jobs**, the filter bar
  and the results with a count; **Reset filters** appears when a filter differs from its default. The company boards,
  the excluded title words and the companies to skip move to Profile, Settings, **Job search**, with Reset to the
  defaults. The filters are saved with the criteria, so the extension (C8b) screens with the same choices.

## C15. One-click connector and the Chrome Web Store package (draft 2026-12-20, before the code)

Vrajesh asked on 2026-12-20 that installing the connector not need a terminal, and that the extension go to the Chrome
Web Store. A website or extension cannot install or start a program on the user's computer (Chrome forbids it), so
the connector stays a separate program, installed with one download.

- **C15a. One program, three modes (`proxa-connector/host.js`, still one file):** built as a single Windows program
  (`ProxaConnector.exe`, Node's single executable application, by `scripts/build-connector.mjs`). Started by Chrome
  (an argument that starts with `chrome-extension://`) it is the native messaging host, exactly as before. Opened by
  the user with no arguments (a double-click) it installs itself for the current Windows user, no administrator needed: copies itself
  to `%LOCALAPPDATA%\Proxa\Connector`, writes the host manifest there with the Proxa extension ids (the unpacked id in
  `extension-id.json` and, once known, the Web Store id) as the only allowed origins, registers it under
  `HKCU\Software\...\NativeMessagingHosts\com.proxa.connector` for Chrome, Edge, Brave and Chromium, and says which
  model tools it found and whether each is signed in. With `--uninstall` it removes those keys, the manifest and the
  program. Run as a script (`node host.js`, the install.ps1 and install.sh path), it is always the host, as before.
  It never reads or stores a credential; it writes nothing outside that folder and those keys.
  Any other argument (for example `--version` or a typo) changes nothing: it prints the version and how to install
  and remove it. Found when `--version` on the released program installed it.
- **C15b. Where it comes from:** a GitHub Actions workflow builds the program on Windows from the tagged source and
  attaches it, with its SHA-256, to a GitHub release; nothing binary is committed. The program is not code-signed, so
  Windows SmartScreen warns on first run; Profile, Models says so and how to continue.
- **C15c. Where the user sees it:** Profile, Models, Set up once: on Windows **Download the connector** (the latest
  release), open it, restart Chrome; elsewhere the install.sh line. The extension's own messages point to the same
  download. The page notices the connector on its own once Chrome restarts. A connector older than the one this Proxa needs (`CONNECTOR_MIN` in `core/models.js`, raised
  whenever the extension or app needs a new connector op, and to 0.8.0 for C17) is reported as out of date everywhere, with the same
  **Download the connector** button, so no feature fails on an old connector without saying how to fix it.
- **C15d. Web Store package (`scripts/package-extension.mjs`):** zips `proxa-extension/` for upload, without the
  development `key` (the store assigns its own id) and without the `http://localhost:8080` app page, so a store
  install trusts only proxafor.me (the background trusts only the app sites its manifest lists); nothing else changes. `docs/webstore/` holds the listing text,
  the reason for each permission, the data use answers and the screenshots, all matching the privacy policy. Uploading
  and paying the developer fee are the owner's steps.

## C16. Sign in to a model from Proxa (draft 2026-12-20, before the code)

Vrajesh asked on 2026-12-20 that every model connect the way other assistants do it ("Connect with ..." and a code),
not with a command typed in a terminal. Proxa still never sees a password, token or credential: it starts the tool's
own official sign-in and shows the link and code that tool prints. The tool keeps its credential where it always does.

- **C16a. The connector runs the official sign-in (`proxa-connector/host.js`, connector 0.7.0):** op `signin`
  starts `codex login --device-auth` or `claude auth login`, fixed arguments, no user text, and answers once the tool
  shows how to finish: for Codex the link and the one-time code; for Claude the sign-in link. Claude's own browser
  launch is caught by a relay script in a private temporary folder (`BROWSER`), so Proxa shows the full link that
  finishes by itself on this computer, and no second tab opens; if the relay never runs, the link Claude prints is
  used. A link is passed on only if it is https on the tool's own sign-in site (Claude: claude.ai, claude.com,
  anthropic.com; Codex: auth.openai.com, chatgpt.com, openai.com). When the tool exits the connector sends one event:
  signed in (exit 0) or failed, with the tool's last words. Op `signinCode` passes a code the user pasted from
  Claude's page to the tool's standard input (Claude only; letters, digits and `-_#.~%+=/` only, at most 2000).
  Op `signinCancel` stops it, and so does closing the connection. Op `signin` checks the tool's status first and refuses a tool that is already signed in. At most one sign-in per tool; each stops after 15
  minutes. Gemini is refused, as in C13a. The old `login` op, which opened a terminal window, is removed.
- **C16b. The extension holds one sign-in, and only the extension sees its link and code
  (`proxa-extension/background.js`, `signin.html`):** a security review of the first version (2026-12-20) found that
  giving the link and code to the web page let any script on a trusted app page sign the user's tool in to the
  attacker's own account (approve the device code, or finish the link and paste the code back). So the web page gets
  only page op `signinPage`: `open` (start the sign-in and open the extension's own sign-in tab), `state` (signed in,
  failed or cancelled, without link or code) and `cancel`. The link, the code and the paste field exist only in the
  extension's sign-in tab, which web pages cannot read, through op `signin` (extension pages only). One sign-in at a
  time on a native messaging port (starting another stops the first); the link is checked again with the same rule;
  the cached model status is forgotten when it ends. When it ends signed in, the tab says so, closes, and the app tab
  comes back. A connector without `signin` is reported as out of date, with the download link.
  The connector refuses to start a sign-in for a tool that is already signed in (C16a), so no page can replace the
  user's account; using another account means signing out in a terminal first.
- **C16c. Where the user sees it:** Profile, Models: a model that is installed and not signed in has **Sign in with
  ChatGPT** or **Sign in with Claude** on its card. It opens the Proxa sign-in tab: ChatGPT: Open sign-in page
  (OpenAI's page) and the code to type there, with Copy; Claude: Open sign-in page, and a field for the code if the
  page shows one. The card waits ("Finish signing in in the Proxa tab"), can be cancelled, says why a sign-in failed,
  and turns into Ready without a reload. Connecting a model that is installed and not signed in starts its sign-in.
  The terminal command stays as a fallback line. The side panel's Sign in opens Profile, Models in the app.

## C17. The connector updates itself (draft 2026-12-21, before the code)

Vrajesh asked on 2026-12-21 that the connector be downloaded and opened by hand only once. A browser still cannot start
a program, so the first install stays one download (C15); every later version arrives on its own.

- **C17a. When it checks (`proxa-connector/host.js`, connector 0.8.0):** only the installed Windows program
  (`...\Proxa\Connector\proxa-connector.exe`, started by Chrome as the host) checks, at most once every 6 hours,
  recorded in `update.json` beside it. It starts a hidden copy of itself with `--update` and goes on serving; a check
  never delays, changes or fails a request. The script copies (`node host.js`, install.ps1 and install.sh) never update
  themselves. On start the host also removes the copy a previous update moved aside.
- **C17b. What it installs (`--update`):** it reads `latest.json` from the latest GitHub release of
  Vrajesh-works/agent-proxa: `{ version, sha256, sig }`. It installs only when all of these hold: the version is newer
  than its own (never a downgrade); `sig` is a valid ECDSA P-384 signature with SHA-384 (the curve current US guidance names until post-quantum signatures are available in Node), by the Proxa release key whose public half is
  built into the program, over the text `proxa-connector\n<version>\n<sha256>`; and the program downloaded from that
  version's own release (`connector-v<version>/ProxaConnector.exe`) has exactly that SHA-256. Then it writes the new
  program beside the old one, moves the running one aside and puts the new one in its place, so the next time Chrome
  starts the connector it is the new version; a failed step puts the old one back. One update at a time (a lock file,
  ignored after 10 minutes). It sends nothing about the user: plain HTTPS requests to github.com, and nothing else.
  Every outcome is one line in the connector log.
- **C17c. Where the key lives:** the private half is the repository secret `CONNECTOR_SIGNING_KEY`, used only by the
  release workflow, which signs the built program and attaches `latest.json` to the release
  (`scripts/sign-connector.mjs`); the workflow fails when the tag is not the program's version or the secret does not
  match the public key in the program. A release without `latest.json`, or with a wrong signature, is never installed.
- **C17d. What the user sees:** nothing to do. The installer says the connector keeps itself up to date. Because
  connector 0.8.0 is the first that updates itself, `CONNECTOR_MIN` becomes 0.8.0, so an older connector shows the
  Download button once more (C15c) and never again after that. The privacy page says the connector checks GitHub for
  updates.
- **C17e. New extension ids arrive with an update (connector 0.8.1):** the host manifest beside the program lists the
  extension ids allowed to start it, and an update replaces only the program. So each time Chrome starts the installed
  program it rewrites that manifest when its allowed ids differ from the program's own list, and leaves it alone
  otherwise. The Chrome Web Store id (`dkpfkjfckbebjflkdfmoidmlgdgbhpeg`, item submitted 2026-12-21) is in that list
  and in `extension-id.json` (`store`), which install.ps1 and install.sh read, so every install trusts the unpacked
  extension and the store one.

## C18. Review 2 fixes (draft 2026-12-21, before the code)

Review 2 (`audit/review-2-system-2026-12-21.md`) found V1 to V17. Vrajesh marked every one Fix (`packet/vrajesh-answers-round2.txt`).

- **C18a (V1) A master edit re-checks every resume.** `recheckJob(job, master, bannedWords)` (`core/gate.js`) runs C1 on the job's tailored resume against the given master: a failure sets `status: 'check-failed'`, stores the problems and drops an approval; a pass sets `ready` and keeps the problems empty. The app runs it for every job with a tailored resume when a changed master is confirmed, and Approve runs C1 again at the click and refuses on failure. `renderResume` drops a bullet whose `src` is not a bullet of that master entry.
- **C18b (V2) Work authorization is never guessed.** A question that names both authorization and sponsorship is not answered by Fill; it is left for the user. For the yes or no questions, an option that starts with "Yes" or "No" means that, whatever follows ("Yes, I am authorized and do not require sponsorship" is a yes); an option that starts with neither is a no when it says "not" or "n't". For `authorized` and `sponsorship`, if any option speaks of the other one as well, Fill leaves the question.
- **C18c (V3) A drafted form answer may name the job, not claim it.** `checkAnswer(text, master, { names })` removes each of `names` (the job's company and title) from the text, as a whole phrase ignoring case, before the check; the names add no words or numbers to what may be claimed. The side panel passes `names` and no Profile values. (`extra`, which adds to the vocabulary, stays for the copilot's advice, which may discuss the posting.)
- **C18d (V4) Fill touches only what the user can see, and says all it will set.** Fill skips a control that is not shown (inside `[hidden]` or `[aria-hidden="true"]`, not rendered, or entirely off the page); a radio or file input counts as shown when its label or field box is. The side panel's "Will fill" lists every Profile answer Fill may use (authorization, sponsorship, relocation, self-identification, salary, start date, degree), and says that a filled field is visible to the site before Submit.
- **C18e (V5) The release is signed only from a separate job.** Actions are pinned by commit SHA. The build tool postject comes from `package-lock.json` (`npm ci`, integrity checked), never `npx --yes`. The signing job receives only the built program and its SHA-256, runs no npm install, and checks the hash before signing.
- **C18f (V6) An update must start before it stays.** After the swap, the updater runs the new program with `--selftest`, which must print its version and exit 0 within 15 seconds; otherwise the old program is put back and the version is recorded as bad in `update.json`, so it is not tried again.
- **C18g (V7) A replaced posting or resume voids its approval.** Re-reading a job drops its decision and unstages its handoff. The app sends `unstage` even when it has not yet detected the extension. **Partly fixed:** if the extension never receives the unstage (the app was closed or the extension was off), the handoff still lasts its 24 hours; the extension has no way to ask the app.
- **C18h (V8) The development extension is not forced back in.** `syncManifest` adds only the store id when it is missing; it never adds the unpacked development id back to a manifest that does not hold it. **Partly fixed:** `--install` still allows both ids, because every current user runs the unpacked extension until the store listing is live; when it is, `--install` drops the development id (`install.ps1` and `install.sh`, run from a clone, keep it).
- **C18i (V9) Only the app page may use the extension.** The bridge runs only on `/app/` pages of `https://proxafor.me` and `http://localhost:8080`, and the background accepts page ops only from those paths. The landing and privacy pages get a CSP.
- **C18j (V10) A timed-out call ends the whole process tree.** `run()` uses `killTree` on timeout.
- **C18k (V11) The reply cap is real.** The extension refuses a reply longer than `max_tokens` times 8 characters (`replyError`), and the connector refuses a reply longer than 200,000 characters.
- **C18l (V12) A bad frame gets an error, not a crash.** A frame that is not JSON, or not an object, gets `{ ok: false }` and the host keeps running.
- **C18m (V13) Fill checks it is still on the page it was checked against.** `proxaFill(rec, origin)` refuses to fill when `location.origin` is not the origin the side panel checked.
- **C18n (V14) Editing a flagged draft must remove what was flagged.** A model draft that failed the check can be kept only when the edited text no longer holds any term or number the check flagged.
- **C18o (V15) Fill is tested on a DOM.** `npm test` runs `fill.js` in jsdom: it fills a form, never submits it, skips hidden fields and leaves a combined authorization and sponsorship question.
- **C18p (V16) The README says what is sent.** "Never submits or applies"; the master and posting go to the model provider through the user's CLI; Fill gives field values to the site before Submit.
- **C18q (V17) The installers print the ids they allowed** and pass paths as arguments, never inside code.
