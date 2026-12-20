# Stranger run

Ashwin Thankachan · INFO 7375 · TraceCase.

## Status: PERFORMED — Pavithra Prasad, 2026-12-20, on commit `f6673363`

She ran it from the README on her own Mac, found four things, and **four of her findings changed
the repository** — including one real defect: the test suite stopped and waited for a human.
The account is §4 and what changed is §5.

> **Until 2026-12-20 this line read:** *"Status: NOT YET PERFORMED, as of 2026-12-19. No stranger
> has run this project. This file exists because three documents already link to it and because
> the protocol below is what I will hand to whoever does it — not to stand in for a run that has
> not happened. Nothing in it may be read as a result."* It was true when written and is kept
> because a status line that quietly flips has no history.

**Three different things are recorded in this file and they are not interchangeable:**

| | what it was | where |
|---|---|---|
| the **stranger run** | a person who did not build it, running it from the README on her machine | **§4 and §5** |
| an **external automated review** | an AI-assisted reviewer, from its own clone, with cached dependencies | §3b |
| a **clean-clone self-check** | Claude Code, on the build machine, by something that already knows the repository | the appendix |

Only the first is what the assignment asks for.

---

## 1. What the assignment asks for

> Someone who did not help build it (a classmate, a friend, or a TA) runs your project from your README
> on a clean machine, and you write `STRANGER-RUN.md`: who it was, what they did, where they got stuck,
> and what you changed. If you cannot find anyone, say so and describe how you tested from a clean
> clone yourself.

## 2. What I am predicting, before it runs

Pre-registered in [MY-WORDS.md](MY-WORDS.md) on 2026-12-16, before any stranger was approached, as
prediction **P-R3**:

> I expect the offline parts to be straightforward for another person to run — standard library, no key,
> one command. I expect Docker and the local model configuration to be where a stranger gets stuck.

The point of writing this down first is that a stranger run whose findings are compared against nothing
tells you only that someone pressed some keys.

### P-R3 against what happened — the factual comparison

*Compiled by Claude Code from her report on 2026-12-20. It is a comparison of two written records,
not a reflection; the reflection, if Ashwin writes one, is his.*

| the prediction said | what happened |
|---|---|
| *"the offline parts [will] be straightforward for another person to run — standard library, no key, one command"* | **Wrong, and wrong in the interesting direction.** The offline parts are where she got stuck. `python3 -m unittest` **stopped and waited for her input**, the README told her to start in a folder whose name did not match hers, and `./scripts/dev-ui.sh` was refused by her shell. Three of her four confusions and the one genuine defect are all in the "straightforward" half |
| *"Docker and the local model configuration [will be] where a stranger gets stuck"* | **Untested.** She did not attempt steps 6 to 11. The prediction may still be right; this run says nothing either way |

What the prediction got right is narrower than it looks and what it got wrong is the part that
mattered: a suite that blocks on `input()` is exactly the class of defect — *a check that reports
success without establishing the condition it names* — that this project exists to argue about,
and it had been sitting in `tests/test_gate.py` since the day the test was written, invisible to
every run on this machine because every run on this machine was piped.

## 3. The protocol

**Rules for me.** I may not touch the keyboard, not even to fix a typo. I may not explain anything that
is not in the repository. If they ask me a question, the honest answer is "whatever the README says",
and the fact that they had to ask is itself the finding. I write down timestamps and exact words,
including the ones that are unflattering.

**Rules for them.** Start from the repository and nothing else. Say out loud what you are doing and
what you expected to happen. If you get stuck, stay stuck for two minutes before giving up on a step —
the stuck time is the data.

**The run, in order:**

