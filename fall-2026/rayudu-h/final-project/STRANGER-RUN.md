# Stranger run: a clean-clone self-test

**No stranger ran Fair Rate.** D10, Hemanth, Dec 17: "Nobody can, we'll do a clean-clone test". The assignment allows that, so this file records a clean-clone self-test instead. It is not evidence that someone new could set Fair Rate up. It shows that the README's steps work, from GitHub, on an empty folder.

## What was done (Dec 20, 2026, 14:32–14:34 CST)

Claude Code ran this script: [`evals/clean-clone-20261220.sh`](evals/clean-clone-20261220.sh). Full output: [`evals/clean-clone-20261220.log`](evals/clean-clone-20261220.log).

- **Clean:**
  - a new, empty folder
  - a fresh clone from GitHub, at the course repo's latest commit `fd0cb47`, which for this folder matches `99344c77`
  - a new Python 3.12 virtual environment
  - no `.env`, and no API key or model setting in the environment
- **Word for word:** every command after the clone was the README's setup and replay commands, in order.
- **Gate answers:** at the two `check` commands the script typed the gate answers (`a, r` and `a, a`). That only checks that the flow works. It is not a person's decision.

## Results

| README step | Result |
|---|---|
| `python3.12 -m venv .venv`, `source .venv/bin/activate`, `pip install -r requirements.txt` | worked (about 10 s) |
| `python -m pytest -q` | 43 passed |
| `python -m fairrate verify-seal` | all files match the seal |
| `python -m fairrate eval --set practice` | 148 / 150, 0 wrong dollar amounts, $0.00 |
| `python -m fairrate eval --set test --again` | 49 / 50, 0 wrong dollar amounts, $0.00; `TEST-RUN.json` still points to the one live run (Dec 19, 22:47) |
| `python -m fairrate check bills/controlled/CF1.jpg` | Gate 2 flags only `kwh` |
| `python -m fairrate check bills/practice/P001.pdf` | DONE: the supplier was $9.59 less than basic service, with no switch-back advice |
| key or spending | no `.env` in the clone, no `spend.json`, nothing sent |

## What it found

- **The README's first step was wrong for a fresh clone.** It said `cd final-project`, but the project sits at `fall-2026/rayudu-h/final-project` in a 1.4 GB course repo.
- **Fixed:** the README now gives a clone command that fetches only this folder, and the right `cd`. Those commands were run again exactly as written and reached the project folder.

## What this test can't show

- **A different person.** Someone who isn't us could still get stuck on something we take for granted.
- **Newer OCR tools.** The saved answers were made with tesseract 5.5.1 and poppler 25.09.1, and this test used the same Mac. Today `brew install` gives tesseract 5.5.6 and poppler 26.12.0. If a newer tesseract reads a photo even one character differently, that photo's saved answer won't match. Replay then stops with "no saved model answer", and that bill needs `--live` and a key. PDFs are read by poppler's `pdftotext` and are less likely to change. Not tested.
- **Linux, or a Mac without Homebrew or Python 3.12.** Not tested.
- **Live mode on a new machine.** Live runs were tested on this Mac only: the pilot, both practice runs, the test set, CF1 and Hemanth's own test.
