#!/usr/bin/env python3
"""Scan what will actually be PUBLISHED, not the sanitised copies beside it.

Ashwin, 2026-12-19:

    "ensure the submission privacy check covers the actual tracked GitHub files
     and Canvas ZIP, since sanitizing presentation copies alone does not
     prevent the original files from being published."

That is the gap this closes. Three mechanisms already existed and all three
cover a surface that is NOT what gets published:

  * api/server.py collapses the home prefix -- covers API responses
  * web/e2e/console.spec.ts -- covers rendered screens
  * scripts/sanitize_presentation.py -- writes COPIES under presentation/

None of them looks at the tracked tree. `git ls-files` is what goes to GitHub,
and a zip of the working tree is what goes to Canvas, and until now nothing
read either.

C-017.3 decided deliberately that evidence files KEEP their absolute paths --
"the originals are the measurement record". That decision stands. This script
therefore does not demand a clean tree; it demands that every finding is in a
category someone has consciously accepted, and it fails on anything else.

    python3 scripts/privacy_check.py              # the tracked tree
    python3 scripts/privacy_check.py --zip x.zip  # also a built Canvas zip

Exit 0 nothing unaccounted for, 1 findings, 2 misuse.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#: Things that must never appear anywhere in a published file.
FORBIDDEN = [
    ("email address", re.compile(rb"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.(?:edu|com|org|net)")),
    ("AWS-style key", re.compile(rb"AKIA[0-9A-Z]{16}")),
    ("private key block", re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY")),
    ("bearer token", re.compile(rb"(?i)bearer\s+[A-Za-z0-9._\-]{20,}")),
    ("anthropic key", re.compile(rb"sk-ant-[A-Za-z0-9_\-]{10,}")),
    ("generic api key assignment",
     re.compile(rb"(?i)(?:api[_-]?key|secret|password|token)\s*[=:]\s*[\"'][A-Za-z0-9_\-]{16,}[\"']")),
]

#: A home directory path. Allowed only where C-017.3 accepted it.
HOME_PATH = re.compile(rb"/Users/[A-Za-z0-9._-]+")

#: Where an absolute path is a deliberate part of the measurement record
#: (C-017.3). Anything OUTSIDE these is a finding.
HOME_PATH_ACCEPTED = (
    "evidence/",          # preserved run folders and raw outputs
    "results/",           # emitted by the frozen harness; see C-017.3 and C-023
    "sandbox/",           # fixtures
    "service/samples/",   # fixtures
    "packet/artifact.md", # pasted terminal output, redacted in the presentation copy
    "scripts/privacy_check.py",       # this file's own patterns
    "scripts/sanitize_presentation.py",
    "docs/SUBMISSION-CHECKLIST.md",   # discusses the finding
    "docs/CONTRACT-CHANGES.md",       # C-017.3 quotes it
)

#: Files that should never be in a submission at all.
JUNK = re.compile(
    r"(^|/)(__pycache__/|node_modules/|\.DS_Store$|\.venv/|\.env$|"
    r"\.pyc$|\.pyo$|coverage\.xml$|\.idea/|\.vscode/)")

SKIP_BINARY = (".png", ".jpg", ".jpeg", ".gif", ".pdf", ".mp4", ".mov", ".zip", ".ico", ".woff2")


def tracked_files():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True)
    if out.returncode != 0:
        print("git ls-files failed: %s" % out.stderr.strip())
        return None
    return [line for line in out.stdout.splitlines() if line.strip()]


def scan_blob(relpath, data, findings):
    for label, pattern in FORBIDDEN:
        for match in pattern.findall(data):
            findings.append(("SECRET", relpath, "%s: %s"
                             % (label, match.decode("utf-8", "replace")[:60])))
    if not relpath.startswith(HOME_PATH_ACCEPTED):
        hits = HOME_PATH.findall(data)
        if hits:
            findings.append(("HOME PATH", relpath,
                             "%d occurrence(s), first %s"
                             % (len(hits), hits[0].decode("utf-8", "replace"))))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--zip", default=None, metavar="PATH",
                        help="also scan a built Canvas zip")
    args = parser.parse_args(argv)

    findings = []
    files = tracked_files()
    if files is None:
        return 2

    print("scanning %d tracked files (what goes to GitHub)" % len(files))
    for relpath in files:
        if JUNK.search(relpath):
            findings.append(("JUNK", relpath, "should not be in a submission"))
            continue
        if relpath.lower().endswith(SKIP_BINARY):
            continue
        absolute = os.path.join(ROOT, relpath)
        if not os.path.isfile(absolute):
            continue
        try:
            with open(absolute, "rb") as handle:
                scan_blob(relpath, handle.read(), findings)
        except OSError as exc:
            findings.append(("UNREADABLE", relpath, str(exc)))

    if args.zip:
        path = args.zip if os.path.isabs(args.zip) else os.path.join(ROOT, args.zip)
        if not os.path.isfile(path):
            print("no zip at %s" % args.zip)
            return 2
        with zipfile.ZipFile(path) as archive:
            names = [n for n in archive.namelist() if not n.endswith("/")]
            print("scanning %d entries in %s (what goes to Canvas)"
                  % (len(names), os.path.basename(path)))
            tracked = set(files)
            for name in names:
                inner = name.split("/", 1)[1] if "/" in name else name
                if JUNK.search(inner):
                    findings.append(("JUNK IN ZIP", name, "should not be in a submission"))
                    continue
                if inner not in tracked:
                    findings.append(("ZIP EXTRA", name,
                                     "in the zip but not tracked in git -- Canvas and "
                                     "GitHub would not match"))
                if inner.lower().endswith(SKIP_BINARY):
                    continue
                scan_blob(inner, archive.read(name), findings)
            missing = sorted(set(files) - {n.split("/", 1)[1] if "/" in n else n
                                           for n in names})
            for relpath in missing[:20]:
                findings.append(("ZIP MISSING", relpath, "tracked in git but not in the zip"))
            if len(missing) > 20:
                findings.append(("ZIP MISSING", "...", "%d more" % (len(missing) - 20)))

    print()
    if not findings:
        print("CLEAN. No secrets, no unaccounted home directory paths, no junk.")
        print("Accepted-by-policy locations (C-017.3), not scanned for home paths:")
        for prefix in HOME_PATH_ACCEPTED:
            print("    %s" % prefix)
        return 0

    by_kind = {}
    for kind, relpath, detail in findings:
        by_kind.setdefault(kind, []).append((relpath, detail))
    for kind in sorted(by_kind):
        print("%s -- %d" % (kind, len(by_kind[kind])))
        for relpath, detail in by_kind[kind][:25]:
            print("    %-58s %s" % (relpath, detail))
        if len(by_kind[kind]) > 25:
            print("    ... and %d more" % (len(by_kind[kind]) - 25))
        print()
    print("%d finding(s). Each is either a real leak or a location that belongs in"
          % len(findings))
    print("HOME_PATH_ACCEPTED with a reason. Do not widen that list to silence a leak.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
