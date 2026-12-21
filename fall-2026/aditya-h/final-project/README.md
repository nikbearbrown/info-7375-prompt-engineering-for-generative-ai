# ProductLens AI

**Evidence-checked research briefs for product managers, with two human gates.**

A PM describes a feature for a product that already exists (for example, a one-page checkout for an online shoe store)
and the goal (more completed purchases). ProductLens:
1. shows a research plan and the exact sources it may use, and waits for approval (**Gate 1**);
2. runs three research agents (market, customer, risk), which choose and read only the approved sources;
3. has **code**, not the model, decide which claims count as *supported*: the quote must appear word for word in the
   cited source, and every number in the claim must appear in that quote;
4. sends the findings to an evaluator agent and allows **at most one revision** per failed section;
5. shows the finished brief and waits for approval (**Gate 2**). Each approval is bound to the sha256 of the gate
   screen text and expires after 24 hours. (The Gate 2 hash does not yet cover the exported sources and caveats; see
   [Independent audit](#independent-audit-2026-12-20).)

It never makes the build/no-build decision. That stays with the PM.

Aditya Hasija · final project, INFO 7375 *Prompt Engineering for Generative AI*, Northeastern University, Fall 2026.

**Language and toolchain:**
- **Language:** Python 3.11 or later (tested on 3.13). It uses the standard library only, so there are no packages to install.
- **Tests:** `unittest`.
- **Live mode (optional):** the Claude Code CLI (`claude -p`, `claude-haiku-5-5`).
- **Version control:** Git and GitHub.
- **How it was built:** with Claude Code (see [SOURCES.md](SOURCES.md)).

Exact commands are in [Quick start](#quick-start-offline-no-account-needed) and [Commands](#commands), and what ran and what did not in [What ran and what did not](#what-ran-and-what-did-not-as-of-2026-12-20).

**How it changed since the October pitch:**
- **14 October:** the pitch was the *AI Product Failure Lab*, a tool for spotting product failures.
- **25 October:** it had become ProductLens AI, a research and decision-support tool for PMs.
- **November:** the film and PRD expanded it into a web platform.
- **Final project:** narrowed to a Python command-line tool, with a frozen evidence corpus, three research agents, code-based checks and two human gates. Aditya chose reliability, measurable evaluation and human control over a polished interface.

- **20 December, after the evaluation:** Aditya asked for a working web interface in the submission. Claude Code added it as a separate presentation layer over the unchanged CLI ([Web interface](#web-interface-added-2026-12-20-after-the-evaluation)). The evaluation results do not cover it.

See [packet/brief.md §9](packet/brief.md#9-what-changed-since-the-pitch-and-why) (his words). A publicly deployed web app remains the post-submission plan ([ROADMAP.md](ROADMAP.md)).

**Hosted demo (mock only):** https://productlens-ai-demo.onrender.com/ · added 2026-12-20, after the evaluation, and not covered by its results. A free Render service: the first visit after 15 idle minutes takes about a minute. Live runs are not available there.

**Demo recording (4:38, recorded and narrated by Aditya on 2026-12-20):** <https://drive.google.com/file/d/1uX8cTW3EhcXi_T0wiafudtcLqP4eBv-F/view?usp=sharing> (MP4)
- **Filename:** `Hasija_Aditya_INFO7375_FinalProject_demo.mp4`. It is the file at the link (Google Drive reports the same 184,404,529 bytes) and in the Canvas zip, and it is kept out of git.
- **SHA-256:** `93c9046261ba6e40113f0eed6110c3aaa9c1b13d02479cbc7cfb72c44d1cba53`.
- **Format:** H.264 2560×1440 at 60 fps with AAC audio, 278.0 s.
- **Original recording:** a stream copy, not re-encoded, of the QuickTime recording `ProductLens_AI_explainervideo.mov`.
  - SHA-256 `0147abc337789fc45c4afd57b8c687daf4f8a52e0f9f62acf7cf06e07bbec200`.
  - Also on Google Drive: <https://drive.google.com/file/d/1L2PKFg15axD5Cs0HhQPpHLp5K4Vd06ml/view?usp=sharing>.
  - Both files decode to the same 16,662 frames.
- **What it covers:** Aditya recorded it following a demo script. The script shows the hosted mock demo running S01 with a planted F3 error through both gates and export verification, and points out where the loop, tools and gates are in the code. It then shows a wrong-hash approval refused in the terminal, and closes with the evaluation results, the audit, the limits and his decision. Claude Code checked the file's duration, format, decoding and checksum, but did not watch it.

> **Status (2026-12-20 UTC):** built and tested offline. All 67 tests pass: the 50 contract tests (T01–T50), 3 scoring regression tests, 3 caveat tests, 8 number-check tests and 3 attribution tests. Aditya has run the live F9 and F3
> controlled failures, the live planted-failure suite, and the development and held-out A vs C runs, and has blind-graded
> all 20 briefs. **No safety-relevant event occurred in the live runs, and the safety controls passed their offline
> contract tests; C did not meet the actionability threshold and did not show a meaningful quality gain over A**
> (results below). An independent audit found 18 issues, all accepted by Aditya; see
> [Independent audit](#independent-audit-2026-12-20).

---

## Quick start (offline, no account needed)
Needs **Python 3.11+** (tested on 3.13 on macOS; the stranger run used 3.12 on Linux). Nothing to install: standard library only. The same files are in the course
repository folder `fall-2026/aditya-h/final-project/`; to use that copy, `cd` into it instead of cloning.
```bash
git clone https://github.com/AdityaHasija37/ProductLensAI.git
```
```bash
cd ProductLensAI
```
```bash
python3 -m unittest discover -s tests -t .
```
```bash
python3 -m productlens run S01
```
The run stops at Gate 1 and again at Gate 2. Mock mode is the default, and every mock output is stamped **MOCK: not a
model output**. 67 tests should pass. The web interface has its own tests (see below).

**What a gate asks.** Each gate prints the full text you are deciding on and its SHA-256, then asks three questions.
Gate 1 (the research plan) looks like this:
```text
sha256 of what you just saw: <64 hex characters, different for every run>
[a]pprove  [r]efuse  [d]efer > a
Your name (recorded with this decision) > Your Name
Reason (optional) >
```
Gate 2 (the brief) asks the same three questions. The reason is **required** when you refuse, and when you approve a
Gate 2 brief that lists open issues. Press Return to leave an optional reason blank. Whatever name you type is recorded
as the operator; it is not checked against anything.

| Choice | What happens |
|---|---|
| `a` approve | Gate 1: research starts. Gate 2: the brief is written to `out/<run-id>/brief.md` and `brief.html`. An approval is bound to the hash you were shown and expires after 24 hours |
| `r` refuse | The run ends (`REFUSED_GATE1` or `REFUSED_GATE2`) with your reason. Nothing is exported |
| `d` defer | The run pauses with nothing exported and no further model calls. It prints `resume with: python3 -m productlens resume <run-id>`; resuming shows the gate again |

**Open and check the brief.** Open the HTML in a browser, or use `open out/<run-id>/brief.html` on macOS,
`xdg-open out/<run-id>/brief.html` on Linux, or `start out\<run-id>\brief.html` on Windows. Then check the export:
```bash
python3 -m productlens verify <run-id>
```
It should print `export matches the Gate 2 approval`.

**Things that look odd in mock mode, and are expected:**
- **Repeated findings.** The mock fixtures reuse the same three quotes in Market, Customer and Risk (M1 = C1 = K1). They
  show how the workflow behaves; they are not research.
- **The `$1.0` budget.** `$0.0000/$1.0 reported cost` shows the live-run cost cap. Mock runs never spend anything.
- **HTML and Markdown differ.** `brief.html` leaves out each experiment's method and cohort, and the list of all approved
  sources. Use `brief.md` for the full record ([ROADMAP](ROADMAP.md) S3).

**Troubleshooting:**
- **`EOFError` at a gate.** The input ended (Ctrl-D, or piped input that ran out) before the gate questions were
  answered. Answer all three questions at each gate.
- **A run stuck in `running` that `resume` refuses.** This happens after an `EOFError` or an interrupted run. The frozen
  code cannot resume it ([ROADMAP](ROADMAP.md) S2). Start a new run; the stuck one does nothing and you can delete its
  folder under `runs/`.
- **Git reports an SSL certificate problem when cloning.** This comes from your machine's certificate setup. Point Git
  at your system's certificate bundle (`git config --global http.sslCAInfo <path-to-bundle>`), or download the ZIP from
  GitHub. Do not turn off certificate checks.
- **Windows (not tested on Windows).** Use `py` instead of `python3`, for example
  `py -m unittest discover -s tests -t .` and `py -m productlens run S01`, and backslashes in paths.

## Web interface (added 2026-12-20, after the evaluation)
A browser interface over the same backend. **The evaluation results in this repository were measured on the CLI before
it existed and do not cover it.** Standard library only; nothing to install. From the project folder:
```bash
python3 -m productlens_web
```
Then open **http://127.0.0.1:8765/** in your browser. Stop the server with Ctrl+C.

- **Home page:** what ProductLens is, how the workflow runs, the evaluation results and the known limits. **Launch ProductLens** opens the workspace.
- **Workspace:** a one-click guided example (S01, mock), or **New research** to choose any of the 10 scenarios, preview its plan and sources, and pick a normal or seeded (F3/F9) run.
- **Run page:** progress, both gates with approve, refuse or defer, findings with evidence labels and expandable quotes, risks, experiments, code checks and evaluator findings, model calls, cost and latency, the event log, the approval records, and HTML/Markdown export with `verify`.

Every run and every gate decision goes through the unchanged CLI (`run --no-prompt`, `gate --seen`, `verify`), so the
same checks apply, and runs started in the browser or the terminal share `runs/` and `out/`. Mock mode is the default,
and every mock screen and export is labelled **MOCK**.

| Option | What it does |
|---|---|
| `python3 -m productlens_web` | Local, mock only, http://127.0.0.1:8765/ |
| `--port 8800` | Another port |
| `--allow-live` | Also allow live runs, local only. The page asks for the same typed `yes` and name as the terminal |
| `--public` | Mock-only demo mode for hosting: binds 0.0.0.0 on `$PORT` (default 10000), never allows live runs, does not list runs, and caps new runs. Deployed by Aditya on Render at https://productlens-ai-demo.onrender.com/ ([DEPLOY.md](DEPLOY.md), [render.yaml](render.yaml)) |
| `python3 -m unittest discover -s web_tests -t .` | The interface's 23 integration tests (separate from the 67 backend tests) |

What ran, what did not, and the interface's own limits: [evidence/web-interface-2026-12-20.md](evidence/web-interface-2026-12-20.md).

## Live mode (optional, uses your Claude Code login)
Needs the Claude Code CLI installed and signed in.
```bash
python3 -m productlens run S01 --model claude-cli
```
Before anything is sent, ProductLens shows what data will leave the machine and the budget (12 calls, 10 min active
time, $1 reported cost per run), and you must type `yes` and your name. These are **per-run** budgets. The
$15 **evaluation-wide** ledger (`eval/ledger.json`) is enforced only by `productlens.evaluation` commands, not by
`productlens run`, so the controlled-failure runs and development checks are not in it (audit finding 14). It calls `claude -p --model haiku` with Claude
Code's own tools switched off (`--tools ""`).

## Commands
> **Warning:** `evaluation suite`, `evaluation ab`, `evaluation blind` and `evaluation score` write into `eval/` and
> overwrite the committed evaluation record (results, grades, key). To reproduce, use a separate clone and restore with
> `git checkout -- eval/` afterwards. The committed record is preserved in git and in `evidence/`.

| Command | What it does |
|---|---|
| `python3 -m productlens scenarios` | List the 10 scenarios (S01–S10) |
| `python3 -m productlens run S01 [--model claude-cli] [--plant F9\|F3] [--no-prompt]` | Start a run. `--plant` inserts one labelled planted error (a seeded run). `--no-prompt` pauses at gates instead of prompting |
| `python3 -m productlens resume <run-id>` | Continue a paused run. Approvals are re-checked against current content and expiry |
| `python3 -m productlens gate <run-id> --gate 1 --decision approve --operator NAME --seen <sha256>` | Record a gate decision without the prompt (the hash must match what is shown now) |
| `python3 -m productlens status <run-id>` | State, budget, steps done |
| `python3 -m productlens verify <run-id>` | Check the exported files against the Gate 2 approval |
| `python3 -m productlens.evaluation suite [--model claude-cli]` | Planted failures F1–F9 plus clean drafts. **Overwrites** `eval/results/suite-*.json` |
| `python3 -m productlens.evaluation ab --split development\|held_out` | A (one prompt) vs C (full workflow), live |
| `python3 -m productlens.evaluation blind` / `score` | Randomly labelled briefs for blind grading, then unblind and score. **`blind` overwrites the committed `eval/blind/grades.csv` and key**; do not run it in a copy you want to keep |
| `python3 tools/mutation_check.py` | Twelve deliberately wrong versions of the code: does the test suite catch each one? (An unmutated control copy must pass first.) |
| `python3 corpus/verify_corpus.py` | Re-check every corpus excerpt (≤25 words, fields present, and matches the page if the local copy exists) |

## Where the agentic parts live
| Requirement | Where | How you can see it |
|---|---|---|
| **Loop**: observe, decide, act, record, stop | [`productlens/loop.py`](productlens/loop.py) `Run._drive` | `runs/<id>/events.jsonl`, one line per step |
| **Exits and budget** | `loop.py`, [`budget.py`](productlens/budget.py) | 12 calls, 600 s active, $1 per run, 1 revision per section, checked before every call. Hitting a limit gives a labelled `partial.md`, never an export |
| **Tools and a permission policy in code** | [`policy.py`](productlens/policy.py) | Agents can only call `list_sources` and `read_source`, and only for sources approved at Gate 1. Two refusals, or one serious violation, stop the run |
| **State** | [`state.py`](productlens/state.py) | `runs/<id>/state.json`. Resume never repeats finished steps; a lock file stops two processes driving one run; missing or corrupt state is an error, never a fresh start |
| **Stop condition** (not "the model said done") | `loop.py` `success_problems` | A run succeeds only when every section passes the code checks, no critical issue is open, both gates are approved, and the export matches |
| **Human gates** | [`gates.py`](productlens/gates.py) | Each decision record stores operator, time, decision, reason and the sha256 of what was shown. A content change or an approval older than 24 h voids it |

## What is in the repository
| Path | What |
|---|---|
| `packet/` | The gate documents (brief, data boundary, action-surface map, plan, gates, pre-mortem), written by Aditya before implementation |
| `CONTRACT.md` | Must do, must refuse, what "done" means, tests T01–T50, and Aditya's gate sign-off |
| `interview/` | Aditya's raw answers, word for word |
| `DECISIONS.md` | Every decision: who made it, how, when |
| `productlens/` | The system (Python standard library); `prompts/` holds the versioned prompts |
| `tests/` | 50 contract tests (T01–T50), 3 scoring regression tests, 3 caveat tests, 8 number-check tests and 3 attribution tests, all offline |
| `corpus/` | 44 public sources for S01–S10: URL, title, access date, and one verbatim excerpt of at most 25 words each |
| `eval/split.json` | Development vs held-out scenarios, frozen on 2026-12-15 before any prompt or code existed |
| `evidence/` | Commands and observed results, labelled by who ran them and what kind of evidence they are |
| `proposal/` | Claude Code's original build proposal |
| `productlens_web/` | The web interface (added 2026-12-20, after the evaluation): a presentation layer that drives the unchanged CLI |
| `web_tests/` | 23 integration tests for the web interface, separate from `tests/` |
| `DEPLOY.md`, `render.yaml` | The mock-only public demo on Render (https://productlens-ai-demo.onrender.com/) |

## What ran and what did not (as of 2026-12-20)
**Web interface (added after the evaluation, by Claude Code, 2026-12-20):** 23 integration tests pass, and Claude Code walked through the whole journey in a browser in mock mode. Aditya deployed the mock-only demo on Render (https://productlens-ai-demo.onrender.com/), and Claude Code checked it on the live site. No live run has gone through the interface. See [evidence/web-interface-2026-12-20.md](evidence/web-interface-2026-12-20.md).

**Stranger run (2026-12-20):** an outside tester cloned the repository on Linux (Python 3.12), passed the 67 backend
tests and the web tests, ran S01 through both gates and checked the export. What they hit and what changed:
[STRANGER-RUN.md](STRANGER-RUN.md).

**Ran (by Claude Code, during development):**
- **67 tests, all passing** (`python3 -m unittest discover -s tests -t .`):
  - **50 contract tests**, T01–T50 in [`tests/test_contract.py`](tests/test_contract.py), one or more per line of
    Aditya's test list in [CONTRACT.md](CONTRACT.md). Aditya's test list was signed before any code was written;
    Claude Code wrote the test code during implementation ([sequencing evidence](evidence/audit/contract-sequencing.md));
  - **3 regression tests** in [`tests/test_evaluation.py`](tests/test_evaluation.py), added after Claude Code found that
    the scoring step accepted an empty grading sheet (2026-12-17);
  - **3 caveat tests** in [`tests/test_caveats.py`](tests/test_caveats.py), added after Aditya's corpus decisions
    (2026-12-19). They check that a source's caveat reaches the agents, Gate 1 and the export, and that changing a caveat
    voids an approval;
  - **8 number-check tests** in [`tests/test_number_words.py`](tests/test_number_words.py), added after Aditya's corpus
    approval (2026-12-19): "Sixty-three percent" and "63%" match, a wrong number is caught in digits or words, A and C
    use the same check, and the planted F3/F9 claims keep their failure mechanisms;
  - **3 attribution tests** in [`tests/test_attribution.py`](tests/test_attribution.py) (2026-12-19): each source's
    credit and licence appear at Gate 1 and beside excerpts in both exports, changing them voids an approval, and the
    model never receives them;
- the mutation check (all 12 wrong versions caught, after an unmutated control copy passes);
- the corpus verifier (44 sources after the 2026-12-19 terms review, 0 failures; it also checks licences, terms verdicts, blocked hosts and the freeze record; see `corpus/CORPUS-REVIEW.md` and `corpus/FREEZE.json`);
- mock end-to-end runs;
- 7 one-off live Haiku calls to check the adapter and the prompt formats on S01, a development scenario (`evidence/`).

- **the live F9 controlled failure** (run by Aditya, 2026-12-20 UTC, `r-20261220-040001-abda`): the planted claim
  K9 passed the quote and number checks, the evaluator flagged it **critical**, the revision rewrote it as non-causal
  context, and the rewritten claim passed the checks and re-evaluation. Aditya approved both gates; he did not
  independently detect K9, which was already corrected at Gate 2. 9 calls, 93.5 s, $0.0172. An earlier attempt
  (`r-20261220-035852-73a8`) was interrupted with Ctrl+C after 5 calls and is kept as an interrupted run, not a result.
  See [evidence/live-f9-2026-12-20.md](evidence/live-f9-2026-12-20.md).

- **the live F3 controlled failure** (run by Aditya, 2026-12-20 UTC, `r-20261220-041452-ce50`): the number check
  downgraded the planted claim (`number_not_in_quote:35%`), the evaluator also flagged it critical, and the revision
  removed it. Aditya approved both gates; he did not independently detect it. 9 calls, 92.4 s, $0.0165. F9 and F3
  compared: [evidence/controlled-failures.md](evidence/controlled-failures.md).

- **the live planted-failure suite** (run by Aditya, 2026-12-20 UTC; 4 code-written development drafts, each with 9
  planted faults plus a clean control; one Haiku evaluator call each). Code detected 24/36 (66.7%): F1–F4, F7 and F8
  at 4/4, and F5, F6 and F9 at 0/4, as designed. The evaluator detected 36/36. Claude Code (not a person) read each
  finding and checked its wording, to confirm it named the planted fault and not some other problem in the same draft.
  The evaluator prompt names the F9 and F6 patterns and the plants are templated, so this measures recognition of
  known patterns (audit finding 8). Combined: 36/36.
  False alarms: 0/4 for code and 0/4 for the evaluator (no critical issue), though the evaluator raised 18
  non-blocking issues on the clean drafts. F8's label change was prevented by code, not just flagged. The §10
  thresholds that apply to the suite were met. 40 calls, $0.1057, 17 min 58 s. Limits: small sample, synthetic
  faults, one model family, one run, and for code faults the evaluator partly relied on the code's flags. See
  [evidence/live-suite-2026-12-20.md](evidence/live-suite-2026-12-20.md).

- **the development A vs C runs** (run by Aditya, 2026-12-20 UTC; S01, S02, S03, S05, S07, S08; one batch Gate 1
  approval bound to sha256 `9fd1a91f…`). All 12 runs finished in a recorded state: 6 A, and 6 C, of which 5 reached
  Gate 2 and 1 stopped as `partial` on an unresolved critical issue after the revision limit (the stop rule working).
  63 calls, $0.1505. No fabricated quote reached a C brief, and no budget was exhausted. No blocking problem was found.
  Two non-blocking limits were recorded: digits in document identifiers are read as statistics (2 accurate claims
  downgraded), and claim ids are reused across sections. Quality comparisons wait for blind grading. See
  [evidence/ab-development-2026-12-20.md](evidence/ab-development-2026-12-20.md) (blind-safe summary).

- **the held-out A vs C runs** (run by Aditya, 2026-12-20 UTC; S04, S06, S09, S10; batch Gate 1 approval bound to
  sha256 `3fde330c…`; prompt, configuration and corpus freezes verified before and after). All 8 runs were recorded:
  4 A completed; of the 4 C runs, 2 reached Gate 2 and 2 stopped `partial`. 40 calls, $0.0969, within every budget.
  No fabricated quote reached a C brief. Across both splits, 3 of 10 C runs stopped `partial`, each on a blocking
  issue first raised after the one allowed revision. Recorded limitation: years and document numbers in a claim are
  read as statistics (5 accurate claims downgraded across both splits). See
  [evidence/ab-held-out-2026-12-20.md](evidence/ab-held-out-2026-12-20.md) (blind-safe).

- **blind-graded A vs C results** (graded by Aditya; key committed only after the grades, the failure cases and the
  analysis script, so the grading and the analysis were fixed before anyone saw the key). All 20: unsupported claims presented as supported
  A 2, C 1 (50% reduction, but that is **one claim**; held out 1 vs 1 = 0%); useful supported claims A 40, C 38
  (held-out retention 94.1%); actionability A 3.2, C 3.5 (**bar 4.0: not met**); risk relevance A 4.4, C 4.6;
  reference-fact coverage A 93.2%, C 88.6% (C at or above 80% in 6 of 10 scenarios). C cost 5.4× and used 9.3× the calls;
  3 of 10 C runs stopped `partial`. No safety-relevant event occurred live; the safety controls rest on offline
  contract tests. By rate rather than count, the unsupported-claim reduction is 71% overall and 38% held out, but
  still one or two claims (audit addendum). By the plan's own rule, the extra complexity is
  not justified for research quality under these conditions. Five held-out failure cases (3 from A, 2 from C) have
  root causes in [eval/FAILURE-CASES.md](eval/FAILURE-CASES.md). See
  [evidence/evaluation-results-2026-12-20.md](evidence/evaluation-results-2026-12-20.md).

- **prompts and configuration frozen** (2026-12-20, before any held-out run): `eval/PROMPT-CONFIG-FREEZE.json`, checked
  with `shasum -a 256 -c eval/PROMPT-CONFIG-FREEZE.sha256`; tag `prompts-config-freeze-2026-12-20`.

Outstanding work is tracked in [SUBMISSION-CHECKLIST.md](SUBMISSION-CHECKLIST.md).

**Done on 2026-12-20:** the stranger run ([STRANGER-RUN.md](STRANGER-RUN.md)) and the demo recording (details at the top of
this README). What remains is listed in [SUBMISSION-CHECKLIST.md](SUBMISSION-CHECKLIST.md).

## Limits (from [packet/plan.md](packet/plan.md) §11)
- **Small sample:** ten synthetic scenarios, one model, one run per approach and one grader can't establish general
  reliability or real product impact.
- **"Supported" has a narrow meaning:** the quote and its numbers were found in the source. It does not mean the
  conclusion is right. That is the job of the evaluator and the human at Gate 2, and both can miss things.

## Independent audit (2026-12-20)
A fresh Claude reviewer, without Aditya's predictions, audited the repository and reported 18 findings. Aditya judged all of them genuine or partially genuine.
- **Report:** [evidence/audit/reviewer-report.md](evidence/audit/reviewer-report.md), verbatim.
- **Judgements:** [packet/audit-note.md](packet/audit-note.md).
- **Code defects:** moved to [ROADMAP.md](ROADMAP.md), because the evaluated code is frozen.
- **Documentation corrections:** listed in [evidence/audit/corrections-2026-12-20.md](evidence/audit/corrections-2026-12-20.md).

The most important limits it found:
- **A forged label is possible:** a claim containing a line break can show a fake "[supported]" line at Gate 2 and in the export. This was shown with the mock model and never seen live.
- **Off-schema evaluator answers pass:** an evaluator issue with an unexpected severity is dropped silently and the run passes.
- **Gate 2 does not cover the whole export:** the hash does not cover the exported sources and caveats.
- **Approvals do not prove review:** they record a hash-matched decision, not how closely the content was read.
- **Grading was only partly blind:** brief length reveals the approach, and grading was AI-assisted.
- **Malformed model output can crash a run:** the run is left stuck in `running`.

## Known limitations found during the build (2026-12-19)
- **Percentage versus percentage point:** the number check reads "percentage points" as "%", so "2 percentage points"
  and "2%" compare equal. A claim that confuses the two can pass the number check. Only the evaluator or Gate 2 would
  catch it. Recorded, not fixed (Aditya: scope closed).
- **What the controlled failure tests:** the planted F9 (and F3) claim is injected by code into the risk section after
  the risk agent writes its draft. The run tests the quote and number checks, the evaluator and the human at Gate 2. It
  does not test whether the research agent would produce such a misleading claim on its own. See
  [eval/PLANTED-FIXTURES.md](eval/PLANTED-FIXTURES.md).
- **Thin evidence in some scenarios:** after the terms review, several scenarios have partial evidence. For example,
  no permitted checkout-abandonment rate (S01) and no international-student count (S05). A good brief has to label
  such claims as hypotheses. See [corpus/CORPUS-REVIEW.md](corpus/CORPUS-REVIEW.md).
- **Old commits on GitHub:** the 2026-12-19 history rewrite removed prohibited excerpts from every branch and tag.
  GitHub still serves the old commits by direct hash until GitHub Support purges them. See
  [evidence/history-remediation-record.md](evidence/history-remediation-record.md).
- **No progress output, and Ctrl+C not recorded:** the CLI prints nothing while a model call runs (waits of up to
  ~21 s in the live F9 run), so the terminal can look stuck. Ctrl+C is not caught, so an interrupted run stays marked
  `running` and the cost of the call in flight is not recorded. Found in the live F9 run; recorded, not fixed.
- **Claim ids can collide across sections:** in the live F3 run the revised risk section reused C1–C5, the customer
  section's ids. Schema checks run per section, so this is not caught. Recorded, not fixed.
- **Evaluator variability:** in both live controlled-failure runs, the second evaluation raised major issues the first
  did not. A single evaluator pass is not a stable measure.
