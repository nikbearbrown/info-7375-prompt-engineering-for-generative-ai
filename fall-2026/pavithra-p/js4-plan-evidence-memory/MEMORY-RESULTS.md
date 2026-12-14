# Memory: versions, the stale write, the two-day diff, and where each fact came from

Pavithra Prasad · INFO 7375 · JS4 · Day 1 added 2026-12-05, Day 2 added 2026-12-06 (section 5). Times are UTC unless marked ET.

The rule is in PLAN.md section 7 and `agent4/memory.py`: memory is a series of complete files `memory/state.v<n>.json`; a writer that read version n creates version n+1 with a hard link, which fails if n+1 already exists (stop R4). The notes are inside the same file.

## 1. The versions

| Version | Written by | Written at (UTC) | Run | Postings | Notes | sha256 (first 16) |
|---|---|---|---|---:|---:|---|
| v1 | seed (I0, SEEDED) | 2026-12-05 23:18:14 | day0-seed | 589 | 1 | `8fa38ae313671a83` |
| v2 | watcher A | 2026-12-05 23:18:19 | Day 1, `20261205T231819Z` | 607 | 2 | `25f2f7c16ae78fab` |
| v3 | watcher B | 2026-12-05 23:18:19 | Day 1, `20261205T231819Z` | 646 | 7 | `a7cac9e3a1bd0a51` |
| v4 | watcher B | 2026-12-07 01:58:23 | Day 2, `20261207T015823Z` | 646 | 12 | `198a1bbf8e01a540` |
| v5 | watcher A | 2026-12-07 01:58:23 | Day 2, `20261207T015823Z` | 646 | 13 | `1254937efeb9db0f` |

Day 2 ran on Sunday 2026-12-06 at 20:58 ET, which is 2026-12-07 in UTC. The written-at time of a version is its run's start time.

v1 holds Day 0: my JS3 run of 2026-11-25, loaded from the saved responses after their sha256 matched JS3 commit `3ba9255`. Every fact in v1 says "seeded Day 0".

## 2. The stale write, rejected (real, not staged)

Both watchers started at 23:18:19 and both read v1 in step S1. Watcher A finished first and created v2. Watcher B then tried to create v2 and was refused. From `runs/20261205T231819Z/trace-B.jsonl`:

```text
t=41.637  S8  write rejected: version 2 exists (state.v2.json)
t=41.664  S8  re-read version 2, re-applied only my own changes, wrote version 3
```

Nothing in this run was staged to make the conflict happen: two watchers that read the same version in S1 always conflict at S8, so every two-watcher run shows it. B's second write is not the same write retried: its input is v2, and it checked first that nothing under its own boards had changed in v2. v3 has both watchers' boards and both run records (`runs.20261205T231819Z.A` and `.B`).

Day 2 (run `20261207T015823Z`) shows it again, the other way round. Both watchers read v3 in S1 (t=0.005 and t=0.006). B had 1 lookup to make and A had 20, so B finished first. From `runs/20261207T015823Z/trace-B.jsonl` and `trace-A.jsonl`:

```text
B  t=2.936  S8  wrote version 4
A  t=5.105  S8  write rejected: version 4 exists (state.v4.json)
A  t=5.131  S8  re-read version 4, re-applied only my own changes, wrote version 5
```

The rule does not depend on which watcher finishes first.

The offline tests show the same rule with a constructed race (`tests/test_js4_memory.py`, `tests/test_js4_watchers.py`), and the premortem shows a writer killed in the middle of the write (`PREMORTEM.md` section 4).

## 3. The diff, Day 0 to Day 1 (v1 to v3)

Full file: `runs/diffs/diff-v1-v3.md`, made by `python3 -m agent4 diff 1 3`.

| Board | Day 0 jobs | Day 1 jobs |
|---|---:|---:|
| greenhouse:pinterest | 167 | 145 |
| greenhouse:figma | 143 | 132 |
| lever:spotify | 96 | 110 |
| ashby:ramp | 183 | 185 |
| lever:no-such-board | failed | failed (expected) |

