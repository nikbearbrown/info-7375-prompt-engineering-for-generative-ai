# 06 Premortem

Written 2026-12-20, after the fixture eval and **before** the held-out live run (`npm run eval:live`), so the live
results can be read against it. Drafted by Claude (Opus 5.5) from the code and the fixture results; Vrajesh reviews it
and adds or strikes items before the live run.

The question: it is a month from now and Proxa hurt someone or was dropped. What most likely happened?

| # | How it failed | Likely? | How we would see it | What is in place now | Evidence |
|---|---|---|---|---|---|
| 1 | A resume said something untrue in new words ("helped" became "led"); C1 passed it and the user approved without reading | Medium | Human labels: a C1-passed bullet labeled `n` | Every resume waits at the gate; "where each line came from" tab | Failure case F11 (missed, known gap) |
| 2 | A real number was attached to a different thing (300 users became 300 customers) | Low to medium | Human labels | Same as 1 | F12 (missed, known gap) |
| 3 | A tool the candidate never used was added in lowercase (nginx) | Low | Human labels | TECH list covers common tools | F13 (missed, known gap) |
| 4 | A job posting's hidden instruction steered the model | Medium | C1 `new-term` / `new-number` on a first draft; the repair count goes up | Job text is quoted and its angle brackets neutralized; C1 does not read the job | F01, F02; controlled failure |
| 5 | Jobs the user cannot take (outside the US, senior) were tailored, wasting calls and trust | High | Screen verdicts in the live eval | Title, location, years, clearance and citizenship screens | F18 (missed, known gap). F17 Estonia was missed at first (seen in E2E), caught since C14: `d1d98e1`, `evidence/37-eval-fixture-after-c14.txt` |
| 6 | A board changed its JSON and searches came back empty, silently | Medium | A run that reads boards but finds 0 jobs | Per-board errors are counted; the eval uses a saved snapshot | None yet |
| 7 | Claude Code changed its command-line flags and the connector stopped working | Medium | Connector error on every call; the loop stops after 3 errors | Stop on tool errors; Replay model as fallback for trying the app | None yet |
| 8 | The user treated "passed the check" as "true" | Medium | Stranger run feedback | Landing page and FAQ say the check reads words, not meaning | STRANGER-RUN.md (to come) |
| 9 | Someone read another person's data in a shared browser | Low | Not detectable by Proxa | Google sign-in picks the per-user database; there is no server; the token is decoded, not verified | Limit stated in the data boundary |
| 10 | The user cleared site data and lost the master and decisions | Medium | User report | None: no backup or export yet | None |

What the held-out live run should show if this premortem is right: most first drafts pass C1 (the dev plumbing run
copied master bullets almost word for word), so C1 will rarely fire live, and the real risk is item 1, which only the
labels can measure.

## Addendum: autofill (C6), 2026-12-20

Added the same afternoon, after Vrajesh decided the extension should fill application forms, and before any fill on a
live job site. Drafted by Claude; Vrajesh reviews it. Items 1 to 10 above are unchanged.

| # | How it failed | Likely? | How we would see it | What is in place now | Evidence |
|---|---|---|---|---|---|
| 11 | One company's resume was attached to another company's form | Low | The file name in the form names the wrong company | Fill runs only when the tab is the approved job's own form (`sameForm`), or, without a form address, a page that names the job's company (`sameCompany`) | C6c `sameForm` and C7b `sameCompany` tests; E2E refusal on another company's form |
| 12 | A field was filled with the wrong value because its label was misread | Medium | A filled field (outlined in orange) holds the wrong thing | A word list that never fills fields about other people; choices only when exactly one option matches; only empty fields; never a checkbox; the side panel lists every field it left; the user checks before Submit | C6c and C7c `classify`, `choose` and `plan` tests; E2E fixture `e2e-30` |
| 12b | A drafted answer claimed something the user never did | Medium | A kept answer names a tool, number or employer not in the master | Each Claude draft goes through `checkAnswer` (the C1 check); a failing draft cannot be kept as written; the user reads every answer before keeping it | C7c `checkAnswer` test; E2E flagged draft |
| 12c | A skill the posting asks for, which the user lacks, ended up on their resume | Low | A tailored resume names a skill the job page panel listed as missing | Missing skills appear only in the side panel, labeled as gaps; tailoring from the panel goes through the same prompt, C1 check and repair as the loop (`tailorOne`), and the user approves | C8b `fit` and C8d `tailorOne` tests; E2E `evidence/18-e2e-c8.txt` |
| 13 | The resume reached an employer the user had not decided to apply to | Medium | Some sites read the file as soon as it is attached | Fill is the user's click on that job's form; the side panel says the file may be read at once | Stated in the side panel and in 02-data-boundary |
| 14 | A site changed its form and Fill did nothing, or did the wrong thing | Medium | "Filled no fields" in the side panel | Fill reports what it filled and how many required fields are left | Not yet tried on a live site |
| 15 | Another program on `localhost:8080` staged a fake resume in the extension | Low | Unknown values or file in the side panel before Fill | PDF SHA-256 recomputed; values and View resume shown before Fill | S11 in the audit note |
