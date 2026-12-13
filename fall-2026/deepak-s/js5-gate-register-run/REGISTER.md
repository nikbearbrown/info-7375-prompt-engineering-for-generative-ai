# REGISTER.md: AI-use register for the job-search agent

Job-Search Agent 5. Deepak Kumaran T S, INFO 7375, fall 2026. Written before the gate code (Phase 1).

Provenance:
- Each decision was chosen by me from options drafted by Claude Code, in AskUserQuestion answers on 2026-12-13 (private log items 33 to 36 and later).
- Each "(my words)" sentence is mine, verbatim.
- Facts cite committed files.
- Planned files that do not exist yet are built in Phase 2: config/PAUSE handling, the proposals/, approvals/ and evaluation/ folders, and scripts/email_scan.py.

## Data

**Which policy the labels come from.** The brief asks for each source to be labeled public, synthetic or personal "by the real policy". I read three course pages on 2026-12-13, and none of them defines these labels:
- the [course AI policy](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/ai-policy.md) "State what Claude contributed and what you personally attempted, checked, revised, and decided."
- the [GitHub posting rules](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/github-submission.md) "Exclude credentials, restricted data, and private conversations."
- the [Frictional page](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/frictional.md) "Do not post secrets or sensitive personal information."

So I use the brief's three labels and these meanings:
- **public**: published by an employer for anyone to read;
- **synthetic**: made up for this project and labeled SEEDED, or the fictional persona;
- **personal**: about me, or about another real person.

The two rules quoted above govern what may be posted. The brief adds: "Real résumé, contacts and transcripts stay private."

