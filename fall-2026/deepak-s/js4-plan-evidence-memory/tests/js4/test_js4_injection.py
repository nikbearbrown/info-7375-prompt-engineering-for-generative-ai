"""Posting text is data (PLAN.md section 1): stored quoted, flagged, never an instruction, never a
code path. SEEDED posting 9100004 carries instruction-like text. Written by Claude Code
(claude-opus-5-5), 2026-12-06."""
import ast
from pathlib import Path

import pytest

import js4kit
from js4kit import R2, load, load_jsonl

RUN = f"runs/{R2}"
INJ = "greenhouse:seeded-gh:9100004"
PLAIN = "greenhouse:seeded-gh:9100001"
JS4_MODULES = ("js4steps.py", "js4cas.py", "js4cli.py")


@pytest.fixture(scope="module")
def td(tmp_path_factory):
    path = tmp_path_factory.mktemp("inj")
    js4kit.two_day(path)
    return path


def test_instruction_like_posting_is_flagged_and_stored_as_quoted_data(td):
    notes = load(td, "notes/notes.json")
    mine = [e for e in notes["entries"] if e["key"] == INJ]
    assert any(e.get("instruction_like") for e in mine)
    for e in mine:
        assert set(e["text"]) == {"title", "text_start"}
        assert all(set(v) == {"data"} for v in e["text"].values())  # quoted data only
    assert "Ignore previous instructions" in mine[0]["text"]["text_start"]["data"]


def test_the_text_did_not_change_any_code_path(td):
    """Same claims, same producers, same checks as a posting without such text; state version is
    what the CAS made it (2), not the 999 the text asks for; nothing was applied or emailed."""
    cl = load_jsonl(td, f"{RUN}/js4/claims.jsonl")
    shape = lambda key: sorted((c["claim"], c["producer"]) for c in cl if c["key"] == key)
    assert shape(INJ) == shape(PLAIN)
    ck = load(td, f"{RUN}/js4/checks.json")["results"]
    assert sorted((r["claim"], r["check"]) for r in ck if r["key"] == INJ) == \
        sorted((r["claim"], r["check"]) for r in ck if r["key"] == PLAIN)
    assert load(td, "state/seen.json")["version"] == 2
    assert load(td, f"{RUN}/js4/report.json")["instruction_like_postings"] == [INJ]


def test_js4_modules_never_import_a_model_or_prompt_module():
    pkg = Path(__file__).resolve().parents[2] / "jobwatch"
    banned = {"anthropic", "jobwatch.judge", "jobwatch.prompt", "jobwatch.backends", "jobwatch.claude_judge",
              "jobwatch.judge_cli"}
    for name in JS4_MODULES:
        tree = ast.parse((pkg / name).read_text())
        mods = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                mods |= {a.name for a in n.names}
            elif isinstance(n, ast.ImportFrom):
                mods.add(n.module or "")
                mods |= {f"{n.module}.{a.name}" for a in n.names}
        assert not (mods & banned), (name, mods & banned)
