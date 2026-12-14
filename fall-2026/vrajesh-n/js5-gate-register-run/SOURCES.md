# SOURCES.md - JS5: the gate, the register, and the supervised run

> Updated to include Vrajesh's confirmed decisions and the browser observations recorded on 2026-12-13. Confirmation of a decision is separate from authorship of the drafted wording.

## What this work started from
- **Early Bird, JS1 to JS4**, in this repository under `fall-2026/vrajesh-n/js1-...` to `js4-plan-evidence-memory/` (JS4 commit `9fe7291`). JS5 copies from JS4: `earlybird/` (board parsers, rule R1-R5, claim labeler, verifier, lookups, allow-list policy, budgets), `config/boards.json`, the persona `data/resume/rohan-desai.example.json`, `tests/fixtures.py`, and the saved listings for 2026-12-05 and 2026-11-01.
- **Not used:** the Reallocation Engine and Madison. No outreach drafts were written.

## Data
- Saved listings: public job-board JSON from Greenhouse, Lever and Ashby (fetched in JS2 on 2026-11-01 and JS4 on 2026-12-05); gate lookups on 2026-12-13 are public single-posting answers (all GET, allow-list, no redirects).
- Browser observations of the two Commure posting URLs are recorded separately in `results/commure-browser-check-2026-12-13.md`: AI Integrations displayed "Job not found"; Scribe AI loaded its description and an application link. These observations are not gate endpoint results or a new full listing/proposal run.
- Fictional postings (group F) exist only in `eval/build_skip_set.py`.
- The persona is fictional. Vrajesh's real résumé, contacts and conversation transcripts are not in this folder.

## External software
- Python 3.13.3, standard library only. No packages installed.
- The initial build record identifies Claude Code and the model `claude-sonnet-5-5` as the source of the code and initial drafts. One fresh Claude subagent reviewed the packet (`audit/`). An automated security-review hook in the author's environment flagged three problems in the committed gate code after the first commit; what changed because of it is in `audit/` and `review/3-` to `review/6-`.

## Contributions and confirmed decisions

| Part | Recorded contribution | Vrajesh's confirmed decisions or current status |
|---|---|---|
| `APPROVAL.md` | Claude drafted v1 | Accepted "defaults OK" (24 hours, 10 items, Ashby deferred unless accepted by name) on 2026-12-06. |
| Choices and escalation | Claude proposed the original options | Chose the reviewer and dead-posting failure. Confirmed that a classmate agreed **in person** to help with escalations; the code still directs hand-offs to Vrajesh. |
| `gate/`, `tests/test_gate.py`, `eval/`, `controlled-failure/`, `scripts/` | Claude wrote the initial implementation and tests; the saved red/green records document their sequence | No new claim that Vrajesh wrote the code or tests or reviewed every source file. |
| Evaluation set group E labels | Claude selected the six "should skip" examples **after seeing what the rule kept**, with quoted reasons | Agreed with all six skip labels and agreed B-06 should not be skipped for location alone. Original evaluation labels and saved scores were preserved. |
| `REGISTER.md`, `README.md`, `REPORT.md`, packet 01-08 | Initial drafts by Claude; register answers and evidence were subsequently updated | Confirmed the classmate's agreement and selected **January 1, 2027** for deletion of saved postings and lookup files under `data/raw/`. This does not claim all documents were personally checked line by line. |
| Site-terms review | Findings, links, effective dates where verified, and scope limits are recorded in `audit/site-terms-review.md` | Requested and accepted adding the findings to the documents. This is not a claim that Vrajesh personally read every site's terms or that all permissions are resolved. |
| Audit (`audit/`) and packet 09 | Claude wrote the original predictions, ran the reviewer and summarized findings; the judgment column and audit note were completed afterward | Explicitly agreed with **all 14 GENUINE judgments**. They concern the state at review time; later fixes do not make them false positives. |
| Controlled-failure recovery | The historical record demonstrates refusal of the old approval after the proposal changed and a replacement **stand-in** approval; later browser observations check the two Commure links | Accepted removing the dead posting and requested checks of the two previously unchecked postings. Those browser checks are complete; the historical seven-item shortlist has not received a real gate approval. |
| `FRICTIONAL.md` and packet 10 | Reflection wording was drafted using the recorded evidence and confirmed responses | Explicitly accepted the two-part reflection: delegate repeatable evidence checks more readily and keep practicing contextual eligibility judgments. Acceptance does not establish unaided authorship or unreported hands-on checks. |
| `SIGNOFF.md` and the decision | Factual summaries and sign-off wording were drafted and updated | Explicitly chose **SHIP**. The file records **signed, Vrajesh Nasit, 12/13/2026**; that signature was preserved during the updates. Signing this document is separate from approving a particular proposal through the gate. |

## Not claimed
No part of this agent applies, emails, messages or logs in. Any Claude response quoted in this folder is one that was received on the date given.
