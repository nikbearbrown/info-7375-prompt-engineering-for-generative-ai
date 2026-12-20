#!/bin/sh
# Build the Canvas zip from the COMMITTED state of this folder only (no caches, no untracked files),
# then print the commit hash and the zip's SHA-256 for Canvas.   Usage: npm run package
set -e
HERE=$(pwd)
TOP=$(git rev-parse --show-toplevel)
PREFIX=$(git rev-parse --show-prefix)
ZIP="$HERE/Salian_Omkar_INFO7375_FinalProject.zip"
if [ -n "$(git status --porcelain -- .)" ]; then echo "uncommitted changes in this folder — commit first"; exit 1; fi
rm -f "$ZIP"
(cd "$TOP" && git archive --format=zip --prefix=final-project/ -o "$ZIP" "HEAD:$PREFIX")
echo "commit: $(git rev-parse HEAD)"
echo "zip:    $ZIP"
shasum -a 256 "$ZIP"
