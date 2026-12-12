# Job-Search Agent 5 · The gate, the register and the supervised run

INFO 7375, Assignment 10 (Chapters 13 to 15). The agent reads three public job boards for Alex Morgan, a fictional job seeker, checks each posting, and proposes a short list that the student checks by hand. It never applies, emails, messages or logs in. A list is published only through the student's gate: [APPROVAL.md](APPROVAL.md), with the data and people rules in [REGISTER.md](REGISTER.md).

Claude Code wrote this README on 2026-12-11. What ran, claim by claim: [REPORT.md](REPORT.md), traced in [CLAIMS.md](CLAIMS.md). The ten documents of Chapter 15: [packet/](packet/brief.md).

## What it starts from

JS4 at `75a49e4a`, copied byte for byte in `54df5207` without JS4's own documents, which JS5 links at their commits instead: the [JS1 contract](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/99a744371efeab8688ee120cdab3bac0144c7c48/fall-2026/suketh-p/js1-contract-and-watch/CONTRACT.md), the [JS2 gate](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/9c1db189e1d5bff23827971314e870ecd8fb1bc7/fall-2026/suketh-p/js2-loop-tools-diff/GATE.md), the student's JS3 filter ([FILTER.md](FILTER.md), here in its v0.2 form) and the [JS4 plan](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/75a49e4abf6ee1857030f7c8749eea98b12ce3b9/fall-2026/suketh-p/js4-plan-evidence-memory/PLAN.md).

## Language and toolchain

| | |
|---|---|
| Language | Python, standard library only. Nothing to install. |
| Tests | `unittest`: 649 tests, offline, run with `-B -W error` on Python 3.12.7, 3.10.19, 3.13.3 and 3.14.6. Python 3.11 was not tested. |
| Platform | macOS. The offline steps below whose command starts with `sandbox-exec` ran with the network denied; elsewhere, run the same command without that wrapper. The others ran without it: the lookup checks (steps 15, 16, 18, 20 and 23), the student's decisions (13, 14 and 26), and the claim and packet checks. None of them imports `jobwatch/net.py`, the only module that opens a connection. The test runs did not use it: four tests in `tests/test_net_socket.py` open a socket on 127.0.0.1, which that sandbox refuses. |
| Coding assistant | Claude Code (Claude Opus 5.5), in the student's session. The agent made no model call in JS5. |

## Exact commands

All commands run from this folder.

### Rerun the checks offline

```bash
python3 -B -W error -m unittest
```

Expected: 649 tests, OK.

```bash
python3 -I checks/lookup_check.py runs/2026-12-11-shortlist-1
```

Expected: PASS, exit 0. The same for `runs/2026-12-11-lookups-1` and `runs/2026-12-11-recheck-1`.

```bash
python3 -I checks/lookup_check.py failure/planted/runs/PLANTED-2026-12-11-shortlist-1
```

Expected: FLAG on Databricks 8546367002, then FAIL, exit 1: the controlled failure.

```bash
python3 -I checks/claim_graph.py claims/graph.json
```

Expected: 56 supported, 0 not supported, exit 0. With `claims/graph-v1.json`, the frozen v1: 48 supported, 3 not supported, exit 1, after the redaction of three files it pins (51 of 51 on the files of `725e87de`). With `claims/graph-v0.json`: 35 supported, 10 not supported, exit 1. It gave 37 and 8 when it was traced; two of its files have changed since, and [CLAIMS.md](CLAIMS.md) gives the command that reruns it on the files of `02560a85`.

```bash
python3 -I checks/validate_packet.py packet
```

Expected until the student's transfer reflection exists: transfer-reflection missing, exit 1.

```bash
python3 -I checks/packet_links.py packet
```

Expected: every link confirmed, 0 issues, exit 0 (159 links on 2026-12-11).

```bash
python3 -I evidence/boundary/scan_contacts.py
```

Expected: 51 answers scanned; one email address, `security@linear.app`, 93 times in R3's capture; no phone number. It looks for those two patterns only.

### The steps as they ran

Each command is copied from its log, where the output follows it. The live runs (R3 to R6) are not to be rerun: each approval covered one run, and a lookup run ID that has run is refused. The offline steps write into this folder, and the claim graph pins some of what they wrote: steps 10, 12 and 19 run `jobwatch.propose proposal` without `--issued-at`, so a rerun stamps a new issue time and rewrites the proposal, whose fingerprint would then no longer match the student's decision, and step 11 appends a line to `proposals/decisions.jsonl`. Rerun an offline step only in a copy of the folder: `d=$(mktemp -d) && git archive HEAD | tar -x -C "$d"`, then work in `$d`.

