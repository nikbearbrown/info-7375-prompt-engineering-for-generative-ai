# Data boundary: what data comes in, how it is labeled, and where it stops

Written 2026-12-08, before the supervised run (JS5), from [REGISTER.md](../REGISTER.md),
[GATE.md](../GATE.md) and [PERSONAL.md](../PERSONAL.md); I read and approved it on 2026-12-08 ("Yes, commit"). The full row
by row inventory, with retention and deletion for every file and place, is REGISTER.md's Data section; this page says
where the line is drawn and why.

## Sources

| Source | What comes in | Label | Provenance |
|---|---|---|---|
| Ashby, `api.ashbyhq.com` (OpenAI) | the board's public job postings | public | each answer saved gzipped with its SHA-256 and the time it arrived, under `runs/` or `js5/runs/` |
| Greenhouse, `boards-api.greenhouse.io` (Verkada, and one made-up board that fails on purpose) | the same | public | the same |
| Lever, `api.lever.co` (Palantir) | the same | public | the same |
| `persona/jane-doe.json` | Jane Doe's profile | synthetic | written for the course; marked fictional in the file |
| test fixtures and the two tricks | made-up postings and answers | synthetic | made for the tests; the tricks' ideas and labels are mine ([APPROVAL.md](../APPROVAL.md), rule 8) |
| my decision records and my notes | approvals, refusals, reasons and review times in the gate's records; my Frictional notes | personal | written by me through the gate's commands or in chat, kept word for word |
| my labels, verdicts and sign-off | my 20 labels for the evaluation cards, my verdicts on the outside review, my sign-off | public: judgments about public postings for a fictional applicant, published by me (REGISTER.md's label policy) | written by me, kept word for word. *Updated 2026-12-12: this row and the one above were one row that labeled my labels personal, while REGISTER.md labels them public; Claude Code split it to match the register.* |
| my private folder | my real résumé values, my applications list, the daily digest | personal | outside every repo, on this laptop only ([PERSONAL.md](../PERSONAL.md)) |

The board list is [boards.json](../boards.json). The three hosts are the only ones the agent may reach: GET only,
no redirects followed, no cookies or keys, at most 10 requests a run ([GATE.md](../GATE.md)).

## Labels

The course brief has three labels: public, synthetic and personal. Chapter 15 adds internal and unknown. This
project has no internal data (no employer or school system is read). Unknown appears only where I cannot know the
answer: how long Anthropic, the job boards and Claude Code's own transcript folder keep what they hold
(REGISTER.md, Places). Each label follows the real policy, not the label most likely to pass: my decision records and
my Frictional notes are labeled personal even though I publish them, because they are about a real person.

## Access

- **The agent** reads the three board hosts and the files under its read roots, and writes only under its write roots:
  `runs/`, `state/`, `js5/approvals/`, `js5/queue/` and `js5/runs/`. These are checked in code (`policy.Files`):
  `..`, look-alike folders and symlinks are refused ([GATE.md](../GATE.md)).
- **Private mode** reads and writes only my private folder, and refuses Jane's profile; the course loop refuses mine
  ([PERSONAL.md](../PERSONAL.md)).
- **Claude Code** works on this laptop with the files I open to it. Our conversations go to Anthropic under
  Northeastern's Claude plan (REGISTER.md, Places).
- **Publishing:** only I push to GitHub or upload to Canvas.

## Retention and deletion

As in REGISTER.md, in my words:

- saved board answers: kept through grading for audit; local working copies deleted 30 days after grading;
- gate records: kept through grading and 90 days after, then local copies deleted where possible;
- Jane's queue: kept as written while the course runs, then the whole folder is deleted by hand;
- private folder: résumé kept while I use it; digest outputs deleted after 30 days.

Anything committed stays in git history and on GitHub, and submitted zips stay on Canvas.

## Exclusions: what never crosses into the repo

- Personal information about other real people: applicants, recruiters, employees (REGISTER.md, Never).
- My private folder: no file of it is committed. Every file private mode writes carries a marker line, and a test
  fails if any file in the repo holds it ([PERSONAL.md](../PERSONAL.md)).
- My name, email, phone and links are not in my private profile at all, so they cannot leak from it.

## What this boundary constrains

The [action-surface map](action-surface-map.md) follows from this page: the agent can read only the sources above,
write only under its write roots, and send nothing anywhere, because no source or destination outside this page
exists for it.
