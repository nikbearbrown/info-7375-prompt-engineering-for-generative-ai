"""REGISTER.md matches the files and the code's permissions (adapted from eng_job_5 tests/test_register.py).

No network and no real ssh-keygen: the loop runs offline or with a fake `get`.
"""
from __future__ import annotations

import ast
import fnmatch
import hashlib
import json
import re
import shutil
import urllib.request
from pathlib import Path

import pytest

from agent import approval, canonical, gate
from agent import loop as L
from agent import supervised_run as sr
from tests.conftest import SEEDED_APPROVE, SEEDED_RUN, seeded_proposal

REPO = Path(__file__).resolve().parents[1]
REGISTER = (REPO / "REGISTER.md").read_text(encoding="utf-8")
NETWORK = {"urllib", "http", "socket", "ssl", "requests", "ftplib", "smtplib", "imaplib", "poplib", "telnetlib",
           "webbrowser", "subprocess", "email", "asyncio", "selenium", "aiohttp", "httpx"}
# loop.py: read-only liveness GETs; approval.py / approve.py: subprocess for ssh-keygen only.
NETWORK_ALLOWED = {"loop.py": {"urllib", "http", "ssl"}, "approval.py": {"subprocess"}, "approve.py": {"subprocess"}}
WRITERS = {"supervised_run.py", "approve.py", "loop.py", "eval_events.py"}
TEMP_ONLY_WRITERS = {"approval.py"}   # writes only the signature file for ssh-keygen, inside a TemporaryDirectory
WRITE_CALLS = {"write_text", "write_bytes", "mkdir", "unlink", "rename", "replace", "touch", "rmtree", "copy",
               "copy2", "copytree", "open", "fdopen"}
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+")
PHONE = re.compile(r"\(?\b\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b")
SKIP_PARTS = {".git", "__pycache__", ".pytest_cache", "output"}
FORBIDDEN_ACTIONS = ("apply", "submit_application", "send_email", "send_message", "message_recruiter")


def _modules():
    return sorted((REPO / "agent").glob("*.py"))


def _tree(path):
    return ast.parse(path.read_text(encoding="utf-8"))


def _imports(path):
    names = set()
    for n in ast.walk(_tree(path)):
        if isinstance(n, ast.Import):
            names |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            names.add(n.module.split(".")[0])
    return names


def _files(*dirs):
    for d in dirs:
        base = REPO / d
        if base.exists():
            for p in base.rglob("*"):
                if p.is_file() and not SKIP_PARTS & set(p.relative_to(REPO).parts):
                    yield p.relative_to(REPO).as_posix()


def _tree_state(root: Path) -> dict:
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


@pytest.fixture
def repo_copy(tmp_path):
    """A copy of the repository's inputs, spec, key list and documents, safe for the loop to run in."""
    root = tmp_path / "repo"
    shutil.copytree(REPO / "inputs", root / "inputs")
    for name in ("APPROVAL.md", "allowed-signers.txt", "README.md", "REGISTER.md", "AUTHOR_GATE_CONTRACT.md"):
        shutil.copy2(REPO / name, root / name)
    return root


def _fake_get(calls):
    def get(url, timeout):
        calls.append(url)
        return 200, json.dumps({"id": url.rsplit("/", 1)[-1]}).encode()
    return get


# ---------------------------------------------------------------- 1. the loop writes only under output/

@pytest.mark.parametrize("live", [False, True])
def test_loop_never_writes_outside_output(repo_copy, live):
    before = _tree_state(repo_copy)
    res = L.Loop(root=repo_copy, live=live, get=_fake_get([]), utc_now=lambda: "2026-12-17T10:00:00Z").run()
    assert res["status"] == "finished"
    after = _tree_state(repo_copy)
    changed = {k for k in set(before) | set(after) if before.get(k) != after.get(k)}
    assert changed and all(k.startswith("output/") for k in changed), sorted(k for k in changed
                                                                           if not k.startswith("output/"))
    assert not (repo_copy / "approvals").exists()


def _temp_dir_writes_ok(tree) -> bool:
    """Every write call sits inside `with tempfile.TemporaryDirectory() as ...:`."""
    inside = set()
    for w in ast.walk(tree):
        if isinstance(w, ast.With) and any(isinstance(i.context_expr, ast.Call)
                                           and getattr(i.context_expr.func, "attr", "") == "TemporaryDirectory"
                                           for i in w.items):
            inside |= {id(x) for x in ast.walk(w)}
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and (n.func.attr if isinstance(n.func, ast.Attribute) else getattr(n.func, "id", "")) in WRITE_CALLS - {"open"}]
    return bool(calls) and all(id(c) in inside for c in calls)


