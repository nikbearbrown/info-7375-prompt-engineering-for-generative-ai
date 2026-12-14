# Transfer reflection

*Sreevarshan Sathiyamurthy, 2026-12-13.*

**Attribution.** The positions in this reflection are mine. I confirmed the five answers it is built on on 2026-12-13. Claude (Claude Code) drafted the wording from those answers and from the project's verified results. Earlier Claude drafts are in Git history (see `SOURCES.md`).

## What changed through the project

I started JS5 with 47 real postings that I had saved from three public job boards in earlier assignments. The question was when an agent should be allowed to act on them. By the end, my answer was much narrower than the plan.

The gate skipped 17 of the 22 adversarial evaluation cases, a strict skip rate of 77.3%. On the real saved postings it proposed nothing. The liveness evidence was from 2026-11-30, older than the 72-hour limit, so the system deferred instead of approving something it could not support. I now see that as the correct outcome, not a failure.

The most important change came from the review. A hand-written production approval file was accepted as if I had approved it (finding R1). The code cannot know who wrote a file. So I chose NARROW: rule 16 now refuses every production approval record, and the agent is limited to offline analysis, recommendations and clearly labelled synthetic demonstrations.

The controlled failure showed the other half of the same idea. One posting id in an approved TEST proposal was changed while the title stayed the same, stripe 8243617 replaced by 7983456. The old approval's fingerprint no longer matched, the gate refused it, and an independent checker caught the change. Recovery needed a new TEST proposal and a new TEST approval record.

## Would I rely on this agent for my own job search tomorrow?

Yes, but only for offline job filtering, organizing evidence and making recommendations. I would not authorize it to apply for jobs, send messages or emails, or act on its own. Two of its limits show why:

- it could not read the descriptions of the 33 Greenhouse postings, so it does not know their sponsorship requirements;
- it treats generic "must be authorized to work" wording as unverified, not as an answer.

## One task I would delegate more readily

Repetitive technical verification: running the automated tests, checking evidence integrity, validating document links and verifying the submission archive. These checks are scripted and repeatable, and a failure is obvious when it happens.

## One task I would keep practising myself

Examining recommendations against their original evidence. That means understanding why a decision was made and deciding whether the supporting information is enough. The tests cannot do this for me. Claude wrote both the expected outcomes and the code, so 22 of 22 matching shows that the two agree, not that either is right.

## What I learned about evidence, authorization and supervision

The most important lesson for me: **an AI system cannot establish genuine human authorization just because an approval file exists.** A human approval has to be trustworthy, and it has to be bound to the exact proposed action. The fingerprint does the binding. Rule 16 is the honest answer while trustworthiness cannot be proven: it refuses, and it is not a form of authentication.

I also learned to keep passing tests apart from proven correctness. On 2026-12-08 I ran the complete test suite myself in Terminal on my Mac:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider
```

The result was 446 passed in 13.87 s. Claude Code wrote those tests, not me. Running them shows the code behaves as the tests expect. It does not show that the tests cover every case. My review of the 16 findings was likewise based on their summaries and supporting reports, not on inspecting every change. For the final sign-off, I withheld production authorization.

**Where the evidence is.**

- The runs and the controlled failure: [evidence.md](evidence.md).
- The review findings: [audit-note.md](audit-note.md).
- The gates and rule 16: [gates.md](gates.md#approval-rules-0-16).
- The decision: [../DECISION.md](../DECISION.md).
- The sign-off: [../SIGN_OFF.md](../SIGN_OFF.md).
