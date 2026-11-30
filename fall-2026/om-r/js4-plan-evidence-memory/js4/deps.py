"""Where JS4 finds the earlier layers. All three are READ-ONLY to JS4.

JS2 (`agent` package) and JS3 (`js3` package) are imported from their own
folders, unchanged, the way JS3 imported JS2. JS1 is never imported (its
package is also named `agent`); only its resume.json is read.

    $JS1_ROOT  default ~/Desktop/js1-contract-and-watch
    $JS2_ROOT  default ~/Desktop/js2-loop-tools-diff
    $JS3_ROOT  default ~/Desktop/js3-filter-tool-score
"""
import importlib
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_D = Path.home() / "Desktop"
JS1_ROOT = Path(os.environ.get("JS1_ROOT", _D / "js1-contract-and-watch")).resolve()
JS2_ROOT = Path(os.environ.get("JS2_ROOT", _D / "js2-loop-tools-diff")).resolve()
JS3_ROOT = Path(os.environ.get("JS3_ROOT", _D / "js3-filter-tool-score")).resolve()
RESUME_PATH = JS1_ROOT / "resume.json"


def _ensure_path():
    # Never write .pyc caches into the read-only sibling projects.
    sys.dont_write_bytecode = True
    # APPENDED, never prepended: JS4's own packages (js4, tests) must win.
    # Prepending made `import tests` resolve to a sibling's tests/ package
    # (FRICTIONAL.md entry 2).
    for r in (JS3_ROOT, JS2_ROOT):
        if str(r) not in sys.path:
            sys.path.append(str(r))


def _import(name, root):
    _ensure_path()
    mod = importlib.import_module(name)
    assert Path(mod.__file__).resolve().is_relative_to(root), f"{name} imported from {mod.__file__}, not {root}"
    return mod


def js2_loop():
    return _import("agent.loop", JS2_ROOT)


def js2_boards():
    return _import("agent.boards", JS2_ROOT)


def js2_fakes():
    """JS2's offline test doubles (tests/fakes.py), for JS4's offline tests."""
    # Loaded by path: JS4 has its own `tests` package, so `import tests.fakes` would be ours.
    return _load_file("js2_fakes", JS2_ROOT / "tests" / "fakes.py")


def _load_file(name, path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def js3(name):
    """js3(\"filter_v110\") -> JS3's js3.filter_v110 module."""
    return _import(f"js3.{name}", JS3_ROOT)
