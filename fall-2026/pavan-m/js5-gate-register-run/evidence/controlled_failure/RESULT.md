Controlled Failure Result
1. Prediction committed before the trigger
I committed `PREDICTION.md` at 00:41 on December 13, 2026, in commit `09249e31`, before running the controlled test.
My prediction was that liveness would report `nothing_to_check` with zero requests because the required validation files were missing. I also added the rule that liveness should send at least one request whenever a Glean or Lever board has gone postings or KEEP postings. This meant the check could catch the defect even if a run had no gone postings.
2. Controlled trigger
At 11:23, I ran JS5 live. The output is saved in:
`out/js4/2026-12-13T112314/`
The run again reported `nothing_to_check` with zero liveness requests.
3. Independent check caught the failure
I used `scripts/check_liveness_claim.py` to check the run. The script reads `diff.json`, `decisions.jsonl`, and `report.json`. It does not trust or inspect the liveness status line as proof that the check succeeded.
The independent check found:

* 5 Glean KEEP postings eligible for liveness checks.
* 0 liveness requests.
* Required validation files missing.
* Gone postings: 0.

The check returned FAILURE CAUGHT with exit code 1. There were no gone postings in this run, so the check caught the defect only because I had added the KEEP-posting rule during review. Without that rule, the independent check would have had nothing to flag.
4. Recovery
At 11:25, I re-validated both endpoints live. The validation confirmed that gone postings returned HTTP 404 and listed postings returned HTTP 200, with usable validation results for both boards.
At 11:26, I reran the process. This time liveness sent 2 requests. Both checked KEEP postings returned HTTP 200, supporting the conclusion that they were live. The endpoint validation results established that the endpoints themselves were trustworthy. The independent check returned OK with exit code 0.
5. My review
I reviewed the prediction, trigger, independent check, and recovery myself. I compared the counts in the output files rather than relying on the `nothing_to_check` status line. The initial check caught the failure, and the recovery run demonstrated that liveness requests were actually sent and the checked postings were supported.
6. Remaining limitations
The defect is not fully fixed in the code.

* The label `nothing_to_check` still hides the actual reason: the checks were skipped because the endpoints were not validated. I did not change the code that produces this label.
* Liveness checks only 2 of the 5 Glean KEEP postings by design, so the other 3 were not individually checked.
* Ashby uses same-source checking, so it does not provide the same independent endpoint validation as the Glean and Lever checks.
* `scripts/check_liveness_claim.py` was drafted by Claude in chat using the independent-check procedure I defined. I reviewed and used the script, but the procedure and acceptance criteria were mine.

7. Commits

* `09249e31` — Prediction committed before the controlled trigger.
* `fbb0221b` — Controlled trigger and independent failure check.
* `6afd2e90` — Endpoint re-validation, recovery run, and successful check.

Result: The controlled failure was reproduced, caught by an independent check, and followed by a successful recovery. The underlying status-label issue and limited coverage remain documented rather than being presented as fixed.