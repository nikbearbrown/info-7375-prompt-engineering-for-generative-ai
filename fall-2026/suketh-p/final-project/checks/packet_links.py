"""A link in the packet is a claim. The final project's brief: "A link between documents is a
claim. Open every target and confirm it says what the link says." This check opens every
link's target and confirms that it contains the phrase recorded for that link in
packet/links.json. Claude Code wrote it for JS5 on 2026-12-10 (commit 41098bdf) and carried it
here on 2026-12-17, changing only this docstring.

packet/links.json holds one entry per link, with the document and the target exactly as
written in the Markdown:
  {"links": [{"in": "evidence.md", "to": "../approvals/APPROVALS.md", "says": "Approved"}]}
The phrase is compared with whitespace collapsed and case kept.

How each target is opened:
- "#heading": the document itself.
- A relative path is read from the file, relative to the document, with any "#heading"
  dropped. It must stay inside the assignment folder (the packet's parent). A link out of
  that folder would break on GitHub, where the earlier assignments' folders are not merged,
  so those get commit-pinned URLs instead.
- https://github.com/OWNER/REPO/blob/COMMIT/PATH is read with `git show COMMIT:PATH` from
  this clone. COMMIT must be a commit hash (7 to 40 hex characters), not a branch name, and
  OWNER/REPO must be one of this clone's remotes.
- Any other web address is not opened, because this check uses no network. It is listed as
  NOT OPENED so a person can open it by hand.

A link with no recorded phrase is an issue. So is a recorded entry whose link is not in its
document, and an empty phrase. This script imports only the standard library.

Usage (from the final-project folder):  python3 -I checks/packet_links.py packet
Exit 0: every opened target contains its phrase. Exit 1: at least one issue. Exit 2: a usage
error."""

import json
import re
import subprocess
import sys
from pathlib import Path

_LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
_GITHUB = re.compile(r"^https://github\.com/([^/]+)/([^/]+)/blob/([^/]+)/(.+)$")
_COMMIT = re.compile(r"^[0-9a-f]{7,40}$")
_REMOTE = re.compile(r"github\.com/([^/\s]+)/([^/\s]+?)(?:\.git)?\s")


def _squash(text):
    return " ".join(text.split())


def _git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)


def _remotes(clone):
    return {f"{owner}/{repo}" for owner, repo in _REMOTE.findall(_git(clone, "remote", "-v").stdout)}


def _open(document, target, root, clone, remotes):
    """-> (text, problem). Both are None when the target is a web address this check skips."""
    if target.startswith("#"):
        return document.read_text(encoding="utf-8"), None
    github = _GITHUB.match(target)
    if github:
        owner, repo, ref, path = github.groups()
        if not _COMMIT.match(ref):
            return None, "not pinned to a commit"
        if f"{owner}/{repo}" not in remotes:
            return None, "not a remote of this clone"
        shown = _git(clone, "show", f"{ref}:{path}")
        if shown.returncode != 0:
            return None, "not in this clone at that commit"
        return shown.stdout, None
    if "://" in target:
        return None, None
    path = (document.parent / target.split("#")[0]).resolve()
    if not path.is_relative_to(root):
        return None, "outside the assignment folder; link a commit-pinned URL instead"
    if not path.is_file():
        return None, "missing"
    return path.read_text(encoding="utf-8"), None


def _usage(problem):
    print(f"usage: python3 -I checks/packet_links.py PACKET_FOLDER ({problem})", file=sys.stderr)
    return 2


def main(argv):
    if len(argv) != 2 or not Path(argv[1]).is_dir():
        return _usage("give the packet folder")
    packet = Path(argv[1]).resolve()
    links_file = packet / "links.json"
    try:
        data = json.loads(links_file.read_text(encoding="utf-8")) if links_file.exists() else {"links": []}
        entries = [(entry["in"], entry["to"], entry["says"]) for entry in data["links"]]
    except (ValueError, KeyError, TypeError):
        return _usage('packet/links.json must be {"links": [{"in": ..., "to": ..., "says": ...}]}')
    top = _git(packet, "rev-parse", "--show-toplevel")
    clone = top.stdout.strip() if top.returncode == 0 else None
    remotes = _remotes(clone) if clone else set()

    linked = {}
    for document in sorted(packet.glob("*.md")):
        for target in _LINK.findall(document.read_text(encoding="utf-8")):
            linked[(document.name, target)] = document
    recorded = {(doc, target) for doc, target, _ in entries}

    lines, issues, confirmed, not_opened = [], 0, 0, 0
    for doc, target in sorted(linked):
        if (doc, target) not in recorded:
            lines.append(f"ISSUE {doc} -> {target}: no recorded phrase "
                         "(a link is a claim; record what its target says)")
            issues += 1
    for doc, target, says in entries:
        label = f"{doc} -> {target}"
        if (doc, target) not in linked:
            lines.append(f"ISSUE {label}: recorded, but not linked in {doc}")
            issues += 1
            continue
        if not _squash(says):
            lines.append(f"ISSUE {label}: empty phrase")
            issues += 1
            continue
        text, problem = _open(linked[(doc, target)], target, packet.parent, clone, remotes)
        if problem:
            lines.append(f"ISSUE {label}: {problem}")
            issues += 1
        elif text is None:
            lines.append(f"NOT OPENED {label}: a web address outside GitHub; open it by hand")
            not_opened += 1
        elif _squash(says) not in _squash(text):
            lines.append(f"ISSUE {label}: phrase not found: {says!r}")
            issues += 1
        else:
            lines.append(f"OK {label}: says {says!r}")
            confirmed += 1
    print("\n".join(lines))
    print(f"links: {confirmed} confirmed, {issues} issues, {not_opened} not opened")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
