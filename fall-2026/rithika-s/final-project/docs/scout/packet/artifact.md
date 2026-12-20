Drafted by Claude (Claude Code, 2026-12-17) from Rithika's notes and committed evidence; reviewed by Rithika: PENDING.

# Artifact: ARL Scout

The artifact is the working system in this repository: `src/arl/scout/` (code), `tests/scout/` (tests), `fixtures/scout/` (synthetic data) and the CLI `scout` (`python -m arl.scout` is an alias). The exact fresh-clone route, the toolchain and the known warning are in the [README](../../../README.md) ("Run ARL Scout from a fresh clone"). The short version:

```bash
git clone https://github.com/rithika-sr/agentic-retrieval-lab.git
cd agentic-retrieval-lab
uv sync
uv run pytest
uv run scout run --tier fixture --qid fx-q1
```

The last command reaches the interactive gate and waits for `approve`, `refuse` or `defer`. It needs no data download and no API key. The fixture tier is synthetic. Its `dense_search` is a hashing stand-in, labelled `dense-standin` in the output.

## Where the agentic parts live
| Part | Where | Shown in |
|---|---|---|
| Loop: observe, decide, act, record, stop, with a budget | `src/arl/scout/loop.py` (`run_scout`), `state.py`, `trace.py` | every run's `trace.jsonl` |
| Tools and the permission policy enforced in code | `tools.py`, `toolspec.py`, `dispatcher.py` | [action-surface map](action-surface-map.md) |
| Memory and state | `runs/<run_id>/state.json` (versioned ledger) | `test_t11_stale_version_is_rejected` |
| Stop condition that is not the model | `verifier.py` (v1, v2) | contract section 8 |
| Human gate bound to what the approver saw | `gate.py`, `cli.py` | [gates](gates.md) |
| Untrusted-content check | `untrusted.py` | [pre-mortem](pre-mortem.md) |
| Drift guard | `drift.py` | `tests/scout/test_scout_drift.py` |
| Review queue, timeline, run report (2026-12-18) | `cli.py` (`scout review`, `scout show`), `runview.py` | `tests/scout/test_scout_cli_review.py` |
| CI and type checking (2026-12-18) | `.github/workflows/ci.yml`; `[tool.mypy]` in `pyproject.toml` | the CI badge in the [README](../../../README.md) |

## What a run produces
`runs/<run_id>/` (gitignored) holds:
- `trace.jsonl`: one line per step, ending with the exit line
- `state.json`
- `approvals.jsonl`
- `gate_trace.jsonl`
- `brief.md`, only after an approval
- `pending_proposal.json`, after a defer
- `gate_proposal.json` and `report.md`, for runs through the `scout` CLI. These are harness records, not written through `write_brief`. `scout show <run_id>` prints the same run as a timeline.

Committed copies of three such folders are in `evidence/scout/human-gate/` and `evidence/scout/recovery/`.

## The demo recording
Demo recording (2026-12-20): arl-scout-demo.mp4, 4:53, SHA-256 e3369184e9ae5ab5c616076c08495b03cf7007eba631a3d4b1780a3a782c2bbe, at https://drive.google.com/file/d/14eTGGbCVULHOf0yYA1tKjUB2T6hUqz0d/view?usp=sharing (the MP4 is not in the repo). Edited from one continuous screen recording: pauses trimmed, played at 1.1x, captions, zoom and title cards added; no run was re-staged. Editing done with Claude (claude.ai chat).