| # | Step | What it should take |
|---|---|---|
| 1 | Unzip the archive, open `README.md`, read nothing else first | — |
| 2 | Run the test suite | one command, no setup |
| 3 | Run `python3 scripts/verify_suite.py` | one command |
| 4 | Run the agent on one fault scenario | one command |
| 5 | Run `python3 scripts/claimcheck.py` | one command |
| 6 | Build the service with `./mvnw -q -DskipTests package` | downloads Maven on first run |
| 7 | Start the console: `python3 -m api.server --port 8787 &` then `npm --prefix web install && npm --prefix web run dev` | needs Node; first install downloads packages |
| 8 | Bring the service up with `./scripts/service-up.sh` | **needs Docker running**; see the port warning below |
| 9 | Run one fault recipe from `service/README.md` | needs step 8 |
| 10 | Install Ollama, pull `qwen2.5:7b`, make one live call | ~5 GB download |
| 11 | Drive the gate: `show`, then `approve`, then `release` | needs a real terminal |

Steps 1–6 need no network, no key, no daemon. Steps 7–11 are where I expect it to break.

**Updated 2026-12-19.** Steps 7, 8 and 9 were impossible when this table was written — Docker was
not running on the build machine and the console did not exist. All three have since been run
here; whether a *stranger* can run them from the README is exactly the open question.

**What I record for each step:** the time it took, the exact error text if any, what they tried next,
and whether they recovered without me. A step they completed by guessing correctly is not a step the
README explained.

## 3a. The handoff — what to send them

Copy this, and nothing else. Resist adding help: the help you add is the documentation gap you are
trying to measure.

> Hi — I need someone who has not seen this project to try running it and tell me where it goes
> wrong. It should take about 45 minutes. Please do not ask me anything while you are doing it;
> if you have to ask, that is the finding.
>
> 1. Unzip the file I sent you. Everything is in the `tracecase/` folder it makes. Open
>    `tracecase/README.md`.
> 2. Work down the "Running it" section in order. Stop when you are stuck for more than two
>    minutes, write down what you expected and what happened, and move to the next command.
> 3. Then try `docs/DEMO-SCRIPT.md`, which is the five-minute tour.
> 4. Send me: how long each step took, the exact error text where there was one, every point you
>    wanted to ask me something, and anything you had to guess.
>
> You need Python 3.9 or newer and, for the later steps, Node 20+, Docker and about 6 GB free.
> No API key. No account. The first six steps work with the network off.

*Two corrections to the message above, 2026-12-20. It is left as it was sent, because it is a
record of what she was told, not a template. **"Node 20+" was wrong**: Vite 7 needs 20.19+ and
Vitest 4 excludes odd-numbered majors, so the floor is **Node 22.12**. She happened to be on
22.23.5, so it did not bite. And **`npm --prefix web ci` needs the network**; "the first six steps
work with the network off" is true of the six Python steps she was pointed at, but anyone reading
it as covering the console would be misled. Both are fixed in the README.*

**Why a zip and not a clone.** As of 2026-12-19 the work is committed locally and not yet pushed,
so there is no URL a stranger could clone. The archive is built with `git archive` from the
committed tree, which means it contains exactly what the commit contains and nothing from the
working directory — no stray files, no `node_modules`, no `service/target`, no video. The commit it
was built from is written on the archive's filename. When the repository is pushed, the handoff
reverts to a clone and this paragraph is what changed.

**Three things I already know will bite, which I am deliberately NOT telling them in advance** —
whether they find these from the README alone is the test:

| | The trap | Where the README covers it |
|---|---|---|
| 1 | `curl 127.0.0.1:5173` returns nothing while `localhost:5173` works. Vite binds IPv6 only. | README § Running it, the `localhost` note |
| 2 | The adapter on 8787 does not reload. Edit `api/` and the console silently serves the old code. | same note |
| 4 | ~~Working down the README's "Running it" block in order leaves the checkout red.~~ **Closed 2026-12-19 — this trap no longer exists.** `python3 -m agent run` writes a run folder, so running it in a checkout you keep put a 62nd folder in `evidence/runs/`; two *later* commands in the same block then failed for that reason and said nothing about it — `python3 -m unittest` failed `test_the_shipped_manifest_accounts_for_every_run_on_disk`, and `python3 scripts/make_scored_reports.py --check` called all four scored reports stale. The README said "run the replay in a disposable checkout" but printed it in the same sequential block. Now every `agent run` in the README carries `--evidence-root /tmp/tracecase-demo` and the warning names both downstream symptoms | README § Running it, the replay note |
| 3 | ~~`docker compose up` publishes Postgres on **5432**, and the service defaults to `localhost:5432`. On a machine that already runs its own Postgres, taking the defaults connects the demo service to somebody's real database and runs `ddl-auto: update` against it.~~ **Closed 2026-12-19 — this trap no longer exists.** `docker-compose.yml` now publishes `127.0.0.1:55432` and `127.0.0.1:56379`, and `scripts/service-up.sh` **derives** `POSTGRES_URL` from `POSTGRES_PORT` and refuses a URL that disagrees with it. What remains to watch for is whether a stranger can tell *why* those ports are unusual | `service/README.md`; `docs/LIVE-SERVICE-VERIFICATION.md` |

