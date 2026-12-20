# Action-surface map

> Drafted by Claude on 2026-12-17, updated 2026-12-20 to the code that ran on 2026-12-20. Checked by Lavanya R on 2026-12-20; the guarantees were qualified at that check.
> Capability means what the code can do; authority means who or what has to allow it first.

| Action | Kind | Capability (where in code) | Authority needed | Reversible? |
|---|---|---|---|---|
| Read the README being checked | read | `checker/__main__.py` `cmd_plan`, `cmd_plan_batch` | none: the person chose the fixture path | yes |
| Send README text to Claude to list the steps | **send (external)** | `checker/claude_call.py`, called from `extract_steps` | none beyond the person starting `plan`; happens **before** the gate, and sends only README text | no (it has been sent) |
| Show the gate screen, record approve / refuse / defer | write (local) | `checker/gate.py`, `checker/batch.py` | the approver types the 8-character code from the screen | a new plan and gate replace it |
| Create a container, copy the fixture in | write (sandbox) | `checker/sandbox.py` `Sandbox`, `copy_in` | **an approval** that matches what is on disk now (`check_before_run`, `check_fixture_before_run`) | yes: the container is deleted at the end |
| Run each README command inside the container | write (sandbox) | `checker/loop.py` `run_loop` → `Sandbox.run` | the same approval; one run per approval; preflight refuses `sudo`, `su`, DBeaver, `aws configure`, `docker`, `systemctl` and literal `<placeholders>` (`checker/verdicts.py`) | yes: nothing leaves the container |
| Start the local package index and its internal network | write (sandbox) | `checker/services.py` `LocalIndex` | only for fixtures whose environment on the approved screen says index-up or index-down | yes: removed afterwards |
| List the project's files when a step fails | read (sandbox) | `checker/sandbox.py` `list_files` (names only, at most 200) | inside an approved run; shown on the gate screen since 2026-12-19 | n/a |
| Send a failed step's receipt, nearby README lines, working directory and file names to Claude for judging | **send (external)** | `checker/loop.py` `judge_with_retry` | inside an approved run; listed under permissions on the gate screen; counted in the 40-call budget | no |
| Override Claude's verdict | decide | `checker/verdicts.py` `decide`: quote must appear in the receipt; every cited file must be in the list; a network signal turns "fail" into blocked | code, always; Claude's original verdict is kept | n/a |
| Write receipts, report, trace | write (local) | `checker/report.py`, `cmd_run`, `cmd_run_batch` | inside an approved run | yes (delete the folder) |
| Run the baseline | write (sandbox) | `checker/baseline.py` | **no gate**: runs only fixtures named in a manifest in this repo, same sandbox limits | yes |
| Add a phrase to a signal list | change behaviour | `checker/signals.py` `ADDITIONS` | Lavanya R reviews and approves each phrase; used once, 2026-12-19, for three phrases ([decision](../notes/2026-12-19-recovery-and-d04-decisions.md)) | yes (remove it) |
| Replay a saved receipt with a stand-in reply | decide (offline) | `checker/replay.py`: no Docker, no Claude; output labelled SEEDED | none: reads saved files only | yes |

## What it is built never to do, and the limits of each guarantee

- Edit or "fix" a README: no code path writes to a fixture folder on the host. (Commands may change the copy inside the container, which is deleted.)
- Reach the internet from a container, mount a host folder, or pass in host environment variables, under the sandbox settings in `checker/sandbox.py`, tested on this machine's Docker only.
- Run anything on the host other than `docker` and `claude` commands.
- Send a message, publish, or contact a person. The only outward flow is prompts sent to Anthropic's Claude service (two rows above).
- Run a command that was not on the approved screen: `run` executes the step list stored with the approved screen and re-hashes the README first. Limits: the project files those commands use are not in the fingerprint ([audit finding 4](audit-note.md#3-findings)), and the baseline runs without any gate.
- Run twice on one approval: the approval is marked used before anything executes. Limit: the "used" flag is a field in a local JSON file, so an edited or copied approval file could be reused ([pre-mortem](pre-mortem.md)).

## Outside the system

Git commits and pushes, the Canvas submission and the demo are done by people (with Claude Code
as an assistant, on explicit go-ahead), not by the README Checker.
