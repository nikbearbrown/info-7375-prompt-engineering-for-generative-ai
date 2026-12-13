"""REGISTER.md matches the files on disk and the code's permissions."""
import ast
import fnmatch
import re
from pathlib import Path

from js5 import canonical, gate

REPO = Path(__file__).resolve().parents[1]
REGISTER = (REPO / "REGISTER.md").read_text(encoding="utf-8")
DATA_DIRS = ("inputs", "eval", "output", "tests/fixtures", "approvals", "evidence", "packet")
NETWORK = {"urllib", "http", "socket", "ssl", "requests", "ftplib", "smtplib", "imaplib", "poplib", "telnetlib",
           "webbrowser", "subprocess", "email", "asyncio", "selenium", "aiohttp", "httpx"}
NETWORK_ALLOWED = {"refresh_liveness.py": {"urllib", "http"}}  # APPROVAL.md 9: the one network module
WRITERS = {"bundle_inputs.py", "supervised_run.py", "evaluate.py", "eval_report.py", "approve.py", "offline_run.py",
           "demo.py", "controlled_failure.py", "evidence_graph.py", "refresh_liveness.py", "make_zip.py"}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+")
PHONE = re.compile(r"\(?\b\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b")
SKIP_PARTS = {".git", "__pycache__", ".pytest_cache"}


def _globs():
    sec = REGISTER.split("## 1. Data classification")[1].split("## 2.")[0]
    return [m.group(1) for m in re.finditer(r"^\| `([^`]+)` \|", sec, re.M)]


def _files(dirs):
    for d in dirs:
        base = REPO / d
        if base.exists():
            for p in base.rglob("*"):
                if p.is_file() and not SKIP_PARTS & set(p.parts) and p.name != ".gitkeep":
                    yield p.relative_to(REPO).as_posix()


def _modules():
    return sorted((REPO / "js5").glob("*.py"))


def _imports(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            names |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            names.add(n.module.split(".")[0])
    return names, tree


def test_every_stored_data_file_has_a_register_row():
    globs = _globs()
    assert len(globs) >= 15
    unmatched = [f for f in _files(DATA_DIRS) if not any(fnmatch.fnmatch(f, g) for g in globs)]
    assert unmatched == []


def test_network_and_messaging_imports():
    for path in _modules():
        names, _ = _imports(path)
        assert names & NETWORK <= NETWORK_ALLOWED.get(path.name, set()), (path.name, names & NETWORK)


def test_allowed_actions_match_register():
    assert canonical.ALLOWED_ACTIONS == {"shortlist_for_manual_review"} == {gate.ACTION}
    assert "`shortlist_for_manual_review`" in REGISTER


def test_no_code_reads_apply_urls():
    for path in _modules():
        src = path.read_text(encoding="utf-8")
        assert "applyUrl" not in src and "apply_url" not in src, path.name


def test_only_listed_modules_write_files():
    for path in _modules():
        if path.name in WRITERS:
            continue
        _, tree = _imports(path)
        for n in ast.walk(tree):
            if isinstance(n, ast.Call):
                f = n.func
                name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
                assert name not in {"write_text", "write_bytes", "mkdir", "unlink", "rename", "touch",
                                    "rmtree", "copy", "copy2", "copytree"}, (path.name, name)
                if name == "open" and len(n.args) > 1 and isinstance(n.args[1], ast.Constant):
                    assert not set(str(n.args[1].value)) & set("wax+"), (path.name, n.args[1].value)


def test_no_private_data_in_tracked_files():
    for rel in _files(("js5", "inputs", "eval", "output", "packet", "evidence", "approvals")):
        text = (REPO / rel).read_text(encoding="utf-8", errors="replace")
        assert not EMAIL.search(text), (rel, EMAIL.search(text).group(0))
        assert not PHONE.search(text), (rel, PHONE.search(text).group(0))
    for p in REPO.glob("*.md"):
        text = p.read_text(encoding="utf-8")
        assert not [e for e in (m.group(0) for m in EMAIL.finditer(text)) if not e.endswith(("example.com", "example.org"))], p.name
    names = [p.name.lower() for p in REPO.rglob("*") if p.is_file() and not SKIP_PARTS & set(p.parts)]
    for bad in (".env", ".pem", "id_rsa", "credentials", "cookies", "transcript", "resume", ".key"):
        assert not [n for n in names if bad in n], bad


def test_no_real_approval_record_exists_yet():
    recs = list((REPO / "approvals").glob("*.json")) if (REPO / "approvals").exists() else []
    assert recs == [], "a real approval record exists; this test must be updated by the author, not by Claude"


def test_register_states_the_fictional_candidate_and_no_consent():
    assert "A fictional candidate cannot consent" in REGISTER
    assert "Synthetic test records are not consent or approval" in REGISTER
    assert "PAUSE" in REGISTER and "## 5. Responsible deferral" in REGISTER