**Trap 3 was the serious one and it is now fixed in code rather than in prose.** It was found by an
independent review on 2026-12-19, and the fix is recorded in commit `6ba5799b`: the old defaults did
not *fail* on a machine with its own Postgres — they silently connected the demo to it. Two traps
remain live, and a third thing worth watching is whether `scripts/service-up.sh`'s explanation of
the ports reads as paranoia or as a reason.

*The preserved original of trap 3 is struck through above rather than deleted, because a
prediction list that quietly drops the entries that got fixed is not a prediction list.*

---

## 3b. External verification — machine-driven, and NOT the stranger run

**Read this section as what it is.** The assignment asks for *a person who did not help build it*
running the project *from the README*. What is recorded here is an **external AI-assisted
acceptance review** that ran from its own clone and reported in a document, plus a second review
that arrived as a patch. No human walked the README. §4 below stays empty until one does.

### Where it ran

| | |
|---|---|
| Source | `TraceCase-review/ACCEPTANCE.md`, dated **19 December 2026**, supplied by Ashwin; and a second review delivered as `TraceCase-final.patch` against `0b87807d` |
| Checkout | the reviewer's **own sparse git clone** of the course repository at `414990f4`, outside this machine's writable workspace. The patch was dry-run against `6030a42d` |
| Dependencies | **cached**, not installed fresh. The review states this itself: *"Local clone with cached dependencies. A stranger has not verified setup."* |
| Not done | no held-out execution, no new human approval, no release, no push. The 19-file freeze verified unchanged; no git differences under `evidence/`, `eval/` or `results/` after the one new offline replay was moved to temporary storage |

### What it tested, and what came back

| Area | Result |
|---|---|
| Python suite, clean clone | 1,008 tests passed before and after its changes; 471 links resolved, 0 broken |
| Offline replay from the root README | reached the supported stop reason in six steps, 0 model calls; a disallowed tool request was refused |
| Web build | offline npm install and production build succeeded; 38 existing frontend tests plus 10 of its own |
| Evaluation reporting | **all eight** split × experiment × version combinations; filenames and call counts matched disk; API summaries matched both arms on diagnosis, claim support, citation validity, model, run and scenario counts; five invalid shapes rejected |
| Investigations | 61 runs; exact search returned one; clearing restored 61; evidence sorting kept 61 and changed the first item; the Refused filter returned 22 |
| Run detail and timeline | opened `dev-stale-cache-01-live-06`, the first `read_logs` step and `ev-0055`; recorded and recomputed hashes both visible; restored fingerprint matches; `ap-0001` still spent |
| Approvals and audit | the spent decision shown; refused releases displayed; flagged events preserved |
| Responsive | all seven screens, all six navigation links; no document-level horizontal overflow at 390, 768, 1024 and 1440 px |
| Java | Maven wrapper offline package built; the Java evidence self-check produced 10 API log lines, 4 worker log lines, 4 trace files and a deploy history; 23 Python shape checks passed on those outputs |

### What failed, and why

