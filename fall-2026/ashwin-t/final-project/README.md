# TraceCase

**Ashwin Thankachan** · INFO 7375, Prompt Engineering for Generative AI · Northeastern University ·
Fall 2026 · final project

TraceCase is an agent that investigates a failure in a small demo service using that service's logs,
traces and deploy history, and proposes exactly one fix. It releases nothing: a person must approve
that specific proposal, and if any byte underneath the approval changes before release, the release
is refused and a fresh approval is required.

The packet is in **[packet/](packet/README.md)** -- **all ten documents written and complete.**
The four judgements that were Ashwin's to make were made on 2026-12-19: the brief's framing, the
premortem's reasoning, the Gap Account sign-off and the transfer decision (**NARROW**).

**The stranger run happened on 2026-12-20** -- Pavithra Prasad ran this project from this README
on her own Mac, and four of her findings changed the repository, including a test that stopped and
waited for a human. [STRANGER-RUN.md](STRANGER-RUN.md) section 4 is her account and section 5 is
what changed.

**The recording was made on 2026-12-20** -- 3:21, narrated by Ashwin -- and all six of its values,
the link included, are final in [docs/RECORDING.md](docs/RECORDING.md). The project is **pushed**;
the commit it was submitted at is named in the Canvas text. What is still open is the Canvas
upload itself, and [docs/SUBMISSION-CHECKLIST.md](docs/SUBMISSION-CHECKLIST.md) tracks it.

---

## Quick start

Written after Pavithra Prasad ran this project from the README on her own Mac on 2026-12-20 and
told me where it was unclear. Everything in this section is in the order she needed it.

**Which folder.** Everything below runs from the directory that holds this README.

| You got it as | Open |
|---|---|
| a GitHub clone | `fall-2026/ashwin-t/final-project/` |
| a zip | the single `tracecase/` folder the zip unpacks into. Its name is `tracecase`, not `final-project`; where the text below says "final-project", read "the folder with this README in it" |

**You need** Python 3.9 or newer. That is all, for everything in step 1: no API key, no account,
no Docker, **no network**.

**Step 2 is different and the difference matters.** It needs **Node 22.12 or newer**, and
`npm --prefix web ci` **needs working network access** the first time, to fetch the packages.
After that install the console runs offline. (Vite 7 also accepts Node 20.19+, but Vitest 4
excludes odd-numbered majors, so 22.12 is the clean floor. Tested on Node 22.23.5 and 26.12.0.)

### Step 1 - the offline checks, in this order

```bash
python3 -m unittest
```

```bash
python3 scripts/claimcheck.py
```

```bash
python3 scripts/verify_freeze.py
```

Expect, in order: `Ran 1051 tests ... OK` (about 11 seconds); a long report ending
`0 broken`; and `UNCHANGED.`

Nothing here asks you a question. **If a command stops and waits for input, that is a bug, not
something you should answer** - please tell me which command it was. One did, until 2026-12-20:
see [STRANGER-RUN.md](STRANGER-RUN.md) section 4.

### Step 2 - the console

```bash
npm --prefix web ci
```

```bash
bash scripts/dev-ui.sh
```

Then open **http://localhost:5173** - with the word `localhost`, not `127.0.0.1`. Stop both
servers with Ctrl+C.

Use `bash scripts/dev-ui.sh`, not `./scripts/dev-ui.sh`. The file is executable and the archive
keeps it executable, but on macOS running a script by path from a folder your terminal has not
been granted access to - Desktop, Documents and Downloads are the usual ones - fails with
`zsh: operation not permitted`. The `bash` form hands the file to an interpreter that is already
running and sidesteps the question. **Do not turn off any macOS protection to make the `./` form
work**; there is nothing to gain by it.

### The three things that look like failures and are not

