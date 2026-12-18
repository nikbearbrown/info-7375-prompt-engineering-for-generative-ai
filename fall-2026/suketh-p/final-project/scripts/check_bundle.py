"""Check that the evidence bundle is in place: every file evidence/bundle/SHA256SUMS lists, byte for byte.

  python3 -B -I scripts/check_bundle.py            # this folder
  python3 -B -I scripts/check_bundle.py FOLDER     # another copy of this folder

The public commit leaves out the raw posting text (runs/*/raw/), the saved prompts with their
replies (runs/*/replies/) and the labelling page (labels/LABEL-POSTINGS.html): the student's
release decision of 2026-12-17, SOURCES.md, section 4. They travel as the evidence bundle.
SHA256SUMS is in the sha256sum format, so `shasum -a 256 -c evidence/bundle/SHA256SUMS` (macOS)
or `sha256sum -c evidence/bundle/SHA256SUMS` (Linux), run in this folder, gives the same answer.

Prints MISSING or CHANGED for each listed file that is absent or differs, then a count.
Exit 0 only when every listed file is present and matches, 1 otherwise, 2 when the manifest
cannot be read or names a path outside the folder (then no file is read). Written by Claude Code
on 2026-12-17."""

import hashlib
import re
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = Path("evidence") / "bundle" / "SHA256SUMS"
LINE = re.compile(r"([0-9a-f]{64})  (\S.*)")
HINT = ('The evidence bundle is not in this folder. README.md, "Full replay needs the evidence bundle", '
        'says how to get it.')


def read_manifest(text):
    """-> [(sha256, path)]; ValueError naming the first line that is not '<SHA-256>  <relative path>'."""
    entries = []
    for number, line in enumerate(text.splitlines(), start=1):
        match = LINE.fullmatch(line)
        path = PurePosixPath(match.group(2)) if match else None
        if path is None or path.is_absolute() or ".." in path.parts or "\\" in str(path):
            raise ValueError(f"SHA256SUMS line {number} is not '<SHA-256>  <path inside this folder>'")
        entries.append((match.group(1), str(path)))
    return entries


def check(entries, folder):
    """-> [(path, status)], status 'matches', 'CHANGED' or 'MISSING'."""
    results = []
    for digest, path in entries:
        target = folder.joinpath(*PurePosixPath(path).parts)
        if not target.is_file():
            results.append((path, "MISSING"))
        elif hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            results.append((path, "CHANGED"))
        else:
            results.append((path, "matches"))
    return results


def main(argv):
    if len(argv) > 2:
        print("usage: python3 -B -I scripts/check_bundle.py [FOLDER]", file=sys.stderr)
        return 2
    folder = Path(argv[1]) if len(argv) == 2 else ROOT
    try:
        entries = read_manifest((folder / MANIFEST).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as error:
        print(f"error: {folder / MANIFEST}: {error}", file=sys.stderr)
        return 2
    results = check(entries, folder)
    in_place = sum(status == "matches" for _, status in results)
    if in_place:
        for path, status in results:
            if status != "matches":
                print(f"{status}  {path}")
    print(f"bundle: {in_place} of {len(results)} files in place and matching")
    if not in_place:
        print(HINT)
    return 0 if in_place == len(results) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
