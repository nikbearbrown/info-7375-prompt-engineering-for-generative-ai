# Claim-to-evidence graph

Produced by `python3 -m graph.check_claims`. For each claim the checker opens every file the claim names and looks for the exact string the claim says is there. A link is a claim, so nothing here is taken on the strength of a path existing.

- claims: **18**
- supported: **17**
- **orphans: 1** — C8
- judgements that evidence cannot support (`stated-by-me`): **2** — C16, C17

## What "supported" means here

A claim is 'supported' when every file it names contains every string it says is there. For behavioural claims that now includes a line from reports/pytest.txt, which is captured output from a real run, so 'supported' means the named test passed and not merely that a function with that name exists. It still does not mean the checker ran anything itself: reports/pytest.txt is a file like any other, and a reviewer who wants more than my word for it has to run pytest. Review finding 14, 2026-12-13.

| id | kind | claim | evidence | status |
|---|---|---|---|---|
| C1 | `measured` | The four postings JS4 shortlisted all carry empty gate evidence, so the location gate cited nothing for any of them. | 3 file(s) | supported |
| C2 | `measured` | Two of the four shortlisted postings are in Stockholm and London, which no phrase in the persona's locations_ok matches. | 4 file(s) | supported |
| C3 | `measured` | The location gate is never reached for a posting whose job family fails G3, because the inherited rule short-circuits and JS3's amendment A1 overrides | 6 file(s) | supported |
| C4 | `measured` | The evaluation set skipped 4 of 7 cases, a skip rate of 57%. | 2 file(s) | supported |
| C5 | `measured` | A posting that states plainly it cannot provide visa sponsorship was scored and proposed, against my own prediction that it would be skipped. | 4 file(s) | supported |
| C6 | `measured` | Two of three postings written to fool the filter got through, and one of them scored 10 with its Berlin location never examined. | 3 file(s) | supported |
| C7 | `measured` | My prediction about F1 was wrong: the unlabelled senior role was stopped by the score threshold, not by any gate. | 2 file(s) | supported |
| C8 | `measured` | The controlled failure was predicted before any gate code existed, and the predicted behaviour holds: P4 passes, P5 fails, the gate refuses with R-BYT | 4 file(s) | **ORPHAN** |
| C9 | `measured` | The fingerprint's field list deliberately omits location, at v1.0 and still at v1.1 after amendment A1, and a test pins that gap so it cannot be close | 3 file(s) | supported |
| C10 | `measured` | A proposal field in neither the fingerprint's field list nor its not-fingerprinted list makes canonicalisation refuse, so a new field cannot silently  | 4 file(s) | supported |
| C11 | `measured` | The gate has four distinct outcomes with four exit codes, and a deferral whose recheck_after has passed still does not become an approval. | 4 file(s) | supported |
| C12 | `measured` | An approval is single-use: the same approval_id is refused with R-REPLAY the second time, and a refusal in the log does not spend it. | 4 file(s) | supported |
| C13 | `measured` | The attention budget of ten items is enforced in the review sheet, where attention is spent, with the remainder written as `unreviewed`; P8 refuses an | 5 file(s) | supported |
| C14 | `measured` | The captured corpus contains exactly one genuine work-authorization restriction and one false positive, and both are gated on the title so neither bod | 3 file(s) | supported |
| C15 | `measured` | 23 of the 163 postings live on 2026-10-31 were gone by 2026-11-11. | 2 file(s) | supported |
| C16 | `stated-by-me` | The gate cannot authenticate its approver: it checks that a name on the allow-list was typed, not who typed it. | 2 file(s) | supported |
| C17 | `stated-by-me` | Nothing in this folder can apply, email, message or log in, because no such code exists. | 1 file(s) | supported |
| C18 | `measured` | JS4's run of the same pipeline produced 3,210 claims over 452 postings and 6 checks. | 1 file(s) | supported |

## Orphans in detail

### C8 — The controlled failure was predicted before any gate code existed, and the predicted behaviour holds: P4 passes, P5 fails, the gate refuses with R-BYTES. Until reports/controlled-failure.md exists this is shown by a test over a constructed proposal, not by the supervised run.

- ok `failure/PREDICTION.md` — looking for `Predicted gate output: refusal with code `R-BYTES`` — found
- ok `tests/test_gate.py` — looking for `test_the_controlled_failure_a_location_change_passes_p4_and_fails_p5` — found
- **FAILED** `reports/controlled-failure.md` — looking for `R-BYTES` — file does not exist
- ok `reports/pytest.txt` — looking for `tests/test_gate.py::test_the_controlled_failure_a_location_change_passes_p4_and_fails_p5 P` — found


## Claims removed

A claim the checker could not support and that was taken out rather than softened. It is recorded here, not deleted, because a graph with no memory of what it rejected cannot show that it rejects anything.

### C19 (removed 2026-12-13) — "Because every proposal has to pass the gate, no posting outside the persona's locations can reach a reviewer."

- **why it went:** The checker found no evidence for it and there is none to find. approval/gate.py contains no location check and no test asserts one, because the gate's job is to bind an approval to a proposal, not to judge the proposal's contents. APPROVAL.md section 7 already said so in the commit before any gate code existed. Removed rather than rewritten, and never asserted in any document, because the honest version of this sentence is the opposite of what it says: the gate is exactly the thing that does NOT stop a Stockholm posting reaching a reviewer, which is why the decision is to narrow the proposal rather than to trust the gate.
- **what replaced it:** Nothing. There is no weaker version of this claim that is both true and worth making.


## The judgements, and why they are marked

- **C16**: The gate cannot authenticate its approver: it checks that a name on the allow-list was typed, not who typed it.
  - Marked stated-by-me on purpose. The code shows the check is a string comparison; that it is therefore not authentication is my reading of what the check means, and no test can establish it.
- **C17**: Nothing in this folder can apply, email, message or log in, because no such code exists.
  - The absence of code is not a control. Marked stated-by-me rather than measured because a grep that finds nothing proves nothing about what a future commit may add.

