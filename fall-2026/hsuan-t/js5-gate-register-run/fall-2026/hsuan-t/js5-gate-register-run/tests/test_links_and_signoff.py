"""check_links.py and the sign-off check of verify.py."""

import importlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
check_links = importlib.import_module("check_links")
verify_signoff = importlib.import_module("verify_signoff")

JS5 = verify_signoff.JS5


def test_missing_target_is_broken(tmp_path):
    (tmp_path / "a.md").write_text("[ok](b.md) and [gone](nope.md)\n", encoding="utf-8")
    (tmp_path / "b.md").write_text("hello\n", encoding="utf-8")
    problems = check_links.scan(tmp_path)
    assert len(problems) == 1 and "nope.md" in problems[0]


def test_claims_quote_must_appear_in_target(tmp_path):
    (tmp_path / "src.md").write_text("The rate is\n0.75 today.\n", encoding="utf-8")
    (tmp_path / "CLAIMS.md").write_text("- CL-01 [src](src.md)\n\n> rate is 0.75 today.\n", encoding="utf-8")
    assert check_links.scan(tmp_path) == []
    (tmp_path / "CLAIMS.md").write_text("- CL-01 [src](src.md)\n\n> not there\n", encoding="utf-8")
    assert len(check_links.scan(tmp_path)) == 1


def _readme(root, not_checked=3, cleared="PENDING"):
    folder = root / JS5
    folder.mkdir(parents=True)
    bullets = "\n".join(f"- gap {i}" for i in range(not_checked))
    folder.joinpath("README.md").write_text(
        "# R\n\n## Sign-off\n\n### Checked\n\n- a\n\n### How\n\n- b\n\n### Not checked\n\n" + bullets
        + "\n\n### Not claiming\n\n- c\n\n### Cleared by\n\n" + cleared
        + "\n\n### Decision (ship / narrow / defer / stop)\n\nPENDING\n\n### Signed or withheld\n\nPENDING\n\n"
        "### Driver's seat\n\n| a | b |\n|---|---|\n| x | y |\n", encoding="utf-8")


def test_signoff_pending_names_open_fields(tmp_path):
    _readme(tmp_path)
    assert verify_signoff.check_signoff(tmp_path) == ("PENDING", "(Cleared by, Review verdicts, Decision, Signed)")


def test_signoff_fails_with_two_not_checked(tmp_path):
    _readme(tmp_path, not_checked=2)
    assert verify_signoff.check_signoff(tmp_path)[0] == "FAIL"
