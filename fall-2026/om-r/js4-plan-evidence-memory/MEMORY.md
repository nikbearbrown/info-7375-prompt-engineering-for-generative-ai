# MEMORY.md — memory with a revision rule (Chapter 12)

Code: `js4/store.py` (versioned store), `js4/memory.py` (content: JS2's
state format plus provenance), `js4/pipeline.py` (S2–S5). The plan is
PLAN.md sections 2, 4 and 7.

## 1. The format: JS2's state file, extended

`state/memory.json`. Every version is also saved as
`logs/memory_history/v<N>.json`.

```
{ "schema": "js4-memory-1",
  "version": N,                      # owned by the store, +1 per successful write
  "written_at": "...", "written_by": "<run label>:S5",
  "boards": { "<board>": {           # JS2's per-board state, same meaning
      "ats", "seen_ids", "last_fetch_ids",
      "runs": [ {run, at, status, baseline, evidence_files{path: sha256},
                 postings_in_response, new_ids, removed_ids} ] } },
  "postings": { "<board>:<id>": {
      "board", "id", "title",
      "first_seen":     {run, check, at, evidence_file, evidence_sha256},
      "last_seen_live": {run, check, at, evidence_file, evidence_sha256},
      "status": "live" | "gone",
      "status_source":  {run, check, at, evidence_file, evidence_sha256[, detail]},
      "last_check":     {..., result: "cannot_verify", detail}      # only when a check could not be made
} } }
```

**No fact without a source.** `memory.unsourced_facts()` lists every fact
that lacks `run`, `check`, `at` and `evidence_file`. The pipeline's
`S5 done` edge refuses to finish if that list is non-empty. For v1 and v2
it is empty.

## 2. The revision rule: stale writes are rejected

- **Version number.** An integer owned by the store, incremented on every
  successful write. A caller cannot set it
  (`test_caller_cannot_set_version`).
- **Stale-write rejection.** A write carries `expected_version`, the
  version its writer read. If the file has moved on, the write raises
  `StaleWrite`. The file is not touched, nothing is merged, and the
  rejection is logged to `logs/store_events.jsonl`.
- **Atomic.** Read, compare and replace happen inside one exclusive
  `fcntl.flock` on `state/.memory.json.lock`. This was PLAN.md revision R2:
  the first draft's rule, taken literally, was a check-then-act race.

**The race, constructed** (`tests/test_store.py`,
`StaleWriteRace.test_constructed_race_second_writer_rejected_file_unchanged`):

1. Workers A and B both read version 1.
2. B writes and gets version 2.
3. A writes with `expected_version=1` and gets `StaleWrite(expected=1, actual=2)`.
4. The file's bytes are identical to B's write.

`test_lock_makes_compare_and_replace_atomic` pauses writer 1 *inside*
its critical section, between the compare and the replace. It then shows
writer 2 is blocked on the lock, and afterwards rejected.

