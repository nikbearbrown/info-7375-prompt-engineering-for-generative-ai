"""Seal the held-out set: hash every held-out fixture file and the answer key.

  python -m checker.seal write   # writes eval/SEAL-heldout.txt (commit it before any tuning)
  python -m checker.seal check   # exits 1 and lists files that changed since the seal
"""
import glob
import hashlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SEAL = os.path.join(ROOT, "eval", "SEAL-heldout.txt")


def to_key(rel):
    """Seal keys always use forward slashes, so Windows paths match the seal file."""
    return rel.replace("\\", "/")


def files():
    found = [p for p in glob.glob(os.path.join(ROOT, "fixtures", "heldout", "**", "*"), recursive=True)
             if os.path.isfile(p) and "__pycache__" not in p]
    found.append(os.path.join(ROOT, "eval", "answer-key.json"))
    found.append(os.path.join(ROOT, "eval", "batches", "heldout.json"))
    return sorted(to_key(os.path.relpath(p, ROOT)) for p in found)


def digest(rel):
    with open(os.path.join(ROOT, rel), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main(argv):
    mode = argv[0] if argv else "check"
    now = {rel: digest(rel) for rel in files()}
    if mode == "write":
        with open(SEAL, "w") as f:
            f.writelines(f"{h}  {rel}\n" for rel, h in now.items())
        print(f"sealed {len(now)} files into {os.path.relpath(SEAL, ROOT)}")
        return 0
    sealed = dict(reversed(line.split("  ", 1)) for line in open(SEAL).read().splitlines())
    sealed = {k.strip(): v for k, v in sealed.items()}
    changed = sorted(set(now) ^ set(sealed) | {k for k in now if k in sealed and now[k] != sealed[k]})
    if changed:
        print("changed since the seal:\n- " + "\n- ".join(changed))
        return 1
    print(f"unchanged since the seal ({len(now)} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
