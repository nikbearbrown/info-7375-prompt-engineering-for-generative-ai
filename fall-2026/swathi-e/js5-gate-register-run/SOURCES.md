# JS5 — Sources and Contributions

**Draft:** December 5, 2026, by Claude Code at Swathi's request, offline. Each entry is taken from the document's own authorship line or file header, the commit history, or Swathi's Dec 5, 2026 disclosure and confirmations of her process. Swathi reviews and confirms this draft.

**Contributors**

- **Swathi Baba Eswarappa** (project owner): every approval rule and decision, expected values, the premortem scenario, the owner review, the brief, audit predictions and judgments, and the final decision.
- **Claude Code** (Opus 5.5, Anthropic): code, tests, run scripts, evidence reports and test logs, CLAIM-EVIDENCE.md, ACTION-SURFACE.md, PACKET.md, README.md drafting, read-only inspections, and the independent review in a fresh session.
- **Claude Chat** (Anthropic): review questions, conflict and gap checks, fact checks, and prompts for Claude Code, as named in the documents below.

  Claude Chat drafted every Claude Code prompt and suggested wording that Swathi reviewed and adopted: the REGISTER Dec 5 corrections, BRIEF section 7, Finding 4 in AUDIT-NOTE Part 2, and the 'not independently re-reviewed' and 99% skip-rate sentences in Part 3 and TRANSFER-REFLECTION.
- **ChatGPT** (OpenAI): drafting help stated in PREMORTEM.md and BRIEF.md, and the disclosure below.

ChatGPT helped draft and organize AUDIT-NOTE.md Parts 2 and 3 and TRANSFER-REFLECTION.md. It also helped coordinate the JS5 workflow and review instructions. It did not write any code or tests.

## Per document

| Document | Swathi | Claude Code | Claude Chat | ChatGPT | Source of this entry |
|---|---|---|---|---|---|
| APPROVAL.md | Reviewed and selected the approval rules and evaluation expectations; drafted parts of the corrections, evaluation predictions and messages | Read-only inspections of the JS4 filter | Asked review questions, identified conflicts, assembled her notes | — | APPROVAL.md authorship line |
| REGISTER.md | Reviewed and made the decisions; approved the wording of the Dec 5 corrections | Read-only inspection of existing files and course policies (Dec 2); applied the Dec 5 corrections as instructed | Helped organize and draft; suggested the Dec 5 correction wording | — | REGISTER.md authorship line; commits `a7c1d1e1`, `fa1046d8` |
| PREMORTEM.md | Reviewed and chose the failure scenario and expected results | — (had not triggered C5 when it was written) | Reviewed it for gaps | Helped draft it | PREMORTEM.md authorship line |
| BRIEF.md | Provided the context and decisions; reviewed and approved the final brief | — | Reviewed it for gaps; suggested the section 7 wording | Helped draft and revise the wording | BRIEF.md authorship line; Swathi's Dec 5 disclosure (Claude Chat) |
| AUDIT-NOTE.md Part 1 | Context, evidence, severity judgments; reviewed and approved the predictions | Copied her file unchanged | Reviewed the predictions for gaps | — | AUDIT-NOTE.md authorship line |
| AUDIT-NOTE.md Parts 2 and 3 | Her judgments on the 10 findings, corrections account and Gap Account | Copied her files unchanged (sha256 checked); restored Part 1 line 6 at her instruction before committing Part 2 | Suggested the Finding 4 wording in Part 2 and the 'not independently re-reviewed' sentence in Part 3 | Helped draft and organize | Commits `bb8fd7c8`, `f00d7b30`; Swathi's Dec 5 disclosure |
| TRANSFER-REFLECTION.md | The decision (NARROW) and reflection | Copied her file unchanged (sha256 checked) | Suggested the 'not independently re-reviewed' and 99% skip-rate sentences | Helped draft and organize | Commit `f00d7b30`; Swathi's Dec 5 disclosure |
| CLAIM-EVIDENCE.md | The claims (her wording, unchanged) | Built the graph, opened and checked every cited record | — | — | CLAIM-EVIDENCE.md "Built" line |
| ACTION-SURFACE.md | Reviewed it | Drafted it from code inspection | — | — | ACTION-SURFACE.md first line |
| PACKET.md | Requested it | Assembled it (Dec 4) and updated it (Dec 5); checked the links | — | — | PACKET.md "Assembled" line |
| README.md | Approved decisions 1–13; decision 14 is hers; reviews the final README | Drafted the README, including the test-change records | Suggested defaults 1–13 | — | README.md "Implementation choices" |
| PROVENANCE.md | — | Claude Code (confirmed by Swathi) | — | — | Swathi's Dec 5 confirmation |
| SOURCES.md | Reviews and confirms | This draft | — | — | — |
| evidence/review/REVIEW-2026-12-04.md | Requested the review and supplied its instructions (drafted by Claude Chat, with ChatGPT helping coordinate the review instructions); did not edit the review | The independent review in a fresh session, read-only except that file, AUDIT-NOTE.md not opened | — | — | Review header; commit `c59b1b64` |

