# STRANGER-RUN

## Who

**Nobody.** I could not find a classmate, friend or TA who had not helped build this and could run it
before the deadline (2026-12-20). So this is not a stranger run. It is a clean-clone run by me, the
builder, and it is weaker evidence. I know the commands, so I would not get stuck where a stranger might.

## What I did instead

`scripts/clean_clone_check.sh` clones the pushed branch from GitHub into an empty temporary folder
(sparse checkout of `fall-2026/saloni-m/` only, so nothing from my working copy can leak in). It then runs
the README's offline commands in order and prints each command with its exit code.

```bash
sh fall-2026/saloni-m/final-project/scripts/clean_clone_check.sh
```

Output: `evidence/raw/clean-clone-run.txt`.

SALONI-WRITES: the date and time you ran it, the commit it cloned, which steps passed, anything that failed or confused you, and what you changed in the README because of it. If you also tried the README by eye, as a stranger would, say where a newcomer would get stuck (e.g. which Python is "python3" on Windows, `<id>` placeholders, the gate commands needing a proposal first).

## What a real stranger run would still have to show

- That someone else's Python 3.13 (or older) and operating system run it. Mine was macOS with 3.13.5.
- Whether the README makes sense to someone who does not know what OPT, a gate or a fingerprint is.
- Whether the gate commands are usable without my help.
