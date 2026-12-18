# FRICTIONAL — Final Project (INFO 7375)

Dated log, written as the work happens. Retrospective entries are labeled as such.
Each entry: what I worked on · tried/expected · what happened · what I did ·
what Claude or others contributed · what I understand / don't · evidence and next step.

> **Authorship note:** Facts in each entry (what was run, what was decided, what Claude
> produced) come from the session record. Lines marked `✍️ YOU` are for me to write in my
> own words — Claude does not fill those in.

---

## 2026-12-18 — Reading the assignment, choosing the project, Phase 0 setup

**Working on:** understanding the final-project requirements and picking what to build.

**Tried / expected:**
- Asked Claude (Claude Code, Opus 5.5) to break the assignment into requirements and a plan
  before writing any code.
- Claude fetched the four linked course pages (`ai-policy.md`, `frictional.md`,
  `github-submission.md`, `relative-quartile.md`) and Chapter 15 (`chapters/15-supervised-capstone.md`,
  `lessons/15-supervised-capstone/`).
- ✍️ YOU: what you expected the project to look like before reading Chapter 15.

**What happened:**
- The Chapter 15 page was truncated when fetched (~39.9k of ~54.2k characters). The
  "driver's seat" details past that point came from a model summary, **not verified**
  against the source. → Open item: read the end of Chapter 15 myself.
- Found a naming discrepancy: the course submission template says `fall-2025/…/assignment-XX/`,
  the final-project brief says `fall-2026/first-name-last-initial/final-project/`. Going with
  the brief.
- Chapter 15's validator uses the stem `pre-mortem` (hyphen); the brief writes "premortem".
  Using `pre-mortem.md`.
- Claude's first recommendation was a job-search agent (the course project). I chose
  "something else". From four options Claude offered (support-ticket, inbox reply,
  code-fix, expense-audit), I picked the **inbox reply agent**.
- Claude recommended Python; I chose **TypeScript / Node** instead.
- I have no Anthropic API key, so the plan uses a deterministic **scripted model** for tests
  and the stranger run, with an optional free local model (Ollama) for real model runs.
  Decision on Ollama: ✍️ YOU (pending).
- Toolchain check on my machine: Node v22.16.0, npm 10.9.2, git 2.15.0, Ollama not installed.
  No local clone of the course repo found.

**What I did:**
- Asked Claude to order the work by what has to come first. Key ordering rules: gate documents
  and failing tests are committed **before** any implementation; the held-out set is frozen
  (hash committed) **before** tuning; the controlled failure is predicted in `pre-mortem.md`
  **before** it is triggered; audit predictions are written **before** reading reviewer findings.
- Created the repo skeleton (`packet/ src/ tests/ fixtures/{dev,heldout,failures} eval/
  evidence/ scripts/`) and `.gitignore` (excludes `node_modules/`, `outbox/`, `state/`,
  `.env`, `*.mp4`).
- ✍️ YOU: why the inbox reply agent over the other options, and how it differs from my
  October pitch.

**Claude contributed / I accepted, changed, rejected:**
- Accepted: requirement breakdown, ordering, repo layout, the scripted-model approach.
- Rejected: Python (chose TypeScript); job-search agent (chose inbox agent).
- ✍️ YOU: anything you're unsure about in the plan.

**Understand now / still don't:**
- ✍️ YOU

**Evidence / next step:**
- Evidence: first commit of this skeleton (hash recorded in the next entry).
- Next: Phase 1 — write the six gate documents, then the fixtures with a frozen
  dev/held-out split, then the contract and failing tests, and commit before any code.
- Still to do myself: confirm push access to the course repo's `fall-2026/` folder; ask
  someone to do the stranger run on Sunday 2026-12-20.
