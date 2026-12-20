#!/bin/sh
# The human gate in one command, for trying it or recording a demo (macOS Terminal).
#
#   sh examples/gate-demo.sh [NAME]
#
# It makes a fresh run folder in /tmp, opens a second Terminal window on the right that runs the
# three scripted agents from examples/ one after another, and runs the review terminal in this
# window, on the left. Every answer is typed by you, in this window. NAME is the name the review
# records for your answers (it sets LOGNAME for the review command only); it defaults to your user
# name. The agents are scripted, not a model: each plays the actions in its file.

cd "$(dirname "$0")/.." || exit 1
RUN=$(mktemp -d /tmp/mcpfw-take.XXXXXX) || exit 1
python3 -m evals.setup "$RUN" > /dev/null || exit 1
printf '%s\n%s\n' "$RUN" "$(command -v python3)" > /tmp/mcpfw-take-current

# Left half of the screen, then a clear screen (scrollback included). Terminals that do not
# support these sequences ignore them; drag the windows into place instead.
printf '\033]0;review terminal: the human gate\007'
printf '\033[3;0;30t\033[8;54;98t'
printf '\033[H\033[2J\033[3J'

open -a Terminal "$PWD/examples/gate-demo-agents.command" ||
    echo "Open a second terminal in this folder and run: sh examples/gate-demo-agents.command"

export LOGNAME="${1:-$LOGNAME}"
exec python3 -m mcpfw review --state "$RUN/state" --watch