| What | The review's own account | Was it the project? |
|---|---|---|
| **Playwright** | *"Two tests failed at browser launch and 61 did not run. Chrome aborted."* Cached headless Chromium hit a **macOS Mach port permission denial** | **No — its sandbox.** The suite runs here: `npx playwright test` → **70 passed, 0 skipped**. The reviewer's own React checks ran instead, on an isolated adapter and Vite on ports 18787 and 15173 |
| **Docker, Postgres, Redis** | Docker socket access denied; creating an isolated PostgreSQL instance failed at macOS shared-memory allocation; Redis and Spring Boot unreachable | **No — its sandbox.** All five fault hooks were later exercised here on isolated ports — [docs/LIVE-SERVICE-VERIFICATION.md](docs/LIVE-SERVICE-VERIFICATION.md) |
| **Console empty state** | *"A missing provenance field crashed the initial empty state. Fixed and retested."* | **Yes, a real defect.** `data?.provenance.note` dereferenced an absent object. Fixed in its patch and integrated here |
| **Maven reported no Java tests** | *"Maven itself reported no Java tests."* | **Yes at that commit.** Integration tests were added in `74873909`; `./mvnw test` now reports `Tests run: 3, Failures: 0, Errors: 0, Skipped: 0` |

### What was confusing — five usability findings

These are the five findings in `ACCEPTANCE.md` that are about a reader being able to use the thing,
as distinct from a check passing or failing. **This grouping into five is Claude Code's reading of
that document, not a list the reviewer numbered**; the quoted words are the reviewer's.

| # | Finding, in the review's words | What changed | Where |
|---|---|---|---|
| U1 | *"Root README omits the console launch and still directs the reviewer to the failed demo-integration flow."* | README § *Running it* now launches the console with `./scripts/dev-ui.sh` and carries the `localhost`-not-`127.0.0.1` note; `demo-integration` is presented as a **preserved refusal** through `gate_sandbox.py`, not as a flow to follow | `434fe512`, `6ba5799b` |
| U2 | *"A missing provenance field crashed the initial empty state."* | optional-chained; the console renders the empty state instead of blanking | `3ab248c8` |
| U3 | *"The run selector must be set to the demo, since the default run changes with new data."* | **Not changed. Confirmed accurate:** `web/src/pages/Evidence.tsx:58` resolves the run as `routeRun ?? withProposal?.run_id ?? list[0]?.run_id`, so with no run in the URL the default is derived from the data and moves as runs are added. The mitigation that already exists is the deep link — `/evidence/<run-id>` pins it — and the documents that name a run give its id | — |
| U4 | *"Refused filter returned 22 … These are UI classifications of run folders, not 22 genuine human refusal events."* | the reporting patch separates **unflagged** from **genuine**, so a count of records is no longer labelled as a count of human decisions; the same correction runs through `packet/gates.md` and the console's gate-log view | `6ba5799b` |
| U5 | *"Original report default uses split, experiment and filename."* — the reviewer had to reconstruct which of the twelve reports was on screen | the Evaluation page now carries three explicit pickers — Split, Experiment, Version — and names the file it is reading | `3ab248c8` |

**U3 is open.** It is left open rather than patched hours before submission, and it is the smaller
risk of the two choices: changing the default on the day would invalidate the Playwright
screenshots and the recording plan's click order. `docs/DEMO-SCRIPT.md` and
[docs/RECORDING-PLAN.md](docs/RECORDING-PLAN.md) both name the run id they mean.

### Automated checks versus a person's execution

| | the external review | a stranger run |
|---|---|---|
| who | an AI-assisted reviewer, from its own clone | a person who did not build it |
| setup | cached dependencies; *"A stranger has not verified setup"* — its words | installing from nothing is the measurement |
| what it can find | defects, wrong counts, broken state | **instructions that are only clear to the person who wrote them** |
| what it cannot | whether a sentence in the README is followable | — |
| status | **done**, 2026-12-19, recorded above | **not done.** §4 and §5 below are empty |

### What remains unverified after it