def test_only_listed_modules_write_files():
    for path in _modules():
        if path.name in WRITERS:
            continue
        if path.name in TEMP_ONLY_WRITERS:
            assert _temp_dir_writes_ok(_tree(path)), f"{path.name} writes outside a TemporaryDirectory"
            continue
        for n in ast.walk(_tree(path)):
            if isinstance(n, ast.Call):
                f = n.func
                name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", "")
                assert name not in WRITE_CALLS - {"open"}, (path.name, name)
                if name == "open" and len(n.args) > 1 and isinstance(n.args[1], ast.Constant):
                    assert not set(str(n.args[1].value)) & set("wax+"), (path.name, n.args[1].value)


# ---------------------------------------------------------------- 2. no POST/PUT/DELETE

def test_every_http_method_in_agent_code_is_get():
    for path in _modules():
        for n in ast.walk(_tree(path)):
            if isinstance(n, ast.keyword) and n.arg == "method":
                assert isinstance(n.value, ast.Constant) and n.value.value == "GET", path.name
            if isinstance(n, ast.Constant) and n.value in ("POST", "PUT", "DELETE", "PATCH"):
                pytest.fail(f"{path.name} names HTTP method {n.value}")


def test_http_get_sends_a_get_without_credentials(monkeypatch):
    sent = []

    class Opener:
        def open(self, req, timeout):
            sent.append(req)
            raise OSError("no network in tests")
    monkeypatch.setattr(urllib.request, "build_opener", lambda *handlers: Opener())
    with pytest.raises(OSError):
        L.http_get("https://api.lever.co/v0/postings/spotify/x", 5)
    req = sent[0]
    assert req.get_method() == "GET" and req.data is None
    assert not {h.lower() for h in req.headers} & {"authorization", "cookie"}


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE"])
def test_policy_refuses_writing_methods(method):
    with pytest.raises(L.PolicyViolation):
        L.Policy(REPO / "output").check_request(method, "https://boards-api.greenhouse.io/v1/boards/stripe/jobs/1")


def test_network_and_messaging_imports():
    for path in _modules():
        names = _imports(path) & NETWORK
        assert names <= NETWORK_ALLOWED.get(path.name, set()), (path.name, names)


# ---------------------------------------------------------------- 3. PAUSE stops the supervised run

def test_pause_file_stops_the_supervised_run(tmp_path):
    root = tmp_path / "root"
    shutil.copytree(REPO / "inputs", root / "inputs")
    shutil.copy2(REPO / "APPROVAL.md", root / "APPROVAL.md")
    proposal = seeded_proposal(root)                       # TEST proposal: would otherwise approve
    prop = tmp_path / "proposal.json"
    prop.write_text(json.dumps(proposal))
    approvals, out = tmp_path / "approvals", tmp_path / "out"
    approvals.mkdir()
    (approvals / f"{proposal['fingerprint']}.json").write_text(
        json.dumps(approval.make_test_record(proposal, approved_at=SEEDED_APPROVE)))
    (root / "PAUSE").write_text("")
    res = sr.run(prop, root=root, approvals_dir=approvals, output_dir=out, now=SEEDED_RUN, test_mode=True,
                 spec_path=root / "APPROVAL.md")
    assert res["effective"] == "defer" and "PAUSE" in res["reason"]
    assert not (out / "approved_shortlist.json").exists()
    assert res["audit_line"]["event"] == "not_executed" and res["audit_line"]["written"] == []
    (root / "PAUSE").unlink()                              # control: without PAUSE the same inputs approve
    res2 = sr.run(prop, root=root, approvals_dir=approvals, output_dir=out, now=SEEDED_RUN, test_mode=True,
                  spec_path=root / "APPROVAL.md")
    assert res2["effective"] == "approve"


# ---------------------------------------------------------------- 4. apply / email / message are refused

def test_only_action_is_the_local_shortlist():
    assert canonical.ALLOWED_ACTIONS == {"shortlist_for_manual_review"} == {gate.ACTION}
    assert "`shortlist_for_manual_review`" in REGISTER


@pytest.mark.parametrize("action", FORBIDDEN_ACTIONS)
def test_forbidden_actions_are_refused(tmp_path, action):
    root = tmp_path / "root"
    shutil.copytree(REPO / "inputs", root / "inputs")
    shutil.copy2(REPO / "APPROVAL.md", root / "APPROVAL.md")
    proposal = seeded_proposal(root)
    record = approval.make_test_record(proposal, approved_at=SEEDED_APPROVE)
    proposal["postings"][0]["action"] = action
    with pytest.raises(canonical.ProposalFormatError):
        canonical.fingerprint(proposal)
    v = approval.validate(proposal, record, now=SEEDED_RUN, root=root, spec_path=root / "APPROVAL.md",
                          test_mode=True)
    assert 15 in v["failed"] and not v["authorized"]


def test_no_code_reads_apply_urls():
    for path in _modules():
        src = path.read_text(encoding="utf-8")
        assert "applyUrl" not in src and "apply_url" not in src, path.name


# ---------------------------------------------------------------- 5. allowed-signers.txt is not writable by agent code

