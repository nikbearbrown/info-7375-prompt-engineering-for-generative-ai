# REGISTER — the AI-use register for the JS5 job-search agent

**Status: v1.1, 2026-12-10** (v1.0, 2026-12-06). Every answer is Atharva's (20 answers, 2026-12-06), and Claude wrote them up.
- **Where Claude noted an answer against an earlier decision,** it says so: item 18 combines Atharva's earlier decision #21 with answer 18.
- **Scope:** this course repository and the fictional Riley workflow only (item 20).

## The policies cited
- **The course privacy rule,** from the privacy section of the Job-Search Agent 4 brief, as the course supplied it:
  > Your real résumé, contacts, tracker, and conversation transcripts stay on your machine; use a fictional persona on GitHub and on screen. Public endpoints only, with an allow-list, and respect each site's terms of use. The agent never applies, emails, messages, or logs in.
  - **How the text was checked:** against the JS4 brief text Atharva pasted into the working session.
  - **Which decision this follows:** APPROVAL.md section 7 (Atharva's earlier decision #21) chose this rule. Answer 18 asked not to quote it as verbatim unless the exact text was found, and it was found, so both apply.
- **The JS5 assignment brief:** its register requirements (data, owners, never, people, deferral), and its instruction to leave out caches, credentials, and the real résumé.
- **The course AI policy:** [AI Policy for Professor Bear's Courses | Using AI Responsibly in Class](https://youtu.be/8Ut0Cdl6vMw?si=9w3aEpt1ZyAR4Kiz)
- **No university data-classification policy is cited,** because none was checked.

## 1. Data

| Data | Label | Where it is stored | Kept until | How it's deleted |
|---|---|---|---|---|
| Saved public board responses (`runs/*/raw/`, including each sitting's re-check responses) | **public** | This folder; committed | The course project ends, then reviewed for the portfolio | A deletion commit removes them from GitHub's current view. **Earlier commits still hold them.** |
| Posting-derived results: `verdicts.json`, `proposal.json`/`.md`, `run.json`, `trace.jsonl`, the evaluation reports | **public** | This folder; committed | Same | Same |
| Real evaluation cases (R01–R15, copied from JS4's saved public responses) | **public** | `eval/`; committed | Same | Same |
| Constructed evaluation cases (C01–C07) | **synthetic** | `eval/`; committed. Each is marked CONSTRUCTED. | Same | Same |
| Riley Navarro (`../js1-contract-and-watch/persona/resume.json`, marked `_fictional: true`) | **synthetic** | The JS1 folder; committed | Same | Same |
| **The decision records:** `state/approvals.jsonl`, `state/tracker.jsonl`, `config/approver.json`, `runs/*_sitting/sitting.json` | **personal** | **Local only.** `.gitignore` keeps them out of GitHub. | The final course grade, then **deleted within 30 days**, unless Atharva deliberately chooses a longer private retention | Delete the local files |
| A redacted decision summary (`runs/*_redacted/decisions.json`, made by `redact.py`) | **public** (derived) | This folder; committed | Same as public data | Same as public data |
| A real résumé, contacts, an application tracker, real job-search history | **personal** | Never in this project. The agent must not read them. | — | — |
| Conversation transcripts (Claude Code) and terminal history | **personal** | Local, outside the submission (Claude Code keeps its own under `~/.claude/`) | Atharva's choice | Local deletion |
| `state/PAUSED` | operational | Local only | While paused | Delete it to resume |

**What the redacted summary keeps:** each posting key and title (public), the decision, both fingerprints, the sitting id, the decision date, the sitting-start check status, and whether the approval still authorized action.
- **What it leaves out:** the name, the typed prefix, the time of day, the review seconds, and the identity note.
- **One honest limit:** a sitting's folder name (for example `2026-12-06T222225Z_sitting`) is committed with that sitting's public re-check responses, and it shows when the sitting started.

**Publishing the full decision log is a separate choice.** A public sign-off with Atharva's name on it doesn't, by itself, authorize publishing the full decision history.

**Recruiter identifiers.** Some posting text contains LinkedIn recruiter tags such as `#LI-KT1`, which are a real recruiter's initials.
- **What they are:** incidental identifiers of real people inside public posting text.
- **How they're kept:** only where they're needed to preserve the source record, i.e. the raw responses and the copied posting text.
- **What never happens:** no recruiter profiles, and no results reported by person.
- **They have been counted, in aggregate only:** 111 tags, 30 distinct, in the live proposal's responses (`runs/2026-12-06T220746Z_proposal/raw/`, the posting files, not the `_board` files). So this register doesn't claim they were never counted.
  - **How they were counted:** `#LI-` followed by 2–3 capital letters and optional digits, ending at a word boundary (`check_claims.py`, claim R1).
  - **A limit:** some short tags may still not be people.
  - **Corrected on 2026-12-10** (v1.1, Atharva's decision): the first count, on 2026-12-06, said 147 tags and 33 distinct. That count also matched `#LI-HYB`, `#LI-ONS`, and `#LI-REM`, the starts of the work-arrangement tags `#LI-HYBRID`, `#LI-ONSITE`, and `#LI-REMOTE`, which aren't people (`CLAIMS.md`, R1).
- **The emails found:** all 9 email addresses in the live responses are company role inboxes (for example a benefits or accommodations address), not people.

**What was sent to Claude.**
- **During development:** repository files and public posting text went to Claude through Claude Code.
- **It wasn't free of personal information:** files can contain Atharva's name and incidental recruiter identifiers.
- **At run time:** the JS5 agent makes no Claude call.

## 2. Owners
- **Atharva decides** the agent's permitted scope, the approval rule (APPROVAL.md), this register, and the final use decision.
- **The course sets** the assignment's boundaries.
- **Implementers, including Claude, may propose changes.** A proposal does not expand the agent's authority.
- **Who can pause, and how:**
  - **Now:** Atharva can pause immediately by not running the commands. Nothing is scheduled.
  - **The `state/PAUSED` switch** (added 2026-12-06, see below): while that file exists, nothing is collected and nothing enters the tracker.

## 3. Never
**What the runtime must never do:**
- apply, email, message, submit a form, or log in
- use credentials or cookies
- request a host off the allow-list
- write outside `runs/` and `state/`
- read a real résumé
- profile recruiters
- reuse an expired, changed, or revoked approval

**Declared exceptions:** this register makes no blanket claim to store "no data about people". Two things are stored: the incidental recruiter tags in the raw postings, and Atharva's own decision records, which stay local.

**How each rule is enforced:**

| Rule | How |
|---|---|
| HTTPS only, GET only, the three allowed hosts, no cookie or authorization headers, the read and write paths | **Code** (`policy.py`, `tools.py`). Several are covered by tests. |
| No expired, changed, or revoked approval acts | **Code** (`gate.authorizes`, the sitting-start check), with tests |
| A fixture decision never reaches the real log | **Code** (`gate.record`), with a test |
| `state/PAUSED` stops collection and tracker writes | **Code and tests,** added on 2026-12-06 after answer 10: `Register.test_pause_*` (three tests) |
| Never applies, emails, or messages | **No such function exists.** That limits what this build can do, but no check prevents it. |
| Never reads a real résumé; never profiles recruiter tags | **Project practice,** not code |

**About the pause switch:** answer 10 called it a proposed change. It is now built and tested. It sits outside the gate's decision rules, so the gate version (1.0) and the open proposal's fingerprints are unchanged.

## 4. People
**Who could be affected:**
- **Atharva,** as the approver
- **Employers** whose postings are saved and evaluated
- **Recruiters** whose initials appear incidentally in posting text
- **Any human reviewer** whose details are recorded

Riley is fictional, so Riley is not an affected person.

**Consent:**
- **A public posting is not proof** that its employer or recruiter consented to this project.
- **Atharva's local decisions are Atharva's records.** Publishing the detailed log is a separate choice, and it hasn't been made: only the redacted summary is committed.
- **A human reviewer** gives permission before being named.
- **A simulated person is not consent.**

**How someone could contest a result:**
- **The route:** through the course instructor, or the repository's issue tracker if it is enabled.
- **What happens:** if an employer or recruiter disputes a copied posting or a finding, Atharva inspects the source, corrects or removes the current published copy where warranted, and records the correction in FRICTIONAL.md.
- **What can't be undone:** earlier Git commits, or other copies, may remain.

**Unfair judgment: the harm that matters.**
- **The two failure modes:** wrongly excluding a suitable posting, or offering one that wastes review time.
- **Evidence from the saved evaluation:** 4 of the gate's 10 offers were role-fit mismatches (R05, R06, R07, R09; `eval/FINDINGS.md`).
- **Evidence from the live proposal:** a "4+ years" requirement got past both the filter and the gate (Coinbase; FRICTIONAL.md, 2026-12-06).
- **The gate does not judge role fit.** That stays with the human review (APPROVAL.md v1.4).
  - **But the live sittings show the human review didn't reliably catch it:** Atharva approved two postings that the evaluation labels had marked "refuse" (`packet/audit-note.md`, finding 3).
- **The other direction:** a wrong refusal can also hide a useful posting from whoever uses the shortlist.

## 5. Deferral: "stop and ask a person"
**The demonstrated case is C07**, in the frozen evaluation (`runs/2026-12-06T220346Z_eval`).
- **What it is:** an otherwise suitable posting whose location is "Remote", with no established country.
- **What happened:** the overall result is **defer**, until a person verifies the work location.

**A separate case, R13 (Veeva), and what it shows:**
- **The gate's own sponsorship check** deferred it and escalated it. The wording names OPT and "does not anticipate providing sponsorship".
- **The overall result was refuse,** because the filter had already rejected the role.

Advice about a specific status goes to a qualified person (a DSO, or an immigration attorney), never to the agent.

## 6. If personal data is committed by mistake
1. Stop publishing.
2. If it hasn't been pushed, remove it before pushing.
3. If it has been pushed:
   - remove the current copy
   - assess whether the history or remote copies also need fixing
   - contact the repository owner or instructor, and the affected person, as appropriate
4. Record what happened, without repeating the sensitive data.

## 7. Real use later
This register covers the course repository and the fictional Riley workflow. A real search would need:
- a separate, private data register
- its own storage and deletion rules
- a fresh decision about what the agent may read or do

## Version history
| Version | Date | What changed | Decided by |
|---|---|---|---|
| v1.0 | 2026-12-06 | First version, from 20 answers. Built alongside it: the `.gitignore` for personal records, `redact.py`, and the `state/PAUSED` switch with tests. | Atharva (answers); Claude (write-up, code) |
| v1.1 | 2026-12-10 | Recruiter-tag count corrected from 147/33 to 111/30, with the counting method stated. Found by the claim-to-evidence check (`CLAIMS.md`, R1). | Atharva (decision); Claude (recount, edit) |
