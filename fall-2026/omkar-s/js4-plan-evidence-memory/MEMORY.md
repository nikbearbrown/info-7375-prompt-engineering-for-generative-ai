# MEMORY — the shared seen-postings state (Chapter 12)

**The one notes file both watchers write:** `state/seen-postings.json` (the code is `js4/memory.py`).

**What is in `state/`:**
- `versions/` holds every accepted version, gzipped. These are immutable: re-writing one raises `FileExistsError`.
- `writes.jsonl` logs every write *attempt*, including the ones that were refused.
- `proposals/` keeps every rejected (stale) write, with its history.

**Inspect it:**
```bash
python3 -m js4.memory show
python3 -m js4.memory log
python3 -m js4.memory proposals
python3 -m js4.memory diff 2 4
python3 -m js4.memory record greenhouse:toast:8334794 2
```
Each output, as run on 2026-11-28, is saved in `evidence/outputs/memory-*.txt`.

## 1. What a record is, and where each fact came from

One record per posting, per board, and per **observation**. Every fact names the one observation it came from. An observation is one HTTP response, one computation, or one Claude call, stored once as an `obs:…` record. `python3 -m js4.memory record <key>` prints the chain:

```text
greenhouse:toast:8334794 in v4 (rev 2, written by coordinator-S9b in v4)
  claims.location   {"workplace": "hybrid", …}   <- model  observed 2026-11-28T16:57:31Z … SEEDED
                    verdict: verified (C3 structured ATS fields, checks not recorded)
  employer_published "2026-11-03T21:21:50Z"      <- board_list 200 observed 2026-11-17T06:16:31Z ingested 2026-11-28T16:57:31Z SEEDED
  filter            "keep"                       <- computed  observed 2026-11-17T06:16:31Z … SEEDED
  listed            false                        <- board_list 200 observed 2026-11-28T17:01:16Z ingested 2026-11-28T17:01:59Z
  status            "gone"                       <- posting_lookup 404 observed 2026-11-28T17:01:28Z ingested 2026-11-28T17:01:59Z
  title             "Software Engineer II, Backend"  <- board_list 200 observed 2026-11-17T06:16:31Z … SEEDED
```
(Shortened; the full output is in `evidence/outputs/memory-record-greenhouse_toast_8334794.txt`. This verdict was made under checks v1; see §5.)

**The clocks each fact carries (PLAN §2):**
- **observation:** when the source produced the bytes. For the seeded day this is the 2026-11-17 fetch, not 2026-11-28.
- **ingestion:** when memory wrote it.
- **event:** the employer's own `first_published` / `publishedAt` / `createdAt`.
- **revision:** the version and the record's `rev`.
- **Expiry (72 h, `config/budgets.json` `live_fact_expires_hours`):** a `listed`/`live` fact older than 72 h is shown as "last seen <date>", never as current (`memory.shown_status`). **Added 17:25 UTC, after the TA-style review found it was promised but not coded** (PLAN §9). The two day REPORTs were generated before that, so they do not use it. On real data:
  ```text
  $ python3 -m js4.memory record greenhouse:toast:8334794 2 --at 2026-11-28T17:01:15Z
  as a report at 2026-11-28T17:01:15Z shows it: last seen listed 2026-11-17T06:16:31Z (275 h before 2026-11-28T17:01:15Z; older than 72 h, so not shown as current)
  ```

