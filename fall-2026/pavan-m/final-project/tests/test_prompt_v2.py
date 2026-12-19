"""CONTRACT_V2 section 6: prompt v2."""
import re

from citeline import prompt_v2
from citeline.contract import CATEGORIES


def test_version_and_hash():
    assert prompt_v2.PROMPT_VERSION == "v2"
    h = prompt_v2.prompt_sha256()
    assert len(h) == 64 and h == prompt_v2.prompt_sha256()


def test_prompt_has_no_log_text_and_names_the_tools():
    p = prompt_v2.build_prompt_v2()
    for tool in ("incident_info", "read_lines", "grep_log"):
        assert tool in p
    assert not re.search(r"\d\d:\d\d:\d\d\.\d{3}", p), "a log timestamp in the prompt means log text leaked in"
    assert "api: ERROR" not in p and "gateway: WARNING" not in p


def test_prompt_states_the_unchanged_answer_contract():
    p = prompt_v2.build_prompt_v2()
    for word in ("cause", "cited_lines", "reason", *CATEGORIES):
        assert word in p
