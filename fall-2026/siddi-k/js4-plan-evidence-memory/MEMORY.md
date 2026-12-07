# Memory: versions, a rejected stale write, the two-day diff, and "fresh is not true" (brief Step 2.2)

The seen-postings memory is `state/memory.json`, written only through the versioned store ([js4/store.py](js4/store.py)).
- A writer must name the version it read.
- If the file has moved on since then, the write is rejected and nothing changes.
- Every accepted version is kept, unchanged, in `state/versions/memory/`.

## The versions

| Version | Written by | When (UTC) | Base | Postings | Status counts |
|---|---|---|---|---|---|
| [v1](state/versions/memory/v1.json) | S1, from JS3's saved Nov 26 collection (sha256 checked) | 2026-12-07 01:38:45 | 0 | 975 | listed 975 |
| [v2](state/versions/memory/v2.json) | S9 of run `2026-12-07T01-38-45Z` | 2026-12-07 01:41:27 | 1 | 1,054 | listed 952 · not_listed 61 · gone 30 · live 8 · unknown 3 |

v1 calls every posting `listed`, never `live`: on Nov 26 there was only the board list and no per-posting lookup. Under Siddi's rule, "live" requires both.

## A stale write, rejected and shown

[tools/stale_write_demo.py](tools/stale_write_demo.py) replayed the day-1 data as a writer that had read **version 1**, after the run had moved memory to version 2. This is the "stale run wins" case.

- **Result** ([evidence/stale-write/result.json](evidence/stale-write/result.json)): `rejected: stale write … expected version 1, store is at 2`. The sha256 of `memory.json` was identical before and after.
- **The rejection log** (`state/memory.rejections.jsonl`):
  ```json
  {"at": "2026-12-07T01:42:10.222+00:00", "writer": "stale-replay-of-day-1 (demonstration)", "expected_version": 1, "store_version": 2, "result": "rejected: stale write"}
  ```
- **The tests** (`tests/test_store_notes.py::test_stale_write_is_rejected_and_changes_nothing`) check the same rule on a throwaway file.

## The two-day diff (Nov 26 → Dec 6; both live collections, nothing seeded)

Day 1 is JS3's live run `2026-11-26T02-59-56Z` (collected Nov 25 ET, read from its saved files). Day 2 is this assignment's live run `2026-12-07T01-38-45Z` (Dec 6 ET). From [runs/…/diff.json](runs/2026-12-07T01-38-45Z/diff.json):

| Board | Remembered on board | Today | New | Still listed | Not listed |
|---|---|---|---|---|---|
| Stripe (Greenhouse) | 772 | 751 | 59 | 692 | 80 |
| Notion (Ashby) | 174 | 177 | 12 | 165 | 9 |
| Canva (SmartRecruiters) | 29 | 35 | 8 | 27 | 2 |
| **Total** | **975** | **963** | **79** | **884** | **91** |

All four edge conditions from PLAN §3 held on every board: the counts add up, the sets don't overlap, and no "new" id was already in memory.

## Fresh is not true

Memory's own shortlist is the 12 postings filter v1.1 kept on Nov 26. Each was "listed" in memory v1. Today ([runs/…/checks/liveness.jsonl](runs/2026-12-07T01-38-45Z/checks/liveness.jsonl)):

| Posting | Memory v1 said | Today's list | Lookup at the source | Verdict |
|---|---|---|---|---|
| Stripe 8415333, Analytics Engineer *(Siddi labelled relevant in JS3)* | listed, Nov 26 | absent | `GET …/jobs/8415333` → **404** | **gone** |
| Stripe 8224915, Machine Learning Engineer, Growth Platform *(Siddi labelled relevant in JS1)* | listed, Nov 26 | absent | **404** | **gone** |
| Stripe 8189909, Data Analyst, SF | listed, Nov 26 | absent | **404** | **gone** |
| 6 other Stripe postings | listed, Nov 26 | present | 200 | live |
| 3 Notion postings | listed, Nov 26 | present | **no per-posting API** | unknown |

So **3 of the 12 postings memory still held as its shortlist are gone.** A report built from memory alone would have offered them to Siddi. Memory v2 now carries each one with the evidence. For Stripe 8415333:

```json
"status": "gone",
"status_basis": "absent from the list and the lookup says not found",
"first_seen": {"run": "2026-11-26T02-59-56Z", "source": "greenhouse board list for 'stripe'", "how": "JS3 live collection, saved; read on 2026-12-06"},
"live_check": {"run": "2026-12-07T01-38-45Z", "url": "https://boards-api.greenhouse.io/v1/boards/stripe/jobs/8415333", "http_status": 404, "lookup": "not_found", "raw": "runs/2026-12-07T01-38-45Z/raw/liveness-stripe-8415333.json"}
```

**The opposite trap, from the supplementary lookup** ([evidence/canva-supplement/](evidence/canva-supplement/), separate from the run, memory unchanged):
- Canva `6000000001395091` is gone from Canva's board list, yet its own API still says `active: true`.
- A lookup alone would have called it live. Under the list-AND-lookup rule it is `conflicting`, not live. It stays `conflicting` under v3, because the sources really disagree.
- Canva `6000000001574061` is gone from the list, and its API says `active: false`. v2 labelled it `conflicting`. Siddi then decided (PLAN v3) that an explicit "inactive" from the source plus absence from the list counts as `gone`. Re-evaluated from the saved response, with no new request, it is **gone** (`liveness-v3.jsonl`).
- **Siddi's reading of the six failed checks** ([labels/ADJUDICATION.md](labels/ADJUDICATION.md)): "Three Stripe postings are confirmed gone because the source returned 404. Three Notion postings are unknown because Ashby does not provide the required per-posting lookup. I would not combine unknown with gone."

## Where every remembered fact came from

Each posting in memory carries:
- `first_seen` and `last_listed`: the run, the time, which board's list, and how it was read;
- `status` with `status_basis` (why) and `status_as_of` (the run that set it);
- `live_check` when a lookup was made: the URL, HTTP status, time, and the saved raw response.

One imprecision: when a lookup decided the status, `status_as_of` still shows the diff's time, and the lookup's own time is in `live_check.at`.
