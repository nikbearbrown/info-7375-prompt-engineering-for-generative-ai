# SOURCES

> Drafted by Claude Code from the commit history (2026-12-13).

## What I used
- **My Job-Search Agents 1–4**, carried into `agent5/`:
  - JS1: the persona and the Claude caller;
  - JS2: the loop, fetch, providers and permission policy;
  - JS3: filter v1.2;
  - JS4: the evidence checks (pay, remote, R1 and R2), liveness, the versioned store and memory, and the saved board responses of 2026-11-10, 11-24 and 12-06.
- **Public job-board APIs** (read-only): Greenhouse `figma`, Lever `spotify`, Ashby `snowflake`, the deliberately missing `no-such-board-js2`, and the Greenhouse and Lever per-posting endpoints.
- **Claude Code CLI 2.1.316**, `claude-opus-5-5`:
  - the agent's readings of postings (4 in the run, 14 in each evaluation run);
  - one fresh session as the audit reviewer.
- **Claude Code in VS Code** (`claude-opus-5-5`) as my coding assistant, 2026-12-13.
- **Python 3.12.10** standard library.
- **Not used:** the Reallocation Engine, and Madison. Madison's repository link in the assignment reads "instructor to confirm", and the persona is fictional, so nothing here is written about me.

## What I wrote or decided
- **APPROVAL.md:**
  - every decision (who approves, 10 days, Ashby out, 25, the skips, the deferral, the escalation, the answers to the two open questions);
  - the "Why" passages, which I wrote myself. Two garbled sentences were corrected at my request after the review, with my originals kept.
- **REGISTER.md:** my answers on owners, retention, the never-list additions, people and consent, and the deferral case, plus my three wording corrections and the date change.
- **The gate decisions**, typed in my own terminal:
  - approve, 14:02:12 UTC;
  - refuse the changed proposal, 14:09:15;
  - re-approve, 14:10:12.
- **The controlled failure:**
  - its choice (answer 7);
  - the prediction, option C of three that Claude drafted, kept as written;
  - the recovery choice (refuse, then re-approve);
  - my review of the recovery, rewritten after the audit review.
- **The audit:** my prediction, my judgment of each finding, and the Gap Account.
- **The decision and transfer reflection** (packet/10), **FRICTIONAL.md** (all of it), and the signature.

## What Claude Code contributed
- **All code**: `agent5/` (new: `gate.py`, `proposal.py`, `eligibility.py`, `run.py`), `scripts/`, `experiments/`, `tests/`.
- **The evaluation cases** (`eval/cases.json`), including the CONSTRUCTED postings, and the measurements behind them (the false friends found on real postings).
- **The questions** I answered for APPROVAL.md and REGISTER.md; the text around my quoted answers; the data inventory in REGISTER.md; notes labeled [Claude Code].
- **The drafts** of packet documents 01–08, the claim list, CONTROLLED_FAILURE.md's factual sections, the README (including the sign-off lists), this file, the dated APPROVAL.md entry for answer 7 (at my request), and the post-review corrections it made at my request (each marked in place).
- **Running** the live run, both evaluation runs, the controlled-failure steps other than my decisions, the claim graph, the link checker, and the review harness.

## What Claude did not contribute
- **Any gate decision.** The gate refuses decisions from a process without a terminal.
- **Any posting.** Every posting is from a saved board response; the evaluation's made-up postings are labeled CONSTRUCTED.
- **My judgments**, the Gap Account, the decision, FRICTIONAL.md, and the signature.
