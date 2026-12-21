# Artifact: ProductLens AI

Aditya Hasija · packet document 8 of 10 · links: [brief](brief.md), [evidence](evidence.md), [README](../README.md), [roadmap](../ROADMAP.md)

> **Provenance:** drafted by Claude Code on 2026-12-20; Aditya to check. Claude Code ran every command in the offline section in a throwaway clone of commit 93955fb (2026-12-20T17:36Z), and the output shown is what it printed. Function names were checked against the code.

## What it is
ProductLens is a command-line tool, written in Python using only the standard library. A product manager gives it a feature for an existing product and a goal, and it produces an evidence-checked research brief. The brief has three sections (market, customer, risk) and proposed experiments.

The key steps:
- **Gate 1:** before any research, a human approves the research plan and the exact sources.
- **Code-based labels:** code, not the model, decides which claims count as *supported*. The quote must appear word for word in the source, and every number in the claim must appear in that quote.
- **Evaluator and revision:** an evaluator agent reviews the findings, and each failing section gets at most one revision.
- **Gate 2:** a human approves the finished brief before it is exported.

It never makes the build/no-build decision.

It comes with:
- 10 synthetic scenarios (S01–S10);
- a frozen corpus of 44 public excerpts of at most 25 words each;
- a mock model for offline use;
- a live adapter that calls `claude -p --model haiku`.

## Run it from a fresh clone (offline, no account)
Needs Python 3.11 or later (tested on 3.13.3).

```bash
git clone https://github.com/AdityaHasija37/ProductLensAI.git
```
```bash
cd ProductLensAI
```
```bash
python3 -m unittest discover -s tests -t .
```
Observed: `Ran 67 tests in 0.849s` and `OK`.

**Interactive run:**
```bash
python3 -m productlens run S01
```
At each gate, type `a`, `r` or `d` (approve, refuse or defer), then your name. A reason is required when you refuse, and when you approve Gate 2 with open issues.

**Non-interactive run** (what Claude Code ran):
```bash
python3 -m productlens run S01 --no-prompt
```
Observed: `run r-20261220-173646-a491: PAUSED_GATE1 (waiting for a human decision at Gate 1)`, `budget used: 0 calls · 0s · $0.0000`.

The gate text is in `runs/<run-id>/gate1.txt`, and its last line is `sha256 <hash>`. To approve, quote that hash:
```bash
python3 -m productlens gate <run-id> --gate 1 --decision approve --operator <your name> --seen <sha256 from gate1.txt> --reason "<why>"
```
Observed: `PAUSED_GATE2`, `budget used: 7 calls · 0s · $0.0000`. Then, quoting the last line of `runs/<run-id>/gate2.txt`:
```bash
python3 -m productlens gate <run-id> --gate 2 --decision approve --operator <your name> --seen <sha256 from gate2.txt> --reason "<why>"
```
Observed: `SUCCEEDED (all checks passed and both gates approved)`, `brief: out/<run-id>/brief.md and brief.html`.
```bash
python3 -m productlens verify <run-id>
```
Observed: `export matches the Gate 2 approval`.

**Other commands:**
- `python3 -m productlens status <run-id>`: state, budget and steps done.
- `python3 -m productlens resume <run-id>`: continue a paused run.
- `python3 -m productlens scenarios`: list S01–S10.

Every mock output is stamped **MOCK: not a model output**.

## Live mode (optional)
Needs the Claude Code CLI, installed and signed in.
```bash
python3 -m productlens run S01 --model claude-cli
```
Before anything is sent, the tool shows:
- what data will leave the machine;
- the per-run budget: 12 calls, 600 s active time, $1 reported cost.

You must type `yes` and your name.

The adapter (`ClaudeCLIModel.argv` in `productlens/models.py`) runs `claude --print --model haiku --system-prompt … --output-format json --tools "" --no-session-persistence`.

`--plant F9` or `--plant F3` adds one labelled planted error, which makes the run seeded.

## Evaluation commands (they overwrite committed results)
| Command | What it does |
|---|---|
| `python3 -m productlens.evaluation suite [--model claude-cli]` | Planted faults F1–F9 plus clean drafts. Overwrites `eval/results/suite-*.json` |
| `python3 -m productlens.evaluation ab --split development\|held_out` | A (one prompt) against C (the full workflow), live |
| `python3 -m productlens.evaluation blind` | Makes randomly labelled briefs. **Overwrites the committed `eval/blind/grades.csv` and key** |
| `python3 -m productlens.evaluation score` | Unblinds and scores; refuses unless every brief is graded |
| `python3 eval/analyze_results.py` | Pre-registered analysis; writes `eval/results/analysis.json` |
| `python3 tools/mutation_check.py` | 12 deliberately wrong versions of the code; observed `12/12 wrong versions caught` |
| `python3 corpus/verify_corpus.py` | Corpus and freeze check; observed `10 scenarios, 44 sources, 0 failures` |

Run these in a separate clone, or restore afterwards with `git checkout -- eval/`. Claude Code ran the mock `suite` in its throwaway clone. It changed only `eval/results/suite-mock.json`, and only the timestamp in it.

