# REGISTER.md

## 1. Data

I classify project data based on its source and purpose. These labels are my own judgments for this project, not classifications assigned under a specific university data-classification policy.

| Data source | Classification | Storage | Retention and deletion |
|---|---|---|---|
| Board API responses | Public | `out/runs/*/raw/` | Keep until course grades are final in December 2026. After that, delete local copies unless needed for a documented reason. |
| Memory and notes derived from board responses | Public, derived | `out/memory/`, `out/notes.md` | Keep until course grades are final in December 2026, then delete local copies and generated versions. |
| `data/persona_alex.json` | Synthetic | `data/persona_alex.json` | Keep through course grading in December 2026, then delete if no longer needed. |
| `data/js3_state_nov25/` | Public, derived | `data/js3_state_nov25/` | Contains posting IDs derived from real board responses. Keep through course grading in December 2026, then delete if no longer needed. |
| CONSTRUCTED injection and race demo files | Synthetic | Project test and demo directories | Keep through course grading in December 2026, then delete if no longer needed. |
| `evidence/` | Public, derived, or synthetic depending on the file | `evidence/` | Keep through course grading in December 2026. Review files before sharing because they may contain copied posting text or personal names. |
| Future `APPROVAL.json` | Personal | Outside the Git repository | Do not commit it. Keep it locally while the approval is active and needed for the project, then delete it after course grading in December 2026. |
| My real résumé | Personal | Outside this repository | Never copy it into the project, Git history, or agent data directories. |

My retention deadline for project data is the finalization of course grades in December 2026. After that, I will remove local copies that are no longer needed.

The project is stored in a shared class repository. Once files are pushed to `main`, I cannot independently guarantee their removal from the shared Git history. Rewriting shared history requires the instructor's involvement, and existing clones held by classmates cannot be recalled. If personal or sensitive information is accidentally committed, I will notify the instructor and request help with removal. Deleting a local file alone does not erase its Git history.

I will inspect generated files before committing or sharing them. I will not put passwords, access tokens, private contact information, or unrelated personal information into the repository.

Public job postings are not automatically free of personal information. Raw posting text may contain recruiter or hiring-manager names. I will avoid extracting those names into separate personal records or profiles.

## 2. Owners

I am the owner and decision-maker for this project. I decide which sources are allowed, which postings are in scope, what the agent may evaluate, and whether a proposal receives approval.

The agent may collect and evaluate postings only within the configured source allow-list and project rules. It cannot expand its own permissions or approve its own results.

The agent does not run independently or on an unattended schedule. I start each run myself. I can pause it by interrupting the running process, for example with `Ctrl+C`, and investigate before restarting it.

Claude and Claude Code may help with implementation or review, but neither can authorize the agent to take actions or approve job applications. Final decisions remain mine.

## 3. Never

The agent must never:

- Submit or apply for a job on my behalf.
- Email recruiters or employers.
- Send messages or contact people on my behalf.
- Log in to employer or job-board accounts.
- Scrape websites outside the explicitly configured allow-list.
- Bypass access controls, authentication, or website restrictions.
- Store another person's personal data as a separate project record or profile.
- Treat an agent-generated KEEP decision as human approval.
- Invent missing information about a job, employer, sponsorship policy, or candidate.
- Continue acting when a required safety or approval check fails.

The agent is a job-posting evaluation tool, not an autonomous job applicant or communication agent.

## 4. People

**Me:** My real name may appear in a future approval record. I will keep `APPROVAL.json` outside the shared repository so that the full approval record is not committed. I am responsible for approval decisions and reviewing how my information is stored.

**Alex Morgan:** Alex is a fictional job-search persona used for testing. Simulated people are not consent. Alex's profile must not be treated as permission to collect or use information about real people.

The sponsorship requirement added to Alex's profile is an explicit JS5 assumption, not a fact from the original persona file.

**Recruiters and hiring managers:** Their names may appear incidentally in publicly available job-posting text saved in raw responses. Their names are not targets of the project. I do not create personal profiles about them or use their information for outreach. If unnecessary personal information is found, I will remove it from current project data and ask the instructor for help if it has already been pushed.

**Employers:** The agent evaluates publicly available job postings from employers. It does not make claims about an employer's overall quality or intentions. A KEEP or REJECT decision is an internal recommendation, not a public judgment about the employer.

No external contest channel exists for employers or recruiters to challenge a result. These results are private recommendations that only I act on. I can inspect the original posting, correct an inaccurate evaluation, and rerun the relevant checks.

Public availability does not mean every person mentioned in a posting has consented to being profiled. I will keep the project limited to its job-search purpose.

## 5. Deferral

**Employer sponsorship is a case where the responsible output is SOMEONE_ELSE.**

The Alex persona assumes that employer sponsorship is required. If a posting does not clearly establish whether an employer sponsors the relevant work authorization, the agent must not guess based on the employer's name, previous hiring history, or incomplete posting language.

The current gate does not implement per-posting `SOMEONE_ELSE` decisions. I will apply this decision manually in the approval record and identify the affected posting. I will seek confirmation from an appropriate human source, such as the employer's recruiter or immigration contact.

Until confirmation is available, that posting must not move into application preparation as a confirmed sponsorship match.

The agent can identify uncertainty, but it cannot resolve an employer's sponsorship policy by assumption. When the necessary information is missing, it must stop and ask a person.