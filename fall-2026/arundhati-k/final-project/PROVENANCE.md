# Provenance — what was copied in, from where, unchanged

Copied by Claude Code on 2026-12-13, at Arundhati's go-ahead ("ok..next"). **No code was changed.** Nothing here has
been built for the final project yet; the build waits for my plan, gates and committed holdout.

| here | copied from | commit |
|---|---|---|
| `jsagent3/ jsagent4/ jsagent5/ filter/ persona/ tests/ run.py eval/cases.json data/raw/` | `fall-2026/arundhati-k/js5-gate-register-run/` (JS5, as submitted) | course repo `e0bbe33e` |
| `sponsor/coop_sponsor_check.py`, `sponsor/inputs/brand-aliases.json`, `sponsor/tests/` | fork `the-reallocation-engine`, branch `final/arundhatik26-and-fix`, `scripts/contrib/2026fa/arundhatik26-coop-sponsor-swe-15-1252/` | fork `2f60806` |
| `data/sponsor/sponsor_records_v3_tool_columns.csv` | `data/80-days-to-stay/80-days-csv/mapped_student_employment_targets_v3.csv` in the same fork | fork `2f60806` |
| `data/sponsor/LICENSE-80-days-to-stay-MIT` | `data/80-days-to-stay/LICENSE` (MIT, © 2025 Nik Bear Brown) | fork `2f60806` |

**The sponsor CSV was reduced, not edited.** Only the six columns the matcher reads were kept (`company_name`, `Total
Approvals`, `Approval_Rate`, `top_job_titles_sponsored`, `latest_funding_date`, `median_salary_offered`). Every row is
kept in the original order, and no field spans lines, so CSV line numbers match the original file (30,370 lines both).
Dropped columns include `executive_officers`, `board_directors` and `phone`: names and contact details of real people
that the tool never uses. Whether that is the right boundary is my call in packet/data-boundary.md.

| file | SHA-256 |
|---|---|
| original `mapped_student_employment_targets_v3.csv` (6.1 MB) | `eccdee2addf472b1639269f42eec693b083b7ce251347d5fd0b2856cfdae6270` |
| `sponsor_records_v3_tool_columns.csv` (1.1 MB) | `00448a9b91eca60b1a929d3189644b1b8c556af3fec8c76f574af46a47dd8c06` |

**Tests after copying** (`evidence/logs/00-copied-code-tests.txt`): JS5 64/64 OK. Sponsor: 14 ran, 13 OK, `FullRun`
errored — it looks for fixtures and the Node role scorer by the fork's repo layout, which is not here. The fork ran 26;
the other 12 sit inside `FullRun`. Not fixed yet, on purpose: no matcher code changes before the holdout is committed.