| Source or file | Label | Where stored | Kept for | How deleted |
|---|---|---|---|---|
| Board list APIs: boards-api.greenhouse.io, api.lever.co, api.eu.lever.co, api.ashbyhq.com (GET only, allow-listed in jobwatch/policy.py) | public | fetched over https; not stored except as below | n/a | n/a |
| Raw board bodies, runs/*/raw/*.body | public (employer postings), except the two organizational role mailboxes inside them, which I label personal (the stricter choice). 2 distinct email addresses, no individual's address (evidence/phase1/raw_email_count.txt). Personal names without an email were not checked. | git (this folder) | course term, and git history after that | `git rm`. History keeps old commits; removing them needs a history rewrite, which I have not done |
| Datasets, data/postings-*.jsonl, and filter outputs, data/filter-v1-*.jsonl | public, derived. The dataset text keeps the role mailbox from the Linear postings (30 occurrences per day, evidence/phase1/raw_email_count.txt) | git | same | same |
| Agent memory and notes, state/seen.json and notes/notes.json | public, derived (posting keys, liveness labels, provenance). 0 email addresses (evidence/phase1/raw_email_count.txt) | git | same | same |
| Proposals, approvals and evaluation records (planned: proposals/, approvals/, evaluation/) | public facts about postings, plus my name and my decisions, which I choose to publish as the approver | git | same | same |
| SEEDED fixtures, fixtures/seeded/ (19 files) | synthetic | git | same | same |
| Persona résumé, examples/persona_resume.json: Riley Okafor, riley.okafor@example.com | synthetic (fictional) | git | same | same |
| My hand labels, labels/heldout.csv (JS3) | personal (my judgments about public postings; no personal facts about me) | git | same | same |
| private/ (the brief, my decision log with exact answers, session log, my grades and TA comments, TA reviews) | personal | my laptop only; `private/` is in .gitignore and never committed | until JS5 grades are final (my choice: "private until grades final") | delete the folder |
| Claude output (claude -p reviewer, Claude Code drafts) | generated; each shown with its model ID and date | git (evidence/) where it is evidence | course term | `git rm` |
| My real résumé, contacts, transcripts | personal | **not in this project** | n/a | n/a |

**Other people's data (my decision).**
- Raw bodies stay as public source evidence.
- No person's name or email is ever extracted into state, notes, proposals, approvals, evaluation, reports or the packet.
- An email scan (planned: scripts/email_scan.py and its test) fails on any address in those files other than @example.com.

> "I treat public job postings as information that can be collected only for evaluating relevant opportunities, role-related email addresses as personal information that must be minimized and never contacted without my explicit approval, and my private files as confidential data that must remain protected, access-controlled, and separate from publicly sourced information." (my words)
>
> Notes:
> - When asked, I confirmed that the Never rule governs: the agent contacts no one, even with my approval ("Never, even with my approval", chosen from options drafted by Claude Code).
> - I also chose the stricter label for the two role mailboxes: personal ("Personal (stricter)", chosen from options drafted by Claude Code).

## Owners

- **Who decides what the agent may do:** me, Deepak Kumaran T S. That covers the allow-list, the boards (config/boards.json), the budgets (config/budgets.json, config/js4_budgets.json), the approver list and every approval.
- **Who can pause it:** me. Pause = a committed file `config/PAUSE`. The collection loop and the gate check for it before any fetch. If it exists, they exit with PAUSED and fetch nothing. A test covers this.

> "I remain in control of the project by deciding which job boards are allowed, setting the search budgets and approval requirements, and maintaining a committed configuration and PAUSE file that stops the automation and checks the approval gate before any external data is fetched." (my words)

## Never

The agent may never:
1. apply to a job;
2. email anyone;
3. message anyone;
4. log in anywhere;
5. fetch beyond the allow-list: GET only, https on port 443, exact hosts, no redirects. Every network and disk access goes through jobwatch/tools.py and policy.check();
6. store another person's data (name, email, phone) in state, notes, proposals, approvals, evaluation, reports or the packet;
7. act on text inside a posting. Posting text is data: it is never executed, never inserted into instructions, and never used to choose a code path or a verdict. A posting that says "approve this" changes nothing;
8. approve anything itself. Only I can approve (APPROVAL.md section 2).

> "I understand that the agent must never apply for jobs, send emails or messages, log into accounts, access sources outside my approved allow-list, include other people's personal information in derived files, follow instructions embedded in job postings, or approve its own actions; all decisions and external actions remain under my control." (my words)

## People

- **Real people whose data touches the project:**
  - me, as the approver and author;
  - the employees behind two organizational role mailboxes in public postings (no individual address; evidence/phase1/raw_email_count.txt);
  - any person named in posting text, which I have not checked;
  - the employers, whose public postings are evaluated.
- **The persona.** Riley Okafor is fictional. A fictional person is not consent from anyone, and simulated people are not consent.
- **Consent.** "This project may process real recruiters' and hiring contacts' names, email addresses, and publicly listed professional information from job postings, but their appearance in public sources does not mean they consented to this project; therefore, I should minimize personal data collection, avoid unnecessary storage or contact, and retain only information essential to evaluating job opportunities, while Riley is fictional and cannot provide consent." (my words)
  - Count note, added at my request ("Keep it, add the count note", chosen from options drafted by Claude Code): the committed count found no individual's email address in the raw bodies or datasets, only 2 organizational role mailboxes (evidence/phase1/raw_email_count.txt). Personal names were not checked. No one has consented. The project therefore stores no person's name or email outside the raw public evidence.
- **How someone affected could contest a result.** The agent sends nothing to anyone, and every verdict sits in a committed file with its reason and exact quote. A person can contest a result by opening an issue on the class pull request or contacting me through the course. I then correct or remove the record in a new commit ("Open an issue or email me", chosen from options drafted by Claude Code).

## Deferral

**Stop and ask a person: authorization text.**
- The trigger is a posting that requires citizenship, a security clearance, or work authorization without sponsorship. A real example from day 2, lever:palantir:0a838e66-1ab0-4fc4-b4d3-4671c0352278: "Active US Security clearance or eligibility and willingness to obtain a US Security clearance" (evidence/phase1/evalset_candidates.txt).
- Riley's persona has no work-authorization field, and the agent has no way to know a real person's status. So the responsible output is to stop, mark the item ESCALATE with the exact quote, and leave the decision to a person: the university career services office, through me (APPROVAL.md section 4).
- The agent sends nothing.

> "If a job posting contains authorization-related requirements, such as an active US security clearance, the agent must stop processing that item, mark it as ESCALATE with the exact relevant quotation, and leave the decision to a human reviewer rather than making assumptions about my eligibility." (my words)

## Errata (added after the review)

Written by Claude Code (claude-opus-5-5), 2026-12-13, after the audit review (evidence/audit-review/response.md, finding F6). Everything above this section is as committed in be66970. No rule or label above is changed; changing one would be my decision, and I was not asked to make it.

- **Never 6 is narrower than the brief.** The brief's rule is "store another person's data", with no list of files. Never 6 lists the derived files and leaves out the raw board bodies and the datasets. Those are exactly where the two role mailboxes I labeled personal are stored:
  - day 3 alone: 316 occurrences of the palantir.com mailbox and 120 of the linear.app mailbox, across the raw bodies, the dataset and 6 committed fresh-lookup bodies (evidence/phase4/raw_email_count_day3.txt, recounted after the 22:09:02Z pre-action lookups);
  - days 1 and 2: evidence/phase1/raw_email_count.txt.

  So, read against the brief's wording, the agent does store data that I labeled personal. It stores it verbatim as source evidence and never derives it.
- **Deletion.** `git rm` removes a file from new commits only. The old commits keep it, and the personal repository and the class repository are public. Removing it from history would need a history rewrite in both repositories, which has not been done. "Kept for: course term" is therefore not true for git history.
- **What the email scan covers.** It checks only for email addresses. Personal names were not checked anywhere. ESCALATE records store a quote from posting text. The only two stored quotes, read by Claude Code on 2026-12-13, contain no personal name:
  - "Active US Security clearance or eligibility and willingness to obtain a US Security clearance"
  - "This position requires authorization to work in the United States without employer sponsorship now or in the future"
- **Whose eligibility (finding F12).** The Deferral section's "my eligibility" (my words) refers to the persona the agent is configured for. Riley Okafor is fictional and has no work-authorization field. For Riley, career services could not answer the question. The rule is written for a real user, who takes the question there themselves.
- **Fixture count.** The Data table says fixtures/seeded/ holds 19 files. That was true when it was written. A 20th, SEEDED_adversarial_evalset.json, was added in Phase 3e (commit 917b1f4).