- Serving the console from a fresh extraction (built and tested here, never served from one).
- Docker, the live service, Redis, the worker and the five fault hooks **from a stranger's machine** — they run here and have never run anywhere else.
- Ollama and a live model call by anyone but Ashwin.
- A real gate approval by a second person; `ap-0001` is the only approval and it is spent.
- Playwright on any machine but this one.
- Whether the README is **clear**, which is the only thing §4 can answer.

---

## 4. What happened — Pavithra Prasad, 2026-12-20

**This is the stranger run.** A person who did not help build TraceCase ran it from the README on
her own machine. It is a different kind of evidence from §3b, which was a machine reading the
repository, and it found things §3b could not.

### Who, what, where

| | |
|---|---|
| Tester | **Pavithra Prasad.** She did not write, review or run any part of this project before 2026-12-20 |
| Date | **2026-12-20** |
| Machine | her own Mac, Apple silicon, **macOS 26.5.2** · **Python 3.13.1** · **Node 22.23.5** · **npm 10.9.9** |
| What she received | `TraceCase-Friend-Kit.zip` over WhatsApp — a `START-HERE.md` and, inside it, `TraceCase-stranger-run-f6673363.zip` |
| **Commit tested** | **`f6673363`**, built with `git archive` from the committed tree. Two of her numbers pin it independently: `Ran 1047 tests` and `649 links checked` are what that commit produces |
| How she opened it | unzipped in Terminal into a new folder on her Desktop, then opened it in VS Code |
| Time spent | **not recorded.** The field in her report was left blank and nothing here guesses at it |
| Her report | `TraceCase-my-own-run-Pavithra.md`, in her words |

### What she attempted, and what happened

| # | What she ran | Result |
|---|---|---|
| 1 | `python3 -m unittest` | **1047 tests, OK, in 76 seconds** — but **it stopped mid-run at `Your name:`** for proposal `pr-0001` and waited. She pressed Enter and it carried on. It also printed `STRICT MODE: refusing to report this evaluation`, which she read as an error |
| 2 | `python3 scripts/claimcheck.py` | **649 links checked, 0 broken.** She found the output "very long, with a table of 23 different test counts" |
| 3 | `npm --prefix web ci` | worked, **212 packages in 2 seconds** — and reported **3 vulnerabilities, 1 moderate and 2 critical.** She did not run `npm audit fix`, which was the right call |
| 4 | `./scripts/dev-ui.sh` | **`zsh: operation not permitted`.** `bash scripts/dev-ui.sh` worked |
| 5 | the console at `localhost:5173` | opened on **Overview**. She clicked **Investigations**, opened **`held2-stale-cache-03-b1`**, and read off **6 steps**, stop reason **`insufficient_evidence`**, and that **nothing was proposed** |

**Her step 5 is independently checkable and checks out.** `evidence/runs/held2-stale-cache-03-b1`
holds `steps.json` with 6 entries, `evidence.json` with 55 records, `claims.json` empty,
`stop_reason: insufficient_evidence`, no `proposal_id`, exit 1, and no `proposal.json`. She read
the console correctly and the console reported the run correctly.

### What confused her — her words

1. *"The 'Running it' section. I needed help to understand what to run first. It says 'Start in `final-project/`', but my folder was called tracecase. Before the first command there is a long paragraph about /tmp/tracecase-demo and a '62nd folder' that I did not follow. A short 'run these in order' list at the top would have helped me."*
2. *"The 'Your name:' prompt during the tests. I needed help to know what to do there."*
3. *"Some characters in README lines 82 and 83 showed as boxes in my editor."*

### Where she used help

Her own account: *"I used Claude Code for the unzip commands, to explain 'Running it', for what to
do at 'Your name:', and for the dev-ui.sh workaround. I ran every command myself."*

**This is recorded, not minimised.** Three of those four are documentation failures by this
project: if the README had said which folder, what order, and that nothing would ask her a
question, she would not have needed to ask. The fourth, the `Your name:` prompt, was a defect.
The protocol in §3 says a question she had to ask is itself the finding, and four of them are.

### What she did not do

