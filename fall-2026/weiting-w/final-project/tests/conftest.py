import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
FIXTURE = ROOT / "fixtures" / "base_project"


@pytest.fixture
def project(tmp_path):
    """A fresh copy of the fixture project, with a helper to add a C# file."""
    dest = tmp_path / "project"
    shutil.copytree(FIXTURE, dest)
    return dest


def add_script(project: Path, body: str, name: str = "Extra.cs") -> Path:
    path = project / "Assets" / "Scripts" / name
    path.write_text(
        "public class X : MonoBehaviour {\n Animator animator; Material mat;\n"
        f" void Run(Collider other) {{\n  {body}\n }}\n}}\n", encoding="utf-8")
    return path
