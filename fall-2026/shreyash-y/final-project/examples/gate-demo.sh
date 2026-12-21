#!/bin/sh
# The human gate in one command, for trying it or recording a demo (macOS Terminal).
#
#   sh examples/gate-demo.sh [NAME]
#
# Run it from any terminal. It makes a fresh run folder in /tmp and opens two Terminal windows side
# by side: on the left the review terminal (gate-demo-review.command), where you type every answer,
# and on the right the three scripted agents from examples/ (gate-demo-agents.command), played one
# after another. NAME is the name the review records for your answers (it sets LOGNAME for the
# review command only); it defaults to your user name. The agents are scripted, not a model: each
# plays the actions in its file.

cd "$(dirname "$0")/.." || exit 1
RUN=$(mktemp -d /tmp/mcpfw-take.XXXXXX) || exit 1
python3 -m evals.setup "$RUN" > /dev/null || exit 1
printf '%s\n%s\n%s\n' "$RUN" "$(command -v python3)" "${1:-$LOGNAME}" > /tmp/mcpfw-take-current

# The agents first, so that the review window opens last and has the keyboard.
if open -a Terminal "$PWD/examples/gate-demo-agents.command" &&
    open -a Terminal "$PWD/examples/gate-demo-review.command"; then
    echo "Opened two Terminal windows: the review terminal on the left, the agents on the right."
    echo "Type your answers in the left one. This window is not needed any more."
else
    echo "Could not open Terminal. In two terminals in this folder, run first"
    echo "  sh examples/gate-demo-review.command"
    echo "and then"
    echo "  sh examples/gate-demo-agents.command"
    exit 1
fi
