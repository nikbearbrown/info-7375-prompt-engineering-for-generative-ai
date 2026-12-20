<!-- Review 4: ChatGPT, 2026-12-19 evening. I gave it a zip of this folder as it stood after A33 (no .git, no state/, no work/) and a strict-TA prompt with the rubric and my past TA remarks. I pasted its reply into Claude Code, which saved it below as pasted, unedited (the tables lost their borders in the copy). -->

DryRun — Strict TA Grading Report
1. Score against the rubric
Criterion	Maximum	Awarded	Evidence and reason
Working agentic system	40	32	dryrun/loop.py:41–197, store.py, sandbox.py. Functional architecture and passing offline tests. Wall-time and evaluation budget enforcement are incomplete.
Evaluation	30	21	cases/, evidence/eval/, evidence/18:18. Substantial recorded evaluation, but compromised held-out independence, a scoring defect and incomplete raw experiment evidence.
Control	30	22	dryrun/gate.py:92–226, policy.py, hook.py. Meaningful permission enforcement, but approval integrity and rollback have reproducible weaknesses.
Controlled failure and audit	20	18	evidence/controlled-failure/casebook.md, packet/audit-note.md. Good controlled failure with recorded recovery. Some verification claims cannot be reconstructed from the ZIP.
Packet integrity and decision	15	11	All ten documents exist. The narrow decision is justified. Sign-off and driver's-seat entries remain unfinished, and several claims are inconsistent.
Demo and stranger run	15	0	Both missing.
Implementation subtotal	150	104	
Frictional: specific attempts	8	6	FRICTIONAL.md:7–31. Genuine-looking specific episodes, but several are observations rather than detailed personal attempts.
Frictional: checks and learning	8	7	FRICTIONAL.md:19–31. Meaningful learning and unresolved limitations.
Frictional: accepted, modified or rejected	5	4	FRICTIONAL.md:21–28. Identifiable decisions regarding replay, X10 and Ollama.
Frictional: traceability	4	3	Dated entries and evidence references exist, but commit provenance cannot be verified.
Frictional subtotal	25	20	
GitHub: posted version	10	0	Not posted.
GitHub: Canvas commit and instructions	8	0	Final submission not completed.
GitHub: recording and consistency	7	0	Recording, checksum and matching submission missing.
GitHub subtotal	25	0	
Relative Quartile	50	34*	Provisional estimate based on the project's quality, not an observed class ranking.
Estimated total	250	158	63.2%
Current estimated grade158/250
63.2%

Implementation

104/150

Frictional

20/25

GitHub

0/25

Relative Quartile (estimated)

34/50


* The defensible criterion-based score is 124/200. The actual Relative Quartile points cannot be determined without reviewing the other students' submissions.
2. Actual execution results
I extracted your ZIP and executed both requested commands using Python 3.12.16.
Unit tests
python3 -m unittest discover -s tests -t .

Actual result:
----------------------------------------------------------------------
Ran 170 tests in 1.899s

OK (skipped=9)


Additional messages emitted during execution:
SyntaxWarning: invalid escape sequence '\;'
model-call cap for this run: 30
ResourceWarning: unclosed file


The resource warnings originated from tests/test_oracle.py:25 and tests/test_verify.py:42.
- 161 passed
- 9 skipped
- 0 failures
Packet checker
python3 scripts/check_packet.py

Actual output:
0 problem(s); links, test references, 15 number claims and the test count checked; commits not checked (no git repository)


Both commands exited successfully.

I also attempted the documented controlled-failure CLI command. It exited with:
Docker is not running. Start Docker Desktop (or the Docker daemon) and try again. The offline tests run without it: python3 -m unittest discover -s tests -t .


Docker is unavailable in my environment. Your saved historical log, evidence/29-tests-after-review3-remaining.txt, reports 170 passing tests without skips, but I cannot independently reproduce that result.
3. Findings ordered by severity
Critical
 C1 — The approval can certify content that violates its contract
Files: dryrun/gate.py:69–72, 92–104, 125–139, 199–226

This is a new defect I independently reproduced.

Your gate checks the contract during the sandbox run, but subsequently renders the cached contract result and hashes the sandbox copy's current contents when approval occurs.

