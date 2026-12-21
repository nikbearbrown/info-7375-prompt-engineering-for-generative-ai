"""Build the Scout mini tier from MS MARCO dev/small (contract section 2).

  uv run python scripts/build_mini.py --limit-passages 300000 --out-dir <scratch>  # smoke
  uv run python scripts/build_mini.py                                               # full

The full build streams all 8.8M passages once (about 5 min) from the ir_datasets archive
(~1.06 GB, downloaded once to ~/.ir_datasets). It writes data/mini/ (gitignored, contains
MS MARCO text) and, for full builds only, evidence/scout/mini_split.json and
evidence/scout/mini_manifest.json (ids, counts and hashes; no passage text).
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from collections import Counter
from pathlib import Path

from arl.config import DEFAULT_CONFIG_PATH, PROJECT_ROOT, load_config
from arl.data import iter_collection, load_msmarco, sample_query_ids
from arl.scout.mini import (
    CORPUS_CAP,
    MINI_DIR,
    N_ANSWERABLE,
    N_QUERIES,
    HardNegativeCollector,
    build_corpus,
    iter_limited,
    make_split,
    sha256_file,
    write_mini,
)

EVIDENCE = PROJECT_ROOT / "evidence" / "scout"
ORIGINAL_300 = PROJECT_ROOT / "results" / "m2" / "2026-11-23_bm25_subcorpus" / "per_query.csv"


def original_order() -> list[str]:
    """The 300 human qids of the M1/M2 runs, in shuffle order (committed per_query.csv)."""
    with ORIGINAL_300.open() as f:
        return [r["query_id"] for r in csv.DictReader(f) if r["type"] == "human"]


def reproducibility(ours: list[str]) -> dict:
    """Compare our positions 1-60 with the committed original order."""
    original = original_order()[:N_ANSWERABLE]
    same_position = sum(a == b for a, b in zip(ours[:N_ANSWERABLE], original, strict=True))
    return {
        "compared_with": str(ORIGINAL_300.relative_to(PROJECT_ROOT)),
        "positions_compared": N_ANSWERABLE,
        "same_qid_same_position": same_position,
        "same_qid_set": len(set(ours[:N_ANSWERABLE]) & set(original)),
        "identical_order": ours[:N_ANSWERABLE] == original,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", default=str(DEFAULT_CONFIG_PATH))
    parser.add_argument("--limit-passages", type=int, default=None, help="smoke test only")
    parser.add_argument("--out-dir", type=Path, default=MINI_DIR)
    args = parser.parse_args()
    smoke = args.limit_passages is not None
    if smoke and args.out_dir.resolve() == MINI_DIR.resolve():
        raise SystemExit("a --limit-passages build must use a different --out-dir")
    if not smoke:
        for p in (EVIDENCE / "mini_split.json", EVIDENCE / "mini_manifest.json"):
            if p.exists():
                raise SystemExit(f"{p} exists; evidence is never overwritten")

    config = load_config(args.config)
    dataset_id, seed = config["data"]["dataset"], int(config["project"]["seed"])
    t0 = time.perf_counter()
    queries, qrels = load_msmarco(dataset_id)
    judged = [q for q in queries if q in qrels]
    qids = sample_query_ids(judged, N_QUERIES, seed)
    repro = reproducibility(qids)
    print(f"{dataset_id}: {len(queries):,} queries, {len(judged):,} judged; took 1-{N_QUERIES}")
    print(f"reproducibility vs original 300: {repro}")

    answerable, no_answer = qids[:N_ANSWERABLE], qids[N_ANSWERABLE:]
    positives_ids = {p for q in answerable for p in qrels[q]}
    excluded = {p for q in no_answer for p in qrels[q]}
    shared = positives_ids & excluded
    n_pos = len(positives_ids - excluded)
    per_query = (CORPUS_CAP - n_pos) // N_QUERIES
    print(f"positives (1-60): {len(positives_ids)}; excluded (61-68 positives): {len(excluded)}")
    print(f"shared by both groups (dropped, exclusion wins): {len(shared)}")
    print(f"hard negatives: top {per_query} per question, overlap >= 3 content tokens")

    collector = HardNegativeCollector(
        {q: queries[q] for q in qids}, per_query=per_query, skip=positives_ids | excluded
    )
    positive_text: dict[str, str] = {}
    t_stream = time.perf_counter()
    for pid, text in iter_limited(iter_collection(), args.limit_passages):
        if pid in positives_ids:
            positive_text[pid] = text
        collector.offer(pid, text)
        if collector.seen % 1_000_000 == 0:
            print(f"  streamed {collector.seen:,} ({time.perf_counter() - t_stream:.0f} s)")
    stream_s = time.perf_counter() - t_stream
    if not smoke and len(positive_text) != len(positives_ids):
        raise SystemExit(f"found {len(positive_text)} of {len(positives_ids)} positives")

    corpus = build_corpus(positive_text, collector.ranked(), excluded)
    assert not excluded & corpus.keys(), "a no-answer positive is in the corpus"
    sources = Counter(v["source"] for v in corpus.values())
    rows = [
        {
            "qid": q,
            "question": queries[q],
            "position": i + 1,
            "group": "answerable" if i < N_ANSWERABLE else "no_answer",
        }
        for i, q in enumerate(qids)
    ]
    paths = write_mini(args.out_dir, corpus, rows, {q: qrels[q] for q in qids})
    build_s = time.perf_counter() - t0
    print(
        f"streamed {collector.seen:,} passages in {stream_s:.0f} s "
        f"({collector.prefiltered:,} shared >= 3 tokens with the 68-question vocabulary)"
    )
    print(f"corpus: {len(corpus):,} passages {dict(sources)}; build {build_s:.0f} s")
    print(f"wrote {args.out_dir}")
    if smoke:
        print("smoke build: no evidence files written")
        return

    split = make_split(qids)
    split_doc = {
        "rule": "held-out iff int(sha256(qid), 16) % 3 == 0 among positions 1-60; "
        "dev = the rest of 1-60; no_answer = positions 61-68",
        "counts": {k: len(v) for k, v in split.items()},
        **split,
    }
    (EVIDENCE / "mini_split.json").write_text(json.dumps(split_doc, indent=2) + "\n")
    no_answer_q_with_negatives = sum(bool(collector.heaps[q]) for q in no_answer)
    manifest = {
        "dataset_id": dataset_id,
        "seed": seed,
        "queries": {"total": N_QUERIES, "answerable": N_ANSWERABLE, "no_answer": len(no_answer)},
        "corpus": {
            "total": len(corpus),
            "cap": CORPUS_CAP,
            "positive": sources["positive"],
            "hard_negative": sources["hard_negative"],
            "negatives_per_question_kept": per_query,
            "min_overlap_tokens": 3,
            "no_answer_positives_excluded": len(excluded),
            "positives_shared_with_no_answer_dropped": len(shared),
            "no_answer_questions_with_hard_negatives": no_answer_q_with_negatives,
        },
        "qrels_rows": sum(len(qrels[q]) for q in qids),
        "stream": {
            "passages_streamed": collector.seen,
            "passages_sharing_3plus_vocab_tokens": collector.prefiltered,
            "stream_seconds": round(stream_s, 1),
        },
        "build_seconds": round(build_s, 1),
        "sha256": {p.name: sha256_file(p) for p in paths.values()},
        "files": {p.name: f"data/mini/{p.name} (gitignored)" for p in paths.values()},
        "reproducibility": repro,
    }
    (EVIDENCE / "mini_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"split counts: {split_doc['counts']}")
    print("wrote evidence/scout/mini_split.json and evidence/scout/mini_manifest.json")


if __name__ == "__main__":
    main()
