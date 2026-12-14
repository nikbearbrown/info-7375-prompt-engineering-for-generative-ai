# FRICTIONAL — JS5

JS1–JS4 friction stays in the repository's [FRICTIONAL.md](../../../FRICTIONAL.md); this file
holds only what happened in JS5.

## JS5

### Old pytest baseline (F1, 2026-12-12)

- The plan expected `pytest` to be red before JS5 started. Run by the agent on 2026-12-12 with
  `.venv/bin/python -m pytest -q -rf`, the old suite was green: 351 passed, 0 failed. The raw
  output is in [evidence/baseline-pytest.txt](evidence/baseline-pytest.txt). The same result came
  from a copy holding only the tracked files (a stand-in for a clean clone) and from the system
  `python3`. The red run was not reproduced here; whoever saw it should record the command and
  machine.
- Tests marked xfail in JS5: none. No old test needed a fix, so none was marked xfail.
- New test: `tests/test_notes_lock_processes.py` starts two real processes (spawn) that write
  50 notes each through the JS4 memory lock; it is not xfail.

### Who did what

- The agent ran the baseline, wrote the lock test, `check_order.py`, the `verify.py` skeleton and
  the verify skill page. Isaac has not reviewed them yet.
- F5 (2026-12-13): the agent drafted the ten documents, CLAIMS.md, SOURCES.md, the README sign-off
  and `check_links.py`. The audit prediction is committed first; the Claude review runs only after
  that commit, so the two land in separate commits.
- That plan did not hold on `main`: each Feature is squashed into one commit when merged, so the
  Prediction section and `audit/reviewer-raw.txt` both first appear in `6ef7f89`. The order cannot
  be proven from git history. In F7 `check_order.py` was changed to fail only when the prediction
  comes after the review; the same-commit case passes with a note on the line, and the gap is
  written in the Gap Account of [09-audit-note.md](docs/09-audit-note.md). The Prediction section
  and the reviewer output were not edited.
- F7 (2026-12-13): the agent wrote the supervised-run program, ran it once after the approval and
  committed the run folder; Cleared by was filled in `31b9126`, before that run.

### My decisions (Isaac, 2026-12-13)

Claude wrote this section from my decisions and the records linked here, at my request, to save
time. The decisions are mine.

- **Approve the shortlist (19:04 ET, commit `31b9126`).** I filled Cleared by and the Approved
  fingerprint in [APPROVAL.md](APPROVAL.md) by hand. The supervised run started after that, and
  its [gate-decision.txt](runs/supervised-2026-12-14T012150Z/gate-decision.txt) shows the same
  fingerprint and my approval time.
- **What the supervised run showed me.** It checked 67 postings: 3 got an answer (2 open,
  1 closed), 50 failed with connection errors (5 Cloudflare, 45 OpenAI), and 14 Stripe postings
  were not fetched because Stripe has no board API
  ([run.log](runs/supervised-2026-12-14T012150Z/run.log)). No apply, mail, message or login was
  attempted.
- **Judge the eight review comments.** Codex suggested a verdict for each comment and I accepted
  all eight: five real issues (R1, R3, R4, R5, R6) and three false positives (R2, R7, R8). I wrote
  my own reason for each in the Why column of [audit/REVIEW_TABLE.md](audit/REVIEW_TABLE.md).
  Accepting all eight means I did not disagree with the AI on any of them.
- **Decide: narrow, not ship.** Only 3 of 67 real postings got an answer, so the run does not show
  the agent works on my real board list. The skip rate of 0.75 comes from 8 hand-written
  postings, so it does not show the screen works on real postings either.
- **Sign.** I signed the README sign-off on 2026-12-13. At that moment one test failed because of
  the Why column (see below); after the fix `verify.py` printed every line PASS.

- **Rewrite the transfer reflection with my own ideas.** The AI's F5 draft said I would hand
  "checks that recount a number" to the agent. I changed it: I would hand calculating and
  verifying to the agent, but the agent has to actually run the check once, not only show me code.
  Reading code without running it can still miss problems; a real run shows them. For what I keep
  practicing, I kept "predict first" but added my reason: a prediction is how I expect my program
  to behave and what I want it to achieve, so the real run shows whether they match, and whether
  I understand what the system does. See
  [docs/10-transfer-reflection.md](docs/10-transfer-reflection.md).

### What I accepted, changed or rejected from the AI

- Accepted: all code and documents drafted by Claude in F1–F7, after the checks in `verify.py`
  passed; all eight verdicts suggested by Codex.
- Changed: I added a Why column to the review table. That broke one test, which read the last
  column as the verdict. Claude changed the test to find the verdict column by its name
  (commit `bb8504c`); `verify.py` then printed every line PASS with exit code 0.
- Changed: [SOURCES.md](SOURCES.md) and the README Driver's seat said Codex drafted everything.
  The run logs show Claude (`claude-opus-5-5`) drafted every Feature, so both now say that (R6).
- Modified: the AI's draft of the transfer reflection (above).
- Rejected: nothing. I note this as a weakness: I did not reject any AI suggestion outright in JS5.

### Still open

- R1 (an approval with a future time is accepted) and R3 (a run with fewer boards, or none,
  passes the Scope check) are real issues in `gate/decide.py`. They are not fixed.
- R5: no code stops a real résumé from being committed; I check it by hand.
- 50 of 67 postings failed with connection errors; I did not find out why before the deadline.
