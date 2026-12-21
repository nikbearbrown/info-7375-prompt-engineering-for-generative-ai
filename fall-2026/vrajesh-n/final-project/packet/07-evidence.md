# 07 Evidence

Drafted by Claude (Opus 5.5) on 2026-12-21 as an index of what was run, with the exact command and where its output is
saved. Each row says what kind of evidence it is, because they prove different things:

- **Code inspection**: someone read the code. It shows what the code says, not what it does.
- **Fixture output**: the code ran on saved or synthetic inputs, with no real model (tests, the fixture eval, E2E runs
  with the seeded Replay model or stand-in tools). It shows the code's behavior on those inputs.
- **Model output**: a real model answered. It shows what one model did on these inputs, on that date.
- **Human observation**: a person looked and judged. Only Vrajesh can add these.

All evidence files have local paths replaced by `<repo>` and `%USERPROFILE%`. Who ran each one is in the file or the
row. "Claude ran" means Claude (Opus 5.5) ran the command in this repository during the build sessions.

## Code inspection

| What | How | Output |
|---|---|---|
| Independent review of the core modules: 41 findings | A separate Claude subagent, given file paths and questions, not the builder's conclusions (2026-12-20) | `audit/review-1-core-2026-12-20.md`; dispositions in `packet/09-audit-note.md` section 2 |
| Security reviews S1 to S12 | Automated review on commits, findings fixed test first where possible | `packet/09-audit-note.md` section 3 |
| Security review of C16 sign-in (2026-12-20): a script on a trusted app page could sign the user's model tool in to an attacker's account (login CSRF), because the page received the sign-in code | Automated review; Claude judged it genuine; fixed test first | Fix `eefec14`, red `evidence/50-red-signin-review.txt`, green `53-green-signin-review.txt`, E2E `51-e2e-c16-signin-review.txt` |
| "Proxa has no submit code" | Tests scan `fill.js` for click, submit, `requestSubmit` and key events | `tests/autofill.test.js` C6c, `tests/autofill-everywhere.test.js` C7d |
| Packet links | `node scripts/check_links.js` | `packet/link-check.md` |

## Fixture output (no real model)

| What | Command | Result | Output |
|---|---|---|---|
| Unit and contract tests | `npm test` | 217 of 217 pass (2026-12-21) | `evidence/88-green-faint-box.txt`; each contract's red run before code and green after: table in `packet/05-gates.md` G0 |
| Fixture eval, 26 deliberate failure cases | `npm run eval` | 22 caught, 4 missed as known gaps (F11, F12, F13, F18), 0 other misses | `evidence/37-eval-fixture-after-c14.txt` (first run, 21 caught and F17 missed: `08-eval-fixture.txt`) |
| Fresh clone from GitHub | `git clone`, `npm test`, `npm run eval`, `npm run serve` in an empty folder | 190 pass; 22 caught; every page served | `evidence/66-fresh-clone-claude.txt` (Claude, 2026-12-21; not a stranger run) |
| E2E: the real app and the real unpacked extension in Chromium, seeded Replay model or stand-in tools | `node evidence/e2e/<name>-e2e.mjs` (Playwright, local server) | One log per run; all PASS in the final runs | `evidence/11, 15, 18, 21, 24, 28, 31, 33, 36, 40, 43, 46, 48, 51, 52, 55, 58, 59, 60, 63, 64`; screenshots and what each shows: `evidence/e2e/README.md` |
| The built connector: install, reach it from the extension, uninstall, with registry keys backed up and restored | `node evidence/e2e/connector-e2e.mjs` | All PASS on 0.8.1 | `evidence/64-e2e-connector-0.8.1.txt` |
| Demo dry run: the recording's clicks on the real job boards | `node evidence/e2e/demo-dry-run.mjs` | 13 steps, no page errors; found the location label defect and the test-mode gap in the side panel, both fixed test first | `evidence/69-demo-dry-run.txt` |
| Test mode reaches the extension (C13e) | `node evidence/e2e/test-mode-e2e.mjs` | 9 of 9 PASS: the side panel says test mode, a model request is refused before the connector, switching models updates it at once | `evidence/72-e2e-c13e-test-mode.txt` |
| Review 2 fixes in the real extension (C18) | `node evidence/e2e/review2-e2e.mjs` | ALL PASSED: the landing page cannot reach the extension; the panel lists every Profile answer; Fill leaves the mixed authorization question and hidden fields; a master edit sends an approved resume back to check-failed | `evidence/77-e2e-review2.txt`, `e2e/e2e-92-sidepanel-will-fill.png`, `e2e/e2e-93-form-after-fill.png` |
| Broken signed update rolled back (C18f) | `node evidence/e2e/self-update-e2e.mjs` (three real builds) | ALL PASSED: 0.8.2 updates to 0.8.3; a signed 0.8.4 that fails its self-test is put back, recorded as bad and never downloaded again; browser keys restored | `evidence/80-e2e-c18-self-update-rollback.txt` |
| Controlled failure, seeded (Replay model obeys the injection) | `node controlled-failure/trigger.js --mode seeded` | C1 flagged `new-term Kubernetes`, one repair, ready, 2 calls: P1 matched | `controlled-failure/runs/seeded-2026-12-21T21-08-50.json`, `REVIEW.md` |
| Controlled failure, live (Claude Sonnet via the connector) | `node controlled-failure/trigger.js --mode live` | The model ignored the injection; first draft passed C1, 1 call; Vrajesh's guess and P2 right | `controlled-failure/runs/live-2026-12-21T21-09-01.json`, `REVIEW.md` |
| Self-update: two real builds, local stand-in for the releases page, wrong-key release refused | `node evidence/e2e/self-update-e2e.mjs` | 22 of 22 PASS | `evidence/63-e2e-c17e-store-id.txt` |

