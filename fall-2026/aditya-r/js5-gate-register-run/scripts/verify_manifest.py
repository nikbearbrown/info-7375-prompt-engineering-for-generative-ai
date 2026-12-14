"""Compare files with the provenance manifest MANIFEST.sha256 (its raw/ and inherited-code lines were written at checkpoint 0,
commit 9396346d, from JS3/JS4's committed bytes; two lines were added later, in 74724134 and 1e962dd5). Standard library only; parses no JSON and imports nothing from js5 (PM-2's independent check).

    python3 scripts/verify_manifest.py [ROOT]     # exit 0 if every listed file matches, 3 otherwise
"""
import hashlib
import sys
from pathlib import Path


def verify(root):
    root = Path(root)
    rows = []
    for line in (root / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        want, rel = line.split()[0], line.split()[1]
        p = root / rel
        got = hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None
        rows.append({"file": rel, "status": "OK" if got == want else ("MISSING" if got is None else "MISMATCH"),
                     "manifest": want[:16], "actual": (got or "")[:16]})
    return rows


def main(argv):
    root = Path(argv[0]) if argv else Path(__file__).resolve().parent.parent
    rows = verify(root)
    bad = [r for r in rows if r["status"] != "OK"]
    print(f"{len(rows)} manifest entries; {len(rows) - len(bad)} OK; {len(bad)} not OK")
    for r in bad:
        print(f"  {r['status']:8} {r['file']}  manifest {r['manifest']}…  actual {r['actual']}…")
    return 3 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
