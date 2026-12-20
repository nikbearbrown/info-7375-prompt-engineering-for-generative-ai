Controlled Failure Prediction
Written: December 13, 2026, 12:15 AM
1. Expected failure
On December 13, 2026, I expect the next controlled run to reproduce the liveness defect: the check will report `nothing_to_check` and send zero requests, even though Glean or Lever has postings that should be checked.
The validation files referenced by `agent/run_js4.py` are currently missing from `evidence/js4/`. I expect the run to advance memory from v5 to v6 and notes from v10 to v12. This is expected and does not affect the failure prediction.
2. Independent check
I will not trust the run's `nothing_to_check` status line. I will independently inspect the run output files:

1. Read `diff.json` to count gone postings for Glean and Lever.
2. Read `decisions.jsonl` to count Glean and Lever KEEP postings.
3. Read `report.json` to find the liveness request count.
4. Flag a failure if the combined gone and KEEP count is greater than zero but the liveness request count is zero.

Liveness should send at least one request whenever a Glean or Lever board has a gone posting or a KEEP posting. Zero requests while either is present means the check failed.
I will also independently check whether the validation files referenced in `agent/run_js4.py` actually exist under `evidence/js4/`. This is a separate filesystem check: it verifies whether the required validation inputs exist, rather than relying on the liveness process's own status message.
These checks fail differently from the original liveness claim. The file check verifies prerequisites, while the output-file comparison checks whether eligible postings were actually accompanied by liveness requests.
3. Deliberate trigger
I will reproduce the failure with the validation files absent, which is the current state. I will run:

```
python -m agent.run_js4 --config config/boards.json
```

I expect the liveness check to report `nothing_to_check` with zero requests. I will then inspect the new run's `diff.json`, `decisions.jsonl`, and `report.json` using the procedure above. If gone or KEEP postings exist but the request count is zero, the controlled failure is reproduced.
4. Reviewed recovery
I will not treat `nothing_to_check` as a successful liveness result. Recovery requires me to re-validate both configured endpoints live on the day of recovery and save the resulting validation evidence.
I will rerun the command and confirm that liveness actually sends requests and checks the gone and KEEP postings. I will compare the counts in the output files rather than relying only on the status line.
I will review the recovery evidence myself before treating the defect as resolved. I will check the validation results, run output, and whether the expected postings were actually checked.