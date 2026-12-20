# Plan draft 2 claims vs the code — code inspection, 2026-12-19 15:24 EST

Run by Claude Code at Arundhati's request ("confirm that the code actually checks ..."). Code as committed at
`f7e979c2` (JS5 copied unchanged). Kind of evidence: **code inspection** plus one **offline fixture run** (below).

| plan draft 2 says | status | where |
|---|---|---|
| 3 board requests per collect | **exists** | `run.py` cmd_collect: `collect.Budget(len(collect.BOARDS))`, BOARDS = stripe, figma, notion; `Budget.spend` raises before the 4th |
| only approved hosts | **exists** | `jsagent4/collect.py` ALLOWED_HOSTS = boards-api.greenhouse.io, api.ashbyhq.com; `fetch` raises PermissionError otherwise |
| up to 10 postings shown at a time | **exists** | `jsagent5/gate.py` BUDGET = 10; `make_proposal` items = ready[:10], rest -> next_batch; test `tests/test_gate.py::Budget` |
| approvals expire after 24 h | **exists** | `gate.py` TTL = 24 h; authorize G3 |
| act: postings still exist | **exists** | `gate.authorize` G5: a live C-LIVE GET per item, only after G1–G4 pass; tests at test_gate.py:148, :155 |
| act: text has not changed | **exists** | `gate.authorize` G7: live text re-hashed vs `text_sha256` in the proposal; tests F1 at test_gate.py:226–236 |
| act: sponsor results still match | **NOT BUILT** | no sponsor code in run.py or jsagent5 |
| check once per distinct employer, 3 results | **NOT BUILT** | `sponsor/coop_sponsor_check.py` exists separately; nothing calls it from the agent |
| 25 sponsor lookups per run | **NOT BUILT — proposed decision** | — |
| skip a kept posting with no employer, reason `no employer` | **NOT BUILT** | — |
| `record found` must name one entity + line number | **NOT BUILT** | (the matcher's run-log has `csv_line`; nothing validates it in the agent) |
| sponsor result change invalidates approval | **NOT BUILT** | the fingerprint covers every proposal field, so it will follow once sponsor results are proposal fields — to be tested |

Gap noted: the request-budget test lives in JS4 (`js4-plan-evidence-memory/tests/test_js4.py:119`) and was **not** copied
into this folder's tests. The offline check below is the only evidence here until a test is added.

## Offline fixture run (no network)
```
$ python3 -c "from jsagent4 import collect; b=collect.Budget(len(collect.BOARDS)); ..."
boards 3
request 1 ok
request 2 ok
request 3 ok
request 4 REFUSED: request budget 3 used up before: x3
non-allowlisted host REFUSED: host not on allow-list: example.com
```

## Update 2026-12-19 evening — the "not built" rows, after the build (Claude Code)

Built tests-first (failing run: `02-final-tests-before-code.txt`; passing run: `03-final-tests-after-code.txt`):

| Plan claim | Now | Where |
|---|---|---|
| check_sponsor wired into propose, once per distinct employer | built | `finalagent/agent.py::attach_sponsor`, `finalagent/sponsor_tool.py::check_all`; `run.py cmd_propose` |
| 25-employer budget, rest "not checked (budget)" | built | `sponsor_tool.LOOKUP_BUDGET`; test `test_budget_25_marks_the_rest_not_checked` |
| no employer → skipped "no employer" | built | `attach_sponsor`; test `test_posting_without_employer_is_skipped_with_reason` |
| "record found" must name one entity + line | built | `sponsor_tool.validate`; three `Validation` tests |
| sponsor result in the fingerprint | built | `agent.make_proposal`; test `test_sponsor_result_is_inside_the_fingerprint` |
| sponsor recheck at act (G8), before any live call | built | `agent.authorize`; `run.py cmd_act`; two `ActRechecksSponsor` tests |
| read-only permission policy, no tool may send | built | `finalagent/policy.py`; six `Policy` tests |
| 4th board request refused | test copied back from JS4 | `tests/test_final.py::RequestBudget` |
