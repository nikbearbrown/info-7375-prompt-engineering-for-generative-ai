# Frictional audit, run 1 (static)

`report.md` and `report.json` are the tool's output, copied byte for byte from the output folder. Nothing in them was edited.

| Field | Value |
|---|---|
| Tool | Frictional, https://github.com/nikbearbrown/frictional |
| Tool commit | `ad1df6f110f1aa4a0853dd769cd9fefd281c1be4` (2026-12-04, "Track open audit questions across student and reviewer passes") |
| Report skill version | 0.2.0 (report schema 2) |
| Python | 3.12.14, Homebrew `python3.12`, chosen by the tool's `./frictional` launcher because the system `python3` is 3.9.6 |
| Audited project commit | `728dc4ff16340826f26b934fdccd97babc7e1301` (branch `final-project-aravind-r`). `git status` showed the folder clean before and after the run, so the audited working tree matched this commit. |
| Run time (UTC) | 2026-12-20T16:43:52Z to 16:43:53Z; the report records `created_at` 2026-12-20T16:43:53+00:00 |
| Mode | Static, student mode. No `--run`, so no project code was installed or executed. The report's "Container run" section says "Not run". |
| Exit code | 0; stdout `Wrote report.md and report.json.`; stderr empty |

## Command

Run from the tool's clone (`~/tools/frictional`, outside the course repository). `<course-repo>` stands for the local root of this repository; the absolute path is left out on purpose.

```sh
./frictional audit "<course-repo>/fall-2026/aravind-r/final-project" --out ~/frictional-report-1
```

## SHA-256

| File | SHA-256 |
|---|---|
| report.md | `3ab5105dcb7f4de56d9e95c4276fa1b3702e5b2a775bd9f41556ad0b2e3de92a` |
| report.json | `c62fbe3310c13a10fa2a59e030fd7f180011a6a1c3b6d6b9b4031a30a05ead79` |

Before committing, both reports were scanned for absolute paths (`/Users/`, `/private/`, `/tmp/`, `/var/folders`, `~/`) and for secrets and email addresses. Neither file contains any. The only hits for "secret" were the tool's own boilerplate sentence.
