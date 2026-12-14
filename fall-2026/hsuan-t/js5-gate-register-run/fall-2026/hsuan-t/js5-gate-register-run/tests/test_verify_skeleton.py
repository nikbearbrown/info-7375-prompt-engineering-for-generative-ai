"""JS5 F1: the verify exit rule and the C1 order rule, tested without running git or pytest."""

import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"js5_{name}", HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


verify = _load("verify")
check_order = _load("check_order")
REGISTER_OK = "# Data\n# Owners\n# Never\n# People\n# Deferral\n"


def test_exit_code_fail_wins_then_pending_then_pass():
    assert verify.exit_code(["PASS", "PENDING", "FAIL"]) == 1
    assert verify.exit_code(["PASS", "PENDING"]) == 2
    assert verify.exit_code(["PASS", "PASS"]) == 0


def test_signoff_pending_prints_named_line_then_bare_status():
    why = "(Cleared by, Review verdicts, Decision, Signed)"
    assert verify.status_lines("sign-off", "PENDING", why) == [
        "sign-off: PENDING (Cleared by, Review verdicts, Decision, Signed)",
        "person-fields: PENDING",
    ]
    assert verify.status_lines("sign-off", "FAIL", "x") == ["sign-off: FAIL"]
    assert verify.status_lines("tests", "PASS", "x") == ["tests: PASS"]


def test_xfail_count_reads_the_pytest_summary():
    assert verify.xfail_count("350 passed, 2 xfailed in 8.0s") == 2
    assert verify.xfail_count("351 passed in 8.0s") == 0


def test_clean_env_drops_a_calling_pytest_settings(monkeypatch):
    monkeypatch.setenv("PYTEST_ADDOPTS", "--noconftest")
    monkeypatch.setenv("PYTHONPATH", "/elsewhere")
    env = verify.clean_env()
    assert "PYTEST_ADDOPTS" not in env and "PYTHONPATH" not in env
    assert "PATH" in env


def history(*edges: tuple[str, str]):
    """is_ancestor for a made-up history: each edge is (parent, child)."""
    parents: dict[str, set[str]] = {}
    for parent, child in edges:
        parents.setdefault(child, set()).add(parent)

    def is_ancestor(older: str, newer: str) -> bool:
        seen, todo = set(), list(parents.get(newer, ()))
        while todo:
            sha = todo.pop()
            if sha == older:
                return True
            if sha not in seen:
                seen.add(sha)
                todo.extend(parents.get(sha, ()))
        return False
    return is_ancestor


LINE = history(("docs", "gate"))
BOTH = {"APPROVAL.md": "docs", "REGISTER.md": "docs"}


def test_order_pending_before_documents_exist():
    status, _ = check_order.decide({"APPROVAL.md": None, "REGISTER.md": None}, None, None, LINE)
    assert status == "PENDING"


def test_order_pending_when_documents_exist_but_no_gate():
    status, why = check_order.decide(BOTH, None, REGISTER_OK, LINE)
    assert status == "PENDING" and "no gate code" in why


def test_order_fail_when_gate_is_an_ancestor_of_the_documents():
    status, why = check_order.decide(BOTH, "gate", REGISTER_OK, history(("gate", "docs")))
    assert status == "FAIL" and "APPROVAL.md" in why


def test_order_fail_when_gate_is_on_a_branch_without_the_documents():
    side = history(("start", "docs"), ("start", "gate"), ("docs", "merge"), ("gate", "merge"))
    assert check_order.decide(BOTH, "gate", REGISTER_OK, side)[0] == "FAIL"


def test_order_fail_when_gate_and_documents_share_one_commit():
    same = {"APPROVAL.md": "gate", "REGISTER.md": "gate"}
    assert check_order.decide(same, "gate", REGISTER_OK, LINE)[0] == "FAIL"


def test_order_fail_when_gate_exists_but_documents_do_not():
    assert check_order.decide({"APPROVAL.md": None, "REGISTER.md": None}, "gate", None, LINE)[0] == "FAIL"


def test_order_pass_when_gate_descends_from_the_documents_with_all_sections():
    assert check_order.decide(BOTH, "gate", REGISTER_OK, LINE)[0] == "PASS"


def test_order_fail_when_register_lacks_a_section():
    text = REGISTER_OK.replace("# People\n", "")
    status, why = check_order.decide(BOTH, "gate", text, LINE)
    assert status == "FAIL" and "People" in why