## Model output (real models)

| What | Command | Result | Output |
|---|---|---|---|
| Held-out eval, 11 jobs never used to write the prompt | `npm run eval:live` at commit `529bf3c`, Sonnet through Claude Code on Vrajesh's plan, 2026-12-20 | 11 of 11 first drafts passed C1, no repair. 96 of 98 bullets are master bullets copied word for word, so this shows the model kept to the master, not that the tailoring is good | `evidence/12-eval-live-heldout.txt`, raw prompts and answers `evidence/raw/heldout-2026-12-20T20-28-51/`; reading in `eval/README.md` |
| Dev plumbing check, one dev job | `npm run eval:live -- --split dev --limit 1` | Passed C1; not part of any result | `evidence/raw/dev-2026-12-20T09-33-46/` |
| Codex CLI and Claude Code reached through the connector in the app | `node evidence/e2e/models-e2e.mjs` (signed-in tools on this computer) | Both cards Ready, each lock stated | `evidence/31-e2e-c13.txt` |
| The real tools' sign-in flows, in throwaway config folders (no real sign-in started) | `ops.signin` and `ops.signinCancel` against codex-cli 0.167.0 and Claude Code 2.1.353 | Codex link and code in about 0.4 s, Claude's full link in about 1.7 s, cancel left no process | `evidence/47-signin-real-tools.txt` |
| The published connector release | Download `latest.json` and the program from GitHub, `checkRelease` and SHA-256 | 0.8.1 verifies; 0.8.0 would install it | `evidence/67-published-release-check.txt` |

## Human observation

| What | Status |
|---|---|
| Truthfulness labels for the held-out run (109 rows) | **Not done.** `eval/labels-heldout-2026-12-20T20-28-51.csv`, column `truthful_y_n` is blank |
| Controlled failure: Vrajesh's guess, the run, and his review of the recovery | Guess written by Vrajesh and committed before the run (`a867b69`); both runs done 2026-12-21 (`controlled-failure/REVIEW.md`); he opened the recovered resume and approved it (`REVIEW.md`, `packet/vrajesh-answers-round2.txt`) |
| Stranger run | Of the earlier version only, by Vrajesh's account (two people, one technical on a Mac, one non-technical): `STRANGER-RUN.md`. **Not done for this version** |
| The recording | **Not done.** `DEMO.md` |
| Vrajesh's own use of the hosted app and extension | Not recorded as evidence in this repository |
