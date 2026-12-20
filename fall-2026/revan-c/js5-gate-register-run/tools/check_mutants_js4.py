"""Break jsmemory one way at a time in a scratch copy and check that the JS4 tests fail.

A mutant that survives means no test pins that behavior. Results go to runs/js4/mutants/<UTC stamp>.json.
The repository itself is never modified.
"""
import datetime
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
COPY = ("jsmemory", "jsloop", "jsfilter", "jsagent", "tests", "resumes", "evidence/js2", "runs/js2", "pytest.ini")
TESTS = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "tests").glob("test_js4_*.py"))

MUTANTS = [
    ("M1", "no version check", "jsmemory/memory.py",
     "if current.version != expected_version:", "if False:"),
    ("M2", "no J0 board barrier", "jsmemory/run.py",
     "    if failed:\n        raise Stop", "    if False:\n        raise Stop"),
    ("M3", "notes written with ensure_ascii=False", "jsmemory/notes.py",
     "ensure_ascii=True) + ", "ensure_ascii=False) + "),
    ("M4", "notes reader uses splitlines", "jsmemory/notes.py",
     'data.split(b"\\n")[:-1]', "data.decode().splitlines()"),
    ("M5", "summary check trusts the trace count", "jsmemory/summary.py",
     'ids = set(claims.raw_index(entry["ats"], ws.read_bytes(entry["raw_path"])))',
     "ids = set(range(entry['postings']))"),
    ("M6", "negated sponsorship rule removed", "jsmemory/claims.py",
     'sponsor and (topic or re.search(r"visa", sentence, re.I)) and _NEG.search(sentence)', "False"),
    ("M7a", "requirement pattern US spelling only", "jsmemory/claims.py",
     r"\bwork authori[sz]ation\b", r"\bwork authorization\b"),
    ("M7b", "probe pattern US spelling only", "jsmemory/claims.py",
     '_PROBE_PHRASE = re.compile(r"work authori[sz]|', '_PROBE_PHRASE = re.compile(r"work authoriz|'),
    ("M8", "no S6′/S7′ recovery", "jsmemory/memory.py",
     "    for attempt in (1, 2):", "    for attempt in (1,):"),
    ("M9", "contradicted claims ignored at J0", "jsmemory/run.py",
     "if contradicted:\n        raise Stop", "if False:\n        raise Stop"),
    ("M10", "no watcher scope check", "jsmemory/memory.py",
     "            if board not in boards:", "            if False:"),
    ("M11", "day 2 overwrites first_seen", "jsmemory/run.py",
     '"first_seen": prev["first_seen"] if prev else src', '"first_seen": src'),
    ("M12", "authorization check reads Lever HTML instead of *Plain", "jsmemory/claims.py",
     "return _ws(rec[plain])", 'return _ws(rec.get(field_path) or "")'),
]


def run_one(mid, label, rel, old, new):
    with tempfile.TemporaryDirectory() as tmp:
        repo = pathlib.Path(tmp) / "repo"
        for item in COPY:
            src, dst = ROOT / item, repo / item
            dst.parent.mkdir(parents=True, exist_ok=True)
            (shutil.copytree if src.is_dir() else shutil.copyfile)(src, dst)
        target = repo / rel
        text = target.read_text()
        if old not in text:
            return {"id": mid, "label": label, "applied": False, "caught": None, "tail": "pattern not found"}
        target.write_text(text.replace(old, new, 1))
        proc = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *TESTS],
                              cwd=repo, capture_output=True, text=True)
        tail = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else proc.stderr[-300:]
        return {"id": mid, "label": label, "file": rel, "applied": True, "caught": proc.returncode != 0,
                "tail": tail}


def main():
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    results = [run_one(*m) for m in MUTANTS]
    for r in results:
        print(f"{r['id']:4} {'CAUGHT  ' if r['caught'] else 'SURVIVED' if r['applied'] else 'NOT APPLIED'} "
              f"{r['label']}  ({r['tail']})")
    out = ROOT / "runs/js4/mutants" / f"{stamp}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"ran_at": stamp, "tests": TESTS, "results": results}, indent=1) + "\n")
    print(f"saved {out.relative_to(ROOT)}")
    return 0 if all(r["applied"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
