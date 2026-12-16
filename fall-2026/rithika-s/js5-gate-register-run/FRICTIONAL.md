# FRICTIONAL.md: honest log, JS5

Drafted by Claude (claude.ai) from this session's record and the commit history; read and committed by me.
Each entry says what happened, what I learned, and the commit or file that shows it.

## 2026-12-06 (scaffold and probe)

- Copied JS4 into this folder; 393 inherited tests passed (dde7865f).
- The board-scoring script failed with `No module named 'js4'` until I ran it with `PYTHONPATH=.`.
- My first grep for the dead posting used quoted ids and found 0 in both files; unquoted it found 1 in Nov 10 and
  0 in Dec 6. A search that finds nothing is not proof of absence until the search itself is checked.
- "citizenship" appeared in all 160 postings because it is in the equal-opportunity sentence. A citizenship rule
  would have refused everything (`evidence/js5/eeo-citizenship-context.txt`); I dropped it before any code.

## 2026-12-08 (spec, tests, build)

- dd8eeda7 said Priya's profile "states no location preference". That was wrong: the patch ran in the same paste
  as the profile fetch, before I had read the profile. Corrected in a65005e3 (Boston or remote; needs sponsorship).
- I ran the live OpenAI fetch before reviewing the strict-remote probe. It found 0 Boston or remote roles, the same
  as the stale file, so it cost little, but the order was wrong.
- Ashby's `isRemote: true` was set on Hybrid roles; I had to filter on `workplaceType` instead.
- df9d2515's message says "eval set complete" but the label script had stopped at its assert; that commit only
  added the readout. I noted it in a later message instead of rewriting history.
- A confirm script ran by mistake and changed decided_by to a false "reviewed" claim; I restored the file with
  git checkout before committing (still 7 DRAFT rows).
- I once sent Claude Code a message with a literal "<paste the hash>" placeholder; it used the real hash from git log.
- Claude Code asked 4 questions before coding and raised 4 more during it; I fixed each in APPROVAL.md section 10
  before the matching code. I rejected one of its readings (the budget failure belongs to predicate 6, not 7) and
  overruled its plan to check reasons only in the CLI (reasons are part of predicate 6, b9a94ed8).
- Three tests failed because of test setup, not the gate (constructed ids not in the snapshot; dict(**int_key)).
  I had them fixed in setup lines only and checked that no assertion changed.
- The first eval run disagreed on 2 postings because the pre-screen did not re-run filter R4. I kept that run as
  evidence (prescreen-only) and specified the full pipeline (section 10 item 11).

## 2026-12-13 (deadline day)

- I had closed the terminals for 5 days. Claude Code's Dec 8 report was never saved, so I recreated the key
  evidence myself: the new tests failing against the old code, by git stash (tests-before-items-8-11.txt).
- Reviewing the fit labels against the resume (one 8-month co-op), I changed two "unsure" labels to "not fit".
- Controlled failure run 1: the gate matched my prediction, but the verifier could not run because the harness
  never copied owners.json into the run root. I kept run 1 and re-ran; run 2 matched every prediction.
- A paste broke because a block contained triple backticks; the terminal hung at a heredoc prompt and nothing
  was written. Ctrl+C and a rewritten block fixed it.
- The audit reviewer found 8 problems; I predicted one of them (G1 is not liveness). The 3 high-severity ones
  (forged proposal file, approver identity, an evaluation that checks the rules against themselves) I did not
  predict. One was a claim of mine with no record (the pause smoke check); I re-ran it and saved it.
- The review run showed my `~/.claude/settings.json` did not load (`sessionUrl` should be a boolean). I never
  answered Claude Code's Dec 8 question about it. Unresolved; it did not affect the read-only flags.

## Unresolved

- No live check; the gate trusts the proposal file; approver identity is a string; rule changes do not void
  approvals (APPROVAL.md section 11). The JS5 suite has not run on Python 3.11.
