# Final project: H-1B LCA employer match agent

**Author:** Swathi Baba Eswarappa (INFO 7375, Fall 2026)

## 1. What this is

An agent that takes an employer name and a job posting title, searches a frozen
extract of the U.S. Department of Labor FY2026 LCA disclosure data, asks Claude
(through `claude -p`, with tools disabled) whether one of the candidate legal
employers is the same employer with Certified filings for a relevant occupation,
and then checks the cited filings independently in Python. Uncertain or failed
results go to a persistent human-review queue, where the owner can APPROVE,
REFUSE or DEFER each proposal with a receipt bound to its SHA-256 fingerprint.

Honest limit: historical LCA filings do not establish that an employer sponsors
visas today, that a job is open, or that any person is eligible for a visa. An
approval only accepts the reviewed evidence for local use.

## Changes since the October pitch

My October pitch film proposed "Cite or Refuse," a tax assistant for nonresident students that would provide answers supported by official IRS documents and refuse when sufficient evidence was unavailable. The pitch film received 49/50, but the proposed system was still at the planning stage when I changed direction.

In November, following a suggestion from the TA, I decided to build on my job-search agent instead of developing a separate tax assistant. This allowed me to reuse the work I had completed throughout the course and focus on implementing and evaluating one additional capability.

I built a supervised employer-matching agent that investigates historical sponsorship-related filing evidence using public DOL LCA disclosure data. The system retrieves filing evidence, performs independent checks and includes a human review gate.

I reused parts of the JS4 permission policy, memory and formatting code and adapted the JS5 human gate, as documented in agent/PROVENANCE.md. I also carried forward the evaluation practices from my earlier assignments, including manually labelled reference cases, held-out evaluation and explicit failure cases.

During implementation, I narrowed the scope further. Instead of committing real DOL filing records, I kept the extract private and provided SEEDED synthetic fixtures for reproducibility. Occupational relevance remains outside the independent checker's responsibilities, and historical filings do not establish current sponsorship availability.

Although the application changed, the original principle of using evidence and refusing unsupported conclusions remained central to my project. My final decision is NARROW, as explained in TRANSFER-REFLECTION.md.

## Demo recording

- Link: https://drive.google.com/file/d/1g-zM3_apMU3zYD-s19VOHzZ6WZLaD_nd/view?usp=sharing
- Filename: `BabaEswarappa_Swathi_INFO7375_FinalProjectDemo.mp4`
- SHA-256: `8f6775bb5e76639ee771169f60e50ce1856eb7da3b92eeda0cef0d8ae7f4d961`
- Length and format: 3:45.79, 3840x2160, 24 fps

The video was made with Brutalist (Manim) and the Kokoro synthetic voice
`af_heart`, reading my first-person script. The narration and beat sheet were
drafted with Claude Chat and approved by me; Claude Code rendered the video. The
terminal panels are real captured output (2026-12-17 and 2026-12-18). All
employer examples in the video are SEEDED synthetic data. The MP4 is kept out of
GitHub, as the brief requires.

## Where each agentic element lives

Every element is enforced in Python code, not by instructions to the model.

