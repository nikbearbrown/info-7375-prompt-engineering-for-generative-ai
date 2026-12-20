"""Check that every link in the Scout packet says what the link claims.

A link counts as checked only if it is listed in the manifest (default
docs/scout/packet/links.json) with a phrase the target must contain. The checker opens
each target and looks for the phrase, so it checks contents, not just names.

It fails (exit 1) when:
- a relative link in a checked document is not in the manifest (an unchecked claim);
- a manifest entry names a link that is not in its document (a stale entry);
- a target is missing, resolves outside the repository, or lacks its phrase
  (a list of phrases must all be present; for a directory target, each phrase is a
  file name that must exist in it);
- a commit hash written in a packet document is not listed in the manifest, or a listed
  commit does not exist or its subject lacks the expected text. In a copy with no .git
  of its own (an export), the commit lookups are skipped and reported as skipped.

Web links (http, https) are counted and reported, but not opened.

Usage: uv run python tools/check_links.py [manifest]
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "docs" / "scout" / "packet" / "links.json"
LINK_RE = re.compile(r"\]\(([^)\s]+)\)")
# A short commit hash: 7 hex characters with at least one letter, so numeric ids are skipped.
HASH_RE = re.compile(r"(?<![0-9a-zA-Z_])(?=[0-9]*[a-f])[0-9a-f]{7}(?![0-9a-zA-Z_])")


def links_in(doc: Path) -> list[str]:
    """Return the link targets written in a markdown document, in order."""
    return LINK_RE.findall(doc.read_text("utf-8"))


def check_target(doc_rel: str, target: str, phrase: str | list[str]) -> tuple[bool, str]:
    """Open the target of one link and confirm it contains the phrase (or every phrase)."""
    phrases = [phrase] if isinstance(phrase, str) else phrase
    path_part = target.split("#", 1)[0]
    resolved = (ROOT / doc_rel).parent.joinpath(path_part).resolve()
    if not resolved.is_relative_to(ROOT):
        return False, "target resolves outside the repository"
    if resolved.is_dir():
        missing = [p for p in phrases if not (resolved / p).is_file()]
        if not missing:
            return True, f"directory contains {phrases}"
        return False, f"directory lacks {missing}"
    if not resolved.is_file():
        return False, "target missing"
    text = resolved.read_text("utf-8", errors="replace")
    missing = [p for p in phrases if p not in text]
    if not missing:
        return True, f"contains {phrases}"
    return False, f"does not contain {missing}"


def check_links(manifest: dict) -> tuple[list[str], int, int]:
    """Check every manifest link and every link in the checked documents."""
    lines: list[str] = []
    bad = 0
    web = 0
    entries = manifest["links"]
    listed = {(e["doc"], e["target"]) for e in entries}
    for doc_rel in manifest["documents"]:
        doc = ROOT / doc_rel
        if not doc.is_file():
            lines.append(f"FAIL  {doc_rel}: document missing")
            bad += 1
            continue
        for target in links_in(doc):
            if target.startswith(("http://", "https://")):
                web += 1
                continue
            if (doc_rel, target) not in listed:
                lines.append(f"FAIL  {doc_rel} -> {target}: link not in the manifest")
                bad += 1
    for e in entries:
        doc = ROOT / e["doc"]
        if not doc.is_file() or e["target"] not in links_in(doc):
            lines.append(f"FAIL  {e['doc']} -> {e['target']}: manifest entry has no such link")
            bad += 1
            continue
        ok, why = check_target(e["doc"], e["target"], e["phrase"])
        lines.append(f"{'OK  ' if ok else 'FAIL'}  {e['doc']} -> {e['target']}: {why}")
        bad += not ok
    return lines, bad, web


def check_commits(manifest: dict) -> tuple[list[str], int]:
    """Confirm each hash in the packet is listed, exists, and has the expected subject."""
    lines: list[str] = []
    bad = 0
    commits = manifest["commits"]
    for doc_rel in manifest["documents"]:
        doc = ROOT / doc_rel
        if not doc.is_file():
            continue
        for h in sorted(set(HASH_RE.findall(doc.read_text("utf-8")))):
            if h not in commits:
                lines.append(f"FAIL  {doc_rel}: commit {h} not in the manifest")
                bad += 1
    if not (ROOT / ".git").exists():
        lines.append("SKIP  commit lookups: this copy has no git history of its own")
        return lines, bad
    for h, expected in commits.items():
        r = subprocess.run(
            ["git", "log", "-1", "--format=%s", h],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        subject = r.stdout.strip()
        ok = r.returncode == 0 and expected in subject
        why = f"subject contains {expected!r}" if ok else f"subject {subject!r} lacks {expected!r}"
        lines.append(f"{'OK  ' if ok else 'FAIL'}  commit {h}: {why}")
        bad += not ok
    return lines, bad


def main(argv: list[str]) -> int:
    """Run both checks, print one line per check, and return the exit status."""
    manifest_path = Path(argv[1]) if len(argv) > 1 else DEFAULT_MANIFEST
    manifest = json.loads(manifest_path.read_text("utf-8"))
    try:
        shown = manifest_path.resolve().relative_to(ROOT)
    except ValueError:
        shown = manifest_path.name
    link_lines, link_bad, web = check_links(manifest)
    commit_lines, commit_bad = check_commits(manifest)
    print(f"manifest: {shown}")
    print("\n".join(link_lines + commit_lines))
    n_links = len(manifest["links"])
    n_commits = len(manifest["commits"])
    bad = link_bad + commit_bad
    print(
        f"links listed: {n_links}; commits listed: {n_commits}; web links not opened: {web}; "
        f"failures: {bad}"
    )
    print("RESULT: " + ("PASS" if bad == 0 else "FAIL"))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
