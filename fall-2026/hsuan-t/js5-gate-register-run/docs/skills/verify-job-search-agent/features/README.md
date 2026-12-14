# Job-search agent feature map

What a user can do with JS4, one page per feature. Read `docs/skills/verify-job-search-agent/SKILL.md` first.
There is no agreed plan yet: expected results come from the project's README.md, EVIDENCE.md and
MEMORY.md; anything nothing promises is marked `(observed, not agreed)`.

## Baseline preconditions

- A fresh run folder, `python3 docs/skills/verify-job-search-agent/scripts/js4-verify launch <run>`, `doctor <run>` ok.

## Features

- [SEEDED run and memory](./seeded-run.md): `python -m job_agent.js4 --seeded-from <capture>` checks both boards against a saved capture and saves versioned memory; a repeat on the default state is refused with `004`. (proven 2026-12-12 at a459bf2c46f3)
- [Planted wrong count](./planted-count.md): `--plant-summary stripe.fetched=99` plants a wrong count; the recount contradicts and withholds it. (proven 2026-12-12 at a459bf2c46f3)
- [Premortem version gate](./premortem-gate.md): `reports/js4_premortem_trigger.py --gate off|on` shows two writers losing Stripe's notes without the gate and keeping both with it. (draft)
- [JS5 verify command](./js5-verify.md): `python fall-2026/hsuan-t/js5-gate-register-run/verify.py` prints one `PASS|FAIL|PENDING` line per JS5 check and `xfail: N` last; exit 0/1/2. (draft)
- [JS5 skip rate](./js5-skip-rate.md): `run_eval.py` screens the seeded eval set, `recompute_skip.py <decisions.jsonl>` recomputes the skip rate; verify's `skip-rate` needs ≥ 0.50 and a match with EVAL_REPORT.md. (draft)
- [JS5 approval gate](./js5-approval-gate.md): `gate/fingerprint.py shortlist/shortlist.json` prints the shortlist SHA-256; verify's `approval` line is PENDING until cleared, FAIL on a wrong fingerprint. (proven 2026-12-13 at c350dfeabc18)
- [JS5 controlled failure](./js5-controlled-failure.md): `failure/evidence/01-trigger.txt`, `02-caught.txt`, `03-recheck.txt` show the planted screen bug, `skip-rate: FAIL` with exit 1, then `skip-rate: PASS`; `check_order.py` prints `prediction-before-trigger: PASS`. (draft)

- [JS5 link checker](./js5-check-links.md): `check_links.py` checks every relative link in the JS5 folder and the quotes in CLAIMS.md and docs/07-evidence.md; prints `broken: 0` when all open. (proven 2026-12-13 at c350dfeabc18)
- [JS5 supervised run](./js5-supervised-run.md): `supervised_run.py` reads the approved shortlist once into `runs/supervised-<stamp>/snapshot.json`, gates it, checks each posting with GETs to allow-listed hosts; `check_order.py` prints `approval-before-supervised-run`. (proven 2026-12-13 at 19b2c6d06a58)

## Not mapped yet

- LIVE run: `python -m job_agent.js4 --live` (needs network to the two board hosts)
- Old capture over a copy of real state refused with `stale_data`
- Posting-injection demo: `reports/js4_injection_demo.py`
- Facts recount: `reports/js4_facts.py`
- Plan-review recheck: `reviews/verify_review.py`
- Pay pattern recheck: `reports/js4_pay_recheck.py`
- Hand check of five raw results: `reports/js4_hand_check.py`
- Older JS2/JS3 agent: `python -m job_agent` (board watch, rule judge, optional Claude judge)
- MCP server: `job_agent/mcp_server.py`
- Audit, shortlist and experiment report scripts in `reports/`, and `checks/total_check.py`
- The `demo/finished_wrong/run_demo.py` demo
