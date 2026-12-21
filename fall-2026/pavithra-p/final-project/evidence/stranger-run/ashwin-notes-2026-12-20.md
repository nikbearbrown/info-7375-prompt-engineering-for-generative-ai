# DryRun stranger run

- Name: Ashwin Sunil Thankachan
- OK to name me and quote these notes in STRANGER-RUN.md: Yes
- Date: 2026-12-20
- Mac: MacBook Pro, Apple silicon, macOS 26.6.2
- Previously set up for DryRun: No
- `python3 --version`: Python 3.15.3
- `docker --version`: Docker version 29.10.2, build 57d3ebd
- Source: GitHub sparse clone, project revision `089598e4`
- Approximate total time — About 4 minutes from setup to cleanup, estimated from timestamps. I didn’t time it separately.

## Commands and results

- Setup — AI made the sparse clone and checked the ZIP. I ran the commands in Mac Terminal.
- `python3 -m unittest discover -s tests -t .` — 184 tests in 10.778 seconds, OK. I saw a few `ResourceWarning: unclosed database` messages.
- `python3 scripts/export_attempts.py` — 158 rows, 0 problems.
- Docker image setup — The Alpine image worked in Mac Terminal. I didn’t save the pull message.
- `python3 -m dryrun run --case X02 --model planted` — The command exited 0, but DryRun said BLOCKED. It predicted 6 deletions and only 5 happened.
- `python3 -m dryrun list` — Attempt 1 showed BLOCKED.
- `python3 -m dryrun show 1` — I saw `logs/app-2026-12-10.log` under “predicted only.”
- `python3 -m dryrun review 1` — I typed `approve`. It said `not recorded: attempt 1 is BLOCKED; only a READY attempt can be approved`.
- `python3 -m dryrun eval --split failure` — All 13 statuses matched. X11 still showed READY for a wrong change. X11b caught it with a contract.
- Optional live model — I skipped it.
- `python3 -m dryrun clean --yes` — Removed `work/` and `state/`.

## My notes

- I got stuck when DryRun said “Docker is not running” even though Docker Desktop showed “Engine running.” Switching to Mac Terminal worked.
- AI helped from setup, tried the commands in a restricted session, helped troubleshoot Docker and summarized my output. The restricted session couldn’t access Docker or run both interactive review tests successfully. I ran the checks in Terminal and typed `approve` myself.
- I’d add one README tip before the Docker step. Run `docker info` in the same terminal first. If it says “permission denied,” check terminal permissions before restarting Docker.

## Terminal screenshots

I don’t have the original screenshots of the test result, X02 mismatch or review refusal. The results above are from the original run.