Steps 6 to 11 of the protocol in §3 — building the service, Docker, the live stack, a fault
recipe, Ollama, and driving the gate — were **not attempted**. Nothing here claims otherwise.

### The screenshots

She sent **three**: the terminal during the test run, showing the `Your name:` prompt and the
final `OK`; the Investigations list; and one opened investigation. Ashwin has them.

**They are not in this repository and are not published.** Consent to publish has not been
confirmed, and the rule in this project is that a person's material stays private until they say
otherwise. They are corroboration held privately, not evidence a reader of this repository can
open, and nothing above rests on them alone: every number in the table is either in her written
report or re-derivable from the run folders.

**Outstanding consent requirement.** Publishing any of the three would need Pavithra Prasad's
explicit consent to publication, on the record, *and* a check that each image carries nothing
personal -- her username, her folder paths, her machine name, anything in a visible window behind
the terminal. Neither has been obtained. **Default: they stay private**, out of this repository
and out of both archives, and no reviewer is asked to take them on trust. If consent is never
sought, nothing in this document changes.

## 5. What I changed because of it

Everything below was reproduced here before it was changed. Commits are local, on `main`.

| # | Her finding | Before | After | Test | Commit |
|---|---|---|---|---|---|
| 1 | the suite stopped at `Your name:` | `ApproveTests.test_cli_refuses_without_a_tty_with_exit_code_two` drove `gate.main(["approve", ...])` against the **real** `sys.stdin`, on a comment's assumption that the runner's stdin is never a terminal. Under a pipe the `not_a_tty` rule fired; from a shell the gate prompted. Pressing Enter gives an empty approver, refused as `no_approver`, **also exit 2** — so the only assertion passed while the branch the test is named after was never reached | the test replaces `sys.stdin` with a stream that is honestly not a terminal, and **asserts the logged refusal reason**. `agent/gate.py` is inside `freeze-1-2026-12-18` and was not touched: the gate was right both times, the test was wrong | `tests/test_gate.py::ApproveTests::test_exit_two_alone_does_not_establish_the_tty_rule` (new) and **`tests/test_suite_never_reads_the_real_stdin.py`** (new, 3 tests) — a source ratchet: no test may drive the approve CLI without controlling stdin, the tty test must assert a reason, and `agent/gate.py` must never call `input()`. Negative-controlled against the pre-fix file, where it fails on two counts. Whole suite verified under a **real pty**: 1051 tests, OK, 10.8 s, no prompt | `162f529e` |
| 2 | 3 npm vulnerabilities, 2 critical | `vitest ^3.2.4` pulled `tinypool <=2.1.1` (prototype pollution to RCE, **critical** ×2) and `@vitest/mocker <=4.1.11` (path traversal, code injection, **moderate**) | `vitest ^4.1.12` — the lowest version clearing all three, resolved in a scratch copy first, **not** `npm audit fix --force`. `npm audit` now reports **0**. Vitest 4 dropped its augmentation of Vite's config type, so `web/vite.config.ts` imports `defineConfig` from `vitest/config`; the emitted bundle is byte-identical | `tsc` 0 · `vite build` OK · **vitest 38 passed** · **playwright 70 passed, 0 skipped** · `npm audit` 0 | `162f529e` |
| 3 | `./scripts/dev-ui.sh` → `operation not permitted` | the README told her to use `./` | the README uses **`bash scripts/dev-ui.sh`** and explains why, in the Quick start | — | `162f529e` |
| 4 | *"what to run first"*, the wrong folder name, the long paragraph before the first command | the *Running it* section opened with prose, then a 9-line caveat about `/tmp/tracecase-demo` and a "62nd folder", and only then the commands | a **Quick start** at the top of the README: which folder for clone users and for zip users, the commands in execution order, what each prints, and a line saying **nothing will ask you a question**. The 62nd-folder caveat moved below the command block | fresh-extraction walkthrough | `162f529e` |
| 5 | `STRICT MODE` read as an error | unexplained | a table in the Quick start of the three outputs that look like failures and are not: `STRICT MODE`, and the two deliberate `exit 2`s | — | `162f529e` |
| 6 | claimcheck's output *"very long"* | no guidance | the Quick start explains the three blocks and says **the last line is the answer — read "0 broken", not the total** | — | `162f529e` |
| 7 | boxes on README lines 82-83 | those lines held **em dashes (U+2014)** | every em dash, en dash, arrow and ellipsis in `README.md` replaced with `--`, `-`, `->`, `...`. The file is now ASCII and Latin-1 only, and an honesty note says the replacement also touched quoted historical text | — | `162f529e` |

