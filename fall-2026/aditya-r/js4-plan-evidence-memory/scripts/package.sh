#!/bin/sh
# Build the Canvas ZIP from one commit and compare its file list with that commit's tree.
#   sh scripts/package.sh [COMMIT]   -> build/Raj_Aditya_INFO7375_JS4.zip   (build/ is git-ignored)
set -eu
HERE=$(cd "$(dirname "$0")/.." && pwd)
TOP=$(git -C "$HERE" rev-parse --show-toplevel)
COMMIT=${1:-HEAD}
REL=fall-2026/aditya-r/js4-plan-evidence-memory
NAME=Raj_Aditya_INFO7375_JS4
mkdir -p "$HERE/build"
git -C "$TOP" archive --format=zip --prefix="$NAME/" -o "$HERE/build/$NAME.zip" "$COMMIT:$REL"
unzip -Z1 "$HERE/build/$NAME.zip" | grep -v '/$' | sed "s#^$NAME/##" | sort > "$HERE/build/zip_files.txt"
git -C "$TOP" ls-tree -r --name-only "$COMMIT:$REL" | sort > "$HERE/build/tree_files.txt"
if cmp -s "$HERE/build/zip_files.txt" "$HERE/build/tree_files.txt"; then
  echo "ZIP file list = tree of $(git -C "$HERE" rev-parse --short "$COMMIT"):$REL ($(wc -l < "$HERE/build/tree_files.txt" | tr -d ' ') files)"
else
  echo "MISMATCH between ZIP and tree"; diff "$HERE/build/zip_files.txt" "$HERE/build/tree_files.txt"; exit 1
fi
ls -l "$HERE/build/$NAME.zip"
