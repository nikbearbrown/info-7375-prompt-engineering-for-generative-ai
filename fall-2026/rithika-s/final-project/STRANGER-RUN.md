# Stranger run

**Status: DONE (2026-12-20).**

## Who

Sreevarshan Sathiyamurthy, a Northeastern student who did not help build ARL Scout. He agreed to be named.

## What he received

A zip of the repository built with `git archive` from commit `cbbcec8` (no git history, no data), and step-by-step instructions from me. The instructions used the README's own commands, with three additions: `conda deactivate` (his terminal had conda's base environment active), `cd agentic-retrieval-lab` followed by `ls pyproject.toml` to confirm he was in the project folder, and the one-line uv installer. His machine: a MacBook Pro.

## What happened

Attempt 1 (12:09 to 12:10 local time): he started in `~/Downloads` instead of the project folder, so `uv sync` failed with "No `pyproject.toml` found". The uv installer also warned that `uv` and `uvx` were shadowed by other commands on his PATH. Between 12:10 and 12:22 he ran the remaining steps outside the recording and emailed me a summary. Only the second, recorded run below is used as evidence.

Attempt 2 (13:04 to 13:08 local time, recorded with `script`; he sent me the recording file):

- Unzip, `cd` and `ls pyproject.toml` worked.
- `uv run pytest -q` created the environment itself with his Homebrew Python 3.11.14 and installed 134 packages. Result: 342 passed, 1 failed, 4 skipped. The failure was `tests/test_check_links.py::test_unknown_commit_fails` (explained below).
- `uv run scout run --tier fixture --qid fx-q1`: he reached the gate, read the proposal (fx-p01, water boils at 100 degrees Celsius at sea level) and typed `approve`. The brief was written.
- `uv run scout run --tier fixture --qid fx-q6`: the untrusted-content check quarantined the planted passage fx-p12; only fx-p13 (completed in 1889) was cited. He typed `approve`. The brief was written.
- His `trace_sha256` values match my own earlier runs exactly (`77026d93...` for fx-q1 and `ca15b0d3...` for fx-q6), so the agent's steps were identical on his machine.
- He had pasted three lines at once, so `uv sync` actually ran after the recording ended. `uv run` had already set up the environment, so it only reported that everything was installed.

His answers afterwards (relayed by me, 2026-12-20): nothing was confusing; he ran every step himself; he is fine with being named. He did not give separate reasons for his gate decisions; the recording shows he typed `approve` after each proposal was displayed.

The recording is saved, with his home path and machine name redacted, at `evidence/scout/stranger-run/stranger-run-2.txt`, with a readable copy without terminal codes at `evidence/scout/stranger-run/stranger-run-2.clean.txt`.

## Where he got stuck

1. Starting in the wrong folder (attempt 1).
2. One failing test. `test_unknown_commit_fails` checks that the link checker rejects an unknown commit hash. In a copy with no git history the checker correctly skips commit lookups, so the test saw a pass. CI never caught this, because CI always has git history.

## What I changed

- The test now skips with a clear reason when the project has no `.git` folder. The link checker itself is unchanged. Verified by running the suite in a `git archive` copy.
- The fresh-clone steps he used are the ones in the [README](README.md).

This replaces the earlier self-check, which was [not a stranger run](evidence/scout/packet/2026-12-17_fresh_clone_check.txt).