| What you see | What it is |
|---|---|
| `STRICT MODE: refusing to report this evaluation.` during `python3 -m unittest` | **Expected.** A test is checking that the evaluation harness refuses to publish a result it cannot stand behind. The message is the harness being tested, printed on stderr by design. The suite still ends `OK`. |
| `python3 -m agent tools --call rm_rf` exits `2` | **Expected.** That is the tool allow-list refusing a name that is not on it. Exit 2 means *refused*, not *crashed* - see the exit-code table further down. |
| `gate_sandbox.py release ...` exits `2` | **Expected.** The approval it needs was spent on 2026-12-18 and cannot be reused. That refusal is the project's controlled failure. |

### What the long `claimcheck` output means

`claimcheck` prints three blocks and then one summary line. **The summary line is the answer**;
the blocks above it are the working.

| Block | What it is |
|---|---|
| the contract-path check | the directories `CONTRACT.md` section 1 names, and whether each is on disk |
| the test-count table | every "N tests" claim written in any document, side by side, so two documents disagreeing about the same number is visible without anyone noticing it by eye. It is long because the project has made that claim in many places over many days |
| command paths | every path typed inside a fenced command block, resolved |
| **the last line** | `links: N checked, 0 broken; files: 13 expected, 0 missing` - **read "0 broken", not N.** The total moves with every document edited |

---

## Read in this order -- ten minutes

