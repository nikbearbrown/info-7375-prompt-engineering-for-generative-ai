# 01 · Brief

> **State: drafted by Claude Code from [PROJECT-BRIEF.md](PROJECT-BRIEF.md), the contract and the build record, on 2026-12-18. The author must read it, correct it and own it.** Lines marked **[AUTHOR]** can only be answered by the author. Nothing here was written before the build; see [06-premortem.md](06-premortem.md).

## The need

Most home pages have accessibility failures that automated checkers can detect. Checkers list them and stop. Overlay widgets claim a one-line fix and have drawn enforcement action. Research systems repair violations but are not tools a small team can run. A small web team lacks a tool that fixes the source, proves each fix, and lets a person decide. The figures behind this are in [SOURCES.md](SOURCES.md) (film facts) and are quoted from the film, not re-checked here.

## Who owns it, and who is affected

| Role | Who | Status |
|---|---|---|
| Owner and sole approver of every pull request this project opens | The author, Shubham Bagwe (course project, INFO 7375) | stated by the author's own configuration (`approverId` is fixed in the gate configuration, not taken from a request) |
| Owner of any repository the agent would be pointed at in a pilot | Not identified | **[AUTHOR]** No maintainer has been asked and none has consented. Consent "cannot be generated as fixture text" (Chapter 15). Until a maintainer says yes, the evaluation is restricted to synthetic local pages and the pilot is not done. |
| People affected if it works | Blind and keyboard-only users of the fixed pages; the maintainers who receive pull requests (only in a pilot) | |
| People affected if it fails | A maintainer who receives a wrong pull request; a site visitor if a wrong fix is merged; anyone whose data is on a scanned page and is sent to the model provider | see [02-data-boundary.md](02-data-boundary.md) |
| Third party that receives page and repository text | The model provider (Anthropic API), when a real run is done | no real run has been done |
| How an affected person can contest a result | Close or refuse the pull request; the maintainer decides what is merged; the agent cannot merge. A refused fix is never offered again. | **[AUTHOR]** add the contact route you would give a maintainer |

## What success looks like

Targets from the film. They are **targets, not results**; nothing has been measured:

- at least 80% of held-out violations fixed (judged by axe and screenshot comparison);
- no new violations and no broken layouts on held-out pages;
- at least 7 of 10 pull requests accepted by maintainers (step 5).

Success the build has actually shown, on local fixtures only: the contract holds under its tests, the permission policy denies every attack variant in the scripted controlled failure, and each review finding was fixed test-first. See [07-evidence.md](07-evidence.md).

## What it is not for

No overlay widget. No auto-merge, and no merge method at all. No personal data. No claim of legal compliance and no guarantee against lawsuits. Not a replacement for a person who uses a screen reader: whether alt text is meaningful is not something axe can judge.

## What would make it inappropriate

- No consenting owner for the target repository, or a site whose terms forbid automated scanning.
- A scanned page that carries personal data (nothing in the code detects it; see [02-data-boundary.md](02-data-boundary.md)).
- Use without the human gate, or on a repository that lacks branch protection on the base branch (the agent's own checks are the first line, the protection is the backstop).
- Relying on a clean re-scan as proof of accessibility or compliance. It means axe found nothing on the pages and viewports scanned.
- Pointing it at pages the owner has not put on the allow-list, or at a private network.
