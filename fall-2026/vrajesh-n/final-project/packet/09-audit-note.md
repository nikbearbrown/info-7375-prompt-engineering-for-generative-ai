# 09 Audit note

Scaffold by Claude (Opus 5.5), 2026-12-20. The facts (what each finding was and what the code does now) are filled
in from the repo. **The predictions, the judgments and the Gap Account are Vrajesh's** and are left blank for them.

## 1. Predictions, written before review 2 (Vrajesh)

What will a fresh reviewer find in the finished system (web app, extension, connector, eval)? Where is it weakest?

> Well Proxa is weakest right now at finding new match i think it currently has only some dashboards and job boards  that it can fetch/get jobs which makes it very less competitive platform to other
>
> (Vrajesh, 2026-12-21, typed in the Round 1 question page and pasted verbatim: `packet/vrajesh-answers-round1.txt`.) Written before review 2 was started.

## 2. Review 1 (core modules, 2026-12-20): what happened to each finding

Report: `audit/review-1-core-2026-12-20.md`. Reviewer: a separate Claude subagent given file paths and questions, not
the builder's conclusions. Regression tests are named after the finding in `tests/core.test.js`; the red run before the
fixes is `evidence/04-red-after-review-1.txt`, the green run after is `05-green-after-review-1.txt`.

