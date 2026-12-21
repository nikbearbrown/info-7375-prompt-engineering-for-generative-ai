# 02 · Data boundary
*The file list is facts (Claude Code). **The label, the reason and the retention are mine** (Anisha).*

| Source or file | What it holds (fact) | My label | My reason | My retention and deletion |
|---|---|---|---|---|
| 5 public job boards (Greenhouse: klaviyo, datadog, stripe, lyft; Lever: palantir) via their public APIs | job postings, fetched by GET | public | These postings are publicly accessible through the approved job board APIs. Public access does not mean unrestricted permission to reuse personal information. | Collect only what is needed for the project. Within seven calendar days of receiving my final project grade, delete locally downloaded posting copies that are not required submission evidence. |
| `data/<run>/raw/` (not committed, `.gitignore`) | the boards' raw API responses | public | The responses come from public APIs, but they may contain recruiter names or other personal information. | Within seven calendar days of receiving my final project grade, delete all locally stored raw API responses. Do not commit raw responses or retain additional copies. |
| `data/<run>/corpus_*.jsonl.gz`, `summary_*.json` | the postings as collected: id, title, location, full text | public | The information comes from public job postings, although the full text may contain personal information. | Within seven calendar days of receiving my final project grade, delete local corpus archives and duplicate summaries. Retain only summaries required as submission evidence. Remove unnecessary repository copies under my control. |
| `state/seen.json`, `state/versions/` | memory: every posting id seen, status, dates | internal | This is project-generated memory used to track changes and maintain continuity between runs. | Within seven calendar days of receiving my final project grade, delete local working memory files and version snapshots. Retain only the memory evidence required in the submitted project. |
| `state/notes.json` | worker notes | internal | These notes are generated during the agent's internal processing and are not intended for public distribution. | Within seven calendar days of receiving my final project grade, delete local worker notes and duplicate debugging copies. |
| `state/approvals.jsonl` | my approvals: name, time, fingerprint | personal | The records contain my name, decision history and approval timestamps. I accept that my first name and approval timestamps are publicly visible in the class GitHub repository as submission evidence. | Within seven calendar days of receiving my final project grade, delete local working approval records and duplicate copies. Retain only required submission evidence, accepting its public visibility in the class repository. Do not distribute additional copies unnecessarily. |
| `state/revoked.jsonl` | approval revocation records | personal | These records relate to my approval decisions and contain associated timestamps and approval identifiers. I accept their public visibility in the class GitHub repository as recovery evidence. | Within seven calendar days of receiving my final project grade, delete local working revocation records and duplicate copies. Retain only required recovery evidence, accepting its public visibility in the class repository. Do not distribute additional copies unnecessarily. |
| `persona/resume.json` | the fictional persona Nadia Okafor | synthetic | Nadia is a fictional applicant created for testing. This file does not represent a real person's résumé. | Within seven calendar days of receiving my final project grade, delete duplicate and temporary persona files. Retain one synthetic persona file in the project for reproducibility. |
| `eval/dev/`, `eval/heldout/` | my blind labels | internal | These files contain evaluation judgments used to measure the agent's performance. They are project-specific records. | Preserve frozen labels during evaluation. Within seven calendar days of receiving my final project grade, delete temporary evaluation files and duplicate label copies. Retain one frozen evaluation set as submission evidence. |
| `out/` | proposals, live checks, gate decisions, evaluation, failure run | internal | These are project-generated outputs and evidence. Some files may also contain my approval details or public posting information. | Within seven calendar days of receiving my final project grade, delete temporary proposals, duplicate reports, intermediate outputs and debugging files. Retain only the required evaluation, approval and recovery evidence. My accepted public disclosure of approval details applies to required submission evidence only. Other personal information should not be shared unnecessarily. |
| `review/` | the reviewer's prompt and raw reply | internal | These files contain technical findings, project weaknesses and review evidence. | Within seven calendar days of receiving my final project grade, delete duplicate review files and temporary review drafts. Retain one original review record as required audit evidence. |
| My real résumé, contacts, job tracker, chat transcripts | not in this folder | personal | These contain or may contain my personal information and information about other people. They are not required for this fictional-persona project. | Do not collect, import, store or share them through this agent. If accidentally collected, stop processing and delete the project copies immediately after discovery. |

## My data boundary decisions

- The agent may collect public job postings only from the five approved job boards using permitted GET requests.
- Publicly accessible information is not automatically free of privacy concerns.
- The agent must not collect my real résumé, personal contacts, private job tracker or private chat transcripts.
- The fictional persona is used instead of a real applicant's personal information.
- If the classification of information is uncertain, I will treat it as unknown and stop further collection or sharing until I review it.
- Personal information found inside public postings should not be reused or shared unnecessarily.
- My retention deadline is seven calendar days after receiving my final project grade.
- By that deadline, I will delete locally stored raw API responses, working corpus archives, unnecessary memory snapshots, worker notes, duplicate approval and revocation records, temporary evaluation files, duplicate reports and temporary review files.
- I will retain only the required submission evidence, frozen evaluation labels, one synthetic persona file and non-personal project code.
- I accept that my first name and approval timestamps are publicly visible in the class GitHub repository through the approval and revocation records because they are required submission evidence. I still classify these records as personal. My acceptance of this public disclosure does not extend to other personal information or unnecessary sharing outside the project.
- If a company or recruiter named in a posting wants to contest an agent-generated result, correct inaccurate information or request removal, they can contact me through the class GitHub repository's Issues section, if enabled, or ask the course repository maintainer to forward the request to me. I will review the request within seven calendar days of receiving it, check the original source, correct inaccurate results and remove unnecessary information from files and repository copies under my control where appropriate.
- By the retention deadline, I will remove unnecessary data copies from repositories under my control and request removal of copies that I cannot directly delete.
- I will manually check the relevant project directories after deletion to confirm that the identified working files and duplicate copies have been removed.
- I cannot guarantee deletion from Git history, backups, forks or copies held by other people. This limitation also applies to removal requests from companies or recruiters.
- I acknowledge that some privacy and retention rules are written policies rather than fully enforced technical controls.
- These retention and deletion actions are future commitments, not actions I have already completed.

I remain responsible for deciding what information the agent may access, retain and share.

Decision owner: Anisha Gaikar
Date: December 21, 2026 (IST)

---

## Evidence links
*Added by Claude Code (facts only). Each link names a phrase its target must contain; `python3 tools/check_links.py` confirms it.*

- Raw responses are not committed: [../.gitignore](../.gitignore), which says: "data/*/raw/"
- What the agent may read and write: [03-action-surface-map.md](03-action-surface-map.md), which says: "known bypasses"
- My approval records, as committed: [../state/approvals.jsonl](../state/approvals.jsonl), which says: "\"approver\": \"Anisha\""