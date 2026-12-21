# 02 · Data boundary
*The file list is facts (Claude Code). **The label, the reason and the retention are mine** (Anisha). Labels: public, synthetic, internal, personal, unknown.*

| Source or file | What it holds (fact) | My label | My reason | My retention and deletion |
|---|---|---|---|---|
| 5 public job boards (Greenhouse: klaviyo, datadog, stripe, lyft; Lever: palantir) via their public APIs | job postings, fetched by GET | public | These postings are publicly accessible through the approved job board APIs. Public access does not mean unrestricted permission to reuse personal information. | Collect only what is needed for the project. Remove unnecessary local copies after grading. |
| `data/<run>/raw/` (not committed, `.gitignore`) | the boards' raw API responses | public | The responses come from public APIs, but they may contain recruiter names or other personal information. | Keep locally until grading is complete. Do not commit raw responses. Delete local copies after grading. |
| `data/<run>/corpus_*.jsonl.gz`, `summary_*.json` | the postings as collected: id, title, location, full text | public | The information comes from public job postings, although the full text may contain personal information. | Retain until grading is complete. Remove unnecessary copies and request removal of committed copies where appropriate. |
| `state/seen.json`, `state/versions/` | memory: every posting id seen, status, dates | internal | This is project-generated memory used to track changes and maintain continuity between runs. | Keep until grading is complete, then delete unnecessary local memory files. |
| `state/notes.json` | worker notes | internal | These notes are generated during the agent's internal processing and are not intended for public distribution. | Retain for debugging and grading, then delete unnecessary local copies. |
| `state/approvals.jsonl` | my approvals: name, time, fingerprint | personal | The records contain my name, decision history and approval timestamps. | Keep as evidence until grading is complete. Restrict unnecessary sharing and remove local copies afterward. |
| `persona/resume.json` | the fictional persona Nadia Okafor | synthetic | Nadia is a fictional applicant created for testing. This file does not represent a real person's résumé. | Keep for reproducibility until grading is complete, then delete if no longer needed. |
| `eval/dev/`, `eval/heldout/` | my blind labels | internal | These files contain evaluation judgments used to measure the agent's performance. They are project-specific records. | Retain until grading is complete. Preserve the frozen labels during evaluation and remove unnecessary copies afterward. |
| `out/` | proposals, live checks, gate decisions, evaluation, failure run | internal | These are project-generated outputs and evidence. Some files may also contain my approval details or public posting information. | Keep until grading is complete. Delete unnecessary local outputs afterward and avoid sharing personal approval details. |
| `review/` | the reviewer's prompt and raw reply | internal | These files contain technical findings, project weaknesses and review evidence. | Retain until grading is complete for accountability. Remove unnecessary local copies afterward. |
| My real résumé, contacts, job tracker, chat transcripts | not in this folder | personal | These contain or may contain my personal information and information about other people. They are not required for this fictional-persona project. | Do not collect, import, store or share them through this agent. No project copies should be created. |

## My data boundary decisions

- The agent may collect public job postings only from the five approved job boards using permitted GET requests.
- Publicly accessible information is not automatically free of privacy concerns.
- The agent must not collect my real résumé, personal contacts, private job tracker or private chat transcripts.
- The fictional persona is used instead of a real applicant's personal information.
- If the classification of information is uncertain, I will treat it as unknown and stop further collection or sharing until I review it.
- Personal information found inside public postings should not be reused or shared unnecessarily.
- Project evidence will be retained until grading is complete.
- After grading, I will delete unnecessary local copies and request removal of repository copies where appropriate.
- I cannot guarantee deletion from Git history, backups, forks or copies held by other people.
- I acknowledge that some privacy and retention rules are written policies rather than fully enforced technical controls.

I remain responsible for deciding what information the agent may access, retain and shares