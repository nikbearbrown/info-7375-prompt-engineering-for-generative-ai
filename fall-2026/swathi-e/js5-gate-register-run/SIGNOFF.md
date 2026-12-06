# JS5 — Sign-off

**Project:** Job-Search Agent 5 — The Gate, the Register, and the Supervised Run  
**Prepared:** December 6, 2026  
**Status:** OWNER SIGNATURE DECISION REQUIRED — this draft does not itself represent my signature.

## Checked — which properties and which tests

| Property checked | Evidence and named tests | How |
|---|---|---|
| Gate decision precedence and expected refusal/escalation/deferral/approval results for tested inputs | `tests/test_decision_order.py`, `tests/test_decisions.py`, `tests/test_decision11.py`, `tests/test_evaluation_set.py` | Automated tests written by Claude Code from my rules and expected values, run and reported in the test evidence |
| Proposal fingerprint, expiry, and approval lifecycle in tested cases | `tests/test_fingerprint.py`, `tests/test_approval_lifecycle.py` | Automated regression tests and saved test reports |
| Stale-data bypass correction against the saved run record | `tests/test_run_record_binding.py`; C9 RED `4269d560` → GREEN `9886fccb`; C9b RED `173c22f0` → GREEN `dc30f6a6` | Test-first regression sequence; four new C9b tests failed before the fix; 144/144 tests passed after it |
| Review attention limit and the pause-check function in tested cases | `tests/test_attention_budget.py`, `tests/test_pause.py` | Automated tests of those specific functions, **not** proof that pause is called by a run script |
| Controlled refusal of a sponsorship-restricted SEEDED posting | `PREMORTEM.md` and C5 controlled-failure report and audit line; commit `044593d8` | I reviewed the predicted versus observed result by hand before my owner review; Claude Code ran the demonstration |
| C7b simulated approval, changed-proposal refusal, real-clock stale-data deferral and clock-mismatch refusal | `evidence/runs/c7-gate-demonstration/`; commit `72f6000a` | Claude Code executed the demonstration; I reviewed its reported outcomes; this was not a real approval |
| Independent review findings and correction decisions | `evidence/review/REVIEW-2026-12-04.md`; `AUDIT-NOTE.md` Parts 1–3 | Independent fresh Claude Code review of the **pre-fix** implementation; I reviewed the findings and chose the responses |
| Historical posting counts and skip-rate arithmetic | JS4 November 28 run evidence: 1,644 skipped out of 1,660 = approximately 99.0%; 15 uncertain results separately | Recomputation from reported counts; not a relevance audit of the skipped jobs |
| Data-register classifications and documented exceptions | `REGISTER.md`, including December 5 corrections | Claude Code read-only inspections and my review of the resulting privacy decisions |
| Evidence index links | `PACKET.md`, `README.md` | Claude Code reported **41 links checked locally**, including `git show` for historical targets; **not confirmed online** |

The final C9/C9b suite result was **144/144 tests passing** in the recorded environment. That count does not establish that every test will run on an evaluator's machine: one test depends on a local raw fixture.

## How — what I personally checked and where tools helped

**By hand:** I checked the C5 failure report and the audit line before writing my owner review. I reviewed the claims, the independent review's ten findings, the corrections I accepted, and the limitations I chose to keep visible.

**By a test written before Claude's implementation:** I supplied the approval rules and expected values, including expected values 1–7, **before gate implementation**. Claude Code wrote the tests from those expectations. The C3b RED tests and later C9/C9b regression tests failed before the corresponding implementations were changed. I do **not** claim that I personally wrote the test code.

**By recomputation:** I checked the arithmetic behind the historical 1,644/1,660 (99.0%) skipped count and compared the reported verdict counts with the saved JS4 evidence. This is a count check, not proof of filter relevance.

**With Claude's help:** Claude Code built the implementation and tests, generated test logs and controlled demonstrations, checked local links, and conducted a fresh-session independent review. Claude Chat helped review the plans, challenge findings, suggest wording, and prepare prompts. I chose the expectations, risk decisions, corrections, and boundaries. The document-level contributions are listed in `SOURCES.md`.

## Cleared by — who cleared each gate

| Gate | Cleared by | Actual outcome |
|---|---|---|
| Approval gate for the historical November 28 proposal, under the **real clock** | **Not cleared** | DEFER for stale data. The positive C7b approval was under a **simulated clock only**, not authorization to use the proposal today |
| Controlled-failure recovery | **Me, as project owner**, in the December 3 owner review | I reviewed the refusal evidence and accepted recovery for the controlled scenario only |
| Escalation gate | **Not cleared** | No actual escalation to a qualified reviewer occurred; no qualified reviewer approved a disputed case |
| JS4 November 28 live-data collection gate | **Me, as project owner**, under the JS4 `TERMS-GATE.md` decision | Cleared for that bounded historical live GET run; **JS5 made no new live requests** |
| GitHub pushes | **Me, as project owner** | I approved each push to my fork individually. No push to `origin` was authorized in the JS5 workflow |

Passing automated tests is not the same as a person clearing an approval or escalation gate.

## Not checked

- Whether all 1,644 skipped postings were actually unsuitable; a 99% skip rate is not an accuracy measure.
- Whether historical November 28 postings are still live today.
- Whether an approver's identity can be authenticated; the gate currently checks a name string.
- Whether every refusal, deferral, and review-session plan is durably written to an audit log.
- Whether `gate.s0_check` prevents a full run in practice; no committed run script invokes it.
- Whether phrase matching captures the actual immigration or sponsorship policy of any employer.
- Whether the recruiter names and old home paths in existing Git history have been fully resolved, or whether consent exists; no guidance was requested.
- Whether the December 28 planned local-raw-file deletion and all backup cleanup have occurred.
- Whether the corrected C9/C9b implementation would pass a **second independent review**. The first reviewer examined the implementation before those fixes.
- Whether the full test suite reproduces identically on a clean grader machine when local raw data is unavailable.
- Whether the fictional Priya Nair rules fit my actual résumé or a real person's current needs.
- Whether the current workflow is safe for autonomous job applications, messaging, or a new live collection.

## Not claiming

I am **not** claiming that the agent is production-ready or safe to operate without supervision; that 144 passing tests prove all possible cases; that a historical job is open today; or that a 99% skip rate measures accuracy.

I am **not** claiming that a simulated approval or an owner-name string is proof of a real authenticated human approval, or that anyone qualified cleared the escalation gate.

I am **not** claiming that the controlled failure was fully independent, that every returned result was written to the audit log, or that the independent reviewer validated the C9/C9b fixes.

I am **not** claiming that older Git history has been cleaned of personal information, or that the project determines someone's legal work eligibility.

## Decision and scope

**NARROW.** For my own search, I would limit use to preparing a bounded shortlist from authorized saved job data, showing uncertainties, and leaving every real decision with me. I would not allow autonomous applying, login, messaging, or an unsupervised live run.

## Signed or withheld — owner action required

**Proposed sign-off decision:** Sign **only the limited JS5 coursework record and NARROW decision**, not a claim that the agent is production-ready. The unresolved issues above remain part of the signed record.

**I must personally choose the final state before submission** and replace this section with either:

- **Signed:** `Swathi Baba Eswarappa — [actual date]`. I have read the checked, not-checked, and not-claiming sections, and I sign only for the limited scope stated above.
- **Withheld:** `Swathi Baba Eswarappa — [actual date]`. I withhold sign-off because [my specific reason].

This draft intentionally does not invent my signature or claim that I personally completed an unreported final review.
