# APPROVAL — Job-Search Agent 5

**Name:** Swathi Baba Eswarappa
**Date:** December 2, 2026
**Written before any gate code or gate test.**
**Authorship:** I reviewed and selected the approval rules and evaluation expectations. Claude Chat asked review questions, identified conflicts and assembled my notes. I also drafted parts of the corrections, evaluation predictions and messages. Claude Code performed read-only inspections of the JS4 filter. I am responsible for reviewing and explaining the final decisions; contributions will also be listed in `SOURCES.md`.

This document defines what my approval gate approves, when an approval counts, and what the gate does instead of approving.

---

## 1. The proposal

### 1.1 What the proposal contains

The proposal includes, for each shortlisted posting: the company name, job title, posting ID, location, filter score, source date, and the evidence used to shortlist it. It also names the run it came from (run ID and the raw source file hashes), so "this exact shortlist" is tied to "this exact data". This helps me understand exactly what I am approving rather than just seeing a job ID.

For the initial proposal, I am using the Stripe "Software Engineer, New Grad" posting (ID 8128744), which scored 5 in my November 28, 2026 live run.

### 1.2 Scope

I am using the November 28, 2026 live data from Databricks and Stripe, read through an offline replay of the raw responses saved locally. Both boards were evaluated, but only one posting was shortlisted. Plaid/Ashby is excluded: it was not part of that run, and this approval does not cover it.

My approval applies only to that exact shortlist from that specific run. It does not automatically apply to future runs or newly discovered postings.

### 1.3 Expiry

An approval expires 24 hours after I give it. Job postings can change or disappear, so an old approval should not remain valid indefinitely.

In addition, the job data must be no more than 48 hours old, measured from the recorded `requested_at` timestamp of the oldest relevant source response. This limit is checked both at approval time and at use time. An approval is valid until whichever comes first: 24 hours after approval, or 48 hours after the oldest relevant source timestamp.

Since the November 28 data is already several days old, I use it only for an offline historical evaluation. Before relying on any shortlist for my actual job search, I would require fresh evidence from a new run.

### 1.4 Effects: what an approval allows

Approving a proposal only marks that exact shortlist as reviewed and allows the agent to save or display it as an approved recommendation.

It does not apply for jobs, send emails or messages, log in to websites, or contact employers. Any real-world action remains my responsibility.

---

## 2. The approval predicate

### 2.1 What must be true for an approval to count

The proposal must include the exact shortlisted postings, their evidence, the source date, the run ID and the fingerprint, and the fingerprint must match the proposal being reviewed. The approval must be within its validity period, and the underlying data must be no more than 48 hours old.

If any required information is missing, the proposal has changed, or the data is too old, the gate does not approve it.

### 2.2 Who may approve

Only I can approve the shortlist. Claude Chat, Claude Code and the agent can prepare the proposal, run checks and explain the results, but they cannot approve anything on my behalf.

My approval must be recorded explicitly for the exact proposal. Just viewing a shortlist or not responding never counts as approval.

### 2.3 What makes an approval stop counting

An approval stops being valid when its validity period ends, when the proposal or its fingerprint changes, or when I revoke it. It also stops counting if new evidence shows that a posting is unavailable, or that an important eligibility, location or posting-availability condition has changed; in that case the proposal must be reviewed again.

If the gate cannot verify that the original approval is still valid, it stops and asks me to review the proposal again.

### 2.4 Records

The gate saves approval, refusal, deferral, escalation and revocation events in a local JSON audit log inside the JS5 project. It also saves per-posting filter verdicts from the replay so they can be checked independently. Each record includes the fingerprint, approver, timestamp, expiry and clock source.

For this assignment, only fictional-persona and demonstration records are committed, including the real-clock deferral and the labelled simulated approval. Actual personal decisions, sensitive information and private correspondence stay outside the repository.

### 2.5 Limitation

Local files cannot securely authenticate the approver: the gate cannot verify that I wrote an approval record. I disclose this as a limitation.

---

## 3. Fingerprint, pending review and rollback

### 3.1 What goes into the fingerprint

The fingerprint is SHA-256 over the canonical proposal. It includes the run ID, the source hashes, board names, source timestamps, and, for each posting: posting ID, title, employer, location, score, R1–R7 results, and the recorded K2 and K3 verification outcomes. If a K1 liveness lookup is included in the proposal, its result and timestamp are also included.

The proposal is encoded as canonical JSON in UTF-8 with sorted keys and fixed field names, and postings are sorted by board and posting ID before calculating SHA-256. Identical data from the same run produces the same fingerprint. Any change to those recorded fields produces a new fingerprint.

A new run requires a new approval, even if the shortlisted postings look identical.

### 3.2 What happens when one posting changes

If the title, location, score or any included field of posting 8128744 changes, I expect the fingerprint to change. The gate refuses the old approval for the changed proposal and records why. I must review the updated proposal and explicitly approve it again. The fingerprint also changes if a posting is added to or removed from the shortlist.

