# APPROVAL.md: the gate for Job-Search Agent 5

Pavithra Prasad · INFO 7375 · JS5 · drafted 2026-12-12 (plan step P1)

Note added 2026-12-13, after the runs: git cannot show that this was written before the gate code. It was committed in 4b7fc119 at 18:10:26 UTC on Dec 13, six minutes before the gate code (afc0c93a), and a draft of that code had already run in a rehearsal on Dec 12 (evidence/js5/dev-drill-rehearsal.txt). The gate's rules were already in plan v1.0, section 5, "The gate, in short" (review/PLAN-v1.0-as-reviewed.md), which both reviewers read on Dec 12 at 17:54 and 17:55 UTC, before any JS5 code ran (18:17 UTC). The future tense below is kept as written; what ran is in README.md, FAILURE.md and CLAIMS.md.

Nothing described here is built yet, so this file uses the future tense. It follows PLAN.md v1.1 sections 5 to 8 and 10. If the code ends up different, the difference goes in PLAN.md section 19 as a dated amendment, not as a silent edit here.

The idea in one line: a yes will count only for the exact postings I saw, inside their scope, before they expire, once, and only if they are still open when they are released.

## 1. The proposal

Each run of the agent ends with a shortlist. The gate will turn it into one or more proposals. Each proposal is one batch of at most 4 postings (section 7), saved as one JSON file.

The six fields from chapter 13, with resolved identities rather than friendly names:

| Field | What it will say |
|---|---|
| action | write these postings into a local file for the candidate to read |
| target | candidate id rohan-mehta (fictional), the output path out/shortlist-<run>-b<k>.md, and this folder |
| reason | they passed the filter (v1.1) and triage, with their scores and check results |
| effects | one local file is written; nothing is applied, emailed, messaged or posted |
| evidence | the per-item check results and raw-file hashes listed below |
| rollback | move the file to the Trash. Limit: a candidate who has already read it cannot unread it |

Scope:
- run id;
- the boards checked;
- batch number and the parent proposal's fingerprint;
- memory version and memory sha256;
- the sha256 of filters/v1.1.json, of data/rohan-mehta.resume.json and of MANIFEST.sha256.

Each item will carry:
- key (system:board:id), URL, title, location;
- pay: the structured pay field if the board has one, and Claude's pay claim;
- filter score and the filter's reasons;
- the results and reasons of C1 to C5;
- Claude's claims with their quotes;
- the sha256 of the raw board list it came from, and of the raw lookup if there was one;
- the triage result.

Excluded: every posting that triage refused, deferred or escalated, with its reason. I will see what was left out, not only what was kept.

## 2. Expiry, and what it counts from

- The time basis will be the source, not the clock at proposal time. Every raw file in this project is named with the UTC stamp of the fetch, for example 20261207T015823Z-A-greenhouse-pinterest-a1.json. The earliest stamp among a batch's items is the batch's fetch time.
- A proposal will expire 48 hours after that fetch time. A replayed old list will therefore arrive already expired; it does not get a fresh clock.
- After the audit (2026-12-13): this holds only if the file names are honest. Drill stage 2 copied 18-day-old lists under a new name, and the gate could not tell; the proposal's scope says replay, and the predicate does not look at it (audit finding 2).
- An approval will expire 24 hours after my yes, and never later than its proposal's own expiry.
- The current time will be passed into the predicate as a parameter, so the tests can check one second before and one second after expiry.

## 3. The fingerprint

- The fingerprint will be the SHA-256 of the whole proposal in canonical form: `json.dumps(proposal, sort_keys=True, separators=(",", ":"), ensure_ascii=True)`, encoded as UTF-8.
- Everything in the JSON counts, not only the six fields. Scope, expiry, every item and every excluded entry are inside it.
- The proposal file will hold exactly those bytes and be named proposals/<fingerprint>.json. Running `shasum -a 256` on the file in my own Terminal will reproduce its name (my check MANUAL-01).
- The screen I review will be rendered from the same JSON. A test will check that every value in the JSON appears on that screen, so nothing is hashed that I did not see.

## 4. What happens when one posting changes

Suppose I approve batch 1 of a run, and later a posting in it changes its location from "New York, NY" to "Toronto" (the same id), or its pay range changes, or someone edits the batch's expires_at.

- The changed proposal will have a different fingerprint, because location, pay and expiry are all inside the hashed JSON.
- At release, the gate will find no approval for the new fingerprint. It will look up the approved snapshot of the same run and batch, compare the two, and return STALE with the changed JSON paths, for example `items[2].location` or `expires_at`.
- Nothing will be written. The changed batch has to go through review again.

This covers my tests 1 and 5 in PREDICTIONS.md section 4: a salary or location change invalidates my decision, and a changed expiry cannot extend an old approval. Plan step P7b will also show it against my real L1 approval, using a PLANTED edited copy.

## 5. Who may decide

config/approvers.json will list:

| Id | Kind | May |
|---|---|---|
| pavithra-p | person | approve, refuse, defer, revoke, pause |
| claude-code | agent | propose only |
| rohan-mehta | simulated person | nothing |

