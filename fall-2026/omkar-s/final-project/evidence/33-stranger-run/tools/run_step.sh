#!/bin/sh
# Usage: run_step.sh NN-name -- command...
# Runs one README command inside Omkar's folder with a minimal PATH (Node 24.22.2, no `claude`),
# and saves the command, its output, exit code and timing to logs/NN-name.txt.
set -u
R="$HOME/<runner-folder>"
P="$R/checkout/fall-2026/omkar-s/final-project"
name="$1"; shift; [ "$1" = "--" ] && shift
log="$R/logs/$name.txt"
cd "$P" || exit 1
export PATH="$HOME/.nvm/versions/node/v24.22.2/bin:/usr/bin:/bin:/usr/sbin:/sbin"
{
  echo "\$ $*"
  echo "# started $(date '+%Y-%m-%d %H:%M:%S %Z') in fall-2026/omkar-s/final-project"
  start=$(date +%s)
  sh -c "$*" </dev/null 2>&1
  code=$?
  echo "# exit code $code, $(( $(date +%s) - start )) s"
} > "$log" 2>&1
tail -25 "$log"
