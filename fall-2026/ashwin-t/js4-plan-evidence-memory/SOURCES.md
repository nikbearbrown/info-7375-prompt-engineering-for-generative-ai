# SOURCES: Job-Search Agent 4

Exact credit for data, code and words in this folder, as recorded in the files and the git history (checked
2026-12-06).

## Data

| Source | What | When observed | Where |
|---|---|---|---|
| Greenhouse Job Board API, list endpoint `https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true` | klaviyo and hubspotjobs board lists | live run, 2026-12-06 18:57:28 UTC | `runs/2026-12-06T18-57-28Z-live/raw/list__*` |
| Greenhouse Job Board API, per-job endpoint `https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{id}` | 2 liveness and 2 absence rechecks | live run, 2026-12-06 18:57:29–18:57:30 UTC | `runs/2026-12-06T18-57-28Z-live/raw/job__*` |
| JS2 saved live responses (my own earlier assignment) | klaviyo and hubspotjobs lists | 2026-11-09 20:21:52 UTC | `../js2-loop-tools-diff/runs/2026-11-09T20-21-52Z-live/raw/greenhouse__{klaviyo,hubspotjobs}__attempt-1.json`; replayed as **SEEDED** day 1 |
| JS1 saved state and response (my own earlier assignment) | 156 klaviyo ids; klaviyo list | 2026-10-31 16:09:43 UTC | `historical/js1-klaviyo-2026-10-31/source-seen_ids.json` (byte copy of `js1-contract-and-watch/state/seen_ids.json`); `../js1-contract-and-watch/runs/2026-10-31T16-09-43Z/raw-response.json` (used by the 2026-11-30 trigger) |
| JS3 filter (my own earlier assignment) | filter rules v1.1 | approved 2026-11-25 | `config/filter.json` and the body of `FILTER.md`, byte copies from `js3-filter-tool-score` at `bccd15af` |

The persona Supriya Sharma is fictional. No real résumé is used.

## Code

- **Claude Code** (Claude Opus 5.5, `claude-opus-5-5`) wrote all code in `agent4/` and `tests/`, at Ashwin's request,
  except the files copied from my earlier assignments:
  - `agent4/fetch.py`: copied from JS2 (`jobloop/fetch.py` at `2b7bff1`); only the user agent changed.
  - `agent4/filter.py`: copied from JS3 (`jobfilter/filter.py` at `bccd15af`) with two changes, both noted in its
    header: the text import points at `agent4.textnorm`, and `load_config` reads `config/filter.json`. The filter logic
    is unchanged.
  - `agent4/textnorm.py`: copied unchanged from JS3 (`jobfilter/text.py` at `bccd15af`), itself from JS1; only a
    one-line provenance comment was added.
- Ashwin did not write the code or the tests. He ran the full test suite himself on 2026-12-06 (40 tests, OK;
  `evidence/tests-run-by-ashwin-2026-12-06/`), triggered the live run, the Dec 6 race trigger, the three
  planted-error demos and the injection demo himself, and decided the changes recorded in `PLAN.md` §10 that cite his MY-DECISIONS answers or chat decisions.

## Words and judgments

| File | Written by |
|---|---|
| `PLAN.md` v1 and v2 | **Ashwin's plan.** He asked for it, chose its scope, accepted v2 and its R1–R11 dispositions on 2026-11-30 (his acceptance is quoted in the header, `eda60a46`), and wrote his own plan decisions A1–A7 in `MY-DECISIONS.md` Part A before the live run (`5a97c11d`). The header Ashwin saved also records: "At my request, AI assistance drafted v1 and this v2 revision"; v1 was committed as saved by him (`7c658a5b`). Which AI tool drafted that text is not recorded, and Ashwin confirmed on 2026-12-06 that the plan is his. The §10 rows were written by Claude Code; each says whose decision it records |
| `review/2026-11-30-claude-first-review/` | prompt written by Claude Code; reply from Claude (`claude-opus-5-5`, headless through Claude Code CLI 2.1.285, no tools), 2026-11-30 20:14:18Z–20:15:40Z, saved unedited |
| `review/2026-12-06-context-for-part-A.md`, `review/2026-12-06-part-B-first-draft-and-feedback.md` | Claude Code (factual context and feedback; no drafted answers). The Part B file quotes Ashwin's first draft verbatim |
| `MY-DECISIONS.md` | questions by Claude Code; **every answer in Parts A–E by Ashwin**, typed in chat and pasted unchanged by Claude Code |
| Approval statements (`approvals/`, `seeded-memory-nov9-dec6/approvals/`) | Ashwin. Two placeholder attempts came from Claude Code's command templates and are kept in `runs/2026-12-06T18-57-28Z-live/approval-history.md` |
| Hand checks (MY-DECISIONS Part C) | Ashwin, in his own browser; Claude Code did not open those pages |
| `EVIDENCE.md`, `TWO-DAY-DIFF.md`, `NOTE.md`, `approval-history.md`, `approval-note.md`, `cross-check-2026-12-06.md`, `console.txt` headers, `seeded-memory-nov9-dec6/README.md`, `README.md`, this file | Claude Code |
| `PREMORTEM.md` | Claude Code (disclosed in the file); the prediction it details is PLAN v2 §5, accepted by Ashwin. Ashwin's own premortem is MY-DECISIONS Part B |
| `FRICTIONAL.md` | the 2026-11-30 entry was drafted with AI assistance (labeled in the file); the December 6, 2026 entry was written by Ashwin in chat and pasted unchanged |
| `SIGNOFF.md` | Ashwin |

## Codex

The only mentions of Codex in this folder:

- `FILTER.md` (JS3's file, copied byte for byte) records that in JS3, on 2026-11-25, Codex drafted the filter
  approval wording that Ashwin sent, drafted from `FILTER-QUESTIONS.md`, and suggested the threshold change from 6 to
  7. JS4 inherits that filter unchanged.
- `review/2026-12-06-context-for-part-A.md` mentions Codex only in describing JS2 grading feedback.

No JS4 code, plan text, test or answer is credited to Codex in the record.
