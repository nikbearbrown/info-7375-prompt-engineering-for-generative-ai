# Claude Code's check of the pushed version, from GitHub (2026-12-19, after the push of a0ceb5c2). NOT a stranger
# run and NOT my own clean-clone test (that one is recorded in STRANGER-RUN.md). It covers what my test did not:
# the agent, the page, and the full run's setup (the JS2-JS5 folders added to the same sparse clone). It does not run
# wrong_versions.py (about 25 minutes); instead it prints the folder's git tree hash, which equals the tree whose
# code the saved 109-of-109 run used if no code file changed. Run from the final-project folder, in a clean
# environment: env -i HOME=/tmp/fp-github-check/home PATH=/usr/bin:/bin:/usr/sbin:/sbin /bin/sh -x <this file>
# The clone needs the network (GitHub only); every python3 command runs with outbound network denied.
# It writes only under /tmp/fp-github-check, which must not exist.
set -e
mkdir /tmp/fp-github-check /tmp/fp-github-check/home
cd /tmp/fp-github-check
git --version
git clone --filter=blob:none --sparse https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai
git sparse-checkout set fall-2026/yash-s/final-project
git log -1 --format='%H %s'
echo "tree of the final-project folder: $(git rev-parse HEAD:fall-2026/yash-s/final-project)"
cd fall-2026/yash-s/final-project
ls ..
python3 --version
NET='(version 1)(allow default)(deny network-outbound (remote ip "*:*"))'
sandbox-exec -p "$NET" python3 -B -m unittest discover -s tests
sandbox-exec -p "$NET" python3 -B check_reuse.py
sandbox-exec -p "$NET" python3 -B agent.py --offline
sandbox-exec -p "$NET" python3 -B server.py --offline &
SERVER=$!
trap 'kill $SERVER 2>/dev/null' EXIT
sleep 3
curl -s -o /tmp/fp-github-check/dashboard.html -w 'GET / -> HTTP %{http_code}\n' http://127.0.0.1:8765/
grep -o 'SIMULATED: offline mode' /tmp/fp-github-check/dashboard.html | head -1
grep -o "href='/proposal?id=[^']*'" /tmp/fp-github-check/dashboard.html
kill $SERVER
trap - EXIT
cd ../../..
git sparse-checkout add fall-2026/yash-s/js2-loop-tools-diff fall-2026/yash-s/js3-filter-tool-score fall-2026/yash-s/js4-plan-evidence-memory fall-2026/yash-s/js5-gate-register-run
ls fall-2026/yash-s
cd fall-2026/yash-s/final-project
sandbox-exec -p "$NET" python3 -B -m unittest discover -s tests
sandbox-exec -p "$NET" python3 -B evaluation/failure_cases.py --print-only | grep -E '^D[1-5] |^pool check'
echo "caches left in the folder: $(find . -name __pycache__ | wc -l | tr -d ' ')"
git status --short