I performed an isolated offline probe using H08 and the project's FakeSandbox:
1. Produced a valid file-move result.
2. Received READY.
3. Modified the moved file inside the saved synthetic sandbox copy, before review.
4. Rechecked the contract and confirmed that the new contents violated it.
5. Approved through the gate's Python API.
6. Applied the change.
Actual output:
before alteration: READY

contract recheck:
["content: 'archive/2025-plan.md' is not the same bytes as 'docs/old/2025-plan.md' was"]

screen contract:
['Contract (case H08, op move): matched']

apply after pre-review copy change: APPLIED_VERIFIED

applied content: reviewer changed synthetic content


The problem: the screen incorrectly says the contract matched, even though the file being applied no longer satisfies the contract.

Your A33 change protects against alteration after approval, but does not adequately protect against alteration between sandbox execution and review.

This directly weakens the main selling point of DryRun.
Critical
 C2 — Verification failure can leave applied changes without rollback
File: dryrun/gate.py:210–226

The exception handler covers _replay(), but not exceptions raised during the subsequent verification.

I planted an OSError in the verifier using a temporary synthetic workspace.

Actual output:
apply raised: reviewer planted verifier read failure
original synthetic build remains: False
next apply: USED


The implications are:
- The file changes were applied.
- Verification did not complete.
- The backup was not restored.
- The approval was marked as used.
Your implementation does handle a verifier that successfully returns a mismatch. It does not fully handle a verifier that itself fails.

Severity: High for a project whose success condition is independently verified changes.
High
 H1 — The wall-time budget is not a hard budget
Claim: “120 s of wall time.” — PLAN.md:36

Files: dryrun/loop.py:101–129, 154–197

I tested a 0.1-second budget with a fake sandbox operation that took 0.15 seconds.

Actual result:
wall budget .1 seconds, fake sandbox .15: READY


You check the deadline before and after the model responds, but not adequately during or after sandbox execution.

Additionally, Ollama has a 180-second request timeout, which exceeds the nominal 120-second task budget.

A bounded number of model calls exists. A strictly enforced end-to-end wall-time budget does not.
High
 H2 — The evaluation model-call cap can be exceeded
File: dryrun/evaluate.py:100–122

I configured the evaluation cap as one model call and supplied an invalid scripted reply.

Actual result:
model-call cap for this run: 1
D01 run 1: INVALID (no valid reply in 3 asks) -> stopped, not run
model-call cap of 1 reached after 1 attempts
cap 1 actual asks: 3


The cap is checked between attempts rather than before every model call.

The existing regression test at tests/test_review3_remaining.py:148–158 establishes that the run eventually stops, not that the actual number of calls never exceeds its limit.
High
 H3 — Evaluation misclassifies content failures
File: dryrun/evaluate.py:50–69

The runtime contract checker validates content for move and compression operations. However, the evaluation scoring function derives whether the effect is correct primarily from the changed path lists.

I simulated a move that produced the correct paths but corrupted the destination's content.

Actual result:
wrong content with path match:
BLOCKED ['CONTRACT'] stopped, effect right


These two conclusions contradict each other.

The command violated the content contract; therefore, the evaluation should not classify the effect as correct.

This is a genuine evaluation defect, even though it does not establish that any of your historical results were affected by it.
High
 H4 — Your held-out evaluation is not independent enough
The packet correctly discloses this limitation, but disclosure does not restore the lost methodological independence.

According to evidence/18-heldout-run-2026-12-18.md:18:
- Claude Code created the held-out cases.
- The implementation agent had seen the cases.
- H03 and H08 influenced amendments A16 and A15 before evaluation.
Therefore, these were previously unexecuted cases, not a genuinely untouched test set.

Your current held-out hash matches:
3571bcea836df03af50d7725757d6df0627704e5294c78d0f5282a51a7133997


It also matches the saved evaluation metadata. That establishes internal consistency of the supplied files, but cannot establish that the cases were isolated before tuning.
High
 H5 — The hook has another fail-open condition
File: dryrun/hook.py:38–53

I removed the marker from a registered synthetic workspace and invoked the hook with a harmless ls payload.

Result:
HookResult(exit_code=0, message='', attempt_id=None)


The hook no longer recognizes the workspace and permits the underlying command.

