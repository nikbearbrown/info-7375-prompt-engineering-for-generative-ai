# FRICTIONAL.md – Where the Build Pushed Back

## Job-Search Agent 4

**Student:** Shubham Bagwe

### 1. Rechecking C1 after the independent review

**Date:** December 01, 2026
**Trace:** `PLAN.md` v0.2; saved Stripe snapshots from November 9 and November 11. Commands: `jq`, `comm`, `wc -l`.

Claude's fresh reviewer raised C1 on November 29. I wanted to check the underlying counterexample myself before draftings the revised plan.

I counted the jobs in both snapshots using `jq`, compared their sorted IDs with `comm`, and counted the resulting dropped-ID output with `wc -l`. The comparison produced 18 IDs present on November 9 but absent on November 11, despite the per-job check limit being 15.

I also corrected my own earlier description of the commands: `wc -l` counted the output from `comm`, not the two original files. That distinction matters because the commands establish different things.

**Claude's contribution and my decision:** Claude's reviewer identified the counterexample. I checked the data, corrected my inaccurate description of `wc -l`, and drafted the v0.2 plan based on claude reviewer critics.

**Still unresolved:** The comparison establishes disappearance between two snapshots, not permanent closure. The missing postings could have been hidden or temporarily absent.

### 2. Finding out whether `6570259` really returned

**Date:** December 6, 2026
**Trace:** `data/js4/days/2026-11-30/2026-11-30T00-51-50Z/gh/raw/greenhouse-stripe.json`; command: `jq '.jobs[].id' ... | grep -x 6570259`.

I initially described `6570259` as having reappeared on the later board without checking the exact saved output. That wording was too broad, so I went back to the ID itself.

I ran:

`jq '.jobs[].id' data/js4/days/2026-11-30/2026-11-30T00-51-50Z/gh/raw/greenhouse-stripe.json | grep -x 6570259`

The command printed `6570259`. This established that the ID appeared in the November 30 output. It was absent from the November 11 snapshot; I did not claim it returned on November 11.

**Claude's contribution and my decision:** I changed the earlier wording after checking the saved data. I accepted the narrower claim that this particular ID appeared again by November 30, not a claim that all missing jobs returned.

**Still unresolved:** One returning ID does not tell me how often missing postings return or whether the other 17 IDs are permanently gone.

### 3. Separating the live memory history from the staged replay

**Date:** December 6, 2026
**Trace:** `data/js4/memory/writes.jsonl`; command: `cat data/js4/memory/writes.jsonl`.

I wanted to establish whether stale-write rejection happened only in the staged premortem or also during the actual live runs. Reading the live log showed it happened in both.

On day 1, Greenhouse's write based on v0001 was rejected after Ashby wrote v0002; Greenhouse then rebased and was accepted as v0003. On day 2, Greenhouse's write based on v0003 was rejected after Ashby wrote v0004; Greenhouse then rebased and was accepted as v0005.

I had initially described the write history too loosely. I corrected the wording to identify the Greenhouse write based on v0003 as the rejected write, rather than calling it a "v0003 write."

**Claude's contribution and my decision:** Claude implemented and ran the watchers. I read the live log myself and changed the description to distinguish the base version of the rejected write from the version that was later accepted. I also kept the live history separate from the premortem copy because matching version numbers do not mean they are the same files.

**Still unresolved:** These logs establish the recorded outcomes of two runs. They do not prove that every possible concurrent-write ordering is safe.

### 4. Reading the premortem result without claiming I ran it

**Date:** December 6, 2026
**Trace:** `data/js4/premortem/2026-11-30T00-53-02Z/`; `writes.jsonl` and `premortem_result.json`.

The premortem trigger was run by Claude on a copy of memory. I inspected its saved output afterward. I wanted to understand what the replay demonstrated without presenting it as a live run or as something I had executed.

I read the premortem write log and queried the saved result:

`jq '{ashby_keys_in_v4, ashby_records_the_rejected_write_would_have_reverted, v5_keeps_all_v4_ashby_records, status_changes_v3_to_v5_besides_injected}' data/js4/premortem/2026-11-30T00-53-02Z/premortem_result.json`

The result records 237 Ashby records in v0004, says the rejected write would have reverted those 237 records, confirms v0005 retained all v0004 Ashby records, and reports no other status changes besides the injected posting's arrival.

**Claude's contribution and my decision:** Claude implemented and ran the staged trigger and computed the result. I inspected the saved output and kept the description explicitly labelled as a seeded replay on a copy. I did not claim to have executed the trigger or independently recomputed the 237-record comparison.

**Still unresolved:** This is one replay, one injected wording, and one model call. It does not establish resistance to every prompt injection or safety under every live concurrency scenario.

### 5. Testing the same-owner memory conflict case

**Date:** December 6, 2026
**Trace:** `tests/js4/test_memory.py`; command: `uv run pytest -q tests/js4/test_memory.py -k own_keys`.

The stale-write logs showed that a write could be rejected and rebased when another watcher changed different keys. I also wanted to check the case where the newer version had changed keys owned by the same watcher.

I ran the `own_keys` test. The result was 1 passed, 10 deselected. The passing test was `test_rebase_stops_when_newer_version_changed_own_keys`.

**Claude's contribution and my decision:** Claude helped me write the test. I ran it and checked the result. I accepted the passing result as evidence for this particular conflict case, but did not describe the test as proof of every possible memory conflict.

**Still unresolved:** One passing test cannot establish correctness for every conflict shape or interleaving.

### 6. Keeping the check limit at 15 despite the backlog

**Date:** December 6, 2026
**Trace:** `PLAN.md` §6; day-1 and day-2 saved run evidence; `max_per_job_checks=15`.

The remaining backlog made me reconsider whether the per-job check budget should increase. Day 1 left 170 Greenhouse postings unchecked; day 2 left 175. The backlog had not cleared.

Claude's plan retained 15 as the starting limit and identified the remaining unchecked postings as an open issue. I considered increasing the limit, but chose to keep `max_per_job_checks=15` unchanged for future runs. I made that choice knowing that the backlog remained, rather than implying that every missing posting had been checked.

**Claude's contribution and my decision:** I retained Claude's starting value of 15 instead of changing it to make the backlog appear smaller. The decision was mine; the plan's recorded backlog and request-budget constraints informed it.

**Still unresolved:** The unchecked backlog may persist or grow. Prioritizing the oldest missing postings first helps decide what to check next, but does not guarantee that all missing postings will be checked or that their status is current.

**Overall reflection:** The most useful part of reviewing JS4 was catching the difference between a plausible explanation and a claim I could personally support. I corrected my own descriptions of the C1 count and the returning posting ID, distinguished live memory writes from the staged premortem, and ran the conflict test which Claude had helped me write. Claude built and ran much of the system, but I had to decide what I could verify, what I was willing to adopt, and what remained uncertain. Keeping the budget at 15 also meant accepting an unresolved backlog rather than hiding the trade-off.
