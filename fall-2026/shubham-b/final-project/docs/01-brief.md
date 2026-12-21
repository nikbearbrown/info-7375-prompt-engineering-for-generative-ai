# 01 · Brief

> **State: drafted by Claude Code from [PROJECT-BRIEF.md](PROJECT-BRIEF.md), the contract and the build record, on 2026-12-18. The author, as project owner, is responsible for reviewing, correcting and owning its content.** The two lines that only I could answer, the pilot owner and the contact route, were completed on 2026-12-20 with wording I supplied, consistent with the record: no pilot exists and no maintainer has been contacted. Nothing here was written before the build; see [06-premortem.md](06-premortem.md).

## The need

Most home pages have accessibility failures that automated checkers can detect. Checkers list them and stop. Overlay widgets claim a one-line fix and have drawn enforcement action. Research systems repair violations but are not tools a small team can run. A small web team lacks a tool that fixes the source, proves each fix, and lets a person decide. The figures behind this are in [SOURCES.md](SOURCES.md) (film facts) and are quoted from the film, not re-checked here.

## Who owns it, and who is affected

| Role | Who | Status |
|---|---|---|
| Owner and sole approver of every pull request this project opens | Shubham Bagwe (me; course project, INFO 7375) | stated by my own configuration (`approverId` is fixed in the gate configuration, not taken from a request) |
| Owner of any repository the agent would be pointed at in a pilot | None | No maintainer-owned pilot was authorized or conducted. No maintainer has been asked and none has consented. Consent "cannot be generated as fixture text" (Chapter 15). The project remains restricted to synthetic local pages and controlled test repositories, and the pilot is not done. |
| People affected if it works | Blind and keyboard-only users of the fixed pages; the maintainers who receive pull requests (only in a pilot) | |
| People affected if it fails | A maintainer who receives a wrong pull request; a site visitor if a wrong fix is merged; anyone whose data is on a scanned page and is sent to the model provider | see [02-data-boundary.md](02-data-boundary.md) |
| Third party that receives page and repository text | The model provider (Anthropic API), when a real run is done | on 2026-12-20, nine attempts sent synthetic fixture pages from my private throwaway repository to the API: six runs with model output (five before the audit fixes A-1 to A-4, one after them, `run_da85439dbfcc`) and three attempts the API rejected before any model output ([07-evidence.md](07-evidence.md)); no real website or maintainer-owned repository has been sent |
| How an affected person can contest a result | Close or refuse the pull request; the maintainer decides what is merged; the agent cannot merge. A refused fix is never offered again. | Not applicable at this stage. No maintainer-owned pilot has been selected, and no maintainer contact or consent has been established. |

## What success looks like

Targets from the film. They are **targets, not results**; nothing has been measured:

- at least 80% of held-out violations fixed (judged by axe and screenshot comparison);
- no new violations and no broken layouts on held-out pages;
- at least 7 of 10 pull requests accepted by maintainers (step 5).

Success the build has actually shown, on local fixtures only: the contract holds under its tests, the permission policy denies every attack variant in the scripted controlled failure, and the fixes for the 2026-12-18 review findings were written test-first and seen failing first, except `test/release.test.ts`, which was written after the code and never seen failing; the later fixes (R3 after the stranger run, and A-1 to A-4 after the final audit, 2026-12-20) had their tests written after the code ([07-evidence.md](07-evidence.md#red-first-each-fix-was-seen-failing-before-it-passed)). Beyond the fixtures, on synthetic pages in a private throwaway repository only: four real-model proposals that the re-scan verified, each of which reached the gate. Three led to a signed decision (two refusals and one approval); in the fourth (`run_00707753f5c2`, before the ADR-0022 gate fix) my Refuse was rejected by the gate and no decision was recorded. One pull request was opened into a fixture branch after the approval. These are single runs, not a rate. See [07-evidence.md](07-evidence.md).

## What it is not for

No overlay widget. No auto-merge, and no merge method at all. No personal data. No claim of legal compliance and no guarantee against lawsuits. Not a replacement for a person who uses a screen reader: whether alt text is meaningful is not something axe can judge.

## What would make it inappropriate

- No consenting owner for the target repository, or a site whose terms forbid automated scanning.
- A scanned page that carries personal data (nothing in the code detects it; see [02-data-boundary.md](02-data-boundary.md)).
- Use without the human gate, or on a repository that lacks branch protection on the base branch (the agent's own checks are the first line, the protection is the backstop).
- Relying on a clean re-scan as proof of accessibility or compliance. It means axe found nothing on the pages and viewports scanned.
- Pointing it at pages the owner has not put on the allow-list, or at a private network.
