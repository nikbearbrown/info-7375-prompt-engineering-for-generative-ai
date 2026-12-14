# REGISTER.md: the AI-use register for my job-search agent

**Author:** Ashwin Thankachan. R1–R5 are my own words, typed by me in the Claude Code chat on 2026-12-13 shortly
before 14:07 ET and pasted verbatim by Claude Code (the commit time of this file is the record). The headings, and
the file list Claude Code gave me to classify, are Claude Code's. Written before the supervised run.

## Version 4: corrected labels, who controls deletion, and the policy I follow (latest)

My own words, typed in chat on 2026-12-13 shortly before 19:36 ET and pasted verbatim by Claude Code, after Claude Code pointed out three labels in version 3 that conflicted with their contents
and asked who controls deletion in the course repository. Where this differs from version 3, this is the later;
version 3 is kept below unchanged.

### Corrected classifications

* `eval/RESULT*` — Personal for my evaluation judgments, Public for original posting data and Synthetic for planted cases.
* `packet/` — Classify individual files according to their contents rather than assigning one label to the entire folder.
* `CONTROLLED-FAILURE.md` — Personal for my prediction and review, Synthetic for the simulated failure evidence.

### Who controls deletion

I control deletion of my local copies, but the course repository is controlled by its maintainers. I can request removal but cannot guarantee deletion from Git history.

### The policy I follow

I am following the INFO7375 AI policy and the JS5 Privacy and Boundaries section, which require private résumés, contacts, trackers and conversation transcripts to remain local and a fictional persona to be used publicly.

## Version 3: storage, retention, deletion, and pause

My own words, typed in chat on 2026-12-13 shortly before 18:35 ET and pasted verbatim by Claude Code. Earlier versions
are kept below, unchanged. R3 (never), R4 (people, consent and contest) and R5 (deferral) stand as written in
versions 1 and 2.

### Storage, retention and deletion

I follow the course AI policy and the JS5 privacy and data boundaries. My records are classified and managed as follows:

| File or record                     | Classification | Storage        | Retention             | Deletion                              |
| ---------------------------------- | -------------- | -------------- | --------------------- | ------------------------------------- |
| `APPROVAL.md`                      | Personal       | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| `REGISTER.md`                      | Personal       | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| `CONTROLLED-FAILURE.md`            | Synthetic      | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| `README.md`                        | Public         | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| `SOURCES.md`                       | Personal       | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| `SIGNOFF.md`                       | Personal       | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| `FILTER.md`                        | Synthetic      | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| `state/PROVENANCE.md`              | Public         | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| `agent5/` source code              | Public         | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| Test source code                   | Public         | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| Test fixtures                      | Synthetic      | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| Live posting records               | Public         | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| Simulated posting records          | Synthetic      | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| Approval records                   | Personal       | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| Personal reflections and decisions | Personal       | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| Private chat transcripts           | Personal       | Mac only       | 30 days after grading | Manually delete local transcripts     |
| `PAUSED.json`                      | Personal       | Mac only       | Until resumed         | Removed by the resume command         |

For committed records, I will request repository removal where necessary. I understand that deleting a file does not remove its Git history or copies already downloaded by others.

### Rows added for full coverage

My own words, typed in chat on 2026-12-13 shortly before 18:37 ET and pasted verbatim by Claude Code, after Claude Code
listed the tracked files the table above did not clearly cover.

| File or folder                                                               | Classification | Storage        | Retention             | Deletion                              |
| ---------------------------------------------------------------------------- | -------------- | -------------- | --------------------- | ------------------------------------- |
| `config/boards.json`                                                         | Public         | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| `config/filter.json`, `config/budgets.json`                                  | Synthetic      | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| `state/memory.json`, `shared/notes.json`, their event logs and `historical/` | Public         | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| `packet/`                                                                    | Personal       | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| `claims/`                                                                    | Public         | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| `review/`                                                                    | Personal       | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| `evidence/` — test outputs and approval records                              | Personal       | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| `evidence/` — planted demonstrations                                         | Synthetic      | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| `eval/RESULT*`                                                               | Synthetic      | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| `eval/v4/CANDIDATES.md`                                                      | Public         | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| `.gitignore`                                                                 | Public         | Mac and GitHub | 30 days after grading | Local deletion and repository removal |