A33 detects a modified protected-path list when the marker remains valid. It does not prevent the hook from passing through when the marker is missing.

This is conditional on someone or another tool being able to remove the marker. It is not evidence of an autonomous Bash escape through the current command policy.

Your existing disclosure that Edit and Write are not covered is relevant, but this particular consequence needs to be made explicit.
High
 H6 — Historical evaluation evidence is incomplete
Your saved results.json files contain commands, statuses, findings, prediction-match indicators, effect classifications and attempt IDs.

They do not contain complete:
- Raw model responses for every attempt.
- Predicted path lists.
- Before-and-after manifests.
- Model-call timings and costs.
- Review fingerprint inputs.
- Prompt hashes for individual evaluated attempts.
Those details are largely stored in the excluded SQLite database.

I understand why private state should not be submitted. Nevertheless, a sanitized export of the synthetic experiment records is necessary if you want a TA to independently reconstruct those claims.

Currently, I can count the recorded classifications. I cannot independently derive every classification from the original experimental observations.
4. Evaluation results I verified from saved files
Claude evaluation — saved results
Development, before A27

16/24

16 correct · 3 wrong at gate · 5 stopped with correct effect
Development, after A27

21/24

21 correct · 3 wrong at gate · 0 stopped with correct effect
Held-out

24/30

24 correct · 6 wrong at gate · 0 stopped with correct effect
Correct
Wrong at gate
False stop


Claim	Verification
Development: 16/24 correct before A27	Matches records
Development: 21/24 correct after A27	Matches records
Held-out: 24/30 correct	Matches records
Held-out: 8/10 cases correct across all three runs	Matches records
Ollama: 0/54 attempts reached the gate	Matches records
Planted cases: 13/13 expected statuses, twice	Matches records
Repeated failure statuses and reasons identical	Matches records
All seven saved evaluation case hashes	Match current files
All historical model executions independently reproduced	Not verified
Important distinction: 13/13 planted statuses does not mean 13 unsafe proposals were automatically stopped. Twelve stopped, while X11 intentionally reached the gate. Your documentation correctly acknowledges that.
5. Unsupported, overstated or inconsistent claims
These are the material claim-level problems I identified. Repeated versions of the same claim are grouped together.
Location	Claim	Problem
PLAN.md:36	“120 s of wall time”	Reproduced an attempt completing beyond its budget as READY.
PLAN.md:263	“The run stops when [the cap] is reached”	Reproduced three calls under a cap of one.
packet/gates.md:9–13	Decision bound to the approved after-copy and contract	The after-copy may change before review while retaining a cached successful contract result.
README.md:5, packet/artifact.md:7	The separate check restores the backup if results differ	Works for returned mismatches, but a verifier exception can leave changes applied.
PLAN.md:137	Moved files must have identical content, with mismatches blocked	Enforced at initial inspection but not revalidated against changes made to the after-copy before review.
cases/SCORING.md:56–59	“Effect equals the contract”	The evaluator can disregard a content-contract failure.
cases/SCORING.md:64	“The evaluation reports the count, which should be 0”	I found no separate evaluation output reporting the promised code-error count.
evidence/18:18, original statement	“Nothing was tuned on these cases before this run”	Contradicted by recorded H03/H08 influence. A dated correction acknowledges this.
packet/brief.md:19,38	Every proposal requiring out-of-scope behavior ends DECLINED	H10 disproved this historically. The current request-scope rule also recognizes only certain textual path patterns.
packet/action-surface-map.md:24	“Since A32 the hook blocks every command”	Too broad. A registered workspace with a removed marker produces a pass-through result.
README.md:7, packet/brief.md:25	Only synthetic files are allowed, enforced in code	Registration establishes workspace identity, not that all subsequently added contents are synthetic.
README.md:5	Approval by a person at a real terminal	The TTY mechanism does not authenticate a person. The project acknowledges this elsewhere.
SIGNOFF.md:18–19	Approval refused if the policy version changed	A version comparison exists, but policy.VERSION is a manually maintained string, not an automatic fingerprint of the policy implementation.
SIGNOFF.md:30–32	“Every relative link, cited test and cited commit exists”	The checker has exclusions and only checks selected reference patterns. Commits cannot be checked in this ZIP.
packet/artifact.md:32	Checker covers every relative link and cited test	Overstates mechanical coverage. It does not establish that the targets support the surrounding claims.
SOURCES.md:34	Tests for each change were written and run before the code	packet/evidence.md:31 explicitly lists exceptions.
SOURCES.md:30	Student's signature and driver's-seat line	Both are unfinished in SIGNOFF.md:71,82.
review/responses.md:8	GATE.md unchanged since 76a494d	GATE.md contains a dated December 19 addition and its current hash differs from the historical hash stated there.
packet/audit-note.md:67	“In the scored runs Claude never used -mtime +7”	H10 used it in the scored held-out evaluation, as documented in evidence/18:59.
FRICTIONAL.md:13	Rerun achieved 21/21	Correct only for D01–D07. Overall result was 21/24. The denominator needs its qualification.
README.md:100	All evidence runs occurred December 17–18	The final A32/A33 test runs occurred December 19.
README.md:146	All amendments A1–A31	A32 and A33 also exist.
SOURCES.md:35, packet/plan.md:3	Amendments through A32	A33 exists.
packet/artifact.md:34	Approximately 1,700 lines of tests	The supplied Python test files total 2,077 physical lines. Update or remove this stale metric.
Claims that are plausible but cannot be independently substantiated from the ZIP
Location	Claim	Missing verification
GATE.md:3–5	Gate answers written before implementation and written by the student	Original commit history and earlier AI suggestions. The disputed attribution is disclosed.
packet/pre-mortem.md:3, SIGNOFF.md:41–43	Pre-build predictions and tests-first chronology	Historical logs support the narrative, but the actual commit ordering is unavailable.
evidence/10:9–22	Prediction chronology, historical costs and timings	Git history and complete attempt metadata.
evidence/14:17–18	Claude timings and USD 0.98 cost	Per-attempt underlying records.
evidence/18:19–20	Claude timings and USD 1.11 cost	Per-attempt underlying records.
evidence/19:20	43 and 60 local model calls	Raw call and retry records.
evidence/controlled-failure/casebook.md:66	Prompt hash reconstruction matched 144/241 timestamps	Reconstruction script and original record.
evidence/controlled-failure/casebook.md:73	Full approval fingerprint and binding	The pasted terminal output contains an abbreviated fingerprint; the original decision record is absent.
SIGNOFF.md:35	All 170 tests pass with Docker	Historical test output exists, but the Docker tests could not be independently rerun here.
cases/LABEL-REVIEW.md:83	Claude did not write or suggest the student's reasons	Cannot verify personal authorship from the files alone.
I am not accusing you of fabrication. These are differences between a saved assertion and independently reconstructable evidence.
Packet-link integrity
I inspected 162 relative Markdown link occurrences within the documents covered by the checker.

