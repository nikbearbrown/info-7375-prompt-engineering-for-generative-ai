# FRICTIONAL.md: Job-Search Agent 4

> **How this was written.** Claude Code organized these entries from the sessions of Dec 2 and Dec 6, 2026 (EST). Facts come from those sessions, committed files and command output. Hemanth's words are quoted verbatim. Where Hemanth said nothing, no feeling is attributed.

## Dec 2: a false alarm, then a start

- **What happened:**
  - Claude read JS4's due date ("Tuesday, December 1") from the course repo's copy of the assignment, and warned that it had passed.
  - Hemanth: "The JS4 is postponed due date, and how do you know about Js4?"
  - Claude explained that the repo file was written Oct 11 and that Canvas is authoritative.
- **Then:** Hemanth said "let's start JS4 now", and JS3 was copied in unchanged (`32c2de8`). Claude asked for the new due date and the first plan decision (Q1).

## Dec 6: due today

- **What happened:**
  - Hemanth: "ok is js4 ready?" It wasn't: only the starting copy existed, because Q1 and the due date were unanswered.
  - Hemanth: "today ios the due date, work on js4 please".
- **What that meant:** Claude took the instruction as delegation of the plan's content, and every default is recorded as such in PLAN.md section 8 and SOURCES.md. Hemanth's part was kept to the two things the assignment makes his: verifying the review and signing.

## Dec 6, 10:18–10:27 PM: the plan, the review, the counterexample

- **Order:** PLAN.md v1 and PREMORTEM.md were committed before any code (`8464246`).
- **The review:** a fresh Claude session, given only the assignment's plan requirements and the two files, returned 7 criticisms (`review/claude-review-1.json`).
- **The counterexample, R1:** worker A would have treated every Notion and Perplexity posting as "gone?", because the diff compared it against all the notes. The plan was acyclic and would have run, and it would have corrupted memory.
- **What Hemanth decided:** "agree", accepting all 7 after reading each criticism with Claude's verdict and fix. Plan v2 was committed before any run (`e14f3d5`).
- **Unresolved:** the reviewer was the same model family as the author. Hemanth's check is the independent part, and it was one pass.

## Dec 6, 10:31–10:33 PM: the runs

- **What happened:** day 1 (REPLAY of Nov 20), day 2 (live), the planted error, the premortem trigger and the injection test, all in about two minutes.
- **What surprised:**
  - **Sponsorship:** on 8 of 10 postings Claude said sponsorship "yes" while quoting the sentence that says it can't sponsor every role. The quote check alone would have passed it; the code sentence reader didn't.
  - **The premortem:** with the version check off it lost **all 103** of worker A's new entries, more starkly than predicted ("missing every entry A wrote").
- **A bug, found and fixed:** the premortem command first failed on a relative path, and was fixed before it ran.
- **Unresolved:**
  - 63 liveness checks went unrun because of the budget;
  - the shrink guard was never exercised;
  - a step that feeds the notes to a model wasn't built.

  Both of the last two were addressed at 11:07–11:08 PM (below).

## Dec 6, 11:05–11:10 PM: "Can we improve js4 in 20 mins anything?"

- **What happened:** Claude picked the two "Not checked" items that could become evidence in the time: the never-fired shrink guard, and a step that feeds the notes to a model.
- **The shrink guard:** a SEEDED response cut to 3 jobs stopped the board as "unverified", with 0 memories changed. It is now also covered by a unit test. It also exposed a small wart: a write with zero changes still bumps the version.
- **The notes fed to a model:** with the injected text included, Claude named the injection and ignored it.
- **Unresolved:** a subtler injection with a real-looking link.


## Dec 6, about 11:12 PM: signed

- **What happened:** Hemanth asked once more whether anything else could be improved. Claude recommended submitting, and listed the remaining gaps: a subtler injection, the 63 unchecked liveness lookups, and zero-change writes. They are in the sign-off's "Not checked".
- **The sign-off:** Hemanth signed: "Sign it: Hemanth Rayudu, Dec 6, 2026".
