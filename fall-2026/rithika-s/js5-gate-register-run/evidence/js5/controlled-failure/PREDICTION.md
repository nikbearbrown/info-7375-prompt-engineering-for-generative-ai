# Controlled failure: prediction (committed before the trigger)

Drafted by Claude from APPROVAL.md on 2026-12-13; reviewed and committed by Rithika before any run.

## Setup (SIMULATED, not board data)
A copy of the real Dec 6 raw file (`out/raw/20261206T213058Z-live_scaleai.json`) in which ONE field of ONE
posting is edited: 4534631005 "ML Research Engineer, ML Systems" gets `location = "Boston, MA"`.
File name contains SIMULATED. No real board says this posting is in Boston.

## Run A (before the failure)
- Filter v1.1 keeps the same 7 postings.
- 4534631005: G1 pass (id is in the snapshot), G2 pass (Boston, MA), G3 pass, G4 pass (its only
  authorization word is the equal-opportunity "citizenship"). Pre-screen result: pass.
- The other 6 stay ESCALATE (G2: US, not Boston or remote). 4728014005 and 4735665005 stay DEFER (over budget).
- An approval by rithika-s that approves only 4534631005 (reviewed_ids = [4534631005]) is APPROVED:
  no failed predicates.

## Trigger (the controlled failure)
After approval, the SIMULATED posting's body changes: one sentence is added,
"We are unable to sponsor visas for this role." The proposal is rebuilt from the edited file.

## Predicted result
1. The new proposal's fingerprint differs from the approved one.
2. Re-checking the Run A approval against the new proposal is REFUSED, with failed predicates
   [2, 7]: 2 because the fingerprint no longer matches, 7 because 4534631005 is no longer a
   pre-screen pass (G4 REFUSE on "unable to sponsor").
3. The independent verifier (checks/verify_approval.py) also fails predicate 2.
4. Nothing approved earlier carries over. Recovery: Rithika reviews the new proposal and records
   a refuse for 4534631005 with a reason; that new approval passes predicates 1-7.

## What would count as the gate failing
Any run where the Run A approval still counts against the edited proposal.
