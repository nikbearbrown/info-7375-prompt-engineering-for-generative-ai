# FRICTIONAL: what actually happened

## Executive summary

Smit Patel · Job-Search Agent 5

This log covers the approval gate, its evaluation, and the review recorded from
2026-12-03 to 2026-12-05. Each event points to a file, test, or commit. The event table
comes from the original Claude session record. The reflection below explains the
decisions and limits I am responsible for.

## Log of events (original session record)

| # | What happened | What was done | Accepted / modified / rejected | Trace |
|---|---|---|---|---|
| F1 | Smit chose not to push anything during this assignment, including JS1, so the packet cannot link to JS1 on `main` | the packet links to JS1's open pull request and says it is not merged | Smit's decision | `packet/01-brief.md` |
| F2 | The gate proposed 1 of 462 postings. The 99.8% skip rate is mostly title rejects (417) | reported as such, not as evidence the gate is good | N/A | `gate-evaluation.json`; audit finding 11 |
| F3 | The evaluation set: **4 of 5** hand-written fakes got through (4 of 6 once SEEDED-6, an escalation example, was added after the review) (keyword stuffing, "III", London in the text, citizenship) | kept as a finding; it drives the decision to narrow. No rule was added to "fix" the fakes after seeing them | unresolved | `eval/embarrass-results.json` |
| F4 | The fifth fake ("authorized to work in the U.S. without sponsorship") was escalated instead of refused: the sentence splitter cut at "U.S." | at first REGISTER.md cited it as the escalation case working. The review caught that (finding 3); the split was fixed, it is now refused, and SEEDED-6 shows real escalation | accepted (Smit: genuine) | `a56fdb4d`, `test_us_abbreviation_does_not_end_a_sentence` |
| F5 | The first stale-yes trigger put its label **inside** the changed proposals, so the label alone changed the fingerprint; the refusals proved nothing | the label was moved out and an unchanged control copy added (it was allowed); the flawed attempt is kept | N/A | `runs/live-20261203/trigger-attempt1-label-inside/`, `796ccafa` |
| F6 | The trigger's CONTROL copy re-wrote the private shortlist without a live re-check, and the log never recorded whether a re-check ran | found by the review (finding 1). The re-check is now the default and is recorded, and a real re-checked use followed on 2026-12-05 | accepted (Smit: genuine) | `use-log.jsonl`, `a56fdb4d` |
| F7 | APPROVAL.md condition 6 (every item proposed by the gate) was written but never checked in code | found by the review (finding 6); enforced and tested | accepted (Smit: genuine) | `test_an_item_the_gate_did_not_propose_cannot_be_approved` |
| F8 | The fingerprint check and the proposal step share one function | found by the review (finding 10); a second binding (raw file bytes) added; Smit's two approvals predate it | accepted (Smit: genuine), partly resolved | `test_file_bytes_binding_is_checked_when_recorded` |
| F9 | The link checker caught **two links Claude wrote** whose targets did not say what the link promised ("A yes must be a yes" was the brief's phrase, not APPROVAL.md's; "allow-list disabled" is in JS4's mutation log, not its README) | links pointed at what the targets really say | N/A | `38955690`, `packet/LINK-CHECK.md` |
| F10 | The first REPORT.md draft claimed the agent "found every relevant job". No record supports it | the claim graph marked it UNSUPPORTED and refused the draft; removed | N/A | `30c4ca80` → `8256b8e2` |
| F11 | Smit judged 10 of 15 review findings false positive, including 4 that contain checkable facts (pause scope, swapped timestamps, a wrong file name, a missing mailbox). Asked once more, he expressed no preference | verdicts recorded as given; Claude corrected only the untrue sentences, and says so in the audit note | Smit's verdicts kept | `packet/09-audit-note.md` |
| F12 | Smit's audit predictions: 1 of 5 clearly found, 2 partly; the serious findings were unpredicted | recorded in the audit note | N/A | `AUDIT-PREDICTIONS.md`, `92473146` |
| F13 | The review noted that both approvals came seconds after the proposals, and that `decided_at` is written by Claude | recorded in the sign-off's Not claiming: the record shows what was approved and when, not how long it was read | Smit: false positive | audit finding 7 |
| N/A | **Not done:** recall measured on labeled postings; a posting dying between approval and use; any test written by Smit before reading Claude's code; a TA's view on the visa calls | stated in README "Not checked" | N/A | README |

## In my own words: Smit Patel

### What surprised me

Four of the six seeded postings passed the gate. They included keyword stuffing,
"Software Engineer III", a US location field with London in the description, and
a citizenship requirement. Those examples make the headline skip rate less reassuring.
Of the 459 refusals, 417 came from title rules. A large number of rejections does
not tell me how many suitable jobs were missed or whether a proposed job is suitable.

The sentence-splitting error was also easy to overlook. The gate split at "U.S." and
lost the word "without" in an authorization sentence. REGISTER.md initially treated
the resulting escalation as correct. The review showed that it was a missed refusal.

Evidence: F3 and F4; eval/embarrass-results.json; packet/09-audit-note.md,
findings 3 and 11; tests/test_gate.py::Sentences.

### What I checked, and how

My decisions are recorded in APPROVAL.md, REGISTER.md, FAILURE-PREDICTION.md, the
approval files, and the audit note. I set a 72-hour expiry and a ten-item attention
budget, chose myself as the only approver, and chose a TA for unclear authorization
wording. I approved the original proposal and then the recovery proposal. Each
approval names its own fingerprint.

For the technical review, the important comparison is between an unchanged control
and proposals with an edited claim or an added posting. The control was allowed;
both changed copies were refused. I also rely on the use log's recorded HTTP 200
for the later live re-check, rather than assuming that a posting remains open
because it was open when collected.

These are checks and decisions supported by the saved records. The original command
execution and test implementation remain attributed in SOURCES.md. Reviewing the
results does not make those tests my unaided work.

Evidence: runs/live-20261203/approval.json; recovery/approval.json and
recovery/verify-results.json inside that run; CONTROLLED-FAILURE.md;
runs/live-20261203/use-log.jsonl.

### What the evaluation and review exposed

The first controlled failure had a flaw: its label was inside the changed proposals.
That label alone changed the fingerprint, so the refusal did not isolate the effect
of changing the posting. Moving the label outside and adding an unchanged control
made the comparison useful. I would not rely on the first attempt as proof that
the intended change was caught.

The review also found that condition 6 in APPROVAL.md was written down but never
enforced. The gate now checks that every approved item was actually proposed.
Another finding concerned the shared fingerprint function. A separate raw-file hash
was added as a second binding, but the two earlier approvals do not contain it.
I keep that limit visible instead of treating a later fix as evidence about an
earlier approval.

Evidence: F5 to F8; CONTROLLED-FAILURE.md; APPROVAL.md change log;
tests/test_gate.py::Approval.

### What I accepted, changed, or rejected

I judged five of the 15 audit findings genuine. The fixes made the live re-check the
default and recorded its result, connected claim C3 to the use log, corrected the
"U.S." sentence split, enforced condition 6, and added the optional raw-file binding.
My other ten verdicts remain in the audit note. Some included checkable factual
errors, and those sentences were corrected even though my verdict stayed false
positive. That distinction matters when reading what was actually changed.

My final decision is to narrow the agent's role. I would use it to remove dead or
clearly unsuitable locations and present an exact proposal for review. I would read
the posting before deciding whether it is worth pursuing. I would not use its
"propose" answer alone to decide whether a job fits the candidate.

Evidence: packet/09-audit-note.md, verdict table and factual corrections;
packet/10-transfer-reflection.md; REPORT.md.

### What remains unresolved

Recall was never measured because the 462 postings were not labeled for suitability.
The evaluation set is small, and four seeded examples still pass. The record also
does not show a posting going dead between approval and use: the later live re-check
returned HTTP 200. Anyone with folder access can forge an approval file, so this
mechanism protects against stale approval without authenticating the approver.

A pause stops the gate and the action, but collection continues. Posting text was
scanned for email addresses, not names. The TA's view of the visa decisions was not
tested. These remain limits of the work rather than completed checks.

I would investigate the authorization and location misses before expanding the
agent's role. That would mean writing fresh cases, reading the full posting text,
and checking whether a proposed change works beyond the examples already seen.

Evidence: README.md, "Not checked"; REGISTER.md; eval/embarrass-results.json;
packet/10-transfer-reflection.md.
