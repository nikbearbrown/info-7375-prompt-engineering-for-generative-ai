# The stranger-run preflight, part 4 (Claude Code, 2026-12-19). The README's remaining commands that part 2b did
# not run, in the same clone after part 2b added the JS2-JS5 folders: the deliberate failure cases, the held-out
# re-read and the simulated shortlist. All three print only and write nothing; git status at the end shows it.
# Run from the final-project folder, in the same clean environment as part 1.
set -e
cd /tmp/fp-preflight/info-7375-prompt-engineering-for-generative-ai/fall-2026/yash-s/final-project
git log -1 --format='%h %s'
NET='(version 1)(allow default)(deny network-outbound (remote ip "*:*"))'
sandbox-exec -p "$NET" python3 -B evaluation/failure_cases.py --print-only
sandbox-exec -p "$NET" python3 -B evaluation/evaluate.py --reread evaluation/results/heldout.json --print-only
sandbox-exec -p "$NET" python3 -B gate_cli.py show --offline
git status --short
find . -name __pycache__ | wc -l
