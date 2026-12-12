# CLAIMS.md: each claim in REPORT.md, traced to its records

Claude Code drafted this file on 2026-12-11. It is the claim-to-evidence graph of the JS5 brief (Step 3, item 2) for [REPORT.md](REPORT.md).

How it was made:

1. Claude Code drafted REPORT.md version 0 from the saved records and froze it in its own commit (`e5d13aaa`, 13:34:40 EST) before building the graph. [claims/REPORT-v0.md](claims/REPORT-v0.md) is a byte-identical copy: `git show e5d13aaa:./REPORT.md | cmp - claims/REPORT-v0.md` prints nothing.
2. Claude Code split v0 into 45 claims and listed, for each, the saved records that support it ([claims/graph-v0.json](claims/graph-v0.json), commit `02560a85`). Where it found no record, the claim got none, and the check marks it UNSUPPORTED.
3. [checks/claim_graph.py](checks/claim_graph.py) checked v0: 37 supported, 8 not supported.
4. REPORT.md version 1 removes the orphan claim, corrects the other seven, and adds what happened after v0: R6, the recheck and the recovery. [claims/graph-v1.json](claims/graph-v1.json) traces its 51 claims, and the check finds all 51 supported.
5. A read-only review of v1 followed (`packet/audit-note.md`), and the student ruled on each of its findings. REPORT.md version 2 corrects the claims the rulings found wrong or broader than their records. v1 is frozen as [claims/REPORT-v1.txt](claims/REPORT-v1.txt); [claims/graph.json](claims/graph.json) now traces v2's 56 claims, and the check finds all 56 supported.

## Run the check

From this folder:

```bash
python3 -I checks/claim_graph.py claims/graph.json
```

```bash
python3 -I checks/claim_graph.py claims/graph-v1.json
```

```bash
python3 -I checks/claim_graph.py claims/graph-v0.json
```

```bash
python3 -I checks/claim_graph.py claims/graph.json --mermaid
```

On today's files the v0 check gives 35 supported and 10 not supported, not 37 and 8: two of its files have changed since. "After v1: two files that changed", below, says which, and how to rerun it on the files it was traced on.

Each record names a file and the SHA-256 of that file as saved. Then it gives either a field and its value, which the check reads from the file again (`"measure": "length"` counts the items there), or a phrase the file must contain. The check marks a claim:

- UNSUPPORTED when it lists no record;
- BROKEN when a file is missing, its SHA-256 differs, or the field is not in it;
- MISMATCH when the value read differs from the graph's, when the claim's own words do not state that value, or when the file does not contain the phrase;
- NOT IN REPORT when the claim's text is not in the report;
- SUPPORTED otherwise.

A number is stated when it appears whole ("1,547" states 1547); any other value, when it appears as whole words. Exit 0 means every claim is supported. The check imports only the standard library.

## Results

| Report | Graph | Claims | Supported | Not supported | Log |
|---|---|---|---|---|---|
| v0, `claims/REPORT-v0.md` | `claims/graph-v0.json` | 45 | 37 | 8: 2 UNSUPPORTED, 6 MISMATCH | [2026-12-11-graph-v0-check.txt](evidence/claims/2026-12-11-graph-v0-check.txt), exit 1 |
| v1, `claims/REPORT-v1.txt` | `claims/graph-v1.json` | 51 | 51 | 0 | [2026-12-11-graph-v1-check.txt](evidence/claims/2026-12-11-graph-v1-check.txt), exit 0; after one record moved, [2026-12-11-graph-recheck.txt](evidence/claims/2026-12-11-graph-recheck.txt), exit 0 |
| v2, `REPORT.md` | `claims/graph.json` | 56 | 56 | 0 | [2026-12-11-graph-v2-check.txt](evidence/claims/2026-12-11-graph-v2-check.txt), exit 0 |

v1's graph has 193 records in 52 files: 80 read a field, 113 look for a phrase. The two kinds of claim the brief names are there: the skip rate is C16 (the challenge set, 8 of 12) and C22 (the whole run, 1,547 of 1,830, 84.5%); liveness is C34 and C35 (the approved posting was live when it was approved) and C37 and C38 (R6 found every posting unchanged).

## The orphan claim, removed

v0 said, under "What the agent decided":

> The 253 deferred postings are remembered ones that were not looked up, so nothing is known about them today.

The first half (v0 C21) traces to `eval/results.json` and `eval/RESULTS.md`. The second half (v0 C22) has no record, and no record could support it. The records do say something about those 253 postings today: today's capture no longer lists them, and they were not looked up. "Nothing is known" overstates that. What the clause was reaching for, whether those postings are open or closed, is already in the report's list of what the run does not show. v1 keeps the first half (v1 C23) and drops the second.

In v0's graph, the orphan is the dashed box with no record. These lines are copied, in order, from the output of `python3 -I checks/claim_graph.py claims/graph-v0.json --mermaid`:

```mermaid
flowchart LR
  C21["C21: The 253 deferred postings are remembered ones that were not looked up"]
  C21 --> C21R1["eval/results.json<br>run/rows/2/deferred = 253"]
  C21 --> C21R2["eval/RESULTS.md<br>contains | remembered, not in the capture, not looked up | 253 | 0 | 0 | 253 | 0 | 0 of 253 (0.0%) |"]
  C22["C22: so nothing is known about them today."]
  class C22 unsupported
  classDef unsupported stroke-dasharray: 5 5
```

## The other seven, corrected

| v0 claim | The check said | Why | v1 |
|---|---|---|---|
| C15 "the screen carried over from JS4 (v0.2)" | UNSUPPORTED: lists no record | No record says JS4. `FILTER.md` calls itself the filter of Job-Search Agent 3 and records its one change in v0.2. | C18: "the student's JS3 filter in its v0.2 form", traced to `FILTER.md`, the filter version in proposal P-2026-12-11-2 and the eval results |
| C08 "R5, `2026-12-11-shortlist-1`, 11:27:38 to 11:27:46" | MISMATCH: does not state 2026-12-11T16:27:46Z | The R5 log has one date line, its start (11:27:38 EST). The end time is in the trace, in UTC. v0 converted it by hand, and no record holds the converted time. | C09: "from 11:27:38 (its trace runs from 2026-12-11T16:27:38Z to 2026-12-11T16:27:46Z)" |
| C17 "E01: the posting requires U.S. citizenship or a clearance" | MISMATCH: does not state "authorization mismatch (citizen-or-clearance)" | The agent's recorded reason was not stated, and "or" was wrong: the posting requires both ("U.S. citizenship and eligibility for a U.S. government secret clearance are required"). | C20 quotes the agent's reason and the posting |
| C19 "and 283 that the memory listed at its latest capture of their board" | MISMATCH: does not state 30; does not state 253 | 283 is 30 + 253, a sum no record holds, and the two groups differ: 30 were looked up and 253 were not. | C21: "30 of them looked up and 253 not" |
| C27 "(D-2026-12-11-1, 11:37:02)" | MISMATCH: does not state 2026-12-11T16:37:02Z | The decision record holds UTC; v0 converted it by hand. | C28: "decided at 2026-12-11T16:37:02Z" |
| C30 "(D-2026-12-11-2, 11:37:09)" | MISMATCH: does not state 2026-12-11T16:37:09Z | The same. | C31: "decided at 2026-12-11T16:37:09Z" |
| C34 "at 11:27:45, 9 minutes before the decision and inside the 6-hour limit" | MISMATCH: does not state 2026-12-11T16:27:45Z; does not state 2026-12-11T16:37:09Z | Both times were converted by hand, and "9 minutes" (it is 9 min 24 s) is arithmetic that no record holds. | C35: "at 2026-12-11T16:27:45Z, and the decision at 2026-12-11T16:37:09Z came inside the 6-hour limit" |