| Element | File | Function(s) | What enforces it |
|---|---|---|---|
| Loop: Observe, Retrieve, Decide, Check, Record, Stop | `agent/loop.py` | `run`, `_Run.execute`, `_Run.process`, `_Run.finish` | `_Run.process` runs one employer: `policy.start_employer`, `retrieve.retrieve`, `model.decide`, `checks.check_result`, then writes sealed `evidence/<id>.json` (and `review/<id>.json` if referred) with `_write_new`. `_Run.execute` has four exits: `validation_failure` (setup or policy/check error), `paused` (owner's `PAUSE` file), `budget_exhausted` (`BudgetExceeded`/`RunTimeExceeded`) and `all_processed`. |
| Budget | `agent/policy.py` | `PLAN_LIMITS`, `Policy.start_employer`, `Policy.authorize_tool_call`, `Policy.authorize_model_call` | Every employer, retrieval call and model call is counted before it happens; going over a per-employer or per-run limit, or over `runtime_seconds`, raises `BudgetExceeded` or `RunTimeExceeded`, which stops the run. |
| Tools and permission policy | `agent/retrieve.py`, `agent/policy.py`, `agent/model.py` | `retrieve.retrieve`, `Policy.check_read`, `Policy.check_write`, `Policy.check_run_dir`, `Policy.verify_sha256`; `model.NetworkGuard`, `model.LiveSource` | The only tool is a read-only search of the slim file (`retrieve.retrieve`, each call authorized by the budget). Reads must be on the allow-list, writes must stay inside `runs/<run_id>/{state,evidence,review,receipts,logs}` with no symbolic links, and existing evidence is never overwritten. In replay, `NetworkGuard` blocks sockets and subprocesses; in live mode, `LiveSource` runs `claude -p` with tools disabled and checks every call's isolation (`_isolation_problems`). |
| State | `agent/state.py` | `RunState.initialize`, `RunState.read`, `RunState.commit` | Versioned `state/run-state.json` with a file lock and compare-and-swap writes; `state/history.jsonl` records every version. Pause and resume continue from this state with the budget counters preserved. |
| Stop condition | `agent/loop.py` | `STOP_REASONS`, `_Run.execute`, `_Run.finish` | The run stops only for one of the four `STOP_REASONS`, decided by the code, never because the model said it was done. `_Run.finish` runs the end-of-run duplicate check (`checks.check_run`), writes `logs/conflicts.json` and `logs/stop.json`, and adds review proposals for blocked inputs. |
| Independent checker | `agent/checks.py` | `load_dataset`, `check_result`, `check_run` | Reads the slim file itself (it does not import the matcher) and confirms each cited case exists, was sent to the model, is Certified for a match and, for SEEDED inputs, belongs to the expected entity; flags duplicate attributions and "no match" on truncated evidence. A failed check makes the pre-gate result ambiguous and refers it. It does not judge occupation (PLAN.md 9.4). |
| Human gate | `agent/gate.py`, `agent/review_cli.py` | `gate.record_decision`, `gate.authorized_for_use`, `review_cli.review` | `review_cli.review` shows the proposal and asks for a decision, a reason and the full fingerprint. `record_decision` saves a receipt only for the owner role with a matching fingerprint and a reason, and refuses APPROVE on a failed check. `authorized_for_use` releases a result only with an intact APPROVE receipt for that exact proposal and no end-of-run conflict block; the loop itself never makes a gate decision. |

## 2. Requirements

- macOS (the run state uses `fcntl` file locks; Windows is not supported)
- Python 3.9 or newer, **standard library only** (no `pip install`); verified with
  Python 3.9.6 (`/usr/bin/python3` on macOS) and Python 3.12.2
- git 2.25 or newer (for sparse checkout); check with `git --version`

You do **not** need the Claude CLI, an API key, network access during the demo,
or any of the author's private data for sections 4 to 6.

## 3. Get the code

The course repository is large (about 5 GB). Clone only this project folder:

```bash
git clone --depth 1 --filter=blob:none --sparse --branch final-project-swathi-e \
    https://github.com/BESWATHI/info-7375-prompt-engineering-for-generative-ai.git fp-clone
cd fp-clone
git sparse-checkout set fall-2026/swathi-e/final-project
cd fall-2026/swathi-e/final-project
```

All commands below are run from this `final-project` folder.

## 4. Run the tests

> **Note:** a few `usage: ... error: unrecognized arguments` lines appear while the
> tests run. **These error lines are expected; the run succeeded if it ends with
> `Ran 219 tests` and `OK`.** They come from the test that checks the review CLI
> refuses the options `--role`, `--decision-source` and `--source`.

```bash
python3 -m unittest discover -s tests
```

Expected: `Ran 219 tests` and `OK` in under a second. Run the suite with
`discover` as shown: a test file run by path cannot import the shared
`tests/_support.py`.

## 5. Run the SEEDED replay demo

Run sections 5 and 6 in the same Terminal window: $DEMO only exists in that window.

This runs the whole agent loop on the synthetic fixtures in `fixtures/synthetic/`
(12 SEEDED inputs, 78 synthetic filings, hand-written FIXTURE answers instead of
Claude) and writes the run to a new temporary folder. No model is called and no
network or subprocess access is possible during the run.

The demo runs the current code, which includes the post-freeze change to
`agent/loop.py` and `agent/gate.py` for audit finding 2
(`evaluation/POST-FREEZE-CHANGES.md`). For this demo the output is the same as
with the frozen code (`0ff90d73`): both inputs in its conflict already have review
proposals.

```bash
DEMO=$(mktemp -d)
echo "Demo folder: $DEMO"
python3 - "$DEMO" <<'EOF'
import json, pathlib, sys
from agent import loop
F = pathlib.Path("fixtures/synthetic")
m = json.loads((F / "manifest.json").read_text())
summary = loop.run({
    "run_id": "DEMO-1", "runs_root": sys.argv[1], "mode": "replay",
    "inputs_path": str(F / "inputs.csv"), "inputs_sha256": m["inputs_sha256"],
    "slim_path": str(F / "slim_synthetic.csv"), "slim_sha256": m["slim_sha256"],
    "responses_dir": str(F / "responses"), "responses_manifest_sha256": m["responses_manifest_sha256"],
    "seeded_expectations_path": str(F / "seeded_expectations.json"),
    "seeded_expectations_sha256": m["seeded_expectations_sha256"],
})
print(json.dumps({k: summary[k] for k in ("stop_reason", "processed", "referred", "blocked", "conflicts")}, indent=2))
EOF
```

If the Terminal window was closed, set the variable again with the printed path,
`DEMO=<that path>`, before running section 6.

Expected output (shortened):

```text
"stop_reason": "all_processed",
"processed": ["001", ..., "012"],
"referred":  ["002", "003", "004", "005", "007", "009", "011", "012"],
"blocked":   ["002", "003"],
"conflicts": [{"case_number": "SYN-NSG-0001", "input_ids": ["002", "003"]}]
```

Eight inputs are referred to the human-review queue: six because the independent
check failed (002 wrong legal entity, 003 duplicate citation, 004 withdrawn filing
used as evidence, 005 invented case number, 007 another company's filing, 012
"no match" on truncated evidence), 009 because the answer was ambiguous, and 011
because both answers were invalid. Input 006 (an occupation mismatch) is
deliberately **not** caught: the checker cannot judge occupation (see
`evaluation/FAILURE-CASES.md`). The run folder `$DEMO/DEMO-1/` contains
`evidence/` (one sealed record per input), `review/` (one proposal per referral),
`logs/` (`conflicts.json`, `stop.json`), `state/` and `receipts/`.

## 6. Review a proposal

**Reviewing one proposal, DEMO-1-002, is enough.** You do not need to review the
other seven.

The three decisions, in plain words:

- **APPROVE**: "I checked this evidence and accept it." It is only possible when the
  independent check passed, so it is refused for DEMO-1-002.
- **REFUSE**: "This proposal is wrong; do not use it." The proposal leaves the
  pending queue.
- **DEFER**: "I cannot decide yet." The decision is recorded, but the proposal stays
  pending for a later review.

List the queue:

```bash
python3 -m agent.review_cli --run-dir "$DEMO/DEMO-1"
```

You see `8 pending proposal(s)`, one line each, for example
`DEMO-1-002  Northstar Analytics Inc. | Data Analyst | ambiguous | check_failed: SEEDED_UNEXPECTED_ENTITY`.

Review one proposal:

```bash
python3 -m agent.review_cli --run-dir "$DEMO/DEMO-1" --proposal DEMO-1-002
```

The screen shows the whole proposal: employer, posting title, classification,
candidate legal employers, filing counts, the cited filing, `Independent
validation: FAILED; SEEDED_UNEXPECTED_ENTITY ...`, the uncertainty, the intended
action and the full 64-character `Proposal fingerprint (SHA-256)`. The fingerprint
is different on every demo run. Then you are asked three things:

1. `Decision (APPROVE, REFUSE or DEFER; blank to skip):` type `REFUSE` or `DEFER`
   (a blank line records nothing)
2. `Reason:` type your reason (it cannot be empty). Do not put quotation marks
   around it: the reason is saved exactly as typed, quotation marks included.
   Example reasons:
   - REFUSE: `The cited filing belongs to a different legal entity than the employer in the posting.`
   - DEFER: `I need to check which Northstar company posted this job before deciding.`
3. `Type the full proposal fingerprint (SHA-256) to confirm:` copy the fingerprint
   shown above it

Why the full fingerprint: it binds your decision to the exact version of the
proposal that was loaded and shown on the screen. The receipt stores that
fingerprint, so a decision never applies to a different or later-changed version
of the proposal. A mistyped fingerprint is rejected and no decision receipt is
saved (the rejected attempt is logged in `logs/gate-errors.jsonl`).

What happens after you confirm: a receipt is saved in `$DEMO/DEMO-1/receipts/` and
the command prints
`Recorded REFUSE for DEMO-1-002 at <UTC time>; status refused; receipt <id>.`
REFUSE ends the proposal: it no longer appears in the pending list. DEFER also saves
a receipt, but keeps the proposal pending, so it still appears in the list. The
receipt records you as the owner with `decision_source: "human"`, so make the
decision yourself rather than piping input into the command.

If you type `APPROVE` for DEMO-1-002, it is refused with
`Rejected: validation_failed: a failed independent check cannot be approved` and
`No decision recorded.`: a human cannot override a failed independent check
(packet/GATES.md, G9). The rejected attempt is logged in
`$DEMO/DEMO-1/logs/gate-errors.jsonl`.

For a proposal blocked by an end-of-run conflict whose independent check passed,
an APPROVE may print `status approved`, but the proposal is never authorized for
use (reason `duplicate_conflict`; see `evaluation/POST-FREEZE-CHANGES.md`).

## 7. What you cannot run without the author's private data and the Claude CLI

- **Live mode** (`mode: "live"`) calls `claude -p` and needs Claude Code CLI
  version 2.1.308, the owner's explicit `--live` flag and the PASS pre-flight
  isolation record (`tools/preflight_isolation.py`, run 20261217T031005Z), which
  stays outside the repository. Without them the loop refuses live mode before
  creating anything.
- **The real development and held-out runs** need the slim DOL extract
  (553,859 rows), the selection files `dev.csv` and `heldout.csv` and the reference
  labels. These are kept outside the repository (packet/DATA-BOUNDARY.md section
  8): the extract is labelled personal because employer names can be people's
  names, the selection files stay outside during development and evaluation, and
  the labels are private. `config/manifest.json` records their SHA-256 values, and the real runs
  refuse any file that does not match.
- **Rebuilding the extract** (`tools/build_slim.py`) needs the four raw DOL Excel
  files, which must be downloaded by hand from dol.gov; **splitting the labels**
  (`tools/split_labels.py`) needs the frozen `LABELS.csv`.

## 8. Where the evidence is

> **Note:** the SMOKE-LIVE-20261217T214845Z, DEV-1, HELDOUT-1, FAILCASES-1 and
> RECOVERY-1 results were produced with the frozen code (`0ff90d73`, `evaluation/IMPLEMENTATION-FREEZE.md`).
> `agent/loop.py` and `agent/gate.py` changed afterwards for audit finding 2
> (`evaluation/POST-FREEZE-CHANGES.md`).

| File | What it records |
|---|---|
| `packet/BRIEF.md`, `packet/PREMORTEM.md`, `PREDICTIONS.md` | the brief, the predicted failure and the predictions with their recorded outcomes |
| `packet/PLAN.md` | the plan, build decisions (section 8), test clarifications (9) and scoring rules (10, 11) |
| `packet/ACTION-SURFACE.md`, `packet/GATES.md`, `packet/DATA-BOUNDARY.md` | what the agent may read, write and send; the gate contract; the data boundary |
| `evaluation/SELECTION-RULE.md`, `evaluation/SPLIT-FREEZE.md` | how the 60 employers were chosen and split 20/40, with hashes |
| `evaluation/LABELLING-GUIDE.md`, `evaluation/LABEL-FREEZE.md`, `evaluation/LABEL-SPLIT.md` | how labels were made, frozen and split (hashes only, no rows) |
| `evaluation/DEV-1-RESULTS.md`, `evaluation/IMPLEMENTATION-FREEZE.md` | development results, the no-tuning decision and the frozen code hashes |
| `evaluation/HELDOUT-1-RESULTS.md` | the single held-out run: scores and the 3x3 comparison |
| `evaluation/GATE-DECISIONS.md` | the owner's real-clock APPROVE, DEFER and REFUSE receipts |
| `evaluation/FAILURE-CASES.md` | the five failure cases and the controlled failure with recovery |
| `evaluation/SMOKE-LIVE-RESULTS.md` | the first live run (synthetic inputs, 5 model calls) |
| `evaluation/raw/` | byte-identical raw run folders of the synthetic runs FAILCASES-1, RECOVERY-1 and SMOKE-LIVE-20261217T214845Z (real-data runs not included) |
| `evaluation/POST-FREEZE-CHANGES.md` | code changed after the freeze (audit finding 2), with old and new hashes |
| `STRANGER-RUN.md` | the fresh-clone run by an outside participant and the README changes it led to |
| `SOURCES.md` | data sources, licenses, reused code and AI assistance |
| `ARTIFACT.md` | what the artifact is, its inputs and outputs, an example, correct use of the human gate, what it must not be used for, and where it is |
| `EVIDENCE.md` | the project's claims with their evidence and denominators, what the evidence does not show, and the held-out error analysis |
| `AUDIT-NOTE.md` | the independent audit and re-audit findings, the actions taken, and the Gap Account (section 2) |
| `FRICTIONAL.md` | the Frictional log: dated corrections, decisions and lessons learned |
| `TRANSFER-REFLECTION.md` | the transfer reflection, the final NARROW decision with sign-off (section 5) and staying in the driver's seat (section 6) |
| `agent/PROVENANCE.md` | which code was copied from earlier assignments and what changed |
| `fixtures/synthetic/README.md`, `fixtures/synthetic-recovery/README.md`, `evaluation/fixtures/README.md` | the SEEDED test data |
| `README.md` section "Demo recording" | the demo video link, filename, SHA-256 and how it was made (the MP4 itself is not in the repository) |
