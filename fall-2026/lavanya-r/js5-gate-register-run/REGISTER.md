# REGISTER — Job-Search Agent 5

**Author:** Lavanya R.

## 1. Data

This project is in a public GitHub repository. Any committed file can remain in Git history indefinitely. Deleting a file from the latest version does not remove it from old commits, clones, forks, or caches. The project does not promise a fixed deletion date for committed data. Do not commit personal or confidential data.

* Downloaded job postings — Public; a posting may incidentally mention a person. Stored in `runs/` in the repository, so committed copies are public and retained in Git history. Removing the current copy does not erase history or other copies. Rewriting history may remove repository history copies, but cannot guarantee removal from clones, forks, caches, or provider records. The privacy rule is to redact named individuals and personal contact details, but the current agent does not do this; it saves postings unredacted.
* Priya’s persona file — Synthetic. Stored in `persona/priya-nair.resume.json`. It is public while committed and retained in Git history. Removing it from the current tree does not erase prior commits or clones.
* Agent memory and notes — Mixed: notes and IDs from public postings, plus synthetic Priya information. Stored in `memory/`. They are public while committed and retained in Git history. Removing the current files does not erase prior commits or clones. Do not put personal data in memory.
* Claude’s replies — Mixed: based on public postings and synthetic Priya information. Stored in `out/judge/` and `out/claims/`. The replies were generated through my NEU Claude Code login. Committed replies are public and retained in Git history. Removing current files does not erase prior commits or clones. Anthropic’s data policy and any applicable NEU account settings also apply to the prompts and replies; repository deletion does not delete provider-held data.
* My real résumé — Personal. A PDF in my personal cloud storage, outside this repository. Its filename is intentionally not recorded here. It is kept under my control in that storage and is not copied into the repository, run folders, persona, or agent memory. I delete it through that storage provider.
* Made-up test postings — Synthetic. Stored in `eval/set.json`. They are public while committed and retained in Git history. Removing the current file does not erase prior commits or clones.

If committed data needs to be removed from repository history, I must rewrite the affected Git history and follow GitHub’s removal process. Even then, I cannot guarantee removal from existing clones, forks, caches, or provider systems.

## 2. Owners

I own and control the project and decide whether a shortlist is approved. The companies control their job-posting content. Priya is fictional. Anthropic’s policies apply to data sent through Claude Code, and NEU account settings may also govern that use.

I can pause the agent at any time by pressing Ctrl+C in the terminal running it. If it does not stop, I will terminate that process and will not restart it until I choose to resume the run.

## 3. Never

* The agent never logs in to job boards, company sites, or other external services.
* The agent fetches only public feeds from the allow-list: Databricks, Anthropic, Notion, OpenAI, Palantir, and Zoox. It never fetches from other sources.
* The agent never applies, fills out an application form, or starts an application. I decide whether to apply and do that myself.
* The agent never sends messages to recruiters. Priya asks any needed questions herself.
* The agent should never store another person’s personal data. This is a rule the current code does not enforce yet: it saves postings unredacted. In today’s run, I checked the postings only for email addresses; I did not check them for named people or other personal details.
* The agent never stores my real résumé or other private personal information in the repository.

## 4. People

Besides me, public postings can contain company contact details and may mention recruiters or hiring managers. The current postings include company email addresses such as accommodations@palantir.com and accommodations@zoox.com; these are organizational contacts. The policy is to redact named individuals or personal contact details, but the current code does not enforce that policy and saves the postings unredacted.

A classmate or TA who reviews the project is also a person whose comments, name, account name, or other identifying details could enter the project. I will not commit their identifying details or comments without their permission; otherwise, I will leave them out or anonymize them. Priya is fictional, and simulated people do not count as consent.

A company or person who believes a posting was skipped or described incorrectly can contact me through my GitHub profile. They should not post personal information publicly. I will pause the affected result, check it against the source, and correct or remove it as appropriate. A challenge does not itself change an approval; I review any resulting proposal change under `APPROVAL.md`.

## 5. Deferral

If a posting says only “U.S. work authorization required,” the gate returns “not yet” because it does not establish whether sponsorship is available.

If the posting does not mention sponsorship, or says sponsorship “may be available,” the gate flags “ask someone else.” It remains “not yet” until Priya gets an answer from the recruiter. The agent does not draft or send that question.

If the posting clearly says the employer will not sponsor, the gate returns “no” for Priya.

## Corrections after review finding 10

_Written by Claude at my request, 2026-12-13._

- **Allow-list:** the code (`agent/policy.py`) enforces the allow-list by **host** (`boards-api.greenhouse.io`, `api.lever.co`, `api.ashbyhq.com`, https GET only), not by company. Only the six boards in `config/boards.json` were fetched, but a different board on those three hosts would not be refused.
- **Where Claude’s replies and posting text are also stored:** `out/claims-wide/` and `out/injection/` (Claude replies), and copies of posting text in `out/proposal/`, `out/controlled-failure/`, `out/liveness/` and `memory/`. The same public-repository and Git-history rules in section 1 apply to them.