### Found because of her run, though she did not see it

| Her finding | What it led to |
|---|---|
| she ran Python **3.13.1**, while the README claimed 3.9.6 and 3.15.3 | the suite was re-run under both. **3.9.6 was red**: `tests/test_loop.py` built a `urllib.error.HTTPError` with `fp=None` and then `addCleanup(error.close)`, added on 2026-12-19 for resource hygiene; on 3.9 that `close()` raises `KeyError('file')`. Built with `io.BytesIO(b"")` instead. **3.9.6 OK and 3.15.3 OK, 1051 each**, and OK under `-W error::DeprecationWarning`. Every Python claim in the documents now reads *3.9 or newer* and names what it was run under |

### What her run did not establish

- `./scripts/dev-ui.sh` was **not** diagnosed to a root cause. The executable bit is correct in git (`100755`) and survives both zips (`-rwxr-xr-x` verified in the extracted copy), and quarantining a script on this machine did not reproduce `operation not permitted`. The likeliest remaining cause is macOS access control on her Desktop folder, which cannot be confirmed from here. **No macOS protection was disabled and none should be**; the `bash` form is documented instead, and this is recorded as unexplained rather than closed.
- Docker, the live service, Redis, the worker, the five fault hooks, Ollama and a real gate approval — all unattempted by her, and still run only on the build machine.
- One person, one macOS version, one afternoon. A second stranger would find different things.

---

## If I cannot find a stranger

The assignment allows for this, and the honest fallback is a clean-clone test by me, clearly labelled
as not a stranger run. That is strictly weaker evidence: I know what the commands are, I know what the
errors mean, and I cannot un-know the layout of my own repository. The specific thing a stranger
provides and a self-test cannot is **finding the instructions that are only clear to the person who
wrote them**, and no amount of care substitutes for that.

If it comes to the fallback, this file will say so plainly in §4 rather than describing a self-test in
language that could be mistaken for a stranger run.

---

## Appendix — the clean-clone check, which is not a stranger run

Recorded here so that §4 stays empty until a person fills it. **This was run by Claude Code on
2026-12-19, on the build machine, by someone who already knows the repository.** It is evidence
that the offline path works from a fresh clone and evidence of nothing else — in particular it
says nothing about whether the instructions are clear, which is the only thing a stranger run
measures.

```
git clone --no-hardlinks <repo> /tmp/cleanclone
cd /tmp/cleanclone/fall-2026/ashwin-t/final-project
```

| Command | Result |
|---|---|
| `python3 -m unittest` | `Ran 1051 tests` · `OK` |
| `python3 scripts/verify_suite.py` | `OK (2 invocations, floor 200)` |
| `python3 scripts/claimcheck.py` | `0 broken; 13 expected files, 0 missing` — the link total rises with every document, so match "0 broken", not a count |
| `python3 scripts/verify_freeze.py` | `UNCHANGED`, 19 files |
| `python3 -m agent run --run-dir tests/fixtures/run-stale-cache-01 …` | exit `0`, 8 evidence records, `pr-0001` |
| `python3 -m agent tools --call rm_rf --args '{}'` | exit `2`, refused, allow-list named |
| `python3 scripts/gate_sandbox.py show dev-stale-cache-01-live-06` | exit `0`, grounded proposal |
| `python3 faults/generate.py --all --check` | `deterministic: 18 scenario(s) byte-identical across rebuilds` |

No network, no API key, no daemon, no model. Steps 7 onward in §3 were not attempted from the
clone.