**Shown failing against wrong stores** (`logs/14_store_tests_vs_wrong_stubs.txt`):
- a store without the lock (the draft's rule) fails the atomicity test;
- a last-writer-wins store fails three tests, including the race.

**In the pipeline** (`tests/test_pipeline.py`,
`test_stale_write_between_s3_and_s5_stops_without_writing`): someone else
writes memory between S3 (which read v1) and S5. S5 is rejected. The run
stops with `logs/stopped_<label>.json`, naming both versions. PLAN.md
section 4 says S5 never retries: its checks were made against v1, and
silently re-applying them on top of v2 would record checks that were never
made against v2.

## 3. Two runs, and the real diff between them

**Run 0 → memory v1.** JS3's committed collection `20261121T132140Z`
(JS2's loop, 2026-11-21, 246 / 778 / 308 postings), with its evidence
read in place from JS3's folder (read-only). This is
`python3 -m js4.pipeline --import-js3`, in `logs/18_pipeline_run0_import_js3.txt`.
It is a **real earlier fetch, not a seeded one**. It was made by JS3 nine
days ago, not by a JS4 collection, and every fact from it is sourced
`js3-20261121T132140Z`.

**Run 1 → memory v2.** A live JS4 collection, `20261130T091131Z`
(`logs/03_collect_run1_live.txt`: 244 / 770 / 301). Processed by
`logs/19_pipeline_run1_live.txt`.

Real diff (`python3 tools/memory_diff.py 1 2`, `logs/20_memory_diff_v1_v2.txt`):

| board | seen v1 | seen v2 | last fetch v1 | last fetch v2 | new | removed |
|---|---|---|---|---|---|---|
| gitlab | 246 | 264 | 246 | 244 | 18 | 20 |
| palantir | 308 | 309 | 308 | 301 | 1 | 8 |
| stripe | 778 | 830 | 778 | 770 | 52 | 60 |

Posting level: 71 added, **88 live → gone**, 1,244 still live with
`last_seen_live` refreshed to run 1.

**Run 2 → memory v3.** A second live collection was scheduled for about
3 hours after run 1. See section 5, filled in after it ran.

**A note on the first pass.** v1 and v2 were first written before the
store kept history snapshots. I then added snapshotting (a test first, in
`tests/test_store.py::test_every_version_is_snapshotted`), moved the
first pass's outputs to `logs/first_pass_no_snapshots/` and re-ran both
from scratch. The re-run v2 is identical to the first pass's v2 except
`written_at`. That comparison was printed when it ran, and the command is
in FRICTIONAL.md entry 4.

## 4. "Fresh is not true" — a REAL case, not seeded

Memory v1 lists **gitlab `8621733002`, "Senior Backend Engineer, AI
Engineering: Chat"** as `live`, sourced to run `js3-20261121T132140Z`
(2026-11-21T13:21:40Z, `gitlab_20261121T132140Z.json`). That is the same
posting about which JS3's real Claude shortlist claimed "The role is
remote", with the quote `'Remote-Global'` labeled supported.

- **Check 1 in run 1:** the id is absent from the 244-id gitlab fetch at
  2026-11-30T09:11:31Z. Memory v2 records `status: gone`, `status_source:
  {run: 20261130T091131Z, check: live}`.
- **Independent confirmation, by a different endpoint:** Greenhouse's
  single-job endpoint returns **HTTP 404** for `8621733002` (and for
  `8638232002`). The live control `8704363002` returns 200
  (`logs/21_confirm_gone_single_job_endpoint.txt`, 2026-11-30T09:23:12Z).
- **What would have been said without the check:** JS2's own run-1 report
  says `"removed": []` for all three boards (`logs/run_20261130T091131Z.json`).
  JS2's state in this project was a fresh baseline, so JS2's removal
  detection had nothing to compare against. Memory v1 still said "live".
  JS3's shortlist file still says the remote claim is grounded. Every one
  of those records is fresh on its own terms, and none is true today.

This one posting is the case I name. The same check found 87 more like it
(gitlab 20, stripe 60, palantir 8), none seeded.

Check 2 on the same run found a mirror image. JS2's report calls **every**
posting not-new, because it was JS2's baseline in this folder. Memory v1
says three of run 1's seven relevant postings are new since 2026-11-21:
gitlab `8940982002`, `8556658002`, `8937275002`. Check 2 marks those three
`contradicted` and the other four `supported`.

## 5. Run 2

A second **live** collection ran at 2026-11-30T12:11:46Z, three hours
after run 1. It used JS2's loop unchanged, exited `finished`, and made 6 of
15 requests (`logs/28_collect_run2_live.txt`, `logs/run_20261130T121146Z.json`).
The pipeline read memory v2 and wrote **v3** (`logs/29_pipeline_run2_memory_v3.txt`).
The diff is `python3 tools/memory_diff.py 2 3` (`logs/30_memory_diff_v2_v3.txt`):

| board | fetch v2 | fetch v3 | new | removed |
|---|---|---|---|---|
| gitlab | 244 | 243 | 0 | 1 |
| stripe | 770 | 772 | 2 | 0 |
| palantir | 301 | 301 | 0 | 0 |

- **live → gone: 1.** gitlab `8926653002`, "Renewals Manager - Italy/
  Spain". Check 1 marked it `gone` because the id is absent from run 2's
  243 ids. It was not confirmed through the single-job endpoint; FRICTIONAL
  entry 6 allowed only one bounded confirmation, and it was spent on run 1.
- **Added: 2** (stripe `8420599` and `8076652`). The filter rejects both on
  rule 1 (`logs/filter_20261130T121146Z.json`).
- **Refreshed: 1,314** postings still live, with `last_seen_live` updated.
  1,314 + 1 = 1,315, which is every posting v2 listed as live.
- **Check 2: 7 of 7 supported.** JS2's report and memory v2 agree on every
  relevant posting. Run 1's 3 contradictions do not recur. That is
  expected: JS2's state in this folder is no longer a baseline, so JS2's
  own `removed` list (1 id) now matches memory's.
- **Provenance:** `memory.unsourced_facts` on v3 returns 0.

**What this shows, and what it doesn't.** Two real runs three hours apart
moved very little (3 postings out of about 1,316). The large finding is
still run 1's 88 removals, which spanned 9 days. Run 2 shows that the
mechanism keeps working on an ordinary incremental update. It does not add
a second dramatic case.
