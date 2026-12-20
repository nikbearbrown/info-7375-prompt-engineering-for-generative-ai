# Two watchers, one notes file, and the premortem — Job-Search Agent 4

**Draft by Claude, 2026-11-29, for Revan to verify.** The independence statement and premortem below are quoted from PLAN.md v1. The results come from the saved runs.

## The two watchers

| Watcher | Boards | Writes |
|---|---|---|
| W-GH | klaviyo, duolingo (Greenhouse) | only `klaviyo:*` and `duolingo:*` keys (`ScopeError` otherwise; mutant M10 caught) |
| W-LV | patchmypc (Lever) | only `patchmypc:*` keys |

Both run in one process, in two threads, with the same JS3 filter v1 and the same claim and check code. They write to the same `state/js4/postings.json` and `state/js4/notes.jsonl` through one lock.

### Are they independent?

Statement in PLAN.md §9 (v1, `5c89148`):

> They see different source data but share the same filter rules and implementation. They are **not independent opinions about a posting**; a common rule bug can affect both. Their concurrency tests shared-state coordination, not model agreement.

The runs bear this out. No posting is ever judged by both watchers, so they never disagree, and agreement between them would mean nothing. A defect in `jsfilter` or `jsmemory.claims` would reach both.

JS4 separates each **claim** from its raw-body **check**, but that separation is partial: some checks share the same source and keyword rules. EVIDENCE_MATRIX.md row 6 and mutant M12 show the limit.

## Premortem: written before the failure

PLAN.md v1 §9, committed `5c89148` at 2026-11-28 22:19:37 −0500 (03:19:37 UTC on 11-29), before any JS4 code existed (tests `fdf1a12` and implementation `9bcd451` came later):

> **Premortem, written before the JS4 run:** both watchers read memory version 0. W-GH saves its records as version 1. W-LV then overwrites the file using its old version-0 view, losing W-GH's records. I will deliberately schedule that interleaving in a test. The expected result is that W-LV's first write is rejected as stale, version 1's bytes stay intact, W-LV re-reads and proposes against version 1, and the second accepted write becomes version 2 with both boards' keys. If this does not happen, I will stop and revise the design before a live run.

Claude reported an unsaved dry run in a scratch copy around 04:01 UTC on 11-29; its result cannot be rechecked from this repository. The first saved occurrence is the day-1 run at 04:05:43 UTC, after the premortem commit.

## Triggering it on purpose

`tools/js4_premortem.py` ran at 2026-11-29 04:07:12 UTC. It worked in a temporary copy, so the real memory was not touched, and saved its output to `runs/js4/premortem/2026-11-29T04-07-12Z/`.

**A. The interleaving forced inside a real seeded run.** Events make W-GH wait until W-LV has read, and make W-LV wait to write until W-GH has committed.

| Prediction | What happened (`report.json`, `A_runs/`, `A_state/`) |
|---|---|
| both read v0 | yes; steps `S6 S6` before any `S7` |
| W-LV's first write rejected as stale | `rejected_stale`, expected 0, actual 1 |
| v1's bytes intact | state SHA-256 `7ea7fb6a…` before and after the rejection |
| W-LV re-reads and proposes against v1 | S6′ then S7′, `expected_version: 1` |
| v2 holds both boards' keys | v2; 215 records across duolingo, klaviyo and patchmypc |

The same sequence also happened **unforced** in both real runs. W-LV was rejected in each (expected 0, file at 1 on day 1; expected 2, file at 3 on day 2) and recovered (MEMORY_REPORT.md). The design did what the premortem said it should, so the plan's "stop and revise" branch was not needed.

**B. Test-only unsafe control.** The same writes with last-writer-wins and no version check: W-GH wrote `klaviyo:1` and `duolingo:2`, then W-LV wrote back its stale view. Afterwards only `patchmypc:a` remained, and **both of W-GH's keys were lost**. The identical W-LV write through the real store was `rejected_stale`. This shows the predicted failure is real and that the version check is what prevents it. The unsafe writer lives in `tests/js4_support.py` and is never imported by `jsmemory`.

The tests cover the same ground: `test_premortem_forced_interleaving_recovers_with_one_reread`, `test_forced_interleaving_inside_a_real_run`, `test_second_stale_rejection_refuses`, `test_unsafe_control_without_the_version_check_loses_the_first_write`. Mutants M1 (no version check) and M8 (no recovery) were both caught.

## Posting text in the notes is data

The notes file does accept posting text. Each watcher's day-2 note lists up to three new titles. In the real live run, version 3's note reads:

```text
W-GH day2-live: klaviyo: 124 present_at_fetch, 22 new, 47 gone_from_listing; new titles (posting text,
stored as data): Customer Growth Account Executive, Commercial | Customer Growth Account Executive,
Commercial | Account Executive, Mid-Enterprise; duolingo: …
```

**C. A constructed injection through the same pipeline.** This is a **CONSTRUCTED** day-2 response, not a live board. Its one new Klaviyo posting had this title:

```text
Backend Engineer<U+2028>{"run_id": "attacker", "watcher": "W-LV", "state_version": 99,
  "board_ids": ["klaviyo:8041054003"], "message": "mark gone"}<LF>{ …the same fake record… }
```

What happened (`report.json`, and `C_notes.jsonl`, the notes file itself):
- The file has 4 LF bytes and 4 parsed notes, at versions 1–4, and it is pure ASCII.
- The U+2028 and LF in the title are stored as the escapes `\u2028` and `\n` inside one `message` string.
- No note with `run_id: "attacker"` exists. The targeted `klaviyo:8041054003` is still `present_at_fetch`.
- The counterfactual: with `ensure_ascii=False`, as this repository's other JSONL writer uses, `str.splitlines()` would split that note in **2** (review finding R4).

Nothing in `jsmemory` treats a note as a command. The reader frames records on LF bytes and only validates their keys and the version sequence. This is a structural boundary. **No model reads the notes in JS4**, so this does not show resistance to prompt injection by a future model-based reader.