**How each fact is labelled:**
- `kind` (`board_list`, `posting_lookup`, `computed`, `model`);
- `seeded: true/false`;
- `untrusted_text: true` on everything copied from a posting (title, url, Claude's quotes).

**Claude's claims** are stored in one of two places:
- `claims`: verified by a check against the source.
- `proposed_claims`: contradicted or not checkable, kept with the verdict. Never used as a fact.

**What this record may claim.**
- *May:* "this posting was in board X's list at the observation time", "this per-posting URL returned 404 at time T", and "Claude said X, and check C said Y". Memory verdicts record the checks version from the next run on. For days 1–2 it comes from the run named in the verdict's `src` (day 1 = v1, day 2 = v2), and day 2's `checks.jsonl` also records v2.
- *May not:* that the job exists, that its pay is right for Aarav's location, or that it is a good job.

## 2. Versions (both days)

From `python3 -m js4.memory show`:

| Version | Written by | UTC | Read version | Content (posting status counts) | Why |
|---|---|---|---|---|---|
| v0 | — | — | — | no file ("API state, not a stored null") | |
| v1 | watcher-AL | 2026-11-28 16:57:07 | v0 | listed 149 | day 1 (SEEDED), 3 boards |
| v2 | coordinator-S9b | 16:57:32 | v1 | listed 1,142 | **rebase** of G's rejected day-1 write (0 of 1,012 keys changed between v0 and v1) |
| v3 | watcher-AL | 17:01:38 | v2 | gone 10 · listed 1,149 · live 2 · not_listed_unverified 10 | day 2 (LIVE), 3 boards |
| v4 | coordinator-S9b | 17:01:59 | v3 | **gone 53 · listed 1,106 · live 7 · not_listed_unverified 159** | **rebase** of G's rejected day-2 write (0 of 1,214 keys changed between v2 and v3) |
| v5 | watcher-AL | 18:35:05 | v4 | the same counts (0 status changes) | day 3 (LIVE, run by Omkar), 3 boards |
| v6 | coordinator-S9b | 18:35:34 | v5 | the same counts | **rebase** of G's rejected day-3 write (0 of 979 keys changed between v4 and v5) |
| v7 | watcher-AL | 2026-12-06 08:07:46 | v6 | (AL's 3 boards) | day 4 (LIVE), 3 boards |
| v8 | coordinator-S9b | 08:07:59 | v7 | 117 status changes since v6 (`diff 6 8`) | **rebase** of G's rejected day-4 write (0 of 969 keys changed between v6 and v7) |

## 3. The stale write, rejected (real runs, all three days)

From `state/writes.jsonl` (`python3 -m js4.memory log`):

```text
2026-11-28T16:57:07Z  watcher-AL         read v0 current v0  accepted        1
2026-11-28T16:57:31Z  watcher-G          read v0 current v1  rejected_stale  p-2026-11-28T165731Z-watcher-G-b0-65614
2026-11-28T16:57:32Z  coordinator-S9b    read v1 current v1  accepted        2
2026-11-28T17:01:38Z  watcher-AL         read v2 current v2  accepted        3
2026-11-28T17:01:59Z  watcher-G          read v2 current v3  rejected_stale  p-2026-11-28T170159Z-watcher-G-b2-66164
2026-11-28T17:01:59Z  coordinator-S9b    read v3 current v3  accepted        4
2026-11-28T18:35:05Z  watcher-AL         read v4 current v4  accepted        5
2026-11-28T18:35:33Z  watcher-G          read v4 current v5  rejected_stale  p-2026-11-28T183533Z-watcher-G-b4-77660
2026-11-28T18:35:34Z  coordinator-S9b    read v5 current v5  accepted        6
2026-12-06T08:07:46Z  watcher-AL         read v6 current v6  accepted        7
2026-12-06T08:07:59Z  watcher-G          read v6 current v7  rejected_stale  p-2026-12-06T080759Z-watcher-G-b6-60474
2026-12-06T08:07:59Z  coordinator-S9b    read v7 current v7  accepted        8
```

**Why G was rejected.** Both watchers read the memory at S2, the moment they start. AL (3 boards, few lookups) finished first, so G's write said "I read v0" (or v2) when the file was already at v1 (v3).
- The compare happens inside an `O_CREAT|O_EXCL` lock, and the write is refused.
- The refused write is saved as a proposal. It is **not** retried by the watcher.
- The coordinator's S9b then checked, from the saved versions, that **none of G's keys changed** between G's base and the current version. Only then did it apply G's records as a new, logged write ("rebase of p-…").

That rule was decided in advance (PLAN §5). Overlapping keys go to a person instead (PREMORTEM P4). Chapter 12 says "the version check decides order, not merit". The rebase is accepted because the keys are disjoint, not because G's facts are better.

## 4. The two-day diff (v2 → v4)

From `python3 -m js4.memory diff 2 4`:

| Board | Added (new to memory) | listed → gone (404 this run) | listed → live (200 this run) | listed → not_listed_unverified | Unchanged status |
|---|---:|---:|---:|---:|---:|
| greenhouse:datadog | 46 | 12 | — | 24 | 346 |
| greenhouse:hubspotjobs | 18 | 12 | — | 4 | 123 |
| greenhouse:klaviyo | 16 | 9 | 3 | 24 | 105 |
| greenhouse:toast | 74 | 10 | — | **97** | 224 |
| lever:spotify | 25 | 10 | 1 | 5 | 72 |
| ashby:linear | — | — | — | 3 | 30 |
| ashby:webflow | 4 | — | — | 2 | 26 |
| greenhouse:webflow | — | — | — | — | — (suspect both days: 200 with 0 postings) |

**Day 1** (v0 → v2) added 1,142 records, every one marked *first observed*, not *new*.

**Day 2's counts** (from its REPORT):
- 1,113 postings collected;
- 183 new to memory, 930 still listed, 212 not listed;
- 60 lookups: 53 gone, 7 live;
- 154 lookups over the cap, recorded as `not_checked`;
- 6 Ashby rows `unknown` (no per-posting endpoint: 5 not listed, 1 kept).

**Why 97 Toast postings are `not_listed_unverified` and not `gone`.** The plan allows 12 lookups per board. Absence from a list is not evidence of removal (the review's counterexample). So 97 postings that are probably gone are recorded as *unverified*. I first wrote here that "the next run will look at 12 more". **Day 3 showed it did not**: 0 of the 159 were looked up again, because the code never re-queued them. That is now fixed (PLAN §9 row 9). Day 4 (below) is the first run with the fix: unverified postings were looked up again, for example 5 Klaviyo postings went `not_listed_unverified` → `gone` (404) and 4 Datadog/Toast postings went back to `listed`.

### Day 3 (v4 → v6): a second live look, 93 minutes later

Day 3 was run by **Omkar**, LIVE, at 18:34 UTC on the same date. It ran before he signed PLAN §11, so it is still a run of an unapproved plan.
- **What it saw:** 1,113 postings on the 7 healthy boards, all of them still listed. 0 new, 0 not listed, 0 gone. `python3 -m js4.memory diff 4 6` shows **0 status changes** on every board.
- **Lookups:** 7, all on that day's kept postings, all live (HTTP 200).
- **What it is evidence of:** the stale-write path ran a third time, so it is routine and not a one-off. And "no change in 93 minutes" is itself a finding: the day-2 churn (53 gone) happened over the 11 days before, not within the hour.
- **The gap it exposed:** see §4. A later run should look up the unverified postings again; day 3 did not, because of a bug that is fixed now.

### Day 4 (v6 → v8): a live look 8 days later, 2026-12-06 08:07 UTC

Run by Claude Code at Omkar's request, after he approved the plan (PLAN §11, 2026-11-29). His pre-run notes were frozen first (`evidence/PREDICTIONS-day4-omkar.md`, sha256 in TIMELINE).
- **What it saw:** 1,053 postings; 116 new, 6 relisted, 106 not listed. Status **INCOMPLETE** (exit 3).
- **Lookups:** 48 (41 gone by 404, 7 live); **208 over the 12-per-board cap**, recorded as `not_checked`, not `gone`.
- **`python3 -m js4.memory diff 6 8`:** 117 status changes. Gone by board: Datadog 12, Klaviyo 9 (5 of them from the re-queued unverified list), Toast 10, Spotify 10.
- **HubSpot shrank from 141 to 65 postings** (46%, below the 50% threshold). S3b marked it `suspect`, and **none of its 157 records changed**. This is the plan review's counterexample (an emptied or shrunken board must not turn into "gone") happening on a real board, and the guard held.
- **Stale write a fourth time:** G read v6, AL had written v7; G's write was rejected, kept as a proposal, and rebased as v8 (0 of 969 keys overlapped).
- **Card 5 again:** Klaviyo 8199437003's "onsite" claim is still `not_checkable` (no structured workplace field).

## 5. Fresh is not true

**Real data, not a constructed case.**

Memory **v2** was written at **2026-11-28 16:57:32 UTC**, four minutes before day 2, so it is a fresh file. It said Toast 8334794 ("Software Engineer II, Backend", kept by the filter) was **listed**. The fact inside that fresh version was **observed 2026-11-17 06:16:31 UTC**, from the seeded responses:

```text
status   "listed"   <- board_list 200 observed 2026-11-17T06:16:31Z ingested 2026-11-28T16:57:31Z SEEDED
```

On day 2 the per-posting lookup said:

```text
status   "gone"     <- posting_lookup 404 observed 2026-11-28T17:01:28Z ingested 2026-11-28T17:01:59Z
```

The version was new; the fact was 11 days old. Day 2's REPORT ("Fresh is not true") lists **53** postings that memory v2 called listed and that returned 404 the same afternoon. Among them:
- **Klaviyo 7855793003**, Day 1's highest-scoring kept posting (11.25);
- **Toast 8334794**, as predicted in PLAN §7 (prediction 1, written before the run).

**A second kind of stale truth: the checker's.** v4 still says Toast 8334794's location claim ("hybrid") is **verified**. That verdict came from checks **v1**, which Claude Code later found to be wrong (EVIDENCE §4). A fresh, accepted record can carry a verdict that a later check would reject. Worse, **none of the 30 verdicts stored in memory records which checks version made it**. Day 2's `checks.jsonl` does record v2, but that field was copied into memory only from 17:03:37, after day 2 had written memory. For a verdict in memory, the version is found through the run named in its `src` (day 1 = v1, day 2 = v2). *(Corrected ~17:50, after the third TA-style review.)* Re-verifying old verdicts is a trigger in §6; it is **not automated**.

## 6. Re-engagement triggers

Each trigger is an event, not an attitude.

| Trigger event | Earlier decision it reopens | Owner | Work that pauses | Resume condition |
|---|---|---|---|---|
| A kept posting's lookup returns 404 | "this posting reaches Aarav" | Omkar | it is not summarized and not shown as live | a later run's lookup returns 200 (it is then `live` again) |
| A stale write is rejected and its keys overlap | which watcher's observation is current | **Omkar** (`js4.memory resolve`) | that proposal stays `needs_review` | accept or reject, with a reason |
| A board is `suspect` / `incomplete` | everything memory says about that board | Omkar | no posting record of that board changes | a run where the board is healthy |
| `CHECKS_VERSION` changes | every stored verdict made under the older version | Omkar | (not enforced: a gap) | `python3 -m js4.recheck` on the runs that made them; re-write by hand. **Not automated** |
| The filter version changes | every `filter.value` in memory | Omkar | none (old values keep their `filter_version`) | a run under the new filter |
| The canary is not caught | the checker itself | Omkar | **halt** before memory is written | the checks fixed, and tests and mutants pass |

## 7. Replay: answering Chapter 12's questions from the files

| Question | Where the answer is |
|---|---|
| Which version did each worker read? | `writes.jsonl` `base_version`; `runs/<run>/<w>/trace.jsonl` step S2 |
| What depended on it? | the proposal's `upserts` (the exact records it would write) |
| What evidence challenged it? | `current_version`, and the versions between (`versions/`) |
| Who had authority? | `writer` (`watcher-*`, `coordinator-S9b`, `human:<name>`) |
| Which effects happened, and are they reversible? | only memory writes. Every earlier version is kept, so any of them can be restored by hand. The agent has no outward effect. |
| What check allowed resuming? | the proposal `history` ("0 of 1,214 keys changed between v2 and v3") |
| **Gap** | the trace records which version a watcher *read*, not which facts it *used* for each decision. That is marked here as a gap, not filled in. |
