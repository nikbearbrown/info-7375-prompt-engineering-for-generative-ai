# Planted wrong count

`--plant-summary <board>.<count>=<n>` replaces one summary count with a wrong number before the
checks run, to show that the recount catches it. Source: EVIDENCE.md ("the Stripe `fetched` claim was
99. The saved list had 766 jobs ... The check marked the claim `contradicted`. The summary put this
line under **Withheld**.") and README.md ("Planted count on real state: Refused with `004` before any
work: planted runs must use scratch").

## Sub-features

- `planted-withheld`: in a scratch state, the planted 99 is withheld as contradicted, with the evidence 766.
- `planted-real-state-refused`: without a scratch `--state-dir`, the run is refused with `004`.

## How to get to it (user POV)

- `python -m job_agent.js4 --seeded-from evidence/raw/2026-11-08T234257Z --state-dir state/js4-scratch/planted --plant-summary stripe.fetched=99`
  (here through `python3 docs/skills/verify-job-search-agent/scripts/js4-verify run <run> -- ...`).

## Driving it with js4-verify

Preconditions:

- Setup and a fresh run as in `docs/skills/verify-job-search-agent/SKILL.md` `## Launch`, `doctor <run>` ok.
  Works in the same run folder after the other pages (it uses its own scratch state).

- **Planted run.** `python3 docs/skills/verify-job-search-agent/scripts/js4-verify run <run> -- --seeded-from evidence/raw/2026-11-08T234257Z --state-dir state/js4-scratch/planted --plant-summary stripe.fetched=99`.
  `exit_code` 0; `stdout` ends in `out/runs/js4-<stamp>: all 2 boards ok`.
- **Withheld.** `python3 docs/skills/verify-job-search-agent/scripts/js4-verify show <run> runs/js4-<stamp>/summary.md`.
  First line `# JS4 PLANTED`. Under `## Withheld` there is exactly the line
  `- "stripe/fetched": withheld 99 (contradicted, "raw recount and saved version or rule evidence"; evidence shows 766)`
  (EVIDENCE.md quotes it word for word). Under `## Supported`, no `"stripe" fetched: 99` line.
- **Real state refused.** `python3 docs/skills/verify-job-search-agent/scripts/js4-verify run <run> -- --seeded-from evidence/raw/2026-11-08T234257Z --plant-summary stripe.fetched=99`.
  `exit_code` 1; `stdout` is exactly `004 use --state-dir under state/js4-scratch/ for this run\n` (no run folder).
- **Proof.** `cat <run>/evidence/actions.jsonl`: the two `run` lines with these outputs.

## Gotchas

- `--state-dir` must be strictly under `state/js4-scratch/` (not that folder itself), or the planted run is refused.
- A malformed plant such as `stripe.fetched=-1` is an argparse error, exit 2 (observed in code, not run).

## Code

- `job_agent/js4/__main__.py` (`plant`), `job_agent/js4/claims.py`, `job_agent/js4/checks.py`, `job_agent/js4/report.py`.
