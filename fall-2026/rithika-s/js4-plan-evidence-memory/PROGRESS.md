# JS4 progress log (working notes for resuming; not a graded deliverable)

## Resume here
- Repo folder: `fall-2026/rithika-s/js4-plan-evidence-memory/` in `nikbearbrown/info-7375-prompt-engineering-for-generative-ai`
- Python 3.13+ required (tested on 3.14.10). On 3.12, `test_runtime_imports_exclude_network_and_process_modules` fails because the standard library's `pathlib` imports `urllib.parse` at startup.
- Setup: `uv venv ~/Projects/.venvs/js4 --python 3.14 && source ~/Projects/.venvs/js4/bin/activate`
- Tests: `python3 -m unittest discover -s tests` (standard library only; no API key needed)
- Due: Sunday, December 6, 11:59 pm ET (changed from December 1)

## Decisions
- 2026-12-05: Started from JS3 at commit 5dbeea1. Copied code, config, tests, labels, data. Left out JS3 write-ups, `out/`, `transcripts/`, `evidence/`.
- 2026-12-05: Restored `GATE.md` (JS2 gate; budget/board tests read it) and the three November 10 frozen snapshots listed in `CORPUS.sha256`.
- 2026-12-05: Baseline 259/259 tests pass on Python 3.14.10.
- 2026-12-06: Two days = Nov 10 saved response (seeded) + live run today. Two workers = rule filter (A) + Claude judgment (B) on Scale AI.
- 2026-12-06: Subprocess check: `claude -p --tools ""` startup record shows no tools and no MCP servers; Claude's own replies contradicted it (evidence/subprocess-tools-2026-12-06.txt). JS4 adds --strict-mcp-config as a second lock.

## Phases
- [x] 0 Scaffold and baseline
- [x] 1 PLAN.md drafted, reviewed, committed before any JS4 run (order shown in evidence/git-timeline.txt)
- [x] 2 Premortem committed before triggering the failure (order shown in evidence/git-timeline.txt)
- [x] 3 Build: versioned memory, evidence checks, planted-error check, two workers, injection-as-data
- [x] 4 Seeded run: Nov 10 saved Scale AI response (labeled seeded)
- [x] 5 Live run (Dec 6) and two-day diff
- [ ] 6 Evidence matrix, sign-off, driver's seat, README, SOURCES, FRICTIONAL, fresh clone, zip

## Process rules
- Claude Code in ask-before-editing mode, not auto.
- `git pull --rebase` before every push (shared repo).

## Blockers
- None open.
