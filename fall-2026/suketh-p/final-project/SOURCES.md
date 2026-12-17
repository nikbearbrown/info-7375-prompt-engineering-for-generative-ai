# Sources · Fine Print

Drafted by Claude Code on 2026-12-17 from the record. **The student has not yet confirmed it.** Section 4 holds the student's review of the job boards' terms and their decision about what stays public, which is **not yet carried out**. Two things are not yet recorded: how the labels were filled in, and the demo recording.

This page lists what Fine Print is built from, what the student wrote and decided, what Claude contributed, and the third-party material with its licence. Each row names where the record shows it.

## 1. What Fine Print is built from

| Source | What it gave Fine Print | Where the record shows it |
|---|---|---|
| The student's JS5 folder, `fall-2026/suketh-p/js5-gate-register-run` at commit `41098bdf` | 24 files carried byte for byte: 13 in `jobwatch/` (the parser, filter v0.2, the quote check, the HTTPS GET), 9 test files, 1 variant and the JS5 persona `persona/alex_morgan.json` | [CARRIED.json](CARRIED.json); `scripts/check_carried.py` prints "24 of 24 checks passed" |
| The October pitch, "Fine Print" (`fall-2026/suketh-p/final-project-film/` at commit `74da159c`, branch `final-project-film-2`) | The project's idea and name | [PROJECT-BRIEF.md at 74da159c](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/74da159c/fall-2026/suketh-p/final-project-film/PROJECT-BRIEF.md); [packet/brief.md](packet/brief.md) |
| The course: the assignment brief and Chapter 15 | The requirements, the ten packet documents, the three devices | `assignments/assignment-final-project.md` and `chapters/15-supervised-capstone.md` in the course repository |
| Nine public job boards, each downloaded once on 2026-12-13 (run `2026-12-13-capture-1`) | The 60 sampled postings (30 development, 30 held-out) | [approvals/REQUEST-C1.md](approvals/REQUEST-C1.md); [eval/SAMPLE.md](eval/SAMPLE.md) |
| Five of those boards (Notion and OpenAI on Ashby; Anthropic, Figma and Stripe on Greenhouse), asked again about 14 held-out postings on 2026-12-15 (L1) and 2026-12-17 (L2) | Whether each posting was still open before the gate | [approvals/APPROVALS.md](approvals/APPROVALS.md) |
| Alex, a fictional applicant | The background every rule compares a posting with | [persona/alex_background.json](persona/alex_background.json) |
| Claude, model `claude-opus-5-5`, through Claude Code's `claude -p` (version 2.1.291) | The readings of the postings in the live runs | 121 saved replies in `runs/*/replies/`, each naming that model and version |

## 2. What the student wrote and decided