v1's rule for times follows from these four: EST only where a log's own date line gives it, and otherwise the UTC time as the record has it.

## Other changes in v1

- C01 is new: v1's own account of v0's trace, traced to the v0 graph and its check log.
- C11 to C13 are new: R6, the one approved recheck.
- C36 to C38 are new: the recheck receipts in `proposals/rechecks/`.
- C43 now reads "passes R4 (32 records), R5 (8) and R6 (8)"; v0 was written before R6.
- C45 to C47: v0 C41 described the recovery before it happened ("The recovery is the student's: a check by hand of the planted run, then a rebuild with matching evidence, the check rerun, and a fresh decision"). v1 says the recovery followed the student's prediction (C45, traced to the prediction, the hold, the rebuild's check and the decision) and what happened (C46, C47). v1 does not claim the student's check by hand: when v1 was written, no saved record showed it. The student's own account came after, in [failure/RECOVERY.md](failure/RECOVERY.md).
- C50: v0 C44 said "the student reads the hedged passages by hand". Its record is a rule the student wrote in `APPROVAL.md`, so v1 says what the rule says: "under APPROVAL.md the student reviews the full wording of each hedged passage".

## Changes in v2, after the review

The read-only review (`packet/audit-note.md`) found claims of v1 that were wrong or broader than their records, and the student ruled on each finding. v2 changes these claims, keeping v1's numbers; its new claims are numbered from C52. v2's graph has 215 records in 63 files: 81 read a field, 134 look for a phrase.

| v1 | The review's finding | v2 |
|---|---|---|
| C39 "that a lookup could record a posting as open on a valid answer for a different posting" | 1: the paraphrase made the predicted failure the lookup's | C39 quotes the prediction's own words |
| C41 "and the record still said open" | 1: the trigger, not the agent, left the record open; the agent's lookup records an answer naming another posting as unverified | C41 "the trigger left the record's outcome as open", also traced to `failure/trigger.py`; new C55, the lookup's own ID check, traced to `jobwatch/lookup.py` and its test; new C56, what the planted record tests |
| C15 "before any verdict was computed on them" | 2: JS3's audit already held v0.1 verdicts on 10 of the 12 | C15 "before this run's verdicts: the labels were saved at 10:52:22 and the screen ran at 10:56:08"; new C53, the earlier verdicts and the groups, traced to `evidence/eval/2026-12-11-labels-vs-earlier-verdicts.txt` |
| C24 "The 30 postings the agent did not skip ... in batches of 8" | 6: 283 postings were not skipped; the 30 are the capture's, in batches of up to 8 | C24 "The 30 postings of the capture that the agent did not skip, 29 escalated and 1 kept, ... in 4 batches of up to 8" |
| C05 "the memory file", C08 "the memory" | 9: two different files, and the replay memory's runs are labelled SEEDED | C05 names `state/state.json`; C08 says "the replay memory"; new C52 names that file and its two SEEDED runs |
| C33 "A second decision ... was refused" | 11: `jobwatch.decide` turned it away before the gate ran | C33 "a refusal, was turned away: a decision ID is single-use, and the approval stood" |
| C34 "was live when it was approved" | 12: the record is a 200 at 16:27:45Z and a decision at 16:37:09Z, not a check at the moment of approval | C34 "had a successful lookup within the approval window", the wording the student's Frictional entry 5 proposed |
Finding 13's redaction (the student's user and computer names, taken out of the logs on 2026-12-11) changed three files that v1's graph pins, for C19, C33 and C47, and one more that v0's pins, for its C32. v2's graph names their new SHA-256. The frozen graphs keep the hashes they were traced on, so on today's files v1's check gives 48 supported and 3 not supported, and v0's 35 and 10. On the files of `725e87de`, before the redaction, v1's gives 51 of 51:

```bash
d=$(mktemp -d) && git archive 725e87de | tar -x -C "$d" && (cd "$d" && python3 -I checks/claim_graph.py claims/graph.json); rm -rf "$d"
```

## After v1: two files that changed

Each record names its file's SHA-256, so a later change to the file breaks the record. That happened twice after the traces ([log](evidence/claims/2026-12-11-graph-recheck.txt)):

- **v1 C19.** One of its records was a row of the test-run index, `evidence/test-runs/README.md`. The index gained two rows for the PAUSE fix in `053a84f4`, and the check found C19 BROKEN: 50 of 51 supported. The record now names the log that row described, [2026-12-11-postingchecks-RED.txt](evidence/test-runs/2026-12-11-postingchecks-RED.txt), which is not edited after it is saved, and the check finds all 51 supported again. No record of v1 names the index now.
- **v0 C40.** Its records name `failure/planted/proposals/decisions.jsonl`, which gained a line when the student approved the rebuilt proposal (`2fc886d6`), after v0 was traced. v0's graph is kept as it was traced, so on today's files its check finds C40 BROKEN as well, and since the redaction (finding 13) its C32: 35 supported, 10 not supported. On the files of `02560a85`, where it was traced, it gives 37 and 8:

```bash
d=$(mktemp -d) && git archive 02560a85 | tar -x -C "$d" && (cd "$d" && python3 -I checks/claim_graph.py claims/graph-v0.json); rm -rf "$d"
```

The same would happen to v1's six records that name `proposals/decisions.jsonl` if the gate ran again: `jobwatch.decide` appends every gate outcome to that file, `--check` included; a decision ID already used is turned away before the gate runs, and nothing is appended. The README warns against rerunning it in this folder.

## What the check shows, and what it does not

- A supported claim traces to files that exist with the SHA-256 the graph names, and every value read from a field is stated in the claim's own words. If a record's file changes, the check reports BROKEN.
- A phrase record shows only that the file contains the phrase. The check does not compare the claim's wording with the phrase. 18 of v1's 51 claims rest on phrase records alone: C02, C07, C14, C17, C19, C27, C29, C32, C33, C36, C39, C40, C42, C44, C45, C49, C50 and C51. In v2, 24 of 56 do: C02, C07, C52, C14, C53, C54, C17, C19, C27, C29, C32, C33, C34, C36, C39, C40, C55, C56, C42, C44, C45, C49, C50 and C51. v0 C41 and C44 passed the check and were still reworded, for the reasons above: reading each claim against its records found them, not the check.
- Claude Code wrote the report, chose every record and wrote the check. The trace shows where each claim comes from; it is not an independent review. The audit note (`packet/audit-note.md`) is where a reviewer and the student read it.
- A record is what a run or a log saved, not the world. A 404 says the board no longer served a posting at that address at that time, not that the job was filled; the report says so under "What this run does not show".
- Not traced: the report's header (its statements about the report itself, such as the freeze commit, which the `git show` line above checks), the file pointers in parentheses, and the list of what the run does not show, apart from the facts after each colon (C48 to C51).

