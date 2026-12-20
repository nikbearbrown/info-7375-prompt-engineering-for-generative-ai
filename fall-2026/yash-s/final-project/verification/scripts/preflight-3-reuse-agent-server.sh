# The stranger-run preflight, part 3 (Claude Code, 2026-12-19): the README's last three commands, in the clone
# made by part 1. Run from the final-project folder, in the same clean environment. The README then says to open
# the page in a browser; here curl fetches it instead, and the server is stopped afterwards. The server's own
# process has outbound network denied; curl talks to it on 127.0.0.1 only.
set -e
cd /tmp/fp-preflight/info-7375-prompt-engineering-for-generative-ai/fall-2026/yash-s/final-project
NET='(version 1)(allow default)(deny network-outbound (remote ip "*:*"))'
sandbox-exec -p "$NET" python3 -B check_reuse.py
sandbox-exec -p "$NET" python3 -B agent.py --offline
sandbox-exec -p "$NET" python3 -B server.py --offline &
SERVER=$!
trap 'kill $SERVER 2>/dev/null' EXIT
sleep 3
curl -s -o /tmp/fp-preflight/dashboard.html -w 'GET / -> HTTP %{http_code}\n' http://127.0.0.1:8765/
grep -o 'SIMULATED: offline mode' /tmp/fp-preflight/dashboard.html | head -1
grep -o "href='/proposal?id=[^']*'" /tmp/fp-preflight/dashboard.html
kill $SERVER
trap - EXIT
echo "caches left in the folder: $(find . -name __pycache__ | wc -l | tr -d ' ')"
git status --short | head -5
echo "git status lines: $(git status --short | wc -l | tr -d ' ')"