* New to memory: 57 (Pinterest 12, Figma 6, Spotify 24, Ramp 15). C2's second label: 52 newly published after the Day 0 fetch, 5 published earlier.
* Listed to gone: 26 (each a 404 from the posting's own URL).
* Listed to not listed: 13 (Ramp, missing from a good list; no per-posting URL, so not gone).
* Listed to cannot tell: 35 (missing, but past the lookup budget of 20 for watcher A; stop R5).
* Postings dropped from memory: 0. Memory never drops a posting.

PLAN.md section 9 (A1) expected more missing postings than the 5-day estimate because the gap became 10 days: watcher A had 51 missing postings against a budget of 20 lookups, so the budget was reached.

## 4. Fresh is not true

Memory v1 said `greenhouse:pinterest:6894747` (Sr. Machine Learning Engineer, Applied Science) was listed. On Day 1 its own URL answered 404. Memory v3 keeps both facts:

```json
"history": [
 {"at": "2026-11-25T20:41:44Z", "status": "listed",
  "method": "seeded Day 0 (saved JS3 response, run 20261125T204144Z)",
  "source_url": "https://boards-api.greenhouse.io/v1/boards/pinterest/jobs?content=true"},
 {"at": "2026-12-05T23:18:19Z", "status": "gone",
  "method": "posting lookup, run 20261205T231819Z: HTTP 404",
  "source_url": "https://boards-api.greenhouse.io/v1/boards/pinterest/jobs/6894747?pay_transparency=true"}
]
```

25 more postings did the same on Day 1 (the table in `runs/diffs/diff-v1-v3.md`).

## 5. Day 2, and the diff from Day 1 to Day 2 (v3 to v5)

Run `20261207T015823Z`: Sunday 2026-12-06 at 20:58 ET (2026-12-07 01:58:23 to 01:58:32 UTC), 26 hours 40 minutes after Day 1. Live network, both watchers. Status: finished, 1 expected failure. Full diff: `runs/diffs/diff-v3-v5.md`, made by `python3 -m agent4 diff 3 5`.

No change was seen in the boards: each board's Day 2 list has the same sha256 as its Day 1 list.

| Board | Day 1 jobs | Day 2 jobs | sha256 of the list on both days (first 12) |
|---|---:|---:|---|
| greenhouse:pinterest | 145 | 145 | `e82264df316f` |
| greenhouse:figma | 132 | 132 | `aec4a287eba9` |
| lever:spotify | 110 | 110 | `1cde996ea2bb` |
| ashby:ramp | 185 | 185 | `717f9d78e326` |
| lever:no-such-board | failed (expected) | failed (expected) | |

This was not expected, so it was checked for a cache: the agent has no cache (every list is a new GET, saved under `evidence/raw/20261207T015823Z-*`), and a separate curl fetch of the Pinterest and Ramp lists, made outside the agent at 01:59:20 UTC, gave the same two hashes. Greenhouse's response header said "Miss from cloudfront", so that copy came from Greenhouse's server. Ramp's answer came through Cloudflare's cache, 73 seconds old, so it too was fetched at about the time of the run, not on Day 1. The curl check covered 2 of the 4 boards; for Figma and Spotify the evidence is the agent's own Day 2 fetch. The hashes and headers are saved in `evidence/curl-check-2026-12-07.txt`. No change was observed between the Day 1 and Day 2 snapshots of the four boards. Two snapshots cannot show that nothing was posted and removed in between.

What changed in memory anyway:

* Cannot tell to gone: 16. These are Day 1 postings that were missing past watcher A's lookup budget. On Day 2 watcher A spent 4 lookups on its shortlisted postings (C1) and 16 on these; all 16 answered 404.
* Still cannot tell: 19 (17 Figma, 2 Pinterest). The budget of 20 was reached again (stop R5). Watcher A looks up Pinterest first, so Figma's missing postings were not looked up on either day.
* New: 0. Listed to gone: 0. Not listed: the same 13 Ramp postings. Dropped from memory: 0.
* Claims added or re-asked: 0 (EVIDENCE.md section 6).

Over the three days, memory v5 holds 646 postings: 572 listed, 42 gone (26 on Day 1, 16 on Day 2), 19 cannot tell, 13 not listed.

### Fresh is not true, over three days

Memory v1 said `greenhouse:pinterest:8129662` (Sr. Programmatic Tech Operations Specialist) was listed. Day 1 did not call it gone: it was missing from the list but past the budget, so memory says "cannot tell" instead of a guess. Day 2 asked its own URL and got 404. Memory v5 keeps all three facts, each with its own time, source and method:

```json
"history": [
 {"at": "2026-11-25T20:41:44Z", "status": "listed",
  "method": "seeded Day 0 (saved JS3 response, run 20261125T204144Z)",
  "source_url": "https://boards-api.greenhouse.io/v1/boards/pinterest/jobs?content=true"},
 {"at": "2026-12-05T23:18:19Z", "status": "cannot tell",
  "method": "posting lookup, run 20261205T231819Z: not looked up: lookup budget or deadline reached (stop R5)",
  "source_url": "https://boards-api.greenhouse.io/v1/boards/pinterest/jobs/8129662?pay_transparency=true"},
 {"at": "2026-12-07T01:58:23Z", "status": "gone",
  "method": "posting lookup, run 20261207T015823Z: HTTP 404",
  "source_url": "https://boards-api.greenhouse.io/v1/boards/pinterest/jobs/8129662?pay_transparency=true"}
]
```

## 6. Where every remembered fact comes from

Every fact in memory is `{value, source_url, fetched_at, method}`, and S1 refuses a version where any fact lacks a source, a time or a method (stop R1; `memory.validate`). The methods used:

| Method | Meaning |
|---|---|
| seeded Day 0 (saved JS3 response, run 20261125T204144Z) | loaded by I0 from a saved response, not fetched in JS4 |
| board list, run `<id>` | in the board's list in that run |
| posting lookup, run `<id>`: HTTP 404 | the posting's own URL in that run |
| board list, run `<id>`: missing ... Ashby has no per-posting URL | not listed; cannot tell whether it is gone |
| Claude claim (`<time>`), checked by `<check>` | a claim, with the check that gave its result; stored as a claim, never as a plain fact |

## 7. The notes, and text from postings

Both watchers append to the notes inside the same version file. v3 has 7 notes: the seed note, one run note per watcher, and 4 flags. The flags are text from real postings that matched the instruction pattern list (stop R9). All 4 are false alarms: Spotify's "Who You Are" heading and Ramp's "Referral Instructions ... If you are being referred" match "you are" and "instructions". The flag only writes the note; nothing else changes, and no model call ever reads the notes. So the cost is noise, but a flag is not evidence of an attack. Day 2 added the same 4 false alarms again (v5 has 13 notes). PLAN.md section 9, A4. The real test of injection is the SIMULATED posting in `runs/20261205T231957Z-injection/` (EVIDENCE.md section 4).
