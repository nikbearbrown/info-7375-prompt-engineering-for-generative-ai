# STRANGER RUN

**Before the stranger run (not part of it):** on 2026-12-15 Claude ran the README from a fresh clone in an empty scratch folder (log: `out/evidence/dryrun-20261215.txt`). It found two problems, fixed in `4632098`: one unit test failed because it read the live `budget.json` (broken since `abec652` set `keep_redundant`), and the README did not say the loop's plateau exit is code 1 by design.

After the MCP server was added (2026-12-17), Claude repeated the fresh-clone run with a new venv: `pip install -r requirements.txt` installed `mcp` 2.3.0, all 78 tests passed, and every README step behaved as designed, including the MCP client check (`out/evidence/dryrun-20261217.txt`).

*Not done yet. Template for Atharva to fill in after the run. Leave out anything you cannot show.*

- **Who:** name or role (classmate / friend / TA), and confirmation that they did not help build it.
- **When, on what machine:** date, OS, Python version.
- **What they started from:** a fresh clone of the GitHub folder at commit `<hash>`, and only the README.
- **What they ran, in order,** and what each command printed. Paste or save it to `out/evidence/stranger-run.txt`.
- **Where they got stuck:** their words, if you can.
- **What I changed because of it:** commit hashes.
- **What they did not try:** for example `--proposer claude`, dbt, the approval.

If nobody is available: say so here, then run it yourself from a fresh clone into an empty folder with a new venv (`git clone … && cd … && python3 -m venv .venv && pip install -r requirements.txt`), and record every step and what broke.
