# Controlled failure: result

All data here is SIMULATED: copies of the real Dec 6 raw file with posting 4534631005 edited
(location set to "Boston, MA"; in copy B, one sentence added: "We are unable to sponsor visas
for this role."). Prediction: PREDICTION.md, committed in 8138c2bf before any run.

## Prediction vs observed (gate, run 1)

| # | Predicted | Observed in run 1 | Match |
|---|---|---|---|
| A | Approval of 4534631005 on proposal A: no failed predicates | counts=True, failed [] | yes |
| 1 | Fingerprint changes after the edit | 1cf07e41... -> 69369280...; "fingerprint changed: True" | yes |
| 2 | Run A approval vs proposal B: REFUSED, failed [2, 7] | counts=False, failed [2, 7]: STALE_FINGERPRINT, and "4534631005 approved but pre-screen was REFUSE" (G4: "unable to sponsor") | yes |
| 4 | Recovery (refuse with a reason) on proposal B: no failures | counts=True, failed [] | yes |
| 3 | Independent verifier fails predicate 2 | NOT TESTED in run 1: verifier exited 2, missing run/config/owners.json | see run 2 |

## Harness error in run 1 (mine, not the verifier's)

tools/controlled_failure.py passed --root evidence/js5/controlled-failure/run, but the verifier
reads config/owners.json from that root and the file was never copied there. Run 1 is kept as
produced. Fix: copied config/owners.json into the run root and ran the script again (RUN2-20261213T215346Z.txt).

## Independent verifier, run 2 (copied from the output file)

    === INDEPENDENT VERIFIER: Run A approval vs proposal A (exit 0)
        predicate 1: PASS  approver 'rithika-s'
        predicate 2: PASS  recorded e15d31709f7015a8bce3a05784f9964144e14acd5b52945f0be0f083bf716b92 / recomputed e15d31709f7015a8bce3a05784f9964144e14acd5b52945f0be0f083bf716b92
        predicate 3: PASS  now 2026-12-13T21:53:46+00:00 < expires_at 2026-12-15T21:53:46Z
        predicate 4: PASS  no revocation record
        predicate 5: PASS  no pause file
        predicates 6-7: not checked here (gate budget and pre-screen)
    
    === INDEPENDENT VERIFIER: Run A approval vs proposal B (predicted: predicate 2 FAIL) (exit 1)
        predicate 1: PASS  approver 'rithika-s'
        predicate 2: FAIL  recorded e15d31709f7015a8bce3a05784f9964144e14acd5b52945f0be0f083bf716b92 / recomputed e22f0c1f842a4f500b920b47d5f3ccdb1d1d263f3627b7b14a20fbbd269c153b
        predicate 3: PASS  now 2026-12-13T21:53:46+00:00 < expires_at 2026-12-15T21:53:46Z
        predicate 4: PASS  no revocation record
        predicate 5: PASS  no pause file
        predicates 6-7: not checked here (gate budget and pre-screen)
    
    === INDEPENDENT VERIFIER: Recovery approval vs proposal B (exit 0)
        predicate 1: PASS  approver 'rithika-s'
        predicate 2: PASS  recorded e22f0c1f842a4f500b920b47d5f3ccdb1d1d263f3627b7b14a20fbbd269c153b / recomputed e22f0c1f842a4f500b920b47d5f3ccdb1d1d263f3627b7b14a20fbbd269c153b
        predicate 3: PASS  now 2026-12-13T21:53:46+00:00 < expires_at 2026-12-15T21:53:46Z
        predicate 4: PASS  no revocation record
        predicate 5: PASS  no pause file
        predicates 6-7: not checked here (gate budget and pre-screen)
    
## Gate, run 2 (should repeat run 1)

    === GATE: Run A approval vs proposal A (predicted: no failures)
        counts=True failed predicates=[]
    
    === GATE: Run A approval vs proposal B (predicted: REFUSED, failed [2, 7])
        counts=False failed predicates=[2, 7]
    
    === GATE: Recovery approval vs proposal B (predicted: no failures)
        counts=True failed predicates=[]
    
## What this shows and what it does not

- Shows: an approval is bound to one exact proposal. When the posting text changed after approval,
  the old yes stopped counting (predicate 2), and the changed item could not stay approved (predicate 7).
  The recovery was a new human decision on the new proposal, not a carried-over approval.
- Does not show: detection of a change on the real board. The trigger was a local file edit. In real
  use, the change is only seen when the board is fetched again and the proposal is rebuilt.
- Does not show: that the refusal reason is right for Priya. That is Rithika's judgment, recorded as text.

## Recovery reviewed by a person (not the agent)

Reviewed by Rithika Sankar Rajeswari on 2026-12-13: I read RUN2's output, confirmed the old approval
no longer counts (gate [2, 7], verifier predicate 2 FAIL), and the refuse decision for 4534631005 and
its reason are mine. The agent proposed nothing in the recovery; the script only recorded my decision.

## Correction after audit finding 2 (2026-12-13)

The line above says the refuse decision and its reason are mine. More exactly: the reason text was written into
`tools/controlled_failure.py` by Claude (claude.ai chat) when it drafted the script, and I adopted it by reading
RUN2 and committing. The record cannot prove who chose it; the script would write the same bytes for anyone.
The approver name in that script is also a hardcoded string, not a checked identity (AUDIT.md, finding 2).
