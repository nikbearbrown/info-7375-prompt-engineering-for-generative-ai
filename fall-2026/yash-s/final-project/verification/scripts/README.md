# Scripts kept as evidence

Two groups: the browser scripts of 2026-12-18 and 2026-12-19, copied unchanged after they ran, and the scripts written on 2026-12-19 for the stranger-run preflight and the demo rehearsal, whose runs are saved. None is part of the system: no project module imports them, and no test covers them.

## The browser scripts, as they ran

*Added by Claude Code on 2026-12-19 after the independent audit (findings F4 and F6: the script that made the controlled failure, and the real-browser checks, were not in the repository).*

These three files are **byte-for-byte copies** of the scratch scripts Claude Code wrote and ran. They were copied unchanged on 2026-12-19, after their runs, and have not been run again since. They are evidence of what ran, not part of the system: no project module imports them, and no test covers them. They need Google Chrome (headless, with a throwaway profile) and macOS's `sandbox-exec`.

| File | SHA-256 | Last changed (UTC) | What it ran |
|---|---|---|---|
| [cf_run.py](cf_run.py) | `4917b41912fa0ec2af65a0faa360016f4decd6000f549a6b418e0e24a3d56227` | 2026-12-19 05:16 | The controlled failure, steps 2–7 of [pre-mortem.md](../../packet/pre-mortem.md), at Yash's instruction, SIMULATED. Its printed output is [transcript.txt](../../simulated/controlled-failure/transcript.txt). It never made the recovery decision |
| [browser_check.py](browser_check.py) | `cf155af032e2fe75f19be403689a164414765b0801fc939b6d326a9b6da39d38` | 2026-12-18 08:15 | The labeling form in a real browser, on two SYNTHETIC cases, before and after the Referrer-Policy fix. It also holds the WebSocket client that the other two scripts import |
| [gate_browser_all.py](gate_browser_all.py) | `a1bb7af918ee4c1a1305799b96368e1c9ced127f79504ae41bb4d480b12be26f` | 2026-12-18 08:32 | Every form on the review page in a real browser, on a throwaway SYNTHETIC project, before and after the Referrer-Policy fix |

**What they do not show:** only the controlled failure's output was saved (the transcript). The two form checks were printed and not saved; their results are described in [evidence.md](../../packet/evidence.md) and the README. A "last changed" time comes from the file system and cannot prove that a script was not edited between its run and that time.

To run one (from this folder): `python3 -B cf_run.py <final-project folder>`. `cf_run.py` expects the agent's offline run `cf-1` to exist and no snapshot in `local-only/`. It changes one byte of a SIMULATED raw file and restores it.

## The stranger-run preflight and the demo rehearsal (2026-12-19)

*Written by Claude Code on 2026-12-19. Each was run through [record.py](../record.py), so its output is saved in [verification/results/](../results/) with its command, the commit and the time ([evidence.md §7](../../packet/evidence.md#7-the-stranger-run-preflight-the-fix-it-led-to-and-the-final-saved-runs)). Run them from the final-project folder.*

| File | What it does |
|---|---|
| [preflight-1-clone-and-tests.sh](preflight-1-clone-and-tests.sh) | Clones this computer's repository (not GitHub) with the README's partial and sparse options into `/tmp/fp-preflight`, which must not exist, then runs the tests there |
| [preflight-2-wrong-versions.sh](preflight-2-wrong-versions.sh) | `wrong_versions.py` in that clone, as the README listed it. It refuses in a sparse clone (8 tests skipped) |
| [preflight-2b-full-run-with-js-folders.sh](preflight-2b-full-run-with-js-folders.sh) | Adds the JS2–JS5 folders to the clone, then runs the tests and every wrong version |
| [preflight-3-reuse-agent-server.sh](preflight-3-reuse-agent-server.sh) | `check_reuse.py`, `agent.py --offline` and `server.py --offline` in the clone; curl fetches the page and the server is stopped |
| [preflight-4-full-run-print-only.sh](preflight-4-full-run-print-only.sh) | After part 2b, in the same clone: the README's print-only commands, `failure_cases.py --print-only`, `evaluate.py --reread … --print-only` and `gate_cli.py show --offline`; then `git status` shows that nothing was written |
| [github-clone-check.sh](github-clone-check.sh) | After the push: the README's quick path from a partial, sparse clone **from GitHub** into `/tmp/fp-github-check`, which must not exist, then the JS2–JS5 folders added and the tests run again. Not a stranger run. Delete the folder afterwards with `rm -rf /tmp/fp-github-check` |
| [demo_rehearsal.py](demo_rehearsal.py) | Runs [DEMO-SCRIPT.md](../../DEMO-SCRIPT.md)'s bash blocks as written, in a fresh copy in `/tmp/fp-demo`, while headless Chrome opens the pages and submits the card forms; deletes the copy at the end. Needs Google Chrome |

Run the shell scripts in an empty environment, as they were: `env -i HOME=/tmp/fp-preflight/home PATH=/usr/bin:/bin:/usr/sbin:/sbin /bin/sh -x verification/scripts/<script>`. They write only under `/tmp/fp-preflight`; delete it afterwards with `rm -rf /tmp/fp-preflight`.
