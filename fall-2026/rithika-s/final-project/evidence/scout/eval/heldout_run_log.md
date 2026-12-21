# Held-out and no-answer run log

Every held-out or no-answer invocation of scripts/eval_mini.py is logged here before it starts and again with its outcome (contract section 14: held-out is run once; any rerun is logged with its reason).

## heldout: started 2026-12-17T17:30:59+00:00
- command: `uv run python scripts/eval_mini.py --split heldout`
- evaluator commit: f125edc187abdea87f1cb510ac492db6ec1c9935
- uncommitted files at start (evaluation outputs only): ['evidence/scout/eval/heldout_console.txt']
- outcome: OK, finished 2026-12-17T17:31:04+00:00 (5 s)
- hits: Scout v1 12/18; Scout v2 12/18; bm25_search top-3 14/18; dense_search top-3 15/18; hybrid_search top-3 14/18
- outputs: evidence/scout/eval/heldout_per_query.csv, evidence/scout/eval/heldout_summary.json, evidence/scout/eval/heldout_summary.txt

## noanswer: started 2026-12-17T17:31:10+00:00
- command: `uv run python scripts/eval_mini.py --split noanswer`
- evaluator commit: f125edc187abdea87f1cb510ac492db6ec1c9935
- uncommitted files at start (evaluation outputs only): ['evidence/scout/eval/heldout_console.txt', 'evidence/scout/eval/heldout_per_query.csv', 'evidence/scout/eval/heldout_run_log.md', 'evidence/scout/eval/heldout_summary.json', 'evidence/scout/eval/heldout_summary.txt', 'evidence/scout/eval/noanswer_console.txt']
- outcome: OK, finished 2026-12-17T17:31:14+00:00 (3 s)
- abstention_accuracy: Scout v1 3/8; Scout v2 4/8; bm25_search top-3 0/8; dense_search top-3 0/8; hybrid_search top-3 0/8
- outputs: evidence/scout/eval/noanswer_per_query.csv, evidence/scout/eval/noanswer_summary.json, evidence/scout/eval/noanswer_summary.txt

## success rule: applied 2026-12-17T17:31:21+00:00
- command: `uv run python scripts/success_rule.py` (reads heldout_summary.json and noanswer_summary.json; runs no queries)
- evaluator commit: f125edc187abdea87f1cb510ac492db6ec1c9935
- outputs: evidence/scout/eval/success_rule.json, evidence/scout/eval/success_rule.txt

## lock: both splits locked after the runs above (2026-12-17T17:32:50+00:00)
- eval_mini.py now refuses --split heldout and --split noanswer unless given --confirm-rerun and a non-empty --reason; a rerun writes to evidence/scout/eval/reruns/<stamp>_<split>/ and is appended here with its reason.
- no rerun has been made.