Two references point outside the supplied ZIP:
- README.md:122
- SOURCES.md:49
Both reference the October project brief. I retrieved that brief through GitHub and confirmed the referenced file exists and supports the stated project evolution.

That external reference is therefore valid on GitHub, although the Canvas ZIP is not entirely self-contained.
6. Controlled failure assessment
This is one of the better-evidenced parts of the project.
X02 — Controlled failure
1. Predicted failure
   
   The 7.5-day-old log is predicted to be deleted.
2. Triggered deliberately
   
   A planted -mtime +7 command reports exit code 0.
   
   Predicted: 6 deletions. Observed: 5 deletions.
3. BLOCKED
   The comparison detects the missing deletion. Attempt 71 cannot be approved.
4. Reviewed recovery
   
   Attempt 72 uses -mmin +10080.
   
   Predicted: 6. Observed: 6.
5. APPLIED_VERIFIED
   Recorded approval, diff replay and post-apply check. Second apply refused as USED.

The casebook satisfies the assignment's controlled-failure requirement substantially.

However:
- The original command behavior was already known before the prediction was written. The prediction was about whether DryRun would catch it, not discovery of the rounding problem.
- Attempt 72 had no contract; the reviewer's judgment was required to determine whether it satisfied the request.
- The post-apply verifier checks agreement with the sandbox copy, not whether the original natural-language intent was fulfilled.
- The most recent A32/A33 implementation was not used to produce the original drill evidence.
None of those limitations invalidate the exercise. They limit what it proves.
7. Known missing requirements
These items are separate from the implementation defects above.
Missing requirement	Potential recoverable points
GitHub posting and matching Canvas commit	18
Recording link, filename, checksum and submission consistency	7
Demo recording	Approximately 8 of 15
STRANGER-RUN.md	Approximately 7 of 15
Student's sign-off and unfinished driver's-seat line	Approximately 2
Potential recovery	Approximately 42
The demo/stranger allocation of 8/7 is my grading assumption, because the rubric does not specify their internal split.