## Where the agentic parts live
| Requirement | File and function | What it does |
|---|---|---|
| Loop | [`loop.py`](../productlens/loop.py) `Run._drive` | intake → Gate 1 → agents (market, customer, risk) → `evaluate` → `revise` (at most once) → re-evaluate → `assemble` → Gate 2 → `export`. Each step is recorded in `steps_done` and `runs/<id>/events.jsonl` |
| Exits and budget | [`budget.py`](../productlens/budget.py) `Budget.before_call`, `record_call`; `loop.py` `Run.call` | Checked before every call. Exhausted → `partial.md`, never an export. `Ledger` enforces the $15 evaluation-wide cap, in evaluation commands only |
| Tools and permission policy | [`policy.py`](../productlens/policy.py) `Policy.authorize_tool`, `authorize_source`, `handle_tool_request` | Agents may call only `list_sources` and `read_source`, and only for sources approved at Gate 1. Two refusals, or one serious violation, stop the run |
| Evidence checks | [`checks.py`](../productlens/checks.py) `check_claim`, `apply_evidence_checks`, `validate_section` | Quote substring and numbers in the quote; spelled-out percentages converted; downgrades recorded |
| State | [`state.py`](../productlens/state.py) `RunStore` (`lock`, `save`, `load`) | `runs/<id>/state.json`. Resume skips finished steps. A lock stops two processes driving one run. Missing or corrupt state is an error, never a fresh start |
| Stop condition | `loop.py` `success_problems` | Success only if: sections complete, every supported claim verified, no open critical issue, the evaluator ran, both gates approved, and the brief exported. Unresolved critical issues after the one revision → `partial` |
| Human gates | [`gates.py`](../productlens/gates.py) `render_gate1`, `render_gate2`, `gate_hash`, `decide`, `approval_problem` | The decision is bound to the sha256 of the gate text. A changed content hash or an approval older than 24 h voids it |
| Export | `loop.py` `Run.export`; [`report.py`](../productlens/report.py) `render_markdown`, `render_html`, `verify_export` | Re-checks the Gate 2 approval before writing `out/<id>/brief.json`, `brief.md` and `brief.html` |

## What an exported brief looks like
These are preserved copies of the two live seeded runs that Aditya approved at both gates:
- **F9:** [`evidence/live-runs/r-20261220-040001-abda/export/brief.md`](../evidence/live-runs/r-20261220-040001-abda/export/brief.md), with `brief.html` and `brief.json` beside it. The logs are in `log/` (`events.jsonl`, `state.json`, `gate1.txt`, `gate2.txt`).
- **F3:** [`evidence/live-runs/r-20261220-041452-ce50/`](../evidence/live-runs/r-20261220-041452-ce50/).

Checksums for both are in [`evidence/live-runs/SHA256SUMS`](../evidence/live-runs/SHA256SUMS).

Each brief contains:
- a header with the Gate 2 approval time, run id, mode, model and approved sha256;
- a summary (finding counts, top risks, the experiment to run first);
- market, customer and risk findings, each labelled `[supported]` with its quote and source id, or labelled `[hypothesis]` or `[unknown]`;
- a scored risk list and experiments;
- a closing line that the decision stays with the PM;
- a sources section with excerpts, caveats, credits and licences.

## Web interface (added 2026-12-20, after the evaluation)
Added by Claude Code at Aditya's request, after the evaluation and the independent audit. **The evaluation results do not cover it.**

From the project folder:
```bash
python3 -m productlens_web
```
Then open http://127.0.0.1:8765/. It is mock-only unless started with `--allow-live`.

**Hosted, mock only:** https://productlens-ai-demo.onrender.com/. Aditya deployed it on Render on 2026-12-20; Claude Code checked it on the live site ([DEPLOY.md](../DEPLOY.md)).

The interface is a separate package, `productlens_web/`, standard library only:
- every run, gate decision and verification goes through the unchanged CLI (`run --no-prompt`, `gate --seen <sha256>`, `verify`), so the same checks, gates, budget and stop conditions apply;
- the page reads only the files the backend writes;
- the gate screens show the exact gate text that the hash covers.

Between model calls, the page shows progress from `events.jsonl`. The CLI itself still prints nothing during a call.

Integration tests (23, separate from the 67 backend tests):
```bash
python3 -m unittest discover -s web_tests -t .
```
Observed by Claude Code, 2026-12-20: `Ran 23 tests`, `OK`.

**Not checked:**
- no live run through the interface;
- not yet used by Aditya or by a stranger.

Details: [evidence/web-interface-2026-12-20.md](../evidence/web-interface-2026-12-20.md).

## Known limitations
- **Not fully covered by Gate 2:** the hash does not cover the exported sources and caveats, and caveats are not shown at Gate 2.
- **Forged labels:** a claim containing a line break can forge a "[supported]" line.
- **Off-schema evaluator answers:** an issue with an unexpected severity is dropped silently.
- **Crashes:** malformed model output can leave a run stuck in `running`, and Ctrl+C is not recorded.
- **Prompt hashes:** they are not re-checked during a run.
- **Number check:** "percentage points" is read as "%", and years and document numbers are read as statistics.
- **Ids:** claim ids can collide across sections.
- **No progress output** while a model call runs.

Proposed fixes, none of them made yet because the evaluated code is frozen: [ROADMAP.md](../ROADMAP.md). Audit findings: [audit note](audit-note.md).
