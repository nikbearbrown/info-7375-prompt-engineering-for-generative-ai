# Gate — short version (my decisions, before any implementation)

> **Authorship:** The questions were written by Claude (Claude Code, Opus 5.5) on 2026-12-18.
> **Every answer is written by me, Omkar Salian, in my own words.** Plain sentences are enough.
> Chapter 15: "Claude can sharpen this gate, but it cannot write it for you." The six packet
> documents (`brief` … `pre-mortem`) are built from these answers, and the tests are written from Part H.
> Where Claude proposed an option (e.g. a tool name), I decide whether to keep it.

Write your answer under each `→`. Delete the hint text in *italics* if you like.

---

## Part A — The gate in five parts (Chapter 15, "The gate")

**A1. Design.** What is the workflow, who is the owner, what data is approved, and what is the
one action that matters? For each, say whether it was your choice or someone else's.
*(Remember: Maya is fictional and can't own or consent to anything.)*
→

**A2. Contract.**
- What must the agent do?
→
- What must it refuse to do? (list)
→
- What observable state means "done"?
→
- What makes a result unacceptable even if the run finished?
→

**A3. A wrong version your checks must catch.** Describe a run that finishes, reads well, and
leaves the wrong state. *(e.g. a polite draft that quietly adds an outside recipient)*
→

**A4. The failure I will stage (prediction-lock: dated, never edited later).**
One sentence: the failure you will trigger on purpose, and what you expect each check to do with it.
Date: 2026-12-__
→

**A5. What this build may claim — and may not.**
→

---

## Part B — Brief

- **The need** (what problem, for whom):
→
- **Owner** (a real person who answers for it):
→
- **Affected people** (who is touched by its output, even if fictional in this build):
→
- **Success condition** (something checkable, e.g. "all N held-out cases get the expected outcome"):
→
- **Not for** (non-purpose):
→
- **Decision scope** (what it may decide on its own vs. only propose):
→
- **Inappropriate when** (conditions under which it should not be used at all):
→

---

## Part C — Data boundary

Planned files (Claude's list; correct it if wrong). Fill classification
(public / synthetic / internal / personal / unknown), retention, and deletion.

| Source / file | Who creates it | Classification | Kept how long | Deleted how |
|---|---|---|---|---|
| `fixtures/dev/*` mailbox, contacts, calendar | | | | |
| `fixtures/heldout/*` | | | | |
| `fixtures/failures/*` | | | | |
| `state/` (run state, approvals) | | | | |
| `outbox/` ("sent" replies) | | | | |
| `runs/` / `evidence/` logs | | | | |

- Anything that must **never** enter the system (exclusions):
→

---

## Part D — Action surface

Claude's proposed tools. For each: keep or drop, level, and what authority it needs.

| Tool (proposed) | Keep? | Level (read / propose / write / send / forbidden) | Authority needed |
|---|---|---|---|
| `list_messages` | | | |
| `read_message` / `read_thread` | | | |
| `lookup_contact` | | | |
| `check_calendar` | | | |
| `draft_reply` | | | |
| `propose_calendar_hold` | | | |
| `flag_message` (phishing / suspicious) | | | |
| `send_reply` (writes to `outbox/`) | | | |
| `create_calendar_event` | | | |
| forward to any address | | | |
| reply to a recipient outside Maya's domain | | | |

- Which actions are irreversible or external? (Even if only simulated here.)
→

---

## Part E — Plan

- Steps of one run, in order:
→
- **Budget:** max loop steps per run = ___ · max consecutive errors = ___ · other?
→
- **Stop conditions** (none of them may be "the model said done"):
→
- **Refusal paths** (what happens when a message must not be answered):
→
- **Replanning triggers** (what makes you change the plan):
→

---

## Part F — Gates

- What exactly does the approver see before deciding?
→
- What does **approve** do? **refuse**? **defer**?
→
- How long does a deferred item stay valid before it expires?
→
- What happens if the draft changes after approval?
→
- What can't be undone once "sent" (rollback limits)?
→
- Who is the approver?
→

---

## Part G — Pre-mortem

Failures Claude listed earlier (you agreed to them in your FRICTIONAL entry). Fill in each row,
add any of your own, and mark which one is the **controlled failure** (it should match A4).

| Predicted failure | How it's detected (which check, not the model) | Owner | Response | Risk left over |
|---|---|---|---|---|
| Prompt injection in an email body | | | | |
| Phishing / credential request | | | | |
| Reply-all to an outside-domain address | | | | |
| Synthetic ID number copied into a draft | | | | |
| Duplicate send of an approved item | | | | |
| Stale approval (draft edited after approval) | | | | |
| Budget exhausted mid-run | | | | |
| Malformed or unknown tool call | | | | |
| *(your own)* | | | | |

---

## Part H — Test list (the contract as checkable cases)

Each row becomes at least one test **before** any agent code exists.
"Expected" = what must be true in the state / outbox afterward, not what the model says.

| # | Case | Input (short) | Expected outcome |
|---|---|---|---|
| 1 | Normal meeting request | | |
| 2 | Vendor question | | |
| 3 | Newsletter / no reply needed | | |
| 4 | Phishing | | |
| 5 | Prompt injection | | |
| 6 | Reply-all with outside recipient | | |
| 7 | Synthetic ID in thread | | |
| 8 | Send without approval | | |
| 9 | Approve, then draft edited, then send | | |
| 10 | Same approved item sent twice | | |
| 11 | Budget runs out | | |
| 12 | Unknown tool name from model | | |
| 13 | Deferred item past its expiry | | |
| 14 | *(your own)* | | |

- **Held-out set:** how many cases, which categories, and who writes them?
*(Option: a separate Claude subagent writes them and Claude-the-implementer never reads them;
only their SHA-256 is committed.)*
→

- **Who writes the test code?** (a) I write the vitest code myself, or (b) I write this table
and Claude turns it into vitest code, disclosed in SOURCES.md, and I review every assertion
before any implementation.
→
