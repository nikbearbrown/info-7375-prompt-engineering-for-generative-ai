Outside review of the job-search agent at commit c6129b2 (folder review-c6129b2)

I worked read-only. I did not open packet/audit-note.md. I ran the test suite and `tools/check_approval.py --all`. I also ran three in-memory experiments that wrote nothing (`python3 -B -I`). Each one either imported the checker and swapped in different file contents, or called `job_agent.filter.judge` directly. `git status` was clean before and after.

## Findings, most serious first

**1. Several pieces the brief requires are missing at this commit (high)**
- **What is wrong:**
  - There is no JS5 sign-off block ("Signed or withheld").
  - There is no decision (ship, narrow, defer or stop).
  - There is no answer to "one task to hand over / one to keep practicing".
  - There is no claim-to-evidence graph that marks unsupported claims and shows an orphan claim that was removed.
  - There is no JS5 README (language, commands, what ran), no JS5 SOURCES.md and no JS5 FRICTIONAL.md.
- **Evidence:**
  - packet/transfer-reflection.md lines 9, 25, 31 and 36 each say "Waiting for me".
  - Commit 58563b0's message says the "prediction, verdicts, Gap Account, decision and sign-off [are] left for him".
  - `grep -rli orphan` finds nothing. "claim-to-evidence" appears only as a to-do in packet/plan.md line 29.
  - packet/evidence.md's table of the brief's success conditions (lines 60-70) is the closest thing to a graph. It has no "unsupported" marks and no removed orphan.
  - README.md line 1 is "Job-Search Agent 4…", with a JS4 brief map and "458 tests". SOURCES.md line 6 covers JS4 only, so Claude's JS5 work is not credited there: the red-team subagent, the checker helper, the packet drafts and the eval kit. FRICTIONAL.md is "Job-Search Agent 4" and has no entries dated 12/06 to 12/09.
- **Seriousness:** high. These pieces carry the claim-to-evidence graph (12), decision (6), sign-off (6) and Frictional (10) points, plus part of GitHub posting.

**2. The recovery from the controlled failure is weaker than it says (medium-high)**
- **What is wrong:** CONTROLLED-FAILURE.md line 129 and APPROVAL.md rule 1 (1.2) say that running the independent checker before anyone works the queue "closes the window in practice". But the checker trusts decision.json, which is unprotected: the confirmation code is the first 8 characters of a fingerprint stored in the same folder. Someone who edits the decision as well as the queue passes every check. tools/controlled_failure.py line 11 calls the queue-only edit what "a careful forger would" do, but a careful forger would change the decision too. Nothing in code makes anyone run the checker before working the queue.
- **Evidence:** in memory, I changed the deferred Palantir outcome to "approve" in decision.json and added that posting to queue.v1.json in proposal order. Result: "PASS 2 decision … 5 approve … PASS 5 queue … 5 approved posting(s) queued as bound … Overall: 6 passed, 0 failed … Exit 0." APPROVAL.md Section 9 does disclaim "protection against someone editing files on this laptop", but the recovery text presents the rule as closing exactly that window.
- **Seriousness:** medium-high.

**3. The measured review time contradicts "read in full", and the replanning trigger was not acted on (medium)**
- **What is wrong:** the review took 3 min 58 s for 4,920 words, 3,304 of them unique. That is about 830 words a minute against rule 5's "reading each one in full" and its 25-minute estimate. packet/plan.md lists "review time far from 25 minutes → rule 5 revised in a new APPROVAL.md version" as a replanning trigger. APPROVAL 1.2's changelog says "No other rule … changed", and rule 5 still reads "an estimate until … measured on live day 1".
- **Evidence:**
  - js5/LIVE-DAY-1.md lines 19-22 ("I read them fully").
  - review.json: 22:03:30Z. decision.json: 22:07:28Z.
  - APPROVAL.md rule 5 and its changelog.
- **Seriousness:** medium. The record admits that the clock shows time, not reading, but the conflict and the skipped trigger are not addressed.

**4. The packet contradicts itself on the tricks (medium-low)**
- **What is wrong:** the frozen result says Trick B fooled the agent and Trick A did not. The transfer reflection says both fooled it. "Both" rests on a modified Trick A (an address added after the reveal) that is not in the frozen result.
- **Evidence:**
  - packet/evidence.md line 17 and RESULTS.md lines 52-53: one trick.
  - packet/transfer-reflection.md line 17 ("fooled by both my tricks") and line 32: both.
  - AFTER-REVEAL.md lines 27-34 explains the modified trick but saves no command output for it. I reproduced it: as frozen, the trick is "rejected R2". With the address it is "kept 50", and the cutoff is 50.