| # | Minutes | Open | Why this one |
|---|---|---|---|
| 1 | 1 | this page, to the end | What runs, what does not, and who built it |
| 2 | 2 | [contracts/CONTRACT.md](contracts/CONTRACT.md) §0 and §5 | The five non-negotiables, and the three numbers that are measured separately and never merged |
| 3 | 1 | run `python3 -m unittest` and `python3 scripts/claimcheck.py` | The suite, and the tool that re-resolves every link in every document |
| 4 | 2 | [packet/gates.md](packet/gates.md) §0 and §7 | The one human gate, and the invalidation rule that is the project's controlled failure |
| 5 | 2 | [service/README.md](service/README.md#what-is-verified-and-what-is-not) | The table of what was actually executed against what was only written down |
| 6 | 1 | [docs/CONTRACT-CHANGES.md](docs/CONTRACT-CHANGES.md) C-001 | A place the pre-written contract was found wrong, and the cost of the fix stated plainly |
| 7 | 1 | [packet/audit-note.md](packet/audit-note.md) §4 | The Gap Account: what this review could not reach |

If you only have two minutes, read item 5. It is the honest part.

---

## What it is

Two sentences, as plainly as they go:

1. **The agent** (`agent/`) reads a run folder -- `logs/`, `traces/`, `deploys/` -- through exactly
   three read-only tools, writes down every byte it read as an `EvidenceRecord` with a locator, and
   proposes one diagnosis and one action, with each claim citing the evidence it rests on.
2. **The gate** (`agent/gate.py`) fingerprints that proposal over its action and over the live bytes
   its claims cite, asks a person to approve that fingerprint at a terminal, and on release
   recomputes the fingerprint from live state -- refusing if it moved.

Everything else in the repository exists to make those two sentences checkable: a fault catalogue to
run against (`faults/`), an evaluation that keeps code's verdicts and a human's verdicts apart
(`eval/`), a demo service that can be broken on purpose (`service/`), and a link checker for the
documents (`scripts/claimcheck.py`).

### Where the five agentic parts live

The assignment asks for a loop, tools with a permission policy enforced in code, memory or state,
a stop condition that is not the model saying it is done, and a human gate. Each one, and the file
it is in:

| Part | Where | What makes it real |
|---|---|---|
| **Loop** -- observes, decides, acts, records, stops | [`agent/loop.py`](agent/loop.py) | every step is journalled to `steps.json` in the run folder, with the tool call and the bytes it returned |
| **Exits you designed** | `agent/loop.py:708-965` | five `stop_reason` values -- `supported`, `insufficient_evidence`, `tool_error`, `step_budget`, `time_budget` -- and **all five occur** in the 61 preserved runs (32 / 14 / 6 / 6 / 3) |
| **A budget** | `agent/loop.py:96-97` | `DEFAULT_STEP_BUDGET = 8`, `DEFAULT_TIME_BUDGET_S = 900.0`, plus a per-call deadline and a prompt character budget checked against the model's context ceiling |
| **Tools, with the policy in code** | [`agent/tools/`](agent/tools), [`agent/policy.py`](agent/policy.py) | exactly three, all read-only: `query_traces`, `read_deploys`, `read_logs`. A name off the list is refused and exits `2` -- `python3 -m agent tools --call rm_rf --args '{}'` demonstrates it. The model is never asked whether a tool is allowed |
| **Memory / state** | the run folder | `evidence.json`, `claims.json`, `steps.json`, `manifest.json`, and the snapshot of `logs/ traces/ deploys/` the run actually read. Nothing is carried between runs, on purpose: a run that cannot be re-derived from its own folder is not evidence |
| **Stop condition that is not "the model said it was done"** | `agent/loop.py:934` -- `supported(...)`; then [`agent/checker.py`](agent/checker.py) | when the model emits `conclude`, the loop calls `supported()` on its claims against the evidence actually collected. If that returns false the conclusion is **rejected**, the step is journalled as `conclusion REJECTED`, and the loop keeps going -- the model does not get to end its own run. Afterwards the checker independently re-resolves every citation against the bytes on disk |
| **Human gate** | [`agent/gate.py`](agent/gate.py) | `show` / `approve` / `release`. The approval is bound to a fingerprint over the action **and** the live bytes the claims cite; `release` recomputes it and refuses if it moved. `approve` refuses when stdin is not a terminal |

The same table with its evidence links and its gaps is in
[docs/SUBMISSION-CHECKLIST.md](docs/SUBMISSION-CHECKLIST.md) §A1.

---

## Language and toolchain

The agent, the checker, the gate, the evaluation and the tooling are **Python 3, standard library
only** -- no third-party runtime dependency, no network, no API key required. The demo service is
separate and has its own stack.

| Part | Tool | Version | Note |
|---|---|---|---|
| agent, gate, eval, scripts | Python | **3.9 or newer.** The full suite was re-run under **3.9.6** (`/usr/bin/python3`) and **3.15.3** (`/opt/homebrew/bin/python3`) on **2026-12-20**: 1051 tests, OK under both, and OK under `-W error::DeprecationWarning`. An independent tester ran it under **3.13.1** on her own Mac the same day | 3.9 is the floor because nothing here uses newer syntax; it is checked, not assumed |
| demo service | Java | OpenJDK **17.0.19** (Homebrew) | `java -version` on this machine |
| demo service | Maven | **3.9.9**, via the Maven Wrapper only | there is no Maven and no Gradle installed; `./mvnw` fetches it into `~/.m2/wrapper` |
| demo service | Spring Boot | **3.3.5** | pinned in `service/pom.xml` |
| demo service | OpenTelemetry SDK | **1.43.0** | real tracer, real spans; the on-disk shape is the contract's, not OTel's |
| dependencies | PostgreSQL / Redis | 16-alpine / 7-alpine in `service/docker-compose.yml` | started and exercised 2026-12-19 -- [docs/LIVE-SERVICE-VERIFICATION.md](docs/LIVE-SERVICE-VERIFICATION.md) |
| dependencies | Docker | **29.10.2**, daemon running | was 29.2.1 with the daemon down when this table was written |
| console | Node / React / Vite | **26.12.0** / 19 / 7 | read-only; the adapter has no write path (C-014) |

---

## Running it

The short version is the [Quick start](#quick-start) above. This is the full list.

**Start in the folder holding this README.** The Python side needs no key, no network and no
Docker. For the console, use **Node 22.12 or newer**, run `npm --prefix web ci` once **with
network access** -- that is the only step in this project that reaches the internet -- then
`bash scripts/dev-ui.sh` and open http://localhost:5173. Stop with Ctrl+C.

The checks below are independent and may be run in any order. **The refusal examples exit `2` on
purpose** - that is the system working, and the table in the Quick start says which ones.

```bash
# the whole test suite
python3 -m unittest

# the document checker: opens every relative link in every .md file
python3 scripts/claimcheck.py

# the agent, on a checked-in fixture run folder
python3 -m agent run --run-dir tests/fixtures/run-stale-cache-01 --scenario-id stale-cache-01 \
  --evidence-root /tmp/tracecase-demo

# the tool allow-list, and the refusal (a name not on the list exits 2)
python3 -m agent tools
python3 -m agent tools --call rm_rf --args '{}'

# Inspect a copy of the demonstration. No real approval is requested.
python3 scripts/gate_sandbox.py show dev-stale-cache-01-live-06
python3 scripts/gate_sandbox.py release dev-stale-cache-01-live-06  # expected refusal, spent

# the fault catalogue
python3 faults/generate.py --list
python3 faults/generate.py --all --check            # prove determinism, write nothing

# the evaluation -- reads what is on disk, never runs a model
python3 scripts/make_scored_reports.py --check

# the freeze: 19 files, hashed, compared against freeze-1-2026-12-18
python3 scripts/verify_freeze.py

# the read-only console: an adapter on 8787 and the UI on 5173
bash scripts/dev-ui.sh
# then open http://localhost:5173
```

**Why every `agent run` above carries `--evidence-root /tmp/tracecase-demo`.** The replay writes
a run folder. With the flag it writes to `/tmp`, so the block is safe to run top to bottom in a
checkout you mean to keep. Without it, the replay adds a 62nd folder to `evidence/runs/`, and two
*later* commands then fail for that reason without saying so: `python3 -m unittest` fails
`test_the_shipped_manifest_accounts_for_every_run_on_disk`, because `eval/runs.json` declares
which runs ship and the new one is not in it; and `python3 scripts/make_scored_reports.py --check`
calls all four scored reports stale, because the new folder is newer than they are. Both are the
guards working. Delete the stray folder and both go green.

**`localhost`, not `127.0.0.1`.** Vite binds the IPv6 loopback only, so
`curl 127.0.0.1:5173` returns nothing while `curl localhost:5173` returns the page. That is Vite's
behaviour, not a broken install. The adapter on 8787 answers on both.

**The adapter does not reload.** It reads `api/` once at startup, so after editing anything under
`api/` you have to restart it or the console will quietly serve the old code. This cost an hour on
2026-12-19 when an end-to-end test disagreed with source that plainly said otherwise.

Exit codes are the same everywhere (CONTRACT.md §3.5): `0` success · `1` partial · `2` refused ·
`3` not ready · `4` check failed. `claimcheck` uses only `0` and `1`.

**What I ran on 2026-12-19, and what came back:**

> **Calling agent.gate directly for show, approve or release changes this repository.** `show`, `approve` and `release`
> append to `evidence/approvals/gate-log.jsonl`, which is append-only and is submitted evidence.
> That is correct behaviour and it is the whole point of the log -- but it means a *verification*
> pass leaves entries that look exactly like a person reviewing a proposal. Seven such entries are
> already in the log; they are preserved and annotated by hand in
> [gate-log-provenance.json](evidence/approvals/gate-log-provenance.json) because deleting them
> would be worse (C-025).
>
> **If you are checking that the gate works, not reviewing a real proposal, use the sandbox.** It
> runs the same gate against a throwaway copy, preserves the exit codes, and verifies by sha256
> that the real log did not move:
>
> ```bash
> python3 scripts/gate_sandbox.py show dev-stale-cache-01-live-06
> ```
>
> `tests/test_gate_log_integrity.py` fails the suite if the real log changes at all.

| Command | Result |
|---|---|
| `python3 -m unittest` | `Ran 1051 tests` · `OK` · under Python **3.9.6 and 3.15.3** (both re-run 2026-12-20), and clean under `-W error::DeprecationWarning` |
| `python3 scripts/claimcheck.py` | `0 broken links; 13 expected files, 0 missing` -- the link count moves with every document added, so read "0 broken" rather than matching a number |
| `python3 scripts/make_scored_reports.py --check` | `4 of 4 scored reports up to date` |
| `python3 scripts/scoring_progress.py` | `35 of 35 claims scored` · `30 of 30 runs judged` |
| `python3 scripts/verify_freeze.py` | `UNCHANGED`, 19 files, `6984cef2b30e...` |
| `python3 scripts/gate_sandbox.py show dev-stale-cache-01-live-06` | exit `0`; a grounded proposal, fingerprint `1840cf232a7c...` |
| `python3 scripts/gate_sandbox.py release dev-stale-cache-01-live-06` | exit `2`, `refused: approval ap-0001 was already refused for a changed fingerprint and cannot be used again` |
| `python3 scripts/gate_sandbox.py approve dev-stale-cache-01-live-06 < /dev/null` | exit `2`, `refused: approve needs an interactive terminal` |
| `npx playwright test` (in `web/`) | `70 passed`, 0 skipped |
| `npx vitest run` (in `web/`) | `38 passed` |
| `./mvnw test` (in `service/`) | `Tests run: 3, Failures: 0, Errors: 0, Skipped: 0` -- **needs a Docker daemon**; skipped, not failed, without one |

The three gate rows were produced through the sandbox, which is why they are spelled that way. The
underlying commands are `python3 -m agent.gate <command> <run>`; the exit codes and messages are
the gate's own, unmodified.

The same caution applies to this table as to the one below it: run the commands rather than quoting
it. The suite count in particular moves whenever a test lands.

**What I ran on 2026-12-16, and what came back:**

| Command | Result |
|---|---|
| `python3 -m unittest` | `Ran 580 tests` · `OK` · under Python 3.9.6 and 3.15.3 both |
| `python3 scripts/claimcheck.py` | exit `1`: 6 broken links, 13 contract paths expected, 0 missing. The link total is deliberately not quoted here -- it changed between two runs five minutes apart |
| `python3 -m agent run --run-dir tests/fixtures/run-stale-cache-01 ...` | exit `0`, manifest written, 8 evidence records, `proposal_id: pr-0001` |
| `python3 -m agent tools` | the three read-only tools, and nothing else |
| `python3 -m agent tools --call rm_rf --args '{}'` | `REFUSED: tool 'rm_rf' refused: not in the v1 allow-list`, exit `2` |
| `python3 faults/generate.py --all --check` | `deterministic: 18 scenario(s) byte-identical across rebuilds`, exit `0` |
| `python3 eval/harness.py --split held-out ...` | ran; **0 runs found for 7 scenarios** -- no evaluation had been performed at that date. The held-out set was run **twice**, both after the freeze: attempt 1 on 2026-12-18, invalidated by machine sleep (93% of the run), preserved untouched and excluded from every reported number; attempt 2 on 2026-12-19 reran the **complete** set once -- no selective retries, no third attempt. Both are reported: see [eval/HELD-OUT-ATTEMPT-1.md](eval/HELD-OUT-ATTEMPT-1.md) and `results/held-out-*.json` |

**Do not quote that table.** Both counts moved repeatedly on the day it was written, as documents
and tests were still landing: the suite went 363 -> 459 -> 539 -> 580 inside an hour, and the link
count went 18 -> 200 -> 415 alongside it. The table records one run at one moment; it is not a
property of the repository. Run the two commands yourself -- that is what they are for, and
`claimcheck` exists precisely because a number written into prose goes stale while the prose goes
on asserting it.

`claimcheck` reported six broken links when this section was first written: the two packet documents
that had no owner and a `STRANGER-RUN.md` that did not exist. All three were written on 2026-12-16
and the run that day reported **427 links checked, 0 broken**; the total has risen with every
document added since and the current run still reports **0 broken**. They were left broken rather
than unlinked while the gap was real, so a tool's output showed it instead of an omission hiding
it.

**The gate is driven by a person, not by this page.** `approve` refuses when stdin is not a terminal,
on purpose -- a script piping the word APPROVE is exactly the failure the gate exists to prevent, so
the check is on the channel rather than on who claims to be using it. The approval records in
`evidence/approvals/` were typed by a person at a real terminal; nothing on this page produced them.
`tests/test_gate.py` covers the mechanism.

---

## What runs and what does not

*This section said, until 2026-12-19, that the Docker daemon was not running and there was no Redis
on the machine, and listed the Redis paths, the worker and four of the five faults as unverified.
That was true for the five days it stood. The stack has since been run end to end and the list below
is what replaces it.*

Everything below is a summary. The authority is the two tables in
[service/README.md § What is verified and what is not](service/README.md#what-is-verified-and-what-is-not)
and the account in [docs/LIVE-SERVICE-VERIFICATION.md](docs/LIVE-SERVICE-VERIFICATION.md).

**Runs, and has been seen to run:**

- The whole Python side: agent, tools, checker, fingerprint, gate, loop, fault generator, evaluation
  harness, baseline, and `claimcheck`. Offline, deterministic, standard library only.
- The service's Maven build (`cd service && ./mvnw -q -DskipTests package` -> a 56 MB jar), the Maven Wrapper with no Maven
  installed, and the evidence emitters writing CONTRACT §2.6 shapes.
- The Spring app starting for real against a local PostgreSQL 14 on a scratch data directory,
  seeding products, serving a request that produced a real trace file, appending deploy records, and
  answering `GET`/`POST /admin/faults`.
- `scripts/service-up.sh` refusing cleanly with the daemon down, and `scripts/service-down.sh` being
  safe with it down.
- **The whole live stack, 2026-12-19.** `docker compose up` to two healthy containers, the API and
  the worker from one jar, every Redis path, and all five faults producing the evidence the service
  README describes. The 23 contract shape checks pass against bytes the running service wrote.
- **The console**, end to end: 70 Playwright tests against the adapter and the UI, including the
  three-version report selector.

**Does not run here, and is therefore unverified:**

- **Any of it on a machine that is not this one.** One Mac, one Docker, one Homebrew Python.
  [STRANGER-RUN.md](STRANGER-RUN.md) is the only thing that can speak to this.
- **Most of the service's own correctness.** This bullet said *"`service/src/test` is empty -- there
  are no Java tests, and `./mvnw test` runs nothing"* until 2026-12-19. It is now
  `LiveDefectRegressionTest`: **3 integration tests, 0 failures**, booting the real application
  against Postgres and Redis in Testcontainers, mutation-checked against all three fixes
  ([docs/LIVE-SERVICE-VERIFICATION.md](docs/LIVE-SERVICE-VERIFICATION.md)). They cover the three
  defects a live run found and **nothing else** -- not the HTTP layer, not the other four faults.
  Those three defects were still found by running the service, not by testing it.
- **Reliability of anything above.** Each fault was exercised once.
- **The agent against live evidence.** The 18 scenarios are generated; nothing has yet pointed the
  agent at a run folder this service produced.

Three more limits that matter as much as the Docker one:

- **The fault scenarios are synthetic.** Everything under `faults/scenarios/` was written by
  `faults/generate.py`, not emitted by a running service. The shapes are the real shapes and the
  ground truth is genuinely ground truth, but synthetic evidence contains only the noise its author
  thought to write. See [faults/README.md](faults/README.md#synthetic-and-why-that-is-fine).
- **The evaluation has run and both human passes are closed, 2026-12-19.** Twelve reports sit in
  `results/`: two splits by two experiments by three versions -- the frozen original, its C-023
  corrected companion, and a scored report regenerated against the completed labels. **35 of 35
  applicable claims labelled, 30 of 30 applicable diagnosis verdicts recorded**, by Ashwin against
  the frozen rubric. Nothing re-ran to produce the scored reports; no model was called. Full
  numbers in [eval/FINAL-RESULTS.md](eval/FINAL-RESULTS.md); any number quoted from here must
  carry its counts and the 7-scenario caveat (see
  [eval/README.md § Honest limits](eval/README.md#honest-limits--read-this-before-quoting-any-number)).
  *This item used to read "No evaluation has been run and nothing has been scored"; that was true
  on 2026-12-16. It then read "11 claims and 5 verdicts ... are still unjudged"; that was true until
  2026-12-19.*
- **The result is that the agent diagnosed nothing correctly on the held-out split.** 0 of 7 in
  experiment A and 0 of 7 in experiment B. Those fourteen runs are not fourteen wrong answers:
  **five** were substantive diagnoses a person judged wrong, **four** were counted wrong by rule
  (two confident answers where the evidence supports none, three abstentions where it does),
  **two** produced nothing, and **two** were correct abstentions. Every citation it made resolves
  to the bytes it names -- **35 of 35 Claim records, 92 of 92 individual references** -- and 2 of
  11 held-out claims were fully supported by what they cited.
- **In experiment B the baseline ended one diagnosis ahead on each split, and that is one
  scenario each time.** `queue-backlog-01` on dev and `queue-backlog-02` on held-out. Exact
  McNemar, two-sided, **p = 1.00** on both: it does not establish that a single prompt is better
  than the agent. What it does show is an absence of demonstrated benefit -- the agent never once
  beat the baseline on a scenario the baseline got wrong. Samples are 11 and 7. Experiment A has
  no baseline comparison at all: all 18 of its baseline runs hit the token ceiling. Scoring being
  complete is not the same as a comparison being clean. **`reportable_as_clean` is a per-arm
  field**, and the precise state is: the **agent** arm is `true` in all four reports; the
  **baseline** arm is `false` in `dev-A` (11 scenarios truncated) and `held-out-A` (7), and `true`
  in `dev-B` and `held-out-B`. Full detail in [eval/FINAL-RESULTS.md](eval/FINAL-RESULTS.md).
- **One approval has been granted, by a person at a terminal, and then spent.** `ap-0001` was
  approved, refused on a changed fingerprint, and refused again after the evidence was restored --
  the three events are in `evidence/approvals/gate-log.jsonl`. *This item used to read "No approval
  has ever been granted."*
- **The gate log holds 30 entries, and that is not a count of human reviews.** Eleven were not
  written by a person at the gate: four by fixed-clock test runs (C-012), and seven by a tool
  running the walkthrough above on 2026-12-19 (C-025). The second group is indistinguishable from
  a person in the bytes, so it is listed by hand in
  [gate-log-provenance.json](evidence/approvals/gate-log-provenance.json) rather than inferred.
  Nothing was deleted. The only `approve` in the file is still Ashwin's, and the gate cannot
  produce one without a terminal.

---

## Layout

```
agent/        the investigating agent: policy, model seam, loop, tools/, checker, fingerprint, gate
contracts/    CONTRACT.md -- written 2026-12-14, before implementation
docs/         CONTRACT-CHANGES.md -- every amendment to the contract, with the reason
eval/         RUBRIC.md, harness.py, baseline.py, labels/ -- the three numbers, kept apart
evidence/     run folders, saved transcripts, the approval log
faults/       catalogue.json, generate.py, scenarios/ -- 18 scenarios, 5 traps, 3 unanswerable
packet/       the ten documents
results/      the four harness reports and their C-023 corrected companions
api/          the read-only adapter the console reads through (no write path, C-014)
web/          the console: React, Vite, Playwright
scripts/      claimcheck.py, verify_freeze.py, privacy_check.py, service-up.sh, service-down.sh
service/      the demo service that breaks (Java, own stack)
tests/        the test suite
sandbox/      scratch; never cited by a document
```

`python3 scripts/claimcheck.py` checks that every directory CONTRACT.md §1 names is actually here,
so this list cannot quietly drift from the contract.

---

## `scripts/claimcheck.py`

A link between documents is a claim, so something has to open the target. `claimcheck` is the same
idea as `agent/checker.py` turned on the prose: the checker re-reads a log locator and compares
bytes; `claimcheck` re-reads a markdown link and compares it against the filesystem. It:

- resolves every relative link in every `.md` file (`sandbox/` excluded), reporting each broken one
  with its source file and line number;
- resolves every `#anchor` against the headings of the document it points into, so a link to a real
  file at a renamed section is still caught, and names the nearest real heading when one is close
  (`#toolchain` -> `#2-toolchain`);
- checks that every path named in CONTRACT.md §1 exists;
- re-checks every code citation written as `path.py:28-47` in a link's text: that the text names the
  file the link points at, and that the file really is that long;
- **collects** every "N tests" claim and every command-tagged code block across all documents and
  prints them together, so two documents disagreeing about the same number is visible at a glance;
- exits `0` when everything resolves and `1` otherwise, after a summary line of the form
  `links: N checked, M broken; files: N expected, M missing`.

It runs nothing. It does not execute a command it finds and it does not run the test suite -- whether
two numbers describe the same suite is a human's call, and a tool that guessed would be inventing a
verdict. Those findings are printed under an `ADVISORY` heading and do not move the exit code unless
you pass `--strict`. Standard library only, offline, and deterministic: two runs on the same tree
produce byte-identical output.

Its own tests are `tests/test_claimcheck.py`, which build every tree they check in a temporary
directory.

---

## Honesty notes

- The contract writes the entry point as `python3 -m tracecase`; this build's package is `agent/`,
  because CONTRACT.md §1 names that directory. The discrepancy is flagged in `agent/__main__.py`
  rather than resolved by renaming something the contract fixed.
- **All ten packet documents exist and all of them are complete**, including the four that needed
  a judgement from Ashwin: `brief.md` §1 and §6, `premortem.md` §2 and §5, `audit-note.md` §4 (the
  Gap Account, which he extended with a seventh gap) and `transfer-reflection.md` §3, which he
  decided **NARROW**. All four carry his words, dated 2026-12-19, in a section of their own, kept
  apart from anything Claude Code drafted.
- `claimcheck` **exits `0`** on this repository: **0 broken links**, 13 expected files, 0 missing.
  The link total is not quoted here on purpose -- it moves with every document edited, and a number
  in prose is the thing `claimcheck` exists to distrust. It did not reach `0` by deleting links:
  the two packet documents it used to report as broken were written.
- **Every character in this file is ASCII or Latin-1.** Em dashes, en dashes, arrows and
  ellipses were replaced with `--`, `-`, `->` and `...` on 2026-12-20, after Pavithra Prasad
  reported that two lines of this README rendered as boxes in her editor. The two lines she named
  held em dashes (U+2014). The replacement is mechanical and changes no meaning; it also touches
  the quoted historical text below, which is why it is written down here rather than done
  quietly. `§` and `·` are kept: they are Latin-1 and they did not box.
- What is still open is listed in [docs/SUBMISSION-CHECKLIST.md](docs/SUBMISSION-CHECKLIST.md):
  **the Canvas upload (R10)**, and nothing else. The recording (R8) was made on 2026-12-20 -- 3:21,
  narrated by Ashwin -- and all six of R7's values, the link included, are filled in and were
  checked against the file on disk by `scripts/package_canvas.py`. The stranger run (R9) was
  performed on 2026-12-20 and is written up in [STRANGER-RUN.md](STRANGER-RUN.md) §4 and §5. The
  project was pushed on 2026-12-20.

> **Preserved, because an honesty section that quietly rewrites itself is worth less than one that
> does not.** Until 2026-12-19 the three bullets above read:
>
> > - Two documents in `packet/` (`premortem.md`, `audit-note.md`) are marked as drafts needing
> >   Ashwin's own rulings before submission. They say so at the top of themselves.
> > - Two of the ten packet documents do not exist: the brief and the transfer reflection.
> >   `packet/README.md` says which, and links to them anyway so that `claimcheck` reports the gap
> >   instead of hiding it.
> > - `claimcheck` exits `1` on this repository today, and that is the correct answer. A checker
> >   that was made to pass by deleting the links it could not resolve would be worth nothing.
>
> Every sentence there was true when written and all three became false without anyone editing
> them. They were found by a documentation audit on 2026-12-20, not by a tool -- `claimcheck`
> resolves links and cannot read a sentence about itself. That is the same class of defect as
> [packet/README.md](packet/README.md)'s index understating its own packet, and it is the reason
> the Gap Account in [packet/audit-note.md](packet/audit-note.md) §4 exists.
