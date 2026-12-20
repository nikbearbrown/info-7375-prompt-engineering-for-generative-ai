"""Read tools over a loaded corpus (contract sections 2 and 3). No network access.

Fixture tier:
  bm25_search    real BM25 (bm25s, the project's tokenizer, k1/b from the config)
  dense_search   a deterministic hashing-vector STAND-IN, not a neural model: each content
                 token is hashed into a 512-d signed vector; cosine similarity. Every result
                 list carries retriever = "dense-standin".
  hybrid_search  RRF (k=60) of the two top-20 lists
Mini tier: bge-small (BAAI/bge-small-en-v1.5), loaded only when make_mini_tools is called.
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from arl.config import DEFAULT_CONFIG_PATH, PROJECT_ROOT, load_config
from arl.fusion import rrf
from arl.scout.toolspec import TIER_FIXTURE, TIER_MINI, ToolSet
from arl.text import content_tokens

FIXTURE_DIR = PROJECT_ROOT / "fixtures" / "scout"
STANDIN_LABEL = "dense-standin"
STANDIN_DIM = 512
FUSION_DEPTH = 20


class Hits(list):
    """[(pid, score)] best first, plus the label of the retriever that produced it."""

    def __init__(self, items: list[tuple[str, float]], retriever: str) -> None:
        super().__init__(items)
        self.retriever = retriever


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    """Rows of a JSONL file."""
    with Path(path).open() as f:
        return [json.loads(line) for line in f if line.strip()]


def load_fixture(fixture_dir: Path = FIXTURE_DIR) -> tuple[dict[str, str], list[dict[str, Any]]]:
    """({pid: text}, question rows) of the synthetic fixture tier."""
    passages = {r["pid"]: r["text"] for r in read_jsonl(fixture_dir / "passages.jsonl")}
    return passages, read_jsonl(fixture_dir / "questions.jsonl")


def _hash_vector(text: str) -> np.ndarray:
    """Signed feature hashing of content tokens; L2-normalised. Same input, same vector."""
    vec = np.zeros(STANDIN_DIM, dtype=np.float32)
    for token in content_tokens(text):
        digest = hashlib.blake2b(token.encode(), digest_size=8).digest()
        value = int.from_bytes(digest, "big")
        vec[value % STANDIN_DIM] += 1.0 if (value >> 32) & 1 else -1.0
    norm = float(np.linalg.norm(vec))
    return vec / norm if norm else vec


class HashingDenseStandin:
    """Cosine search over hashed token vectors: the fixture tier's dense stand-in."""

    def __init__(self, passages: dict[str, str]) -> None:
        self.pids = list(passages)
        self.matrix = np.stack([_hash_vector(passages[p]) for p in self.pids])

    def search(self, query: str, k: int) -> Hits:
        scores = self.matrix @ _hash_vector(query)
        order = sorted(range(len(self.pids)), key=lambda i: (-float(scores[i]), self.pids[i]))
        hits = [(self.pids[i], round(float(scores[i]), 6)) for i in order if scores[i] > 0]
        return Hits(hits[:k], STANDIN_LABEL)


class Bm25Index:
    """bm25s over an in-memory corpus, with the project's tokenizer and parameters."""

    def __init__(self, passages: dict[str, str], k1: float, b: float) -> None:
        from arl.retrievers.bm25 import build_index

        self.pids = list(passages)
        docs = [(str(i), passages[p]) for i, p in enumerate(self.pids)]
        with contextlib.redirect_stdout(io.StringIO()):  # build_index prints progress
            self.retriever, self.tokenizer, _ = build_index(docs, k1=k1, b=b)

    def search(self, query: str, k: int) -> Hits:
        from arl.retrievers.bm25 import search

        positions, scores = search(self.retriever, self.tokenizer, [query], k=k)
        hits = [
            (self.pids[int(p)], round(float(s), 6))
            for p, s in zip(positions[0], scores[0], strict=True)
            if s > 0
        ]
        return Hits(hits, "bm25")


