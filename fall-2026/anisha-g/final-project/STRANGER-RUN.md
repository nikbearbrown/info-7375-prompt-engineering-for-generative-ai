# Stranger run
*Written and reviewed by Anisha.*

## Who ran it

No independent stranger was available, so I performed the clean-clone verification myself.

## What they did (or what I did from a clean clone)

On December 21, 2026, at approximately 07:03 IST, I cloned the project from GitHub into a new directory under /tmp.

I used a separate directory to check whether the project could run without relying on files from my original working directory.

I followed the README and ran four of its offline commands.

*Table filled by Claude Code at my request, copied from the terminal output of my run (2026-12-21, about 07:03–07:04 IST). I ran each command myself, in `/tmp/fp-clone/fall-2026/anisha-g/final-project`.*

| Command | Observed result (from the terminal) |
|---|---|
| `python3 -m unittest discover -s tests -t .` | `Ran 30 tests in 0.025s` · `OK` |
| `python3 tools/run_wrong_versions.py` | each of the 10 planted bugs made 1 or 2 of 14 gate tests fail -> `CAUGHT`; last line `10 of 10 wrong versions caught` |
| `python3 -m js5.evaluate --run dec21 --set heldout` | labels sha256 `06ff875da53770ac…` "(unchanged since frozen)"; agent skip rate 11/12 = 92%; my skip rate 11/12 = 92%; agreement 10/12; agent kept 1 I must skip (#9 Finance & Strategy Analyst Rotational Program, score 6); agent skipped 1 I would keep (#11 Customer Success Operations Analyst, failed rule R4) |
| `python3 tools/final_recover.py` | removed `greenhouse:lyft:8767715002`; claim check `1 supported, 0 contradicted, 0 unsupported` (checked at 07:04:05 IST); fingerprint `669ce43c…` MATCH; `GATE on the recovered shortlist: REFUSE` because "this approval (2026-12-21T06:43:08+05:30) was revoked at 2026-12-21T06:43:17+05:30"; `FRESH APPROVAL REQUIRED` |
| *(before these)* the clone: `git clone --depth 1 --filter=blob:none --sparse` of the class repo, then `git sparse-checkout set fall-2026/anisha-g/final-project` | its output was not captured; it succeeded, since the four commands above ran inside the cloned folder |

This was a clean-clone verification of the four offline commands, rather than a repeat of the complete live workflow.

## Where they got stuck


This was a clean-clone verification of the four offline commands, rather than a repeat of the complete live workflow.

## Where they got stuck

During the earlier fresh-copy run, Claude Code encountered two setup problems:

- The logs directory was missing, causing a FileNotFoundError when the worker attempted to write its event log.
- The required memory version, state/versions/seen.v0004.json, was missing and had to be copied manually.

These earlier problems showed that the project depended on files and directories available in the original working environment.

Claude Code addressed these earlier setup problems.

During my December 21 clean-clone verification, I did not need to modify the cloned project to run the four offline commands.

## What I changed

I made no changes to the project during this clean-clone verification.

The earlier setup problems had already been addressed by Claude Code before this run.

This verification provides evidence of reproducibility for the four offline commands from a fresh GitHub clone.

However, because I performed the verification myself, I cannot claim that an independent stranger reproduced the project. I also do not claim that the complete live workflow was verified from this clean clone.

My final decision remains NARROW.

Name: Anisha Gaikar
Date: December 21, 2026