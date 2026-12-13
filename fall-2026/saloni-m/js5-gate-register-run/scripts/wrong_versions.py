"""Do the tests catch a wrong gate? Applies deliberately wrong versions to a temporary copy of js5/ and
runs the offline tests against each. A wrong version that passes every test means the tests are too weak.

    python3 scripts/wrong_versions.py      -> out/demo/wrong-versions-<stamp>.json
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from js5.common import dumps, make_policy, stamp  # noqa: E402

WRONG = [
    ("W1 fingerprint ignores the posting text", "js5/fingerprint.py",
     'ITEM_FIELDS = ("uid", "title", "location", "url", "text_sha256")', 'ITEM_FIELDS = ("uid", "title", "location", "url")'),
    ("W2 an approval counts when nobody checked the source at use time", "js5/gate.py",
     '        failed["A9"] = "not checked at the time of use (no fresh GETs)"', '        pass'),
    ("W3 any approver name is accepted", "js5/gate.py",
     '    if by not in owners["approvers"]:\n        raise GateRefused', '    if False:\n        raise GateRefused'),
    ("W4 escalated items can be approved", "js5/gate.py",
     '    if escalate:\n        return "escalate", escalate + defer', '    if False:\n        return "escalate", escalate + defer'),
    ("W5 expiry never checked at use", "js5/gate.py",
     '        failed["A4"] = f"expired at {proposal[\'expires_utc\']}"', '        pass'),
    ("W6 a 200 for a different id counts as live (fresh check)", "js5/verify_source.py",
     '    if str(d.get("id")) != pid:\n        return None, f"body id', '    if False:\n        return None, f"body id'),
]


def main():
    results = []
    for name, rel, old, new in WRONG:
        tmp = tempfile.mkdtemp()
        for d in ("js5", "tests", "config", "eval"):
            shutil.copytree(os.path.join(HERE, d), os.path.join(tmp, d))
        shutil.copy(os.path.join(HERE, "FILTER.md"), tmp)
        path = os.path.join(tmp, rel)
        src = open(path, encoding="utf-8").read()
        assert old in src, name
        open(path, "w", encoding="utf-8").write(src.replace(old, new, 1))
        r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."], cwd=tmp,
                           capture_output=True, text=True)
        failed = sorted({l.split(" ")[1] for l in r.stderr.splitlines() if l.startswith(("FAIL:", "ERROR:"))})
        results.append({"wrong_version": name, "caught": r.returncode != 0, "failing_tests": failed})
        shutil.rmtree(tmp)
        print(f"{name}: {'CAUGHT by ' + ', '.join(failed) if failed else 'NOT CAUGHT'}")
    make_policy().write_bytes(os.path.join(HERE, "out", "demo", f"wrong-versions-{stamp()}.json"), dumps(results))


if __name__ == "__main__":
    main()
