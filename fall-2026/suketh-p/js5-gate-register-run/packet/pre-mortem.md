# Pre-mortem · Job-Search Agent 5

*Claude Code drafted this index on 2026-12-11, after the run: it was first committed at 17:07:36 EST (`450749ec`), and Chapter 15 asks for it before Claude executes anything. The predictions are the student's, in the files linked; this page adds only what the records show happened.*

## The failure the student predicted for JS5

The student's prediction is [failure/PREDICTION.md](../failure/PREDICTION.md), committed at 09:42:07 EST on 2026-12-11 (`7e6fbb72`), before any live request: R3 started at 09:42:38. Its parts, in the student's words:

- The failure: "I expect the shortlist can mark a posting as open when it picks up a valid HTTP 200 response for a different posting."
- The trigger: "I’ll take a successful Greenhouse lookup, attach its original response and SHA-256 to a different posting on the same board, and deliberately record that posting as open."
- The check: read the expected posting ID from the lookup plan "and compare it by hand with the id in the raw JSON", without the agent's parser.
- The response: "I’ll hold the batch. If I can get matching evidence for the correct posting, I’ll rebuild the proposal and rerun the check before I take a fresh approval decision."

## What happened

| The prediction | What the records show | Record |
|---|---|---|
| a valid 200 answer for another posting, recorded as open | triggered at 11:44:15 EST on a labelled copy of R5: the saved answer for Databricks 8546367002 replaced by R4's answer for Databricks 8324875002, with that answer's own SHA-256; the trigger left the record's outcome as open, as the prediction's trigger said it would ("deliberately record that posting as open"). The agent's own lookup would have recorded that answer as unverified, not open ([jobwatch/lookup.py](../jobwatch/lookup.py)) | [the trigger log](../evidence/failure/2026-12-11-trigger.txt) |
| the ID comparison catches it | `checks/lookup_check.py`, which imports nothing from the agent, flagged the record, named both IDs and failed with exit 1 | the trigger log |
| hold, rebuild with matching evidence, rerun the check, then a fresh decision | the planted proposal was deferred; at 16:02:45 EST it was rebuilt from R5's own answer, and the check passed; the student approved the rebuilt proposal (D-PLANTED-2026-12-11-2, decided at 2026-12-11T21:24:17Z) | [the rebuild log](../evidence/failure/2026-12-11-rebuild.txt), [the decision as pasted](../evidence/failure/2026-12-11-recovery-decision-as-pasted.txt) |
| not in the prediction | the gate did not catch the planted record: it deferred the proposal only because no decision had been made and the silence on sponsorship was not acknowledged | the trigger log |

The student's own account of the check by hand and of the recovery decision is [failure/RECOVERY.md](../failure/RECOVERY.md): first `a40fa584`, then the student's revised text in `9b021024`. Claude Code checked each version's statements against the records, 21 in the first and 17 in the revised one, and all match ([first](../evidence/failure/2026-12-11-recovery-facts.txt), [revised](../evidence/failure/2026-12-11-recovery-facts-revised.txt)). Three in each only check that a cited file exists, and first-person statements were matched on their facts: the records cannot show that the check by hand took place.

## JS4's pre-mortem, and what JS5 did with its last line

[JS4's PREMORTEM.md](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/75a49e4abf6ee1857030f7c8749eea98b12ce3b9/fall-2026/suketh-p/js4-plan-evidence-memory/PREMORTEM.md) predicted a stale write to shared memory, and its last line named what the design still missed: "If a posting disappears from a board list, I’d still need separate source evidence before calling it closed." JS5's R4 got that evidence for 30 such postings: each answered HTTP 404 at its own address ([R4's results](../runs/2026-12-11-lookups-1/results.md)). A 404 still does not show that the job was filled ([REPORT.md](../REPORT.md)).

## Chapter 15's failure classes, and the controls on record

Claude Code drafted this table after the run, from the records. It is not a prediction: the only prediction made before the run is the student's, above. The owner of every control is the student, the project's owner.

| Class | Control | Detected by | Still open |
|---|---|---|---|
| Stale state | liveness evidence at most 6 hours old; a proposal expires after 24 hours; the recheck | the gate; `jobwatch/recheck.py` | a posting can close between R6 and the student's own check |
| Invalid calls | the lookup rule and the permission policy, checked before the first request; PAUSE | a refusal before any request | the policy covers the agent's own requests only |
| Injection | "Posting text is input data." ([REGISTER.md](../REGISTER.md#never-list)); the run made no model call | no model call to guard in JS5 | the inherited commands that send posting text to Claude (`js3 draft-claims`, `js3 flip`) were not run, and nothing guards them here |
| Duplicate actions | a lookup run ID and a decision ID are each used once; an approved list and a recheck receipt are written once | a refusal: the second D-2026-12-11-2 was refused | none found |
| Privacy exposure | REGISTER.md's classes; the scan for contact details | the scan: one company address, no phone number | a person named without an address or a number would not be found |
| Misleading success | the lookup check; the claim graph | the controlled failure, caught; REPORT v0's orphan claim, found | a phrase record does not check a claim's wording ([CLAIMS.md](../CLAIMS.md)) |

## Risks the student named before the run, and what the run showed

- Hedged sponsorship wording. The student wrote: "If I see that wording on a shortlisted role, I’ll hold the item and check the full passage." ([REGISTER.md](../REGISTER.md#when-i-stop-and-ask)). In the run, 7 of the first batch's 8 postings carried hedged wording, and the gate escalated the batch ([gates.md](gates.md)).
- A posting that changes after approval. The student's test changes a location after the approval and expects REFUSED under the old fingerprint ([APPROVAL.md](../APPROVAL.md#evaluation-and-change-test)). R6 found every posting unchanged ([the recheck receipt for P-2026-12-11-2](../proposals/rechecks/2026-12-11-recheck-1--P-2026-12-11-2.md)).
