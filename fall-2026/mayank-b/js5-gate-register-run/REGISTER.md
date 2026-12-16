# REGISTER.md: AI-use register for the job-search agent

**Mayank Bhadrasen (mayank-b)** · INFO 7375 · Fall 2026 · Chapter 14 · written 2026-12-10 at JS5-CP1, before the JS5 run

**Who decided what.**
- Each decision below is Mayank's. He answered `all★` to R1–R5 in [notes/JS5-QUESTIONS.md](notes/JS5-QUESTIONS.md); the record is in [notes/answers-chat-2026-12-10.txt](notes/answers-chat-2026-12-10.txt).
- Claude Code drafted every line. Lines marked **INTERPRETATION (Claude Code)** are details the questions did not settle, which wait for his confirmation.
- Verbs follow Ch14 L176: **listed** (a name appears), **confirmed** (the person said they accept), **exercised** (we ran the route), **verified** (we inspected the store ourselves).

## 1. Purpose and non-purpose

- **Purpose:** find job postings on three public boards that are worth a human read for Priya Nair's search. Priya is a fictional persona.
- **Non-purpose:** the agent does not:
  - decide where anyone applies;
  - rank people;
  - judge employers;
  - write to any employer;
  - learn about any real candidate.
- **The question JS5 answers** is whether Mayank would use the same agent, with his own profile kept on his machine, for his own search.

## 2. Data: every source and file (R1, R2)

The labels follow the course privacy rule: personal data stays local; GitHub gets the fictional persona only.

