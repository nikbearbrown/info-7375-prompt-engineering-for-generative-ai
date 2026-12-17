# Stranger run

## Part A: a person who did not build it — DONE 2026-12-17

The brief asks for someone who didn't help build SponsorSQL (a classmate, a friend or a TA) to run it from [README.md](README.md) on a clean machine.

- **Who:** Aditya
- **Machine and Python version:** Apple Silicon Mac (arm64), macOS 26.5.1, Python 3.14.7, Git 2.56.1.
- **Revision tested:** `fc2dc9e9` (the README with the full "Run it" steps).
- **What they ran,** in order, following the README:

  ```bash
  git ls-remote --heads https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git 'atharva-h*'
  git clone --depth 1 --single-branch --branch atharva-h/final-project --filter=blob:none --sparse https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git work/repo
  git -C work/repo sparse-checkout set fall-2026/atharva-h/final-project
  cd work/repo/fall-2026/atharva-h/final-project
  git --version
  python3 --version
  python3 -m unittest discover -s tests -t .
  curl -sS -L -o data/LCA_Disclosure_Data_FY2026_Q3.xlsx 'https://web.archive.org/web/20261014033039id_/https://www.dol.gov/media/LCA_Disclosure_Data_FY2026_Q3.xlsx'
  shasum -a 256 data/LCA_Disclosure_Data_FY2026_Q3.xlsx
  python3 -m sponsorsql load data/LCA_Disclosure_Data_FY2026_Q3.xlsx data/fy2026q3.sqlite
  python3 -m sponsorsql evaluate --db data/fy2026q3.sqlite --set evals/heldout-questions.json --responses evals/proposals/heldout-responses.json --contract evals/PROMPT-CONTRACT-v2.md --out state/heldout.json
  python3 -m sponsorsql failures --db data/fy2026q3.sqlite --out state/failures.json
  python3 -m sponsorsql ask --db data/fy2026q3.sqlite --qid D2 --question "How many certified H-1B Data Analyst cases have a recorded worksite in Boston, MA?" --responses evals/proposals/round2-dev-responses.json --gate interactive
  ```

  Small differences from the README, none of which changed a result: an extra `git ls-remote` to check the branch, `git -C` instead of `cd`, and output files under `state/` instead of `/tmp/`. At the gate Aditya typed `d` (defer) and pressed Enter at the note prompt.
- **What they saw:**
  - 43 tests passed.
  - The archive download returned 251,850,891 bytes; the SHA-256 matched the README exactly. The loader imported 437,496 rows.
  - Held-out: 5/5, 0 policy denials. Deliberate failures: 10/10 as predicted. C1: failed against the key on the trigger, passed on recovery.
  - D2: answer 40, 40 matching rows (first 20 shown), view SHA-256 `713713b8dbd417031d765c6560a04820f14b6b0b6c9532d30bca1459632c47e3`. Run `20261217T184035Z-21c71d` ended `deferred_by_human`; the run file was saved and no answer report was written.
- **Where they got stuck:** nowhere. Every README step completed.
- **What I changed because of it:** Aditya pointed out that README step 4 said refuse or defer "writes nothing", but the decision is still saved in the run record under `state/runs/`. The README now says refuse or defer skips the answer report and the decision is still saved under `state/runs/`. (commit `7c08b322`)

## Part B: clean-checkout test (done by Claude on 2026-11-21, not a stranger)

**What was done:**
- The committed folder was exported with `git archive` into an empty scratch directory, so only committed files were present. There was no `state/`, no `outputs/`, no database, and no data except `data/README.md`.
- The README steps were then followed with macOS's built-in `/usr/bin/python3` (3.9.6), not the Homebrew Python used during development.
- It was done twice: before the independent review (commit `07a677b`, [evidence/clean-checkout-07a677b.log](evidence/clean-checkout-07a677b.log)) and after the review fixes (commit `a8cbf96d`, [evidence/clean-checkout.log](evidence/clean-checkout.log)).
- Both logs are **filtered summaries**: real command output, trimmed to the summary lines.

| Step | Before review (`07a677b`) | After review fixes (`a8cbf96d`) |
|---|---|---|
| `python3 -m unittest discover -s tests -t .` | 28 tests, OK | 43 tests, OK |
| `python3 -m sponsorsql load <workbook> data/fy2026q3.sqlite` | 437,496 rows; checksum verified | 437,496 rows; checksum verified |
| `python3 -m sponsorsql evaluate` (development, v2) | not run | 9/10 |
| `python3 -m sponsorsql evaluate` (held-out) | 5/5 | 5/5 |
| `python3 -m sponsorsql failures` | 10/10 as predicted; controlled failure as predicted | 10/10 as predicted; controlled failure as predicted |

**Limits of part B:**
- The same Mac, the same user account and the same Claude session that built the project.
- The 252 MB download step (`curl`) wasn't repeated; the existing local copy was used, and the loader re-verified its checksum.
- It shows the committed files are complete and the commands work. It doesn't show the README is clear to someone else; only part A can.

**Repeated on 2026-12-17 (by Claude, still not a stranger):** every README step, from a sparse clone of the pushed branch and with the 252 MB workbook downloaded from the Internet Archive copy, on `/usr/bin/python3` (3.9.6). The checksum matched; 437,496 rows loaded in 82 s; 43 tests, development 9/10, held-out 5/5, failures 10/10, and D2 = 40 at the gate (deferred). The checks for this run found the replaced DOL file and the 3 GB full clone; both were fixed in the README before Aditya's run. Log: [evidence/clean-clone-2026-12-17.log](evidence/clean-clone-2026-12-17.log).
