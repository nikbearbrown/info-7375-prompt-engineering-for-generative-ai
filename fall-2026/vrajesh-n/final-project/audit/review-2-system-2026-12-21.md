# Review 2: independent system review (2026-12-21)

- **Reviewer:** a fresh Claude subagent. It did not build Proxa and did not rely on the project's own docs; every finding was checked against the code.
- **Reviewed at commit:** `a867b69` (working tree, `controlled-failure/runs/` untracked).
- **Scope:** what review 1 (`audit/review-1-core-2026-12-20.md`) did not cover: the extension (message passing, origins, autofill, injected scripts), the connector (native messaging, self-update, manifest rewriting, spawning CLIs), the web app (XSS, local data, Google sign-in), and whether the tests test what they claim. Review 1 findings (R0 to R41) are not repeated.
- **What was run:** `npm test` (193 of 193 pass), `node scripts/eval.js --mode fixture`, and small node scripts outside the repo that import the real modules (`core/master.js`, `core/trace.js`, `core/render.js`, `proxa-extension/fill.js` in a `vm` context). The connector exe was not run and no registry key was touched.
- **Label:** this is model output. "Verified" means the behaviour was observed by running the real code or read directly in it; anything else is marked "unverified".

## Summary

| id | severity | where | one line |
|---|---|---|---|
| V1 | high | `proxa-web/js/app.js:422`, `:694-703`; `core/master.js:7`; `core/render.js:8-11` | After a master edit, an old "ready" resume stays approvable, shows "Passed", and renders bullets under the wrong employer |
| V2 | high | `proxa-extension/fill.js:13-15`, `:74`, `:90-95` | Autofill answers "authorized without sponsorship" questions with the opposite of the user's answer, and picks "will require sponsorship" for an authorized user |
| V3 | medium | `proxa-web/js/core/trace.js:108-114`; `proxa-extension/sidepanel.js:178` | Draft answers may claim any tool named in the job title (or any number in the profile) and still "pass the truthfulness check" |
| V4 | medium | `proxa-extension/fill.js:233`; `proxa-extension/sidepanel.js:60-63` | Fill writes into invisible fields and dispatches change events; the "Will fill" preview omits sponsorship, salary and self-identification values |
| V5 | medium | `.github/workflows/connector.yml`; `scripts/build-connector.mjs:29` | The release signing key is used in the same CI job that just ran an unpinned npm tool and unpinned actions; the signature proves "CI built it", not "the owner approved it" |
| V6 | medium | `proxa-connector/host.js:437-438`, `:486-491` | No health check or rollback after a self-update: one signed but broken release bricks every install, with no way to self-update out of it |
| V7 | low | `proxa-extension/background.js:265-280`; `proxa-web/js/app.js:60`, `:605` | The extension holds its own copy of an approval for up to 24 hours and never re-checks it; some paths that void the approval never tell it |
| V8 | low | `proxa-extension/manifest.json:49`; `proxa-connector/host.js:273`, `:289` | The unpacked extension's key is public, so any unpacked extension built with it gets an id the connector trusts, on every install |
| V9 | low | `proxa-extension/manifest.json:39-41`; `background.js:61-70` | The unpacked build gives page ops (model calls, handoffs, master sync) to anything served on http://localhost:8080, and both builds to every page on proxafor.me, including the landing page with no CSP |
| V10 | low | `proxa-connector/host.js:57-62` | A timed-out Codex call kills only cmd.exe; Codex keeps running on the user's plan while its working folder is deleted |
| V11 | low | `proxa-extension/background.js:199-200`, `:208-209` | The `max_tokens` cap is computed and then dropped; nothing bounds the length of a model reply |
| V12 | low | `proxa-connector/host.js:471-475` | A malformed or `null` native message crashes the host (uncaught `JSON.parse` / `msg.id` on null) |
| V13 | low | `proxa-extension/sidepanel.js:84-93`, `:119`; `fill.js:284` | The form check uses a tab URL read before several awaits; the fill runs on whatever document is there then, and the URL fill.js returns is never checked |
| V14 | low | `proxa-extension/sidepanel.js:188-197` | A flagged model draft becomes keepable after any one-character edit |
| V15 | low | `tests/autofill-everywhere.test.js:266`, `tests/autofill.test.js:168`, `eval/failures/cases.json` (F23) | "Never submits" is a regex over source text; `fill()` never runs against a DOM in `npm test`; nothing tests V1 or V2 |
| V16 | low | `README.md:167-206` | README status: the fixture eval numbers are wrong, the held-out live eval is listed as not run though its evidence is committed, and "never sends" is broader than the code |
| V17 | low | `proxa-connector/install.sh:7`, `:27`; `install.ps1` last lines | Installers print an undefined variable; `install.sh` breaks on a path containing `'` |

