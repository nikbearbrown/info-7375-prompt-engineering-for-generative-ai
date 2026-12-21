#!/bin/sh
# Build the Canvas zip from the COMMITTED state of this folder only (no caches, no untracked files),
# then print the commit hash and the zip's SHA-256 for Canvas.   Usage: npm run package
# With the demo recording:  npm run package -- /path/to/demo.mp4
# The brief asks for the recording in the submission but keeps MP4s out of GitHub (*.mp4 is in
# .gitignore), so the recording is added to the zip next to final-project/, never committed.
set -e
HERE=$(pwd)
TOP=$(git rev-parse --show-toplevel)
PREFIX=$(git rev-parse --show-prefix)
ZIP="$HERE/Salian_Omkar_INFO7375_FinalProject.zip"
REC="$1"
if [ -n "$REC" ] && [ ! -f "$REC" ]; then echo "no such recording file: $REC"; exit 1; fi
if [ -n "$(git status --porcelain -- .)" ]; then echo "uncommitted changes in this folder — commit first"; exit 1; fi
rm -f "$ZIP"
(cd "$TOP" && git archive --format=zip --prefix=final-project/ -o "$ZIP" "HEAD:$PREFIX")
if [ -n "$REC" ]; then
  zip -q -j "$ZIP" "$REC"
  echo "recording added to the zip: $(basename "$REC")"
  echo "recording SHA-256 (for the README):"
  shasum -a 256 "$REC"
fi
echo "commit: $(git rev-parse HEAD)"
echo "zip:    $ZIP"
shasum -a 256 "$ZIP"
