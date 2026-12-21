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

Output: [evidence/raw/12-clean-clone-run.txt](evidence/raw/12-clean-clone-run.txt).

**Run 1 (2026-12-20T23:44:56Z), started by Claude on my machine at my request, cloning commit `e5d8b519` from GitHub.**
macOS (Darwin 25.5.0), Python 3.13.5, git 2.41.0.

| step                                          | result                                                                                             |
| --------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| `python3 -m unittest discover -s tests -t .`  | 68 tests, OK                                                                                       |
| `python3 -m optc.evaluate --set failures`     | 13/15 caught; 2 known gaps (F13, F14) as documented                                                |
| `python3 -m optc.loop --snapshot … --set dev` | `stop_reason=done`, 20/20 decided, rules 1.2                                                       |
| `python3 scripts/worked_example.py …`         | ran, exit 0                                                                                        |
| `python3 -m optc.packet_check`                | 113 links resolve; exit 1 only because 14 places for my own writing were still open at that commit |

**Run 2 (2026-12-21T01:39:32Z), started by Claude on my machine at my request, cloning commit `fb10a228` from GitHub after the README fixes.** Same machine and versions as Run 1. Unit tests 68 OK; failure cases 13/15 with F13 and F14 as documented gaps; dev loop `stop_reason=done`, 20/20; worked example exit 0; packet check exit 0 (153 links, no open writing places). Output: [evidence/raw/13-clean-clone-run-2.txt](evidence/raw/13-clean-clone-run-2.txt). Like Run 1, this is a clean-clone run, not a stranger test.

**Found by reading the code, not by either run.** The once-only guard in `optc/evaluate.py` looks only for
`out/eval/heldout-ledger.jsonl`. `out/` is not committed, so a fresh clone starts without that file, and the
guard would not refuse a held-out run there on that ground. Neither clean-clone run attempted a held-out evaluation, so that is
read from the code, not observed.

The committed [evidence/raw/heldout-ledger.jsonl](evidence/raw/heldout-ledger.jsonl) is a record of the one
held-out run (2026-12-20T23:17:14Z, rules commit `7dc9f6fd`, not passed). The guard does not read it. A held-out
run in a clone would be a new run, not the original one. Whether it would give the same numbers is untested.
This is the weakness in audit finding 4 (the ledger lives in deletable `out/`).

### What this run was, and what it was not

_Drafted by Claude at my request from the files named below._

**This was a clean-clone run, not a stranger usability test.** No one outside the project has run or
read this README. Everything below comes from the README, `scripts/clean_clone_check.sh` and its saved
output ([evidence/raw/12-clean-clone-run.txt](evidence/raw/12-clean-clone-run.txt)).

**Who did what.**

- Claude wrote `scripts/clean_clone_check.sh`, started it on my machine at 2026-12-20T23:44:56Z, saved
  its output to the evidence folder and committed it (`2677e108`).
- I asked for the run and authorized the push it cloned from (`e5d8b519`).
- I did not run the README's commands by hand from a fresh clone.

**What the clean clone covered.** It ran 5 of the README's commands from an empty folder: the unit
tests, the failure cases, the dev loop, the worked example and the packet check. All exited 0 except
the packet check, which exited 1 because 14 writing places were still open at that commit.

It did **not** run `python3 -m optc.evaluate --set dev`, any gate command (`show`, `decide`, `export`),
the live run, the held-out run or the controlled-failure scripts. Whether those work from a fresh clone
is untested.

### Where a newcomer could get stuck (from the README and the run, not from watching anyone)

1. **The clone command got the wrong branch.** The README's `git clone` had no `--branch`, so it got
   `main`. On 2026-12-20, `main` did not contain `fall-2026/saloni-m/`, so the README's next command
   (`cd …/fall-2026/saloni-m/final-project`) would have failed. The clean-clone script avoided this
   because it names the branch.
2. **Exit code 1 meant two things.** The README listed exit `1` only as "evaluation FAIL", but
   `optc.packet_check` also exits 1 when a link is broken or writing places are open (seen in this run).
   A newcomer could have read that as a failed evaluation.
3. **The gate placeholders.** The loop prints `proposal: out/proposals/P-….json` (seen in this run), so
   `<id>` can be found. The fingerprint for `--reviewed` and the `<record>` path for `export` come from
   gate output that this run never produced. Whether a newcomer can find them is unknown.

**Unknown, because no stranger ran it:** whether `python3` works as written on Windows or on Python
versions other than 3.13.5; how long setup takes; whether the README makes sense to someone who does
not know what OPT, a gate or a fingerprint is.

### What changed in the README because of this run

Items 1 and 2 were fixed in the README after this run: the clone command now has
`--branch saloni-m/final-project` with a note that the folder is not in `main`, and the README now says
that exit 1 from `optc.packet_check` means a broken link or an open writing place, not an evaluation FAIL.
The fixed clone command has not been re-run from a fresh clone. Item 3 is unchanged.

## What a real stranger run would still have to show

- That someone else's Python 3.13 (or older) and operating system run it. Mine was macOS with 3.13.5.
- Whether the README makes sense to someone who does not know what OPT, a gate or a fingerprint is.
- Whether the gate commands are usable without my help.