## The graph of v2

The output of `python3 -I checks/claim_graph.py claims/graph.json --mermaid`, unchanged: each claim points to its records.

<details>
<summary>All 56 claims and their 215 records (Mermaid)</summary>

```mermaid
flowchart LR
  C01["C01: Tracing its 45 claims to their records found 2 with no record and 6 that their records did not state."]
  C01 --> C01R1["claims/graph-v0.json<br>claims (count) = 45"]
  C01 --> C01R2["evidence/claims/2026-12-11-graph-v0-check.txt<br>contains UNSUPPORTED C15: lists no record"]
  C01 --> C01R3["evidence/claims/2026-12-11-graph-v0-check.txt<br>contains UNSUPPORTED C22: lists no record"]
  C01 --> C01R4["evidence/claims/2026-12-11-graph-v0-check.txt<br>contains MISMATCH C08:"]
  C01 --> C01R5["evidence/claims/2026-12-11-graph-v0-check.txt<br>contains MISMATCH C17:"]
  C01 --> C01R6["evidence/claims/2026-12-11-graph-v0-check.txt<br>contains MISMATCH C19:"]
  C01 --> C01R7["evidence/claims/2026-12-11-graph-v0-check.txt<br>contains MISMATCH C27:"]
  C01 --> C01R8["evidence/claims/2026-12-11-graph-v0-check.txt<br>contains MISMATCH C30:"]
  C01 --> C01R9["evidence/claims/2026-12-11-graph-v0-check.txt<br>contains MISMATCH C34:"]
  C01 --> C01R10["evidence/claims/2026-12-11-graph-v0-check.txt<br>contains claims: 37 supported, 8 not supported"]
  C02["C02: The student approved every request below in writing beforehand, for its run ID and its request cap"]
  C02 --> C02R1["approvals/APPROVALS.md<br>contains R3 and R4 exactly as written"]
  C02 --> C02R2["approvals/APPROVALS.md<br>contains received by 23:36:49 EST on 2026-12-10"]
  C02 --> C02R3["approvals/APPROVALS.md<br>contains R5 and R6 exactly as written"]
  C02 --> C02R4["approvals/APPROVALS.md<br>contains received by 08:40:16 EST on 2026-12-11"]
  C03["C03: R3, `2026-12-11-live-1`, 09:42:38 to 09:42:40: three board requests, each answered HTTP 200."]
  C03 --> C03R1["evidence/live/2026-12-11-R3-live-1.txt<br>contains $ date: 2026-12-11 09:42:38 EST"]
  C03 --> C03R2["evidence/live/2026-12-11-R3-live-1.txt<br>contains $ date (end): 2026-12-11 09:42:40 EST"]
  C03 --> C03R3["evidence/live/2026-12-11-R3-live-1.txt<br>contains used 3 boards, 3 requests"]
  C03 --> C03R4["runs/2026-12-11-live-1/trace.json<br>events/0/status = 200"]
  C03 --> C03R5["runs/2026-12-11-live-1/trace.json<br>events/1/status = 200"]
  C03 --> C03R6["runs/2026-12-11-live-1/trace.json<br>events/2/status = 200"]
  C04["C04: Anthropic listed 707 postings, Databricks 809 and Linear 31: 1,547 in all."]
  C04 --> C04R1["runs/2026-12-11-live-1/raw/greenhouse-anthropic.body.gz<br>jobs (count) = 707"]
  C04 --> C04R2["runs/2026-12-11-live-1/raw/greenhouse-databricks.body.gz<br>jobs (count) = 809"]
  C04 --> C04R3["runs/2026-12-11-live-1/raw/ashby-linear.body.gz<br>jobs (count) = 31"]
  C04 --> C04R4["eval/results.json<br>run/rows/0/evaluated = 1547"]
  C05["C05: The run ended #quot;incomplete#quot; on purpose: no approval was given to save the memory, so the memory file, `state/state.json`, was not written."]
  C05 --> C05R1["runs/2026-12-11-live-1/trace.json<br>status = incomplete"]
  C05 --> C05R2["runs/2026-12-11-live-1/trace.json<br>contains the state was not saved: no approval was given for this run"]
  C05 --> C05R3["evidence/live/2026-12-11-R3-live-1.txt<br>contains state advanced: False"]
  C05 --> C05R4["jobwatch/policy.py<br>contains Creating or replacing state/state.json"]
  C06["C06: R4, `2026-12-11-lookups-1`, 09:43:15 to 09:43:46: 32 lookups, each at one posting's own address."]
  C06 --> C06R1["evidence/live/2026-12-11-R4-lookups-1.txt<br>contains $ date: 2026-12-11 09:43:15 EST"]
  C06 --> C06R2["evidence/live/2026-12-11-R4-lookups-1.txt<br>contains $ date (end): 2026-12-11 09:43:46 EST"]
  C06 --> C06R3["runs/2026-12-11-lookups-1/trace.json<br>items (count) = 32"]
  C06 --> C06R4["evidence/live/2026-12-11-lookup-check-R4-R5.txt<br>contains PASS: every recorded outcome in runs/2026-12-11-lookups-1 agrees with its plan and its saved answer"]
  C07["C07: The 2 controls, postings the capture still listed, answered 200 and named themselves."]
  C07 --> C07R1["evidence/live/2026-12-11-R4-plan.txt<br>contains greenhouse/anthropic control 1"]
  C07 --> C07R2["evidence/live/2026-12-11-R4-plan.txt<br>contains greenhouse/databricks control 1"]
  C07 --> C07R3["runs/2026-12-11-live-1/raw/greenhouse-anthropic.body.gz<br>contains #quot;id#quot;:5409055008"]
  C07 --> C07R4["runs/2026-12-11-live-1/raw/greenhouse-databricks.body.gz<br>contains #quot;id#quot;:8324875002"]
  C07 --> C07R5["evidence/live/2026-12-11-lookup-check-R4-R5.txt<br>contains greenhouse/anthropic 5409055008: planned https://boards-api.greenhouse.io/v1/boards/anthropic/jobs/5409055008; HTTP 200; the saved answer names posting 5409055008"]
  C07 --> C07R6["evidence/live/2026-12-11-lookup-check-R4-R5.txt<br>contains greenhouse/databricks 8324875002: planned https://boards-api.greenhouse.io/v1/boards/databricks/jobs/8324875002; HTTP 200; the saved answer names posting 8324875002"]
  C08["C08: The 30 postings that the replay memory remembered and the capture no longer listed each answered 404."]
  C08 --> C08R1["eval/results.json<br>run/rows/1/evaluated = 30"]
  C08 --> C08R2["evidence/live/2026-12-11-R4-lookups-1.txt<br>contains greenhouse/anthropic remembered-missing not found 15"]
  C08 --> C08R3["evidence/live/2026-12-11-R4-lookups-1.txt<br>contains greenhouse/databricks remembered-missing not found 15"]
  C08 --> C08R4["runs/2026-12-11-lookups-1/trace.json<br>items/0/status = 404"]
  C08 --> C08R5["evidence/live/2026-12-11-R4-plan.txt<br>contains --memory replay/state/state.json"]
  C52["C52: That memory, `replay/state/state.json`, holds two runs, `SEEDED-1-2026-11-08` and `SEEDED-2-2026-11-24`, both labelled SEEDED."]
  C52 --> C52R1["replay/state/state.json<br>contains #quot;run_id#quot;: #quot;SEEDED-1-2026-11-08#quot;"]
  C52 --> C52R2["replay/state/state.json<br>contains #quot;run_id#quot;: #quot;SEEDED-2-2026-11-24#quot;"]
  C52 --> C52R3["replay/state/state.json<br>contains #quot;label#quot;: #quot;SEEDED#quot;"]
  C09["C09: R5, `2026-12-11-shortlist-1`, from 11:27:38 (its trace runs from 2026-12-11T16:27:38Z to 2026-12-11T16:27:46Z): the 8 postings of the queue's first batch, each looked up at its own address."]
  C09 --> C09R1["evidence/live/2026-12-11-R5-shortlist-1.txt<br>contains $ date: 2026-12-11 11:27:38 EST"]
  C09 --> C09R2["runs/2026-12-11-shortlist-1/trace.json<br>started_at = 2026-12-11T16:27:38Z"]
  C09 --> C09R3["runs/2026-12-11-shortlist-1/trace.json<br>finished_at = 2026-12-11T16:27:46Z"]
  C09 --> C09R4["evidence/live/2026-12-11-R5-plan.txt<br>contains plan 2026-12-11-shortlist-1: 8 lookups planned (batch 1 of proposals/queue-2026-12-11-live-1.json)"]
  C09 --> C09R5["runs/2026-12-11-shortlist-1/trace.json<br>items (count) = 8"]
  C10["C10: All 8 answered 200 and named the planned posting."]
  C10 --> C10R1["runs/2026-12-11-shortlist-1/trace.json<br>items (count) = 8"]
  C10 --> C10R2["runs/2026-12-11-shortlist-1/trace.json<br>items/0/status = 200"]
  C10 --> C10R3["evidence/live/2026-12-11-lookup-check-R4-R5.txt<br>contains PASS: every recorded outcome in runs/2026-12-11-shortlist-1 agrees with its plan and its saved answer"]
  C11["C11: R6, `2026-12-11-recheck-1`, 16:06:44 to 16:06:51: the same 8 addresses as R5, in the same order, rechecked once."]
  C11 --> C11R1["evidence/live/2026-12-11-R6-recheck-1.txt<br>contains $ date: 2026-12-11 16:06:44 EST"]
  C11 --> C11R2["evidence/live/2026-12-11-R6-recheck-1.txt<br>contains $ date (end): 2026-12-11 16:06:51 EST"]
  C11 --> C11R3["evidence/live/2026-12-11-R6-plan.txt<br>contains R5 planned 8 lookups; R6 planned 8 same addresses, same order: True"]
  C11 --> C11R4["runs/2026-12-11-recheck-1/trace.json<br>items (count) = 8"]
  C11 --> C11R5["approvals/APPROVALS.md<br>contains the same requests as R5, once more"]
  C12["C12: Its trace starts at 2026-12-11T21:06:44Z, more than 3 hours after the gate decision at 2026-12-11T16:37:09Z, as the approval required."]
  C12 --> C12R1["runs/2026-12-11-recheck-1/trace.json<br>started_at = 2026-12-11T21:06:44Z"]
  C12 --> C12R2["proposals/decisions/D-2026-12-11-2.json<br>decided_at = 2026-12-11T16:37:09Z"]
  C12 --> C12R3["approvals/APPROVALS.md<br>contains at least 3 hours after your gate decision"]
  C13["C13: All 8 answered 200 again, each naming the planned posting."]
  C13 --> C13R1["runs/2026-12-11-recheck-1/trace.json<br>items (count) = 8"]
  C13 --> C13R2["runs/2026-12-11-recheck-1/trace.json<br>items/0/status = 200"]
  C13 --> C13R3["evidence/live/2026-12-11-lookup-check-R6.txt<br>contains PASS: every recorded outcome in runs/2026-12-11-recheck-1 agrees with its plan and its saved answer"]
  C14["C14: R1 and R2, approved for 2026-12-10, did not run: the student's failure prediction had not arrived, and no request was to run before it."]
  C14 --> C14R1["approvals/APPROVALS.md<br>contains R1 and R2 needed the student's failure prediction first, and it had not arrived by midnight, so they did not run on Dec 10."]
  C15["C15: The challenge set is 12 postings that the student labelled keep or skip before this run's verdicts: the labels were saved at 10:52:22 and the screen ran at 10:56:08."]
  C15 --> C15R1["eval/labels.json<br>labels (count) = 12"]
  C15 --> C15R2["eval/labels.json<br>labelled_by = the student"]
  C15 --> C15R3["evidence/eval/2026-12-11-labels-json.txt<br>contains $ date: 2026-12-11 10:52:22 EST"]
  C15 --> C15R4["evidence/filter/2026-12-11-screen-live-1-v0.2.txt<br>contains $ date: 2026-12-11 10:56:08 EST"]
  C15 --> C15R5["evidence/filter/2026-12-11-screen-live-1-v0.2.txt<br>contains eval/labels.json # the student's labels, committed before this run"]
  C53["C53: Two things on record could have shaped the labels: JS3's audit of the Nov 24 capture (`audit/v0.1/`) already held the v0.1 filter's verdicts on 10 of the 12, and the candidate sheet's appendix gave the group each posting was picked for, which all 12 labels match."]
  C53 --> C53R1["evidence/eval/2026-12-11-labels-vs-earlier-verdicts.txt<br>contains candidates with a v0.1 verdict in audit/v0.1/audit.jsonl: 10 of 12 (3 kept, 7 rejected)"]
  C53 --> C53R2["evidence/eval/2026-12-11-labels-vs-earlier-verdicts.txt<br>contains labels that match the group each was picked for (keep -> keep, any other group -> skip): 12 of 12"]
  C53 --> C53R3["audit/v0.1/audit.jsonl<br>contains #quot;fate#quot;: #quot;kept#quot;, #quot;filter_version#quot;: #quot;v0.1#quot;, #quot;key#quot;: #quot;4613568008#quot;"]
  C53 --> C53R4["eval/CANDIDATES.md<br>contains ## Appendix: what each was picked for"]
  C54["C54: The student says they opened neither before labelling (`packet/audit-note.md`)."]
  C54 --> C54R1["evidence/packet/2026-12-11-rulings-gap-signoff-as-pasted.txt<br>contains Finding 2 No. I opened neither `audit/v0.1/` nor the candidate appendix before labelling."]
  C16["C16: The agent skipped 8 of the 12 (66.7%) and escalated the other 4 to the student."]
  C16 --> C16R1["eval/results.json<br>challenge/counts/skipped = 8"]
  C16 --> C16R2["eval/results.json<br>challenge/counts/evaluated = 12"]
  C16 --> C16R3["eval/results.json<br>challenge/counts/escalated = 4"]
  C16 --> C16R4["eval/RESULTS.md<br>contains Skipped ÷ evaluated: 8 of 12 (66.7%)."]
  C17["C17: It kept no posting the student labelled skip, and skipped none the student labelled keep."]
  C17 --> C17R1["eval/RESULTS.md<br>contains False keeps: none. False skips: none."]
  C18["C18: The filter alone, the student's JS3 filter in its v0.2 form, kept 5 of the 12, and the student had labelled 3 of those 5 skip."]
  C18 --> C18R1["eval/results.json<br>challenge/filter_alone/kept (count) = 5"]
  C18 --> C18R2["eval/results.json<br>challenge/filter_alone/false_keeps (count) = 3"]
  C18 --> C18R3["FILTER.md<br>contains # FILTER.md — Job-Search Agent 3"]
  C18 --> C18R4["FILTER.md<br>contains **The one change in v0.2.**"]
  C18 --> C18R5["proposals/P-2026-12-11-2.json<br>scope/filter/version = v0.2"]
  C19["C19: The checks added in JS5 skipped one of the three and escalated the other two on hedged sponsorship wording."]
  C19 --> C19R1["evidence/test-runs/2026-12-11-postingchecks-RED.txt<br>contains tests.test_postingchecks -v # before jobwatch/postingchecks.py exists"]
  C19 --> C19R2["eval/RESULTS.md<br>contains Skipped by a check after the filter kept them or held them for review: 1."]
  C19 --> C19R3["eval/RESULTS.md<br>contains - E07: sponsorship wording is hedged"]
  C19 --> C19R4["eval/RESULTS.md<br>contains - E09: sponsorship wording is hedged"]
  C20["C20: For E01, the one skipped, the agent's reason is #quot;authorization mismatch (citizen-or-clearance)#quot;: the posting says U.S. citizenship and eligibility for a U.S. government secret clearance are required."]
  C20 --> C20R1["eval/results.json<br>challenge/items/0/eval_id = E01"]
  C20 --> C20R2["eval/results.json<br>challenge/items/0/reasons/0 = authorization mismatch (citizen-or-clearance)"]
  C20 --> C20R3["runs/2026-12-11-live-1/raw/greenhouse-databricks.body.gz<br>contains U.S. citizenship and eligibility for a U.S. government secret clearance are required"]
  C21["C21: Over the whole run the agent held 1,830 postings: the 1,547 the capture listed, and the remembered postings that today's capture no longer lists, 30 of them looked up and 253 not."]
  C21 --> C21R1["eval/results.json<br>run/total/evaluated = 1830"]
  C21 --> C21R2["eval/results.json<br>run/rows/0/evaluated = 1547"]
  C21 --> C21R3["eval/results.json<br>run/rows/1/evaluated = 30"]
  C21 --> C21R4["eval/results.json<br>run/rows/2/evaluated = 253"]
  C22["C22: It skipped 1,547 (84.5%), escalated 29, deferred 253 and kept 1."]
  C22 --> C22R1["eval/results.json<br>run/total/skipped = 1547"]
  C22 --> C22R2["eval/results.json<br>run/total/escalated = 29"]
  C22 --> C22R3["eval/results.json<br>run/total/deferred = 253"]
  C22 --> C22R4["eval/results.json<br>run/total/kept = 1"]
  C22 --> C22R5["eval/RESULTS.md<br>contains | The whole live run | 1830 | 1547 | 29 | 253 | 1 | 1547 of 1830 (84.5%) |"]
  C23["C23: The 253 deferred postings are remembered ones that were not looked up."]
  C23 --> C23R1["eval/results.json<br>run/rows/2/deferred = 253"]
  C23 --> C23R2["eval/RESULTS.md<br>contains | remembered, not in the capture, not looked up | 253 | 0 | 0 | 253 | 0 | 0 of 253 (0.0%) |"]
  C24["C24: The 30 postings of the capture that the agent did not skip, 29 escalated and 1 kept, form the queue, in the filter's rank order, in 4 batches of up to 8"]
  C24 --> C24R1["proposals/queue-2026-12-11-live-1.json<br>items (count) = 30"]
  C24 --> C24R2["proposals/queue-2026-12-11-live-1.json<br>batch_size = 8"]
  C24 --> C24R3["evidence/live/2026-12-11-R5-plan.txt<br>contains queue: 30 postings the agent does not skip, in 4 batches of up to 8"]
  C24 --> C24R4["jobwatch/propose.py<br>contains the queue of postings the agent does not skip, in the filter's rank order"]
  C24 --> C24R5["eval/results.json<br>run/rows/0/escalated = 29"]
  C24 --> C24R6["eval/results.json<br>run/rows/0/kept = 1"]
  C25["C25: Proposal P-2026-12-11-1 put the first batch of 8 to the gate."]
  C25 --> C25R1["proposals/P-2026-12-11-1.json<br>batch/size = 8"]
  C25 --> C25R2["evidence/live/2026-12-11-proposal-1-gate-check.txt<br>contains gate P-2026-12-11-1: ESCALATED"]
  C26["C26: Seven of the 8 carry hedged sponsorship wording, which the gate always escalates."]
  C26 --> C26R1["proposals/P-2026-12-11-1.json<br>items/0/checks/authorization/status = hedged"]
  C26 --> C26R2["proposals/P-2026-12-11-1.json<br>items/1/checks/authorization/status = hedged"]
  C26 --> C26R3["proposals/P-2026-12-11-1.json<br>items/2/checks/authorization/status = hedged"]
  C26 --> C26R4["proposals/P-2026-12-11-1.json<br>items/3/checks/authorization/status = hedged"]
  C26 --> C26R5["proposals/P-2026-12-11-1.json<br>items/4/checks/authorization/status = hedged"]
  C26 --> C26R6["proposals/P-2026-12-11-1.json<br>items/5/checks/authorization/status = hedged"]
  C26 --> C26R7["proposals/P-2026-12-11-1.json<br>items/6/checks/authorization/status = hedged"]
  C26 --> C26R8["jobwatch/gate.py<br>contains - ESCALATED: qualified or conflicting sponsorship wording (#quot;hedged#quot; or #quot;ambiguous#quot;)."]
  C27["C27: The gate's check at 11:30:56 escalated it."]
  C27 --> C27R1["evidence/live/2026-12-11-proposal-1-gate-check.txt<br>contains $ date: 2026-12-11 11:30:56 EST"]
  C27 --> C27R2["evidence/live/2026-12-11-proposal-1-gate-check.txt<br>contains gate P-2026-12-11-1: ESCALATED"]
  C28["C28: The student approved it (D-2026-12-11-1, decided at 2026-12-11T16:37:02Z), and the gate escalated it again: an approval cannot override hedged wording."]
  C28 --> C28R1["proposals/decisions/D-2026-12-11-1.json<br>contains #quot;verdict#quot;: #quot;approve#quot;"]
  C28 --> C28R2["proposals/decisions/D-2026-12-11-1.json<br>decided_at = 2026-12-11T16:37:02Z"]
  C28 --> C28R3["proposals/decisions.jsonl<br>contains #quot;decision_id#quot;: #quot;D-2026-12-11-1#quot;, #quot;gate_ran_at#quot;: #quot;2026-12-11T16:37:02Z#quot;, #quot;outcome#quot;: #quot;ESCALATED#quot;"]
  C29["C29: Nothing was published."]
  C29 --> C29R1["proposals/decisions.jsonl<br>contains #quot;proposal_id#quot;: #quot;P-2026-12-11-1#quot;, #quot;published#quot;: null"]
  C30["C30: Proposal P-2026-12-11-2 put the batch's eighth posting to the gate alone: Databricks 8546367002, AI Engineer – Forward Deployed Engineering (AI FDE), in the United States, paying $182,000 — $250,208 USD, and silent about sponsorship."]
  C30 --> C30R1["proposals/queue-2026-12-11-live-1.json<br>items/7/key = 8546367002"]
  C30 --> C30R2["proposals/P-2026-12-11-2.json<br>items/0/key = 8546367002"]
  C30 --> C30R3["proposals/P-2026-12-11-2.json<br>items/0/title = AI Engineer – Forward Deployed Engineering (AI FDE)"]
  C30 --> C30R4["proposals/P-2026-12-11-2.json<br>items/0/location = United States"]
  C30 --> C30R5["proposals/P-2026-12-11-2.json<br>items/0/checks/pay/passage = $182,000 — $250,208 USD"]
  C30 --> C30R6["proposals/P-2026-12-11-2.json<br>items/0/checks/authorization/status = silent"]
  C31["C31: The student approved it and acknowledged the silence (D-2026-12-11-2, decided at 2026-12-11T16:37:09Z)."]
  C31 --> C31R1["proposals/decisions/D-2026-12-11-2.json<br>contains #quot;verdict#quot;: #quot;approve#quot;"]
  C31 --> C31R2["proposals/decisions/D-2026-12-11-2.json<br>contains #quot;acknowledged#quot;: [ #quot;greenhouse/databricks 8546367002#quot; ]"]
  C31 --> C31R3["proposals/decisions/D-2026-12-11-2.json<br>decided_at = 2026-12-11T16:37:09Z"]
  C32["C32: The gate approved it and published `approved/P-2026-12-11-2.md`, once."]
  C32 --> C32R1["proposals/decisions.jsonl<br>contains #quot;outcome#quot;: #quot;APPROVED#quot;, #quot;proposal_fingerprint#quot;: #quot;dff876248fc99739d9b16b11d2399dcb331bab6a1e58d3f05796e58bc492c81b#quot;, #quot;proposal_id#quot;: #quot;P-2026-12-11-2#quot;, #quot;published#quot;: #quot;approved/P-2026-12-11-2.md#quot;"]
  C32 --> C32R2["approved/P-2026-12-11-2.md<br>contains # Approved list P-2026-12-11-2"]
  C33["C33: A second decision under the ID D-2026-12-11-2, a refusal, was turned away: a decision ID is single-use, and the approval stood."]
  C33 --> C33R1["evidence/live/2026-12-11-decisions-as-pasted.txt<br>contains refused: proposals/decisions/D-2026-12-11-2.json exists; a decision ID is single-use"]
  C33 --> C33R2["evidence/live/2026-12-11-decisions-as-pasted.txt<br>contains --decision-id D-2026-12-11-2 --verdict refuse"]
  C33 --> C33R3["proposals/decisions.jsonl<br>contains #quot;outcome#quot;: #quot;APPROVED#quot;, #quot;proposal_fingerprint#quot;: #quot;dff876248fc99739d9b16b11d2399dcb331bab6a1e58d3f05796e58bc492c81b#quot;"]
  C34["C34: The one approved posting had a successful lookup within the approval window"]
  C34 --> C34R1["proposals/P-2026-12-11-2.json<br>contains #quot;status#quot;: #quot;live#quot;, #quot;checked_at#quot;: #quot;2026-12-11T16:27:45Z#quot;"]
  C34 --> C34R2["proposals/decisions.jsonl<br>contains #quot;outcome#quot;: #quot;APPROVED#quot;, #quot;proposal_fingerprint#quot;: #quot;dff876248fc99739d9b16b11d2399dcb331bab6a1e58d3f05796e58bc492c81b#quot;"]
  C34 --> C34R3["jobwatch/gate.py<br>contains LIVENESS_LIMIT = dt.timedelta(hours=6)"]
  C35["C35: it answered 200 at its own address at 2026-12-11T16:27:45Z, and the decision at 2026-12-11T16:37:09Z came inside the 6-hour limit."]
  C35 --> C35R1["runs/2026-12-11-shortlist-1/trace.json<br>items/7/status = 200"]
  C35 --> C35R2["proposals/P-2026-12-11-2.json<br>items/0/checks/live/checked_at = 2026-12-11T16:27:45Z"]
  C35 --> C35R3["proposals/decisions/D-2026-12-11-2.json<br>decided_at = 2026-12-11T16:37:09Z"]
  C35 --> C35R4["jobwatch/gate.py<br>contains LIVENESS_LIMIT = dt.timedelta(hours=6)"]
  C36["C36: The recheck receipts compare R6 with both proposals (`proposals/rechecks/`)."]
  C36 --> C36R1["proposals/rechecks/2026-12-11-recheck-1--P-2026-12-11-1.json<br>contains #quot;id#quot;: #quot;P-2026-12-11-1#quot;"]
  C36 --> C36R2["proposals/rechecks/2026-12-11-recheck-1--P-2026-12-11-1.json<br>contains #quot;run_id#quot;: #quot;2026-12-11-recheck-1#quot;"]
  C36 --> C36R3["proposals/rechecks/2026-12-11-recheck-1--P-2026-12-11-2.json<br>contains #quot;id#quot;: #quot;P-2026-12-11-2#quot;"]
  C36 --> C36R4["proposals/rechecks/2026-12-11-recheck-1--P-2026-12-11-2.json<br>contains #quot;run_id#quot;: #quot;2026-12-11-recheck-1#quot;"]
  C37["C37: Every posting in both came back unchanged: open, naming itself, with the content hash the decisions were made on."]
  C37 --> C37R1["proposals/rechecks/2026-12-11-recheck-1--P-2026-12-11-1.json<br>items/0/result = unchanged"]
  C37 --> C37R2["proposals/rechecks/2026-12-11-recheck-1--P-2026-12-11-1.json<br>items/1/result = unchanged"]
  C37 --> C37R3["proposals/rechecks/2026-12-11-recheck-1--P-2026-12-11-1.json<br>items/2/result = unchanged"]
  C37 --> C37R4["proposals/rechecks/2026-12-11-recheck-1--P-2026-12-11-1.json<br>items/3/result = unchanged"]
  C37 --> C37R5["proposals/rechecks/2026-12-11-recheck-1--P-2026-12-11-1.json<br>items/4/result = unchanged"]
  C37 --> C37R6["proposals/rechecks/2026-12-11-recheck-1--P-2026-12-11-1.json<br>items/5/result = unchanged"]
  C37 --> C37R7["proposals/rechecks/2026-12-11-recheck-1--P-2026-12-11-1.json<br>items/6/result = unchanged"]
  C37 --> C37R8["proposals/rechecks/2026-12-11-recheck-1--P-2026-12-11-1.json<br>items/7/result = unchanged"]
  C37 --> C37R9["proposals/rechecks/2026-12-11-recheck-1--P-2026-12-11-2.json<br>items/0/result = unchanged"]
  C37 --> C37R10["proposals/rechecks/2026-12-11-recheck-1--P-2026-12-11-2.json<br>contains #quot;content_sha256#quot;: { #quot;proposed#quot;: #quot;e2ce9d99a422fe9ab10e5343c6f48c0018e93d1c87c0cf436394acef02ec6d32#quot;, #quot;now#quot;: #quot;e2ce9d99a422fe9ab10e5343c6f48c0018e93d1c87c0cf436394acef02ec6d32#quot; }"]
  C37 --> C37R11["proposals/rechecks/2026-12-11-recheck-1--P-2026-12-11-2.json<br>contains #quot;fingerprint#quot;: #quot;dff876248fc99739d9b16b11d2399dcb331bab6a1e58d3f05796e58bc492c81b#quot;"]
  C37 --> C37R12["proposals/rechecks/2026-12-11-recheck-1--P-2026-12-11-1.json<br>contains #quot;fingerprint#quot;: #quot;0e6adf12fbe3142d2a24f533b959274353b83012e2249a23089c649d5fdc47f5#quot;"]
  C37 --> C37R13["proposals/decisions.jsonl<br>contains #quot;decision_fingerprint#quot;: #quot;0e6adf12fbe3142d2a24f533b959274353b83012e2249a23089c649d5fdc47f5#quot;"]
  C37 --> C37R14["proposals/decisions.jsonl<br>contains #quot;decision_fingerprint#quot;: #quot;dff876248fc99739d9b16b11d2399dcb331bab6a1e58d3f05796e58bc492c81b#quot;"]
  C38["C38: The approved posting answered at 2026-12-11T21:06:51Z, so no revised proposal goes back to the student."]
  C38 --> C38R1["proposals/rechecks/2026-12-11-recheck-1--P-2026-12-11-2.json<br>items/0/checked_at = 2026-12-11T21:06:51Z"]
  C38 --> C38R2["proposals/rechecks/2026-12-11-recheck-1--P-2026-12-11-2.json<br>contains #quot;next#quot;: #quot;every posting came back unchanged: the proposal, as fingerprinted, still describes them#quot;"]
  C39["C39: Before any live request, the student predicted (`failure/PREDICTION.md`, committed at 09:42:07) that the shortlist #quot;can mark a posting as open when it picks up a valid HTTP 200 response for a different posting#quot;, and that comparing the planned ID with the ID inside the saved answer would catch it."]
  C39 --> C39R1["approvals/APPROVALS.md<br>contains after the student's prediction was committed (`7e6fbb72`, 09:42:07 EST)"]
  C39 --> C39R2["evidence/live/2026-12-11-R3-live-1.txt<br>contains $ date: 2026-12-11 09:42:38 EST"]
  C39 --> C39R3["failure/PREDICTION.md<br>contains I expect the shortlist can mark a posting as open when it picks up a valid HTTP 200 response for a different posting."]
  C39 --> C39R4["failure/PREDICTION.md<br>contains My independent check will read the expected posting ID from the lookup plan and compare it by hand with the id in the raw JSON."]
  C40["C40: At 11:44:15 the failure was triggered on purpose, in a labelled copy of R5 (`failure/planted/`)."]
  C40 --> C40R1["evidence/failure/2026-12-11-trigger.txt<br>contains $ date: 2026-12-11 11:44:15 EST"]
  C40 --> C40R2["evidence/failure/2026-12-11-trigger.txt<br>contains # PLANTED: the predicted failure, triggered on purpose, offline"]
  C41["C41: The saved answer for Databricks 8546367002 was replaced by R4's answer for Databricks 8324875002, the trace was given that answer's SHA-256, and the trigger left the record's outcome as open."]
  C41 --> C41R1["evidence/failure/2026-12-11-trigger.txt<br>contains PLANTED greenhouse/databricks 8546367002: answer c545631910d6… replaced by 5ae10726b994… (8324875002's own, from runs/2026-12-11-lookups-1/raw/greenhouse-databricks-8324875002.body.gz); outcome left as open"]
  C41 --> C41R2["failure/planted/runs/PLANTED-2026-12-11-shortlist-1/trace.json<br>items/7/outcome = open"]
  C41 --> C41R3["failure/trigger.py<br>contains outcome=#quot;open#quot;"]
  C55["C55: The agent's own lookup would not have written that outcome: it records a 200 answer that names another posting as unverified."]
  C55 --> C55R1["jobwatch/lookup.py<br>contains unverified: the answer names posting"]
  C55 --> C55R2["tests/test_lookup.py<br>contains def test_a_200_whose_id_differs_from_the_key_is_unverified"]
  C55 --> C55R3["evidence/test-runs/2026-12-11-pause-GREEN.txt<br>contains test_a_200_whose_id_differs_from_the_key_is_unverified (tests.test_lookup.RunTest.test_a_200_whose_id_differs_from_the_key_is_unverified) ... ok"]
  C56["C56: What the planted record tests is a change made after the run to a saved answer and its trace together: the proposal's liveness check reads the trace's outcome and does not reopen the saved answer."]
  C56 --> C56R1["jobwatch/postingchecks.py<br>contains Liveness takes the lookup run's recorded outcome"]
  C56 --> C56R2["jobwatch/postingchecks.py<br>contains It does not reopen the saved answer."]
  C56 --> C56R3["evidence/failure/2026-12-11-trigger.txt<br>contains proposal P-PLANTED-2026-12-11-1: the agent's live check says live, checked 2026-12-11T16:27:45Z, evidence failure/planted/runs/PLANTED-2026-12-11-shortlist-1/raw/"]
  C42["C42: The lookup check (`checks/lookup_check.py`, which imports nothing from the agent) flagged the record, named both postings, and failed with exit 1."]
  C42 --> C42R1["evidence/failure/2026-12-11-trigger.txt<br>contains FLAG greenhouse/databricks 8546367002: recorded open, but the saved answer names posting 8324875002"]
  C42 --> C42R2["evidence/failure/2026-12-11-trigger.txt<br>contains FAIL: 1 recorded outcome(s) in failure/planted/runs/PLANTED-2026-12-11-shortlist-1 not supported by the plan and the saved answers exit=1"]
  C42 --> C42R3["evidence/test-runs/2026-12-11-lookup-check-GREEN.txt<br>contains test_the_script_imports_no_jobwatch_code (tests.test_lookup_check.LookupCheckTest.test_the_script_imports_no_jobwatch_code) ... ok"]
  C43["C43: The same check passes R4 (32 records), R5 (8) and R6 (8)."]
  C43 --> C43R1["evidence/live/2026-12-11-lookup-check-R4-R5.txt<br>contains PASS: every recorded outcome in runs/2026-12-11-lookups-1 agrees with its plan and its saved answer"]
  C43 --> C43R2["evidence/live/2026-12-11-lookup-check-R4-R5.txt<br>contains PASS: every recorded outcome in runs/2026-12-11-shortlist-1 agrees with its plan and its saved answer"]
  C43 --> C43R3["evidence/live/2026-12-11-lookup-check-R6.txt<br>contains PASS: every recorded outcome in runs/2026-12-11-recheck-1 agrees with its plan and its saved answer"]
  C43 --> C43R4["runs/2026-12-11-lookups-1/trace.json<br>items (count) = 32"]
  C43 --> C43R5["runs/2026-12-11-shortlist-1/trace.json<br>items (count) = 8"]
  C43 --> C43R6["runs/2026-12-11-recheck-1/trace.json<br>items (count) = 8"]
  C44["C44: The gate did not catch the planted record: it deferred that proposal only because no decision had been made and the silence was not acknowledged."]
  C44 --> C44R1["failure/planted/proposals/decisions.jsonl<br>contains #quot;outcome#quot;: #quot;DEFERRED#quot;, #quot;proposal_fingerprint#quot;: #quot;0a6445efe213f79510f95bd10aa8dcdaaa12127f52c278b78f2911ccd157fee6#quot;"]
  C44 --> C44R2["failure/planted/proposals/decisions.jsonl<br>contains #quot;reasons#quot;: [#quot;awaiting the approver's decision#quot;, #quot;greenhouse/databricks 8546367002: sponsorship unknown and not acknowledged in the decision#quot;]"]
  C45["C45: The recovery followed the student's prediction."]
  C45 --> C45R1["failure/PREDICTION.md<br>contains I’ll hold the batch. If I can get matching evidence for the correct posting, I’ll rebuild the proposal and rerun the check before I take a fresh approval decision."]
  C45 --> C45R2["failure/planted/proposals/decisions.jsonl<br>contains #quot;outcome#quot;: #quot;DEFERRED#quot;, #quot;proposal_fingerprint#quot;: #quot;0a6445efe213f79510f95bd10aa8dcdaaa12127f52c278b78f2911ccd157fee6#quot;"]
  C45 --> C45R3["evidence/failure/2026-12-11-rebuild.txt<br>contains id inside the saved answer: 8546367002"]
  C45 --> C45R4["evidence/failure/2026-12-11-rebuild.txt<br>contains PASS: every recorded outcome in runs/2026-12-11-shortlist-1 agrees with its plan and its saved answer"]
  C45 --> C45R5["failure/planted/proposals/decisions/D-PLANTED-2026-12-11-2.json<br>contains #quot;verdict#quot;: #quot;approve#quot;"]
  C46["C46: At 16:02:45 the proposal was rebuilt from R5's own answer for 8546367002 (P-PLANTED-2026-12-11-2), and the lookup check, rerun on that evidence, passed."]
  C46 --> C46R1["evidence/failure/2026-12-11-rebuild.txt<br>contains $ date: 2026-12-11 16:02:45 EST"]
  C46 --> C46R2["evidence/failure/2026-12-11-rebuild.txt<br>contains evidence: runs/2026-12-11-shortlist-1/raw/greenhouse-databricks-8546367002.body.gz c545631910d607e8688b3a69c9dbf69c5dd2502b1d5f89f6796625509d3bc27e"]
  C46 --> C46R3["evidence/failure/2026-12-11-rebuild.txt<br>contains id inside the saved answer: 8546367002"]
  C46 --> C46R4["evidence/failure/2026-12-11-rebuild.txt<br>contains PASS: every recorded outcome in runs/2026-12-11-shortlist-1 agrees with its plan and its saved answer"]
  C46 --> C46R5["failure/planted/proposals/P-PLANTED-2026-12-11-2.json<br>items/0/key = 8546367002"]
  C47["C47: The student approved the rebuilt proposal (D-PLANTED-2026-12-11-2, decided at 2026-12-11T21:24:17Z), and the gate published it under `failure/planted/approved/`, citing the matching answer."]
  C47 --> C47R1["failure/planted/proposals/decisions/D-PLANTED-2026-12-11-2.json<br>decided_at = 2026-12-11T21:24:17Z"]
  C47 --> C47R2["failure/planted/proposals/decisions/D-PLANTED-2026-12-11-2.json<br>contains #quot;verdict#quot;: #quot;approve#quot;"]
  C47 --> C47R3["evidence/failure/2026-12-11-recovery-decision-as-pasted.txt<br>contains gate P-PLANTED-2026-12-11-2: APPROVED"]
  C47 --> C47R4["failure/planted/approved/P-PLANTED-2026-12-11-2.md<br>contains live `runs/2026-12-11-shortlist-1/raw/greenhouse-databricks-8546367002.body.gz` (c545631910d6…)"]
  C48["C48: the persona, Alex Morgan, is fictional."]
  C48 --> C48R1["persona/alex_morgan.json<br>name = Alex Morgan"]
  C48 --> C48R2["persona/alex_morgan.json<br>contains #quot;fictional#quot;: true"]
  C49["C49: the board no longer serves it at that address, which is not the same as the job being filled."]
  C49 --> C49R1["runs/2026-12-11-lookups-1/raw/greenhouse-anthropic-5153924008.body.gz<br>contains {#quot;status#quot;:404,#quot;error#quot;:#quot;Job not found#quot;}"]
  C49 --> C49R2["APPROVAL.md<br>contains A 404 means the posting was unavailable at that endpoint at the recorded time."]
  C50["C50: under APPROVAL.md the student reviews the full wording of each hedged passage."]
  C50 --> C50R1["APPROVAL.md<br>contains Sponsorship language is qualified, contradictory, or unclear for the specific role. I review the full wording and decide if I need clarification from the employer’s recruiting team."]
  C51["C51: the run covers Anthropic and Databricks on Greenhouse and Linear on Ashby."]
  C51 --> C51R1["evidence/live/2026-12-11-R3-live-1.txt<br>contains greenhouse/anthropic usable jobs=707"]
  C51 --> C51R2["evidence/live/2026-12-11-R3-live-1.txt<br>contains greenhouse/databricks usable jobs=809"]
  C51 --> C51R3["evidence/live/2026-12-11-R3-live-1.txt<br>contains ashby/linear usable jobs=31"]
  classDef unsupported stroke-dasharray: 5 5
```

</details>
