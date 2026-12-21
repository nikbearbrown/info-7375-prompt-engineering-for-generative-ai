"""Mini tier: a small MS MARCO corpus for Scout (contract sections 2 and 14).

Queries: positions 1-68 of the seed-42 shuffle of judged dev/small queries
(arl.data.sample_query_ids, so they are a prefix of the original 300).
  1-60  answerable: their positive passages are in the corpus
  61-68 no-answer: their positive passages are EXCLUDED from the corpus
Corpus: positives of queries 1-60 plus lexical hard negatives, i.e. passages sharing at
least 3 content tokens with any of the 68 questions, keeping the top candidates per
question by overlap (ties: smaller pid first), total capped at 20,000.
Split of 1-60: held-out if int(sha256(qid), 16) % 3 == 0, else dev.

MS MARCO text is written only under data/mini/ (gitignored) and never committed.
"""

from __future__ import annotations

import hashlib
import heapq
import json
import re
from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

from arl.config import PROJECT_ROOT
from arl.text import content_tokens, stem

MINI_DIR = PROJECT_ROOT / "data" / "mini"
N_ANSWERABLE = 60
N_QUERIES = 68
CORPUS_CAP = 20_000
MIN_OVERLAP = 3
_WORD = re.compile(r"[a-z0-9]+")


# --- split -----------------------------------------------------------------------------


def is_heldout(qid: str) -> bool:
    """Contract section 14: held-out iff int(sha256(qid), 16) mod 3 == 0."""
    return int(hashlib.sha256(qid.encode("utf-8")).hexdigest(), 16) % 3 == 0


def make_split(qids_in_order: list[str]) -> dict[str, list[str]]:
    """{dev, heldout, no_answer} from the 68 qids in shuffle order (positions 1..68)."""
    if len(qids_in_order) != N_QUERIES:
        raise ValueError(f"expected {N_QUERIES} qids, got {len(qids_in_order)}")
    answerable = qids_in_order[:N_ANSWERABLE]
    return {
        "dev": [q for q in answerable if not is_heldout(q)],
        "heldout": [q for q in answerable if is_heldout(q)],
        "no_answer": list(qids_in_order[N_ANSWERABLE:]),
    }


# --- hard negatives --------------------------------------------------------------------


class _AsciiTokens:
    """content_tokens for ASCII text, memoised per word (exactly equal to arl.text's).

    For ASCII input NFKD folding is the identity, so content_tokens(text) is
    {stem(w) for w in [a-z0-9]+ words of text.lower() if w not stopword and
    (len(w) > 1 or w.isdigit())}. Non-ASCII text falls back to content_tokens itself.
    """

    def __init__(self) -> None:
        self.cache: dict[str, str | None] = {}

    def word(self, w: str) -> str | None:
        hit = self.cache.get(w, "")
        if hit != "":
            return hit
        ok = w not in ENGLISH_STOP_WORDS and (len(w) > 1 or w.isdigit())
        self.cache[w] = stem(w) if ok else None
        return self.cache[w]

    def __call__(self, text: str) -> set[str]:
        if not text.isascii():
            return content_tokens(text)
        out = {self.word(w) for w in set(_WORD.findall(text.lower()))}
        out.discard(None)
        return out  # type: ignore[return-value]


@dataclass
class HardNegativeCollector:
    """One streaming pass: keep the top `per_query` passages per question by overlap.

    `skip` pids are never offered as negatives (positives of 1-60 are added separately;
    positives of 61-68 must never enter the corpus).
    """

    questions: dict[str, str]
    per_query: int
    skip: set[str]
    min_overlap: int = MIN_OVERLAP
    heaps: dict[str, list[tuple[int, int, str, str]]] = field(default_factory=dict)
    seen: int = 0
    prefiltered: int = 0

    def __post_init__(self) -> None:
        self.q_tokens = {q: content_tokens(t) for q, t in self.questions.items()}
        self.by_token: dict[str, list[str]] = defaultdict(list)
        for qid, toks in self.q_tokens.items():
            for t in toks:
                self.by_token[t].append(qid)
        self.vocab = set(self.by_token)
        self.tokens = _AsciiTokens()
        self.heaps = {q: [] for q in self.questions}

    def offer(self, pid: str, text: str) -> None:
        """Consider one collection passage."""
        self.seen += 1
        if pid in self.skip:
            return
        shared = self.tokens(text) & self.vocab
        if len(shared) < self.min_overlap:
            return
        self.prefiltered += 1
        counts: dict[str, int] = defaultdict(int)
        for t in shared:
            for qid in self.by_token[t]:
                counts[qid] += 1
        for qid, c in counts.items():
            if c < self.min_overlap:
                continue
            item = (c, -int(pid), pid, text)  # bigger overlap, then smaller pid, wins
            heap = self.heaps[qid]
            if len(heap) < self.per_query:
                heapq.heappush(heap, item)
            elif item[:2] > heap[0][:2]:
                heapq.heapreplace(heap, item)

    def ranked(self) -> dict[str, list[tuple[str, int, str]]]:
        """{qid: [(pid, overlap, text)]} best first."""
        return {
            q: [(pid, c, text) for c, _, pid, text in sorted(h, reverse=True)]
            for q, h in self.heaps.items()
        }


