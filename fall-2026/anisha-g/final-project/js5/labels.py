"""Read my blind labels from eval/candidates.md and check they are unchanged since frozen (eval/candidates.frozen.sha256)."""
import hashlib, re
from pathlib import Path


def load(root=".", which="dev"):
    """FINAL: which = 'dev' (my 20 JS5 labels, run dec13) or 'heldout' (set aside 2026-12-21, run dec21)."""
    root = Path(root); md = root / f"eval/{which}/candidates.md"
    want = (root / f"eval/{which}/candidates.frozen.sha256").read_text().split()[0]
    got = hashlib.sha256(md.read_bytes()).hexdigest()
    if got != want: raise SystemExit(f"eval/{which}/candidates.md changed since it was frozen ({got[:12]} != {want[:12]}): refusing to use it")
    rows = []
    for line in md.read_text().splitlines():
        m = re.match(r"^\|\s*(\d+)\s*\|\s*`([^`]+)`\s*\|(.*?)\|(.*?)\|(.*?)\|(.*?)\|(.*?)\|(.*?)\|\s*$", line)
        if m:
            rows.append({"n": int(m.group(1)), "id": m.group(2), "title": m.group(3).strip(), "location": m.group(4).strip(),
                         "listed": m.group(5).strip(), "must_skip": m.group(7).strip().lower() == "yes", "my_reason": m.group(8).strip()})
    return rows, got