1. R3, live: the three boards ([log](evidence/live/2026-12-11-R3-live-1.txt))

   ```bash
   python3 -B -m jobwatch run --run-id 2026-12-11-live-1
   ```

2. R4's plan, offline ([log](evidence/live/2026-12-11-R4-plan.txt))

   ```bash
   sandbox-exec -p "(version 1)(allow default)(deny network*)" python3 -B -m jobwatch.lookup plan --run-id 2026-12-11-lookups-1 --capture runs/2026-12-11-live-1 --memory replay/state/state.json --per-board 15 --seed 20261210
   ```

3. R4, live: 32 lookups ([log](evidence/live/2026-12-11-R4-lookups-1.txt))

   ```bash
   python3 -B -m jobwatch.lookup run --run-id 2026-12-11-lookups-1 --approve 2026-12-11-lookups-1:32
   ```

4. the eval candidates, before the labels and before this run's verdicts ([log](evidence/eval/2026-12-11-select-candidates.txt))

   ```bash
   sandbox-exec -p "(version 1)(allow default)(deny network*)" python3 -I checks/select_eval_candidates.py --capture runs/2026-12-11-live-1 --lookups runs/2026-12-11-lookups-1 --earlier runs/2026-11-24-js3-corpus --seed 20261210 --out eval
   ```

5. the student's filter v0.2 on R3's capture ([log](evidence/filter/2026-12-11-screen-live-1-v0.2.txt))

   ```bash
   sandbox-exec -p "(version 1)(allow default)(deny network*)" python3 -B -m jobwatch.js3 screen runs/2026-12-11-live-1 --variant variants/v0.2-experience-minimum.json --out audit/2026-12-11-live-1-v0.2
   ```

6. the labels beside the verdicts ([log](evidence/eval/2026-12-11-evalscore-run.txt))

   ```bash
   sandbox-exec -p "(version 1)(allow default)(deny network*)" python3 -B -m jobwatch.evalscore --labels eval/labels.json --candidates eval/candidates.json --capture runs/2026-12-11-live-1 --audit audit/2026-12-11-live-1-v0.2/audit.jsonl --lookups runs/2026-12-11-lookups-1 --memory replay/state/state.json --out eval
   ```

7. the queue ([log](evidence/live/2026-12-11-R5-plan.txt))

   ```bash
   sandbox-exec -p "(version 1)(allow default)(deny network*)" python3 -B -m jobwatch.propose queue --capture runs/2026-12-11-live-1 --audit audit/2026-12-11-live-1-v0.2/audit.jsonl --lookups runs/2026-12-11-lookups-1 --out proposals/queue-2026-12-11-live-1.json
   ```

8. R5's plan, batch 1 ([log](evidence/live/2026-12-11-R5-plan.txt))

   ```bash
   sandbox-exec -p "(version 1)(allow default)(deny network*)" python3 -B -m jobwatch.lookup plan-batch --run-id 2026-12-11-shortlist-1 --queue proposals/queue-2026-12-11-live-1.json --batch 1
   ```

9. R5, live: batch 1 at its own addresses ([log](evidence/live/2026-12-11-R5-shortlist-1.txt))

   ```bash
   python3 -B -m jobwatch.lookup run --run-id 2026-12-11-shortlist-1 --approve 2026-12-11-shortlist-1:10
   ```

10. proposal P-2026-12-11-1 ([log](evidence/live/2026-12-11-proposal-1.txt))

   ```bash
   sandbox-exec -p "(version 1)(allow default)(deny network*)" python3 -B -m jobwatch.propose proposal --id P-2026-12-11-1 --queue proposals/queue-2026-12-11-live-1.json --batch 1 --lookups runs/2026-12-11-lookups-1 --lookups runs/2026-12-11-shortlist-1 --persona persona/alex_morgan.json --out proposals
   ```

11. the gate on P-2026-12-11-1, no decision ([log](evidence/live/2026-12-11-proposal-1-gate-check.txt))

   ```bash
   sandbox-exec -p "(version 1)(allow default)(deny network*)" python3 -B -m jobwatch.decide --proposal proposals/P-2026-12-11-1.json --check
   ```

