# STRANGER-RUN — Final Project (nishant-u)

**Status: tested from a clean clone by Claude Code on 2026-12-18; stranger run TO BE DONE.**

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

## What it found, and what changed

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

**TO BE DONE**: who ran it (a classmate, a friend or a TA who did not help build it), on what machine, what
they did, where they got stuck, and what you changed. If nobody is available, say so here. The clean-clone
test above is then the fallback the brief allows.
