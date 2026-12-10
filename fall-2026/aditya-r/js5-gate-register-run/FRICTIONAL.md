# FRICTIONAL — Job-Search Agent 5

**Student:** Aditya Raj (`aditya-r`) · **Assignment:** JS5, *The Gate, the Register, and the Supervised Run*

## How to read this log

- **Whose observation.** Each entry says who observed what:
  - **[Claude]** marks what Claude Code (model `claude-opus-5-5`, in Aditya's Claude Code session) observed, tried or decided as a routine implementation step.
  - **[Aditya]** marks what Aditya observed or decided. His entries come from his own review reply. Claude Code does not write his experience for him (course [frictional.md](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/frictional.md): "AI can organize your notes; you must supply the actual experience").
- **Dates.** UTC, with US Eastern time where it helps. The session began on the evening of 2026-12-09 ET, which was 2026-12-10 UTC.
- **Evidence.** Commit hashes are added once the commit exists. A commit cannot contain its own hash.
- **What is excluded.** Private conversation text stays local. Where a prompt matters, it is quoted only as a short, dated excerpt.

---

## Entries

### 1. The old course checkout could not be used as a Git repository [Claude] — 2026-12-10 03:4x UTC

- **Context:** the JS4 folder `~/Desktop/Job Search Agent 4/course-repo` was the only local copy of JS1–JS4.
- **Expected:** a working Git checkout.
- **What happened:**
  - `.git` is a file that points to `…/Job Search Agent 3/course-repo/.git/worktrees/course-repo`. That folder no longer exists.
  - `git status` printed `fatal: not a git repository`.
- **Checked:**
  - Made a fresh blobless, sparse clone of the course repository under `Job Search Agent 5/course-repo` (`origin/main` at `d0cac55c`).
  - `diff -rq` between the clone's `fall-2026/aditya-r/js{1,2,3,4}-*` and the old local files: identical. The only difference is JS4's untracked local `build/` folder.
- **Change / decision:**
  - The old folder is read only. Every inherited file is copied with `git show <rev>:<path>` from the posted history, not from the broken folder.
  - Each file's revision and sha256 are listed in [`MANIFEST.sha256`](MANIFEST.sha256).
- **Result:** the provenance is a real Git revision for every inherited file:
  - JS3 at `a87097d7`, tree `46d8511f`;
  - JS4 at `936294af`, tree `6a84a0a2`.
- **Unresolved:** nothing for the files. The old folder's broken pointer was left as it was (not mine to repair).

### 2. Guidance I could not read in full [Claude] — 2026-12-10

- **The assignment PDF:** it is 4 pages. Its last sentence is cut off at "misrepresenting what you" (page 4). The end of the AI-use paragraph is therefore not available to me.
- **Madison:** the PDF says "[Madison repository link: instructor to confirm]". There is no link, so Madison was not used.
- **The course pages were readable** in the fresh clone at `origin/main` `d0cac55c`:
  - `prerequisites/ai-policy.md`, `frictional.md`, `github-submission.md`, `relative-quartile.md`;
  - `docs/instructor-decisions.md`;
  - Chapters 13–15;
  - Lesson 15 `code/main.py` (the packet validator).
- **The AI-policy video was not watched.** I read only its course summary page.
- **The Reallocation Engine was not used.**

### 3. "premortem" or "pre-mortem"? [Claude] — 2026-12-10

- **The conflict:**
  - the PDF lists `premortem`;
  - Chapter 15's `validate_packet` requires the stem `pre-mortem`.
- **Decision:** the packet file is named `packet/pre-mortem.md`, so the course validator can check it. The README calls it "the premortem".

### 4. Priya has no work authorization on record [Claude] — 2026-12-10

- **Expected:** an "explicit work-authorization mismatch" eval case needs a stated fact about Priya to mismatch against.
- **What happened:**
  - The persona (`resume/priya-nair.resume.example.json`, sha256 `a4fdbc96…`) has no authorization field.
  - JS4 PLAN.md says "no visa status stated".
- **Change:**
  - I proposed a **synthetic supplement**, `persona/js5_supplement.json`. It says Priya is not a U.S. citizen or permanent resident, needs employer sponsorship now or in the future, and has no security clearance.
  - It is labeled fictional, and as a JS5 addition, not a JS1 fact.
- **Unresolved:** this is a persona decision, so it is **Aditya's**. It is on the consolidated review card.
  - If he rejects it, the authorization rule has nothing to compare against.
  - Explicit requirements would then become questions for a person, not skips.

### 5. The two "genuine positives" ask for 5+ years [Claude] — 2026-12-10

- **Context:** these are the only frozen-filter keeps on 2026-12-06 that say "remotely in the United States":
  - `greenhouse:figma:6233043004` (AI Engineer, Internal Tools);
  - `greenhouse:figma:5551532004` (Software Engineer – Machine Learning).
- **Expected:** clean positives.
- **What happened:** both postings say "5+ years". Priya has an 8-month co-op.
  - Aditya labeled both `yes` in JS3: S43 and S05 in `js3-filter-tool-score/labels/dev_labels.csv` at `a87097d7`.
  - His v1.1 decision cut the 5+-years penalty from −3 to −1.
- **Decision (routine):** years are a displayed flag (`YEARS_ABOVE_PRIYA`), **not a skip**. Skipping on years would silently overrule his recorded judgment.
- **Unresolved:** whether he still holds that view. It is on the review card.

### 6. Aditya's own JS3 label changed an expected disposition [Claude] — 2026-12-10

- **Context:** `ashby:notion:e32799d2…` is "Software Engineer, New Grad (Dec 2026)".
- **Expected:** a graduation-window skip, since Priya graduated in 2025-12.
- **What happened:** Aditya's A4 audit label (A02, `unsure`) points out that the posting has two wordings:
  - "graduate in December 2026";
  - "graduate by Dec 2026".
  The second includes Priya.
- **Decision:** the expected disposition is **DEFER** (`GRAD_WINDOW_CONFLICT`), not skip. It was frozen that way before any code was written.

### 7. A non-breaking hyphen hides an on-site requirement [Claude] — 2026-12-10

- **Where:** reading `greenhouse:databricks:8760167002` to label it.
- **What happened:** "includes periodic on‑site work" uses U+2011 (non-breaking hyphen). A rule written as `on-?site` does not match it.
- **Change:** APPROVAL.md §12 says the screen folds U+2010–U+2015 and U+2212 to "-" before matching. A test is planned for that exact sentence.

### 8. `isRemote` is nearly meaningless on the Notion board [Claude] — 2026-12-10

- **Observation:** in the 2026-12-06 Notion capture, 107 of 177 postings have `isRemote: true` together with `workplaceType: "Hybrid"`. Only one has `workplaceType: "Remote"`.
- **Use:**
  - The controlled failure (a reader that trusts `isRemote` alone) is realistic, not contrived.
  - It is Aditya's own JS4 point: "Looking only at the remote flag would have produced a confident answer to the wrong question" (JS4 FRICTIONAL, at `936294af`).

### 9. A bug in my own scan [Claude] — 2026-12-10

- **What happened:** my throwaway authorization scan used `OPT\b` with no leading `\b`. It matched "ad**opt**" in dozens of sales postings.
- **Effect:** it was an exploration script, so no result was affected.
- **Lesson carried forward:** the real authorization rule anchors both ends. The eval set includes a "sponsorship" false friend (`5426468004`, "gain sponsorship for enterprise wide deployments").
