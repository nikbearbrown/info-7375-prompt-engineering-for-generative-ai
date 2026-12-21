# Gate reports — what Brutalist's checks said (2026-12-20, Eastern)

Paths in the saved logs are shortened to start at `final-project-demo/`.

| Run | Gates | Result | What was fixed |
|---|---|---|---|
| 1. `./art run` | F | **FAIL**: no `FACTCHECK.md`, `SHOTLIST.md`, `PROMPTS.md` (nothing rendered) | Wrote the paperwork set: every claim and its source, the shot list, the (empty) prompt list |
| 2. `./art run` | F, L, A, W, render, V | L, A, W clean on all 12 scenes; **V: 1 MAJOR**, low contrast in B09's middle frame (light-grey "seen before" cards pulled the average ink contrast to 0.27, below 0.30) | B09's nine "seen before" cards are now a darker grey. Log: `run-2-full-render.log.md` |
| 3. `./art run` | A, W, V | B09 clean; **V: 0 BLOCKER, 0 MAJOR** | — |
| 4. `./art final` | T | **FAIL**: B11, the thick terracotta outline on "narrow" read as terracotta text (2.74:1, below 4.5:1) | B11's outline and check mark are now the darker rust colour (5.27:1) |
| 5. `./art run`, `./art final` | A, W, V, T | **all pass**; master written (189.8 s, 17:25, SHA-256 `7269bb87…7e48`) | — . Logs: `runs-3-4-and-final.log.md` (the log of run 4 was overwritten by run 5; its finding is quoted above) |
| 6. `./art run`, `./art final` | A, W, V, T | **all pass**; B01, B08, B09 re-rendered so "drawing" fades in with the picture (Varnika's request); new master 18:00, SHA-256 `9e7f21bb…6436` | Log: `run-6-label-timing.log.md`. The gate files in this folder are from run 6 |

The two "SKIN LINT" lines in every run are notes, not failures. They name the instructor's branded opening and closing
components, which this film leaves out on purpose (`bookend_exempt` in `beat_sheet.json`).

Files: `gate-T-TYPECHECK.md` (Gate T, final pass), `gate-V-REPORT.md` and `gate-V-contact-sheet.png` (Gate V, final pass).
