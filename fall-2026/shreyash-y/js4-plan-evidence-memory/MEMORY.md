# MEMORY: the shared notes, their versions, the stale write, the two-day diff, and fresh-is-not-true

*Drafted by Claude Code from the files in `runs/memory/` and the two runs. Check any of it with
`python3 -m js4 notes verify`, `python3 -m js4 notes show N` and `python3 -m js4 notes diff A B`.*

## 1. The store

The seen-postings state is the shared memory both watchers write: `runs/memory/notes-vNNNN.json`
(`js4/store.py`, PLAN.md section 8).

- **Versioned and create-only.** A write creates the next version by writing a temporary file and
  linking it to `notes-v(N+1).json`; `os.link` fails if that name exists. So "is v(N+1) still free?"
  and "write it" are one atomic step in the file system, between processes — the check-then-act race
  has no gap to fall into. Nothing in `runs/memory/` is overwritten or deleted (GATE.md section 6);
  version files are created read-only.
- **A hash chain.** Each version records `parent_version` and `parent_sha256`. `notes verify` checks
  every link and every fact's source label, and every watcher runs it before reading (E2, review F12).
  Since the fix of 18:10 it also compares every version with its parent: a fact that differs without
  being in the version's `changed` list is a lost or silent update. Each new accepted attempt records
  the sha256 of the version it created, so an edit to the newest version shows too. v0001–v0004 predate
  that record; their protection is the chain and git.
- **Every attempt is kept** in `runs/memory/attempts/` — accepted, rejected as stale, refused for
  ownership, or withdrawn.

## 2. The versions (the real notes)

| Version | sha256 (first 12) | Writer | Run | Mode | written_at (UTC) | Parent | Facts changed | Postings: listed / gone / not-listed |
|---|---|---|---|---|---|---|---|---|
| v0000 | `49fe54ea7db9` | init | init-20261130T222827Z | INIT | 22:28:27 | — | 0 | 0 |
| v0001 | `7e0bae33d5e1` | A | 20261130-day1-SEEDED | SEEDED | 22:28:31 | v0000 | 304 | 302 / 0 / 0 |
| v0002 | `dba89edfa367` | B | 20261130-day1-SEEDED | SEEDED | 22:28:33 | **v0001** (re-read after a stale write) | 339 | 637 / 0 / 0 |
| v0003 | `e975b3f3c326` | A | 20261130-day2-LIVE | LIVE | 22:30:30 | v0002 | 315 | 641 / 7 / 0 |
| v0004 | `97cdd2c7494c` | B | 20261130-day2-LIVE | LIVE | 22:31:12 | v0003 | 340 | 635 / 13 / 1 |
| v0005 | `80fa238d23fc` | A | 20261206-day3-LIVE | LIVE | 00:22:40 (Dec 7 UTC) | v0004 | 328 | 641 / 21 / 7 |
| v0006 | `cbe206e8be37` | B | 20261206-day3-LIVE | LIVE | 00:22:50 (Dec 7 UTC) | **v0005** (re-read after a stale write) | 344 | 644 / 28 / 7 |

v0000–v0004 were written on 2026-11-30. v0005 and v0006 were written on the evening of 2026-12-06 EST,
which is 2026-12-07 UTC. Scratch copies made for the premortem and the injection test live under
`runs/premortem-*` and `runs/injection-*`; they never touch these five files.

## 3. The stale write, rejected

Day 1 ran with the premortem barrier (T1): both watchers read **v0000**, passed the barrier at
22:28:29Z, and wrote. Three attempt files record what happened, in order:

```text
runs/memory/attempts/2026-11-30T222831+0000-A-75960-810b17-accepted.json        base 0 -> v0001
runs/memory/attempts/2026-11-30T222833+0000-B-75961-b30f31-rejected-stale.json  base 0, v0001 already existed
runs/memory/attempts/2026-11-30T222833+0000-B-75961-f0f656-accepted.json        base 1 -> v0002
```

**Day 3 (2026-12-06, live, no barrier) raced on its own.** Both watchers read v0004. A created
v0005. B's create of v0005 was rejected as stale (`runs/memory/attempts/2026-12-07T002250+0000-B-…-rejected-stale.json`).
B re-read, compared (no overlap), and created v0006 on top of v0005. Shreyash had predicted this
before the run (`evidence/day3-predictions-by-shreyash-2026-12-06.md`).

On Day 1, B's first create failed because v0001 existed. B did not resend: it re-read v0001, recorded that 304
facts had changed since its base, all on A's boards (`runs/20261130-day1-SEEDED/B/write.json`:
`"overlap": []`), and proposed again on v0001. v0002 holds both watchers' 637 postings. The two other
outcomes of the same rule — a blind retry losing an update, and a duplicate watcher withdrawing — are
in WATCHERS.md section 3.

## 4. The revision rule, as the code applies it

