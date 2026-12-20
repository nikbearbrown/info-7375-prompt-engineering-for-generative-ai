#!/bin/sh
# The left window of examples/gate-demo.sh, which opens it: the review terminal for the run folder
# gate-demo.sh made. You type every answer here yourself.

cd "$(dirname "$0")/.." || exit 1
RUN=$(sed -n 1p /tmp/mcpfw-take-current 2>/dev/null)
PY=$(sed -n 2p /tmp/mcpfw-take-current 2>/dev/null)
NAME=$(sed -n 3p /tmp/mcpfw-take-current 2>/dev/null)
[ -d "$RUN" ] && [ -x "$PY" ] || { echo "Run sh examples/gate-demo.sh first."; exit 1; }

# Terminal names a window after the folder its shell last reported, the home folder here: report
# this one, so the title shows final-project and not your user name. Then a title, the left half
# of the screen (gate-demo-place.js; 98 by 54 characters if that fails), and a clear screen,
# scrollback included, which also removes the line Terminal typed to start this script.
printf '\033]7;file://%s%s\007' "$(hostname)" "$(printf '%s' "$PWD" | sed 's/ /%20/g')"
printf '\033]0;review terminal: the human gate\007\033[8;54;98t'
osascript -l JavaScript examples/gate-demo-place.js left "$(tty)" > /dev/null 2>&1
printf '\033[H\033[2J\033[3J'

export LOGNAME="${NAME:-$LOGNAME}"
exec "$PY" -m mcpfw review --state "$RUN/state" --watch
