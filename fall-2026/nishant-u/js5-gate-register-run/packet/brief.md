# brief — Job-Search Agent 5 (nishant-u)

Part of the ten-document packet (Chapter 15). Drafted by Claude on 2026-12-12 from earlier JS1–JS5 work, for
Nishant U to review. The packet links to the earlier documents instead of copying them, and every link
was opened by `python -m agent5.linkcheck` ([LINK-CHECK.md](LINK-CHECK.md)).

## Need
One job seeker needs a short, reviewable list of public job postings that fit a data/ML profile, with
each claim about a posting (new, location, remote, sponsorship, pay) traced to the posting's own text.
The job seeker is fictional: Priya Nair, from a synthetic résumé
([REGISTER: "Priya Nair's résumé (data/resume.example.json and its copies)"](../REGISTER.md#data)).

## Owner and the people affected
- **Owner and only approver:** Nishant U
  ([REGISTER: "Nishant U only (APPROVAL.md). Claude, Claude Code and automation never approve."](../REGISTER.md#owner-and-purpose)).
- **Affected:** the three employers whose public board APIs are read, and one Faire employee named in
  posting text. None of them consented ([REGISTER](../REGISTER.md#people)). The fictional job seeker
  cannot consent, and nothing here rests on her agreement.
- **Who decides a work-authorization question:** a school international-student adviser (DSO), never
  the agent ([REGISTER: "Deferral case: stop and ask a person"](../REGISTER.md#deferral-case-stop-and-ask-a-person)).

## Success, as an observable state
Success is a state that can be inspected:
1. `approved/<id>.md` is written only when a decision recorded under the name "Nishant U", with the
   first 12 characters of the batch fingerprint typed, still matches a batch rebuilt from current memory
   at the moment of `apply` ([gates.md](gates.md)). The file is then kept as a record. It is not updated
   or withdrawn when memory changes later, so it describes the batch at apply time only.
2. Every claim in the final report has a record ([CLAIMS.md](../CLAIMS.md#the-graph)).
3. Nothing was sent, submitted or posted anywhere by the agent ([action-surface-map.md](action-surface-map.md)).

Observed so far: `approved/d-2026-12-12-02.md`, 8 postings ([artifact.md](artifact.md)). Evidence is in
[evidence.md](evidence.md).

**Unacceptable results:** an approved file written without Nishant U's matching decision; any claim on the
shortlist without evidence; any request outside the allow-list; any real personal data in the folder.

## Non-purpose
The agent does not apply, email, message or log in, and does not use a real résumé
([REGISTER: "The agent never: applies, emails, messages or logs in anywhere"](../REGISTER.md#never)). It
does not judge whether a person may work under a visa restriction. It does not rank people, and it does
not decide for anyone which jobs to apply to. The shortlist is a proposal that Nishant U acts on, or not.

## Decision scope
The agent may read three public boards, keep a versioned memory, and propose. Approving, refusing,
deferring, escalating and revoking are Nishant U's. The gate enforces the name "Nishant U", which is typed,
not authenticated
([APPROVAL: "Claude, Claude Code and automation may never approve"](../APPROVAL.md#the-approval-predicate)).
Earlier scopes: JS1's contract ([CONTRACT](../CONTRACT.md#in)), JS4's goal ([PLAN](../PLAN.md#goal)).

## When this workflow would be inappropriate
- For a real job seeker without that person's consent and their own review of every claim.
- For any decision about work authorization (a DSO's question, above).
- When a board's terms change to forbid automated reads, or the endpoints need a login.
- As evidence that a job is open today. "Live" means "on the list at the last run"
  ([CLAIMS, the orphan claim](../CLAIMS.md#the-orphan-claim-removed-by-narrowing)).

## Revisions after the audit (2026-12-12)
Made on Nishant U's verdicts in [audit-note.md](audit-note.md#findings-and-my-judgments). Text as first committed is in commit 91368ec9.
- **A11, Success 1.** Before: "`approved/<id>.md` exists only for a batch whose fingerprint Nishant U typed, and only while a batch rebuilt from current memory still has that fingerprint." The file is not withdrawn when memory changes, and a 12-character prefix is typed, not the fingerprint.
- **A10, Decision scope.** Before: "Only Nishant U approves, refuses, defers, escalates or revokes, and the gate enforces it." The gate checks a typed name.