| Rule (PLAN.md section 8) | Where | Shown by |
|---|---|---|
| A write names its base version; an old base is rejected and recorded | `store.propose`, `_create` | section 3; `test_a_stale_write_is_rejected...` |
| After a rejection: re-read, compare, propose again only with no overlap; otherwise withdraw | `store.commit` | T1 (accepted after re-read), T3 (withdrawn) |
| A watcher changes only its own boards | `store._check` (before any file exists); E9 | `test_the_owner_rule...`; E9 on every write |
| A fact changes only on a newer observation from a successful fetch; a failed, empty or suspect board changes none of its postings | `store._check` (`older_facts`), `watcher.diff`, `watcher.changes` | `test_WV2_...`; the failed test board on both days. **Not enforced until 18:10** (review of `ee1ce0b`, finding 1). Replaying 2026-11-25 after Day 2 would have turned 13 gone postings back into listed. Day 1 and Day 2 ran in date order, so it never happened in the real notes. `test_replaying_2026_11_25_after_day_2_reverts_nothing` now covers it |
| "Gone" needs a 404 from the posting's own endpoint, or two successful fetches without it | `watcher.changes` | Day 2: 13 gone by 404; the Palantir posting whose lookup timed out stays `not-listed` (misses 1) |
| Every fact carries a source label | `store.content_problems` (E9, E2) | section 5 |

## 5. Every remembered fact says where it came from

One real record from v0004, a posting that was listed on 2026-11-25 and gone on 2026-11-30
(`greenhouse:klaviyo:7985568003`, "Head of Sales, ANZ"), shortened:

```json
{"title":      {"value": "Head of Sales, ANZ", "source": "src-fa5735cc3f838135"},
 "first_seen": {"observed_at": "2026-11-25T22:06:56+00:00", "source": "src-fa5735cc3f838135"},
 "last_listed":{"observed_at": "2026-11-25T22:06:56+00:00", "source": "src-fa5735cc3f838135"},
 "status":     {"value": "gone", "reason": "its own endpoint answered 404", "source": "src-3e33dbf1a9af7efe"},
 "kept":       {"value": false, "derived": "filter v1.1 verdict computed by code from this response (a derived fact)", ...}}
```

and the two labels it names:

```json
"src-fa5735cc3f838135": {"kind": "list", "mode": "SEEDED", "url": "https://boards-api.greenhouse.io/v1/boards/klaviyo/jobs?content=true",
  "observed_at": "2026-11-25T22:06:56+00:00", "replayed_at": "2026-11-30T22:28:27+00:00", "replays": "runs/20261125T220655Z",
  "raw_file": "runs/20261130-day1-SEEDED/A/collect/20261130-day1-SEEDED-A/raw/greenhouse-klaviyo-attempt1.json",
  "sha256": "fe450ab42287eb16...", "watcher": "A", "run": "20261130-day1-SEEDED", "http_status": 200}
"src-3e33dbf1a9af7efe": {"kind": "lookup", "mode": "LIVE", "url": "https://boards-api.greenhouse.io/v1/boards/klaviyo/jobs/7985568003",
  "observed_at": "2026-11-30T22:30:27+00:00", "raw_file": "runs/20261130-day2-LIVE/A/lookups/001.json",
  "sha256": "76fe0d64c21edde1...", "watcher": "A", "run": "20261130-day2-LIVE", "http_status": 404}
```

- **Named clocks** (Chapter 12): `observed_at` is when the board answered; for a SEEDED fact it is the
  **original** 2026-11-25 time, matched by sha256 to that day's trace, with the replay's own time in
  `replayed_at` (review F2; E9 checks it on every SEEDED write). `written_at` is when the version was
  made; `source_dates` are the board's own dates. There is no bare "timestamp".
- **A label is attribution, not proof.** It says which bytes a fact was read from, and the sha256 lets
  anyone confirm the bytes are unchanged. It does not say the fact is true.
- **Derived facts say so.** `kept` is the filter's verdict, computed by code, and is labeled as such.

## 6. The two-day diff

Day 1's final version v0002 (the 2026-11-25 bytes, SEEDED) against Day 2's final v0004 (live,
2026-11-30). Full list, with a source label on every changed fact: `evidence/diff-day1-v0002-day2-v0004.md`
(`python3 -m js4 notes diff 2 4`).

| Board | Day 1 listed (SEEDED, 2026-11-25 bytes) | Day 2 listed (LIVE) | New on Day 2 | Gone (404) | Not listed, one miss | Kept by filter v1.1, both days |
|---|---|---|---|---|---|---|
| oscar | 178 | 181 | 6 | 3 | 0 | 0 |
| klaviyo | 124 | 125 | 5 | 4 | 0 | 4 |
| palantir | 305 | 299 | 1 | 6 | 1 | 0 |
| linear | 30 | 30 | 0 | 0 | 0 | 1 |
| oscarhealth-doesnotexist | failed (404) | failed (404) | — | — | — | — |
| whoop | empty | empty | — | — | — | — |

