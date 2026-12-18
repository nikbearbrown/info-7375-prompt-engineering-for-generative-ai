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
  Decision on Ollama: no — fixture-only for now (see "In my own words").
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
- Committed the skeleton as `a6670df` (2026-12-18 03:40 -0500), already under
  `fall-2026/omkar-s/final-project/` so the history carries into my GitHub repo.

**Claude contributed / I accepted, changed, rejected:**
- Accepted: requirement breakdown, ordering, repo layout, the scripted-model approach.
- Rejected: Python (chose TypeScript); job-search agent (chose inbox agent).

**In my own words (2026-12-18):**

My October pitch was a job-search agent, which is what the course mostly builds toward. When I sat down to plan the final project, I wanted to try something different instead of just extending that same idea. Claude gave me a few options, and I picked the inbox reply agent because email feels like a much more natural place to test strict boundaries—like keeping untrusted messages from triggering bad actions or sending anything before I actually approve it.
I went with TypeScript on Node 22.16.0 (npm 10.9.2) instead of Python because that's what I wanted to build it in, and Claude suggested `zod`, `vitest`, and `tsx` to handle validation, testing, and running the scripts.
A few things I'm still figuring out:

* I'm keeping it offline with `ScriptedModel` so I don't need an API key or a local model download. That means all default runs are fixture outputs, which is honest and repeatable, though it won't show how a real LLM reacts to prompt injection.
* I still need to read the rest of Chapter 15 directly since it got cut off—I want to double-check the exact wording for the sign-off and driver's seat parts before writing those.
* Git on my machine is 2.15.0, which is pretty old, so I'm keeping an eye on that in case anything acts weird.
* I want to trace through how the SHA-256 hash binding works in practice once we actually write the contract tests.

Where things stand right now:

* Ollama: Skipping it for now. Keeping everything fixture-only with `ScriptedModel`, and I'll be upfront about having no live-model runs in `data-boundary.md` and `evidence.md`.
* GitHub repo: Putting this in my own GitHub repo under `fall-2026/omkar-s/final-project/` (not the course repo). I still need to double-check that everything is set up and I can push cleanly.
* File names: `Salian_Omkar_INFO7375_FinalProject.zip` for Canvas and `fall-2026/omkar-s/final-project/` for GitHub.
* Stranger run (Sunday afternoon): Nobody locked in yet. I'll ask a classmate or friend to run it from the README—if no one is free, I'll do a clean-clone run myself and document it honestly in `STRANGER-RUN.md`.

**Evidence / next step:**
- Evidence: commit `a6670df` (skeleton).
- Next: Phase 1 — write the six gate documents, then the fixtures with a frozen
  dev/held-out split, then the contract and failing tests, and commit before any code.
- Still to do myself: set up my own GitHub repo and confirm I can push; ask
  someone to do the stranger run on Sunday 2026-12-20.