- **Seriousness:** medium-low. Separately, AFTER-REVEAL finding 2 (R2 reads a bare US city as abroad) is a real filter bug left open. I did not check whether it affects Greenhouse postings, which carry no address facts.

**5. The brief's "unacceptable" outcome can happen by design, and "did not happen" rests on a check with no saved output (medium)**
- **What is wrong:** brief.md says it is unacceptable if a posting reaches the queue "that changed or disappeared after my yes, and no check says so". Known gap 1 (a queued posting is never checked again, kept on 12/07) allows exactly that after a use. The independent checker compares only with the fetch made at use. The day-2 evidence that the queued postings were unchanged is "a one-off comparison … by Claude Code", and its output is not saved.
- **Evidence:** packet/brief.md, unacceptable list; APPROVAL.md Section 9 known gap 1; js5/LIVE-DAY-2.md line 10; packet/evidence.md line 68.
- **What I confirmed:** from runs/2026-12-09T071253.367729Z-W1, all 4 queued postings are present with the same title, description and URL. The claim is true, but there is no record of the check behind it.
- **Seriousness:** medium.

**6. Live day 2 showed almost nothing live (low-medium)**
- **What is wrong:**
  - Day 2 ran about 9 hours after day 1, at 2:12 AM ET. The yes had been used about 2 minutes after the decision, so no live refusal, expiry or cancellation could happen.
  - Plan step 6 asks for the independent check again on day 2. The only day-2 checker runs were inside the controlled failure's temporary copy.
- **Evidence:** js5/LIVE-DAY-2.md lines 21-25. evidence.md line 65 honestly marks this "partly".
- **Seriousness:** low-medium.

**7. The skip-rate framing flatters the agent (low-medium)**
- **What is wrong:**
  - 13 of the 20 cards were drawn from skip kinds, so a skip rate near 60% follows from how the set was built.
  - The 2 "dead" skips are hard-coded by card kind, not decided by the filter.
  - Among what the agent kept (8 cards), 3 are labeled skip (07, 15, 19), about 38%. 2 of the 7 keeps (08, 12) were wrongly skipped.
- **Evidence:** tools/score_eval.py lines 101-103 (`if card["kind"] == "dead": return {"agent": "skip"…}`); RESULTS.md lines 7-11; sealed/kinds.json.
- **Seriousness:** low-medium. The counts are reported, so this is a framing problem, not a hidden one.

**8. REGISTER.md's deferral case cites rules that say something else (low-medium)**
- **What is wrong:** the register says a remote posting with no country "is escalated, never approved (APPROVAL.md rule 6; my Trick B in rule 8)". But rule 6's escalate example is export control, and rule 8 labels Trick B "skip", not escalate. The eval label for card 07 is also skip ("should not reach me"). So the register says escalate at review, while the other records say skip before review.
- **Evidence:** REGISTER.md lines 119-121; APPROVAL.md rule 6 and rule 8; LABELS.md line 14.
- **Seriousness:** low-medium.

**9. The claim that the checker's author never read the gate is unrecorded (low-medium)**
- **What is wrong:** gates.md says the checker was "written … by a helper that never read the gate's code", and evidence.md line 34 says the same. Unlike the red-team attack, there is no saved prompt, transcript or list of the 37 questions. The attack README says the checker was written by another subagent in the same repo at the same time, with the gate's code present.
- **Evidence:** packet/gates.md line 28; js5/attack/…/README.md; there is no checker prompt file.
- **Seriousness:** low-medium. "Imports nothing from job_agent" is true: I checked the imports on lines 52-66.

**10. The boards' terms of use were never checked (low-medium)**
- **What is wrong:** the brief requires respecting each site's terms of use. brief.md and pre-mortem.md say they were not checked. This is disclosed, but the requirement is still unmet.
- **Seriousness:** low-medium.

**11. Small inconsistencies (low)**
- packet/gates.md says the gate is "APPROVAL.md v1.1"; the live version is 1.2.
- js5/eval/…/README.md says 3 dead cards and its table adds up to 21. kinds.json "sizes" says dead: 3, but only 2 dead cards exist.
- pre-mortem.md says "The audit note will show what actually happened" for the controlled failure, but that is in CONTROLLED-FAILURE.md.
- The controlled failure ran in a temporary copy instead of plan step 7's `runs/demos/`. This is disclosed.

