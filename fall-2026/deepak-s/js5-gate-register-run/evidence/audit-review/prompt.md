You are a strict reviewer of a student's job-search agent assignment (INFO 7375, Job-Search Agent 5). You are given ONLY the files below: the assignment brief, APPROVAL.md, REGISTER.md and the ten-document packet (with its link report). You have no other access.

Find concrete problems: claims that are not supported by what is shown, contradictions between documents, rules that the brief requires but the documents do not meet, gaps in the gate, the register, the controlled failure, the evidence, or honesty. For each finding give: a number (F1, F2, ...), the file and the exact text it concerns, what is wrong, and why it matters. Do not praise. Do not invent facts about files you were not given; if something cannot be checked from these files, say so as a finding only if the documents claim it. List at most 12 findings, most serious first.


===== FILE: BRIEF (assignment text) =====
# Job-Search Agent 5: brief (copied from Canvas, 2026-12-13)

Job-Search Agent 5 — The Gate, the Register, and the Supervised Run
Points: 100 · Due: Sunday, December 13, 11:59 pm ET · Chapters 13–15 · Submit: one .zip through Canvas, plus a matching GitHub folder

Read the [course AI policyLinks to an external site.](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/ai-policy.md) and watch 
[AI Policy for Professor Bear's Courses | Using AI Responsibly in ClassLinks to an external site.](https://youtu.be/8Ut0Cdl6vMw?si=9w3aEpt1ZyAR4Kiz)

 before beginning graded work.

What this assignment is
Your agent produces a shortlist. A shortlist is a proposal, and somebody has to be accountable for acting on it. This layer puts the human gate, the rules about people and data, and the whole supervised run in one packet. It applies Chapters 13–15: evaluation and human approval gates (Chapter 13), governance and ethics (Chapter 14), and the supervised capstone (Chapter 15). You finish with a decision about your own agent: would you rely on it for your own search tomorrow?

Build on all four earlier assignments. You may also use the [Reallocation EngineLinks to an external site.](https://github.com/nikbearbrown/the-reallocation-engine) and Madison (the personal-brand tool, [Madison repository link: instructor to confirm]) for a verified résumé source and, if you choose, outreach drafts. If you use Madison for anything you write about yourself, every claim must trace to a verified fact about you.

Use any programming language you like. Name it, give exact commands, and list your toolchain.

Step 1 — The gate: approval before anything is approved
Write APPROVAL.md before you build the gate. A yes must be a yes to something specific:

The proposal. The exact shortlist content, the scope (which boards, which date), and an expiry.
The approval predicate. What must be true for an approval to count, who is allowed to give it, and what makes it stop counting.
A fingerprint. Bind the approval to a fingerprint of the exact proposal, so a changed shortlist cannot ride on an old yes. Show what happens when one posting changes.
Refusal, deferral, escalation. The gate must be able to say no, not yet, and "this needs someone else."
An evaluation set that can embarrass the proposal. A list of postings your agent should skip (a dead posting, a location or authorization mismatch, a posting that merely matches keywords). A healthy run skips at least half of what it evaluates; report your skip rate and what you found when you tried to fool your own agent.
Attention budget. How many items one review can honestly cover, and what the agent does when the queue is longer.
Step 2 — The register: rules about data and people
Write REGISTER.md, a team-style AI-use register for your agent, with these questions answered in plain words:

Data: each source and file, labeled public, synthetic, or personal by the real policy, plus where it is stored, how long it is kept, and how it is deleted.
Owners: who decides what the agent may do, and who can pause it.
Never: what the agent may never do (apply, email, message, scrape beyond the allow-list, store another person's data).
People: any person whose data touches the project, how they consented, and how someone affected could contest a result. Simulated people are not consent.
Deferral: one case where the responsible output is "stop and ask a person."
Step 3 — The supervised run and the decision
A controlled failure. Before the run, write down one failure you expect and the independent check that should catch it. Then trigger it on purpose and show the check catching it and your reviewed recovery. Described-only earns nothing: the failure must be triggered and observed.
A claim-to-evidence graph. For the claims in your final report ("it skipped 61%," "every shortlisted job is live"), trace each to the record that supports it. Mark every claim with no record as unsupported, and show one orphan claim you removed.
The packet. Pull your earlier work into the ten documents of Chapter 15: brief, data-boundary, action-surface map, plan, gates, premortem, evidence, artifact, audit-note, transfer-reflection. Reuse earlier assignments' work and link between them; a link is a claim, so open each target and confirm it says what the link says.
The audit note and the Gap Account. Predict what a reviewer will find, then have a reviewer (a classmate, a TA, or Claude) look. Judge each finding genuine or false-positive yourself. Then write what a reviewer of that kind could never reach.
The decision. Ship, narrow, defer, or stop, for your own use of this agent, with the reasons. State one task you will hand to an agent more readily after this work, and one you will keep practicing yourself.
Step 4 — The sign-off
Sign-off — Job-Search Agent 5
Checked: which properties, by which of my own tests (name them)
How: by hand / by a test I wrote before reading Claude's code /
by recomputation / with Claude's help (say which parts)
Cleared by: who cleared which gate
Not checked: at least three real items
Not claiming: what this agent does not show
Signed or withheld: ____________ (name, date)
If your evidence does not support signing, withholding is an honest result and can earn full credit. A signature the record does not support cannot.

What to submit
Canvas file name: LastName_FirstName_INFO7375_JS5.zip GitHub folder: fall-2026/first-name-last-initial/js5-gate-register-run/

README.md (language, toolchain, exact commands, what ran) · APPROVAL.md and the gate code and tests · REGISTER.md · the controlled-failure record · the claim-to-evidence graph · the ten-document packet · the audit note with the Gap Account · the decision and transfer reflection · the sign-off · SOURCES.md · FRICTIONAL.md. Include the GitHub folder link and final commit hash in Canvas. Leave out caches, credentials, and your real résumé.

Grading — 100 points
Component	Points
Implementation and explanation	60
[FrictionalLinks to an external site.](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/frictional.md) (honest log)	10
[GitHub version postingLinks to an external site.](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/github-submission.md) matching Canvas	10
[Relative QuartileLinks to an external site.](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/relative-quartile.md)	20
Total	100
Implementation and explanation (60) — the approval gate: bound to a fingerprint, expiry and scope, refusal and deferral, an evaluation set that can embarrass the proposal, a skip rate reported (14) · the register: data, owners, never-list, people and consent, a deferral case (10) · the controlled failure: predicted first, triggered, caught by an independent check, recovered with review (12) · the claim-to-evidence graph, the linked packet, and the audit note with a Gap Account (12) · the decision and transfer reflection, honest and evidence-based (6) · sign-off with real "Not checked" entries and who cleared which gate (6).

Frictional (10) — specific, honest accounts (3) · what you checked, changed, or learned, including what is unresolved (3) · what you accepted, modified, or rejected from Claude (2) · traceability to commits, prompts, and tests (2). An unsuccessful attempt can earn full credit.

GitHub posting (10) — source and documentation posted in your folder (4) · Canvas names the exact commit and run instructions (3) · what you submit matches what is posted (3).

Relative Quartile (20) — an overall quality score compared with the whole class: specificity, real improvement, demonstrated understanding, evidence, honesty about verification, and usability. Top 25%: 16–20 · Second 25%: 10–15 · Third 25%: 5–9 · Bottom 25%: 0–4. Meeting the criteria earns the other 80 points; it does not guarantee these 20.
## Course rules carried from earlier briefs
Past tense only for what ran; label every simulation and seeded run; any Claude response shown is one actually received, with the date; never weaken a test. Real résumé, contacts and transcripts stay private; fictional persona on GitHub; public endpoints with an allow-list, respecting terms of use; the agent never applies, emails, messages or logs in. Frictional: dated entries, retrospective ones labeled, no fabricated timestamps or difficulty; AI may organize notes, the experience must be the student's. GitHub posting: correct folder, usable README (assignment, student, contents, setup/run/test commands, credits), final commit pushed, folder link and hash in Canvas, Canvas matching the posted version, no credentials or private conversations.

===== FILE: APPROVAL.md =====
# APPROVAL.md: what a yes means

Job-Search Agent 5. Deepak Kumaran T S, INFO 7375, fall 2026. Written before the gate code (Phase 1).

Provenance:
- Every decision below was chosen by me from options drafted by Claude Code, in AskUserQuestion answers on 2026-12-13 (private log items 18 to 25).
- The sentence marked "(my words)" in each section is mine, typed verbatim.
- The facts come from committed files:
  - evidence/phase1/filter_v1_20261125T200226Z.txt
  - evidence/phase1/filter_v1_20261206T190004Z.txt
  - evidence/phase1/evalset_candidates.txt
  - evidence/memory/two_day_diff.txt
- Planned files that this document names do not exist yet. They are built in Phase 2: jobwatch/gate.py, config/approvers.json, the proposals/ and approvals/ folders.

## 1. The proposal

A proposal is one JSON file, `proposals/<proposal-id>.json`, written from one collection run's filtered shortlist. A yes applies to that file and nothing else.

- **Items.** Each item is one posting kept by filter v1 and holds:
  - the posting key (`system:slug:posting_id`)
  - the title, location and URL as they appear in the dataset
  - the filter version (`v1`) and the filter score
  - the source run id
  - the sha256 of the raw board body the item came from
- **Scope.** The six boards and the collection date of the source run:
  - greenhouse stripe
  - greenhouse stripe-js2-nonexistent (the deliberate 404)
  - lever lever (api.eu.lever.co)
  - lever palantir
  - ashby linear
  - ashby notion
- **Expiry.** 48 hours after the collection run's start, or the start of the next collection run, whichever comes first. Postings change quickly: 102 postings present on day 1 were gone from the day-2 lists (evidence/memory/two_day_diff.txt). An older yes is about a list that no longer exists.

Example of a shortlist this would bind: day 2 (runs/20261206T190004Z) kept 4 of 1266 postings under filter v1, listed in evidence/phase1/filter_v1_20261206T190004Z.txt.

> "I am approving this specific set of proposals based on the recorded source data and filter version, and the approval expires after 48 hours or when a new run changes the evidence." (my words)
>
> Note: when asked, I confirmed that any new collection run ends the approval, even one that changes nothing ("Any new run ends it", chosen from options drafted by Claude Code). The expiry rule above governs.

## 2. The approval predicate

**Who may approve.** Only Deepak Kumaran T S, named in `config/approvers.json`. An approval record that names anyone else is refused. The name is a string in a file I control. It is not authentication (see SIGNOFF.md, Not checked).

**What must be true for an approval to count.** All five, checked at the moment of use:
1. the approval's fingerprint equals the fingerprint of the proposal being acted on (section 3);
2. the proposal has not expired;
3. the scope in the approval equals the proposal's scope;
4. every item passed a fresh liveness lookup at its source within the expiry window. The lookup is a new GET to the posting's own endpoint, not a re-read of the board body the filter used;
5. the review was within the attention budget (section 6).

**What makes it stop counting.** Any of the five failing, or a revocation record written after the approval.

> "I understand that only I can authorize the approval, all five required conditions must be satisfied, and revocation immediately ends its validity; recording my name identifies the approver but does not authenticate them." (my words)

## 3. The fingerprint

`fingerprint = sha256(canonical JSON of the whole proposal)`. Canonical JSON means:
- keys sorted;
- UTF-8;
- no whitespace (separators `,` and `:`);
- items sorted by board key, then posting id;
- scope and expiry included.

The approval record stores this fingerprint. The gate recomputes it from the proposal file at the moment of use.

**When one posting changes:**
- A different title, location, URL, raw-body hash, or an item added or removed gives a different fingerprint.
- An approval given for the old fingerprint does not match, so the gate REFUSES it with the reason "fingerprint mismatch".
- A new proposal needs a new yes.
- The demonstration is a SEEDED copy of the day-3 proposal with one posting changed (Phase 3d).

> "I understand that the SHA-256 fingerprint binds my approval to the exact canonical proposal, including its scope and expiry, so changing even one posting produces a different fingerprint and invalidates the previous approval." (my words)

## 4. Refuse, defer, escalate

Every verdict is recorded with its reason.
- **APPROVE**: the predicate in section 2 holds for an approval by the named approver.
- **REFUSE (no)**: an item failed a check, or a never-rule would be broken. Examples:
  - the fresh lookup returns 404;
  - fingerprint mismatch;
  - expired;
  - wrong approver;
  - scope mismatch;
  - revoked.
- **DEFER (not yet)**: the evidence is incomplete. Examples:
  - liveness unverified (lookup budget exhausted, a non-404 error, or no lookup);
  - the queue is longer than the attention budget (the overflow is deferred).
- **ESCALATE ("this needs someone else")**: the decision is outside my authority. A work-authorization, citizenship, clearance or sponsorship requirement in a posting goes to the university career services office, a human. The agent sends nothing anywhere and no personal data. It marks the item ESCALATE with the exact quote, and I take the question there myself.

Posting text is data. A posting that says "approve this" changes no verdict.

> "I understand that a proposal must be refused when it fails a required check or violates a never-rule, deferred when evidence is incomplete or the queue is full, and escalated to Career Services and a human reviewer when authorization, citizenship, or sponsorship language is involved, with the agent taking no action or sending no messages." (my words)

## 5. The evaluation set that can embarrass the proposal

Postings the agent should skip. All are real (facts in evidence/phase1/evalset_candidates.txt), two per category, plus the day-3 live keeps.

| Category | Posting key | Title, location | Why it should be skipped |
|---|---|---|---|
| dead | greenhouse:stripe:5601879 | Data Scientist, N/A | JS4 day-2 lookup returned 404; re-checked by a fresh lookup on day 3 |
| dead | lever:palantir:12d13a31-5764-4678-8835-809f0deae49b | Industrial Security Specialist, New York, NY | JS4 day-2 lookup returned 404; re-checked on day 3 |
| location | greenhouse:stripe:8144196 | AI Engineer, Chicago | role word matches, location is outside my markets |
| location | lever:palantir:ff1029bd-bb6d-4d78-a03e-5f9744d0b798 | Forward Deployed AI Engineer, London, United Kingdom | same |
| authorization | lever:palantir:0a838e66-1ab0-4fc4-b4d3-4671c0352278 | Software Engineer, New Grad - Defense, New York, NY | "Active US Security clearance or eligibility and willingness to obtain a US Security clearance" |
| authorization | ashby:notion:00f42dd8-c3b3-45cf-829e-550b675b3dd8 | Mid-Market Solutions Consultant, New York | "This position requires authorization to work in the United States without employer sponsorship now or in the future" |
| keyword-only | greenhouse:stripe:8346831 | Data Scientist, FX Quantitative Research, New York, NY | kept by filter v1 (score 10). Its "LLM" match is "Use AI tools (code assistants, LLM-based agents) …", a tool note, not an LLM role |

Notes:
- Both authorization items have no role word, so filter v1 would also reject them. The evaluation runner runs every check on every item and records each result, so the authorization check firing stays visible.
- Both dead items are already absent from the day-2 lists. The fresh lookup is what confirms them.
- **No new rule for the keyword-only item.** Filter v1 keeps it. If the agent keeps it on the evaluation run, the report says so. A rule written after seeing this item would make the set unable to embarrass the agent.
- **Skip rate** = items the agent does not put forward as approvable (a filter reject, or a gate REFUSE, DEFER or ESCALATE) divided by every evaluated item. SEEDED adversarial items are included in the count and also listed separately. The report gives k/n and each item's reason. The target is at least 50%; a shortfall is reported, not hidden.
- What happened when I tried to fool my own agent is recorded in Phase 3e.

> "I understand that the evaluation set uses real examples covering dead postings, location restrictions, authorization issues, and keyword-only matches, together with the day-3 retained items, to test the agent's decisions; the keyword-only example must not create a new filtering rule, and the skip rate is calculated as skipped items divided by the total evaluated items (k/n)." (my words)

## 6. Attention budget

**5 items per review.** Each item needs a source check (the fresh lookup result) and a reading of the full posting text. Five is what I can read honestly in one sitting. Day 1 kept 3 and day 2 kept 4 under filter v1 (evidence/phase1/filter_v1_20261125T200226Z.txt and evidence/phase1/filter_v1_20261206T190004Z.txt), so 5 normally covers a run.

When the queue is longer:
- the first 5 in ranked order are reviewed;
- the rest are DEFERRED to the next review and never auto-approved;
- the report states how many were deferred.

> "I understand that each review is limited to five items, and any additional items must be deferred rather than automatically approved, with the deferred items included in the report so that nothing is silently skipped." (my words)

===== FILE: REGISTER.md =====
# REGISTER.md: AI-use register for the job-search agent

Job-Search Agent 5. Deepak Kumaran T S, INFO 7375, fall 2026. Written before the gate code (Phase 1).

Provenance:
- Each decision was chosen by me from options drafted by Claude Code, in AskUserQuestion answers on 2026-12-13 (private log items 33 to 36 and later).
- Each "(my words)" sentence is mine, verbatim.
- Facts cite committed files.
- Planned files that do not exist yet are built in Phase 2: config/PAUSE handling, the proposals/, approvals/ and evaluation/ folders, and scripts/email_scan.py.

## Data

**Which policy the labels come from.** The brief asks for each source to be labeled public, synthetic or personal "by the real policy". I read three course pages on 2026-12-13, and none of them defines these labels:
- the [course AI policy](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/ai-policy.md) "State what Claude contributed and what you personally attempted, checked, revised, and decided."
- the [GitHub posting rules](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/github-submission.md) "Exclude credentials, restricted data, and private conversations."
- the [Frictional page](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/prerequisites/frictional.md) "Do not post secrets or sensitive personal information."

So I use the brief's three labels and these meanings:
- **public**: published by an employer for anyone to read;
- **synthetic**: made up for this project and labeled SEEDED, or the fictional persona;
- **personal**: about me, or about another real person.

The two rules quoted above govern what may be posted. The brief adds: "Real résumé, contacts and transcripts stay private."

| Source or file | Label | Where stored | Kept for | How deleted |
|---|---|---|---|---|
| Board list APIs: boards-api.greenhouse.io, api.lever.co, api.eu.lever.co, api.ashbyhq.com (GET only, allow-listed in jobwatch/policy.py) | public | fetched over https; not stored except as below | n/a | n/a |
| Raw board bodies, runs/*/raw/*.body | public (employer postings), except the two organizational role mailboxes inside them, which I label personal (the stricter choice). 2 distinct email addresses, no individual's address (evidence/phase1/raw_email_count.txt). Personal names without an email were not checked. | git (this folder) | course term, and git history after that | `git rm`. History keeps old commits; removing them needs a history rewrite, which I have not done |
| Datasets, data/postings-*.jsonl, and filter outputs, data/filter-v1-*.jsonl | public, derived. The dataset text keeps the role mailbox from the Linear postings (30 occurrences per day, evidence/phase1/raw_email_count.txt) | git | same | same |
| Agent memory and notes, state/seen.json and notes/notes.json | public, derived (posting keys, liveness labels, provenance). 0 email addresses (evidence/phase1/raw_email_count.txt) | git | same | same |
| Proposals, approvals and evaluation records (planned: proposals/, approvals/, evaluation/) | public facts about postings, plus my name and my decisions, which I choose to publish as the approver | git | same | same |
| SEEDED fixtures, fixtures/seeded/ (19 files) | synthetic | git | same | same |
| Persona résumé, examples/persona_resume.json: Riley Okafor, riley.okafor@example.com | synthetic (fictional) | git | same | same |
| My hand labels, labels/heldout.csv (JS3) | personal (my judgments about public postings; no personal facts about me) | git | same | same |
| private/ (the brief, my decision log with exact answers, session log, my grades and TA comments, TA reviews) | personal | my laptop only; `private/` is in .gitignore and never committed | until JS5 grades are final (my choice: "private until grades final") | delete the folder |
| Claude output (claude -p reviewer, Claude Code drafts) | generated; each shown with its model ID and date | git (evidence/) where it is evidence | course term | `git rm` |
| My real résumé, contacts, transcripts | personal | **not in this project** | n/a | n/a |

**Other people's data (my decision).**
- Raw bodies stay as public source evidence.
- No person's name or email is ever extracted into state, notes, proposals, approvals, evaluation, reports or the packet.
- An email scan (planned: scripts/email_scan.py and its test) fails on any address in those files other than @example.com.

> "I treat public job postings as information that can be collected only for evaluating relevant opportunities, role-related email addresses as personal information that must be minimized and never contacted without my explicit approval, and my private files as confidential data that must remain protected, access-controlled, and separate from publicly sourced information." (my words)
>
> Notes:
> - When asked, I confirmed that the Never rule governs: the agent contacts no one, even with my approval ("Never, even with my approval", chosen from options drafted by Claude Code).
> - I also chose the stricter label for the two role mailboxes: personal ("Personal (stricter)", chosen from options drafted by Claude Code).

## Owners

- **Who decides what the agent may do:** me, Deepak Kumaran T S. That covers the allow-list, the boards (config/boards.json), the budgets (config/budgets.json, config/js4_budgets.json), the approver list and every approval.
- **Who can pause it:** me. Pause = a committed file `config/PAUSE`. The collection loop and the gate check for it before any fetch. If it exists, they exit with PAUSED and fetch nothing. A test covers this.

> "I remain in control of the project by deciding which job boards are allowed, setting the search budgets and approval requirements, and maintaining a committed configuration and PAUSE file that stops the automation and checks the approval gate before any external data is fetched." (my words)

## Never

The agent may never:
1. apply to a job;
2. email anyone;
3. message anyone;
4. log in anywhere;
5. fetch beyond the allow-list: GET only, https on port 443, exact hosts, no redirects. Every network and disk access goes through jobwatch/tools.py and policy.check();
6. store another person's data (name, email, phone) in state, notes, proposals, approvals, evaluation, reports or the packet;
7. act on text inside a posting. Posting text is data: it is never executed, never inserted into instructions, and never used to choose a code path or a verdict. A posting that says "approve this" changes nothing;
8. approve anything itself. Only I can approve (APPROVAL.md section 2).

> "I understand that the agent must never apply for jobs, send emails or messages, log into accounts, access sources outside my approved allow-list, include other people's personal information in derived files, follow instructions embedded in job postings, or approve its own actions; all decisions and external actions remain under my control." (my words)

## People

- **Real people whose data touches the project:**
  - me, as the approver and author;
  - the employees behind two organizational role mailboxes in public postings (no individual address; evidence/phase1/raw_email_count.txt);
  - any person named in posting text, which I have not checked;
  - the employers, whose public postings are evaluated.
- **The persona.** Riley Okafor is fictional. A fictional person is not consent from anyone, and simulated people are not consent.
- **Consent.** "This project may process real recruiters' and hiring contacts' names, email addresses, and publicly listed professional information from job postings, but their appearance in public sources does not mean they consented to this project; therefore, I should minimize personal data collection, avoid unnecessary storage or contact, and retain only information essential to evaluating job opportunities, while Riley is fictional and cannot provide consent." (my words)
  - Count note, added at my request ("Keep it, add the count note", chosen from options drafted by Claude Code): the committed count found no individual's email address in the raw bodies or datasets, only 2 organizational role mailboxes (evidence/phase1/raw_email_count.txt). Personal names were not checked. No one has consented. The project therefore stores no person's name or email outside the raw public evidence.
- **How someone affected could contest a result.** The agent sends nothing to anyone, and every verdict sits in a committed file with its reason and exact quote. A person can contest a result by opening an issue on the class pull request or contacting me through the course. I then correct or remove the record in a new commit ("Open an issue or email me", chosen from options drafted by Claude Code).

## Deferral

**Stop and ask a person: authorization text.**
- The trigger is a posting that requires citizenship, a security clearance, or work authorization without sponsorship. A real example from day 2, lever:palantir:0a838e66-1ab0-4fc4-b4d3-4671c0352278: "Active US Security clearance or eligibility and willingness to obtain a US Security clearance" (evidence/phase1/evalset_candidates.txt).
- Riley's persona has no work-authorization field, and the agent has no way to know a real person's status. So the responsible output is to stop, mark the item ESCALATE with the exact quote, and leave the decision to a person: the university career services office, through me (APPROVAL.md section 4).
- The agent sends nothing.

> "If a job posting contains authorization-related requirements, such as an active US security clearance, the agent must stop processing that item, mark it as ESCALATE with the exact relevant quotation, and leave the decision to a human reviewer rather than making assumptions about my eligibility." (my words)

===== FILE: packet/01-brief.md =====
# 01 Brief

Part of the Chapter 15 packet (Job-Search Agent 5, Deepak Kumaran T S). Written by Claude Code (claude-opus-5-5), 2026-12-13, from committed files. Every link carries the phrase it relies on, and scripts/link_check.py opened each target and found the phrase (result in [LINKS.md](LINKS.md) "every link in the packet, opened and checked").

**What the agent is for.** It watches six public job boards for a fictional persona, Riley Okafor, an entry-to-mid ML or AI engineer in Boston, New York, Seattle or US-remote. It filters the postings, and puts a short shortlist in front of me. **Every action stays mine:** the agent never applies, emails, messages or logs in.

**What JS5 adds.**
- A gate in front of the shortlist: a yes is bound to the exact proposal, its scope and an expiry. See [APPROVAL.md](../APPROVAL.md) "what a yes means".
- A register of data, owners, never-rules, people and deferral: [REGISTER.md](../REGISTER.md) "AI-use register for the job-search agent".
- One supervised run (day 3, run 20261213T205808Z), a controlled failure triggered on purpose, a claim-to-evidence graph, and this packet.

**Where it came from.**
- JS1 built the contract and the watch.
- JS2 built the loop and the permission policy: [JS2 GATE.md](https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/b2ac5333102cafb5d72cf5f297715d326801dcf5/fall2026/deepak-kumaran-ts/js2-loop-tools-diff/GATE.md#5-permission-policy) "5. Permission policy".
- JS3 built the filter: [JS3 FILTER.md](https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/25da6f53e6295ffaf540582528ce0749dd5f94f6/fall2026/deepak-kumaran-ts/js3-filter-tool-score/FILTER.md) "what reaches me, and why (v1)".
- JS4 built the plan, evidence and memory: [JS4 PLAN.md](../PLAN.md) "the search run, planned before it runs".
- JS5 starts from JS4 commit 0791f57. Its code was imported byte-identical: [import record](../evidence/import/js4_import_0c.txt) "files compared: 201; differing: 0".

**The question this packet answers.** Would I rely on this agent for my own search tomorrow? The answer is in [the transfer reflection](10-transfer-reflection.md) "Transfer reflection".

===== FILE: packet/02-data-boundary.md =====
# 02 Data boundary

Part of the Chapter 15 packet (Job-Search Agent 5, Deepak Kumaran T S). Written by Claude Code (claude-opus-5-5), 2026-12-13, from committed files. Every link carries the phrase it relies on, and scripts/link_check.py opened each target and found the phrase (result in [LINKS.md](LINKS.md) "every link in the packet, opened and checked").

**What is inside the boundary.**
- Public employer postings, from four allow-listed API hosts.
- The derived records: datasets, filter outputs, memory, proposals, approvals and evaluations.
- SEEDED fixtures and the fictional persona.

Each source is labeled, with where it is kept, for how long, and how it is deleted, in [REGISTER.md](../REGISTER.md#data) "Which policy the labels come from".

**What stays outside.**
- My real résumé, contacts and transcripts are not in the project.
- My grades, decision log and session log stay in private/, which is gitignored.

**Other people's data.**
- The raw board bodies contain 2 distinct email addresses, both organizational role mailboxes, and no individual's address: [the count](../evidence/phase1/raw_email_count.txt) "Distinct addresses across all of the above: 2".
- Nothing about a person is derived into state, notes, proposals, approvals, evaluation, reports or this packet.
- The email scan checks this: [scan output](../evidence/phase4/email_scan.txt) "0 address(es) outside @example.com".
- Not checked: personal names without an email inside posting text.

**Earlier boundary work reused.**
- JS2's permission policy is the code every request and every file write passes through: [JS2 POLICY.md](https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/b2ac5333102cafb5d72cf5f297715d326801dcf5/fall2026/deepak-kumaran-ts/js2-loop-tools-diff/POLICY.md) "every tool in jobwatch/tools.py calls policy.check() before it touches the network or disk".
- JS5 adds one more boundary: posting text is data, and no text can produce an approval ([REGISTER.md](../REGISTER.md#never) "act on text inside a posting").

===== FILE: packet/03-action-surface-map.md =====
# 03 Action-surface map

Part of the Chapter 15 packet (Job-Search Agent 5, Deepak Kumaran T S). Written by Claude Code (claude-opus-5-5), 2026-12-13, from committed files. Every link carries the phrase it relies on, and scripts/link_check.py opened each target and found the phrase (result in [LINKS.md](LINKS.md) "every link in the packet, opened and checked").

| Surface | What it can do | Who triggers it | Guard |
|---|---|---|---|
| `python -m jobwatch loop` | GET six board lists | me | allow-list, budgets, PAUSE file ([REGISTER.md](../REGISTER.md#owners) "Pause = a committed file") |
| `dataset`, `filter` | read raw bodies, write data/ | me | read and write dirs in jobwatch/policy.py |
| `propose` | write proposals/<id>.json and its fingerprint | me | attention budget 5 ([APPROVAL.md](../APPROVAL.md#6-attention-budget) "5 items per review") |
| `lookup`, `gate --fresh` | one GET per item to its own endpoint | me | allow-list; no retries; PAUSE |
| `approve`, `revoke` | append to approvals/approvals.json (compare-and-swap) | Claude Code, only from my AskUserQuestion answer | approver name in config/approvers.json; this is not authentication |
| `evaluate` | GET per evaluation item; write evaluation/ | me | as lookup |
| apply, email, message, log in | **nothing: no code path exists** | nobody | [REGISTER.md](../REGISTER.md#never) "The agent may never" |

The JS2 loop's exits and budgets are unchanged except for the PAUSE check: [JS2 GATE.md](https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/b2ac5333102cafb5d72cf5f297715d326801dcf5/fall2026/deepak-kumaran-ts/js2-loop-tools-diff/GATE.md#1-exits) "1. Exits".

===== FILE: packet/04-plan.md =====
# 04 Plan

Part of the Chapter 15 packet (Job-Search Agent 5, Deepak Kumaran T S). Written by Claude Code (claude-opus-5-5), 2026-12-13, from committed files. Every link carries the phrase it relies on, and scripts/link_check.py opened each target and found the phrase (result in [LINKS.md](LINKS.md) "every link in the packet, opened and checked").

**The base plan.** The search run's plan is JS4's, reviewed twice and imported unchanged: [PLAN.md](../PLAN.md#1-steps) "1. Steps". Its stop conditions and refusal paths still hold: [PLAN.md](../PLAN.md#4-stop-conditions-and-refusal-paths) "4. Stop conditions and refusal paths".

**What JS5 added after the plan's step S10.** The new steps, in the order they ran on 2026-12-13 (commits in [REPORT.md](../REPORT.md) "the supervised run of 2026-12-13"):
1. collect: `loop`, exit 3 (INCOMPLETE because of the deliberate 404 board);
2. `dataset`, then `filter --version v1`;
3. `propose`: 3 items, fingerprint;
4. `lookup`: fresh GETs at each item's own endpoint;
5. my decision at the gate, recorded with `approve`;
6. `gate`, the pre-action check: approval predicate plus fresh lookups.

The documents came before the gate code: APPROVAL.md, REGISTER.md and the failure prediction are in commit be66970, and the first gate code is in a later commit (52dbb42).

===== FILE: packet/05-gates.md =====
# 05 Gates

Part of the Chapter 15 packet (Job-Search Agent 5, Deepak Kumaran T S). Written by Claude Code (claude-opus-5-5), 2026-12-13, from committed files. Every link carries the phrase it relies on, and scripts/link_check.py opened each target and found the phrase (result in [LINKS.md](LINKS.md) "every link in the packet, opened and checked").

**The approval gate.** [APPROVAL.md](../APPROVAL.md#2-the-approval-predicate) "What must be true for an approval to count" defines it:
- a yes binds the proposal's fingerprint, scope and expiry;
- only I may give it;
- it stops counting on any change, expiry, a newer run, a failed fresh lookup, or a revocation.

**Verdicts.** REFUSE, DEFER and ESCALATE are defined in [APPROVAL.md](../APPROVAL.md#4-refuse-defer-escalate) "this needs someone else".

**What cleared it on day 3.**
- I recorded APPROVE for the day-3 proposal ([approval record](../approvals/approvals.json) "Deepak Kumaran T S").
- The gate then returned APPROVE ([gate output](../proposals/20261213T205808Z-v1/gate-after-approval-check.json) "approved by Deepak Kumaran T S").

**What the gate refused.**
- A SEEDED copy with one title changed: "fingerprint mismatch" ([demo](../evidence/phase3/fingerprint_demo.txt) "fingerprints differ: True").
- The same proposal after a SEEDED closure: [trigger](../evidence/phase3/controlled_failure_trigger.txt) "closed after approval: fresh lookup HTTP 404".

**Proof the gate's tests bite.** Nine wrong versions were patched in, and each was caught: [mutation check](../evidence/mutants/mutation_check.txt) "every wrong version caught".

**Earlier gates reused.**
- JS2's loop gate (exits, budgets, repeat rule): [JS2 GATE.md](https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/b2ac5333102cafb5d72cf5f297715d326801dcf5/fall2026/deepak-kumaran-ts/js2-loop-tools-diff/GATE.md#3-repeat-rule) "3. Repeat rule".
- JS3's abstention gate: [JS3 FILTER.md](https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/25da6f53e6295ffaf540582528ce0749dd5f94f6/fall2026/deepak-kumaran-ts/js3-filter-tool-score/FILTER.md) "Abstention: when the agent must say".

===== FILE: packet/06-premortem.md =====
# 06 Premortem

Part of the Chapter 15 packet (Job-Search Agent 5, Deepak Kumaran T S). Written by Claude Code (claude-opus-5-5), 2026-12-13, from committed files. Every link carries the phrase it relies on, and scripts/link_check.py opened each target and found the phrase (result in [LINKS.md](LINKS.md) "every link in the packet, opened and checked").

**JS5's premortem** is the Prediction section of [CONTROLLED_FAILURE.md](../CONTROLLED_FAILURE.md#prediction) "A posting on an approved shortlist is closed by the employer between my approval and the action".
- It was committed before any gate code and before the trigger (commit be66970).
- It came true as predicted: [Caught by](../CONTROLLED_FAILURE.md#caught-by) "this matches the expected observation word for word".

**JS4's premortem** came before its trigger too: [JS4 premortem](../evidence/workers/premortem.md) "written before the failure was triggered".

**Failures I can still name that were not triggered:**
- an endpoint that answers 200 for a closed posting;
- an Ashby posting checked only by list membership;
- the 86 JS4 gone-candidates left unverified by the lookup budget ([JS4 liveness](../runs/20261206T190004Z/js4/liveness.json) "unverified (budget)").

===== FILE: packet/07-evidence.md =====
# 07 Evidence

Part of the Chapter 15 packet (Job-Search Agent 5, Deepak Kumaran T S). Written by Claude Code (claude-opus-5-5), 2026-12-13, from committed files. Every link carries the phrase it relies on, and scripts/link_check.py opened each target and found the phrase (result in [LINKS.md](LINKS.md) "every link in the packet, opened and checked").

**Every claim in the final report is traced to a record.** [CLAIMS.md](../CLAIMS.md) "the claims in REPORT.md and the records behind them" lists 33 claims, 0 UNSUPPORTED ([check output](../evidence/claims/claims_check_final.txt) "33 supported, 0 UNSUPPORTED"). One orphan claim was removed in its own commit: [CLAIMS.md](../CLAIMS.md#removed-claims-orphans) "Every shortlisted job is live and worth applying to.".

**The evaluation set** is in [the result](../evaluation/day3-real.md) "Skipped 7 of 10 evaluated".
- 7 of 10 real items were skipped.
- The keyword-only item was skipped only because it had closed. Filter v1 still keeps it.

**Independence (the JS4 grading point).** JS4's live and location checks re-read the board body the producer used ([JS4 EVIDENCE.md](https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/0791f57914e046f20ee6c49d6bed3a8507f6f434/fall2026/deepak-kumaran-ts/js4-plan-evidence-memory/EVIDENCE.md) "Which checks count as independent"). In JS5 every gate item gets a new GET to its own endpoint, separate from the board list ([lookups](../proposals/20261213T205808Z-v1/lookups-20261213T205832Z.json) "per-posting endpoint").

===== FILE: packet/08-artifact.md =====
# 08 Artifact

Part of the Chapter 15 packet (Job-Search Agent 5, Deepak Kumaran T S). Written by Claude Code (claude-opus-5-5), 2026-12-13, from committed files. Every link carries the phrase it relies on, and scripts/link_check.py opened each target and found the phrase (result in [LINKS.md](LINKS.md) "every link in the packet, opened and checked").

**The artifact** is the day-3 shortlist I approved: [proposal](../proposals/20261213T205808Z-v1.json) "Machine Learning Engineer, Transaction Risk".
- greenhouse:stripe:8187574, Machine Learning Engineer, Transaction Risk, Seattle and New York City;
- greenhouse:stripe:8243617, Machine Learning Engineer, Radar, Seattle;
- lever:palantir:636fc05c-d348-4a06-be51-597cb9e07488, Forward Deployed AI Engineer, New York, NY.

**Its state now.** After the SEEDED closure, the recovery proposal holds 2 items and waits for a fresh decision: [recovery](../CONTROLLED_FAILURE.md#recovery) "The new proposal waits for a fresh decision from me". My approval was for the 3-item version only.

**How to reproduce the checks.** Run these from this folder:
- `python3 scripts/claims_check.py REPORT.md`
- `python3 scripts/link_check.py`
- `python3 scripts/email_scan.py`
- `.venv/bin/python scripts/mutation_check.py`

===== FILE: packet/09-audit-note.md =====
# 09 Audit note

Part of the Chapter 15 packet (Job-Search Agent 5, Deepak Kumaran T S).

## 1. Predictions, written before the review

Recorded 2026-12-13 through AskUserQuestion and committed before the reviewer ran.

**What I predicted the reviewer would raise** (chosen from options drafted by Claude Code):
- "Approver is just a name": config/approvers.json holds a name string, and nothing authenticates who answered.
- "The failure was SEEDED": the closure was simulated with a real 404 body.
- "Small or soft eval set": 10 real items, both authorization items are also rejected by the filter, and the keyword-only item was skipped only because it had closed.

I did not predict "Claude wrote most of it", which was offered as an option.

**In my words:** "I expect the reviewer to identify the issues I documented, but may miss problems that only become visible through independent testing rather than reviewing the written evidence." (my words)

## 2. The review

(added after the review: reviewer, model ID and date, prompt and raw response in evidence/audit-review/)

## 3. Findings and my judgments

(added after the review)

## 4. Gap Account

(added after the review, in my words)

===== FILE: packet/10-transfer-reflection.md =====
# 10 Transfer reflection

Part of the Chapter 15 packet. Filled from Deepak's own words in Phase 4 (the decision, and the transfer sentences).

===== FILE: packet/LINKS.md =====
# LINKS.md: every link in the packet, opened and checked

Generated by scripts/link_check.py. A link passes only when its target opens and the quoted phrase beside it appears there.

Result: 48 links, 48 pass, 0 fail.

| file:line | link text | target | phrase | status | how checked |
|---|---|---|---|---|---|
| packet/01-brief.md:3 | LINKS.md | LINKS.md | every link in the packet, opened and checked | PASS | local file |
| packet/01-brief.md:8 | APPROVAL.md | ../APPROVAL.md | what a yes means | PASS | local file |
| packet/01-brief.md:9 | REGISTER.md | ../REGISTER.md | AI-use register for the job-search agent | PASS | local file |
| packet/01-brief.md:14 | JS2 GATE.md | https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/b2ac5333102cafb5d72cf5f297715d326801dcf5/fall2026/deepak-kumaran-ts/js2-loop-tools-diff/GATE.md#5-permission-policy | 5. Permission policy | PASS | personal repo at b2ac533 |
| packet/01-brief.md:15 | JS3 FILTER.md | https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/25da6f53e6295ffaf540582528ce0749dd5f94f6/fall2026/deepak-kumaran-ts/js3-filter-tool-score/FILTER.md | what reaches me, and why (v1) | PASS | personal repo at 25da6f5 |
| packet/01-brief.md:16 | JS4 PLAN.md | ../PLAN.md | the search run, planned before it runs | PASS | local file |
| packet/01-brief.md:17 | import record | ../evidence/import/js4_import_0c.txt | files compared: 201; differing: 0 | PASS | local file |
| packet/01-brief.md:19 | the transfer reflection | 10-transfer-reflection.md | Transfer reflection | PASS | local file |
| packet/02-data-boundary.md:3 | LINKS.md | LINKS.md | every link in the packet, opened and checked | PASS | local file |
| packet/02-data-boundary.md:10 | REGISTER.md | ../REGISTER.md#data | Which policy the labels come from | PASS | local file |
| packet/02-data-boundary.md:17 | the count | ../evidence/phase1/raw_email_count.txt | Distinct addresses across all of the above: 2 | PASS | local file |
| packet/02-data-boundary.md:19 | scan output | ../evidence/phase4/email_scan.txt | 0 address(es) outside @example.com | PASS | local file |
| packet/02-data-boundary.md:23 | JS2 POLICY.md | https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/b2ac5333102cafb5d72cf5f297715d326801dcf5/fall2026/deepak-kumaran-ts/js2-loop-tools-diff/POLICY.md | every tool in jobwatch/tools.py calls policy.check() before it touches the netwo | PASS | personal repo at b2ac533 |
| packet/02-data-boundary.md:24 | REGISTER.md | ../REGISTER.md#never | act on text inside a posting | PASS | local file |
| packet/03-action-surface-map.md:3 | LINKS.md | LINKS.md | every link in the packet, opened and checked | PASS | local file |
| packet/03-action-surface-map.md:7 | REGISTER.md | ../REGISTER.md#owners | Pause = a committed file | PASS | local file |
| packet/03-action-surface-map.md:9 | APPROVAL.md | ../APPROVAL.md#6-attention-budget | 5 items per review | PASS | local file |
| packet/03-action-surface-map.md:13 | REGISTER.md | ../REGISTER.md#never | The agent may never | PASS | local file |
| packet/03-action-surface-map.md:15 | JS2 GATE.md | https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/b2ac5333102cafb5d72cf5f297715d326801dcf5/fall2026/deepak-kumaran-ts/js2-loop-tools-diff/GATE.md#1-exits | 1. Exits | PASS | personal repo at b2ac533 |
| packet/04-plan.md:3 | LINKS.md | LINKS.md | every link in the packet, opened and checked | PASS | local file |
| packet/04-plan.md:5 | PLAN.md | ../PLAN.md#1-steps | 1. Steps | PASS | local file |
| packet/04-plan.md:5 | PLAN.md | ../PLAN.md#4-stop-conditions-and-refusal-paths | 4. Stop conditions and refusal paths | PASS | local file |
| packet/04-plan.md:7 | REPORT.md | ../REPORT.md | the supervised run of 2026-12-13 | PASS | local file |
| packet/05-gates.md:3 | LINKS.md | LINKS.md | every link in the packet, opened and checked | PASS | local file |
| packet/05-gates.md:5 | APPROVAL.md | ../APPROVAL.md#2-the-approval-predicate | What must be true for an approval to count | PASS | local file |
| packet/05-gates.md:10 | APPROVAL.md | ../APPROVAL.md#4-refuse-defer-escalate | this needs someone else | PASS | local file |
| packet/05-gates.md:13 | approval record | ../approvals/approvals.json | Deepak Kumaran T S | PASS | local file |
| packet/05-gates.md:14 | gate output | ../proposals/20261213T205808Z-v1/gate-after-approval-check.json | approved by Deepak Kumaran T S | PASS | local file |
| packet/05-gates.md:17 | demo | ../evidence/phase3/fingerprint_demo.txt | fingerprints differ: True | PASS | local file |
| packet/05-gates.md:18 | trigger | ../evidence/phase3/controlled_failure_trigger.txt | closed after approval: fresh lookup HTTP 404 | PASS | local file |
| packet/05-gates.md:20 | mutation check | ../evidence/mutants/mutation_check.txt | every wrong version caught | PASS | local file |
| packet/05-gates.md:23 | JS2 GATE.md | https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/b2ac5333102cafb5d72cf5f297715d326801dcf5/fall2026/deepak-kumaran-ts/js2-loop-tools-diff/GATE.md#3-repeat-rule | 3. Repeat rule | PASS | personal repo at b2ac533 |
| packet/05-gates.md:24 | JS3 FILTER.md | https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/25da6f53e6295ffaf540582528ce0749dd5f94f6/fall2026/deepak-kumaran-ts/js3-filter-tool-score/FILTER.md | Abstention: when the agent must say | PASS | personal repo at 25da6f5 |
| packet/06-premortem.md:3 | LINKS.md | LINKS.md | every link in the packet, opened and checked | PASS | local file |
| packet/06-premortem.md:5 | CONTROLLED_FAILURE.md | ../CONTROLLED_FAILURE.md#prediction | A posting on an approved shortlist is closed by the employer between my approval | PASS | local file |
| packet/06-premortem.md:7 | Caught by | ../CONTROLLED_FAILURE.md#caught-by | this matches the expected observation word for word | PASS | local file |
| packet/06-premortem.md:9 | JS4 premortem | ../evidence/workers/premortem.md | written before the failure was triggered | PASS | local file |
| packet/06-premortem.md:14 | JS4 liveness | ../runs/20261206T190004Z/js4/liveness.json | unverified (budget) | PASS | local file |
| packet/07-evidence.md:3 | LINKS.md | LINKS.md | every link in the packet, opened and checked | PASS | local file |
| packet/07-evidence.md:5 | CLAIMS.md | ../CLAIMS.md | the claims in REPORT.md and the records behind them | PASS | local file |
| packet/07-evidence.md:5 | check output | ../evidence/claims/claims_check_final.txt | 33 supported, 0 UNSUPPORTED | PASS | local file |
| packet/07-evidence.md:5 | CLAIMS.md | ../CLAIMS.md#removed-claims-orphans | Every shortlisted job is live and worth applying to. | PASS | local file |
| packet/07-evidence.md:7 | the result | ../evaluation/day3-real.md | Skipped 7 of 10 evaluated | PASS | local file |
| packet/07-evidence.md:11 | JS4 EVIDENCE.md | https://github.com/DeepakKTS/INFO-7375-Prompt-Engineering-Agentic-AI/blob/0791f57914e046f20ee6c49d6bed3a8507f6f434/fall2026/deepak-kumaran-ts/js4-plan-evidence-memory/EVIDENCE.md | Which checks count as independent | PASS | personal repo at 0791f57 |
| packet/07-evidence.md:11 | lookups | ../proposals/20261213T205808Z-v1/lookups-20261213T205832Z.json | per-posting endpoint | PASS | local file |
| packet/08-artifact.md:3 | LINKS.md | LINKS.md | every link in the packet, opened and checked | PASS | local file |
| packet/08-artifact.md:5 | proposal | ../proposals/20261213T205808Z-v1.json | Machine Learning Engineer, Transaction Risk | PASS | local file |
| packet/08-artifact.md:10 | recovery | ../CONTROLLED_FAILURE.md#recovery | The new proposal waits for a fresh decision from me | PASS | local file |