## Per step

| Step | Commit | Swathi | Claude Code | Source of this entry |
|---|---|---|---|---|
| APPROVAL.md | `9bbce585` | Rules and expected values | Read-only filter inspection | APPROVAL.md |
| REGISTER.md | `27277f69` | Decisions | Read-only inspection | REGISTER.md |
| C3a: filter copy and run record | `fb0143ad` | — | Claude Code (confirmed by Swathi); PROVENANCE.md records the unchanged copy | Swathi's Dec 5 confirmation |
| C3b: gate tests and stubs, red run | `aed97bf7` | APPROVAL.md as the specification | Wrote the tests (test file headers), the gate interface stubs (`agent/gate.py` header) and the red log (log header) | File headers |
| C3b: SEEDED fixture | `aed97bf7` | — | Claude Code (confirmed by Swathi) | `fixtures/authorization_seeded.json`; Swathi's Dec 5 confirmation |
| C4: decision tests | `69cc4f1c` | Decisions 1–14 (README.md) | Claude Code (confirmed by Swathi) (`tests/test_decisions.py` and `tests/test_decision11.py`) | Swathi's Dec 5 confirmation |
| C4: gate implementation, green run | `69cc4f1c` | — | Implemented `agent/gate.py` (header); wrote the red run 2 and green logs (log headers) | File headers |
| PREMORTEM.md | `f42c6578` | Scenario and predictions | Ran the filter and gate on the fixture in memory before the premortem was committed (C5 report disclosure) | PREMORTEM.md; C5 report |
| C5: controlled failure | `044593d8` | Owner review note in `report.md` | Run script and generated report; the script left the owner review as a placeholder for her | C5 `run.py` line 131 |
| C6: claim-to-evidence graph | `8dd2f7b4` | Claims | Built the graph | CLAIM-EVIDENCE.md |
| C7: packet | `85da9f84` | Brief; reviewed the action-surface map | Action-surface map, packet index | BRIEF.md, ACTION-SURFACE.md, PACKET.md |
| C7b: gate demonstration | `72f6000a` | — | Claude Code (confirmed by Swathi): run script and generated report | Swathi's Dec 5 confirmation |
| Audit note Part 1 | `f4f27bfd` | Predictions | — | AUDIT-NOTE.md |
| Independent review | `c59b1b64` | Requested it | Review in a fresh session | Review header |
| Audit note Part 2 | `bb8fd7c8` | Judgments | Copied unchanged except Part 1 line 6 restored at her instruction | Commit |
| C9 and C9b: finding 1 fix | `4269d560`, `9886fccb`, `173c22f0`, `dc30f6a6` | Expected values 1–7 (quoted in `tests/test_run_record_binding.py`); chose to require the run record in `proposal_status` as well | Wrote the tests, the gate changes, the run-record-only test call updates and the logs | Test file header; README.md "Test changes after the red run" |
| C10: REGISTER corrections | `a7c1d1e1`, `fa1046d8` | The corrections and their wording | Applied them | REGISTER.md "Corrections (Dec 5, 2026)" |
| Audit note Part 3 and transfer reflection | `f00d7b30` | Both documents | Copied unchanged | Commit |

## Reused work

- `agent/filter_adapter.py`, `agent/__init__.py` and `agent/js3/`: copied unchanged from JS4 at `07bf7f9a` (PROVENANCE.md), which in turn copied the JS3 filter.
- Fictional persona Priya Nair: from the Reallocation Engine (`search/examples/priya-nair/`), used in JS1–JS3 (REGISTER.md section 1).
- November 28 data: JS4 run `c7-live-2026-11-28`; the JS5 run record is an offline re-derivation (`evidence/run-records/nov28-run-record.json`).
