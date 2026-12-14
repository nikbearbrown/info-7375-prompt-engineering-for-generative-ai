"""Shared helpers for the JS5 gate scripts (run by hand, not by the agent pipeline).

Writes go only to <project>/evidence/gate/: the resolved target must be inside that folder and the
folder itself must not resolve elsewhere (a symlink). Reads are limited to the project folder.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

GATE_DIR = ROOT / "evidence" / "gate"


def _gate_dir() -> Path:
    d = GATE_DIR.resolve()
    if d != ROOT.resolve() / "evidence" / "gate":
        raise PermissionError(f"evidence/gate/ resolves outside the project: {d}")
    return d


def save_evidence(name, content):
    """Write evidence/gate/<name> (dict/list -> JSON). Refuses any path outside evidence/gate/."""
    base = _gate_dir()
    target = (GATE_DIR / name).resolve()
    if ".." in Path(name).parts or not target.is_relative_to(base):
        raise PermissionError(f"evidence write outside evidence/gate/ refused: {name}")
    base.mkdir(parents=True, exist_ok=True)
    text = content if isinstance(content, str) else json.dumps(content, indent=2, ensure_ascii=False) + "\n"
    target.write_text(text, encoding="utf-8")
    return target.relative_to(ROOT.resolve())


def project_path(path) -> Path:
    """Resolve a path given on the command line; refuse anything outside the project."""
    p = Path(path)
    p = (p if p.is_absolute() else ROOT / p).resolve()
    if not p.is_relative_to(ROOT.resolve()):
        raise PermissionError(f"read outside the project refused: {path}")
    return p


def read_json(path):
    return json.loads(project_path(path).read_text(encoding="utf-8"))


def read_decisions(run_dir):
    with open(project_path(run_dir) / "decisions.jsonl", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]
