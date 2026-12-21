# Frictional audit, run 3 (static, final committed tree)

`report.md` and `report.json` are the tool's output, copied byte for byte from the output folder. Nothing in them was edited.

| Field | Value |
|---|---|
| Tool | Frictional, https://github.com/nikbearbrown/frictional |
| Tool commit | `ad1df6f110f1aa4a0853dd769cd9fefd281c1be4` (same as runs 1 and 2; the clone had no local changes) |
| Report skill version | 0.2.0 (report schema 2) |
| Python | 3.12.14, Homebrew `python3.12`, chosen by the tool's `./frictional` launcher because the system `python3` is 3.9.6 |
| Audited project commit | `5ed184b455cda644991ac7d305a0770aa965c16e` (branch `final-project-aravind-r`, "Final docs: recording details, sign-off and decision"). `git status` showed the folder clean before and after the run, so the audited working tree matched this commit. |
| Run time (UTC) | 2026-12-21T02:42:15Z (Dec 20, 21:42:15 EST); the report records `created_at` 2026-12-21T02:42:15+00:00 |
| Mode | Static, student mode. No `--run`, so no project code was installed or executed. The report's "Container run" section says "Not run". |
| Exit code | 0; stdout `Wrote report.md and report.json.` |

## Command

Run from the tool's clone (`~/tools/frictional`, outside the course repository). `<course-repo>` stands for the local root of this repository; the absolute path is left out on purpose.

```sh
./frictional audit "<course-repo>/fall-2026/aravind-r/final-project" --out ~/frictional-report-3
```

## SHA-256

| File | SHA-256 |
|---|---|
| report.md | `bf0feee07dc926fe7492f94815243d4fbdb2ae9bd6a16f47c2a97aba3b485fd4` |
| report.json | `63f9ab32146d03901c252f6fbd5de3f7ad10cabd16987e6d17657184dda45219` |

Before committing, both reports were scanned for absolute paths (`/Users/`, `/private/`, `/tmp/`, `/var/folders`, `/home/`, `~/`) and for secrets, email addresses and personal names. Neither file contains any. The only hits for "secret" were the tool's own boilerplate sentence.

## Comparison with runs 1 and 2

Run 1 audited commit `728dc4ff1`. Run 2 scanned a working tree that was not yet committed, and its README records no Python version or project commit. Run 3 audited the final committed tree. The figures below are copied from the three reports.

| | Run 1 | Run 2 | Run 3 |
|---|---|---|---|
| Next steps | P1: add dated entries to FRICTIONAL.md. P2: add a LICENSE. P2: add an Install section to the README. | Four P2 "Fill in" items for FRICTIONAL.md: Friction and response (2 entries), Human and AI contributions (11), Learning and uncertainty (9), Traceable process (1) | The same four P2 "Fill in" items: Friction and response (2), Human and AI contributions (13), Learning and uncertainty (9), Traceable process (1) |
| FRICTIONAL.md entries | 0 | 17 (17 dated, 1 retrospective) | 19 (19 dated, 1 retrospective) |
| Template rows filled | none | Friction 14/16, Human and AI 5/16, Learning 7/16, Traceable 16/17 | Friction 16/18, Human and AI 5/18, Learning 9/18, Traceable 18/19 |
| README heading cues not recognized | purpose, install, example, test, license, AI-use | purpose | none |
| LICENSE | not found (P2 step) | found | found |
| Filled prediction | none found | none found | none found |
| First-parent commits touching the folder | 27 | 28 | 32 |
| Files seen in bounded scan | 523 | 527 | 533 |

Since run 1, the P1 step and both P2 steps (LICENSE and Install) are gone. Between runs 2 and 3, the two new FRICTIONAL.md entries filled Friction and response and Learning and uncertainty but left Human and AI contributions blank, which is why that count rose from 11 to 13. All three runs report no filled prediction in PREDICTIONS.md, and all three report 0 entries naming what was done next.
