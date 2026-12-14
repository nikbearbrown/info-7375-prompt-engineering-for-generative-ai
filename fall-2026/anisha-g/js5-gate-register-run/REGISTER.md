# REGISTER.md: the AI-use register for my job-search agent
**Anisha Gaikar · JS5.** Claude Code filled the facts columns ("What it is", "Where it is stored"). **Every answer after "My answer:", and every cell marked _(me)_, is typed by me.**

## 1. Data: every source and file
For each row, fill the 3 columns marked _(me)_:
- **Label:** `public`, `synthetic` or `personal`, by the course policy.
- **Kept how long.**
- **How deleted.**

| # | Source or file | What it is (Claude Code) | Where it is stored (Claude Code) | Label _(me)_ | Kept how long _(me)_ | How deleted _(me)_ |
|---|---|---|---|---|---|---|
| 1 | Job boards (Greenhouse, Lever public APIs) | Public job postings from 5 companies, fetched by GET with no login | Fetched live; copies in rows 2–3 | public | During each run | Clear temporary copies |
| 2 | `data/dec13/raw/` | Raw board responses, 20 MB | My laptop only (`.gitignore`), never on GitHub | public | Until grading is complete | Delete local raw folder |
| 3 | `data/dec13/corpus_*.jsonl.gz`, `out/` | The postings as parsed: id, title, location, text; and the agent's outputs | This folder, on my laptop and on GitHub | public | Until grading is complete | Delete from my laptop and request removal from the course repository |
| 4 | `persona/resume.json` | Nadia Okafor, the made-up candidate (example.com email, 555 phone) | This folder, on my laptop and on GitHub | synthetic | Until grading is complete | Delete from my laptop and request removal from the course repository |
| 5 | `eval/`, `APPROVAL.md`, `REGISTER.md`, `FRICTIONAL.md` | My own labels, decisions and log | This folder, on my laptop and on GitHub | personal | Until grading is complete | Delete from my laptop and request removal from the course repository |
| 6 | `state/approvals.jsonl` | Who approved what, and when (my name) | This folder, on my laptop and on GitHub | personal | Until grading is complete | Delete from my laptop and request removal from the course repository |
| 7 | My Claude Code conversation transcripts | My chats with Claude Code while building this | My laptop only (`~/.claude/`), never in this folder | personal | Until grading is complete | Delete local conversation transcripts |
| 8 | My real résumé, contacts and job tracker | Not used by this agent | Not in this project | personal | Not collected | Nothing to delete |

I cannot guarantee deletion from GitHub history or other people's copies because I do not control them.

*Facts checked by Claude Code on 2026-12-14: no email addresses appear in the 1,717 posting texts (a regex scan). Names of people inside posting texts were not checked.*

## 2. Owners
*Who decides what the agent may do? Who can pause or stop it, and how?*

**My answer:**
I decide what the agent is allowed to do. Claude Code can help me build and test it, but it cannot approve jobs for me. I can stop the agent using Ctrl+C or stop running further commands.

## 3. Never
*What must the agent never do? The brief lists: apply, email, message, scrape beyond the allow-list, store another person's data. Add anything else you would forbid, and say how each "never" is enforced (for example: the allow-list in `js4/policy.py` refuses anything but GET to the 2 job-board hosts).*

**My answer:**
The agent should never apply for jobs, send emails or messages, log into accounts or access websites outside the allow-list. These actions are blocked by js4/policy.py, which only allows GET requests to the two approved job-board hosts and blocks restricted paths.

The agent should never store another person's personal data, but this is my rule and is not enforced by the code. Only I should approve jobs, but the agent checks my typed name without verifying my identity. The gate refuses invalid approvals and leaves pending jobs for human review instead of automatically approving them.

## 4. People
*Whose data touches this project (you? Nadia? recruiters named in postings? classmates)? How did each consent? Remember: "simulated people are not consent". How could someone affected (for example, an employer whose posting the agent rejected) contest a result?*

**My answer:**
My name, decisions and conversation logs are my personal data, and I chose to include them. Nadia is fictional, so she cannot give real consent. The job postings are public, but recruiters mentioned in them have not given me personal consent. I should avoid storing unnecessary personal details. If an employer disagrees with a result, they can ask me to review the original posting and correct the decision.

## 5. Deferral: "stop and ask a person"
*Describe one real case where the responsible output is "stop and ask a person", not an answer. Who is that person?*

**My answer:**
If a job requires US work authorization without sponsorship and Nadia's eligibility is unclear, the agent should stop and ask me. Since Nadia is fictional, I should review her defined profile and leave the decision pending if there is not enough information. The university's international student office can provide general guidance only.

## 6. Changes after the review (2026-12-14)
*You judged review findings #7 (the student office cannot decide for fictional Nadia) and #9 (names in posting texts were not checked; rows missing) genuine. In your own words:*
- *a) How can someone affected (for example an employer, or a recruiter named in a posting) actually reach you to contest a result?*
- *b) Deleting "including history" from the instructor's repo is not possible for you. What can you honestly promise instead?*
- *c) For §5: Nadia is fictional, so who really decides her work-authorization questions?*
- *d) Anything else you would change in the register.*

**My answer:**
a) Someone affected can contact me through GitHub to request a review or correction. I would check the original posting and correct the result if needed. They should not share private information in a public issue.

b) I can delete the files from my laptop and request removal from the instructor's GitHub repository. I cannot promise complete deletion from GitHub history because I do not control the repository or other people's copies.

c) Since Nadia is fictional, I should make decisions based on her defined profile. If her work authorization is unclear, I should leave the job pending instead of assuming eligibility. The international student office can provide general guidance but cannot decide for a fictional person.

d) I would update the register to include any missing files and check for people's names in the postings, not just email addresses. I would also mention that typing my name is not actual identity verification and that some privacy rules are not enforced by the code.