# SEEDED run and memory

`python -m job_agent.js4 --seeded-from evidence/raw/2026-11-08T234257Z` replays a saved capture of
the Stripe (Greenhouse) and OpenAI (Ashby) boards: it checks each claim against the saved response,
saves both boards' updates in versioned memory and writes a run folder with a summary. This is the
main entry. Source: README.md "What ran" (Day 1 baseline: "Zero requests. Both boards saved.") and
the README's commands ("Expected refusal (004) on existing real state, before fetching").

## Sub-features

- `seeded-baseline`: on empty state, both boards are saved and the run finishes.
- `seeded-repeat-refused`: repeating the seeded run on the default state (no `--state-dir`) is refused with `004`.

## How to get to it (user POV)

- In a terminal at the repository root: `python -m job_agent.js4 --seeded-from evidence/raw/2026-11-08T234257Z`
  (here: `python3 docs/skills/verify-job-search-agent/scripts/js4-verify run <run> -- --seeded-from evidence/raw/2026-11-08T234257Z`).

## Driving it with js4-verify

Preconditions:

- Setup and a fresh run as in `docs/skills/verify-job-search-agent/SKILL.md` `## Launch` (`launch <run>`), `doctor <run>` ok.
  Do this page first in the run folder: the baseline needs the default state `<run>/out/state/js4` empty.

- **Baseline.** `python3 docs/skills/verify-job-search-agent/scripts/js4-verify run <run> -- --seeded-from evidence/raw/2026-11-08T234257Z`.
  `exit_code` 0; `stdout` is one line ending in `out/runs/js4-<stamp>: all 2 boards ok`.
- **Zero requests.** `python3 docs/skills/verify-job-search-agent/scripts/js4-verify show <run> runs/js4-<stamp>/trace.jsonl`
  (the `<stamp>` printed above). It has two `"event": "fetch"` rows with `"mode": "SEEDED"` and
  `"fetched_at": "2026-11-08T234257Z"` and no `"event": "request"` row. Stripe `"fetched": 766`
  (EVIDENCE.md), OpenAI `"fetched": 816` (observed, not agreed).
- **Both boards saved.** `python3 docs/skills/verify-job-search-agent/scripts/js4-verify show <run> runs/js4-<stamp>/summary.md`.
  First line `# JS4 SEEDED`, then ``Run exit `finished` ``; under `## Memory writes`, `stripe` and
  `openai` both have `"status": "committed"` with `seen` and `notes` committed.
- **Repeat refused.** Run the baseline command again, unchanged. `exit_code` 1; `stdout` ends in
  `: 004 repeated seeded runs require --state-dir under state/js4-scratch/`.
- **Proof.** `cat <run>/evidence/actions.jsonl`: one `run` line per command with the same stdout and exit code.

## Gotchas

- The run folder name is a UTC second stamp; two runs in the same second get different stamps (the product retries).
- The refusal still creates a run folder (its stamp is printed), with the refusal in its summary (observed, not agreed).
- The seed path must be a capture folder directly under `evidence/raw/` of the output folder; the helper's launch copies only `2026-11-08T234257Z`.
- Comparing with the submitted `runs/js4-2026-12-06T183647Z/summary.md` byte for byte does not work: paths and stamps differ.

## Code

- `job_agent/js4/__main__.py` (`main`), `job_agent/js4/run.py` (`run`, `state_path`, `seed_info`), `job_agent/js4/memory.py`, `job_agent/js4/report.py`.