def make_fixture_tools(
    passages: dict[str, str], config_path: Path = DEFAULT_CONFIG_PATH
) -> dict[str, Callable[..., Any]]:
    """The four read tools for the fixture tier (offline, no model download)."""
    config = load_config(config_path)
    bm25 = Bm25Index(
        passages,
        k1=float(config["retrievers"]["bm25"]["k1"]),
        b=float(config["retrievers"]["bm25"]["b"]),
    )
    dense = HashingDenseStandin(passages)
    rrf_k = int(config["fusion"]["rrf_k"])

    def hybrid_search(query: str, k: int) -> Hits:
        a = [pid for pid, _ in bm25.search(query, FUSION_DEPTH)]
        b = [pid for pid, _ in dense.search(query, FUSION_DEPTH)]
        return Hits(rrf([a, b], k=rrf_k, top_n=k), f"hybrid(bm25+{STANDIN_LABEL})")

    def read_passage(pid: str) -> str:
        return passages[pid]

    tools = {
        "bm25_search": bm25.search,
        "dense_search": dense.search,
        "hybrid_search": hybrid_search,
        "read_passage": read_passage,
    }
    return ToolSet(tools, TIER_FIXTURE)


MINI_DENSE_MODEL = "BAAI/bge-small-en-v1.5"
MINI_DENSE_LABEL = "bge-small"
MINI_EMBEDDINGS_DIR = PROJECT_ROOT / "data" / "cache" / "scout_mini_embeddings"


class BgeSmallIndex:
    """bge-small over the mini corpus: exact inner-product search with faiss.

    Passage embeddings are cached under data/cache/ (fingerprinted on the model, sequence
    length and the exact pid list, so a different corpus never reuses them).
    """

    def __init__(
        self, passages: dict[str, str], config: dict[str, Any], log: Callable[[str], None] = print
    ) -> None:
        from arl.retrievers import dense

        dcfg = config["retrievers"]["dense"]
        self.device = dense.pick_device(dcfg.get("device", "auto"))
        self.max_seq_length = int(dcfg["max_seq_length"])
        self.batch_size = int(dcfg["batch_size"])
        self.query_prefix = dense.prefixes(MINI_DENSE_MODEL)[0]
        self.pids = list(passages)
        self.model = dense.load_model(MINI_DENSE_MODEL, self.device, self.max_seq_length)
        log(f"dense_search: {MINI_DENSE_MODEL} on device={self.device}")
        self.matrix = dense.corpus_embeddings(
            self.model,
            MINI_DENSE_MODEL,
            self.pids,
            [passages[p] for p in self.pids],
            self.max_seq_length,
            self.batch_size,
            cache_dir=MINI_EMBEDDINGS_DIR,
            log=log,
        )

    def search(self, query: str, k: int) -> Hits:
        import faiss

        from arl.retrievers import dense

        q = dense.encode(self.model, [query], self.query_prefix, batch_size=1)
        faiss.omp_set_num_threads(1)  # libomp clash with torch on macOS (seen 2026-11-23)
        positions, scores = dense.search(self.matrix, q, k)
        hits = [
            (self.pids[int(p)], round(float(s), 6))
            for p, s in zip(positions[0], scores[0], strict=True)
            if p >= 0
        ]
        return Hits(hits, MINI_DENSE_LABEL)


def make_mini_tools(
    passages: dict[str, str],
    config_path: Path = DEFAULT_CONFIG_PATH,
    log: Callable[[str], None] = print,
) -> tuple[dict[str, Callable[..., Any]], str]:
    """(the four read tools for the mini tier, device used for bge-small).

    Tools: BM25, bge-small, RRF hybrid of the two, read_passage.
    """
    config = load_config(config_path)
    bm25 = Bm25Index(
        passages,
        k1=float(config["retrievers"]["bm25"]["k1"]),
        b=float(config["retrievers"]["bm25"]["b"]),
    )
    dense = BgeSmallIndex(passages, config, log=log)
    rrf_k = int(config["fusion"]["rrf_k"])

    def hybrid_search(query: str, k: int) -> Hits:
        a = [pid for pid, _ in bm25.search(query, FUSION_DEPTH)]
        b = [pid for pid, _ in dense.search(query, FUSION_DEPTH)]
        return Hits(rrf([a, b], k=rrf_k, top_n=k), f"hybrid(bm25+{MINI_DENSE_LABEL})")

    def read_passage(pid: str) -> str:
        return passages[pid]

    tools = {
        "bm25_search": bm25.search,
        "dense_search": dense.search,
        "hybrid_search": hybrid_search,
        "read_passage": read_passage,
    }
    return ToolSet(tools, TIER_MINI), dense.device
