# 3. Action-surface map

Previous: [data-boundary](data-boundary.md). Next: [plan](plan.md).

What each part **can** do (capability) and what it is **allowed** to do (authority). JS1 chose the
smallest surface for Claude: one posting in, one verdict out, no tools
([JS1 ACTION-SURFACES](../../js1-contract-and-watch/ACTION-SURFACES.md)). JS5 keeps that and adds one
write that needs a person's approval.

| part | read | propose | write | send | publish | authority needed | external or irreversible? |
|---|---|---|---|---|---|---|---|
| `js5.propose` | 3 board APIs (GET); per-job liveness (GET) | a shortlist | `out/runs/`, `out/proposals/` | GET requests only | — | none beyond the allow-list | no: local files, re-creatable |
| `js5.evaluate` | `eval/eval_set.json`; 10 fresh GETs | — | `out/eval/` | GET | — | none | no |
| `js5.gate` | a proposal | — | `out/approvals/`, `out/decisions.jsonl` | — | — | **an approver in `config/owners.json`** + the typed fingerprint prefix | no, but it is the record of who said yes |
| `js5.act export` | approval + proposal; fresh GETs (A9) | — | `out/tracker/approved-<id>.csv` | GET | — | **an approval that counts (A1–A9)** | **leads to an irreversible act outside the agent**: I apply by hand from this file |
| Claude (`claude -p`) | only the text pasted into its prompt | a draft report; a review | nothing (no tools, empty temp dir) | nothing | nothing | none | no |
| me | everything | — | config, `FILTER.md`, decisions | applications, by hand | GitHub | — | **yes**: applications and the GitHub push |

**Capabilities that do not exist** (so no authority can grant them): POST, login, email, messaging,
filling a form, writing outside `out/` ([REGISTER §3](../REGISTER.md), `TestPolicy`).

**Checked against the data boundary:** every read in this table is inside
[data-boundary](data-boundary.md)'s "inside" list. The one read that crosses a new host,
`jobs.ashbyhq.com`, is limited by path in `config/sources.json`, tested by `test_ashby_page_host_only_job_pages`.
