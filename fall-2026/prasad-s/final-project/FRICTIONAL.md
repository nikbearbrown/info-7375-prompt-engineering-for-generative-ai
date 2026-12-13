# FRICTIONAL.md

Added 2026-12-13: setup facts and findings from Claude's notes of 2026-12-12. Relabelled to the course template 2026-12-13, content unchanged.

**Date and what I was working on:** 2026-12-11 (retrospective, written 2026-12-12) — the final project's baseline: Claude Code's orientation report against the brief's rubric, installing Frictional, and the first audit on JS5's folder.

**I tried / expected:** read Claude Code's orientation report against the brief's rubric; installed Frictional; ran the first audit on JS5's folder as the final's baseline. I expected format complaints; I didn't expect 0 entries recognized — JS5's FRICTIONAL.md existed and read fine to a human.

**What happened:** Frictional cloned to ~/frictional at commit ad1df6f1, run with Python 3.13.17. Report created 2026-12-12T01:42:22Z (Dec 11, 20:42 local), saved in ~/frictional-reports/js5-baseline-2026-12-11. Audited HEAD 90e350c4; the JS5 folder's last commit is c292bad. Check: `find -newer` and `git status` printed nothing, so the audit didn't change the folder. Findings: the one top-priority (P1) item — FRICTIONAL.md had 0 entries recognized: no dates, no template labels, and "2694bf72" in parentheses wasn't read as a commit. P2 items: no LICENSE file, no Install section in the README; of the README headings only "usage" was recognized. PREDICTIONS.md, VERIFICATION.md and CONTRIBUTIONS.md: no evidence. The container checks didn't run — no Docker or Podman. Follow-up: it scanned 374 files on disk against 367 tracked, so it reads ignored files too (tests/.DS_Store, a 5.9 MB saved board file). No prediction was on record before the run.

**What I did next:** I ran every command. I objected to Claude's "guesses about JS5" framing, since the work is the final and JS5 is submitted; Claude explained the run as the final's baseline, and I ran it.

**What Claude or another person contributed:** proposed the commands; read the report, the course pages and the tool's skills.

**What I understand now / still do not understand:** the tool reads structure, not prose — dates and template labels are the entry, everything else is invisible. Still open: whether PREDICTIONS/VERIFICATION/CONTRIBUTIONS earn their keep or just satisfy the tool.

**Evidence and next step:** ~/frictional-reports/js5-baseline-2026-12-11; Frictional commit ad1df6f1.

**Date and what I was working on:** 2026-12-12 — creating final-project from JS5's commit, checking the copy, cutting the JS4/JS5 records.

**I tried / expected:** create final-project from JS5's commit, check the copy, cut the JS4/JS5 records. I expected the count to stay 367 after the tests.

**What happened:** The copy, made from c292bad with `git archive`, had 367 files. Tests: 693 OK in 3.703 s. The count after the tests was 378 — 11 cache files (.pyc) in agent/__pycache__ and tools/__pycache__, all ignored by .gitignore line 1. The likely cause, that child processes don't inherit -B, isn't confirmed; the re-check couldn't test it because valid cache files already existed. FINAL-CP1: the staged tree 8afe833c equals c292bad's JS5 tree. Commit 13e0645a at 18:46. Claude's experiments, in a Linux scratch copy: Python 3.13.18 and 3.12.16, 693 OK. Python 3.11.18: one test failed (test_hand_and_heldout_cannot_be_combined), so the README's "3.11 or later" was false. Only GATE.md is needed by a test (H18). The combined cut left 137 files, with 693 OK. FINAL-CP2: commit 161a2f59 at 19:35, 230 files removed, 693 OK.

**What I did next:** I ran each step and checked the output. 378 looked like the copy had gone wrong until the 11 .pyc files explained it.

**What Claude or another person contributed:** proposed copying from the commit, the experiments, the cut list and keeping state version 4. Claude traced the 378 count, read-only, to the 11 cache files.

**What I understand now / still do not understand:** about -B: it may not reach child processes, so "no cache files" is a claim I can't yet make. Unresolved: the cache cause, untested because valid cache already existed.

**Evidence and next step:** FINAL-CP1 commit 13e0645a; FINAL-CP2 commit 161a2f59; 693 tests OK.