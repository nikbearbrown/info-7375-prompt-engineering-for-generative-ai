# The stranger-run preflight, part 2 (Claude Code, 2026-12-19): the README's second command, in the clone made
# by part 1. Run from the final-project folder, in the same clean environment as part 1. About 20 minutes.
set -e
cd /tmp/fp-preflight/info-7375-prompt-engineering-for-generative-ai/fall-2026/yash-s/final-project
sandbox-exec -p '(version 1)(allow default)(deny network-outbound (remote ip "*:*"))' python3 -B wrong_versions.py