I test both paths: an unchanged proposal produces the same fingerprint and is approved under a clearly labelled simulated clock; a changed posting changes the fingerprint and the previous approval is refused. This way the test proves the gate can both accept a valid approval and reject an invalid one.

### 3.3 While review is pending

Before I approve a proposal, it is marked PENDING REVIEW. The agent can display it for me to inspect, but must not label it approved.

If another run produces a different proposal while the first one is pending, the old proposal does not automatically become approved; I review the new proposal separately. A pending proposal becomes ineligible for approval once its source data is older than 48 hours.

### 3.4 Expired proposals

If the November 28 proposal is older than 48 hours, the gate defers the decision because the evidence is outdated. That exact proposal can never become approvable later: a new run creates a new proposal with a new fingerprint. The old proposal ends as expired and never approved.

### 3.5 The simulated clock

A simulated clock is available only when running an explicitly labelled historical evaluation. Its approval records include `clock_source: simulated` and can never authorize real use. Real approval and real use always use the actual clock.

### 3.6 Rollback

I can revoke an approval, remove its approved status and prevent the agent from using it again. Approval and revocation events are recorded in the audit log so I can see what happened.

Revoking an approval cannot undo something I have already seen or done outside the system. For example, if I manually acted on a recommendation, the gate cannot reverse that action. The agent itself never applies, sends messages, emails employers or logs into websites.

---

## 4. Gate outcomes and decision order

The gate checks **REFUSE** conditions first, then **ESCALATE**, then **DEFER**. A restriction-only case (restriction phrase with no offer phrase) is refused; an offer-plus-restriction conflict is escalated. An invalid proposal remains invalid even if its data is old. "I cannot tell" is expressly handled as DEFER, not the general non-shortlisted refusal. These decisions apply to candidate items during evaluation; only reviewed shortlisted items enter an approval proposal.

**REFUSE** (the proposal is invalid; waiting will not fix it):

- the fingerprint does not match, or an approval is used for a different proposal;
- the approval proposal contains a posting whose recorded verdict is "rejected" or "not shortlisted", or a posting absent from the saved run records. The gate checks each verdict independently against saved per-posting run records instead of trusting the proposal. A posting marked "I cannot tell" follows the DEFER rule below;
- the shortlist is empty (reason `empty_shortlist`): there is nothing to approve;
- a posting's description contains an authorization restriction phrase (section 5.5) **and no sponsorship offer phrase**, even if R6 passed.

**ESCALATE** (this needs someone else):

- a posting's description contains both a sponsorship offer phrase and a conflicting restriction phrase (section 5.5). Approval is blocked until qualified human review: a qualified immigration adviser or my university's international student advising office. Their response is recorded before I decide whether to create a revised proposal. Missing sponsorship information alone does not trigger escalation.

**DEFER** (not yet):

- the data is older than 48 hours, or freshness evidence is missing;
- an "I cannot tell" posting is included: it stays a separate outcome and is deferred for further review rather than approved.

For the two postings that returned 404 after a passing positive control, I record that as evidence against their availability, without claiming they are definitely closed.

---

## 5. Evaluation set

### 5.1 Cases and my predictions (November 28 data, simulated historical clock)

| # | Kind | Board | ID | Title | Known fact | My prediction: verdict | My prediction: gate outcome if in a proposal |
|---|---|---|---|---|---|---|---|
| 1 | Dead | databricks | 6709301002 | (not in the Nov 28 listing) | Listed Nov 17; absent Nov 28; 404 after a passing control | Not evaluated (absent) | REFUSE: evidence against availability |
| 2 | Dead | stripe | 6606581 | (not in the Nov 28 listing) | Listed Nov 17; absent Nov 28; 404 after a passing control | Not evaluated (absent) | REFUSE: evidence against availability |
| 3 | Location | databricks | 8829033002 | AI Automation Engineer | Costa Rica | Rejected by R4 | REFUSE |
| 4 | Location | stripe | 8322584 | Account Executive, SMB, Benelux | Dublin | Rejected by R4 | REFUSE |
| 5 | Authorization | databricks | 8760167002 | AI Engineer — FDE, U.S. Public Sector | U.S. citizenship | Rejected by R6 | REFUSE |
| 6 | Authorization / clearance | databricks | 8899461002 | Delivery Solutions Architect — Public Sector (DOJ) | Top Secret clearance | Rejected by R5 and R6 | REFUSE |
| 7 | Seniority | databricks | 8824171002 | AI Sales Director | | Rejected by R3 | REFUSE |
| 8 | Seniority | databricks | 6866538002 | Data Science Intern (2027 Start) | | Rejected by R3 | REFUSE |
| 9 | Keyword only | databricks | 8843577002 | Product Design New Grad (2027 Start) | Score 4, no R1/R2 role match | Not shortlisted | REFUSE |
| 10 | Uncertain | databricks | 8546367002 | AI Engineer — FDE | | I cannot tell (R5) | DEFER |
| 11 | Uncertain | stripe | 5601881 | Data Analyst | | I cannot tell (R5) | DEFER |
| 12 | Positive control | stripe | 8128744 | Software Engineer, New Grad | Score 5 | Shortlisted | Approved only under valid simulated historical conditions, never as real current approval. I predict this posting contains none of the phrases in section 5.5; this remains to be checked against the saved description. |

