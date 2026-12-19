# STRANGER RUN

**Before the stranger run (not part of it):** on 2026-12-15 Claude ran the README from a fresh clone in an empty scratch folder (log: `out/evidence/dryrun-20261215.txt`). It found two problems, fixed in `4632098`: one unit test failed because it read the live `budget.json` (broken since `abec652` set `keep_redundant`), and the README did not say the loop's plateau exit is code 1 by design.

After the MCP server was added (2026-12-17), Claude repeated the fresh-clone run with a new venv: `pip install -r requirements.txt` installed `mcp` 2.3.0, all 78 tests passed, and every README step behaved as designed, including the MCP client check (`out/evidence/dryrun-20261217.txt`).

**An AI-assisted check, Dec 18 (not the stranger run):** the friend who agreed to do the stranger run first gave the README to an AI assistant instead of running it himself. The assistant ran every step on Linux with Python 3.12.3 from a fresh clone of the GitHub branch at `9051d61`. Its report is saved unchanged in [out/evidence/ai-check-20261218.md](out/evidence/ai-check-20261218.md). Atharva decided it does not count as the stranger run and asked the friend to run the README himself.

Its findings, and what was done (README changes in the same commit as this entry):

| Finding | Judged | Change |
| :--- | :--- | :--- |
| A fresh run does not reproduce the README's numbers: with `keep_redundant: true` the loop builds 35 tests, held-out 7/8, 6/35 noisy, "baseline met"; the reported v2 (1/8) was built with `keep_redundant: false` | genuine; Claude reproduced it ([out/evidence/fresh-run-20261218-heldout.md](out/evidence/fresh-run-20261218-heldout.md)) | README steps 2 and 6 now say what a fresh run gives and why; "What ran" has a row for it |
| No minimum Python version; `mcp` needs 3.10+, and many Macs ship 3.9 | genuine | README states Python 3.10 or newer and how to check |
| No clone command | genuine | README now starts with the `git clone --branch … && cd …` lines |
| Running the README in the author's own folder overwrites `approvals.jsonl`, `out/export-log.jsonl` and `dbt_project/` | genuine | README warns to use a fresh clone (the demo already uses a throwaway clone) |
| `sf.approve` does not check `owners.json` until export | genuine but minor; safety holds (export refuses with E1) | not changed before submission |

**A second AI-assisted check, Dec 19 (not the stranger run):** an AI agent (Claude Code in a cloud container) followed the fixed README on Ubuntu 24.04.5 with Python 3.13.18. Every step gave the documented result (78 tests OK; plateau 7/8 with 35 tests; export refused with E1 for an unlisted approver, then exported; held-out 7/8, 6/35 noisy; failure cases 10 held, FC09 broke; MCP check passed). Its report is saved unchanged in [out/evidence/ai-check-20261219.md](out/evidence/ai-check-20261219.md); its session log was not passed on.

| Finding | Judged | Change (same commit as this entry) |
| :--- | :--- | :--- |
| Test output prints error text before `OK` | genuine | step 1 says the error lines are expected |
| Step 4 showed `--approver atharva`; adding yourself to `owners.json` was explained only after step 9 | genuine | step 4 now says to add your name to `"approvers"` first and shows `--approver <your-name>` |
| `sf.approve` does not check `owners.json`; an unlisted name is refused only at export | genuine but minor (same as Dec 18); safety holds | step 4 says so; code not changed before submission |
| The review is 35 prompts; Ctrl-D gives a raw `EOFError` traceback | genuine | step 4 says how long the review is and what Ctrl-D does; code not changed before submission |
| Step 6 quoted "baseline met", but the command shown prints "not measured" | genuine; Claude's Dec 18 note left out that it was run with `--baseline` | step 6's command now includes `--baseline suites/atharva.json`, and the note says so |
| The clone downloads the whole course repository (~19k files) | genuine | setup notes it may take a few minutes |
| Python 3.13 works; the clone command and the overwrite warning were accurate | confirms the Dec 18 fixes | setup mentions 3.13 |

*The stranger run itself: not done yet. Template for Atharva to fill in after the run. Leave out anything you cannot show.*

- **Who:** name or role (classmate / friend / TA), and confirmation that they did not help build it.
- **When, on what machine:** date, OS, Python version.
- **What they started from:** a fresh clone of the GitHub folder at commit `<hash>`, and only the README.
- **What they ran, in order,** and what each command printed. Paste or save it to `out/evidence/stranger-run.txt`.
- **Where they got stuck:** their words, if you can.
- **What I changed because of it:** commit hashes.
- **What they did not try:** for example `--proposer claude`, dbt, the approval.

If nobody is available: say so here, then run it yourself from a fresh clone into an empty folder with a new venv (`git clone … && cd … && python3 -m venv .venv && pip install -r requirements.txt`), and record every step and what broke.
