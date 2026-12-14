# REGISTER.md — Job-Search Agent 5

**Provenance, recorded by Claude (2026-12-13):**
- The questions were Claude's.
- **§1's table** is Siddi's first paste, about 06:18 ET.
- At about 06:22 ET Siddi pasted a full register and a controlled-failure prediction. Both were drafted by another AI assistant: the text called itself "a working version" to be "reviewed and corrected by you". Claude pointed this out, and Siddi chose to rewrite the judgment parts themself.
- At about 06:24 ET Siddi sent the text below, introduced as "my response in first person, written as Siddi Kommuri". Its content follows the earlier assistant draft closely.
- Everything under §1's table is that text, saved verbatim.

## 1. Data and sources

| Data source | Classification | Storage and retention |
|---|---|---|
| Stripe Greenhouse job postings | Public | Stored in the project evidence folder; retain for the course audit period. |
| Notion Ashby job postings | Public | Stored in the project evidence folder; retain for the course audit period. |
| Canva SmartRecruiters job postings | Public | Stored in the project evidence folder; retain for the course audit period. |
| Jordan Lee persona and eligibility rules | Synthetic | Stored in the project repository; retain for the assignment. |
| Evaluation and planted test postings | Synthetic | Stored in the test and evidence folders; retain for grading. |
| Rules-filter and Claude verdicts | Generated project data | Stored with the corresponding run records; retain for reproducibility and audit. |
| Approval records, fingerprints and test logs | Project audit data | Stored in the evidence folder; retain for grading and verification. |

No real résumé, credentials, passwords, or private job-seeker records will be included. Temporary files and unnecessary copies will be deleted after the assignment's retention period. Credentials and authentication tokens must never be committed to GitHub.

### Corrections to the table above (Siddi, about 06:24 ET)

1. Data sent to Claude

I will include Anthropic as an external data recipient in my register. Every Claude judgment sends the public job-posting text and Jordan Lee's synthetic persona to an external AI service, so I need to document that data transfer and acknowledge that external retention depends on the service's policies and settings.

2. Evaluation postings

I will use both real and synthetic postings for my evaluation set. Real postings will be classified as public, while postings I create specifically to test the agent will be classified as synthetic.

3. Approval records

I will classify approval records as both personal and audit data because they contain my name, approval timestamp, decision, and proposal fingerprint.

4. Deletion and Git history

I will delete unnecessary local copies when they are no longer needed. For files committed to GitHub, I understand that deleting them from the latest version does not erase Git history or existing clones, so sensitive information will not be committed in the first place.

5. Earlier hand labels, résumé and chat transcripts

I will document my JS1, JS3, and JS4 hand labels separately as project evaluation data, identifying their actual storage locations before finalizing the register. My real résumé and private chat transcripts will remain outside the JS5 repository and will not be used as project data.

**Claude's factual notes for these corrections (from the code and folders, 2026-12-13):**
- **What goes to Anthropic:** every judgment call goes through the Claude Code CLI to model `claude-sonnet-5-5`. It sends the persona fields (target_title_keywords, skills, years_experience, highest_degree, preferred_cities, remote_ok) and the posting's title, location and requirements text. JS4's extraction calls send only the posting's title and text.
- **Where the hand labels are:** `../js1-contract-and-watch/labels/hand_labels.jsonl`, `../js3-filter-tool-score/labels/` and `../js4-plan-evidence-memory/labels/`. All are committed to the public course repo, and none is copied into JS5.

## 2. Owners

I am the project owner, and I decide what the agent is allowed to do. I am the only person authorized to approve a shortlist, and I can pause the agent by stopping its execution and withholding approval. The agent cannot restart itself or grant itself additional permissions.

## 3. Never

I will never allow my agent to submit applications, send emails, or contact recruiters independently. It must not scrape outside the three approved job boards, collect private information about other people, store credentials, bypass the approval gate, or treat unknown information as verified. It must never approve its own recommendations.

## 4. People

I use Jordan Lee as a fictional persona, so no real applicant's identity or consent is being represented. I am the real project owner, and my name and approval timestamps appear in the audit records. Public job postings may contain recruiter or hiring-manager names, but I have not obtained separate consent from those individuals, and I will not use their information for purposes beyond evaluating the public job postings. Anyone whose information is included incorrectly can request a review, correction, or removal through me.

## 5. Deferral

If the agent encounters uncertainty about work authorization, legal eligibility, or another person's private information, I will require it to stop and ask an appropriate human rather than make an unsupported decision. Unknown information must remain unknown until it can be independently verified.

## 6. Split verdicts

When my rules filter and Claude disagree about a posting, I want the gate to defer it for human review. I will examine both verdicts and their supporting evidence before making a decision, and neither automated judge will automatically override the other.
