# Brief (packet document 1/10)

Arundhati K · INFO 7375 · Final Project · persona: fictional (see SOURCES.md)

> Skeleton written by Claude Code on 2026-12-13. The questions are quoted from the assignment brief (Chapter 15 packet
> list) and are **not** a proposed structure. Everything under **[ARUNDHATI]** is mine, in my own words. Later changes go
> under **Revisions** with a date.

**What the brief asks:** the need, who owns it, who is affected, what success looks like, what it is not for, and what would make it inappropriate. Also: "You may have changed the project since [the October pitch]. Say so."

## [ARUNDHATI]

*Below is Arundhati's own text, pasted verbatim into this file by Claude Code at her request on 2026-12-13 16:34 EST
(the time she sent it).*

### 1. What is the need?

Finding suitable software co-op opportunities takes time, especially when there are many postings and not every employer has a clear visa sponsorship history. I wanted to build an agent that helps organize this process by collecting relevant jobs, filtering them, checking available sponsorship records, and presenting the results with evidence.

### 2. Who owns the need?

The need belongs to Rohan, the fictional student persona used in this project. He is responsible for deciding which opportunities are worth pursuing. The agent only supports his research and decision-making; it does not make career decisions for him.

### 3. Who is affected?

Rohan is the main person affected because he uses the shortlist to identify potential opportunities. Employers and job platforms are also involved because their publicly available job postings and sponsorship records are used as information sources. The project does not contact employers or change any external records.

### 4. What does success look like?

Success means the agent can collect job postings, apply the filtering rules consistently, and provide a shortlist with reasons and supporting evidence. The sponsorship matcher should distinguish between a confirmed record, an unknown result, and an ambiguous match. I also want to evaluate its precision and coverage separately and demonstrate that the approval gate prevents outdated or changed proposals from remaining approved.

### 5. What is the agent not for?

The agent is not a job application bot or a replacement for human judgment. It does not apply for jobs, submit resumes, send emails, contact recruiters, or guarantee that an employer will sponsor a visa. Finding an employer in the dataset does not guarantee future sponsorship.

### 6. What would make its use inappropriate?

Its use would be inappropriate if it accessed private information without permission, contacted employers without approval, treated missing sponsorship records as proof that an employer never sponsors visas, or automatically selected an employer when the legal-name match was ambiguous. It would also be inappropriate to rely on outdated postings or present unverified information as confirmed evidence. Human review is necessary before acting on any result.

### 7. How has the project changed since the October pitch?

The project has become more focused and includes additional safeguards. My October pitch proposed developing my co-op sponsor check into a portfolio tool, supported by a second public data source, a 25-company hand-checked evaluation set, and failure analysis. The final project brought that sponsor matcher into the JS5 job-search agent as the `check_sponsor` tool, with a permission policy, a G8 recheck, and a G9 signed human approval gate. The evaluation uses a five-company frozen holdout, kept separate from the 25 development companies, plus five synthetic failure cases. I have also added a held-out evaluation for employer matching, deliberate failure cases, and a controlled failure test. The main goal is still to help the fictional student find relevant opportunities, but the final project places more emphasis on evidence, accountability, and preventing incorrect automated decisions.

## Revisions

### 2026-12-20 — §7 corrected (new §7 sentences: my text, pasted verbatim; this note written by Claude Code)

§7 said "The earlier job-search idea has developed into an agent with a separate sponsorship-checking tool, an explicit permission policy, and a human approval gate." That was wrong: the October pitch was the sponsor check itself (`final-project-film/`, commit `1dcd25c`). Arundhati replaced that sentence with the three sentences now in §7.
