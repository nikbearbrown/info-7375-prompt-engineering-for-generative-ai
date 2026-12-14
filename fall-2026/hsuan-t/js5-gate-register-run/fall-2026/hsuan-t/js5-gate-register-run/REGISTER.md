# REGISTER — JS5 data and responsibility register

Written 2026-12-12, in the same commit as `APPROVAL.md` and before any gate code (C1). It says what
data the JS5 work touches, who owns each part, what the agent never does, which people are
involved, and what is deliberately left for later.

## Data

- Public job postings fetched from the company boards in the JS4 run configuration (title,
  location, posting text, URL). Public, kept in run folders inside this repository.
- The shortlist and run notes produced from those postings. Derived data, kept in the repository.
- Isaac's résumé and job-search profile, used only as input to judging. The real résumé stays on
  Isaac's machine and is never committed; the repository holds a persona stand-in only.
- The approval record in `APPROVAL.md` (who cleared what fingerprint, when).

## Owners

- Isaac Tai: owns the real résumé, the approval decision (Cleared by, Approved fingerprint), the
  ship / narrow / defer / stop decision and the sign-off.
- The coding agent: drafts code, tests and documents; owns nothing that needs a person's judgement.
- The company boards own the postings; the repository only keeps copies for evaluation.

## Never

The agent never does any of these, with or without an approval:

- 不投遞 — never submits an application.
- 不寄信 — never sends an email.
- 不傳訊息 — never sends a message to a recruiter or anyone else.
- 不登入 — never logs in to a job board, an applicant system or any account.
- 真實履歷不上 GitHub — the real résumé is never committed or pushed to GitHub.

## People

- Isaac Tai: the job seeker and the only person who approves a supervised run.
- TA and instructor: graders who run the checks from a clean clone; they read results, they do not
  approve runs.
- Recruiters and hiring managers named in postings: appear only as text inside public postings;
  never contacted.

## Deferral

- When Cleared by or Approved fingerprint is `PENDING`, the gate defers: the supervised run on the
  real list waits for Isaac (charter N3).
- Anything a run cannot decide by itself (unreadable shortlist, unknown action) is escalated to
  Isaac, not guessed.
- Applying to a job stays a human action outside this project; it is not deferred to a later
  version of the agent.
