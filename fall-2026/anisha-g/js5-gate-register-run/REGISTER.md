# REGISTER.md: the AI-use register for my job-search agent
**Anisha Gaikar · JS5.** Claude Code filled the facts columns ("What it is", "Where it is stored"). **Every answer after "My answer:", and every cell marked _(me)_, is typed by me.**

## 1. Data: every source and file
For each row, fill the 3 columns marked _(me)_:
- **Label:** `public`, `synthetic` or `personal`, by the course policy.
- **Kept how long.**
- **How deleted.**

| # | Source or file | What it is (Claude Code) | Where it is stored (Claude Code) | Label _(me)_ | Kept how long _(me)_ | How deleted _(me)_ |
|---|---|---|---|---|---|---|
| 1 | Job boards (Greenhouse, Lever public APIs) | Public job postings from 5 companies, fetched by GET with no login | Fetched live; copies in rows 2–3 | | | |
| 2 | `data/dec13/raw/` | Raw board responses, 20 MB | My laptop only (`.gitignore`), never on GitHub | | | |
| 3 | `data/dec13/corpus_*.jsonl.gz`, `out/` | The postings as parsed: id, title, location, text; and the agent's outputs | This folder, on my laptop and on GitHub | | | |
| 4 | `persona/resume.json` | Nadia Okafor, the made-up candidate (example.com email, 555 phone) | This folder, on my laptop and on GitHub | | | |
| 5 | `eval/`, `APPROVAL.md`, `REGISTER.md`, `FRICTIONAL.md` | My own labels, decisions and log | This folder, on my laptop and on GitHub | | | |
| 6 | `state/approvals.jsonl` | Who approved what, and when (my name) | This folder, on my laptop and on GitHub | | | |
| 7 | My Claude Code conversation transcripts | My chats with Claude Code while building this | My laptop only (`~/.claude/`), never in this folder | | | |
| 8 | My real résumé, contacts and job tracker | Not used by this agent | Not in this project | | | |

*Facts checked by Claude Code on 2026-12-14: no email addresses appear in the 1,717 posting texts (a regex scan). Names of people inside posting texts were not checked.*

## 2. Owners
*Who decides what the agent may do? Who can pause or stop it, and how?*

**My answer:**

## 3. Never
*What must the agent never do? The brief lists: apply, email, message, scrape beyond the allow-list, store another person's data. Add anything else you would forbid, and say how each "never" is enforced (for example: the allow-list in `js4/policy.py` refuses anything but GET to the 2 job-board hosts).*

**My answer:**

## 4. People
*Whose data touches this project (you? Nadia? recruiters named in postings? classmates)? How did each consent? Remember: "simulated people are not consent". How could someone affected (for example, an employer whose posting the agent rejected) contest a result?*

**My answer:**

## 5. Deferral: "stop and ask a person"
*Describe one real case where the responsible output is "stop and ask a person", not an answer. Who is that person?*

**My answer:**