---

## 1. A malicious posting, page or model reply making Proxa act without approval

### V4 (medium) Fill writes into invisible fields, and the preview omits sensitive values

- **Where:** `proxa-extension/fill.js:233` (`controls()` keeps every input that is not `type=hidden`, disabled or read-only; no visibility check). `fill.js:236-249` dispatches `input` and `change` on every field it sets. `proxa-extension/sidepanel.js:60-63`: "Will fill" lists contact values and counts of roles, schools and kept answers only.
- **What goes wrong:** a page the user confirmed (or any Greenhouse, Lever or Ashby form whose URL matches) can hold `<select name="race">`, `<select name="disability">`, `<input name="salary">` or a sponsorship radio group styled `display:none`. Fill sets them from the Profile answers (`plan()` in `fill.js:126-160`), and the page's own script can read them at once on the `change` event, before any Submit. The user saw neither the field nor the value: the preview never shows self-identification, salary or sponsorship answers, and the report lists them only by label inside a collapsed `<details>`. Separately (unverified, it depends on each site): ATS file inputs that upload and parse a resume on `change` receive the PDF before the user presses Submit.
- **Fix:** skip controls that are not rendered (`!el.checkVisibility?.()` or zero client rects, `aria-hidden`, off-screen); list every value Fill will set, including Profile answers, before the click; say in the UI that filling a field hands it to the site.

### V9 (low) Who may call the page ops

