# PLAN.md: Job-Search Agent 5 (plan v1.0, draft)

Pavithra Prasad · INFO 7375 · JS5 · drafted 2026-12-12, before any JS5 code or run

This is a plan, so it is in the future tense. What actually ran will be listed, with dates, in README.md ("What ran") and in packet/evidence.md. Any change after this version is reviewed goes in section 11 as a dated amendment, not as a silent edit.

## 1. What JS5 adds

My JS4 agent watches four job boards for the fictional candidate Rohan Mehta. It ends each run with a shortlist of 8 postings (4 per watcher), each with Claude's claims and the checks C1 to C6. Until now that shortlist was only written to a report.

JS5 treats the shortlist as a proposal. Nothing reaches Rohan's file unless a named person has said yes to that exact shortlist, inside its scope and before its expiry. Just before release, an independent check confirms that each posting is still open.

## 2. Scope and non-purpose

In scope:
- one candidate (Rohan Mehta, fictional);
- the same four boards as JS4 (pinterest, figma, spotify, ramp) plus the board that fails on purpose (no-such-board);
- the three allow-listed hosts in config/hosts.json;
- one effect: writing the approved shortlist to a local file, out/shortlist-<run>.md.

Not in scope, and blocked:
- applying, emailing, messaging or logging in anywhere;
- any host that is not on the allow-list;
- any other person's data;
- deciding for Rohan things that only he can decide, such as travel, relocation or work authorization. These are escalated, never answered by the agent.

## 3. What is reused

| From | What | Where |
|---|---|---|
| JS1 | the contract, the persona, the action surfaces | ../js1-contract-and-watch/CONTRACT.md, ../js1-contract-and-watch/ACTION-SURFACES.md |
| JS2 | the run exits and budgets (the first gate) | ../js2-loop-tools-diff/GATE.md |
| JS3 | the filter (gates G1 to G4, score, threshold 4) | ../js3-filter-tool-score/FILTER.md |
| JS4 | the two watchers, versioned memory, checks C1 to C6, the premortem | ../js4-plan-evidence-memory/PLAN.md, ../js4-plan-evidence-memory/EVIDENCE.md |

The JS4 code (agent/ and agent4/) will be copied unchanged, with a MANIFEST.sha256 that compares each file against JS4 commit f7b22a6. JS4's last memory (state.v5.json, from Day 2) will be the starting memory, labelled SEEDED.

## 4. Steps

| Step | What happens | Produces | Needs | Stops if |
|---|---|---|---|---|
| P0 | I write my predictions | PREDICTIONS.md, committed alone | nothing | |
| P1 | APPROVAL.md and REGISTER.md, written before the gate code | the two files, committed | P0 | |
| P2 | The evaluation set: postings the agent should skip and postings it must keep, with expected results locked | evalset/cases.json, committed | P1 | |
| P3 | The gate code and its tests, including wrong versions the tests must catch | agent5/, tests/ | P1, P2 | any test fails |
| P4 | Live run L1 (JS4 agent, unchanged) | runs/<L1>/ | P3, plan check S0 passes | S0 fails, or a host is not on the allow-list |
| P5 | Build the proposal from L1, triage it, split it by my attention budget | proposals/<fingerprint>.json | P4 | |
| P6 | My review in my own terminal: approve, refuse or defer each batch | approvals/decisions.jsonl | P5 | I am not at the terminal: nothing is approved |
| P7 | Release: recompute the fingerprint, check the approval, run the independent live check, then write the file | out/shortlist-<run>.md | P6 | any check fails: nothing is written |
| P8 | The controlled failure, triggered on purpose on a throwaway copy, then the reviewed recovery | FAILURE.md, runs/<drill>/ | P0, P7 | |
| P9 | The claim-to-evidence graph, the ten-document packet, the link check | CLAIMS.md, claims/, packet/ | P4 to P8 | |
| P10 | Review by a reviewer who did not write the code; I judge each finding | packet/audit-note.md | P9 | |
| P11 | My decision, my sign-off, FRICTIONAL.md, SOURCES.md, README.md | | P10 | the evidence does not support signing: I withhold |

## 5. The gate, in short

The full rules will be in APPROVAL.md. In short:
- The fingerprint is a SHA-256 of the whole proposal: every item, every claim and quote, the scope and the expiry.
- A yes counts only if it was given by an approver listed as a person, matches the current fingerprint, is inside its scope, has not expired, has not been revoked and has not been used before.
- If any part of the proposal changes, the old yes stops counting, and the gate names the fields that changed.
- The gate can say yes, no ("refuse"), not yet ("defer") and "this needs someone else" ("escalate").
- My attention budget sets the most postings one review can cover. A longer shortlist is split into batches, and a batch that has not been reviewed is never approved by default.

## 6. The evaluation set

Planned cases:
- Real postings from my JS4 data that the agent should skip:
  - a dead posting;
  - non-US locations;
  - a mixed location whose country is Canada;
  - a support role that matches only on keywords.
- Real postings that must be kept.
- Planted minimal pairs, labelled PLANTED: the same posting with one word changed, for example a seniority word, or "2+ years" against "3+ years".

Each case gets its expected result before anything runs. I will report:
- the skip rate on the live run and on this set, with and without the planted cases;
- which cases fooled the agent.

## 7. The controlled failure

My prediction, and the check I expect to catch it, are in PREDICTIONS.md. They are written and committed before P4.

The candidate failure is a posting that has already closed but still reaches the shortlist, because the agent reads an old list. Pinterest's "University Grad Software Engineer 2027" (greenhouse:pinterest:7838591) was open on 2026-11-25 and was gone by Day 1 of JS4.

The trigger will:
- replay the saved Nov 25 Pinterest list on purpose, labelled REPLAY, on a throwaway copy of memory;
- run that proposal through review and release, with an unchanged live proposal as the control.

## 8. Budgets

- The live run keeps the JS4 budgets: at most 10 board requests, 20 lookups per watcher, 9 Claude calls and a hard stop at 1060 seconds.
- The independent live check makes at most one request per proposed posting, only to allow-listed hosts.
- Expiry: a proposal is valid for 48 hours after its first board fetch. An approval is valid for 24 hours after the yes, and never after the proposal's own expiry. Postings close quickly: the JS4 memory (state.v5.json) marks 42 postings as gone between 2026-11-25 and 2026-12-07.

## 9. What would make me replan

- A board changes its format, or the plan check fails.
- The live shortlist comes back empty. There would be nothing real to approve, so I would say so and not invent one.
- The independent check disagrees with the agent on a live posting outside the drill.
- A reviewer finding shows a gate rule can be bypassed.

## 10. Who does what

I do:
- the predictions;
- the attention budget;
- every approval, refusal and deferral;
- judging the reviewer's findings;
- the decision;
- the sign-off.

Claude Code drafts the code, the tests and the documents for my review, and runs the commands I approve. Claude Code is not an approver. The approval command reads only from my own terminal, so it cannot be given on my behalf.

## 11. Amendments

None yet.