def build_corpus(
    positives: dict[str, str],
    negatives: dict[str, list[tuple[str, int, str]]],
    excluded: set[str],
    cap: int = CORPUS_CAP,
) -> dict[str, dict[str, Any]]:
    """{pid: {text, source, overlap?}}: positives first, then negatives round-robin by rank.

    Every pid in `excluded` is dropped, even a positive of an answerable query, and the
    result is asserted to contain none of them and at most `cap` passages.
    """
    corpus: dict[str, dict[str, Any]] = {}
    for pid, text in sorted(positives.items(), key=lambda x: int(x[0])):
        if pid not in excluded:
            corpus[pid] = {"text": text, "source": "positive"}
    if len(corpus) > cap:
        raise ValueError(f"{len(corpus)} positives exceed the cap of {cap}")
    depth = max((len(v) for v in negatives.values()), default=0)
    for rank in range(depth):
        for qid in sorted(negatives):
            if rank >= len(negatives[qid]) or len(corpus) >= cap:
                continue
            pid, overlap, text = negatives[qid][rank]
            if pid in excluded or pid in corpus:
                continue
            corpus[pid] = {"text": text, "source": "hard_negative", "overlap": overlap}
    assert not excluded & corpus.keys(), "an excluded passage entered the corpus"
    assert len(corpus) <= cap
    return corpus


# --- files -----------------------------------------------------------------------------


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def write_mini(
    out_dir: Path,
    corpus: dict[str, dict[str, Any]],
    queries: list[dict[str, Any]],
    qrels: dict[str, dict[str, int]],
) -> dict[str, Path]:
    """passages.jsonl, queries.jsonl and qrels.tsv (TREC: qid 0 pid rel)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {n: out_dir / n for n in ("passages.jsonl", "queries.jsonl", "qrels.tsv")}
    with paths["passages.jsonl"].open("w") as f:
        for pid in sorted(corpus, key=int):
            f.write(json.dumps({"pid": pid} | corpus[pid]) + "\n")
    with paths["queries.jsonl"].open("w") as f:
        for row in queries:
            f.write(json.dumps(row) + "\n")
    with paths["qrels.tsv"].open("w") as f:
        for row in queries:
            for pid, rel in sorted(qrels[row["qid"]].items()):
                f.write(f"{row['qid']}\t0\t{pid}\t{rel}\n")
    return paths


def load_mini(mini_dir: Path = MINI_DIR) -> tuple[dict[str, str], list[dict[str, Any]]]:
    """({pid: text}, query rows). Does not read qrels (scoring code reads them itself)."""
    missing = [n for n in ("passages.jsonl", "queries.jsonl") if not (mini_dir / n).exists()]
    if missing:
        raise FileNotFoundError(
            f"{missing} missing in {mini_dir}; run `uv run python scripts/build_mini.py` first"
        )
    with (mini_dir / "passages.jsonl").open() as f:
        passages = {r["pid"]: r["text"] for r in map(json.loads, f)}
    with (mini_dir / "queries.jsonl").open() as f:
        queries = [json.loads(line) for line in f if line.strip()]
    return passages, queries


def iter_limited(items: Iterable[tuple[str, str]], limit: int | None) -> Iterator[tuple[str, str]]:
    """The first `limit` items (all when None): for small test builds."""
    for i, item in enumerate(items):
        if limit is not None and i >= limit:
            return
        yield item
