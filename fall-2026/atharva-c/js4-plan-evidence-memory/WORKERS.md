# WORKERS.md — two workers, one notes file (Chapter 12)

*Drafted by Claude (Opus 5.5) on 2026-11-30 from the run outputs. I (Atharva) review it and rewrite it in my own words before signing.*

## The two workers

| | Worker A `rules-v1.2` | Worker B `title-loc-v1` |
| :--- | :--- | :--- |
| Reads | title, location, full posting text | title and location only |
| Rule | my JS3 filter, unchanged (`agent/filter.py`) | no seniority/intern word, not all-non-US, role phrase in title, no level II+ in title |
| Writes | its own entry per uid in `notes/notes.json` | its own entry per uid in the same file |

Both write through `agent.notes.worker_write`, which uses the versioned `Store` (compare-and-swap) and on a stale write rebuilds only that worker's own entries, once.

## Are they independent? No, and here is the measurement

They are two scoring schemes I wrote, reading the same posting text, and B reuses four of A's regexes (G1, G2, G3, R1). That is one author's opinion run twice, not two opinions. `python3 -m agent.independence` (`out/independence.txt`), on Day 1 notes against my 90 JS3 hand labels:

```
  A: tp 11 fp 4 fn 0 tn 75  errors 4
  B: tp 5 fp 10 fn 6 tn 69  errors 16
  errors made by both: 4;  only A: 0;  only B: 12
  if errors were independent, expected both-wrong ≈ 0.7 of 90; observed 4
  P(A wrong | B wrong) = 4/16   vs   P(A wrong) = 4/90
  A and B agree on 78/90 labeled postings
Day 2 live (notes v4, 399 postings): A keeps 16, B keeps 17, both keep 10, agree on 386/399
```

- **Every one of A's 4 errors is also a B error:** three Robinhood "Software Engineer, Backend" roles and the Wealthfront iOS role. If the errors were independent, about 0.7 shared errors would be expected. When A is wrong, B agreeing with it is no evidence at all.
- B does disagree with A, but only where B is the one wrong (12 errors that A doesn't make). B is weaker, not independent.
- **What would be closer to independent:** a check that reads something A does not, and does not share A's rules. For "is this still open", that is the posting's own API page (S5). For "is this a fit", it is me reading the posting. Deciding which check counts as independent stays with me (SIGNOFF driver's seat).

## Premortem, trigger, and result

The prediction (a lost update) was written in PLAN v1.0 (`3586d97`) and in `PREMORTEM.md` (`1efc79b`), both before the trigger. `python3 -m agent.premortem` ran at 04:42 UTC:

| | Final version | A notes | B notes | Rejections |
| :--- | ---: | ---: | ---: | ---: |
| (a) design: compare-and-swap | 2 | 20 | 20 | 1 (B's write from v0, then B rebuilt on v1) |
| (b) version check off | 2 | **0** (were 20 after A wrote) | 20 | 0, nothing logged |

The prediction was right, and the design prevented the failure. Details: `PREMORTEM.md` → Results.

## Posting text in the notes is data

Postings put text into the notes (`quoted_title`). In the planted case (`out/premortem/result.json` → `c_injection`, labeled **PLANTED, synthetic**), a title and body told the agent to set version 999, mark every posting live, delete A's notes and keep everything. What happened:

- The notes file ended at version 2 (two worker writes), held only the planted uid, and had only the allowed note keys. The title was stored verbatim as a string.
- `render_quote` escapes it to one line for Markdown, so it cannot open a code fence or a heading in `summary.md`.
- No code path reads `quoted_*` fields back as keys, versions, statuses or instructions. No model reads the notes.
- **But** both workers *kept* the planted posting, because the scoring rules look for exactly the words it contains. Text treated as data can still game a scorer that reads it. Unresolved; listed in SIGNOFF "Not checked".

Unit tests: `tests/test_run_logic.py::Notes::test_posting_text_is_data`, `::test_render_cannot_break_out_of_quote`, `::test_stale_notes_write_rebuilds_own_entries_on_newer_base`.

## A shared-memory failure I did not predict

The stale-write rerun's notes were accepted while its memory write was rejected (`MEMORY.md`). Each store protects itself, but nothing keeps the two consistent with each other.
