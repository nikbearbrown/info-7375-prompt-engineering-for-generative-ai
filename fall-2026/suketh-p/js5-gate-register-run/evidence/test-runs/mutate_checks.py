"""Mutation check for checks/validate_packet.py and checks/packet_links.py: switch off one rule
at a time in a temporary copy of the JS5 folder, rerun that check's tests, and report whether
any test failed ("caught") or none did ("SURVIVED"). The real files are never changed.

Usage, from the JS5 folder:  python3 -B evidence/test-runs/mutate_checks.py"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

MUTATIONS = {
    ("checks/validate_packet.py", "tests.test_validate_packet"): {
        "no code-block handling": ("if _FENCE.match(line):", "if False:"),
        "same level is not a sibling": ("following[0] <= item[0]", "following[0] < item[0]"),
        "end of file is not empty": ('following == "end" or ', ""),
        "no length check": ("< MINIMUM_CHARACTERS", "< 0"),
        "no outside-the-packet check": ("if not path.resolve().is_relative_to(root):", "if False:"),
    },
    ("checks/packet_links.py", "tests.test_packet_links"): {
        "no same-document anchors": ('if target.startswith("#"):', "if False:"),
        "branches count as pinned": ("if not _COMMIT.match(ref):", "if False:"),
        "any repository accepted": ('if f"{owner}/{repo}" not in remotes:', "if False:"),
        "git show failure ignored": ("if shown.returncode != 0:", "if False:"),
        "web links read as paths": ('if "://" in target:', "if False:"),
        "links may leave the folder": ("if not path.is_relative_to(root):", "if False:"),
        "anchor kept on file links": ('target.split("#")[0]).resolve()', "target).resolve()"),
        "empty phrase accepted": ("if not _squash(says):", "if False:"),
        "unrecorded links accepted": ("if (doc, target) not in recorded:", "if False:"),
        "stale entries accepted": ("if (doc, target) not in linked:", "if False:"),
        "whitespace not collapsed": ("elif _squash(says) not in _squash(text):", "elif says not in text:"),
    },
}


def main():
    survived = 0
    for (script, tests), changes in MUTATIONS.items():
        source = (ROOT / script).read_text(encoding="utf-8")
        print(script)
        for label, (old, new) in changes.items():
            if source.count(old) != 1:
                print(f"  {label:30} -> could not apply (the code changed)")
                survived += 1
                continue
            with tempfile.TemporaryDirectory() as tmp:
                copy = Path(tmp) / "js5"
                shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns("runs", "replay", "__pycache__"))
                (copy / script).write_text(source.replace(old, new), encoding="utf-8")
                done = subprocess.run([sys.executable, "-B", "-m", "unittest", tests],
                                      cwd=copy, capture_output=True, text=True)
            caught = done.returncode != 0
            survived += not caught
            print(f"  {label:30} -> {'caught' if caught else 'SURVIVED'}")
    return 1 if survived else 0


if __name__ == "__main__":
    sys.exit(main())