| What | Where | Notes |
|---|---|---|
| The twelve rules and the five contract test cases | [CONTRACT.md](CONTRACT.md) | "The words are the student's", with the changes they approved, each dated |
| The five contract tests, committed failing before the code they test | [tests/test_contract_student.py](tests/test_contract_student.py) | Commit `80dfb316`, 2026-12-13 14:17 EST |
| The premortem | [packet/pre-mortem.md](packet/pre-mortem.md) | Commit `5eb5ed34`, before any Phase 2 code. "The words are the student's" |
| The labels for the 60 postings and for the controlled-failure posting | [labels/labels.tsv](labels/labels.tsv); [eval/controlled-failure/student-label.tsv](eval/controlled-failure/student-label.tsv) | Commits `8d8d0366` and `bfbf4076`, 2026-12-14 10:07 EST, before any model call. How they were filled in: section 4 |
| Alex's assumptions: work setting, citizenship, clearance, F-1 with OPT dates, sponsorship, earliest start | [persona/alex_background.json](persona/alex_background.json) | Quoted in the student's words. The experience values were made up by Claude Code after the student chose "Make them up" (commit `07ad8d20`) |
| Every approval of a live step, in their own words | [approvals/APPROVALS.md](approvals/APPROVALS.md) | Each recorded word for word |
| The choices that changed the build: "Only ML and data", "Yes, cover them" (rule 3's words), "Yes, make both" (fp-2), "Try another fix" and "Build it" (fp-3), "Freeze fp-3" | [CONTRACT.md](CONTRACT.md); [eval/PROMPT-LOG.md](eval/PROMPT-LOG.md); [approvals/APPROVALS.md](approvals/APPROVALS.md) | Each is the student's answer to a question Claude Code asked |
| The 14 gate verdicts, 2026-12-17 | [approvals/APPROVALS.md](approvals/APPROVALS.md), section L2; [proposals/decisions.jsonl](proposals/decisions.jsonl) | Sent in the chat in their words. APPROVALS.md records that the student ran `review` and `gate-decide` in their own terminal and pasted the output, and that Claude Code ran neither command |
| The audit correction of 2026-12-17: L01 withdrawn from the working shortlist, with the gate's own records left as written | [approvals/APPROVALS.md](approvals/APPROVALS.md), section L2; [shortlist/README.md](shortlist/README.md) | Sent in the chat, received by 12:49:52 EST, and recorded word for word |
| The correction to Memo A: Alex's background is never sent to Claude | [packet/memo-a.md](packet/memo-a.md), section "Correction" | Sent in the same message. Claude Code checked it against the code before correcting the memo |
| The decision, the weights for the nine criteria, and what the student keeps doing themselves | [packet/transfer-reflection.md](packet/transfer-reflection.md) | Sent in the same message, recorded word for word |
| The review of the boards' terms and the decision about what stays public | Section 4 | Sent in the same message |
| The stranger run | [STRANGER-RUN.md](STRANGER-RUN.md) | The student found a classmate who did not help build Fine Print and sent their walkthrough. Claude Code assembled the page around it |
| Frictional | [FRICTIONAL.md](FRICTIONAL.md) | Entry 1 |

## 3. What Claude contributed

**Claude Code** (model `claude-opus-5-5`, in the Claude desktop app), 2026-12-12 to 2026-12-17. All 157 commits that touch this folder up to `2d2f2006` carry its `Co-Authored-By: Claude Opus 5.5` line, and so does the commit that adds this file (`git log -- fall-2026/suketh-p/final-project`).

- **Code and tests.** Everything under `fineprint/` and `scripts/`, and every test except [tests/test_contract_student.py](tests/test_contract_student.py) and the 9 test files carried from JS5. It was written test-first from the plans in [design/](design/README.md). One plan was drafted by a Claude Code background agent ([design/README.md](design/README.md)).
- **The reader's prompt.** `fineprint/prompt.py` and its two changes, fp-2 and fp-3. Claude Code proposed each change. It made each one after the student's answer ([eval/PROMPT-LOG.md](eval/PROMPT-LOG.md)).
- **Readings that are Claude Code's.** Where the student's answers left a choice, the code follows a choice marked "Claude Code's reading" ([CONTRACT.md](CONTRACT.md), [INTERFACE.md](INTERFACE.md)). The student has not ruled on two of them, listed under "Frozen: fp-3" in [eval/PROMPT-LOG.md](eval/PROMPT-LOG.md):
  - a met preference without rule 3's words changes nothing;
  - "deep" before learning, neural or reinforcement names a technique.
- **The six deliberate failure cases.** Claude Code picked them and wrote their PLANTED replies, following three patterns named in the October film's brief (commit `dbeb2826`, [eval/deliberate/cases.json](eval/deliberate/cases.json)).
- **Documents.**
  - Main files: [README.md](README.md), [INTERFACE.md](INTERFACE.md), [design/](design/README.md) and the approval requests ([approvals/](approvals/APPROVALS.md)).
  - Text around the student's words in CONTRACT.md, APPROVALS.md, STRANGER-RUN.md, [shortlist/README.md](shortlist/README.md) and [packet/transfer-reflection.md](packet/transfer-reflection.md).
  - Evaluation pages: [eval/LIMITS.md](eval/LIMITS.md), [eval/PROMPT-LOG.md](eval/PROMPT-LOG.md) and the [controlled-failure casebook](eval/controlled-failure/README.md).
  - Pages written by Fine Print's own commands, which say "nothing here is typed by hand": [eval/SAMPLE.md](eval/SAMPLE.md), the score pages `eval/DEV-1.md` to `DEV-3.md` and [eval/REPORT.md](eval/REPORT.md), and each run's results page.
  - Test material: the SYNTHETIC controlled-failure posting and every PLANTED reply.
  - The packet drafts ([brief](packet/brief.md), [data boundary](packet/data-boundary.md), [action-surface map](packet/action-surface-map.md), [plan](packet/plan.md), [gates](packet/gates.md), [evidence](packet/evidence.md), [artifact](packet/artifact.md), [Memo A](packet/memo-a.md)) and this file.
- **Checks it ran.**
  - The test suite on four Pythons.
  - Fresh-copy and fresh-clone runs of the README's commands.
  - The rechecks of saved records.
  - Link and privacy checks.
  - The logs are in [evidence/](evidence/test-runs/README.md).

**Claude** (`claude-opus-5-5`, through `claude -p`) read the postings in development runs `dev-2` to `dev-4` and in the held-out run. The single call in `dev-1` failed at sign-in. Its replies are saved in `runs/*/replies/`. Fine Print's code decides from those readings. The model's own view of the outcome is never read ([README.md](README.md)).

**Not Claude:**
- the boards' answers;
- the labels (section 4);
- the approvals and the gate verdicts, which are the student's.

## 4. Terms of use, and what is not yet recorded

### The boards' terms of use

The student reviewed them and sent this on 2026-12-17 (received by 12:49:52 EST). It is copied word for word, including the address at the end of its first paragraph:

> I’d keep the 8.5 MB of raw responses, the full-text labelling page, and any saved prompts that contain complete postings out of the public release. Greenhouse documents job-listing reads without authentication. Ashby documents its API for an employer’s own careers page and says it does not support tools that aggregate postings through that endpoint. The guidance and customer terms I reviewed gave me no express permission to republish other employers’ full posting text in this repository. docs.greenhouse.io
>
> The public version can carry the code, synthetic examples, aggregate results, and source links and hashes. I’d keep the original evidence for instructor review through an agreed private channel. That decision also needs to account for earlier published commits containing the raw captures.

**Claude Code's note, 2026-12-17.** Claude Code read the two boards' API pages:
- Greenhouse's job board API page, `docs.greenhouse.io/job-board.html`, says only that submitting an application needs authentication. Claude Code found nothing on it about reusing or republishing postings.
- Ashby's public job posting API page, `developers.ashbyhq.com/docs/public-job-posting-api` (updated 2026-10-23), says a company that hosts its own careers page can use the data to fill that page. Claude Code did not find the statement about tools that aggregate postings on that page, nor anything about republishing. The record does not name the other guidance or customer terms the student reviewed.

**Status: decided, not yet carried out.** Complete posting text sits in three places in this folder:
- the boards' raw answers, `runs/*/raw/`: 19 files, about 8.5 MB, from the capture and the two open-status checks;
- the labelling page, [labels/LABEL-POSTINGS.html](labels/LABEL-POSTINGS.html), about 0.4 MB;
- the saved prompts: each of the 121 files in `runs/*/replies/` keeps the prompt sent to Claude, which holds the whole posting (about 2.5 MB in all).

All three are in commits already pushed to the student's public fork and in the open pull request to the course repository. The README's replay reads the raw capture and the saved replies, so removing them stops the replay from running as written. Shorter quotes from the postings also appear in the results, the review pages and the reports. The decision as sent does not cover those. No file has been removed and no history rewritten. Claude Code will do neither without the student's go-ahead.

### Not yet recorded

- **How the labels were filled in.**
  - The record shows when the label files were committed.
  - It shows that the student attached them in the chat, so Claude Code saw every row before the commit ([eval/LIMITS.md](eval/LIMITS.md), point 8).
  - It does not say how the labels were made. The student's answer goes here.
- **The demo recording.** Not made yet. Its tool, file name and SHA-256 will be added here and in the README.

## 5. Third-party material and licences

| Material | Used for | Licence or terms |
|---|---|---|
| The course repository (a fork of `nikbearbrown/info-7375-prompt-engineering-for-generative-ai`) | This folder's home; the brief and Chapter 15 | MIT, in `LICENSE` at the repository root; `ATTRIBUTION.md` kept. This folder has no licence file of its own |
| Python 3, standard library only | All code and tests | Python Software Foundation License. No other package is imported (checked on 2026-12-17 over every `.py` file outside `runs/`) |
| Claude Code (`claude`, version 2.1.291) and the model `claude-opus-5-5` | Building, and the live readings | Used under the student's Claude account and its terms, not reproduced here |
| Postings from Anthropic, Databricks, Figma, HubSpot, Miro and Stripe (Greenhouse), and from Linear, Notion and OpenAI (Ashby) | The sample, the runs and the open-status checks | The text belongs to each company. No licence was granted. Terms: section 4 |
| `jobwatch/` and the other files carried from JS5 | Parsing, the filter, the quote check, the HTTPS GET | The student's own earlier coursework in this repository |

No other dataset, image, font or recording is used.
