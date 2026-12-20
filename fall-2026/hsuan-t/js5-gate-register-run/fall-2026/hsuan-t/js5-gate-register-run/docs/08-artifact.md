# 08 — Artifact

What a TA runs and gets:

- [README.md](../README.md): three commands from a clean clone, then the sign-off.
- [runs/supervised-2026-12-14T012150Z/](../runs/supervised-2026-12-14T012150Z/): the supervised run made
  by [supervised_run.py](../supervised_run.py) — snapshot.json (shortlist bytes read once),
  [gate-decision.txt](../runs/supervised-2026-12-14T012150Z/gate-decision.txt) and run.log.
- [verify.py](../verify.py): one `PASS`, `FAIL` or `PENDING` line per check; exit 0, 1 or 2.
- [check_links.py](../check_links.py): every relative link in this folder; `broken: 0` when all open.
- [check_order.py](../check_order.py): rule documents before gate code, prediction before trigger,
  prediction before review.
- [run_eval.py](../run_eval.py) and [recompute_skip.py](../recompute_skip.py): the skip rate and its recount.
- Evidence: [failure/evidence/01-trigger.txt](../failure/evidence/01-trigger.txt),
  [EVAL_REPORT.md](../EVAL_REPORT.md), [CLAIMS.md](../CLAIMS.md).
