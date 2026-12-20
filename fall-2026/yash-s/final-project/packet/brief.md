# Brief: a job-search agent with an evidence-bound human gate

*Packet document 1 of 10 (Chapter 15). Drafted by Claude Code on 2026-12-18 from my committed decisions: [CONTRACT.md](../CONTRACT.md) (approved in `7c1e2cd2`, amended in §15), [EVALUATION-DESIGN.md](../evaluation/EVALUATION-DESIGN.md) and [FRICTIONAL.md](../FRICTIONAL.md). The decisions are mine.*

## The need

Priya Nair, a **fictional** early-career AI engineer, wants a short list of postings worth her time from two public job boards, Anthropic's and OpenAI's. Reading about 1,600 postings by hand is slow, while a filter that adds postings by itself can be wrong in ways nobody sees. The need is a system that does the reading and filtering, but where **nothing reaches the shortlist without a person's decision bound to exactly what that person was shown**.

JS5 bound an approval to a fingerprint of the whole proposal file. That proved which file was approved, not what was on the screen. This project binds each decision to the SHA-256 of the review card on the screen, which includes the full posting text and a reason the approver writes ([CONTRACT.md §2–§3](../CONTRACT.md)).

## Who owns it

- **Me (Yash Saraf):** the only approver ([C1.1](../CONTRACT.md)). I own the scope, the contract, the expected test outcomes, my own tests, every gate decision, the interpretation of the results and the sign-off ([FRICTIONAL.md 8a](../FRICTIONAL.md)).
- **Claude Code:** writes the code, the test infrastructure and drafts of the documents, to my contract. I review its changes and run every Git command myself.

## Who is affected

- **Priya Nair:** a fictional persona. No real person's data is used ([N4](../CONTRACT.md)).
- **The two employers:** their public listing endpoints receive HTTPS GET requests, at most 14 per run or check ([C10.2](../CONTRACT.md)). Nothing else reaches them: no application, message or login ([N1](../CONTRACT.md)).
- **Me, as the approver:** my name and my decisions are recorded in the repository.

## What success looks like

- The loop observes, decides, proposes, records and stops by itself, and never adds to the shortlist by itself ([agent.py](../agent.py)).
- Every addition passes A1–A10 at the moment of adding ([CONTRACT.md §5](../CONTRACT.md)). A changed card, a missing reason, an expired approval or a request from outside the local page is refused with its reason code.
- The evaluation can say no ([EVALUATION-DESIGN.md §1](../evaluation/EVALUATION-DESIGN.md)): misses, wrong keeps and missing reasons are counted on a held-out set sealed before tuning; five deliberate failure cases (D1–D5) are stopped; and the authorization screen gives the same answer when the same meaning is worded differently.
- A controlled failure is predicted, triggered, caught by an independent check and recovered with my review ([pre-mortem.md](pre-mortem.md)).

*Status on 2026-12-19 against these targets ([evidence.md](evidence.md)), corrected after the independent audit: the refusals hold in the tests and in the controlled failure. The second check at the moment of adding is real code; since the audit, a test that simulates a delayed add catches a version that skips it (WV108, formerly GAP15), but the real flow has no delay to test. Misses on new postings could not be measured, because none is labeled keep. D1–D4 met their saved checks (D2 partly through JS5's recorded outcomes), and D5 is not fully met in my judgment. The authorization screen did **not** give the same answer for differently worded meanings: after tuning, it handled only 3 of my 10 held-out rewordings correctly. Running the README from a local clone (Claude Code's preflight, [evidence.md §7](evidence.md#7-the-stranger-run-preflight-the-fix-it-led-to-and-the-final-saved-runs)) found a README error and a reuse-check bug, both corrected; nobody else has run it yet.*

## What it is not for

- Applying for jobs, contacting employers or anyone else, sending messages, or logging in ([N1](../CONTRACT.md)).
- Deciding anything by itself: a "yes" permits one entry in my local shortlist and nothing else ([C1.3](../CONTRACT.md)).
- Legal or eligibility determinations. `needs_advice` and the authorization notes are flags for a person, never findings ([C1.4](../CONTRACT.md), [N8](../CONTRACT.md)).
- Describing the job market. The held-out sample is enriched and covers two boards on one date ([EVALUATION-DESIGN.md §6](../evaluation/EVALUATION-DESIGN.md)).

## What would make it inappropriate

- Using it with a real person's résumé or other personal data.
- Removing the human gate, or letting a decision count for a card other than the one shown.
- Reporting SIMULATED (offline) results as live availability ([C10.4](../CONTRACT.md)).
- Pointing it at other sites, or past the request budget, which would break the policy enforced in [policy.py](../policy.py) and the boards' terms of use.
- Presenting the evaluation as a population rate or as human ground truth ([EVALUATION-DESIGN.md §6](../evaluation/EVALUATION-DESIGN.md); [README, Known limitations](../README.md#known-limitations)).