"New on Day 2" is new to the notes. The report says "newly posted" only where the board's own date
is after the previous check, and none of the kept postings is new.

**Day 3, against Day 2** (v0004 to v0006, live on both days; `evidence/diff-day2-v0004-day3-v0006.md`):

| Board | Day 3 listed | New | Gone | Not listed, one miss |
|---|---|---|---|---|
| oscar | 181 | 11 | 5 | 6 (the lookup budget ran out before these were asked) |
| klaviyo | 131 | 9 | 3 | 0 |
| palantir | 302 | 9 | 7 | 0 |
| linear | 30 | 1 | 0 | 1 (Ashby: list only) |

The five postings filter v1.1 kept are the same five on all three days. One of the seven Palantir
postings that became gone is `lever:palantir:91117724-…`. On Day 2 it was missing and its lookup timed
out ("not listed, one miss"). On Day 3 it was missing again, and its own endpoint answered 404, which
is the second path to "gone" in the revision rule.

## 7. Fresh is not true

The notes said **listed** for these postings: v0002 recorded each with `last_listed` 2026-11-25 (SEEDED).
On Day 2, each was missing from its board's list, and its own endpoint answered **404**. Thirteen
postings, all in `runs/20261130-day2-LIVE/report.md`, section "Fresh is not true":

| Posting | Title | The notes said (A read v0002, B read v0003) | Own endpoint, 2026-11-30 (UTC) |
|---|---|---|---|
| greenhouse:klaviyo:7985568003 | Head of Sales, ANZ | listed (2026-11-25T22:06:56Z) | 404 at 22:30:27 |
| greenhouse:klaviyo:8044445003 | Sr. Payroll Specialist | listed | 404 at 22:30:27 |
| greenhouse:klaviyo:8177509003 | Account Executive, SMB - Eastern Europe (Polish) | listed | 404 at 22:30:27 |
| greenhouse:klaviyo:8210950003 | Sr. Manager, Solution Engineering - EMEA | listed | 404 at 22:30:28 |
| greenhouse:oscar:8224082 | Staff Product Manager | listed (22:06:55Z) | 404 at 22:30:28 |
| greenhouse:oscar:8250366 | Staff Product Manager | listed | 404 at 22:30:28 |
| greenhouse:oscar:8281722 | Associate Director, Actuarial | listed | 404 at 22:30:28 |
| lever:palantir:1a581b97-… | Corporate Counsel | listed (22:06:57Z) | 404 at 22:30:45 |
| lever:palantir:20f220d8-… | International Accountant | listed | 404 at 22:30:47 |
| lever:palantir:33243fb5-… | Forward Deployed Infrastructure Engineer, New Grad | listed | 404 at 22:30:47 |
| lever:palantir:5a28f3a5-… | Forward Deployed Infrastructure Engineer, New Grad | listed | 404 at 22:30:57 |
| lever:palantir:701a9307-… | Forward Deployed Infrastructure Engineer, New Grad | listed | 404 at 22:30:58 |
| lever:palantir:9804d4d1-… | Corporate Counsel | listed | 404 at 22:31:08 |

On 2026-12-01, Shreyash asked the first posting's endpoint himself, with `curl` (read at 20:46:03 EST). It
answered `404` (`evidence/commands-run-by-shreyash-2026-11-30.txt`, run 11). That is a second request,
by a different person a day later. It still asks the same source, the employer's board.

**Day 3 added 15 more postings that answered 404 on 2026-12-06** (`runs/20261206-day3-LIVE/report.md`).
- 14 of them were `listed` in notes v0004.
- The 15th is the Palantir posting that v0004 held as `not-listed` (one miss).

So, strictly, 14 are fresh-is-not-true. The report's heading, "the notes said listed", covers all 15,
although its line for that posting says "not-listed" (found by the grading run of 2026-12-06). None of
the 15 was a kept posting.

The notes' "listed" was a correct record of 2026-11-25 and a false statement about 2026-11-30. A
watcher reading its own note back counts as zero confirmations, so nothing here was ever reported as
live from memory: on Day 1 "still listed" was `not-checked (seeded)` for every posting, and on Day 2
it was stated only where the posting's own endpoint answered 200. None of the 13 was kept by the
filter, so no shortlisted posting went stale in these five days. That is a property of these days,
not of the design.

## 8. What the memory cannot tell

- **Whether a job is open.** The board serving a posting, or 404-ing it, is the board's state, not
  the employer's.
- **Ashby postings' liveness**, beyond today's list: no single-posting endpoint exists.
- **A version whose declared changes are themselves wrong.** Until 18:10 the chain check could not see
  even an undeclared lost update. Premortem T2's version passed `notes verify` then, and fails it now
  (304 undeclared changes). What remains invisible is a change that is declared and well-formed but
  wrong, such as a fact from a wrong parse.
- **Writers on other machines.** `os.link` is atomic on this Mac's local file system. A network file
  system or a second machine was not tested.
