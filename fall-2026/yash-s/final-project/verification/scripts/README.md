# The browser scripts, as they ran

*Added by Claude Code on 2026-12-19 after the independent audit (findings F4 and F6: the script that made the controlled failure, and the real-browser checks, were not in the repository).*

These three files are **byte-for-byte copies** of the scratch scripts Claude Code wrote and ran. They were copied unchanged on 2026-12-19, after their runs, and have not been run again since. They are evidence of what ran, not part of the system: no project module imports them, and no test covers them. They need Google Chrome (headless, with a throwaway profile) and macOS's `sandbox-exec`.

| File | SHA-256 | Last changed (UTC) | What it ran |
|---|---|---|---|
| [cf_run.py](cf_run.py) | `4917b41912fa0ec2af65a0faa360016f4decd6000f549a6b418e0e24a3d56227` | 2026-12-19 05:16 | The controlled failure, steps 2–7 of [pre-mortem.md](../../packet/pre-mortem.md), at Yash's instruction, SIMULATED. Its printed output is [transcript.txt](../../simulated/controlled-failure/transcript.txt). It never made the recovery decision |
| [browser_check.py](browser_check.py) | `cf155af032e2fe75f19be403689a164414765b0801fc939b6d326a9b6da39d38` | 2026-12-18 08:15 | The labeling form in a real browser, on two SYNTHETIC cases, before and after the Referrer-Policy fix. It also holds the WebSocket client that the other two scripts import |
| [gate_browser_all.py](gate_browser_all.py) | `a1bb7af918ee4c1a1305799b96368e1c9ced127f79504ae41bb4d480b12be26f` | 2026-12-18 08:32 | Every form on the review page in a real browser, on a throwaway SYNTHETIC project, before and after the Referrer-Policy fix |

**What they do not show:** only the controlled failure's output was saved (the transcript). The two form checks were printed and not saved; their results are described in [evidence.md](../../packet/evidence.md) and the README. A "last changed" time comes from the file system and cannot prove that a script was not edited between its run and that time.

To run one (from this folder): `python3 -B cf_run.py <final-project folder>`. `cf_run.py` expects the agent's offline run `cf-1` to exist and no snapshot in `local-only/`. It changes one byte of a SIMULATED raw file and restores it.
