"""Check that every file carried from JS5 is still byte for byte what CARRIED.json says.

  python3 -I scripts/check_carried.py               # offline: hash each file, compare with the manifest
  python3 -I scripts/check_carried.py --against-git # also compare the manifest with `git ls-tree`
                                                    # at the source commit (needs the fork's history)

A file's blob id is the SHA-1 of b"blob <size>\\0" followed by its bytes, the id git itself
prints, so the offline check needs no git. Exit 0 when every file matches, 1 otherwise."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "CARRIED.json"


def blob_id(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def check_files(manifest, root=ROOT):
    """-> list of (path, status) with status 'identical', 'DIFFERENT' or 'MISSING'."""
    results = []
    for entry in manifest["files"]:
        target = root / entry["path"]
        if not target.is_file():
            results.append((entry["path"], "MISSING"))
            continue
        results.append((entry["path"], "identical" if blob_id(target.read_bytes()) == entry["blob"] else "DIFFERENT"))
    return results


def check_against_git(manifest, root=ROOT):
    """-> list of (path, status): the manifest's blob ids against `git ls-tree` at the source commit."""
    results = []
    for entry in manifest["files"]:
        source = f"{manifest['source_folder']}/{entry['path']}"
        done = subprocess.run(["git", "ls-tree", "--full-tree", manifest["source_commit"], source],
                              capture_output=True, text=True, cwd=root)
        fields = done.stdout.split()
        if done.returncode != 0 or len(fields) < 3:
            results.append((entry["path"], "NOT IN GIT"))
            continue
        results.append((entry["path"], "matches git" if fields[2] == entry["blob"] else "DIFFERS FROM GIT"))
    return results


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    results = check_files(manifest)
    if "--against-git" in argv:
        results += check_against_git(manifest)
    for path, status in results:
        print(f"{status:16} {path}")
    bad = [r for r in results if r[1] not in ("identical", "matches git")]
    print(f"{len(results) - len(bad)} of {len(results)} checks passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
