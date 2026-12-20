# REGISTER — AI-use register for my job-search agent

Yudan Zhou (@yudanzhou) · INFO 7375 · 2026-12-13

A team-style register: what data the agent touches, who decides, what it may never do, whose data is involved, and when it must stop and ask.

## 1. Data

Labels follow the course policy: **public** (anyone can fetch it), **synthetic** (made up for this project), **personal** (about a real, identifiable person).

| Source / file | Label | Where it is stored | How long | How it is deleted |
|---|---|---|---|---|
| Board listings: Greenhouse `pinterest`, `databricks`; Ashby `ramp`; Lever `palantir` (public APIs on `config/allowlist.json`) | public | raw responses in `runs/*/evidence/` and `runs/replay-source/` on my laptop only (git-ignored, never uploaded); parsed postings in `runs/*/worker-*.json` | until the course ends (2026-12-20), then deleted from my laptop | delete the folders; they are not in GitHub. **The Canvas zip holds `worker-*.json` (posting text) and I cannot delete a submitted copy** (AUDIT-NOTE #15) |
| Per-posting lookups (status code only) | public | `runs/*/proposal.json`, `checks.json`, traces | same | same |
| Memory and notes (`runs/state/`) | public facts about postings, each labelled with its source | laptop, git, GitHub, Canvas zip | same | deleting the folder does **not** remove it from git history, the course GitHub repository (which I do not own) or Canvas (AUDIT-NOTE #15) |
| `persona/resume.json` — **Mira** | **synthetic** | everywhere the project is | same | — |
| Evaluation fixtures (`eval/eval-set.jsonl`, `posting` cases) and the premortem injection posting | **synthetic**, labelled FIXTURE | project | same | — |
| My name and GitHub handle as the author; my approval decisions (`runs/approvals/`) | personal (mine), by my choice | project, GitHub, Canvas | as above | I can delete them |
| My real résumé, contacts, job tracker, Claude conversation transcripts | **personal** | **not in the project**: they stay on my machine; Claude Code's own transcripts are in my user profile | my own choice | not uploaded anywhere by this project |
| Claude review of the documents (`review/`) | generated text, dated | project | as above | — |
| **Everything Claude Code read or wrote in this session** — posting text, run files, the review packet, my answers in chat | sent to **Anthropic** as the model provider (AUDIT-NOTE #14) | Anthropic's servers, under my Claude account's data settings | Anthropic's retention policy for my account, not mine | not deletable by this project; I can delete the conversation in Claude |

**Other people's data in posting text.** Postings are published by companies and can name recruiters or hiring managers. I searched today's 1,426 parsed posting texts for e-mail addresses: **0 found** (a plain-text regex; names were not searched). The agent stores posting text as fetched and never extracts, links or reuses a person's details.

## 2. Owners

| Question | Who |
|---|---|
| Who decides what the agent may do (allow-list, budgets, gate rules, approvers) | **me (Yudan)**: `config/allowlist.json`, `config/budget.json`, `config/gate.json`, `config/approvers.json`, changed only in a commit that gives the reason |
| Who approves a proposal | **me** (`config/approvers.json`); never the agent, never Claude (`test_agent_cannot_approve`) |
| Who can pause it | **me**: the agent only runs when I start a command; there is no scheduler or background job. Revoking an approval: add its fingerprint to `runs/approvals/revoked.json` |
| Who is accountable for acting on a shortlist | **me** — the agent proposes, a person acts |

## 3. Never

The agent may never:
- **apply, email, message, or log in.** It has no such tool: JS2 `agent/policy.py` never-list (`apply`, `send_email`, `send_message`, `login`), tested in `tests/test_gate.py`;
- **fetch beyond the allow-list**, or use anything but GET over https (`Policy.check_fetch`, tested);
- **scrape career pages**: it reads only the boards' public JSON APIs, the documented way to read these boards;
- **store another person's data** beyond the posting text the company published;
- **write outside `runs/`** — enforced for the new gate code (`check_write` in `agent/gate.py`, `agent/evalset.py`); JS4's older writes are kept in `runs/` only by fixed paths (JS4 R7, still open);
- **approve its own proposal**, or treat a changed proposal as approved (fingerprint, P1);
- **send any draft**: this agent writes no outreach drafts at all. I chose not to use Madison or the Reallocation Engine: I have no verified résumé source in this project (Mira is fictional), and nothing about me is claimed.

## 4. People

| Person | How their data touches the project | Consent | How they could contest a result |
|---|---|---|---|
| **Me** | author name, GitHub handle, my approval decisions | mine | — |
| **Mira** | the persona the filter scores for | **none needed and none claimed: Mira is fictional.** A simulated person is not consent from anyone | — |
| **Employers** | their public postings, fetched through their public APIs | not asked. I rely on the postings being published for applicants to read, and keep requests few. The caps (12 for the workers, 15 lookups) are **per command, not per run** (AUDIT-NOTE #6): on 2026-12-13 the commands together made 4 listing requests and about 50 per-posting lookups (FRICTIONAL #8) | the agent's output is a private shortlist, published nowhere. If an employer thought a posting was described wrongly (e.g. "rules out sponsorship"), every label cites the sentence it came from, and the posting's own URL; I would correct or remove it |
| **Recruiters / hiring managers named in postings** | possibly named in posting text | not asked | they could ask me to delete the text; I would delete my local copies and ask the course staff to remove the GitHub copy; the Canvas copy I cannot remove |

## 5. Deferral: where the responsible output is "stop and ask a person"

**Work authorisation.** When a posting's only evidence about sponsorship is its own sentence saying it sponsors (JS4 R5 showed such a sentence can be planted), or when it names F-1, OPT, CPT or STEM OPT, the agent does **not** decide. It removes the item from the proposal, marks it ESCALATED, and says who can judge: the university's international student office, or the employer's recruiter, asked by me. Tested: `test_escalation_rules`; seen on the fixtures `fx-injection` and `fx-opt` (EVAL §2).

What it **misses**: today's item 8 ("must be currently legally authorized to work in the United States") and item 6 (an export-control clause) were not escalated, because the rule matches only the four words. A person should have been asked; I noted it in my review (EVAL §3).
