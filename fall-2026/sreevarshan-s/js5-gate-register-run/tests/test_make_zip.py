"""Submission ZIP builder (Phase J). Builds only into temporary folders."""
import zipfile

import pytest

from js5 import make_zip as mz
from tests.conftest import REPO


def test_index_reader_matches_the_working_tree_listing():
    idx = mz.git_index(REPO)
    if idx is None:
        pytest.skip("no .git here (expected in the submission ZIP)")
    assert "APPROVAL.md" in idx and "js5/gate.py" in idx and not any(p.startswith(".git/") for p in idx)


def test_candidates_exclude_private_and_generated_files(tmp_path):
    root = tmp_path / "r"
    (root / ".git").mkdir(parents=True)
    (root / ".git/config").write_text("x")
    (root / "js5/__pycache__").mkdir(parents=True)
    (root / "js5/__pycache__/a.cpython-313.pyc").write_bytes(b"x")
    (root / "approvals").mkdir()
    (root / "approvals/abc.json").write_text("{}")
    (root / "approvals/.gitkeep").write_text("")
    (root / "PAUSE").write_text("")
    (root / "a.md").write_text("ok")
    assert mz.candidates(root) == ["a.md", "approvals/.gitkeep"]


@pytest.mark.parametrize("name,content", [("notes.md", "mail me at someone" "@university.edu"),
                                          ("x.md", "call (617) 555" "-2368"), ("my_resume.md", "x"),
                                          ("chat_transcript.txt", "x"), (".env", "A=1")])
def test_privacy_hits_refuse_the_build(tmp_path, name, content):
    root = tmp_path / "r"
    root.mkdir()
    (root / name).write_text(content)
    with pytest.raises(ValueError, match="refusing"):
        mz.build(tmp_path / "out.zip", root)


def test_example_addresses_are_allowed_and_zip_is_deterministic(tmp_path):
    root = tmp_path / "r"
    root.mkdir()
    (root / "a.md").write_text("fake.person@example.com")
    (root / "b.py").write_text("print(1)\n")
    mz.build(tmp_path / "1.zip", root)
    mz.build(tmp_path / "2.zip", root)
    assert (tmp_path / "1.zip").read_bytes() == (tmp_path / "2.zip").read_bytes()
    assert zipfile.ZipFile(tmp_path / "1.zip").namelist() == ["eng_job_5/a.md", "eng_job_5/b.py"]


def test_refuses_to_write_inside_the_repository():
    with pytest.raises(ValueError, match="outside"):
        mz.build(REPO / "x.zip")


def test_reserved_fictional_phone_numbers_are_allowed(tmp_path):
    root = tmp_path / "r"
    root.mkdir()
    (root / "a.md").write_text("fixture (617) 555-0100 and 555-0199")
    mz.build(tmp_path / "ok.zip", root)
