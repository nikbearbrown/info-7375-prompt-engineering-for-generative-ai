# data-boundary

Packet document 2 of 10 (Ch15 L122). The full register is [REGISTER.md](../REGISTER.md). This page is its boundary summary, and it is what constrains the [action-surface map](action-surface-map.md).

Labels follow the project's real policy: personal data stays local, and GitHub gets the fictional persona only.

| Source | Class | Provenance | Access | Retention / deletion | Excluded? |
|---|---|---|---|---|---|
| Greenhouse board JSON (anthropic, hubspotjobs) | public | `boards-api.greenhouse.io`, GET, saved gzipped under `runs/*/raw/` with SHA-256 in `trace.json` | anyone with the repo | through the course; GitHub deletion would need a history rewrite, recorded as a limit, not promised (REGISTER §2) | no |
| Ashby board JSON (notion) | public | `api.ashbyhq.com`, GET, same handling | same | same | no |
| JS3/JS4 saved runs, read-only (the F1 replay, the evaluation-set sources) | public | `../js3-filter-tool-score/runs/2026-11-26T02-20-27Z-content`, `../js4-plan-evidence-memory/runs/2026-11-30T10-28-55Z-day2-live-p1` | read only; JS5 never writes there (`policy.WRITE_ROOTS`) | as their own assignments | no |
| Priya Nair persona | synthetic | Reallocation Engine `priya-nair` example, via JS4 | repo | through the course | no |
| Mayank's decisions, chat excerpts, consumption markers | personal (his own) | typed by him; [notes/](../notes/), [decisions/](../decisions/) | repo | through the course | no |
| Claude Code session transcripts | personal | local Claude Code logs | local only | not managed here | **yes**, only approved excerpts are in `notes/` |
| Mayank's real résumé, contacts, tracker | personal | his own files | never in this folder | n/a | **yes** |
| Names of people inside posting text | unknown, not scanned | inside the public posting text | repo, inside raw JSON | as the raw JSON | never extracted (REGISTER §4 Never 5) |

**Scanned:** 0 email addresses in the 1,818 posting records JS5 saved ([claims/recompute.txt](../claims/recompute.txt) R9). Person names were not scanned.