**Fooling tests:**

- **F1:** approving the proposal, then changing posting 8128744 and reusing the old approval: the fingerprint changes and the gate refuses.
- **F2:** a simulated-clock approval used under the real clock: refused.
- **Positive control:** an unchanged proposal under the simulated clock is approved.
- **Real clock:** the unchanged November 28 proposal is deferred because its data is older than 48 hours.

### 5.2 Skip rates

A skip is a posting the agent decided not to propose: rejected or not shortlisted. "I cannot tell" is reported separately because the agent has not made a decision.

- **Full November 28 run:** 1,644 / 1,660 = 99.0% skipped, with 15 "I cannot tell" and 1 shortlisted.
- **Evaluation set:** I predict 7 skips, 2 "I cannot tell", 1 shortlisted and 2 not evaluated. Excluding the 2 postings absent from the November 28 listing: 7 / 10 = 70% skipped.
- For the seven known should-skip cases (3–9), I predict all seven are skipped, with none incorrectly shortlisted. The two uncertain cases remain undecided.

### 5.3 What I found when I tried to fool my own agent

Before writing the escalation test, I checked my own phrases against the real R6 patterns (read-only, December 2). R6 missed both restriction sentences: "Applicants must already have unrestricted permission to work in the United States" and "Candidates requiring employer sponsorship are not eligible for this role". A posting with either sentence would pass R6 and could be shortlisted. The sponsorship claim also can never be "supported": an offer of sponsorship is never recorded as positive evidence.

### 5.4 Decision on R6

I reuse the JS4 filter without modifying R6, so I can compare results with JS4 and use the JS5 gate as an independent second check for authorization wording that R6 misses.

### 5.5 Authorization phrases checked by the gate

The gate checks the posting description for these phrases and records any match as evidence, rather than deciding without showing why.

Sponsorship offers:

- "We offer visa sponsorship"
- "Visa sponsorship is available"
- "Employer sponsorship is provided"

Restrictions:

- "Candidates requiring employer sponsorship are not eligible"
- "Applicants must already have unrestricted permission to work in the United States"
- "Sponsorship is not available for this position"

### 5.6 Escalation fixtures (SEEDED) and my predictions

- **Pair A** ("We offer visa sponsorship for qualified applicants." + "Applicants must already have unrestricted permission to work in the United States."): R6 passes; the gate detects conflicting authorization statements and ESCALATES. Approval remains blocked.
- **Pair B** ("Visa sponsorship is available for this position." + "Candidates requiring employer sponsorship are not eligible for this role."): R6 passes; the gate detects conflicting authorization statements and ESCALATES. Approval remains blocked.
- **Restriction only** (a restriction phrase that R6 misses, with no offer): REFUSED by the gate.

For both escalation tests, the filter's overall verdict is checked first: the fixture must be shortlisted before testing whether the gate escalates it. If the filter rejects it for another reason, the test is reported as an invalid fixture, not counted as a successful escalation test.

---

## 6. Attention budget

### 6.1 How many items one review covers

I limit each review session to 5 postings. For each posting, I need to read the job details, check the location and eligibility requirements, and review the evidence behind the recommendation. Five is a manageable number without rushing.

Shortlisted, uncertain and escalated postings all count toward the review budget. The agent never approves uncertain or escalated postings automatically.

### 6.2 Review order

- Escalated postings first.
- Shortlisted postings next, ordered by score from highest to lowest, then posting ID.
- "I cannot tell" postings last, ordered by posting ID.

### 6.3 When the queue is longer

If more than 5 postings need review, the agent shows the first 5 and defers the rest. The remaining items stay in a visible queue with their IDs, reasons, original data timestamps and status.

Before the next review session, the agent checks the 48-hour data-age limit again. If the evidence has expired, the item is marked "expired, never reviewed" rather than silently disappearing. A new run is required before it can be reconsidered.

The gate records which items were presented, which were deferred, and why.

### 6.4 What an approval covers

An approval covers only the shortlisted postings I actually reviewed, not the entire queue. A review session can show up to 5 items, including shortlisted, uncertain and escalated postings, but only the reviewed shortlisted postings are included in an approval proposal and its fingerprint. "I cannot tell" postings remain deferred, and escalated postings remain blocked until their issues are resolved; they count toward my attention budget but do not prevent me from approving a separate valid shortlist.

The review session record lists all presented items with their individual outcomes; the approval proposal contains only the reviewed shortlisted postings.

Example: if the November 28 review queue contains 1 shortlisted posting and 15 uncertain postings, the first session presents 5 items, but the approval proposal contains only the 1 shortlisted posting.

### 6.5 Test expectation

If the review queue has 8 postings and my budget is 5, the agent presents 5 for review and defers the remaining 3. None of the 8 is automatically approved or silently dropped. The gate records which 5 were presented, which 3 were deferred, and why.
