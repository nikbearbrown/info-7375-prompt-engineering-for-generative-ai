# FRICTIONAL — what actually happened

## Executive summary

This is an honest log of what went wrong, what was tried, what was accepted or rejected, and what is
still unresolved while building Job-Search Agent 5 (2026-12-03 to 2026-12-05). Each entry traces to a
commit, a file or a test. **The section "In my own words" is for me (Smit) to write.** A log drafted
by Claude is not my account.

## Log of events (drafted by Claude from the session; each item is traceable)

| # | What happened | What was done | Accepted / modified / rejected | Trace |
|---|---|---|---|---|
| F1 | Smit chose not to push anything during this assignment, including JS1, so the packet cannot link to JS1 on `main` | the packet links to JS1's open pull request and says it is not merged | Smit's decision | `packet/01-brief.md` |
| F2 | The gate proposed 1 of 462 postings. The 99.8% skip rate is mostly title rejects (417) | reported as such, not as evidence the gate is good | — | `gate-evaluation.json`; audit finding 11 |
| F3 | The evaluation set: **4 of 5** hand-written fakes got through (4 of 6 once SEEDED-6, an escalation example, was added after the review) (keyword stuffing, "III", London in the text, citizenship) | kept as a finding; it drives the decision to narrow. No rule was added to "fix" the fakes after seeing them | unresolved | `eval/embarrass-results.json` |
| F4 | The fifth fake ("authorized to work in the U.S. without sponsorship") was escalated instead of refused: the sentence splitter cut at "U.S." | at first REGISTER.md cited it as the escalation case working. The review caught that (finding 3); the split was fixed, it is now refused, and SEEDED-6 shows real escalation | accepted (Smit: genuine) | `a56fdb4d`, `test_us_abbreviation_does_not_end_a_sentence` |
| F5 | The first stale-yes trigger put its label **inside** the changed proposals, so the label alone changed the fingerprint; the refusals proved nothing | the label was moved out and an unchanged control copy added (it was allowed); the flawed attempt is kept | — | `runs/live-20261203/trigger-attempt1-label-inside/`, `796ccafa` |
| F6 | The trigger's CONTROL copy re-wrote the private shortlist without a live re-check, and the log never recorded whether a re-check ran | found by the review (finding 1). The re-check is now the default and is recorded, and a real re-checked use followed on 2026-12-05 | accepted (Smit: genuine) | `use-log.jsonl`, `a56fdb4d` |
| F7 | APPROVAL.md condition 6 (every item proposed by the gate) was written but never checked in code | found by the review (finding 6); enforced and tested | accepted (Smit: genuine) | `test_an_item_the_gate_did_not_propose_cannot_be_approved` |
| F8 | The fingerprint check and the proposal step share one function | found by the review (finding 10); a second binding (raw file bytes) added; Smit's two approvals predate it | accepted (Smit: genuine), partly resolved | `test_file_bytes_binding_is_checked_when_recorded` |
| F9 | The link checker caught **two links I wrote** whose targets did not say what the link promised ("A yes must be a yes" was the brief's phrase, not APPROVAL.md's; "allow-list disabled" is in JS4's mutation log, not its README) | links pointed at what the targets really say | — | `38955690`, `packet/LINK-CHECK.md` |
| F10 | The first REPORT.md draft claimed the agent "found every relevant job". No record supports it | the claim graph marked it UNSUPPORTED and refused the draft; removed | — | `30c4ca80` → `8256b8e2` |
| F11 | Smit judged 10 of 15 review findings false positive, including 4 that contain checkable facts (pause scope, swapped timestamps, a wrong file name, a missing mailbox). Asked once more, he expressed no preference | verdicts recorded as given; Claude corrected only the untrue sentences, and says so in the audit note | Smit's verdicts kept | `packet/09-audit-note.md` |
| F12 | Smit's audit predictions: 1 of 5 clearly found, 2 partly; the serious findings were unpredicted | recorded in the audit note | — | `AUDIT-PREDICTIONS.md`, `92473146` |
| F13 | The review noted that both approvals came seconds after the proposals, and that `decided_at` is written by Claude | recorded in the sign-off's Not claiming: the record shows what was approved and when, not how long it was read | Smit: false positive | audit finding 7 |
| — | **Not done:** recall measured on labeled postings; a posting dying between approval and use; any test written by Smit before reading Claude's code; a TA's view on the visa calls | stated in README "Not checked" | — | README |

## In my own words (Smit — to write)

- What surprised me:
- What I checked myself, and how:
- What I would not have caught without the gate, the evaluation set or the review:
- What I accepted, changed or rejected from Claude, and why:
- What is still unresolved:
