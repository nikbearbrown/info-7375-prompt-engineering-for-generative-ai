# Evidence · Job-Search Agent 5

*Claude Code drafted this index on 2026-12-11.*

## Where each kind of claim is checked

| Claim | Its records | Checked by |
|---|---|---|
| What each live run asked for and got | `runs/<run>/trace.json` and the saved answers in `runs/<run>/raw/` | [checks/lookup_check.py](../checks/lookup_check.py), standard library only, importing nothing from the agent: [R4 and R5](../evidence/live/2026-12-11-lookup-check-R4-R5.txt), [R6](../evidence/live/2026-12-11-lookup-check-R6.txt) |
| The skip rate, false keeps and false skips | [eval/RESULTS.md](../eval/RESULTS.md) and `eval/results.json`; the student's labels, committed before this run's verdicts on them. JS3's v0.1 audit already held verdicts on 10 of the 12, and all 12 labels match the group each was picked for ([the cross-check](../evidence/eval/2026-12-11-labels-vs-earlier-verdicts.txt)) | the claim graph |
| What the gate decided | `proposals/decisions.jsonl`, `proposals/decisions/`, `approved/` | the claim graph |
| Every claim in REPORT.md | [CLAIMS.md](../CLAIMS.md) and `claims/graph.json` | [checks/claim_graph.py](../checks/claim_graph.py): 56 of 56 supported |
| The code does what its tests say | every RED, GREEN and statement-sweep log, indexed in [evidence/test-runs/README.md](../evidence/test-runs/README.md) | the tests, on Python 3.12, 3.10, 3.13 and 3.14 |
| No contact details in the saved answers | [the scan](../evidence/boundary/2026-12-11-contact-details-scan.txt) | one company address, no phone number |
| This packet's structure and links | the ten documents and `packet/links.json` | `checks/validate_packet.py` and `checks/packet_links.py` |

## Kinds of evidence

- External product behavior: the boards' answers in R3 to R6, saved under `runs/` with the SHA-256 of each answer in its trace.
- Deterministic fixture output: the tests, whose postings and approvals are constructed or simulated fixtures, and the planted copy of R5, labelled PLANTED.
- Code inspection, not tested: for example, that the gate opens no saved answer, and that `jobwatch/net.py` sends GET only.
- Human observation and decision: the student's labels, approvals, gate decisions and prediction, each saved as the student gave it.
- Model output: none in JS5's run. Claude Code's drafts, such as REPORT.md and this packet, are claims to check, not evidence.

Every command that produced a record: [README.md](../README.md#exact-commands). The checks there rerun in place; the offline steps write into the folder, so the README says to rerun them only in a copy.

## Casebook entry: the controlled failure

Chapter 15's miniature casebook entry: the prediction made before the run, the input, the action, the reported outcome, the independently observed outcome, and the gap.

| Part | What the records show |
|---|---|
| Prediction, before the run | [failure/PREDICTION.md](../failure/PREDICTION.md), committed at 09:42:07 EST, before R3 at 09:42:38 ([pre-mortem.md](pre-mortem.md)) |
| Input | a labelled copy of R5, `failure/planted/runs/PLANTED-2026-12-11-shortlist-1/`, in which Databricks 8546367002's saved answer is R4's answer for Databricks 8324875002, under 8546367002's file name and with that answer's own SHA-256 |
| Action | [failure/trigger.py](../failure/trigger.py), offline, after the run: it swaps the saved answer, gives the trace that answer's SHA-256 and leaves the record's outcome as open, an outcome the agent's own lookup would not have written ([jobwatch/lookup.py](../jobwatch/lookup.py) records a 200 answer that names another posting as unverified). The agent then builds proposal P-PLANTED-2026-12-11-1 on the planted record |
| Reported outcome | the proposal: "the agent's live check says live, checked 2026-12-11T16:27:45Z", citing the planted answer as its evidence; the gate: DEFERRED, only for want of a decision and of an acknowledgement of the silence on sponsorship |
| Independently observed outcome | the lookup check: "recorded open, but the saved answer names posting 8324875002", not the planned posting 8546367002; exit 1 ([the trigger log](../evidence/failure/2026-12-11-trigger.txt)) |
| The gap | with the saved answer and its trace changed together after the run, the proposal and the gate both accepted an answer for another posting: the proposal's liveness check reads the trace's outcome and does not reopen the saved answer, and the gate reads only the proposal. Only the separate check, which reopens each saved answer, saw the difference. The agent's lookup compares the same IDs when it fetches an answer, so a lookup run would have recorded this answer as unverified, not open |
| Recovery, with review | the student's check by hand of the planted run ([failure/RECOVERY.md](../failure/RECOVERY.md)); rebuilt from R5's own answer at 16:02:45 EST, the check rerun (PASS), and the student's fresh decision: APPROVED at 2026-12-11T21:24:17Z ([the rebuild log](../evidence/failure/2026-12-11-rebuild.txt)) |
| Tested | that the check catches this substitution on this copy, and passes R4 (32 records), R5 (8) and R6 (8); and, among the agent's tests, that a lookup records a 200 answer whose ID differs from the planned one as unverified (`tests/test_lookup.py`) |
| Not tested | an answer whose own `id` was edited to the planned posting's: the check compares only that field. The gate still opens no saved answer |
| Human decisions | the prediction; the student's check by hand and the approval of the rebuilt proposal, both in the student's own account, `failure/RECOVERY.md` |
