"""JS5 email scan (REGISTER.md Data): fail on any email address other than @example.com in the
derived files (state, notes, proposals, approvals, evaluation, evidence, packet, config, the
non-raw files of runs/ and data/, and the top-level .md files). Raw source evidence is not scanned for emails: the raw board bodies, the dataset text
copies of them, the raw lookup bodies and the JS2/JS3 manual captures. REGISTER.md says so.
Run: python3 scripts/email_scan.py [ROOT]   (exit 0 when clean)
Written by Claude Code (claude-opus-5-5), 2026-12-13."""
import re
import sys
from pathlib import Path

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)")
ALLOWED_DOMAINS = {"example.com"}
DERIVED_DIRS = ("state", "notes", "proposals", "approvals", "evaluation", "evidence", "packet", "config", "runs", "data")
RAW = re.compile(r"(^|/)runs/[^/]+/raw/|(^|/)data/postings-[^/]+\.jsonl$|/lookup-bodies/|(^|/)evidence/manual(-capture)?/")


def derived_files(root):
    root = Path(root)
    files = [p for p in root.glob("*.md")]
    for d in DERIVED_DIRS:
        files += [p for p in (root / d).rglob("*") if p.is_file()]
    return sorted(p for p in files if not RAW.search(p.relative_to(root).as_posix()))


def scan(root):
    """[(relative path, line number, domain)] for every address outside ALLOWED_DOMAINS."""
    root = Path(root)
    hits = []
    for p in derived_files(root):
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for n, line in enumerate(text.splitlines(), 1):
            for m in EMAIL.finditer(line):
                dom = m.group(1).lower()
                if dom not in ALLOWED_DOMAINS and not any(dom.endswith("." + a) for a in ALLOWED_DOMAINS):
                    hits.append((p.relative_to(root).as_posix(), n, dom))
    return hits


def main(argv):
    root = argv[1] if len(argv) > 1 else "."
    files = derived_files(root)
    hits = scan(root)
    for path, n, dom in hits:
        print(f"{path}:{n}: address at {dom} (not @example.com)")
    print(f"email_scan: {len(files)} derived files, {len(hits)} address(es) outside @example.com")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
