# STRANGER-RUN: SponsorScout

> Put together by Claude Code at Akshit Verma's request from Ethan G.'s report, received by Akshit on 2026-12-20
> at 5:50 PM ET. Ethan's own words, his machine details and the command output are copied from that report
> unchanged. The section headings, the comparison notes and the last two sections are Claude Code's. The original
> report is committed as `stranger-run/Stranger_Run_Report_SponsorScout.pdf` (3 pages; SHA-256
> `3b225559f810e0a1fed5517406001377baa48461fea24fa3c4eb6f6fd72c2188`).

## Who ran it, and how

- **Who:** Ethan G. He did not help build SponsorScout.
- **When:** 2026-12-20, 17:48:11 to 17:48:58 EST (22:48 UTC).
- **What he ran:** the README's "Run it from a fresh clone" section
  ([README.md](README.md#run-it-from-a-fresh-clone-no-network-no-llm-no-gates) <!-- says: "## Run it from a fresh clone (no network, no LLM, no gates)" -->),
  starting from the GitHub link to `fall-2026/akshit-v/final-project`, at commit `dd9ed445`.
- **How, in his report's words:**
  - "**Claude Code ran the commands for me**, from the README link, as your email allowed. It followed only the
    README, used no other documents or web searches, and changed no project file."
  - "I chose the Python to use (your instruction: conda 3.13.7, not Apple's 3.9.6)."
  - "**This report was also drafted with Claude Code** from the saved output of each command. The command output
    below is pasted exactly as printed, not retyped."

So the commands were run by Ethan's Claude Code, at his direction, and his report was drafted with it.

## Machine and versions

| | |
|---|---|
| Date and time | 2026-12-20, 17:48:11 to 17:48:58 EST (22:48 UTC) |
| OS | macOS 27.2.1 (build 26B131) |
| `python --version` (inside .venv) | Python 3.13.7 (venv made from Anaconda's /opt/anaconda3/bin/python3) |
| `git --version` | git version 2.54.0 (Apple Git-157) |
| `git log --oneline -1 -- .` | dd9ed445 README: fresh-clone steps start from the GitHub link (sparse clone of this folder, venv for Windows and macOS/Linux, per-folder git log); step 7 note corrected |

This was the first run on a Mac and the first on Python 3.13. The README had been tested only on Windows 11 with
Python 3.12.10.

## Expected and actual, step by step

"Expected" is the README's "Result on the fresh clone" column at `dd9ed445`. The table is from Ethan's report.

| Step | Expected (README) | Actual | Match |
|---|---|---|---|
| Step 1: get the folder | Sparse clone; git log --oneline -1 -- . shows the newest commit | Clone and sparse checkout ok; dd9ed445 (starts with dd9ed44, as your email said) | Yes |
| Step 2: environment | venv, then pip install -r requirements.txt | Installed et-xmlfile-2.0.0 openpyxl-3.1.5 | Yes |
| 1. unittest | Ran 97 tests ... OK | Ran 97 tests in 1.338s, OK | Yes |
| 2. mutation_check | 29/29 mutations caught | 29/29 mutations caught | Yes |
| 3. replay | replay live-3: done (153 verdicts recomputed) | replay live-3: done (153 verdicts recomputed) | Yes |
| 4. approvals | 84 board(s): 84 valid, 0 invalid, 0 pending | 84 board(s): 84 valid, 0 invalid, 0 pending | Yes |
| 5. scan | scan: clean | scan: clean | Yes |
| 6. evaluate | Rewrites out/eval/live-3/report.md byte for byte; git status --short . prints nothing | Exit 0; git status --short . printed nothing | Yes |
| 7. check_links | out/checks/links.md | 110/110 links ok (report: out/checks/links.md) | Yes |
| Final git status | Lists out/checks/links.md | ?? out/checks/links.md | Yes |

## Output of each command (last lines, as printed)

Setup: `python -m pip install -r requirements.txt`

```
Successfully installed et-xmlfile-2.0.0 openpyxl-3.1.5
```

1\. `python -B -m unittest`

```
----------------------------------------------------------------------
Ran 97 tests in 1.338s

OK
```

2\. `python -B scripts/mutation_check.py`

```
caught    request budget removed                       1 failure(s) across 1 test(s)
caught    canary removed                               3 failure(s) across 2 test(s)
caught    held-out label check removed                 2 failure(s) across 1 test(s)
caught    manifest check removed                       1 failure(s) across 1 test(s)

29/29 mutations caught
```

3\. `python -m sponsorscout replay --run live-3`

```
replay live-3: done (153 verdicts recomputed)
```

4\. `python -m sponsorscout approvals --run live-3`

```
valid   approve RYAN SPECIALTY GROUP LLC | https://jobs.ashbyhq.com/rsg
valid   approve SOLAR MOSAIC INC | https://jobs.ashbyhq.com/mosaic
valid   approve UNITE USA INC | https://boards.greenhouse.io/uniteus
valid   approve VIEW THE SPACE INC | https://boards.greenhouse.io/vts
84 board(s): 84 valid, 0 invalid, 0 pending
```

5\. `python -m sponsorscout scan --run live-3`

```
scan: clean
```

6\. `python -B scripts/evaluate.py --run live-3`

```
- PASS: no APPLY posting in a listed excluded location
- PASS: no contact detail in SponsorScout's own outputs
- PASS: replay of the run gives done
- CANNOT JUDGE: APPLY precision not below 9 in 10
- Controlled failure: reported in experiments/CONTROLLED_FAILURE.md.

$ git status --short .
(no output)
```

7\. `python -B scripts/check_links.py`

```
110/110 links ok (report: out/checks/links.md)
```

Final: `git status --short .`

```
?? out/checks/links.md
```

## Where he got stuck, and what he was told

From Ethan's report:

> - **The bundle.** Your first message asked me to clone `sponsorscout.bundle`, but no file was attached, so I could
>   not start. You replied that everything now runs from GitHub and sent the steps above.
> - **The Python version.** The README asks for Python 3.12 ("other versions are untested"), and its macOS line is
>   `python3.12 -m venv .venv`. This Mac has no `python3.12`: `python3` is Apple's 3.9.6, and Anaconda's is 3.13.7.
>   The README does say to use whatever starts Python 3.12, for example a conda environment's `python`, but not
>   whether 3.13 is acceptable. I used 3.13.7 because your email told me to. Without that I would have had to guess.

Smaller points, from the same report:

> - Command 7's result column names only the report file; it does not say what the command prints
>   (`110/110 links ok`). Every other row gives the exact line to expect, which made checking easy.
> - Your email estimated about 30 minutes. Running the commands took under a minute; the rest is reading.
> - This was the first run on a Mac and on Python 3.13, and nothing needed changing.

What changed in his clone, from the same report:

> No project file was edited. The only new files are the git-ignored `.venv/` and replay output, and
> `out/checks/links.md` from command 7. I kept the full output of every command and can send it.

## In Ethan's own words

> I ran SponsorScout on 2026-12-20 on my Mac, following only the README, with Claude Code running the commands for
> me. Everything matched: all seven commands gave the result your table says, and the final git status listed only
> out/checks/links.md. I never had to guess what a command should print, except for command 7, where the table
> names the report file but not the line to expect (it printed "110/110 links ok").
>
> I got stuck twice, both times during setup, never on the commands. Your first message asked me to clone a bundle
> that wasn't attached, and you told me everything now runs from GitHub. The README asks for Python 3.12 and calls
> other versions untested, but my Mac only had Apple's 3.9.6 and conda's 3.13.7, so I used 3.13.7 because you told
> me to. Without that, I wouldn't have known whether 3.13 was acceptable. It was: this was the first run on a Mac and
> on 3.13, and nothing needed changing. The commands took under a minute; most of my time went to reading.

— Ethan G., 2026-12-20

His report says it was drafted with Claude Code, so Akshit asked whether this section is Ethan's own writing.
On 2026-12-20, after sending the report, Ethan confirmed to Akshit that it is.

## What changed because of this run

Both of Ethan's README points were fixed after his run, in the README's "Run it from a fresh clone" section:

- **Python version:** the section now says the checks were also run on Python 3.13.7 on macOS, in this stranger
  run, so 3.13 is known to work.
- **Command 7:** its result column now gives the line it prints, `115/115 links ok (report: out/checks/links.md)`.
  Ethan's run printed 110. The five extra links were added after his run: this file's link to the README, and the
  README's new links to SIGNOFF, FRICTIONAL and this file (two).

No code changed. The bundle problem was in Akshit's message to Ethan, not in the README.

## What this run does not show

- **No live run.** Ethan checked the committed run (live-3) with replay, as the README intends. A live run needs
  the DOL files, `SEC_USER_AGENT` and a signed-in Claude Code, and none of that was tried on his machine.
- **Not a run by hand.** Claude Code ran the commands for him, so this run doesn't show how easily someone would
  follow the README by typing the commands themselves.
- **One commit.** Ethan ran `dd9ed445`. Later commits (this file, the two README fixes above, the demo link)
  change documents only, and were not run by a stranger.
- **The link check's scope.** "110/110 links ok" shows that each link target exists and contains its quoted
  phrase, not that it supports the claim the link is attached to.