The list is a list, not authentication. Anyone who can edit the folder could add a name. Section 11 says what supports the claim that a person gave each yes.

## 6. The approval predicate

An approval will count for an item only if all of these are true at release time. It is checked at release, at the effect boundary, not only at review.

1. The decision record's choice for that item is exactly the string "approve". A truthy value, "yes", "no", or a missing choice is not an approval.
2. The record's approver is listed in config/approvers.json as kind person, with the right to approve (my test 3).
3. The fingerprint recomputed from the proposal file equals the fingerprint in the record.
4. The proposal's scope (run, boards, batch, memory version) matches the record's.
   After the audit (2026-12-13): review copies the proposal's scope into the decision, and the scope is part of the fingerprint, so this check adds nothing once the fingerprint matches. The filter, persona, memory and manifest hashes in the scope were recorded but never recomputed at release (audit finding 3). Changed the same day: release now recomputes them and refuses if any changed (PLAN.md A6). L2's release of batch 1 (22:35:59 UTC) was the first to use it, and it found no change (C26).
5. The current time is before the approval's expires_at.
6. The decision id is not in approvals/revocations.jsonl.
7. The decision has not been used. Use will be recorded by creating approvals/used/<decision id> with an exclusive create (`os.open` with O_CREAT | O_EXCL). If the file already exists, the release is refused. Because the marker is a file, it survives a restart.
8. config/PAUSE does not exist.

An approval stops counting when it expires, when I revoke it, when it has been used once, when anything in its proposal changes, or while the agent is paused.

Absence, silence, a timeout, or Claude's confidence will never count as approval.

## 7. Refuse, defer, escalate

Each will be a recorded outcome, not an error. Triage applies the first three rules before review, looking at the evidence against each posting first.

Refuse (no):
- C1 says the posting's own URL answered 404.
- I choose refuse in review. Example: ashby:ramp:4859cd5e-f2a9-44d7-81f7-8bfc0e62369f, "Software Engineer, iOS". It requires Swift and SwiftUI, which Rohan does not have, but the filter keeps it on skills listed only as nice to have (evaluation case R11). If it is on the L1 shortlist, I expect to refuse it.
- The independent check says closed at release (section 9).

Defer (not yet):
- The source's own country field disagrees with a US city in the location text. Example: lever:spotify:1ee5dcb7-a5fe-465b-91da-d42ebab374c8, "Security Engineer - Product Security". On Day 2 its country was CA, its main location Toronto, and its location list Toronto and New York, NY. Whether Rohan could work from New York is not clear from the source.
- The batch is over my attention budget (section 8).
- The independent check says uncertain.
- I choose defer in review. A deferred posting stays blocked until I review it again (my test 2).

Escalate (this needs someone else):
- The posting states a condition only the candidate can accept: required travel or office attendance, relocation, or a work-authorization, citizenship or sponsorship restriction.
- Example: ashby:ramp:b614563f-3ce6-4dca-b5ba-0e5a6c8bda27, "Software Engineer, Forward Deployed, AI Solutions", which asks for willingness to travel up to ~50% (evaluation case R08).
- Where the rule came from: in JS4 I decided that pinterest 7697137's office visits (1-2 times a quarter on Day 2) were Rohan's call. That posting itself does not fit Rohan (a machine learning role), so the evaluation set expects it skipped (case R09).
- The escalation goes to the candidate. Rohan is simulated, so no answer can exist. The escalation will stay open, owned by me, and the posting stays out of every release. The gate will not answer for him or impersonate an approver.
- A known effect: on Day 2, 116 of the 145 Pinterest postings carried an in-office collaboration sentence. A broad rule would escalate most Pinterest postings. The exact phrase list will be fixed and tested in P3. Boilerplate such as "not eligible for relocation assistance" will not trigger it. Its effect on L1 will be counted and reported. (After L1: the office rule escalated none of the 8 shortlisted postings; the one escalation was for travel, packet/gates.md.)

I wrote the defer and escalate rules after looking at the Day 2 data, and PLAN.md says so. The evaluation set marks which of its cases came from that data.

## 8. Attention budget

- One review covers at most 4 postings, at about 3 minutes each. My reason is in PREDICTIONS.md section 5.
- If triage leaves more than 4, the whole proposal is deferred and split into batches of 4, in score order. Each batch gets its own fingerprint and its own review.
- A batch I have not reviewed is never approved by time, silence or default. It waits.
- Batch 2 cannot use batch 1's yes: its fingerprint differs, so predicate check 3 fails. A test will show it, and so will L1 if it produces two batches.
- While review is pending nothing is released, the proposal's 48-hour clock keeps running, and an expired batch has to be rebuilt from a new run.

## 9. Release, in order

`python3 -m agent5 release proposals/<fingerprint>.json` will do these steps in order, and stop at the first failure:

1. Stop if config/PAUSE exists (PAUSED).
2. Read the file and recompute the fingerprint. Stop if it does not match the file name, or if the file is not in canonical form.
3. Find the decision record for that fingerprint and apply the predicate (section 6). Stop with STALE, EXPIRED, REFUSED or DEFERRED as it applies.
4. Run the independent check as a separate process on the approved items: `python3 -I independent/recheck_live.py`.
5. Create the use marker approvals/used/<decision id> with an exclusive create.
6. Write out/shortlist-<run>-b<k>.md from the approved JSON (approved items only, with the fingerprint in the file).
7. Read the file back and check that its fingerprint and items match.
8. Append one line to approvals/releases.jsonl.

Release is all or nothing for a batch. If the independent check says closed, changed or uncertain for any approved item, nothing is written (my test 4). The recovery is a new proposal without that item, with a new fingerprint and a new review.

## 10. The independent check

independent/recheck_live.py will use the standard library only. It imports nothing from agent, agent4 or agent5, and a test will scan its imports to prove it. It reads the proposal JSON and config/hosts.json, and makes fresh requests with no cache and nothing from memory.

What it asks:
- Greenhouse and Lever: the posting's own URL, which must answer 200 with the same id, title and location. As a second route, the posting must also be in a fresh board list.
- Ashby (ramp): list membership only, labelled list-only, because Ashby has no per-posting URL.

Its answers: open, closed (404 or not in the list), changed (open, but a different title or location) and uncertain (timeout, network error, another status, or the two routes disagree). Only open allows release. Uncertain blocks release without claiming the job closed.

Its independence is in time and code, not in source: it asks the same boards the agent asked.

## 11. The trust assumption

Claude Code runs commands in this folder. It could write a line into approvals/decisions.jsonl, or change config/approvers.json, and nothing in this design can prove a person typed it. What will support the claim that I gave each yes:
- I will run `python3 -m agent5 review` myself in my own Terminal app, not through Claude Code.
- The review asks me to type the first 12 characters of the fingerprint and records the seconds the batch was on screen.
- The decisions file goes into git only in a commit I approve.
- config/approvers.json is tracked in git, so any change to who may approve shows in a diff before it is committed.
- The register's never-list forbids Claude Code from writing a decision or a revocation. As committed (4b7fc119) this line said "writing approvals"; see REGISTER.md section 5 for why it was narrowed.

This is a trust assumption, not a lock.

## 12. Wrong versions the tests must catch

Following chapter 13, the tests will include broken copies of the gate. Each must make at least one test fail:
- a fingerprint over only the six fields (so a changed location or scope would slip through);
- "approved" checked as truthy (so the string "no" would approve);
- check-then-use that is not atomic (two releases racing could both pass);
- expiry ignored, or counted from the proposal time instead of the source fetch;
- approver kind not checked (so rohan-mehta or claude-code could approve).

After the build: all five are tests named test_wrong_version_* in tests/test_js5_gate.py. The last two were added on 2026-12-13, after a grading pass found them missing. Each states the wrong rule next to the real gate's answer; none runs a full broken copy of the gate. test_wrong_version_expiry_from_the_proposal_time builds the real expiry by hand, so it checks the gate's EXPIRED answer, not the code that computes the expiry (audit finding 2).

## 13. The evaluation set and the skip rate

The full set will be in evalset/ (plan step P2), with every expected result locked before it runs (P3b). It holds:
- real postings from my JS4 data that should be skipped, kept, deferred or escalated;
- two postings where my JS3 blind hand label disagrees with filter v1.1;
- PLANTED minimal pairs, such as 4+ against 5+ years and a seniority word, and an embedded instruction;
- at least one case I expect the agent to get wrong.

Each case names the component that must produce its result: filter, triage, my review or the independent check.

The skip rate will be the postings the filter skipped divided by the unique postings it evaluated on L1. It counts before the cap of 4 per watcher. Triage results and capacity deferrals will be counted separately. The small evaluation set will be reported case by case, not as a percentage.

## 14. What this gate does not do

- It does not authenticate me. The approver list is a list (section 11). A decision line edited by hand from refuse to approve passes the predicate (PLANTED, in memory, 2026-12-13: evidence/js5/two-gaps-planted.md).
- It does not judge whether a job is a good fit beyond the filter's rules and my review.
- It cannot confirm an Ashby posting except by its presence in the board list.
- It does not check pay at release time. Only the title, location and liveness are rechecked.
- On Ashby and Lever, the location recheck L1 and L2 ran dropped the country tag, so a change from US to Canada with the same city names was not caught (evidence/js5/two-gaps-planted.md). Fixed after L2 (PLAN.md A8): the board's country is now compared with the approved tag; tested offline only. Greenhouse compares the whole location text.
- In the code L1 and L2 ran, release read the proposal file more than once, did not look again at expiry, revocation or the pause file after the live check, and the scope recheck skipped a hash the proposal did not carry. All three are fixed after L2 (PLAN.md A8) and tested offline only (C28). Still open: a proposal's expiry is set from the time stamps in the raw file names.
- It does not answer escalations for the candidate. They stay open.
- It does not stop a person from reading a file once it is written. Rollback cannot undo that.
