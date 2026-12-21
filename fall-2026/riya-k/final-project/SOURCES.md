# Sources, contributions, licenses

## What I used
| Source | Use | License / terms |
|---|---|---|
| Chinook sample database (`data/Chinook_Sqlite.sqlite`), copied from my film folder `../final-project-film/evidence/data/` | the only data the agent reads | MIT license, Copyright (c) 2008-2024 Luis Rocha (`data/CHINOOK-LICENSE.md`, kept with the file) |
| Python 3 standard library (`sqlite3`, `json`, `hashlib`, `subprocess`, `unittest`, …) | everything; no third-party packages | PSF License |
| Claude Code 2.1.345, model `claude-opus-5-5`, through my NEU Claude Code access | (1) the agent's live model, via headless `claude -p` with no tools; (2) my building assistant in this session; (3) the read-only reviewer in the audit | Anthropic terms |
| My earlier course work: the Ground Truth SQL films and evidence (`../final-project-film/`: gold questions Q01–Q08, `cross_check.py` idea), my JS5 gate (`../js5-gate-register-run/js5/gate.py`, adapted into `gtsql/gate.py`) | starting points | my own work |
| Course chapters 13–15 (gates, sign-off, the ten-document packet) | structure of the packet | course materials |

## Driver's seat: what Claude did, what I did

| Part | Claude (Claude Code, this session, 2026-12-15 → 2026-12-20) | Me (Riya) |
|---|---|---|
| Project choice | proposed options | **chose** Ground Truth SQL as an agent, not the job-search agent (2026-12-15) |
| Design decisions | wrote CONTRACT.md wording and the details labeled [C] | **decided** 3 attempts, 150-call cap, the report card as the gate, fan-out as the controlled failure, 10 dev + 20 held-out, the loop-vs-single-shot comparison, the second-person check; read and **approved** the contract before code |
| Questions + gold SQL | drafted all 22 new questions and all gold SQL, wrote the plain-Python recompute | **hand-checked 8 gold answers against raw rows**, counting and adding myself (eval/hand-check.md) |
| Code | wrote all code in `gtsql/`, `tools/`, `tests/` (tests before the implementation) | ran the review pages; can explain the loop, the policy and the gate |
| Runs | ran the live and SEEDED runs, the probes, the clean-clone test | — |
| Controlled failure | staged it (SEEDED) and explained fan-out to me with invoice 236 | **wrote the recovery review** (a–d) and **chose the fix** (warning + code check, after Claude pointed out a warning alone could not be shown) |
| Gate | built the review page and the gate | **approved** the held-out report card after checking results against gold |
| Packet, README, findings | drafted them from the records | decisions, predictions, FRICTIONAL, transfer reflection and signature are mine (see those files) |
| Review | a separate read-only Claude session reviewed the packet ([packet/09-audit-note.md](packet/09-audit-note.md)) | **predicted findings first and judged each one** |

**Why those parts stay mine:** so that it has human interference and human in the loop checking what is right and what is wrong (my words, 2026-12-20)

All Claude responses shown in this folder (run logs, probe records, the review) are ones actually received, with dates
in the files. SEEDED and scripted outputs are labeled "not Claude" in their logs.
