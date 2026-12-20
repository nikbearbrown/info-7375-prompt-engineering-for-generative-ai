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

## The stranger run (Dec 19)

*Facts below are from Ethan's own report, saved unchanged as [out/evidence/stranger-run-20261219.pdf](out/evidence/stranger-run-20261219.pdf). The README changes were made by Claude; "what I changed and why" is Atharva's to write.*

- **Who:** Ethan G., a friend. He did not help build the project (Atharva built it with Claude's help); he only ran it, for this stranger run. He agreed to his first name and initial appearing here.
- **How it was run:** on Ethan's own Mac, following only the README. Claude Code typed the commands in his shell, under his instructions to use only the README, not to read the source or search for fixes, and to stop whenever something failed, was unclear or needed a guess; Ethan decided what to do at each stop. **Ethan ran step 4 (`sf.approve`) himself, in his own Terminal, and approved the suite.** He never ran `--reserve`.
- **When, on what machine:** 2026-12-19; macOS 27.2.1 (build 26B131); `python3` was Apple's 3.9.6, and he made the venv with Anaconda's Python 3.13.7; git 2.54.0; duckdb 1.5.6 and mcp 2.3.0 installed without errors.
- **What he started from:** a fresh clone of the GitHub branch `atharva-final-project` at `70e36041` (local `2ec7777`), and only the README.
- **What he ran, and what it printed:** every step from the tests to the MCP check matched the README: 78 tests `OK`; loop plateau, 7/8, D03 uncaught, 35 tests, exit 1; proposal `cc46c19c7270`; his approval as `ethan`; export of 35 tests, exit 0; evaluation 7/8 held-out, 6/35 noisy, false alarms NOT met (17.1%), baseline met (7/8 against 4/8); 16 worked examples; failure cases 10 held, FC09 BROKE, exit 1; MCP check exit 0, 4 tools, refusals as documented. His full output was kept by him and offered on request; it is not in this repository.
- **Where he got stuck** (his report, §"Where I got stuck"):

| # | What happened | Judged | Change |
| :--- | :--- | :--- | :--- |
| 1 | **Blocking:** his `python3` was 3.9.6; the README said to "use a newer one" but not how, so he had to choose (he used Anaconda's `python3`) | genuine | setup now gives the exact venv line (`python3.12 -m venv .venv`, or the full path of any 3.10+) and says plain `python` works after activating |
| 2 | `owners.json`'s note says it changes "only by Atharva, by a committed edit", which contradicts adding your name in a clone | genuine | step 4 says to edit it in your clone without committing |
| 3 | Unclear whether the `owners.json` name must match `--approver` | genuine | step 4 says to use exactly the same name |
| 4 | Step 6's "never reviewed or approved" read as if it described his own, just-approved suite | genuine | reworded to say it means the Dec 18 suite |
| 5 | Could not confirm that Ctrl-C stops the MCP server (his run was scripted) | genuine: Claude tested it in a real terminal on Dec 19, and Ctrl-C (one, two or three presses) does **not** stop it; Ctrl-D does, cleanly | step 9 now says to stop it with Ctrl-D |
| 6 | The MCP check's first line, `Tool 'approve' failed: 'Unknown tool: approve'`, looks like a failure | genuine | step 9 says it exits 0 and that line is expected |

- **What I changed because of it** (Atharva): All six fixes went into README.md (62ef6a5) with no code changes: adding the explicit python3.12 -m venv .venv command (fixing Ethan's blocking Python 3.9.6 issue), clarifying that owners.json should be edited locally with no commit needed and matched to --approver, specifying that step 6's "never reviewed or approved" refers to the Dec 18 suite, replacing the broken Ctrl-C MCP stop instruction with Ctrl-D after verifying it in a real terminal, and noting that Tool 'approve' failed: 'Unknown tool: approve' with exit code 0 is expected output. The Ctrl-D fix and Python 3.10+ venv command mattered most—both were real usability bugs the dry runs Claude ran on my Mac missed, because the python3 on my PATH is already 3.12.7 (Apple's 3.9.6 is only at /usr/bin/python3), and nobody had stopped the MCP server interactively with Ctrl-C.
- **What he did not try:** the optional dbt build, `--proposer claude`, and the `claude mcp add` line (it would have changed his own Claude Code setup).
