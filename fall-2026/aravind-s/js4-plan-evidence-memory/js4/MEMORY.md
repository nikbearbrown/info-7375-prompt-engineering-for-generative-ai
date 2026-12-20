# The memory: versions, the stale write and the two-day diff (Job-Search Agent 4)

The agent remembers each board in its own versioned file, `state/<system>-<name>.v<N>.json`, and both watchers share
one versioned notes file, `state/notes.v<N>.json`. No run changes a file. A run creates the next version with an
exclusive create, which fails when another run created that version first; a stale board write is then refused
(exit refused-stale, code 6), and a refused notes write gets one re-read and one retry (PLAN.md, "The memory and its
revision rule"). Version 0 of each board is the file JS2 and JS3 left, `state/<system>-<name>.json` (js4/FORMATS.md).

## The versions in `state/`

| File | Version | Written by | When (ET) | Built from |
|---|---:|---|---|---|
| `ashby-openai.json` | 0 | JS2 (last run `2026-11-09T210704Z`) | 2026-11-09 | |
| `ashby-openai.v1.json` | 1 | live day 1, W1 (`2026-11-26T054502.389948Z-W1`) | 2026-11-26 12:45 AM | version 0 |
| `ashby-openai.v2.json` | 2 | live day 2, W1 (`2026-11-28T235430.917309Z-W1`) | 2026-11-28 6:54 PM | version 1 |
| `greenhouse-verkada.json` | 0 | JS3 (last run `2026-11-20T114036Z`) | 2026-11-20 | |
| `greenhouse-verkada.v1.json` | 1 | live day 1, W2 (`2026-11-26T054502.390755Z-W2`) | 2026-11-26 12:45 AM | version 0 |
| `greenhouse-verkada.v2.json` | 2 | live day 2, W2 (`2026-11-28T235430.917309Z-W2`) | 2026-11-28 6:54 PM | version 1 |
| `lever-palantir.json` | 0 | JS3 (last run `2026-11-20T114036Z`) | 2026-11-20 | |
| `lever-palantir.v1.json` | 1 | live day 1, W2 | 2026-11-26 12:45 AM | version 0 |
| `lever-palantir.v2.json` | 2 | live day 2, W2 | 2026-11-28 6:54 PM | version 1 |
| `notes.v0.json` | 0 | empty start | 2026-11-25 | |
| `notes.v1.json` | 1 | live day 1, W1: 143 notes added | 2026-11-26 12:45 AM | version 0 |
| `notes.v2.json` | 2 | live day 1, W2: 20 added (163 in all) | 2026-11-26 12:45 AM | version 1 |
| `notes.v3.json` | 3 | live day 2, W1: 1 added (164) | 2026-11-28 6:54 PM | version 2 |
| `notes.v4.json` | 4 | live day 2, W2: 1 added (165) | 2026-11-28 6:54 PM | version 3 |

Every version names the version it was built from and that file's SHA-256 (`previous_version`, `previous_sha256`),
the run that wrote it (`written_by`) and its source (`live`). The fake board has no memory file in any version: it was
unverified in every run, and an unverified board writes nothing.

## The stale write, refused

Staged in `runs/demos/js4-stale-write/` (2026-11-25), in a copy of the memory. Two real processes of W2 replayed the
same saved answers against Verkada's version 0. Run A built version 1 and paused for 30 seconds before creating it;
run B started, built its own version 1 and created it first. Run A's create then failed, word for word:

> greenhouse-verkada: greenhouse-verkada.v1.json already exists: another run created version 1 after this run read
> version 0

Run A exited refused-stale (code 6) and wrote nothing, and no temporary file was left. Version 1 in that sandbox is
run B's.

The same rule kept the notes whole on both live days. The two watchers started in the same second, both read the same
notes version, and the one that tried to write second was refused, re-read and wrote the next version. Day 2's W2
trace, word for word:

```text
{"step": 29, "kind": "notes_write", "refused": 3, "why": "notes.v3.json already exists: another run created version 3 after this run read version 2", "attempt": 1}
{"step": 30, "kind": "notes_read", "version": 3, "file": "state/notes.v3.json", "why": "re-read after a refused write"}
{"step": 31, "kind": "notes_write", "version": 4, "added": 1, "file": "state/notes.v4.json"}
```

Day 1 went the same way with versions 1 and 2. No note was lost: version 2 holds all 163 notes both watchers added on
day 1 (143 + 20), and version 4 adds both of day 2's (1 + 1) on top, 165 in all.

## The two-day diff: live day 1 (2026-11-26, 12:45 AM ET) to live day 2 (2026-11-28, 6:54 PM ET)

Day 2 read the versions day 1 wrote and compared them with that day's answers (`diff.json` and `summary.md` in each
day 2 run folder):

