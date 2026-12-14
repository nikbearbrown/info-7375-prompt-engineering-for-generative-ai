"""Planted wrong versions of the evaluation_set.py code added on 2026-12-13; each must make tests/test_evaluation.py fail.

Each runs in a temporary copy of this project beside symlinked JS1-JS4 (read-only), without runs/, memory/ or checks/.
    python3 eval_wrong_versions.py <path to js5-gate-register-run>
Written by Claude Code on 2026-12-13."""
import shutil, subprocess, sys, tempfile, os
from pathlib import Path
JS5 = Path(sys.argv[1]).resolve()
MUTANTS = [
    ("E1 CRLF output", 'lineterminator="\\n")', 'lineterminator="\\r\\n")'),
    ("E2 my rows rewritten, not appended", 'with open(exp, "ab") as f:\n            f.write(csv_rows([new(c) for c in cases if c["case_id"] in missing]))',
     'with open(exp, "wb") as f:\n            f.write(",".join(FIELDS).encode() + b"\\n" + csv_rows([new(c) for c in cases]))'),
    ("E3 cases already in the set not excluded", 'if pid(it["key"]) not in existing_ids][:LIVE_PROPOSED]', '][:LIVE_PROPOSED]'),
    ("E4 controls and inconclusive lookups counted as dead", 'x.get("role") == "not_listed" and x.get("status") == 404', 'x.get("role") in ("not_listed", "control")'),
    ("E5 the 404 evidence not verified", 'if hashlib.sha256(raw).hexdigest() != rec["raw_sha256"] or status != 404 or rec["url"] != LOOKUP_URL.format(id=pid):', 'if False:'),
    ("E6 a duplicate silently replaced", '    if dup:\n        raise ValueError(f"the LIVE rule', '    if False:\n        raise ValueError(f"the LIVE rule'),
    ("E7 show cuts the text at 6,000 characters", 'characters):\\n" + text)', 'characters):\\n" + text[:6000])'),
]
caught = 0
for name, old, new in MUTANTS:
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for d in ("js1-contract-and-watch", "js2-loop-tools-diff", "js3-filter-tool-score", "js4-plan-evidence-memory"):
            os.symlink(JS5.parent / d, tmp / d, target_is_directory=True)
        c = tmp / JS5.name
        shutil.copytree(JS5, c, ignore=shutil.ignore_patterns("runs", "memory", "checks", "demo", "__pycache__", "review", "packet"))
        src = (c / "evaluation_set.py").read_text()
        assert src.count(old) == 1, f"{name}: the code to change was not found exactly once"
        (c / "evaluation_set.py").write_text(src.replace(old, new))
        r = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests", "-p", "test_evaluation.py"],
                           cwd=c, capture_output=True, text=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
        last = [l for l in r.stderr.splitlines() if l.startswith(("OK", "FAILED"))]
        failed = [l.split("(")[0].strip() for l in r.stderr.splitlines() if l.startswith(("FAIL:", "ERROR:"))]
        ok = r.returncode != 0
        caught += ok
        print(f"{'CAUGHT ' if ok else 'MISSED '} {name}: {last[-1] if last else r.returncode}; failing: {failed}")
print(f"\n{caught} of {len(MUTANTS)} wrong versions caught")
sys.exit(0 if caught == len(MUTANTS) else 1)