### The same check against the handoff archive, 2026-12-19

Run by Claude Code, in a new empty directory with `HOME` pointed at an empty one, on a `git
archive` of the committed tree — the same archive the stranger receives. Also not a stranger run.

| Command | Result |
|---|---|
| `python3 -m unittest` | `Ran 1051 tests` · `OK` |
| `python3 scripts/verify_suite.py` | `OK (2 invocations, floor 200)`, 1047 bare + 1047 discover |
| `python3 scripts/claimcheck.py` | **0 broken**; 13 expected files, 0 missing (the link total rises with every document and is not pinned here) |
| `python3 scripts/verify_freeze.py` | `UNCHANGED`, 19 files |
| `python3 -m agent run --run-dir tests/fixtures/run-stale-cache-01 …` | `evidence_count: 8`, `proposal_id: pr-0001`, `exit_code: 0` |
| `python3 -m agent tools --call rm_rf --args '{}'` | exit `2`, refused, allow-list named |
| `python3 scripts/gate_sandbox.py show dev-stale-cache-01-live-06` | `"target": "dp-0002"`, fingerprint `1840cf23…` |
| `python3 scripts/gate_sandbox.py release dev-stale-cache-01-live-06` | refused, `approval_spent`; `31 entries in the sandbox, 30 in the real tree` |
| `python3 faults/generate.py --all --check` | `deterministic: 18 scenario(s) byte-identical across rebuilds` |
| `python3 scripts/make_scored_reports.py --check` | `4 of 4 scored reports up to date` |

Then the two stacks the offline path does not cover, in the same extraction, with the same empty
`HOME` — so npm and Maven both started from an empty cache, as they would on a stranger's machine:

| Command | Result |
|---|---|
| `npm --prefix web ci` | exit `0`, Node 26.12.0 / npm 11.20.0 |
| `npx vite build` in `web/` | `✓ built in 759ms`, 387.75 kB JS / 39.30 kB CSS |
| `npx tsc -b --noEmit` in `web/` | exit `0` |
| `npx vitest run` in `web/` | `2 passed (2)`, `38 passed (38)` |
| `./mvnw -q -DskipTests package` in `service/` | exit `0`, `target/service-0.0.1-SNAPSHOT.jar`, 58.7 MB — the wrapper fetched Maven into the empty `~/.m2` |

The console was **built, not served**: `./scripts/dev-ui.sh` binds 8787 and 5173, which were in use
by the development machine's own servers. Serving it from the archive is untested. Nothing past
step 7 of §3 — Docker, the live service, Ollama, a real gate approval — was attempted from the
archive either, and those are still the steps a stranger is expected to get stuck on.

**This pass is the only reason trap 4 above is closed.** Running the README's block in order, in
one extraction, is what produced the two red results; a check that runs the commands in a
convenient order would not have found it.

**Re-walked 2026-12-20**, on a freshly rebuilt archive, in a new empty directory with a new empty
`HOME`, the whole *Running it* block top to bottom in order. Everything above held, and the two
commands that went red on 2026-12-19 are green: `python3 -m unittest` → `OK` and
`python3 scripts/verify_suite.py` → `OK (2 invocations, floor 200)` **after** the replay has run,
with `evidence/runs/` still at 61 because the replay now writes to `/tmp/tracecase-demo`.

**The gate row went through `scripts/gate_sandbox.py`, and that is now the rule.** `agent.gate
show` appends to `evidence/approvals/gate-log.jsonl`, which is submitted evidence; a verification
pass that runs it leaves entries indistinguishable from a person reviewing a proposal. Seven such
entries are already in the log from 2026-12-19 and are annotated rather than deleted (C-025). The
sandbox runs the same gate against a throwaway copy, returns the gate's own exit code, and checks
by sha256 that the real log did not move. `tests/test_gate_log_integrity.py` fails the suite if it
ever does.

If you are reviewing a real proposal rather than checking that the gate works, run
`python3 -m agent.gate` against the real tree. Writing to the log is then exactly what you want.
