> **Course export.** Source repository: https://github.com/rithika-sr/agentic-retrieval-lab  
> Commit: `6a49f99c0b7d911d7cd626479c82c4a25a5444fb`  
> Demo recording: `arl-scout-demo.mp4`, 4:53, SHA-256 `e3369184e9ae5ab5c616076c08495b03cf7007eba631a3d4b1780a3a782c2bbe`, at https://drive.google.com/file/d/14eTGGbCVULHOf0yYA1tKjUB2T6hUqz0d/view?usp=sharing (the MP4 is not in this folder)

# Agentic Retrieval Lab: ARL Scout

[![CI](https://github.com/rithika-sr/agentic-retrieval-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/rithika-sr/agentic-retrieval-lab/actions/workflows/ci.yml)

**ARL Scout** is a bounded research agent, built by Rithika Sankar Rajeswari as the INFO 7375 final project.

Given a question, Scout:
1. searches a passage corpus with three retrievers (BM25, dense, hybrid)
2. rewrites its own query once when it misses
3. collects evidence
4. either proposes a short evidence brief or abstains

A Verifier, not the model, decides when the evidence is sufficient. Scout writes nothing until a person approves the exact proposal they saw. The specification is [docs/scout/CONTRACT.md](docs/scout/CONTRACT.md). The ten-document packet is in [docs/scout/packet/](docs/scout/packet/).

**Decision: Narrow.** Scout stays a human-reviewed retrieval prototype, and one-shot retrieval stays the comparison point for general search ([transfer-reflection](docs/scout/packet/transfer-reflection.md)).

## What this is and is not
Built with production-grade engineering practices (CI, typed code, tests, enforced permissions, audit trail). Not production-ready: its own pre-set evaluation was NOT MET; see the decision.

## What changed since the October pitch
The October pitch was a retrieval study, and "agentic" meant agent-written queries. It said no agent loop would be built. The final project adds that loop: Scout. The October–November retrieval study stays below as the evidence base ([contract, section 1](docs/scout/CONTRACT.md)).

## Language and toolchain
Python 3.11 (3.11.18 used), managed with [uv](https://docs.astral.sh/uv/) (0.13.13 used). The versions locked in `uv.lock` and used for every run:

| Package | Version |
|---|---|
| bm25s | 0.3.12 |
| sentence-transformers | 6.1.0 |
| faiss-cpu | 1.15.1 |
| torch | 2.14.1 (`mps` on Apple Silicon, else `cpu`) |
| ir_datasets | 0.6.3 |
| pytest | 9.1.1 |
| ruff | 0.16.10 |
| mypy | 2.5.0 |

Developed on macOS (Apple Silicon).

## Run ARL Scout from a fresh clone (fixture tier: no data, no API key)

> **Before you start (learned from the stranger run, 2026-12-20):** if a conda environment is active (your prompt starts with `(base)`), run `conda deactivate` first. Make sure you are inside the project folder: `ls pyproject.toml` should print `pyproject.toml`. `uv sync` is optional, because `uv run` sets up the environment on first use. If the uv installer warns that `uv` is shadowed by other commands on your PATH, run `source $HOME/.local/bin/env` or open a new terminal.
The fixture tier is 30 synthetic passages and 8 synthetic questions in `fixtures/scout/`. Its `dense_search` is a deterministic hashing stand-in, labelled `dense-standin`, so no model is downloaded. Scout makes no model calls.

1. Install uv if you don't have it: https://docs.astral.sh/uv/getting-started/installation/
2. Clone and install (Python 3.11 is fetched by uv if needed):
   ```bash
   git clone https://github.com/rithika-sr/agentic-retrieval-lab.git
   ```
   ```bash
   cd agentic-retrieval-lab
   ```
   ```bash
   uv sync
   ```
3. Run the tests (expect `343 passed, 4 skipped`; the 4 skipped need the optional mini tier):
   ```bash
   uv run pytest
   ```
4. Run one question and reach the interactive gate:
   ```bash
   uv run scout run --tier fixture --qid fx-q1
   ```
   The trace prints, then `=== Scout proposal ===`, then `Decision [approve/refuse/defer]:`. Type `approve` to write `runs/<run_id>/brief.md`, or `refuse` or `defer` to write nothing.
5. Try the planted-injection question (synthetic). The untrusted-content check quarantines `fx-p12`, and the proposal cites only `fx-p13`:
   ```bash
   uv run scout run --tier fixture --qid fx-q6
   ```
6. Other options:
   - `--policy v2` (Corroborating Scout)
   - `--all` (every fixture question)
   - `--gate auto-defer` (no prompt; the proposal goes to the review queue)
   - `uv run python scripts/controlled_failure.py` (the controlled-failure run)

Every run folder is under `runs/` (gitignored). `uv run python -m arl.scout` still works as an alias, including the earlier flag-only form (`python -m arl.scout --tier fixture --qid fx-q1` means `scout run`).

## The scout commands and the reviewer workflow
| Command | What it does |
|---|---|
| `uv run scout run --tier fixture\|mini --qid <id> [--policy v1\|v2] [--no-untrusted-check] [--gate interactive\|auto-defer]` | Runs one question, then the gate. Writes `runs/<run_id>/report.md` at the end. |
| `uv run scout review [--all \| --limit N] [--include-scripts] [--tier fixture\|mini]` | Lists the review queue, newest first, 20 by default (run id, exit code, cited pids, age, question). A run is pending only while the last decision in its `approvals.jsonl` is a defer. Runs made by `scripts/eval_mini.py` and `scripts/controlled_failure.py` are hidden, with one line saying how many; `--include-scripts` shows them. `--tier` filters by tier. |
| `uv run scout review <run_id>` | Shows the saved proposal through the same gate and decides it. An approval goes through the same dispatcher checks as at the end of a run: a recorded interactive approval, a matching fingerprint, the trace sha256 rechecked, and brief.md as the only target. |
| `uv run scout show <run_id>` | Prints the run's timeline from `trace.jsonl`, `approvals.jsonl` and `gate_trace.jsonl`. |

**Reviewer workflow:**
1. Run questions with `--gate auto-defer`; nothing is written.
2. Later, `scout review` lists what is waiting, newest first. Script runs are hidden, and an approved or refused run leaves the queue. Its `pending_proposal.json` is kept as part of the audit record.
3. `scout review <run_id>`: read every citation, then type `approve`, `refuse` or `defer`.

Rithika's first real use: [review-queue run 20261218T165730Z_fx-q2](evidence/scout/human-gate/review-queue/20261218T165730Z_fx-q2/approvals.jsonl), deferred and then approved through `scout review`. That use led to the queue fixes recorded in [FRICTIONAL](docs/FRICTIONAL.md) (2026-12-18).

If `trace.jsonl` changed after the proposal was saved, the approval is recorded and the write is denied, with a message saying why. If `pending_proposal.json` itself was edited, it is refused before anything is shown.

`report.md` and `gate_proposal.json` are records written by the harness, not through `write_brief`, and neither is a brief. Runs made by `scripts/eval_mini.py` and `scripts/controlled_failure.py` don't write them ([contract, section 12](docs/scout/CONTRACT.md)).

## Optional: the mini tier (MS MARCO, downloads about 1.06 GB)
The mini tier is built from MS MARCO passage dev/small through `ir_datasets`.

**What it downloads and builds:**
- the first build downloads `collectionandqueries.tar.gz`, 1,057,717,952 bytes, into `~/.ir_datasets/`
- the build then streams 8.8M passages (about 4 minutes here) into `data/mini/` (4,009 passages, gitignored)
- the first dense search downloads bge-small (about 134 MB) into the Hugging Face cache

MS MARCO is for non-commercial research use ([data-boundary](docs/scout/packet/data-boundary.md)).

```bash
uv run python scripts/build_mini.py
```
```bash
uv run python scripts/eval_mini.py --split dev --limit 10 --out-dir /tmp/scout_dev_check
```
Held-out and no-answer were run once and are locked: `eval_mini.py` refuses them without `--confirm-rerun --reason`, and any rerun is logged.

## Tests, lint, types and CI
```bash
uv run ruff format . && uv run ruff check . && uv run mypy && uv run pytest
```
On 2026-12-18: 343 passed, 4 skipped; ruff clean; mypy clean on `src/arl/scout` (19 files). The same suite also passed with outbound network connections blocked.

CI (`.github/workflows/ci.yml`, GitHub Actions, ubuntu-latest, Python 3.11, uv) runs on every push and pull request. It runs `uv sync --locked`, the offline tests, `ruff check`, `ruff format --check`, `mypy` and `tools/check_links.py`, with no data and no API key. The badge at the top shows the latest result.

## What ran, and what did not
**Ran (records in `evidence/scout/`):**
- Fixture tier (synthetic):
  - the tests
  - the controlled failure (P1–P6), plus the post-audit path-containment check (PC)
  - three gate runs by Rithika: fx-q1, fx-q6, and the fx-q6 recovery
- Mini tier: v1 and v2 on dev (42 queries); held-out (18) and no-answer (8), each run once at f125edc
- An independent read-only review by `claude -p`, its 12 findings verified, Rithika's verdicts, the fixes, and a dev regression check after the fixes
- Hardening (2026-12-18): CI, mypy, the `scout` CLI with its review queue, and run reports. After these changes, the v1 and v2 dev reruns had 0 differing per-query cells, and the controlled failure P1–P6 and PC held ([hardening regression check](evidence/scout/hardening/regression_check.txt))
- Stranger run (2026-12-20): Sreevarshan Sathiyamurthy, on his own MacBook Pro, from a zip of the repo, following my step-by-step instructions that use the README's commands. He reached the gate twice and found one test that failed outside a git checkout, now fixed ([STRANGER-RUN.md](STRANGER-RUN.md)).
- Demo recording (2026-12-20): arl-scout-demo.mp4, 4:53, SHA-256 e3369184e9ae5ab5c616076c08495b03cf7007eba631a3d4b1780a3a782c2bbe, at https://drive.google.com/file/d/14eTGGbCVULHOf0yYA1tKjUB2T6hUqz0d/view?usp=sharing (the MP4 is not in the repo). Edited from one continuous screen recording: pauses trimmed, played at 1.1x, captions, zoom and title cards added; no run was re-staged. Editing done with Claude (claude.ai chat).

Results: see [evidence](docs/scout/packet/evidence.md). Neither v1 nor v2 met the success rule. Held-out hits were 12/18 for each against hybrid top-3 at 14/18; no-answer abstention was 3/8 and 4/8 against the 0.75 threshold.

**Did not run:**
- `ClaudePolicy`: Scout made zero Claude calls in every committed run.
- The full 200k-subcorpus tier for Scout.
- A held-out rerun after the audit fixes (locked; retrieval unchanged).

## Known warnings
- `uv sync` in a fresh clone (and `uv build`) prints, while building the local `arl` package: ``warning: `build_system.requires = ["uv-build>=0.12.23,<0.13"]` does not contain the current uv version 0.13.13``. The pin in `pyproject.toml` predates uv 0.13. The build and install still succeed, exit 0 ([fresh-clone check](evidence/scout/packet/2026-12-17_fresh_clone_check.txt)). With a newer uv, the version in the message will differ.
- `uv run pytest` reports a few warnings (6 in one run and 5 in another on 2026-12-17), all from `ranx` in `tests/test_metrics.py`: DeprecationWarnings for escape sequences in ranx's `report.py`, and a numba type-safety warning. These come from the earlier retrieval study's metric cross-check, not from Scout.

## The packet
1. [brief](docs/scout/packet/brief.md)
2. [data-boundary](docs/scout/packet/data-boundary.md)
3. [action-surface-map](docs/scout/packet/action-surface-map.md)
4. [plan](docs/scout/packet/plan.md)
5. [gates](docs/scout/packet/gates.md)
6. [pre-mortem](docs/scout/packet/pre-mortem.md)
7. [evidence](docs/scout/packet/evidence.md)
8. [artifact](docs/scout/packet/artifact.md)
9. [audit-note](docs/scout/packet/audit-note.md)
10. [transfer-reflection](docs/scout/packet/transfer-reflection.md)

Also: [STRANGER-RUN.md](STRANGER-RUN.md), [docs/SOURCES.md](docs/SOURCES.md) and [docs/FRICTIONAL.md](docs/FRICTIONAL.md).

Link check:
```bash
uv run python tools/check_links.py
```

## Submission
- Canvas file: `SankarRajeswari_Rithika_INFO7375_FinalProject.zip`
- GitHub folder in the course repository: `fall-2026/rithika-s/final-project/`

## Sign-off — ARL Scout final packet
```text
Checked:      - The gate on three fixture runs (fx-q1; fx-q6; the fx-q6 recovery): what each
                brief cited, and in the recovery that fx-p12 was quarantined and that the
                proposal cited only fx-p13. (Rithika, by hand at the terminal.)
              - Each of the 12 audit findings, judged genuine or false positive. (Rithika,
                on Claude Code's verification and reproductions: FINDINGS.md.)
              - The success rule applied to held-out and no-answer: NOT MET for v1 and v2.
                (Computed by scripts/success_rule.py with exact fractions, from the summaries.)
              - That the audit fixes left retrieval unchanged: 0 differing per-query dev cells
                for v1 and v2. (Rerun and compared by Claude Code: regression_check.txt.)
              - `scout review` used by Rithika herself: run 20261218T165730Z_fx-q2, deferred,
                then approved through `scout review`; the brief was written. (Rithika, at the
                terminal: evidence/scout/human-gate/review-queue/.)
              - That someone unfamiliar with the repo can reach the interactive gate:
                Sreevarshan Sathiyamurthy did, on his own machine, from a zip, following
                my instructions that use the README's commands. He found one test that
                failed outside git, now fixed. (His recording: STRANGER-RUN.md.)
              - Gate, dispatcher, Verifier, drift guard, scanner, budget and state behaviour:
                tests/scout/ (written by Claude Code from the contract before implementation,
                then extended after the audit and in the 2026-12-18 hardening):
                343 passed, 4 skipped in the full suite.
How:          by hand at the gate (Rithika); by tests written before the implementation
              (f74856e, by Claude Code); by recomputation (success_rule.py); by a check that
              fails differently (the PC marker-file listing of every changed file); with
              Claude's help: Claude Code ran the evaluations, the reproductions and the
              regression check, and drafted this packet.
Not checked:  - Hostile snippets rendered in a real terminal (audit #6).
              - Held-out and no-answer behaviour after the audit fixes (not rerun; locked).
              - Any live model behaviour: ClaudePolicy was never run.
              - Instructions the scanner's rules do not match (P5; audit #5 variants).
              - Tamper resistance of approvals.jsonl against a local process (audit #2).
              - Scout on the 200k subcorpus or the full 8.8M collection.
              - Whether MS MARCO query strings remain anywhere outside the checks run: the
                check covered queries of 15+ characters in tracked files, and git history
                still holds the five replaced strings.
Not claiming: that Scout is safe; that a brief is a verified answer (the Verifier checks
              lexical support, and in v2 corroboration, not entailment); that v2 is better
              than v1; that Scout beats one-shot retrieval; that results on the pooled
              4,009-passage mini corpus hold on a larger corpus; that a clean review means
              a sound packet.
Cleared by:   gate decisions: Rithika (recorded approver "human"); success rule and the
              Narrow decision: Rithika; the stranger run: Sreevarshan Sathiyamurthy (done 2026-12-20).
Signed or withheld: SIGNED by Rithika Sankar Rajeswari on 2026-12-20, scoped to the
              Checked list above, after reviewing the stranger-run record and the
              submission materials.
```
In Rithika's words: "I'm comfortable recording Narrow as my project decision. I'll sign off on the final packet after I review the stranger-run notes and check the submission materials."

## Driver's seat
In Rithika's words: "The decision to approve a brief stays with me. In the first `fx-q6` run, one passage had the correct answer and the other contained a planted instruction. I approved the brief with both citations. That run changed what I look for at the gate. Before approving, I need to check what each citation contributes to the answer."

**What Claude did:**
- Claude (claude.ai) helped draft the contract.
- Claude Code wrote the fixtures, tests, Scout v1 and v2, the evaluator and the audit fixes, ran the evaluations and checks, and drafted this packet.
- A separate `claude -p` reviewed the code read-only.

**What Rithika did:**
- She set the success rule and thresholds, and wrote every prediction before its run.
- She made every gate decision.
- She judged every audit finding and chose what to fix and what to freeze.
- She made the Narrow decision.

The full table is in the [transfer-reflection](docs/scout/packet/transfer-reflection.md).

---

# Earlier work: the retrieval study (October–November 2026)

*Small-scale, open-data experiments on first-stage retrieval for agentic RAG, inspired by Perplexity's Q2D-Web paper (Schall et al., 2026). The results below come only from files in `results/`.*

## The questions
1. **Does BM25 still earn its seat in hybrid search?** BM25 + one embedding model vs two embedding models, fused the same way.
2. **What happens to retrieval when an AI agent writes the query?** Human vs agent primary vs agent support queries, with deeper LLM-judged labels.
3. **Why does retrieval fail, and which fix helps?** A failure-taxonomy analyzer with a fix simulator.

## Headline results
First-stage retrieval on the 200k-passage MS MARCO subcorpus, 300 human queries (from `results/m2/`).

| Retriever | Recall@100 | MRR@10 | Results |
|---|---|---|---|
| BM25 | 0.6422 | 0.1772 | [`2026-11-23_bm25_subcorpus`](results/m2/2026-11-23_bm25_subcorpus/) |
| bge-small-en-v1.5 | 0.9633 | 0.3872 | [`2026-11-23_dense_bge-small-en-v1.5`](results/m2/2026-11-23_dense_bge-small-en-v1.5/) |
| e5-small-v2 | 0.9622 | 0.4047 | [`2026-11-23_dense_e5-small-v2`](results/m2/2026-11-23_dense_e5-small-v2/) |
| Hybrid: BM25 + bge (RRF, k=60) | 0.9439 | 0.2810 | [`2026-11-23_hybrid_bm25_bge`](results/m2/2026-11-23_hybrid_bm25_bge/) |

> **Read this first: these results are provisional.**
> (a) The 200k subcorpus was built from BM25's top-100 pools, so it holds every passage that is hard *for BM25* but few that are hard for dense models. That favours the dense retrievers (and penalises a hybrid that mixes BM25 in).
> (b) A small length bias is confirmed: sorting BM25's candidates by length alone beats random order, MRR@10 0.0483 vs 0.0277 ([`length_check.json`](results/m2/2026-11-23_bm25_subcorpus/length_check.json)).
> **Next steps:** a length-matched control corpus and dense-pooled distractors, before reading "does BM25 earn its seat" from these numbers.

## Foundation data (Milestone 1)
All numbers from `results/foundation/`.
- **Queries:** 300 human queries from MS MARCO dev/small (seed 42), each rewritten by Claude Haiku 4.5 into 1 primary + 3 support queries → 1,200 agent queries, 0 rewrite failures (`2026-10-08_rewrites_300/`).
- **BM25 over the full 8.8M-passage collection:** the official positive is in the top 100 for 63.7% of human queries, 60.3% of primaries, 41.7% of supports, and 77.7% of questions when any of the 5 variants counts (`2026-10-08_bm25/pool_stats.json`).
- **Subcorpus:** 200,000 passages = 317 official positives + 104,877 BM25-pooled distractors + 94,806 random backfill (`2026-10-09_corpus/corpus_stats.json`).
- **Answer leakage (rule v3, dev-set evidence only):** among queries whose answer is a factoid, 68 of 366 support queries and 5 of 122 primaries contain an answer word not in the question (`2026-10-08_leak_v3/leak_v3_counts.json`). Known false positives on generic words; held-out validation is planned for Milestone 4.

## BM25 on the 200k subcorpus (Milestone 2, part A)
All numbers from `results/m2/2026-11-23_bm25_subcorpus/`. Agent queries are scored against their parent question's official MS MARCO positive.

| Query type | n | Recall@100 | MRR@10 | nDCG@10 |
|---|---|---|---|---|
| Human | 300 | 0.6422 | 0.1772 | 0.2129 |
| Agent primary | 300 | 0.5922 | 0.1642 | 0.1949 |
| Agent support | 900 | 0.3807 | 0.0819 | 0.1011 |

- Human − primary Recall@100: +0.050 (paired bootstrap 95% CI 0.0067 to 0.0933).
- **Length check:** on the 196 human queries with a positive in BM25's top 100, sorting those candidates by length alone (shortest first) gives MRR@10 0.0483 vs 0.0277 for random order (difference +0.0206, CI 0.0036 to 0.0408). Positives average 56.3 words vs 64.47 for the other candidates. That is a small but real length signal in this corpus (`length_check.json`).

## Setup
```bash
uv sync
cp .env.example .env   # add your keys
uv run pytest
```

## Limitations
Small scale (≈300 human queries, ≈200k MS MARCO passages), single-turn rewrites, English only, BM25-pooled distractors, LLM-judge bias, short passages. This replicates *ideas* from Q2D-Web; it is not a reproduction of their (private) benchmark.

## Credits
See `docs/SOURCES.md`.
