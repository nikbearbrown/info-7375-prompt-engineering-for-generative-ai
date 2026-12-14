# REGISTER.md: the AI-use register for my job-search agent

Riya Kapadnis · INFO 7375 · JS5 · v1.0 · drafted 2026-12-11, confirmed by me 2026-12-13

Plain answers to the brief's five questions. Owner decisions are mine unless a line says otherwise. Claude drafted the
wording from my APPROVAL.md answers and the code; I checked each line against the folder before signing it below.

## 1. Data: every source and file

Labels follow the real policy, not the label most likely to pass: **public** (anyone can read it from the source),
**synthetic** (made up, about nobody), **personal** (about a real, identifiable person).

| Data | Label | Where it is stored | Kept how long | How it is deleted |
|---|---|---|---|---|
| Board list bodies from the Greenhouse and Ashby public APIs (`runs/<run>/raw/*.json.gz`, re-check copies) | **public**, but they can contain **personal** data of third parties (a hiring manager's name in a job description) | this folder, on my machine and in the course GitHub repo | until JS5 grades are final, at most to 2027-01-31 | `git rm` of the raw folders. **Git history keeps old commits**; full removal needs a history rewrite, which I have not done and cannot promise for a shared course repo |
| Derived files: `evaluated.jsonl.gz`, `proposal.json`, `summary.json`, review sheet, eval cases | public (copied fields of public postings) | same | same | same |
| Persona Arya Sahni (`../js4-plan-evidence-memory/persona/arya-sahni.json`) | **synthetic** | JS4 folder | course lifetime | `git rm` |
| SEEDED eval cases and the staged-failure copy | **synthetic** edits of public postings, labeled SEEDED | `evalset/`, `runs/<run>/` | same as raw | same |
| My eval labels and my decision records (my name, times, my notes) | **personal (mine)** | `evalset/labels.json`, `state/` | course lifetime | `git rm`; same history limit |
| My real résumé, contacts, job tracker, Claude Code transcripts | **personal** | **never in this folder**: my machine only | my choice | not applicable here |
| The Claude review of the packet (one headless `claude -p` response) | model output about public + synthetic content | `review/` | course lifetime | `git rm` |

Nothing here is internal company data. Nothing personal of anyone else is extracted, indexed, or used: the raw bodies
are kept as the companies published them, and no code reads names out of them.

## 2. Owners

| Decision | Owner | Can pause it |
|---|---|---|
| What the agent may do (boards, filter, actions) | **me** (Riya Kapadnis) | me |
| Approving a shortlist | **me only** (APPROVAL.md §3 rule 2) | me (refuse, defer, or revoke) |
| Escalated work-authorization questions | **OGS**, Northeastern Office of Global Services (they decide what the wording means for a student) | me (an escalated item stays out of the list) |
| The course repo and its history | the instructor (repo owner) | the instructor |

**Pause:** delete or rename `boards.json` and nothing can fetch; `python3 -m js5.cli revoke` withdraws a yes. There is
no scheduler: the agent runs only when I type a command.

## 3. Never

The agent may never: **apply** to a job, **email**, **message**, **log in** anywhere, send a **POST/PUT/DELETE**,
fetch any host outside `boards-api.greenhouse.io` and `api.ashbyhq.com`, fetch over anything but https GET, **store
another person's data** beyond the public posting body as published (no extracting names, no contact lists), or put my
real résumé or tracker in this folder. These are not switches: there is no code path for them
(`../js4-plan-evidence-memory/js4/policy.py`, `ALLOWED_HOSTS`, `ALLOWED_METHODS`). The only write the gate makes is the
local apply-later list.

## 4. People

| Person | How their data touches the project | Consent | How they could contest a result |
|---|---|---|---|
| Me | my labels, decisions, name | I am the owner and chose this | I can revoke or edit (and say so) |
| Arya Sahni | none: she does not exist | **simulated, so there is no consent to have**. A simulated person is not consent from anyone |
| Hiring managers / recruiters named inside a posting | their name is in a public body we saved | **no consent asked.** The company published it; we keep it only inside the raw body, never extract it | open an issue on the course repo or email me; I remove the raw file in the next commit (history limit in §1) |
| Companies (Databricks, Anthropic, OpenAI, Notion) | their public postings; the agent "skips" or "keeps" them | public APIs used as published, GET only, a few requests per run | same route; they can also ask me to stop fetching their board |
| OGS staff | an item is routed to them | **not contacted in this assignment.** "Escalate" marks the item; it does not prove anyone read it |
| Classmates | none: I never read their JS5 folders | n/a |

## 5. Deferral: one case where the responsible output is "stop and ask a person"

**Contradictory work-authorization text.** If a posting says both "visa sponsorship is available" and "must be
authorized to work without sponsorship", the agent does not guess. It marks the posting **escalate**, keeps it out of
the shortlist, and lists it for OGS on the review sheet. Reason: a wrong guess either hides a job Arya could get, or
puts her on a job that will reject her for her visa status, and neither the agent nor I can read the company's
intent. Eval case **S1** (SEEDED) tests it.

**Status, corrected 2026-12-13 after the Claude review (finding #2): this deferral is designed but has failed every
time it was tested.** The agent kept S1 (FINDINGS F2), escalated nothing in the eval or the live run
(`held_for_ogs: 0`), and kept the SEEDED "not eligible for visa sponsorship" posting (F7). The two items "held for
OGS" in the live run were escalated **by me** in my review, not by the agent. Until the phrase gaps are fixed, the
stop-and-ask happens only if I read the sponsorship lines myself.

## Sign-off for this register

Checked by me: Riya Kapadnis, 2026-12-13 (I read it and answered "OK as written" in my session; the retention dates and the delete-on-request rule are my choices)
