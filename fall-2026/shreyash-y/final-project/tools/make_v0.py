"""Make a runnable copy of v0, the firewall before the controlled failure's fix.

    python3 tools/make_v0.py /tmp/mcpfw-v0

Run it from the final-project folder of a full git clone. A `--depth 1` clone lacks the commit.

1. It extracts commit 821e33e9 (v0, FP-CP08) into the new folder with `git archive`.
2. It makes one change, to the test harness and never to the firewall. v0's scripted approver
   (evals/approver.py) kept its stop flag in `self._stop`, which hides a method of the same name
   in threading.Thread. On Python 3.11 and 3.12, joining that thread then fails with
   "TypeError: 'Event' object is not callable": after the race has happened, but before the
   independent check prints. FP-CP13 renamed the flag `self._halt`, and this script applies the
   same rename. Python 3.13 and newer do not call that method, so v0 runs unchanged there.
3. It compares every extracted file with the commit, and stops with an error unless the only file
   that differs is evals/approver.py. The firewall (mcpfw/) stays exactly as it was in v0.

The saved v0 evidence (evidence/controlled-failure/1-triggered-on-v0/) was made on Python 3.14
from the working tree, at 03:09:05 EST on 2026-12-16, 30 seconds before that code was committed
as 821e33e9; the five repeats in evidence/controlled-failure/repeats.txt used the commit itself.
"""
import argparse
import hashlib
import io
import os
import subprocess
import sys
import tarfile

V0 = "821e33e9"
HARNESS = "evals/approver.py"


def make_v0(folder):
    """Extract v0 into `folder` and apply the harness fix. Returns (changed files, firewall files)."""
    tar_bytes = subprocess.run(["git", "archive", "--format=tar", V0, "--", "."],
                               check=True, capture_output=True).stdout
    original = {}
    os.makedirs(folder, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(tar_bytes)) as tar:
        for member in tar.getmembers():
            if member.isfile():
                original[member.name] = tar.extractfile(member).read()
        try:
            tar.extractall(folder, filter="data")
        except TypeError:  # a Python without extraction filters
            tar.extractall(folder)

    path = os.path.join(folder, HARNESS)
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if "self._stop" not in text:
        raise RuntimeError(f"v0's {HARNESS} does not use self._stop; nothing was changed")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text.replace("self._stop", "self._halt"))

    changed = []
    for name, data in sorted(original.items()):
        with open(os.path.join(folder, name), "rb") as f:
            if f.read() != data:
                changed.append(name)
    firewall = sorted(name for name in original if name.startswith("mcpfw/"))
    return changed, firewall, hashlib.sha256(original["mcpfw/gate.py"]).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Make a runnable copy of v0 (commit 821e33e9).")
    parser.add_argument("folder", help="a new folder for the copy")
    args = parser.parse_args(argv)
    if not os.path.isfile(os.path.join("contract", "CONTRACT.md")):
        parser.error("run this from the final-project folder")
    if os.path.exists(args.folder) and os.listdir(args.folder):
        parser.error(f"{args.folder} already holds files; give a new folder")
    try:
        changed, firewall, gate_sha = make_v0(args.folder)
    except FileNotFoundError:
        parser.error("git is not installed")
    except subprocess.CalledProcessError as e:
        parser.error(f"git archive {V0} failed: {e.stderr.decode(errors='replace').strip()} "
                     "(a full clone is needed; a --depth 1 clone lacks this commit)")
    except RuntimeError as e:
        parser.error(str(e))
    if changed != [HARNESS]:
        sys.exit(f"stopped: files that differ from {V0} are {changed}, expected only {HARNESS}")
    print(f"v0 copy ready in {args.folder}")
    print(f"  firewall (mcpfw/): {len(firewall)} files, identical to {V0}; "
          f"mcpfw/gate.py sha256 {gate_sha[:16]}...")
    print(f"  changed: {HARNESS} only (self._stop renamed self._halt, as in FP-CP13)")
    print(f"next: (cd {args.folder} && python3 -m evals.controlled_failure --out NEW_FOLDER)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