| Disposition | Findings |
|---|---|
| Fixed, with a regression test named after it | R1, R2, R6, R7, R8, R10, R11, R12, R15, R16, R17, R19, R21, R22, R23, R24, R25, R26, R27, R30, R34, R38, R40, R41 (after Vrajesh's judgment below: test C1.8, `1fb7eef`) |
| Fixed without a test of its own | R0 (the app now runs the tested core: `a052208`), R18 (the app prints the exact approved HTML and re-checks at click), R28 (covered by the R15 test: both ages checked), R29 (contract now names `read_job`), R39 (repair prompt wraps the previous output and the check report in data tags, angle brackets neutralized) |
| Partly fixed | R3 (inflation qualifiers caught, test R3; a number moved to another noun is not: case F12), R20 (failed calls are logged with their error; arguments are not logged) |
| Not fixed, left to the human gate | R4 (a term may move between employers), R5 (summary meaning), R9 (no cap on bullet count or length), R13 (an en-dash range in the master cannot be copied), R14 (a forged decision object in the user's own browser) |
| Test-gap findings not individually re-checked | R31, R32, R33, R35, R36, R37 (some are covered by later tests, for example R19 for R32 and R25 for R37; not verified one by one) |

Vrajesh's judgment of each "not fixed" item (agree it can wait? why?):

> R41 email or URL inside a bullet (this must not happen).
>
> (Vrajesh, 2026-12-21, typed in the Round 1 question page and pasted verbatim: `packet/vrajesh-answers-round1.txt`.)

The other five (R4, R5, R9, R13, R14) are left to the human gate; Vrajesh named only R41 as one that must be fixed.
Because of this judgment R41 was fixed the same day, test first: C1 now fails a bullet or summary holding an email or
web address, even one copied from the master (C1.8, `1fb7eef`; red `evidence/74-red-r41-contact.txt`, green
`75-green-r41-contact.txt`).

## 3. Security review (automated, on each commit)

| # | Finding | What was done | Where |
|---|---|---|---|
| S1 | Any local page could drive the extension | Content script limited to the two app origins; background checks the sender and allows only `ping` and `claude` | `manifest.json`, `background.js` `fromApp` |
| S2 | Weak HTML sanitizer on model output | Removed: the model returns JSON, every field is escaped, the preview frame runs no scripts, CSP | `core/render.js`, `app/index.html` |
| S3 | Browser agent could navigate anywhere with the user's sessions | Removed from the product | `d7a749c`, `f7aace4` |
| S4 | Connector used a shared temp folder | Private `mkdtemp` folder per call, deleted after | `proxa-connector/host.js` |
| S5 | Link built from a stored URL without a scheme check | `safeUrl`: http and https only | `app.js` |
| S6, S7 | Origin and path matching; Claude request forwarded as is | Exact origin and path; request rebuilt from known fields, size capped | `background.js` |
| S8, S10 | Job page reading could reach private hosts or redirect | Checks added (`6f4c4c5`, `5fac498`), then moot: page reading was removed | `f7aace4` |
| S9 | Tag stripping in the prompt was bypassable by nesting | Angle brackets become look-alike characters; test S9 | `core/agent.js` `clean` |
| S11 | Autofill (`de0df06`): the extension trusted any handoff from an allowed app origin, including `localhost:8080`, so another program serving on that port could stage a fake resume or contact details | The extension recomputes the PDF's SHA-256 and refuses a mismatch (test `pdfIntact`). The side panel shows the values Fill will enter and opens the exact PDF before the Fill click. **Partly fixed:** a page on an allowed origin can still stage a record. What limits it is the user seeing it before Fill and checking the form before Submit. Trusting `localhost:8080` stays a stated choice (S1), for local runs and the stranger run | `5adec51`, `background.js`, `sidepanel.js` |
| S12 | Hosting (`2026-12-20`): the extension trusted the path `/agent-proxa/` on `vrajesh-works.github.io`, an origin shared by every Pages site of that account (four others), so any of them could script a same-origin frame of the app and drive the extension | That origin is never trusted: the extension accepts only `localhost:8080` and `proxafor.me`, a domain only this app uses (test S1). The github.io copy runs without the extension | `background.js`, `manifest.json` |

| S13 | Sign-in (C16, `2026-12-20`): the web page received the sign-in code, so a script on a trusted app page could sign the user's model tool in to an attacker's account (login CSRF) | The sign-in link and code appear only in the extension's own tab; the page may open it, see how it ended and cancel; a signed-in tool is never signed in again (test first) | `eefec14`; red `evidence/50-red-signin-review.txt`, green `53-green-signin-review.txt`, E2E `51-e2e-c16-signin-review.txt` |
| S14 | Hidden fields (C18d, `0769d5e`): a radio or file input counted as visible when any surrounding fieldset was, so a radio inside a `display:none` box within a visible fieldset could still be filled | For radios and file inputs, every box from the input's parent up must be shown; only the input's own style is excused, and a radio also needs one of its own labels shown (test first) | red `evidence/83-red-hidden-radio.txt`, green `84-green-hidden-radio.txt`; E2E rerun `77-e2e-review2.txt` |
| S15 | Hidden fields, second review of the rule: a field inside a transparent box, or a zero-size box that clips, still counted as visible | Such boxes now hide what is inside them (test first; the zero-size case checked in Chromium, where pages are laid out). **Not done:** requiring a shown label for a file input, because many forms open a hidden file input from a plain button and the resume would no longer attach; the page is a form the user confirmed, and the panel lists every value before Fill | red `evidence/85-red-transparent-box.txt`, green `86-green-transparent-box.txt`; E2E `77-e2e-review2.txt` |
| S16 | Hidden fields, third review of the rule: a nearly transparent box (opacity multiplied down the boxes) or a field shrunk to a pixel still counted as visible | Opacity under 0.1, multiplied across the boxes, is hidden; a text field or menu under 2 pixels wide or tall is hidden (checked in Chromium). **Not done:** `transform: scale(0)`, the old `clip` rect and a hit-test at the field's centre (it would skip real fields under sticky headers or banners); the panel lists every value before Fill | red `evidence/87-red-faint-box.txt`, green `88-green-faint-box.txt`; E2E `77-e2e-review2.txt` |

S1 note: since C6 the page ops are `ping`, `claude`, `handoff` and `unstage` (`background.js` `PAGE_OPS`, test C6c).

## 4. Review 2 (finished system)

Report: `audit/review-2-system-2026-12-21.md`. Reviewer: a separate Claude subagent (Opus 5.5), started 2026-12-21 after
Vrajesh's predictions in section 1 were written, given file paths and questions, not the builder's conclusions. It
reproduced V1, V2 and V3 with scripts that load the real modules.

| # | Severity | Finding | Vrajesh's verdict |
|---|---|---|---|
| V1 | high | After a master edit, an old ready resume stays approvable and can show a bullet under the wrong employer; nothing re-runs the check | Fix. Fixed, `0769d5e` |
| V2 | high | Autofill can answer work authorization the opposite way ("authorized without sponsorship" read as the sponsorship question; any "not" in an option read as no) | Fix. Fixed, `0769d5e` |
| V3 | medium | A drafted form answer may claim tools named only in the job title and still show "Passes the truthfulness check" | Fix. Fixed, `0769d5e` |
| V4 | medium | Fill writes invisible fields (race, disability, salary, sponsorship) that the "Will fill" preview does not show | Fix. Fixed, `0769d5e` |
| V5 | medium | The signing key is used in the same CI job that runs `npx --yes postject` and tag-pinned actions; whoever can push a tag gets a signed release | Fix. Fixed, `0769d5e` |
| V6 | medium | No start test or rollback after a self-update: one bad signed release could break every install | Fix. Fixed, `0769d5e` |
| V7 | low | The extension keeps its own approval copy up to 24 hours and does not re-check it | Fix. Partly fixed, `0769d5e` |
| V8 | low | The unpacked build's key is public and its id is allowed on every install | Fix. Partly fixed, `0769d5e` |
| V9 | low | Page ops are open to anything on localhost:8080 (unpacked build) and to every proxafor.me page, including the landing page without CSP | Fix. Fixed, `0769d5e` |
| V10 | low | A Codex call that times out keeps running (only cmd.exe is killed) | Fix. Fixed, `0769d5e` |
| V11 | low | The max_tokens cap is computed and dropped | Fix. Fixed, `0769d5e` |
| V12 | low | A malformed native message crashes the host | Fix. Fixed, `0769d5e` |
| V13 | low | If the tab navigates during Fill, the data can go into the new page | Fix. Fixed, `0769d5e` |
| V14 | low | A draft the check flagged can be kept after a one-character edit | Fix. Fixed, `0769d5e` |
| V15 | low | The "never submits" tests read the source text; no test runs fill() on a page | Fix. Fixed, `0769d5e` |
| V16 | low | README status was stale (21/5, held-out eval listed as not run); corrected 2026-12-21. "Never sends" is broader than the code | Fix. Fixed, `0769d5e` |
| V17 | low | The install scripts print an undefined variable; install.sh breaks on a path with a quote | Fix. Fixed, `0769d5e` |

Vrajesh's prediction (section 1) named job discovery as the weakest part; the reviewer, asked about safety and
honesty rather than coverage, found the weakest spots in autofill (V2, V4) and in approvals going stale (V1, V7).

Vrajesh marked all 17 Fix. All 17 were fixed the same day, test first (C18, `0769d5e`; red `evidence/76`, `79`; green
`81-green-review2-all.txt`, 215 of 215; E2E `77-e2e-review2.txt` and `80-e2e-c18-self-update-rollback.txt`). V7 and V8 are
partly fixed, as `docs/CONTRACT.md` C18g and C18h say. His reasons, verbatim:

> V1 – Fix: Editing the master resume should invalidate outdated approvals to prevent incorrect or misplaced experience bullets from appearing in applications.
> 
> V2 – Fix: Work authorization answers must reflect confirmed user information. Incorrect sponsorship answers could lead to application rejection or misrepresentation.
>
> (Vrajesh, 2026-12-21, typed in the Round 2 question page and pasted verbatim: `packet/vrajesh-answers-round2.txt`.)

## 5. Failed cases

From `npm run eval` (`evidence/08-eval-fixture.txt`): F11 meaning change, F12 number rebound to another noun, F13
lowercase tool not in the list, F17 a remote job in Estonia passes the US-only screen, F18 "Sr" without a dot passes
the seniority screen. All five were marked as known gaps before the run.

Update, 2026-12-21: F17 has been caught since C14 (`d1d98e1`). The fixture eval after C14
(`evidence/37-eval-fixture-after-c14.txt`) shows 22 caught and 4 missed as known gaps: F11, F12, F13, F18.

From the held-out live run (2026-12-20, `evidence/12-eval-live-heldout.txt`, details in `eval/README.md`): no case
failed C1. 11 of 11 first drafts passed, with no repair. That is weak evidence about tailoring: 96 of the 98 bullets
are copied word for word from the master, so the run mainly shows the model kept to the master. The model's own
writing is the 11 summaries, which C1 checks by word, not by meaning (R5). Whether any of them is untrue is decided by
Vrajesh's labels: _(to add after the labels in `eval/labels-heldout-2026-12-20T20-28-51.csv` are filled in)_

## 6. Gap Account (Vrajesh)

What the system claims, what the evidence supports, and the gap between them:

> Proxa shows promising results, with 193 tests and 22 of 26 planted failures detected. However, four known gaps remain, including critical resume accuracy and work authorization issues. Live-site filling, independent user testing, macOS compatibility, and real self-updates are still unverified, so its claims are not yet fully proven.
>
> (Vrajesh, 2026-12-21, typed in the Round 2 question page and pasted verbatim: `packet/vrajesh-answers-round2.txt`.)
