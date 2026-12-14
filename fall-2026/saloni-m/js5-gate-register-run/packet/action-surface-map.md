# 3. Action-surface map

Previous: [data-boundary](data-boundary.md). Next: [plan](plan.md).

What each part **can** do (capability) and what it is **allowed** to do (authority). JS1 chose the
smallest surface for Claude: one posting in, one verdict out, no tools
([JS1 ACTION-SURFACES](../../js1-contract-and-watch/ACTION-SURFACES.md)). JS5 keeps that and adds one
write that needs a person's approval.

| part | read | propose | write | send | publish | authority needed | external or irreversible? |
|---|---|---|---|---|---|---|---|
| `js5.propose` | 3 board APIs (GET); per-job liveness (GET); or, with `--seeded`, a saved JS3 snapshot under `../js3-filter-tool-score/out/snapshots/` (no network) | a shortlist | `out/runs/`, `out/proposals/` | GET requests only | — | none beyond the allow-list | no: local files, re-creatable |
| `js5.evaluate` | `eval/eval_set.json`; 10 fresh GETs, or none with `--offline` (then the JS4 'gone' dates already copied into the set are used) | — | `out/eval/` | GET | — | none | no |
| `js5.gate` | a proposal; `verify` also does the A9 fresh GETs | — | `out/approvals/`, `out/decisions.jsonl`, `out/verify/` | — | — | **an approver in `config/owners.json`** + the typed fingerprint prefix | no, but it is the record of who said yes |
| `js5.act export` | approval + proposal; fresh GETs (A9) | — | `out/tracker/approved-<id>.csv`, and an export or refusal record in `out/act/`; `--naive` (controlled failure only) writes only `out/failure/` | GET | — | **an approval that counts (A1–A9)** | **leads to an irreversible act outside the agent**: I apply by hand from this file |
| `scripts/build_eval_set.py` | JS3's committed labels and raw responses (`../js3-filter-tool-score/`); JS4's `out/state/seen.json` | — | `eval/eval_set.json` | — | — | none | no |
| Claude (`claude -p`) | only the text pasted into its prompt | a draft report; a review | nothing (no tools, empty temp dir) | nothing | nothing | none | no |
| Claude Code (the coding agent in the Claude desktop app; every JS5 commit carries "Co-Authored-By: Claude Opus 5.5") | this repository, including the JS1–JS4 folders; the boards and job pages through the commands it ran; one `curl` GET of `jobs.ashbyhq.com/robots.txt` ([`evidence/robots-jobs.ashbyhq.com-20261214T012123Z.txt`](../evidence/robots-jobs.ashbyhq.com-20261214T012123Z.txt)) | proposals, by running `js5.propose` (the `--exclude`/`--only` lists came from Saloni) | the code, tests, `config/*.json` (including eligibility v1.1 and the G2/G3 changes, APPROVAL §10), every document it drafted, and the 12+ local commits on the branch. It ran `js5.propose`, `js5.evaluate`, `js5.gate show`/`verify`, `js5.act export` (after Saloni's approvals) and `scripts/*.py`. It did **not** run `js5.gate decide`: Saloni typed every decision ([evidence](evidence.md)) | GET requests, through those commands | **nothing**: no push | Saloni's instructions in the chat, and Claude Code's own per-command permission prompts. No code separates its shell from Saloni's: a typed `--by` name is not authentication (audit R10) | no: local files and local commits. One mistaken command (a misspelled `--exclude` uid, 2026-12-14 00:34 UTC) is in [evidence](evidence.md) |
| me | everything | — | decisions (`js5.gate decide`), my written sections; config changes are mine to accept, but G1–G3 were made by Claude Code (APPROVAL §10) | applications, by hand | GitHub | — | **yes**: applications and the GitHub push |

**Capabilities that do not exist** (so no authority can grant them): POST, login, email, messaging,
filling a form, writing outside `out/` ([REGISTER §3](../REGISTER.md), `TestPolicy`).

**Checked against the data boundary (corrected after audit R11):** every read in this table is inside
[data-boundary](data-boundary.md)'s "inside" list, which now includes the earlier assignments' committed
files that `--seeded` and `build_eval_set.py` read. The one read that crosses a new host,
`jobs.ashbyhq.com`, is limited by path in `config/sources.json`, tested by `test_ashby_page_host_only_job_pages`.
