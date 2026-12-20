# The stranger-run preflight, part 2b (Claude Code, 2026-12-19). Part 2 showed that wrong_versions.py refuses to
# run in a sparse clone of this folder alone: 8 tests read the JS2-JS5 folders and are skipped there, and its
# baseline must pass with nothing skipped. This adds those four folders to the clone made by part 1 (still sparse
# and partial), then runs the tests and every wrong version. Run from the final-project folder, in the same clean
# environment as part 1. About 20-25 minutes.
set -e
cd /tmp/fp-preflight/info-7375-prompt-engineering-for-generative-ai
git sparse-checkout add fall-2026/yash-s/js2-loop-tools-diff fall-2026/yash-s/js3-filter-tool-score fall-2026/yash-s/js4-plan-evidence-memory fall-2026/yash-s/js5-gate-register-run
ls fall-2026/yash-s
cd fall-2026/yash-s/final-project
NET='(version 1)(allow default)(deny network-outbound (remote ip "*:*"))'
sandbox-exec -p "$NET" python3 -B -m unittest discover -s tests
sandbox-exec -p "$NET" python3 -B wrong_versions.py
