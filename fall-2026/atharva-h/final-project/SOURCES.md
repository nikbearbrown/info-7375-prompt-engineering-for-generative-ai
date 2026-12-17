# SOURCES

## What was used

| Item | What it is | Licence / terms | How it was used |
|---|---|---|---|
| DOL OFLC LCA disclosure workbook FY2026 Q3 | `LCA_Disclosure_Data_FY2026_Q3.xlsx`, 251,850,891 bytes, SHA-256 `f8ca8448…bd28b3`, downloaded 2026-10-24 from https://www.dol.gov/agencies/eta/foreign-labor/performance. The DOL replaced the file at its address on 2026-11-12; the identical original is archived by the Internet Archive at https://web.archive.org/web/20261014033039id_/https://www.dol.gov/media/LCA_Disclosure_Data_FY2026_Q3.xlsx (same SHA-1 content digest as the local copy, checked 2026-12-17) | U.S. government public information | The only data source. 18 of 98 columns loaded. Not redistributed (too large for GitHub). |
| Python 3 standard library | `sqlite3`, `zipfile`, `xml.etree`, `json`, `hashlib`, `unittest`, … | PSF License | Everything. No third-party packages. |
| SQLite | Bundled with Python (3.53.4) | Public domain | Database, authorizer, progress-handler budget |
| Claude (Claude Code, `claude-opus-5-5`) | The owner's Claude Code access | Anthropic terms | Wrote the code and documents with the owner (below). Separate subagents wrote the SQL proposals that were evaluated. |
| Brutalist toolkit (local checkout `ba2d0e0`), Manim Community 0.18.1, Remotion, `kokoro-onnx` 0.6.1 with the Kokoro voice `am_onyx` | Used only to make the earlier animated explainer film | Manim: MIT. Remotion: Remotion License (free for individuals; `LICENSE.md` in the toolkit's install). `kokoro-onnx`: MIT; Kokoro model: Apache 2.0 (both from the installed package's licence files, checked 2026-12-15). | `film/` (script, scenes, gate reports). Run locally; no paid generation. |
| ChatGPT (GPT-6, high mode) | The owner's own test on 2026-10-24 | OpenAI terms | One saved comparison test (`evals/chatgpt-test-2026-10-24.md`). Not part of the system. |
| MyVisaJobs employer search (https://www.myvisajobs.com/employers/search.aspx), H-1B / LCA Salary Explorer (https://h1bhq.com/search, https://h1bhq.com/about) | Reviewed online in an earlier Claude session on 2026-11-21; not re-checked in this session | Their sites' terms | Named as existing alternatives only. No scraping, no data used. |

## What the owner wrote or did

- Chose the project, the dataset and the target role; ran the ChatGPT test (2026-10-24).
- Set the deadline, the four-minute film limit and the no-downloads constraint; approved the build (2026-11-21).
- Reported reviewing the answer key and preparation files (2026-11-21).
- On 2026-11-23: ran the 43 tests, compared D2 and H1 with their matching rows, recounted D2 in Excel (40), accepted contract v2, approved one answer at the interactive gate (run `20261124T031329Z-4d8997`), signed [SIGNOFF.md](SIGNOFF.md) (narrow), and wrote [FRICTIONAL.md](FRICTIONAL.md).
- On 2026-12-17: recorded and narrated the demo in their own voice, approved the Boston question at the gate on camera (run `20261217T163503Z-6210d2`), checked the controlled-failure (C1) numbers (they match), judged all 18 independent-review findings in `audit-note.md` (all genuine), rewrote `transfer-reflection.md` in their own words, and arranged the stranger run (Aditya) and wrote it up in `STRANGER-RUN.md`, part A.

See [DRIVERS-SEAT.md](DRIVERS-SEAT.md).

## What Claude contributed

Claude (Claude Code, Opus 5.5) in sessions on 2026-11-21:
- **Code:**
  - wrote all code in `sponsorsql/` and `tests/`
  - wrote the answer-key and held-out-key scripts (`evals/build_answer_key.py`, `evals/build_heldout_key.py`), the loaders and the profile script
  - adapted `sponsorsql/load.py` from the earlier session's `evals/load_lca_sqlite.py`
- **Evaluation design:**
  - wrote `pre-mortem.md`, `CONTRACT.md` and prompt contracts v1 and v2 (v1 first drafted in an earlier session the same morning)
  - chose the five held-out questions
- **Runs:** ran every command in [evidence.md](evidence.md) and saved the outputs.
- **SQL proposals:** spawned three separate subagents to write the SQL proposals, and saved their replies word for word.
- **Review:** spawned one separate reviewer subagent for the audit note.
- **Documents:** drafted the packet documents, the README, this file and `DRIVERS-SEAT.md`. Did **not** write the owner's Frictional entries, the sign-off, or the decision.

On 2026-12-15 Claude also wrote `demo/walkthrough.py`, the captioned walkthrough used for the demo recording. It only prints captions and source excerpts and calls the SponsorSQL command line. The owner narrates the recording in their own voice.

On 2026-12-17 Claude rewrote the README's run steps (sparse clone, tool check, expected output), found that the DOL had replaced the data file and switched the download to the Internet Archive copy, ran the clean-clone test (`evidence/clean-clone-2026-12-17.log`), saved the owner's on-camera gate run as evidence, and updated status lines across the documents after the owner's reviews.

**Rough estimate of code origin:** essentially all Python in this folder was written by Claude at the owner's direction; the owner's work is the direction, the decisions, and review (what the owner checked, and what they did not, is listed in [DRIVERS-SEAT.md](DRIVERS-SEAT.md) and [SIGNOFF.md](SIGNOFF.md)). Claude responses shown as evidence are ones actually received on 2026-11-21, with dates in their provenance blocks.

## 2026-11-23 assisted review

A separate AI-assisted session read the contract and pre-mortem, ran the 43-test suite, attempted the live CLI path, exercised a recorded-reply interactive gate with a deferral, checked D2 and H1 against matching database rows, and obtained a Boston count of 40 through a temporary Excel formula. The workbook was closed without saving. The session drafted [SIGNOFF.md](SIGNOFF.md), the Owner sections of [transfer-reflection.md](transfer-reflection.md), and [evidence/assisted-checks-2026-11-23.md](evidence/assisted-checks-2026-11-23.md). Those drafts are not Atharva's personal test run, gate decision, Excel recount, contract acceptance, reflection, or signature. No new model reply was produced by the attempted live CLI call.

The same evening, Atharva personally repeated the test run (43 passed), the D2 and H1 row checks and the Boston Excel count (40), and reviewed contract v2. These are ticked in [SIGNOFF.md](SIGNOFF.md).

## Style

Python follows PEP 8 in spirit (4-space indents, snake_case, line lengths around 100). No formatter was run.

## Licence

This folder's code and documents are submitted under the course repository's licence (`LICENSE` at the repository root).