**12. "179 planted mistakes" is cited as gate testing, but most are not about the gate (low)**
- **What is wrong:** gates.md's "Tested by" line lists 179 planted mistakes as evidence for the gate. The run covers every layer: the JS2 and JS3 filter, the Claude CLI, MCP, the register and so on. About 27 are labeled "JS5 red team", plus the 12 APPROVAL wrong versions and some "JS5 extra".
- **Evidence:** js5/MUTANTS-2026-12-08.md.
- **Seriousness:** low. All 179 were caught, and the gate code has not changed since the run's commit 19340f8: `git log 19340f8..c6129b2 -- job_agent/` is empty.

**13. The privacy scan failed for about 9 hours, and the live-day record says nothing about it (low)**
- **What is wrong:** commit 11cd57a says the privacy scan failed from live day 1's commit until it was fixed by widening the allow-list ("308 hits"). LIVE-DAY-1.md does not mention a failing suite during the run.
- **Seriousness:** low.

**14. Jane's profile carries a fact about the author (low)**
- **What is wrong:** persona/jane-doe.json's `_comment` publishes the author's own F-1, non-U.S.-person and needs-H-1B status, but REGISTER.md labels the file "synthetic". Strictly, that comment is personal.
- **Seriousness:** low.

## Checked and found sound
- **Tests:** `python3 -m unittest discover -s tests -t .` ran 770 tests in 81 s, OK, 1 skipped, matching evidence.md line 11.
- **Checker:** `tools/check_approval.py --all` gives "6 passed, 0 failed, 1 informational … Exit 0", matching independent-check.txt.
- **Live day 1 records agree with each other:** proposal, review.json, decision.json, closed.json and queue-written.json share fingerprint 769922e0…. The decision expires exactly 24 h later. The use came before expiry. The queue holds exactly the 4 approved postings, and the deferred one is absent.
- **Times:** run ids, record times and ET conversions agree with LIVE-DAY-1/2 and the commit times. Labels were committed at 16:48, the prediction at 16:50 and the pre-run documents at 16:56. The live run commit (17:10) and the scorer (17:15) came after them.
- **Sealed kinds:** the SHA-256 of sealed/kinds.json matches the hash published in the eval README.
- **Eval numbers:** RESULTS.md's agreement counts (15 of 20: 5 keep, 10 skip) are right. The RESULTS.md diff since fd7d9af is one wording line.
- **The two after-the-fact checks reproduce:** AFTER-REVEAL's Trick A result and LIVE-DAY-2's unchanged queued postings.
- **Hosts:** the gate's fresh-fetch meta shows api.lever.co and the Ashby URL. The 12/08-09 run traces name only the three allowed hosts.
- **No local paths:** no /Users paths or personal emails in tracked files outside the saved board answers.
- **APPROVAL.md history:** Section 1 is unchanged from 1.0 to 1.1, as its changelog says.
- **Red-team record:** the prompt, the report and both reruns exist. The README's table matches the report's findings.
- **Honest limits:** evidence.md marks success condition 2 "partly", and the checker's docstring states its own limits.

## What a reviewer like me could not check
From the repository alone I cannot check:
- **Who wrote what:** that the quoted words, approvals ("Yes, commit", "C: both") and labels really came from Aravind and when. They are recorded only as text and in commit times he controls.
- **Order of work:** that the sealed kinds were not opened before labeling (the file sat unencrypted in the repo from 12/06). That his own gate test was written before he read the gate's code. That the checker's author never read the gate.
- **Reading:** whether he actually read the postings.
- **The live boards:** whether they returned what was saved. The gzips carry SHA-256s but no outside timestamp.
- **Outside the repo:** what the private folder, the daily digest, Claude Code's transcripts and Anthropic's retention hold, and whether any deletion in the register ever happened (almost every row is "listed").
- **Posting to the course:** whether the course GitHub folder and the Canvas zip match this commit.
- **The audit note:** whether audit-note.md section 5, which transfer-reflection.md line 21 links to, says what the link claims. I was told not to open it.
- **Terms of use:** whether each board's terms allow this reading. That needs the network.

Every finding above comes from files or commands in the folder. Where I reproduced a claim myself (items 2, 4 and 5), I said so.