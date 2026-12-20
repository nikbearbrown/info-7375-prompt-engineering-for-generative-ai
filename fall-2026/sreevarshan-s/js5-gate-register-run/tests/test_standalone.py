"""eng_job_5 does not depend on sibling folders or the network outside the bundler's --check."""
import ast
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SIBLINGS = ("eng_job_3", "eng_job 2", "eng_job_4", "Eng_job", "Downloads")
NETWORK = {"urllib", "http", "socket", "smtplib", "ssl", "requests", "subprocess", "ftplib"}


def _modules():
    return sorted((REPO / "js5").glob("*.py"))


def test_only_the_bundler_names_sibling_folders():
    for path in _modules() + sorted((REPO / "tests").glob("*.py")):
        if path.name in ("bundle_inputs.py", "test_standalone.py", "test_bundle_schema.py",
                         "test_bundle_integrity.py"):
            continue
        text = path.read_text(encoding="utf-8")
        for s in SIBLINGS:
            assert s not in text, (path.name, s)


def test_sibling_paths_in_the_bundler_are_only_in_its_originals_table():
    from js5 import bundle_inputs as bi
    assert all(not p.is_absolute() for p in bi.ORIGINALS.values())
    assert bi.DEFAULT_SOURCE_ROOT == REPO.parent


def test_no_js5_module_imports_a_network_library():
    """Except js5/refresh_liveness.py, the one network module APPROVAL.md 9 allows (urllib, http.client only)."""
    allowed = {"refresh_liveness.py": {"urllib", "http"}}
    for path in _modules():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                names = {(node.module or "").split(".")[0]}
            else:
                continue
            assert names & NETWORK <= allowed.get(path.name, set()), (path.name, names)


def test_no_dynamic_code_in_js5():
    for path in _modules():
        tree = ast.parse(path.read_text(encoding="utf-8"))
        calls = {n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        assert not calls & {"eval", "exec", "compile", "__import__"}, path.name


def test_tests_use_the_synthetic_tree_not_the_real_originals():
    # build/check/derive with no source_root argument would read the real sibling folders.
    for path in sorted((REPO / "tests").glob("*.py")):
        if path.name == "test_standalone.py":
            continue
        text = path.read_text(encoding="utf-8")
        for call in ("bi.check()", "bi.build()", "bi.derive()", "DEFAULT_SOURCE_ROOT", '"--check"]'):
            assert call not in text, (path.name, call)