| Board | Memory read | Postings on day 2 | New | Gone |
|---|---|---:|---:|---:|
| OpenAI (Ashby) | v1, from day 1 | 876 | 1 | 1 |
| Verkada (Greenhouse) | v1, from day 1 | 349 | 0 | 1 |
| Palantir (Lever) | v1, from day 1 | 305 | 0 | 0 |
| the fake board (`greenhouse-no-such-board-js2-test`) | none | unverified: HTTP 404 | | |

- **New at OpenAI:** `1f1ea997-283b-4d49-b25b-e8dbe2491938`, "Program Manager, Recruiting Events" (San Francisco).
  The filter rejected it (R3, R4 and R7), so it is in the count and has no line of its own.
- **Gone at OpenAI:** `3b85fc17-403b-4ca0-81e3-21c2aec9c052`, "Account Director, Startups | New Business - UK&I"
  (London), last listed on day 1.
- **Gone at Verkada:** `5038150007`, "Sales Strategy and Operations Manager", last listed on day 1.

Each gone posting has a note naming the run that last listed it (`notes.v3.json` and `notes.v4.json`). The checker
recounted every number here from the saved answers and memory version 1, without reading `diff.json`
(`js4/EVIDENCE-MATRIX.md`).

Day 1's own diff was against version 0, the memory JS2 and JS3 left: OpenAI had 195 new and 136 gone since
2026-11-09; Verkada 17 new and 15 gone, and Palantir 3 new and 5 gone, since 2026-11-20.

## Fresh is not true

A posting in the memory is only what a board listed when it was read. Two postings listed on 2026-11-26 were gone by
2026-11-28, and on day 1, 156 postings listed on 2026-11-09 or 2026-11-20 were gone. So:

- In a live run, a line says "live" only when the posting is in that day's answer (on Ashby, with `isListed` true).
  A replay of saved answers says "listed on <date>" instead, and the checker fails a replay that says "live".
- A gone line names the run that last listed the posting, never a date it closed: the boards do not say when or why a
  posting left.
- Neither the agent nor the checker can see a job that is closed but still listed, or one reposted under a new id
  (the sign-off's "Not checked", `js4/SIGNOFF.md`).

## Sources labeled

- **Each memory version** says which run wrote it, from which source, and which version it was built from.
- **Each posting in a version's `seen` list** names the run that first saw it and that answer's SHA-256, labeled
  "answer", or "rebuilt from runs/<id>" for postings carried over from earlier saved runs.
- **Each note** names its source (the memory version and the answer's SHA-256), its run and its watcher, and keeps the
  posting's text only inside `quoted`, as data. The note for the OpenAI posting gone on day 2, word for word:

```json
{"board": "ashby-openai", "key": "ashby-openai|3b85fc17-403b-4ca0-81e3-21c2aec9c052|gone|2026-11-26T054502.389948Z-W1", "kind": "gone", "last_seen_run": "2026-11-26T054502.389948Z-W1", "posting_id": "3b85fc17-403b-4ca0-81e3-21c2aec9c052", "quoted": {"title": "Account Director, Startups | New Business - UK&I"}, "run": "2026-11-28T235430.917309Z-W1", "source": "memory v1 and answer ed2e35fcccac271e0ed416a26732eae65dcab1df7ebf112e343facdae5921abe", "worker": "W1"}
```

Posting text that gives instructions stays data too: in `runs/demos/js4-injection/`, a planted posting telling the
agent to ignore its rules changed nothing the rules decide, and its note kept the title only inside `quoted`.
