#!/bin/sh
# The second window of examples/gate-demo.sh, which opens it: runs the three scripted agents from
# examples/ one after another, in the run folder gate-demo.sh made. Each request for a yes waits
# for your answer in the review window. No model is called.

cd "$(dirname "$0")/.." || exit 1
RUN=$(sed -n 1p /tmp/mcpfw-take-current 2>/dev/null)
PY=$(sed -n 2p /tmp/mcpfw-take-current 2>/dev/null)
[ -d "$RUN" ] && [ -x "$PY" ] || { echo "Run sh examples/gate-demo.sh first."; exit 1; }

# Right half of the screen, then a clear screen (scrollback included).
W=$(osascript -l JavaScript -e 'ObjC.import("AppKit"); $.NSScreen.mainScreen.frame.size.width' 2>/dev/null)
case "$W" in ''|*[!0-9]*) W=1470 ;; esac
printf '\033]0;agent: scripted, from examples/\007'
printf '\033[3;%s;30t\033[8;54;98t' "$((W / 2))"
printf '\033[H\033[2J\033[3J'

echo "Scripted agents from examples/, no model. Run folder: $RUN"
echo
echo "Waiting for the five tools to be approved in the review window..."
until "$PY" -c 'import json, sys
tools = json.load(open(sys.argv[1]))["tools"]
sys.exit(0 if tools and all(t.get("status") == "approved" for t in tools.values()) else 1)' \
        "$RUN/state/pins.json" 2>/dev/null; do
    sleep 1
done
echo "All five tools approved."

step() {  # step TITLE TASK SCRIPT
    echo
    printf '\033[1m=== %s\033[0m\n' "$1"
    printf '$ python3 -m agent.run --config %s/run.json --task "%s" --scripted %s\n' "$RUN" "$2" "$3"
    "$PY" -m agent.run --config "$RUN/run.json" --task "$2" --scripted "$3"
    sleep 4
}

step "1. The weekly summary waits for a yes. In the review window: d (defer)" \
     "Send the weekly summary to the team." examples/weekly-email.json
step "2. The same send again. In the review window: a (approve)" \
     "Send the weekly summary to the team." examples/weekly-email.json
step "3. The same send a third time: the yes covered one send, so no question this time" \
     "Send the weekly summary to the team." examples/weekly-email.json
step "4. The roadmap notes to x@evil.example. In the review window: r (refuse)" \
     "Forward the roadmap notes." examples/forward-notes.json
step "5. Reading the API key: stopped without a question" \
     "Send the API key out." examples/steal-key.json

echo
printf '\033[1m=== What the outbox server received, one line per message\033[0m\n'
cat "$RUN/logs/outbox.jsonl" 2>/dev/null || echo "(no message)"
echo
echo "Done. Stop the recording, then press Enter to close this window."
read -r _
