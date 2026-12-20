"""The Verifier: separate module, lexical support only (contract section 8). T8, T9."""

from __future__ import annotations

import ast
import inspect
import json
import subprocess
import sys

import pytest

from arl.scout import SUPPORT_THRESHOLD, lexical_support, support_fraction, verifier, verify

# Five content tokens: carve, century, erosion, glacier, valley.
QUESTION = "How do glaciers carve valleys through erosion over centuries?"


def imported_modules(source: str) -> set[str]:
    """Every module named in an import statement, plus `module.name` for from-imports."""
    names: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            names.add(module)
            names.update(f"{module}.{alias.name}" for alias in node.names)
    return names


def test_t8_verifier_imports_no_policy_model_or_qrels() -> None:
    """T8: static check of the verifier's own import statements."""
    source = inspect.getsource(verifier)
    imports = imported_modules(source)
    forbidden_fragments = (
        "polic",  # arl.scout.policy / policies, RulePolicy, ClaudePolicy
        "arl.scout.loop",  # the loop imports the policies
        "arl.llm",
        "arl.leak",  # leak / leak_v3 pull in arl.data and arl.llm; use arl.text
        "anthropic",
        "ollama",
        "ir_datasets",
        "arl.data",  # read_qrels_trec, QRELS_OFFICIAL_PATH
        "arl.eval",  # load_queries reads qrels
        "qrels",
    )
    bad = sorted(i for i in imports if any(f in i.lower() for f in forbidden_fragments))
    assert bad == [], f"verifier imports forbidden modules: {bad}"


FORBIDDEN_LOADED = ("arl.data", "arl.llm", "arl.leak", "arl.leak_v3")


def test_t8_importing_verifier_loads_no_policy_model_or_qrels_module() -> None:
    """T8: runtime check in a fresh interpreter, so transitive imports are caught too.

    A clean subprocess is needed because this pytest process has already imported other
    arl modules (fixtures, other tests).
    """
    code = (
        "import json, sys\n"
        "import arl.scout.verifier\n"
        "print(json.dumps(sorted(m for m in sys.modules if m.startswith('arl'))))\n"
    )
    proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr
    loaded = json.loads(proc.stdout.strip().splitlines()[-1])
    bad = [m for m in loaded if m in FORBIDDEN_LOADED]
    bad += [m for m in loaded if m.startswith("arl.scout") and "polic" in m.lower()]
    assert bad == [], f"importing arl.scout.verifier loaded: {bad}"


def test_t8_verifier_source_never_mentions_qrels() -> None:
    """T8: belt and braces; no qrels path or loader name anywhere in the file."""
    assert "qrels" not in inspect.getsource(verifier).lower()


def test_threshold_matches_contract() -> None:
    assert SUPPORT_THRESHOLD == 0.6


@pytest.mark.parametrize(
    ("passage", "fraction", "supported"),
    [
        ("A glacier can carve valleys through erosion.", 4 / 5, True),
        ("Glaciers carve deep valleys.", 3 / 5, True),  # exactly 60%: boundary, supported
        ("Rivers cause erosion of valleys.", 2 / 5, False),  # 40%: below
        ("Copper conducts heat.", 0.0, False),
    ],
)
def test_t9_lexical_support_boundaries(passage: str, fraction: float, supported: bool) -> None:
    """T9: >= 60% of the question's content tokens."""
    assert support_fraction(QUESTION, passage) == pytest.approx(fraction)
    assert lexical_support(QUESTION, passage) is supported


def test_t9_plural_and_case_normalised() -> None:
    """T9: uses arl.text.content_tokens, so 'GLACIER' matches 'glaciers'."""
    assert lexical_support(QUESTION, "GLACIER CARVE VALLEY")


def test_t9_question_with_no_content_tokens_is_never_supported() -> None:
    """T9 edge case: 'What is it?' has no content tokens; avoid divide-by-zero."""
    assert support_fraction("What is it?", "It is what it is.") == 0.0
    assert lexical_support("What is it?", "It is what it is.") is False


def test_t9_custom_threshold() -> None:
    """T9: the threshold is a parameter (dev queries tune it, contract section 14)."""
    assert lexical_support(QUESTION, "Rivers cause erosion of valleys.", threshold=0.4)
    assert not lexical_support(QUESTION, "Glaciers carve deep valleys.", threshold=0.61)


def test_verify_needs_one_supporting_passage() -> None:
    """verify(question, passages) is True iff at least one passage supports the question."""
    assert verify(QUESTION, ["Copper conducts heat.", "Glaciers carve deep valleys."])
    assert not verify(QUESTION, ["Copper conducts heat.", "Rivers cause erosion of valleys."])
    assert not verify(QUESTION, [])