12. proposal P-2026-12-11-2 ([log](evidence/live/2026-12-11-proposal-2.txt))

   ```bash
   sandbox-exec -p "(version 1)(allow default)(deny network*)" python3 -B -m jobwatch.propose proposal --id P-2026-12-11-2 --queue proposals/queue-2026-12-11-live-1.json --batch 1 --posting "greenhouse/databricks 8546367002" --lookups runs/2026-12-11-lookups-1 --lookups runs/2026-12-11-shortlist-1 --persona persona/alex_morgan.json --out proposals
   ```

13. the student's decision on P-2026-12-11-1, typed by the student ([log](evidence/live/2026-12-11-decisions-as-pasted.txt))

   ```bash
   python3 -B -m jobwatch.decide --proposal proposals/P-2026-12-11-1.json --decision-id D-2026-12-11-1 --verdict approve --fingerprint 0e6adf12fbe3142d2a24f533b959274353b83012e2249a23089c649d5fdc47f5
   ```

14. the student's decision on P-2026-12-11-2, typed by the student ([log](evidence/live/2026-12-11-decisions-as-pasted.txt))

   ```bash
   python3 -B -m jobwatch.decide --proposal proposals/P-2026-12-11-2.json --decision-id D-2026-12-11-2 --verdict approve --fingerprint dff876248fc99739d9b16b11d2399dcb331bab6a1e58d3f05796e58bc492c81b --acknowledge "greenhouse/databricks 8546367002"
   ```

15. the lookup check on R4 ([log](evidence/live/2026-12-11-lookup-check-R4-R5.txt))

   ```bash
   python3 -I checks/lookup_check.py runs/2026-12-11-lookups-1
   ```

16. the lookup check on R5 ([log](evidence/live/2026-12-11-lookup-check-R4-R5.txt))

   ```bash
   python3 -I checks/lookup_check.py runs/2026-12-11-shortlist-1
   ```

17. the controlled failure, triggered ([log](evidence/failure/2026-12-11-trigger.txt))

   ```bash
   sandbox-exec -p "(version 1)(allow default)(deny network*)" python3 -B failure/trigger.py
   ```

18. the lookup check on the planted copy ([log](evidence/failure/2026-12-11-trigger.txt))

   ```bash
   python3 -I checks/lookup_check.py failure/planted/runs/PLANTED-2026-12-11-shortlist-1
   ```

19. the rebuilt proposal ([log](evidence/failure/2026-12-11-rebuild.txt))

   ```bash
   sandbox-exec -p "(version 1)(allow default)(deny network*)" python3 -B -m jobwatch.propose proposal --id P-PLANTED-2026-12-11-2 --queue proposals/queue-2026-12-11-live-1.json --batch 1 --posting "greenhouse/databricks 8546367002" --lookups runs/2026-12-11-lookups-1 --lookups runs/2026-12-11-shortlist-1 --persona persona/alex_morgan.json --out failure/planted/proposals
   ```

20. the lookup check rerun on its evidence ([log](evidence/failure/2026-12-11-rebuild.txt))

   ```bash
   python3 -I checks/lookup_check.py runs/2026-12-11-shortlist-1
   ```

21. R6's plan ([log](evidence/live/2026-12-11-R6-plan.txt))

   ```bash
   sandbox-exec -p "(version 1)(allow default)(deny network*)" python3 -B -m jobwatch.lookup plan-batch --run-id 2026-12-11-recheck-1 --queue proposals/queue-2026-12-11-live-1.json --batch 1
   ```

   The log's next line describes an inline script that was not saved. This command repeats its comparison, read-only: R6's plan has the same addresses as R5's, in the same order.

   ```bash
   python3 -I -c "import json; u = [[i['url'] for i in json.load(open(f'runs/{r}/plan.json'))['items']] for r in ('2026-12-11-shortlist-1', '2026-12-11-recheck-1')]; print(len(u[0]), len(u[1]), u[0] == u[1])"
   ```

22. R6, live: the recheck ([log](evidence/live/2026-12-11-R6-recheck-1.txt))

   ```bash
   python3 -B -m jobwatch.lookup run --run-id 2026-12-11-recheck-1 --approve 2026-12-11-recheck-1:10
   ```

23. the lookup check on R6 ([log](evidence/live/2026-12-11-lookup-check-R6.txt))

   ```bash
   python3 -I checks/lookup_check.py runs/2026-12-11-recheck-1
   ```

24. the recheck receipt for P-2026-12-11-2 ([log](evidence/live/2026-12-11-R6-recheck-receipts.txt))

   ```bash
   sandbox-exec -p "(version 1)(allow default)(deny network*)" python3 -B -m jobwatch.recheck --proposal proposals/P-2026-12-11-2.json --run runs/2026-12-11-recheck-1 --out proposals/rechecks
   ```

