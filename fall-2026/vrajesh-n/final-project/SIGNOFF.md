# Sign-off

The facts below (what was checked, what was not, who did what) were drafted by Claude (Opus 5.5) on 2026-12-21 from the
repository, the evidence files and the build sessions. **The decision at the bottom is Vrajesh's alone**, and is blank
until he writes it.

## What was checked, and how

| Claim | How it was checked | Kind | Evidence |
|---|---|---|---|
| Every contract (C1 to C17) holds on its tests | Tests written and run red before the code, then green | Fixture | `packet/05-gates.md` G0; `evidence/88-green-faint-box.txt` (217 of 217) |
| The loop stops on budget and state, not on the model's word | Contract tests and failure cases F19 to F22 | Fixture | `tests/core.test.js`, `evidence/37-eval-fixture-after-c14.txt` |
| A never-list tool is refused even if allowed by mistake | Failure case F26 | Fixture | same |
| An approval is void if the resume, master or job changed, or after 24 hours | Failure cases F23 to F25; E2E `e2e-09-voided.png` | Fixture | same, `evidence/e2e/README.md` |
| C1 catches new numbers, tools, skills, employers, dashes and banned words | 26 failure cases, 22 caught; the 4 misses were marked known gaps before the run | Fixture | `evidence/37-eval-fixture-after-c14.txt` |
| On 11 held-out jobs the model kept to the master | `npm run eval:live`, Sonnet, 2026-12-20 | Model | `evidence/12-eval-live-heldout.txt` |
| Autofill fills a fixture form, never submits, refuses another company's form | E2E in Chromium with the real extension | Fixture | `evidence/11-autofill-e2e.txt`, `15-e2e-c7.txt` |
| Sign-in shows the link and code only in the extension tab; a signed-in tool is refused | E2E, and the real tools in throwaway config folders | Fixture and real tools | `evidence/51-e2e-c16-signin-review.txt`, `47-signin-real-tools.txt` |
| The connector installs, updates itself only to a correctly signed newer version, and uninstalls | E2E with real builds; the published 0.8.1 release verified | Fixture, published files | `evidence/63-e2e-c17e-store-id.txt`, `64-e2e-connector-0.8.1.txt`, `67-published-release-check.txt` |
| It runs from a fresh clone | Claude, in an empty folder, 2026-12-21 | Fixture | `evidence/66-fresh-clone-claude.txt` |

## Not checked

- **Whether the tailored resumes are true in meaning.** C1 reads words. The 109 held-out labels are blank.
- **Fill on a real employer's live application site.** Every Fill ran on fixture forms (`evidence/e2e/c7-form.html`).
- **A stranger's run of this final version.** Two people ran the earlier version (Vrajesh-works/proxa), by Vrajesh's account in `STRANGER-RUN.md`; this version has not had one.
- **A real self-update on a user's computer** from GitHub. The E2E used a local stand-in for the releases page; the
  published files were verified, but no installed connector has yet been seen updating itself from GitHub.
- **The Web Store build installed from the store.** The item is in review.
- **macOS or Linux** (`install.sh`). Only Windows was run.
- **Edge and Brave.** The installer registers them; only Chromium was driven.
- **Tailoring quality with Codex CLI.** The held-out eval used Claude Sonnet only.
- **Google sign-in on `http://localhost:8080`.** That origin is not yet added to the OAuth client; local runs use test mode.
- **Security beyond the reviews listed.** No external review; the Google token's signature is not verified (no backend).

## Not claiming

- That a resume that passed C1 is true. Only the human gate decides that.
- That Proxa gets anyone a job, or saves time. Nothing measured either.
- That the held-out result says anything about tailoring quality: the model copied master bullets.
- That the system is safe for people other than the user to use on shared computers.

## The driver's seat

| Who | What |
|---|---|
| Vrajesh | Chose Proxa as the final project (2026-12-20) and every product decision: Proxa never submits (the user always presses Submit); the five-tab flow; Google sign-in; models through the user's own Claude Code or Codex CLI; that installing must not need a terminal, that models connect by signing in, and that the connector must update itself; the domain proxafor.me and the Google OAuth client; the Web Store account, listing, domain verification and submission. Approved each push. Owns each resume's approval at the gate, the labels and this sign-off |
| Claude (Opus 5.5) | Wrote the contracts, tests, code, E2E scripts and these documents; ran the tests, evals and E2E runs; fixed what reviews and runs found. Every Claude-written document says so at its top |
| Why the decisions stay Vrajesh's | Whether a resume is true about him, whether to apply, and whether the system is fit to ship are judgments about his own record and risk. A model can check words; it cannot vouch for his history, and it should not decide what is sent in his name |

## Decision

Ship, narrow, defer or stop, and why (Vrajesh):

> [Narrow] The evidence supports limited testing, not a full release. Although 193 tests show progress, four known gaps remain, and critical workflows like live-site filling and self-updates are unverified. Fix V1 and V2 and complete real-world testing before expanding the release.
>
> (Vrajesh, 2026-12-21, typed in the Round 2 question page and pasted verbatim: `packet/vrajesh-answers-round2.txt`.)

Signed: Vrajesh Nasit, 12/21/2026
