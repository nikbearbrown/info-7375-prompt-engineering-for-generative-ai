"""Mini-tier build rules (contract sections 2 and 14): exclusion, cap, ties and the split.

Toy data only; no MS MARCO download is needed.
"""

from __future__ import annotations

import hashlib
import json
import random
import string

import pytest

from arl.config import PROJECT_ROOT
from arl.scout.mini import (
    HardNegativeCollector,
    _AsciiTokens,
    build_corpus,
    is_heldout,
    make_split,
)
from arl.text import content_tokens

QUESTIONS = {
    "a": "volcano lava crater eruption basalt",
    "b": "glacier valley erosion ice",
}


def collect(passages: dict[str, str], per_query: int = 5, skip: set[str] | None = None):
    c = HardNegativeCollector(QUESTIONS, per_query=per_query, skip=skip or set())
    for pid, text in passages.items():
        c.offer(pid, text)
    return c.ranked()


# --- split ----------------------------------------------------------------------------


@pytest.mark.parametrize("qid", ["1003210", "988540", "1085008", "7", "1048585"])
def test_is_heldout_is_the_contract_formula(qid: str) -> None:
    expected = int(hashlib.sha256(qid.encode()).hexdigest(), 16) % 3 == 0
    assert is_heldout(qid) is expected


def test_make_split_partitions_positions() -> None:
    qids = [str(1000 + i) for i in range(68)]
    split = make_split(qids)
    assert split["no_answer"] == qids[60:]
    assert sorted(split["dev"] + split["heldout"], key=qids.index) == qids[:60]
    assert not set(split["dev"]) & set(split["heldout"])
    assert all(is_heldout(q) for q in split["heldout"])
    assert not any(is_heldout(q) for q in split["dev"])
    assert split["dev"] == [q for q in qids[:60] if q in split["dev"]]  # shuffle order kept


def test_make_split_needs_exactly_68() -> None:
    with pytest.raises(ValueError):
        make_split(["1", "2"])


def test_committed_split_file_is_consistent() -> None:
    """evidence/scout/mini_split.json obeys the rule it states (no data needed)."""
    path = PROJECT_ROOT / "evidence" / "scout" / "mini_split.json"
    if not path.exists():
        pytest.skip("mini_split.json not built yet")
    doc = json.loads(path.read_text())
    assert all(is_heldout(q) for q in doc["heldout"])
    assert not any(is_heldout(q) for q in doc["dev"])
    assert len(doc["dev"]) + len(doc["heldout"]) == 60
    assert len(doc["no_answer"]) == 8
    assert doc["counts"] == {k: len(doc[k]) for k in ("dev", "heldout", "no_answer")}
    assert not set(doc["no_answer"]) & set(doc["dev"] + doc["heldout"])


# --- hard negatives ---------------------------------------------------------------------


def test_needs_at_least_three_shared_content_tokens() -> None:
    ranked = collect({"1": "volcano lava crater", "2": "volcano lava", "3": "nothing here"})
    assert [pid for pid, *_ in ranked["a"]] == ["1"]
    assert ranked["b"] == []


def test_ranked_by_overlap_then_smaller_pid() -> None:
    passages = {
        "30": "volcano lava crater",
        "10": "volcano lava crater",
        "20": "volcano lava crater eruption",
    }
    assert [pid for pid, *_ in collect(passages)["a"]] == ["20", "10", "30"]


def test_per_query_cap_keeps_the_best() -> None:
    passages = {str(i): "volcano lava crater" for i in range(1, 8)}
    passages["99"] = "volcano lava crater eruption basalt"
    ranked = collect(passages, per_query=3)["a"]
    assert [pid for pid, *_ in ranked] == ["99", "1", "2"]


def test_skip_pids_are_never_offered() -> None:
    ranked = collect({"1": "volcano lava crater eruption"}, skip={"1"})
    assert ranked["a"] == []


# --- exclusion and cap ------------------------------------------------------------------


def test_excluded_passage_never_enters_even_as_top_hard_negative() -> None:
    """Contract: positives of queries 61-68 are excluded even if they qualify."""
    negatives = collect({"5": "volcano lava crater eruption basalt", "6": "volcano lava crater"})
    corpus = build_corpus({"1": "positive text"}, negatives, excluded={"5"})
    assert "5" not in corpus
    assert set(corpus) == {"1", "6"}
    assert corpus["1"]["source"] == "positive"
    assert corpus["6"]["source"] == "hard_negative"


def test_excluded_positive_is_dropped_too() -> None:
    """A passage that is both an answerable positive and a no-answer positive: exclusion wins."""
    corpus = build_corpus({"1": "x", "2": "y"}, {}, excluded={"2"})
    assert set(corpus) == {"1"}


def test_cap_is_respected_and_positives_come_first() -> None:
    passages = {str(i): "glacier valley erosion" for i in range(10, 30)}
    corpus = build_corpus({"1": "p", "2": "q"}, collect(passages, per_query=20), set(), cap=5)
    assert len(corpus) == 5
    assert {"1", "2"} <= set(corpus)


def test_too_many_positives_for_the_cap_raises() -> None:
    with pytest.raises(ValueError):
        build_corpus({str(i): "p" for i in range(5)}, {}, set(), cap=3)


# --- fast tokenizer ---------------------------------------------------------------------


def test_fast_tokenizer_equals_content_tokens() -> None:
    rng = random.Random(0)
    alphabet = string.ascii_letters + string.digits + " .,'-"
    tok = _AsciiTokens()
    texts = ["Counties, boxes and borers.", "Café Zürich", "does it? 1987 B. x"]
    texts += ["".join(rng.choice(alphabet) for _ in range(rng.randint(0, 80))) for _ in range(2000)]
    for t in texts:
        assert tok(t) == content_tokens(t), t
