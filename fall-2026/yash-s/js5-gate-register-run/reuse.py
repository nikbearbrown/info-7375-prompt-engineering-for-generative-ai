"""The JS4 files JS5 reuses, pinned by sha256 (JS4's final commit afc7b424), and how they are loaded.

JS4 is read in place and never written. JS4's own pins.py in turn verifies the JS2 and JS3 files
it reuses (policy, providers, the JS3 filter and the fictional persona) before importing them.
Nothing here touches the network.
"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
JS4 = HERE.parent / "js4-plan-evidence-memory"
JS4_COMMIT = "afc7b424"
PINNED_JS4 = {
    "pins.py": "dc65c92c0ed8b185493c4e8b5a995b62077d2833df76893c2702737a0f599acd",
    "watcher.py": "37c0e24cd45c2a237b90ffdb1665eb35b6610e3494e274751a380846bcfdebd6",
    "claims.py": "8e3ff96de19c8d3ed3cafab8b0dc09d1ce4149f9bb2dcffdb80c7f2f9cbc7f0e",
    "shared_memory.py": "88e14921d704a128a76a16705ad4885dd24b1fde0c7a27f494d7a626b554a2da",
    "s12_checks.py": "e3aa54b184ea68c7657b11010e76fbcd7b261daa93a53b9c6f3c84dbda71c33c",
    "config/watch.json": "03618137bc3444f0da4eb98a6de0792dc5d5268ab2c2256f1881c020b7665f9c",
}
# JS4's final memory (version 5, after Day 2). JS5's memory starts as a verified copy of it.
PINNED_JS4_MEMORY = {
    "postings.json": "e86a3f84c49164058a2e068ef0408a1e8b2a640db220486ded2fcceddf3e1eb8",
    "notes.json": "07efbbd8e0bf85d06312943004c3151d637759db132bcb8bed50a95a95732adc",
    "write-log.jsonl": "f5aa300b9c84e2c9904a178d8614b30f816fb1d5c180c10e0fe58a4b06a207d9",
}


class PinError(Exception):
    pass


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify():
    """Every pinned JS4 file, plus JS4's own JS2/JS3 pins. Returns a list of problems (empty if all match)."""
    problems = []
    for rel, want in PINNED_JS4.items():
        p = JS4 / rel
        if not p.is_file():
            problems.append(f"JS4 {rel} is missing")
        elif sha256(p) != want:
            problems.append(f"JS4 {rel} differs from commit {JS4_COMMIT}")
    if not problems:
        js4pins = load_js4_module("pins")
        problems += [f"JS4 pin: {x}" for x in js4pins.verify()]
    return problems


def load_js4_module(name):
    """Import a JS4 module by name. JS4's folder goes AFTER this folder on sys.path, so JS5's names win."""
    if str(JS4) not in sys.path:
        sys.path.append(str(JS4))
    __import__(name)
    mod = sys.modules[name]
    if Path(mod.__file__).resolve().parent != JS4.resolve():
        raise PinError(f"module {name!r} did not come from JS4 ({mod.__file__})")
    return mod


def js4():
    """Verify every pin, then return JS4's modules and the JS2/JS3 modules JS4's pins import."""
    problems = verify()
    if problems:
        raise PinError("; ".join(problems))
    js4pins = load_js4_module("pins")
    policy, providers, job_filter, js3_postings = js4pins.import_reused()
    return {"pins": js4pins, "watcher": load_js4_module("watcher"), "claims": load_js4_module("claims"),
            "shared_memory": load_js4_module("shared_memory"), "policy": policy, "providers": providers,
            "job_filter": job_filter, "js3_postings": js3_postings}