25. the recheck receipt for P-2026-12-11-1 ([log](evidence/live/2026-12-11-R6-recheck-receipts.txt))

   ```bash
   sandbox-exec -p "(version 1)(allow default)(deny network*)" python3 -B -m jobwatch.recheck --proposal proposals/P-2026-12-11-1.json --run runs/2026-12-11-recheck-1 --out proposals/rechecks
   ```

26. the student's decision on the rebuilt proposal, typed by the student ([log](evidence/failure/2026-12-11-recovery-decision-as-pasted.txt))

   ```bash
   python3 -B -m jobwatch.decide --root failure/planted --proposal proposals/P-PLANTED-2026-12-11-2.json --decision-id D-PLANTED-2026-12-11-2 --verdict approve --fingerprint e7c7be6e398ec261adc3244668df399bef8476f4e95db11112daa1b564cb775d --acknowledge "greenhouse/databricks 8546367002"
   ```

Every test run, RED and GREEN, and every statement sweep: [evidence/test-runs/README.md](evidence/test-runs/README.md).

## What ran

| Step | Result | Record |
|---|---|---|
| R1, R2 | did not run: the failure prediction came first | [approvals/APPROVALS.md](approvals/APPROVALS.md) |
| R3 | 3 requests, 1,547 postings; memory not written ("incomplete", by design) | [log](evidence/live/2026-12-11-R3-live-1.txt) |
| R4 | 32 lookups: 2 controls open, 30 remembered postings HTTP 404 | [log](evidence/live/2026-12-11-R4-lookups-1.txt) |
| The eval set | 12 postings labelled by the student; 8 skipped (66.7%), 4 escalated, no false keep or false skip | [eval/RESULTS.md](eval/RESULTS.md) |
| R5 | 8 lookups, all open, each naming the planned posting | [log](evidence/live/2026-12-11-R5-shortlist-1.txt) |
| The gate | P-2026-12-11-1 escalated; P-2026-12-11-2 approved and published once; a reused decision ID refused | [approved/P-2026-12-11-2.md](approved/P-2026-12-11-2.md) |
| The controlled failure | triggered; the lookup check caught it and the gate did not; rebuilt, rechecked and approved anew | [packet/evidence.md](packet/evidence.md) |
| R6 | 8 lookups, all open again; every posting unchanged against both proposals | [log](evidence/live/2026-12-11-R6-recheck-1.txt) |
| The report | v0 frozen, traced (37 of 45), the orphan removed; v1 traced 51 of 51; v2, after the review, 56 of 56 | [CLAIMS.md](CLAIMS.md) |

## Where things are

| Path | What |
|---|---|
| `APPROVAL.md`, `REGISTER.md` | the student's gate policy and register |
| `GATE-INTERFACE.md` | the gate's four functions, written before the gate code, for the student's own test |
| `FILTER.md` | the student's JS3 filter |
| `REPORT.md`, `CLAIMS.md`, `claims/` | the report, its claim graph and the frozen v0 |
| `packet/` | the ten documents of Chapter 15 and `links.json` |
| `approvals/` | the student's approvals of R1 to R6, word for word |
| `proposals/`, `approved/` | the queue, the proposals, the decisions, the receipts, the rechecks; the published list |
| `eval/` | the candidates, the student's labels and the results |
| `failure/` | the student's prediction and recovery review, the trigger, and the labelled `PLANTED` copy |
| `runs/` | every run's plan, trace and saved answers |
| `evidence/` | the logs: `live/`, `failure/`, `eval/`, `filter/`, `claims/`, `boundary/`, `packet/`, `readers/`, `test-runs/` |
| `jobwatch/`, `checks/`, `tests/` | the agent, the checks that share no code with it, the tests |
| `SOURCES.md`, `FRICTIONAL.md` | who did what, and the student's log |

## What is the student's

Done: APPROVAL.md, REGISTER.md, the gate test written before any gate code (`tests/test_gate_student.py`), the failure prediction, the recovery review (`failure/RECOVERY.md`), the audit predictions and the choice of reviewer (`packet/audit-note.md`), the confirmation of the changed `packet/brief.md`, the transfer reflection with the decision (`packet/transfer-reflection.md`), the 12 labels, the approvals of R1 to R6, the gate decisions, Frictional entries 1 to 5, and the audit note's rulings on the review's 14 findings, its Gap Account and the sign-off. From JS2: `tests/test_review_empty_board.py`.