- **Where:** `proxa-extension/manifest.json:39-41` (bridge on `http://localhost:8080/*` and `https://proxafor.me/*`); `background.js:61-70` (`fromApp` accepts path `/`, so every page of either origin).
- **What goes wrong:** for the unpacked build (the README's local run), anything served on localhost:8080 is "the Proxa app". Port 8080 is the default for Tomcat, Jenkins and many dev servers. A page there can call `ask` (arbitrary prompts on the user's Claude or Codex plan), `handoff` (stage any PDF and any field values under any jobId: `handoffError` and `pdfIntact` only check that the PDF is a PDF that matches its own hash, not that it was approved), `sync` (replace the master the side panel scores and checks drafts against) and `events` (read and delete the side panel's events). On proxafor.me the same is true of the landing page and `privacy.html`, which have no CSP (only `app/index.html:8` has one). The model has no tools (`host.js:81-87`), so this cannot run commands, but it can stage a fabricated resume for Fill.
- **Fix:** run the bridge only on `/app/*`; in the unpacked build require an explicit opt-in for localhost; have the extension accept a handoff only with proof from the gate (at minimum, recompute nothing from the page but show the staged PDF's text before the first Fill).

### V13 (low) Time-of-check to time-of-use in the side panel

- **Where:** `sidepanel.js:84` reads `tab.url`, then awaits storage, `executeScript(files)`, and (no form URL) a page read and an origin confirmation; `fillTab` then runs `proxaFill` on `tab.id` (`:119`). `fill.js:284` returns `url: location.href`, which `fillTab` never compares.
- **What goes wrong:** if the tab navigates between the check and the fill (a redirect, the user clicking, a page script), the contact details, Profile answers and PDF are written into the new document, whatever its origin.
- **Fix:** pass `documentIds` from the check to every later `executeScript`, or check `location.origin` inside `proxaFill` against the confirmed origin and abort on mismatch.

### Looked at and found sound

- Web app rendering: every interpolated value in `app.js` goes through `esc()`; links through `safeUrl()`; the chat's `richText` escapes before adding tags; the resume preview iframe has no `allow-scripts`; `app/index.html` has a strict CSP (`script-src 'self'` plus GSI, `object-src 'none'`, `form-action 'none'`). No XSS was found from postings, page reads or model replies.
- The sign-in link and code never reach a page (`signinPageOp` returns `pageView` only), links are host-allowlisted on both sides, and a signed-in tool is refused.
- Model calls run with tools off (Claude `--tools ''`, no setting sources, strict MCP; Codex read-only sandbox with acting features disabled). The prompt goes on standard input, never the command line. Model names are allowlisted.
- `fill.js` contains no click, submit, focus or key event.

## 2. Self-update: unsigned installs and bricking

The signature check itself is correct: ECDSA P-384 over `proxa-connector\n<version>\n<sha256>`, the curve is checked, the downloaded bytes are hashed and compared, only a newer version counts, sizes are capped, and a failed second rename restores the old program (`host.js:357-367`, `:426-439`).

### V5 (medium) What the signature actually attests

- **Where:** `.github/workflows/connector.yml`: `actions/checkout@v7` and `actions/setup-node@v7` by mutable tag; the build step runs `npx --yes postject@1.0.0-alpha.6` (`scripts/build-connector.mjs:29`, `shell: true`); the Sign step then gets `CONNECTOR_SIGNING_KEY` on the same runner.
- **What goes wrong:** a compromised postject (or a moved action tag) runs before signing on the same machine. It can change the built exe, which the next step signs as genuine, or change `scripts/sign-connector.mjs` / `node.exe` on disk so the Sign step leaks the private key. Anyone who can push a `connector-v*` tag also gets a signature with no further approval. The signature proves "this workflow produced it", not "the owner approved it".
- **Fix:** pin actions by commit SHA; vendor postject or check its integrity; build and sign in separate jobs, the signing job taking only the artifact and its hash; protect `connector-v*` tags and put the Sign step behind a GitHub environment with required reviewers, or sign offline.

### V6 (medium) A signed broken release bricks every install

- **Where:** `host.js:437-438` swaps the program with no trial run; updates start only from a running host (`:486-491`, `maybeStartUpdate`).
- **What goes wrong:** if a signed release crashes at start (a bad build, a Node SEA regression, AV quarantine of the new file), every installed connector switches to it within 6 hours. From then on Chrome starts a program that never reaches `maybeStartUpdate`, so the fixed next release is never fetched. Every user must find and run the download by hand. A rarer case: if `rename(fresh, exe)` fails and the restoring `rename(aside, exe)` also fails (`:438`), no `proxa-connector.exe` remains and the manifest points at nothing.
- **Fix:** after the swap, run the new program with a `--selftest` that must exit 0 within a few seconds before deleting `.old`; otherwise rename back. At host start, if the previous run recorded "updated" and the new program has not yet confirmed a good start, keep `.old` and fall back to it.

### V8 (low) The connector trusts a public extension id on every install

- **Where:** `proxa-extension/manifest.json:49` and `proxa-connector/extension-id.json` publish the unpacked build's `key`; `host.js:273` and `:289` put its id `hnlbigccpgofefkmdloohacoeoadjnck` in `allowed_origins` for every install, store users included. `syncManifest` (`:388-401`) adds it back if a user removes it.
- **What goes wrong:** any unpacked extension whose manifest carries that key gets the same id and can use the connector: free model calls on the user's plan, and `signin` while the tool is signed out, which returns the sign-in link to that extension (it could finish the sign-in on its own account, the case `startSignin` was hardened against for web pages). It needs the user to load an unpacked extension in developer mode, hence low.
- **Fix:** ship store installs with only the store id; allow the development id only from the dev install scripts.

### V10 (low) A timed-out call leaves Codex running

- **Where:** `host.js:57-62`: a `.cmd` (npm's Codex) is started through `cmd.exe` (`shell: true`), and the timeout calls `p.kill()`, which ends only `cmd.exe`. `killTree` exists (`:164-168`) but `run()` does not use it.
- **What goes wrong:** after 300 s the call is reported as failed, `finally` deletes the working folder, and Codex keeps running and spending the user's plan.
- **Fix:** use `killTree(p)` in `run()`'s timeout.

### V12 (low) Host crash on a malformed frame

- **Where:** `host.js:471` (`JSON.parse` with no try) and `:475-477` (`msg.payload` and `msg.id` on a `null` message).
- **What goes wrong:** a frame that is not JSON, or the JSON `null`, throws inside the `data` handler and the host exits, dropping every pending call and any running sign-in.
- **Fix:** wrap the parse; reply `{ok:false}` for anything that is not an object.

## 3. Where the honesty claims fail in code

### V1 (high) A master edit leaves an old resume "ready", "Passed" and approvable, under the wrong employer

- **Where:** `core/master.js:7`: ids are positional and reassigned on every save. `app.js:694-703`: confirming a changed master only calls `unstage({all:true})`; no job's `status` or `problems` is touched. `app.js:422`: `canApprove = job.status === 'ready'`. `app.js:439`: with `problems` empty the card says "Every line traces to a line of your master resume". `core/render.js:8-11` renders the stored tailored bullets under whatever master entry now has that id, and never checks that `b.src` still exists.
- **Reproduced (real modules):** master v1 = [Acme intern: "Built a React dashboard for 40 users"], [Globex engineer: "Wrote Python scripts"]; a tailored resume passes `checkTailored` (ok:true). The user deletes the Acme role (for example because it was wrong) and confirms. Against v2, `checkTailored` returns ok:false (`new-number 40`, `new-term React`, `unknown-entry e2`), but nothing runs it. `renderResume(v2, t)` gives `<h3>Engineer, Globex ...</h3><ul><li>Built a React dashboard for 40 users</li></ul>`: an Acme bullet now claimed at Globex. The job still says "To review" and "Passed", Approve is enabled, and `makeProposal` hashes the new master, so the approval is valid and Download and Autofill work.
- **Fix:** on master change, mark every job with a tailored resume as `stale` (or re-run `checkTailored` against the new master and store the result), and make Approve require a fresh check at click time (`decideAs` should call `checkTailored(fresh.tailored, m)` and refuse on failure). Make `renderResume` drop bullets whose `src` is not in the entry. Better still, give master ids that survive edits.

### V2 (high) Autofill can state the opposite of the user's work authorization

- **Where:** `fill.js:13-15` (`QUESTIONS` tries `sponsorship` before `authorized`), `:74` (`polarity` reads any "not" or "n't" as "no"), `:90-95` (`choose`).
- **Reproduced (real `fill.js` in a vm):**
  - The label "Are you legally authorized to work in the US without visa sponsorship?" is classified `sponsorship`. A user with `authorized: yes, sponsorship: no` gets `plan()` = `[{key:'sponsorship', option:2}]`, which selects **No**. The form now says the user is not authorized without sponsorship, the reverse of the truth, on a common knock-out question.
  - `authorized = yes` with options ["Yes, I am authorized to work in the US and do not require sponsorship", "Yes, I am authorized but will require sponsorship", "No, I am not authorized..."] selects **"Yes, I am authorized but will require sponsorship"**, because the first option contains "not" and is read as a "no".
- **Why it matters:** the product says Fill "picks the matching option in questions it recognizes" (`sidepanel.js:66`); the user is told to check, but a wrong pre-selected answer that looks plausible is easy to miss, and it ends the application.
- **Fix:** do not auto-answer a question that mentions both authorization and sponsorship, or options that carry both meanings; leave them for the user and list them under "Left for you". Judge polarity from the option's leading yes/no only, not from any "not" inside it. Add tests with these real wordings.

### V3 (medium) Draft answers may claim what the job title names

- **Where:** `core/trace.js:108-114` (`checkAnswer` adds `extra` to the allowed source and vocabulary); `sidepanel.js:178` puts the job's company and **title** and the Profile answers in `extra`.
- **Reproduced:** with a master holding only Python, `checkAnswer('I have run Kubernetes clusters in production with Go and Terraform at Globex since 2027.', master, { extra: 'Acme\nSenior Kubernetes Platform Engineer, Go and Terraform\nyes\nno\n2027' })` returns `{ok:true}`. Without the title in `extra` the same claim fails with `new-term Kubernetes`. The side panel then shows "Passes the truthfulness check". This is the exact fabrication the system prompt forbids ("never claim a tool or skill that appears only in the job description"). The availability date and salary also make their numbers "allowed".
- **Fix:** allow the company and title as whole phrases only (for example strip them from the text before checking), not as vocabulary; keep the profile values out of the number and term sources.

### V14 (low) A flagged draft is keepable after a one-character edit

- **Where:** `sidepanel.js:188-197`: `edited = v !== original.trim()`; once edited, a failing draft gets a warning and `keep` is enabled.
- **What goes wrong:** adding one character to a draft the check flagged ("a number not in your master") makes it "your own", and it is filled on the next Fill. The guard against keeping model fabrications is one keystroke deep.
- **Fix:** compare the remaining problems, not the text: keep the block while the edited text still contains any of the originally flagged terms or numbers.

### V7 (low) The extension's copy of an approval outlives the app's

- **Where:** `background.js:265-280` stores the handoff with `validUntil` and never re-checks it against the gate; voiding depends on the app calling `unstage`. `app.js:60`: `unstage` does nothing when the extension was not detected at that moment. `app.js:605`: re-reading the same posting from the side panel keeps `...old` (including `decision`), sets `tailored: null` and does not unstage; if the following `createResume` fails, nothing unstages.
- **What goes wrong:** the app shows "Approval no longer valid" or no resume at all, while the side panel still offers Fill with the old PDF for up to 24 hours. The job also keeps an "Approved" chip with no resume (`statusOf` reads `decision` first).
- **Fix:** drop `decision` when a job's description or tailored resume is replaced; unstage on every such write; have the side panel ask the app (or check a hash the app keeps in sync) before each Fill.

### Never submits

Verified in the code: nothing in `fill.js` clicks, submits, focuses or sends keys, and the extension has no path that submits. The gap is the one in V4: filling dispatches `input` and `change`, so the site receives values (and, unverified, sometimes the resume upload) before the user presses Submit. "Never submits" holds; "never sends" (README intro) does not hold literally, see V16.

## 4. README status claims not supported

### V16 (low)

- **Fixture eval** (`README.md:171`): says "26 cases, 21 caught, 5 known gaps missed". `node scripts/eval.js --mode fixture` at this commit prints "26 cases: 22 caught, 4 missed as known gaps".
- **Held-out live eval** (`README.md:199-201`): listed under "Not run yet", but `evidence/12-eval-live-heldout.txt`, `eval/labels-heldout-2026-12-20T20-28-51.csv` and `evidence/raw/heldout-2026-12-20T20-28-51/` are committed and record a run on 2026-12-20.
- **Controlled failure:** listed as not run; `controlled-failure/runs/` holds seeded and live run files from 2026-12-21 (untracked). It may be in progress; the README should say so once they are committed.
- **"code (not the model) checks every line against the master"** (`README.md:9-10`) and the "Passed" card: false after a master edit (V1).
- **"Proxa never submits, applies, sends or posts anything"** (`README.md:14`): the master and posting are sent to Anthropic or OpenAI through the user's CLI (said elsewhere in the README), and Fill hands field values to the site before Submit (V4). Suggest "never submits or applies; it fills only when you click Fill".
- Supported as stated: 193 of 193 tests pass; the stranger run, live-site autofill and Gemini are correctly listed as not run (`STRANGER-RUN.md` says the final version has not had a stranger run).

## 5. Tests that do not test what they claim

### V15 (low)

- `tests/autofill-everywhere.test.js:266` ("the fill script never clicks, submits, focuses or presses keys") and `tests/autofill.test.js:168` are regexes over `fill.js` source text. They would not catch a submit reached through an event the page handles, a `form.requestSubmit` built from a string, or a click through `HTMLElement.prototype` lookup. No test in `npm test` runs `fill()` (the DOM half: `controls`, `describe`, `setValue`, `attach`) against any DOM; only the pure `classify`, `choose`, `plan` and `sameCompany` are tested. The DOM path is covered only by the Playwright scripts in `evidence/e2e/`, which are not part of `npm test`.
- `choose` tests use clean option wordings; none uses a combined authorization and sponsorship question (V2).
- Eval case F23 checks "approval, then the master changes" (correctly void). No test or eval case covers "master changes, then approval" (V1).
- `checkAnswer` tests never put a technical term in the job title (V3).
- The self-update tests (`tests/connector-update.test.js`) cover signature, hash, lock and a failed rename; none covers a signed program that fails to start (V6), and the timeout path in `run()` is untested (V10).

## Other correctness notes

- **V11 (low)** `background.js:199-200` computes `max_tokens` (capped at 8000) and `ask()` at `:208-209` drops it; `host.js` never receives or applies one. Every caller (`ai.js`, `sidepanel.js:165`) believes it set a cap. Either forward it (Claude Code has no flag, so trim the reply) or remove it so nothing claims a cap.
- **V17 (low)** `install.sh:27` prints `$EXT_ID` and `install.ps1` prints `$extId`, both undefined, so users see "installed for extension ." `install.sh:7` interpolates `$HERE` inside a single-quoted JS string, so a folder name with `'` breaks the install. Print the two ids from `extension-id.json`; pass the path as an argument (`node -e '...' "$HERE"`).