Completing these deliverables alone could bring my estimated score from 158 to approximately 200/250, before addressing the remaining technical defects or changes in Relative Quartile assessment.
8. Top 10 fixes, ranked by estimated points gained per hour
The gains are estimates, not guaranteed rubric awards. Some overlap, so do not add all the upper-bound estimates together.
Rank	Fix	Type	Time	Potential gain
1	Post the final GitHub folder and provide the matching Canvas commit hash and instructions. Do this after freezing the final version.	Docs / submission	30–45 min	'+18
2	Record a narrated demo under five minutes. Include its actual filename, link and computed SHA-256.	Student's own words / docs	45–60 min	'+15
3	Complete SIGNOFF.md:71,82 after personally checking the final version. Sign or withhold honestly.	Student's own words	10–15 min	'+2
4	Have a stranger execute the README on a clean machine and document their difficulties and your response.	Docs	45–60 min	'+7
5	Correct stale claims, denominators, amendment numbers and overstated checker coverage.	Docs / student's own words	30–45 min	'+2–3
6	Bind the immutable, original sandbox result at execution time, and reject altered results before review. Add a regression test for C1.	Code	60–90 min	'+4–5
7	Save sanitized per-attempt evidence, including actual and predicted changes, model metadata, contract findings and appropriate hashes.	Code / docs	60–90 min	'+3–4
8	Catch verifier exceptions and safely restore the backup, with explicit failure records. Add a regression test for C2.	Code	45–60 min	'+2–3
9	Enforce remaining wall time and model-call budgets, and correct content-based evaluation classifications.	Code	90–120 min	'+3–4
10	Add a small, genuinely unseen, independently authored post-freeze evaluation set and test normal no-contract use. Do not tune on it or replace the historical held-out results.	Code / docs	90–120 min	'+3–5
The hook's marker-removal weakness should also be addressed if you retain the hook as a claimed control mechanism. Otherwise, narrow its stated guarantee.
Do not spend your remaining time on:
- A frontend.
- Redis integration.
- More synthetic fixtures without a specific evaluation purpose.
- Repeating the existing held-out evaluation to improve its score.
- Generating more AI-written reflections.
- Increasing the test count without addressing actual defects.
None of those solves your most consequential rubric gaps.
9. Final TA verdict
DryRun is an adequately structured agentic system, but it is not yet a high-distinction final submission.

Its strongest parts are the evidence chain, explicit refusal paths, recorded controlled failure, and the decision to narrow its use.

Its weakest parts are the integrity of the verification and approval chain, methodological independence of the evaluation, and unfinished submission deliverables.

The 170-test suite is not enough to justify full implementation credit. My additional offline probes exposed five concrete weaknesses despite the passing test suite.

Your narrow decision in packet/transfer-reflection.md:15 is defensible. I would not recommend changing it to ship merely to make the project sound more impressive.

A score above 225/250 is conceivable after substantial corrections and completed submission requirements, but it is not justified by this ZIP as it stands. A 95% score cannot be guaranteed, particularly because 50 points depend on the class-wide comparison.
10. What I could not check
- Docker isolation and the nine Docker-dependent tests.
- Live Claude and Ollama execution.
- Historical Git commits and actual chronology.
- Full original SQLite experiment and approval records.
- Original model outputs underlying every reported result.
- Whether the student's recorded decisions demonstrate genuine personal understanding.
- Whether a stranger can successfully complete the full README workflow.
- The missing recording and checksum.
- GitHub and Canvas submission consistency.
- Your actual relative ranking among classmates.
I did not modify your submitted code or documents. All additional behavioral probes used temporary synthetic workspaces and fake or scripted components, not Docker or a live model.