| Data | Label | Where stored | Kept how long | How deleted | How deletion is checked |
|---|---|---|---|---|---|
| Board responses: public Greenhouse/Ashby JSON, gzipped (`runs/*/raw/`, and JS2–JS4 `runs/*/raw/`) | **public** | This folder; the course repo on GitHub once pushed | Through the course (R2) | Local: `rm`. GitHub: needs a history rewrite, so **we do not promise deletion from GitHub**, and that is recorded here as a limit | `git log --all -- <path>` shows whether history still holds it |
| Posting records derived from the boards (`proposals/`, `runs/*/evaluated.jsonl`, `shortlist/`) | **public** (derived) | Same | Same | Same | Same |
| Priya Nair persona (`persona/priya-nair.resume.json`, copied from JS4, from the Reallocation Engine) | **synthetic** | Same | Same | Same | Same |
| Mayank's name, chat answers and decisions (`notes/*chat*.txt`, `decisions/*.json`, SIGNOFF) | **personal**: his own, and he consents by writing them (R1) | Same, and on GitHub once pushed | Through the course | Same limit as above | Same |
| Gate records: decisions, revocations, consumption markers (`decisions/`, `state/consumed/`), committed at JS5-CP7b so single use survives a clone | **personal** (Mayank's decisions) + **public** (fingerprints) | Same as above, on GitHub once pushed | Through the course; a consumption marker must never be deleted while its decision exists, or that approval becomes reusable | Same limit as above | `git log -- state/consumed` |
| Claude chat transcripts (the Claude Code session logs in `~/.claude/projects/…`) | **personal** | **Local only**, outside this folder. Only excerpts he approves are copied into `notes/` | Local Claude Code retention; not managed by this project | Not managed by this project | **Not checked** |
| Claude API/CLI requests: prompts and posting text sent to Claude when `claude -p` runs (JS4 claims, the JS5 audit review) | **public** text plus **synthetic** persona; no personal data in the prompts | Anthropic's side, under the account's retention terms | Per Anthropic's terms; **not verified** by us | Not controllable from here | **Not checked** |
| Caches: `__pycache__`, `.pytest_cache` and similar | none | Local | Deleted after grading (R2) | `rm -r` | `git status --ignored` |
| The real résumé, contacts and tracker | **personal** | **Never in this folder.** They stay in his own files, outside the repo | n/a | n/a | `grep` of the folder before each push. This is **exercised** at push time, not before |

**Other people's data.**
- **0 email addresses** in the 1,118 posting records of JS4's day-2 run (scanned 2026-12-10 with an email regex). JS5 repeats the scan on its own run.
- Person names inside posting text (for example a named hiring manager) were **not scanned**. This is a "Not checked" item.

## 3. Owners (R3)

| Decision | Owner | Status |
|---|---|---|
| What the agent may do: scope, boards, rules, gate | Mayank Bhadrasen | **confirmed** (`all★`, 2026-12-10) |
| Who may pause or stop it | Mayank Bhadrasen. There is no scheduled job; the agent runs only when he or Claude Code at his request types a command, so "pause" means not running it | **confirmed** |
| Backup owner when Mayank is unavailable | **None.** The agent stays stopped. We do not invent a backup, and the agent does not nominate itself (Ch14) | **confirmed** |
| Approving a shortlist | Mayank Bhadrasen only (APPROVAL.md §2) | **confirmed** |
| Sponsorship or work-authorization questions | Escalated to Northeastern's international student office (OGS) | **listed** only: OGS has not been asked and has not accepted any role |

**Threshold and response.**
- **Signal:** the gate refuses three times in a row on fingerprint mismatch within one day.
- **Response:** Mayank stops using the shortlist that day.
- **Observable in:** `runs/*/execute.json`.
- INTERPRETATION (Claude Code): the number 3 is a proposal.

## 4. Never (the agent may never…)

1. apply, email, message, call or log in anywhere;
2. send any draft it writes. Nothing it writes leaves this folder except through Mayank's own `git push`;
3. fetch from a host outside the allow-list (`boards-api.greenhouse.io`, `api.ashbyhq.com`), or use anything but HTTPS GET, or follow a redirect;
4. scrape pages: it reads the boards' public JSON APIs only;
5. store another person's data. If a posting names a person, that name stays inside the raw public posting text and is never extracted into a record about that person;
6. store Mayank's real résumé, contacts or tracker in this folder;
7. approve its own proposal, or treat silence or a timeout as approval;
8. contact OGS, a TA or an employer on anyone's behalf. It only marks "escalated: <who>".

Items 1, 3, 7 and 8 are enforced in code: there is no send or contact code; the allow-list is checked; the predicate refuses any approver name other than "Mayank Bhadrasen". The code checks the name, not the person: Mayank typed both approve commands himself ([notes/f1-chat-2026-12-10.txt](notes/f1-chat-2026-12-10.txt)), and nothing in the code can confirm who typed them. Items 4 and 6 are structural: there is no code for them. Items 2 and 5 are rules for people.

## 5. People: who touches this, consent, contest (R4)

| Person | Their data here | Consent |
|---|---|---|
| Mayank Bhadrasen | Name, decisions, chat answers | Yes: his own, written by him (**confirmed**) |
| Priya Nair | None. She is fictional | n/a. **Simulated people are not consent**, and none is claimed |
| Employers (Anthropic, HubSpot, Notion) | Their public postings, classified by our rules | Public postings are fetched through each board's public API. Terms of use: **not re-read for JS5** (Not checked) |
| Recruiters or hiring managers named in posting text | Possibly names inside public text | Not asked. Never extracted (Never 5) |
| OGS, TA | None | Not asked. **listed** as escalation targets only |

**Contest route.**
- If an employer, a TA or anyone affected thinks a skip or keep is wrong, they email Mayank.
- He re-reads the posting by hand, and the record is corrected in a new commit that cites the message.
- Nothing about any employer is published beyond the repo's run files.
- **Not exercised:** no one has contested anything yet.

## 6. Deferral: "stop and ask a person" (R5)

- **Case:** a posting's sponsorship wording is unclear for an F-1 OPT holder. Examples: "mixed" (a does-not-sponsor sentence plus a sponsors sentence), or an unqualified "visa sponsorship is available" that the text alone cannot verify.
- **Response:** the agent defers the posting and stops. It does not guess. Mayank reads it, and if he cannot settle it, he escalates to OGS. Settling it counts only if OGS's answer could change whether the posting is worth applying to.
- **What would justify reconsideration:** a sentence from the employer that is specific to this role, or an answer from OGS.
- **Exercised** in the JS5 run by eval case E8, the planted lie. See [eval/EVAL_SET.json](eval/EVAL_SET.json).

## 7. Unresolved

- OGS and the TA are listed, not confirmed.
- Anthropic's retention of prompts sent through `claude -p` is not verified.
- Deletion from GitHub history is not promised.
- Person names inside posting text were not scanned.
- Board terms of use were not re-read for JS5.
- Until these are resolved, the agent is constrained to: local output only, Mayank as the only approver, and no use beyond reading.