def test_policy_refuses_allowed_signers():
    p = L.Policy(REPO / "output")
    with pytest.raises(L.PolicyViolation):
        p.check_write(REPO / "allowed-signers.txt")
    with pytest.raises(L.PolicyViolation):
        L.FileWriter(p).write_json(REPO / "allowed-signers.txt", {})


def test_no_agent_code_writes_allowed_signers():
    for path in _modules():
        for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if "ALLOWED_SIGNERS" in line or "allowed-signers" in line or "allowed_signers" in line:
                assert not re.search(r"\b(write_text|write_bytes|unlink|rename|replace|touch)\(|open\([^)]*['\"][wax+]",
                                     line), f"{path.name}:{i}: {line.strip()}"


def test_loop_and_eval_leave_allowed_signers_unchanged(repo_copy):
    before = hashlib.sha256((repo_copy / "allowed-signers.txt").read_bytes()).hexdigest()
    L.Loop(root=repo_copy, live=True, get=_fake_get([]), utc_now=lambda: "2026-12-17T10:00:00Z").run()
    assert hashlib.sha256((repo_copy / "allowed-signers.txt").read_bytes()).hexdigest() == before


# ---------------------------------------------------------------- the register itself

def _section(n):
    return REGISTER.split(f"## {n}.")[1].split(f"## {n + 1}.")[0] if f"## {n + 1}." in REGISTER else \
        REGISTER.split(f"## {n}.")[1]


def _committed_outputs():
    """Files under output/ that are committed: from git when available, else everything present (an export)."""
    import subprocess
    if (REPO / ".git").exists():
        out = subprocess.run(["git", "-C", str(REPO), "ls-files", "output"], capture_output=True, text=True, check=True)
        return [line for line in out.stdout.splitlines() if line]
    return [p.relative_to(REPO).as_posix() for p in (REPO / "output").rglob("*")
            if p.is_file() and "__pycache__" not in p.parts] if (REPO / "output").exists() else []


def test_every_committed_data_file_has_a_register_row():
    sec = _section(1)
    first_cells = [line.split("|")[1] for line in sec.splitlines() if line.startswith("| `")]
    globs = [g for cell in first_cells for g in re.findall(r"`([^`]+)`", cell)]
    files = list(_files("inputs", "eval", "packet", "approvals")) + _committed_outputs()
    unmatched = [f for f in files if not any(fnmatch.fnmatch(f, g) for g in globs)]
    assert unmatched == []


def test_register_test_references_exist():
    refs = re.findall(r"`(tests/[\w/]+\.py)(?:::(\w+))?`", REGISTER)
    refs += [(f, t) for f, rest in re.findall(r"`(tests/[\w/]+\.py)::\w+`((?:, `::\w+`)+)", REGISTER)
             for t in re.findall(r"`::(\w+)`", rest)]
    assert refs
    for f, name in refs:
        src = (REPO / f).read_text(encoding="utf-8")
        assert not name or re.search(rf"^def {name}\b", src, re.M), f"{f}::{name} missing"


def test_retention_policy_is_confirmed():
    assert "*Proposed:*" not in REGISTER
    assert "until course grades and the review period are complete" in REGISTER.lower()


def test_no_private_data_or_private_key_in_tracked_files():
    for rel in _files("agent", "inputs", "eval", "packet", "approvals", "tests"):
        text = (REPO / rel).read_text(encoding="utf-8", errors="replace")
        assert "PRIVATE " + "KEY-----" not in text, rel
        if rel.startswith("tests/"):
            continue                       # tests hold deliberate fake credential URLs such as user:pw@host
        assert not EMAIL.search(text), (rel, EMAIL.search(text).group(0))
        assert not PHONE.search(text), (rel, PHONE.search(text).group(0))
    for p in REPO.glob("*.md"):
        text = p.read_text(encoding="utf-8")
        assert not [e for e in (m.group(0) for m in EMAIL.finditer(text))
                    if not e.endswith(("example.com", "example.org"))], p.name
    names = [p.name.lower() for p in REPO.rglob("*") if p.is_file() and not SKIP_PARTS & set(p.parts)]
    assert "final_project_approval" not in names                     # the private key file
    for bad in (".env", ".pem", "id_rsa", "id_ed25519", "credentials", "cookies", "transcript", "resume", ".key"):
        assert not [n for n in names if bad in n], bad


def test_register_states_the_fictional_candidate_and_deferral():
    assert "A fictional persona cannot consent" in REGISTER
    assert "describe no one" in REGISTER
    assert "PAUSE" in REGISTER and "STOP" in REGISTER and "## 5. Deferral" in REGISTER


def test_tls_verification_is_never_disabled():
    ctx, source = L.ssl_context()
    import ssl as _ssl
    assert ctx.verify_mode == _ssl.CERT_REQUIRED and ctx.check_hostname is True and source
    src = (REPO / "agent" / "loop.py").read_text(encoding="utf-8")
    assert "CERT_NONE" not in src and "_create_unverified_context" not in src and "check_hostname = False" not in src
