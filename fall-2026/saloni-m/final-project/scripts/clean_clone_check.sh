#!/bin/sh
# Clean-clone run: clone the repository into an empty temp folder and run the README's offline commands.
# Usage:  sh scripts/clean_clone_check.sh [repo-url] [branch]
# Default: the course repository on GitHub, branch saloni-m/final-project (must be pushed first).
set -u
REPO="${1:-https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git}"
BRANCH="${2:-saloni-m/final-project}"
DIR="$(mktemp -d)/clone"
echo "# clean-clone run $(date -u +%FT%TZ)"
echo "# repo $REPO  branch $BRANCH  into $DIR"
echo "# $(python3 --version 2>&1) | $(git --version) | $(uname -sr)"
git clone --quiet --depth 1 --branch "$BRANCH" --filter=blob:none --sparse "$REPO" "$DIR" || exit 1
cd "$DIR" && git sparse-checkout set fall-2026/saloni-m && cd fall-2026/saloni-m/final-project || exit 1
echo "# commit $(git rev-parse HEAD)"
step() { echo; echo "\$ $*"; "$@"; echo "[exit $?]"; }
step python3 -m unittest discover -s tests -t .
step python3 -m optc.evaluate --set failures
step python3 -m optc.loop --snapshot eval/evidence-snapshot-2026-12-20-v2.json --set dev --label clean-clone
step python3 scripts/worked_example.py greenhouse:pathai:8696764002
step python3 -m optc.packet_check
echo; echo "# done; the clone is left at $DIR for inspection"
