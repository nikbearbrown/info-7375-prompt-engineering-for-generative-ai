# STRANGER-RUN — Final Project (nishant-u)

**Status: no stranger was available, so Nishant U tested from a clean clone themself on 2026-12-18 (the brief's
fallback), in addition to Claude Code's two earlier clean-clone tests (at `824aaa5a`, and at `e7076fd7` after
the final audit). No stranger run.**

Claude Code helped build this project, so this test is not a stranger run. It checks that the README works
from a fresh clone on one machine. It cannot show where a person new to the project gets stuck.

## The clean-clone test (Claude Code, 2026-12-18)

- **Machine:** the same Windows 11 laptop, Git Bash, Python 3.12.10, global `core.autocrlf=true`. A new
  folder in a temporary directory, not the working copy.
- **Clone:** the branch is not pushed, so the clone came from the local repository:
  `git clone -c core.longpaths=true --branch nishant-u-final --single-branch file:///C:/Users/.../info-7375-prompt-engineering-for-generative-ai cc`.
  It took 2 min 40 s. HEAD was `824aaa5a`. `git status` was clean after checkout, with no long-path errors.
- **Commands:** every step of [README.md](README.md#commands-from-a-fresh-clone) as committed at `824aaa5a`,
  run from `fall-2026/nishant-u/final-project`:

| Step | Command | Observed |
|---|---|---|
| 1 | `python -m unittest discover -s tests -t .` | `Ran 594 tests`, `OK (skipped=1)` (the JS2 real-symlink case on Windows) |
| 2 | `python -m heldout.kit check` | `20 of 20 labeled, 0 blank; counts {'not fit': 20}`, exit 0 |
| 3 | `python -m heldout.evaluate_final --guess 2` | refused: "the held-out evaluation already ran …; it runs once", exit 1 (as documented) |
| 4 | `python runs/2026-12-17-deliberate/run_cases.py` | `7 of 10 agree`. `git diff` on results.json showed only the `ran_at` line |
| 5–6 | scratch root, `propose`, `review` | 22 entries; a batch of 8 with a 12-character prefix to type. The fingerprint differs from run to run because `created_at` is the current time |
| 7 | `review-page` | started on 127.0.0.1, served the page (8 entries, the prefix, sponsorship text), stopped. No decision was recorded |
| 8 | the three JS5 record scripts | each exited 0. The mutant report said "6 of 6 wrong versions caught" |
| 9 | `python -m agent5.linkcheck packet --root .` | 175 links, 174 ok, 1 broken: the link to this file, which did not exist yet at `824aaa5a` |
| clean up | `rm -rf runs/scratch-final` | afterwards `git status` was clean (after restoring results.json from step 4) |

## Re-run after the final audit (Claude Code, 2026-12-18, final audit D3)

The first test ran at `824aaa5a`, before the controlled-failure commits and the audit revisions (finding D3,
Nishant U's verdict: genuine, revise). Re-run the same way:

- **Clone:** `git clone -q -c core.longpaths=true --single-branch --branch nishant-u-final file:///C:/Users/.../info-7375-prompt-engineering-for-generative-ai cc`,
  started 2026-12-18T05:28:00Z, took 1 min 28 s. HEAD `e7076fd7`; `git status` clean after checkout.
- **Commands:** README steps as committed at `e7076fd7`.

| Step | Command | Observed |
|---|---|---|
| 1 | `python -m unittest discover -s tests -t .` | `Ran 610 tests`, `OK (skipped=1)` |
| 2 | `python -m heldout.kit check` | `20 of 20 labeled, 0 blank; counts {'not fit': 20}`, exit 0 |
| 3 | `python -m heldout.evaluate_final --guess 2 --labels-commit 37d9ce5c` | refused: "the held-out evaluation already ran …; it runs once", exit 1 |
| 4 | `python runs/2026-12-17-deliberate/run_cases.py` | exit 0, F10 agrees. `git diff` on results.json showed `ran_at` **and two new fields on F10**, `"simulated": true` and `"recheck_mode": "replay"`: the A5 labelling, since F10's apply uses a replay. The README's "only the ran_at line" was out of date and is corrected |
| 5–6 | scratch root, `propose`, `review` | **16 entries** (Nishant U's 6 refusals of 2026-12-18 are in the copied `approved/`), a batch of 8, prefix `a453818e67ef` |
| 7 | `review-page --port 5051` | served on 127.0.0.1 (8 entries, budget 8, the prefix); stopped by its process id; no decision recorded |
| 8 | the three JS5 record scripts | each exited 0; "6 of 6 wrong versions caught" |
| 9 | `python -m agent5.linkcheck packet --root .` | 193 links, 193 ok, 0 broken |
| D6 | sealed mappings | sha256 of `heldout/sealed/mapping-20.json` and `mapping.json` equal to `heldout/kit-20/SEAL.json` and `heldout/kit/SEAL.json` |
| D6 | re-derive the held-out verdicts: a copy of the clone's folder without `EVALUATION-FINAL.md` and `heldout/evaluation-final.json`, then `python -m heldout.evaluate_final --root . --guess 2 --labels-commit 37d9ce5c` | exit 0, 20 of 20 agree; against the committed JSON only `ran_at` differs (rows, confusion and groups identical). The copy was deleted |
| A3/D1 | `python runs/2026-12-18-audit-checks/check_a3_d1.py` | A3 part printed "3+ years" and "5+ years"; the D1 part exits 1 in this clone: it needs JS5 commit `58329bed`, which a single-branch clone does not contain (the script says so) |

Found on the way: `git archive` of this folder with `core.autocrlf=true` converts the line endings of the
sealed mappings despite their `-text` attribute, so their sha256 then differs from SEAL.json; with
`core.autocrlf=false`, or in a clone checkout as above, the bytes match. The README uses `git clone`, not
`git archive`.

## Clean-clone test by Nishant U (2026-12-18)

Run and reported by Nishant U; Claude Code recorded the results as Nishant U gave them.

- **Clone:** `git clone -c core.longpaths=true --branch nishant-u-final <local repo> ~/clean-test`, then the
  README's steps in a new Git Bash window, from `fall-2026/nishant-u/final-project`.

| Step | Observed (Nishant U) |
|---|---|
| tests | `Ran 610 tests`, `OK (skipped=1)` |
| `python -m heldout.kit check` | `20 of 20 labeled, 0 blank; counts {'not fit': 20}` |
| `evaluate_final` | refused: "the held-out evaluation already ran ...; it runs once" |
| scratch root + `propose` | 16 entries, 7 excluded |
| `review` | a batch of 8 of 16, prefix `b9d7bd56c29f` |
| `mutants_report` | 6 of 6 wrong versions caught |
| `linkcheck packet` | 200 links, 200 ok, 0 broken |
| review page (step 7) | not run by Nishant U; shown in the demo recording instead |

What confused me: "Nothing, it was clear." (Nishant U)

Nishant U helped build this project, so this is not a stranger run either.

## What it found, and what changed (first test, `824aaa5a`)

1. **Step 6 asked for "the file printed above".** `propose` prints a relative Windows path inside JSON
   (`approved\\proposals\\…`), without the scratch root. Changed: the README now sets
   `P=$(ls -t runs/scratch-final/approved/proposals/*.json | head -1)` and uses `"$P"` in steps 6 and 7.
   Re-tested in the clone.
2. **The clone URL is a placeholder.** The branch is not pushed, and pushing is Nishant U's decision. The
   README now says which URL goes there.
3. **Only Windows was tested.** The README now says that macOS and Linux were not tested, and that
   `python3` may be needed there.
4. **Step 4 rewrites a committed file.** This was already documented. The test confirmed that only `ran_at`
   changes.

Not tested: the live commands (`run --live`, `apply --live`, `heldout.capture --live`), any decision
command, and any machine other than this one.

## The stranger run

"No stranger was available before the deadline; I relied on Claude Code's two clean-clone tests" (Nishant U,
2026-12-18). Nishant U then also ran a clean-clone test themself the same day (above). The records of all three
tests are above.