The classifications apply to the contents of individual files. Personal decisions and approval records remain personal even when included alongside public posting data. The existing Git history and deletion limitations still apply.

### Final rows

My own words, typed in chat on 2026-12-13 shortly before 18:38 ET and pasted verbatim by Claude Code, after Claude Code's
check found the skip-split files uncovered and noted that the demo and failure folders hold copies of real runs.

| File or record                                                      | Classification | Storage        | Retention             | Deletion                              |
| ------------------------------------------------------------------- | -------------- | -------------- | --------------------- | ------------------------------------- |
| `evidence/skip-split-*.md/.json`                                    | Public         | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| Original public posting data copied into `evidence/` and `failure/` | Public         | Mac and GitHub | 30 days after grading | Local deletion and repository removal |
| Deliberately modified postings and simulated responses              | Synthetic      | Mac and GitHub | 30 days after grading | Local deletion and repository removal |

I want the original posting data to remain classified as Public even when it is copied into a simulated failure or planted demonstration. Only the deliberately modified data should be classified as Synthetic.

Coverage (checked by Claude Code against `git ls-files` at this commit's parent, 2026-12-13): all 319 tracked files
fall under a row of version 3.

### Owners, pause and resume

I decide what the agent is allowed to do. Anyone with access to the agent can pause it because stopping an unsafe operation should not require my permission. Only I should resume it through the terminal by typing `RESUME`.

An existing approval can remain valid after resuming, provided its fingerprint, original expiry, scope and required checks still hold. Pausing must not extend the approval window. I accept the current implementation and do not require further changes.

The terminal confirmation provides evidence of an interaction but does not independently authenticate my identity.

Implementation (pointer added by Claude Code): [agent5/pause.py](agent5/pause.py), tests in
[tests/test_pause.py](tests/test_pause.py); a pause never changes an approval's expiry, which runs from the first show.

## Version 2, second addition: one classification per file type

My own words, typed in chat on 2026-12-13 shortly before 18:12 ET and pasted verbatim by Claude Code. Where this table differs from the first addition below (`CONTROLLED-FAILURE.md` was
"Synthetic and personal", `SOURCES.md` "Public and personal"), this one is the later. The first addition is kept
unchanged.

| File                               | Classification |
| ---------------------------------- | -------------- |
| `APPROVAL.md`                      | Personal       |
| `REGISTER.md`                      | Personal       |
| `CONTROLLED-FAILURE.md`            | Synthetic      |
| `README.md`                        | Public         |
| `SOURCES.md`                       | Personal       |
| `SIGNOFF.md`                       | Personal       |
| `FILTER.md`                        | Synthetic      |
| `state/PROVENANCE.md`              | Public         |
| `agent5/` source code              | Public         |
| Test fixtures                      | Synthetic      |
| Test source code                   | Public         |
| Live posting records               | Public         |
| Simulated posting records          | Synthetic      |
| Approval records                   | Personal       |
| Personal reflections and decisions | Personal       |

I retain these records until 30 days after grading under my existing retention policy. Mixed directories must be classified individually according to their contents, rather than assigning one classification to the entire directory.

## Version 2 addition: the remaining classifications (after the verification at `56f280f9`)

Below are my own words, typed in chat on 2026-12-13 shortly before 17:00 ET and pasted verbatim by Claude Code,
after the independent verification found that some files had no classification. Claude Code gave me the list of
files. Versions 2 and 1 below are unchanged.

| File or folder          | Classification                                         |
| ----------------------- | ------------------------------------------------------ |
| Non-raw `runs/` files   | Public, synthetic or personal, depending on the record |
| `APPROVAL.md`           | Personal                                               |
| `REGISTER.md`           | Personal                                               |
| `CONTROLLED-FAILURE.md` | Synthetic and personal                                 |
| `README.md`             | Public                                                 |
| `SOURCES.md`            | Public and personal                                    |
| `SIGNOFF.md`            | Personal                                               |
| `packet/`               | Public, synthetic and personal                         |
| `FILTER.md`             | Synthetic                                              |
| `state/PROVENANCE.md`   | Public                                                 |
| `agent5/`               | Public                                                 |
| `tests/`                | Public code and synthetic test data                    |

The same retention period of 30 days after grading applies. Mixed folders will be classified at the individual file level, and personal records will be handled according to the existing privacy and deletion rules.

## Version 2 (after review findings F11 and F14)

R1, R4 and R5 below are my own words, typed in chat on 2026-12-13 shortly before 14:48 ET and pasted verbatim by
Claude Code, after the Claude review (F11: R5 contradicted G2; F14: labels, retention, missing files, no contest
channel). R2 and R3 are unchanged from version 1. Version 1 is kept below, unchanged.

### R1. Data

I will keep the following records until 30 days after grading:

| File or folder                    | Classification                 |
| --------------------------------- | ------------------------------ |
| Raw Greenhouse responses          | Public                         |
| `state/memory.json`               | Public                         |
| `historical/`                     | Public                         |
| `shared/notes.json`               | Public                         |
| `config/boards.json`              | Public                         |
| `config/filter.json`              | Synthetic                      |
| `config/budgets.json`             | Synthetic                      |
| `approvals/`                      | Personal                       |
| `failure/`                        | Synthetic and personal         |
| `evidence/`                       | Public, synthetic and personal |
| `eval/`                           | Public, synthetic and personal |
| `review/`                         | Synthetic and personal         |
| `claims/`                         | Public, synthetic and personal |
| `MY-WORDS.md` and `FRICTIONAL.md` | Personal                       |
| Chat transcripts                  | Personal                       |

The project files are stored in the project directory, and my private transcripts stay on my Mac. After the retention period, I will delete unnecessary local records and request removal of repository records where required. I understand that deleting a committed file does not remove its Git history.

### R2, R3

Unchanged: see version 1 below.

### R4. People

If someone finds an incorrect result, they can raise a GitHub issue identifying the affected posting without sharing personal information. I will review the evidence and correct or remove the result if necessary.

### R5. Deferral

If a posting mentions two conflicting locations, I would stop and ask a person to verify which location is correct before including it. Unknown sponsorship can still be reported without making any eligibility claims.

---

## Version 1 (2026-12-13, committed `15cf41ca`; superseded where version 2 differs)

### R1. Data

| Source                                      | Classification | Storage, retention and deletion                                           |
| ------------------------------------------- | -------------- | ------------------------------------------------------------------------- |
| `runs/*/raw/*.json`                         | Public         | Project repository; retained as assignment evidence.                      |
| `state/memory.json`                         | Public-derived | Project repository; retained for historical comparisons.                  |
| `historical/`                               | Public         | Project repository; retained as baseline evidence.                        |
| `shared/notes.json`                         | Public-derived | Project directory; updated during runs and deleted when no longer needed. |
| `config/filter.json`                        | Synthetic      | Fictional persona preferences; retained with the project.                 |
| `approvals/gate-log.jsonl`                  | Personal       | Project repository; retained for accountability.                          |
| `LABELS.md`, `MY-WORDS.md`, `FRICTIONAL.md` | Personal       | Project repository; retained as academic evidence.                        |
| Claude Code transcripts                     | Personal       | Stored locally on my Mac until grading is complete, then deleted.         |

I would retain assignment evidence through grading and review. Repository files can be removed through Git, although deleting a file does not remove historical commits or external copies.

### R2. Owners

I decide the agent's permissions and remain its only approver. I can pause execution, revoke approval or refuse release. The agent must also stop automatically when required checks fail.

### R3. Never

The agent must never apply for jobs, send emails or messages, log into accounts, collect private applicant data, access unauthorized boards or release an unapproved shortlist.

### R4. People

The project uses my own decisions, public employer postings and the fictional persona Supriya Sharma. I consent to including my assignment decisions. Supriya is fictional, so no real consent exists. Public availability does not imply employer consent. Anyone affected can raise a concern with me, and I would review, correct or remove the disputed result.

### R5. Deferral

If Klaviyo's sponsorship information is insufficient, the agent must not assume eligibility. It should refer the question to a recruiter for confirmation and leave any contact decision to a person.
