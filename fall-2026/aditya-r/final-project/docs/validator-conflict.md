# The React dashboard and the course validator

Written by Claude (Opus 5.5), 2026-12-18, at Aditya's request: "Retain the React dashboard.
Investigate the Python-only validator conflict against the actual final-project requirements.
Document the discrepancy honestly, preserve functionality and propose a compliant fallback if
necessary. Do not bypass or modify the course validator."

## What each source says

| Source | What it says | Applies to |
|---|---|---|
| Final-project brief, [assignments/assignment-final-project.md](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c/assignments/assignment-final-project.md) (the posted Canvas text) | "Build an agentic system of your own choosing … built in any programming language". The project must also run "from a fresh clone, with exact commands and a toolchain list, in the language you chose." | This assignment |
| Course contributor guide, `AGENTS.md` (repository root) | "Claude is the only external model provider. Do not add other model SDKs, orchestration frameworks, or non-Python implementations." It also says to run `python3 scripts/validate_course.py` before handing off changes. | Contributions to the course materials (lessons, labs, briefs) |
| [docs/instructor-decisions.md](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/5a2d1cb150531b0f9b80742d2b6d79a3cde2c57c/docs/instructor-decisions.md), item 2 under the assignment drafts | The language question is recorded as unsettled: the briefs say "Use any programming language you like" and the course adaptation says "Python-only implementations". | Open instructor decision |
| `scripts/validate_course.py` | Walks the whole repository and reports every file ending in `.js`, `.ts`, `.tsx`, `.jsx`, `.rs`, `.jl` or `.go` as "Non-Python implementation". It skips only `.git`, `.venv`, `learning-artifacts` and `__pycache__`. | Every folder, including student folders |

The assignment text allows any language. The repository-wide rule and its validator do not. The
instructor has not settled which one governs student final projects. This project follows the
assignment brief, and the conflict stays visible here and in the [README](../README.md).

## What the validator reports for this folder (2026-12-18; rechecked 2026-12-18 at `8e9fc192` (date corrected 2026-12-20, R2-01), and again after the link corrections recorded in VERIFICATION.md V-15: still 32 tracked findings, all "Non-Python implementation", exit 1)

Command: `python3 scripts/validate_course.py`, run from the repository root. It exits with code 1.

- **32 findings for this folder**, all "Non-Python implementation". They are the tracked
  TypeScript sources in `web/src/`, `web/vite.config.ts` and the built bundle
  `web/dist/assets/index-*.js`. Nothing else here is flagged: there are no broken links and no
  Python syntax errors.
- **Not counted:** a further 12,712 findings come from `web/node_modules/`, which exists only on
  the machine that built the dashboard. It is excluded by [.gitignore](../.gitignore) and absent
  from a fresh clone.
- **Outside this folder:** the validator also reports 116 non-Python files, 342 broken local links
  and 29 other failures. This folder did not cause them, and they are left alone.

## What was not done

- **The validator was not edited.**
- **The validator was not bypassed.** In particular, nothing was moved into a `learning-artifacts`
  folder, which the validator skips. The brief requires the folder path
  `fall-2026/first-name-last-initial/final-project/`, and moving code to dodge a check would hide
  the conflict rather than resolve it.
- **No finding was suppressed.**

## A compliant fallback, if the instructor rules Python-only

This is a proposal only. It has not been built. It would remove all 32 findings and keep every
backend behaviour, because the dashboard is only a client of the local API in
[server/app.py](../server/app.py).

1. **Server-rendered pages in Python.** Render the nine views as plain HTML from FastAPI routes.
   Use the standard library's `string.Template` or f-strings with `html.escape`, which adds no
   dependency. Every action becomes an HTML form posting to the existing endpoints, with a redirect
   back.
2. **Charts as SVG strings built in Python.** The evaluation bars and training curves become
   server-built SVG, using the same palette and the same tables underneath.
3. **Themes without JavaScript.** CSS `prefers-color-scheme` handles the first visit. A
   `theme=light|dark` cookie, set by a tiny form, records an explicit choice, and the server writes
   the matching class on `<html>`. A cookie read on the server avoids any flash of the wrong theme.
4. **Remove `web/`.** Delete it, including `web/dist`, so no `.js`, `.ts` or `.tsx` file remains.

What the fallback would lose:
- tooltips on hover;
- the in-page review flow without reloads;
- the cross-fade between themes.

What it would keep:
- the snapshot-bound decisions, because the request id and digest travel as hidden form fields;
- the audit trail;
- every refusal path.

The tests in `tests/` would not change. `tests/server/` would gain checks on the HTML pages.

## Decision

Aditya, 2026-12-18: "Retain the React dashboard." The fallback is described, not built. If the
instructor rules that student projects must be Python-only, the fallback above is the path. Whether
that ruling applies to this project is a question for the instructor, not something this repository
decides.
