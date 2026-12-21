# SOURCES.md

## Paper that inspired this project
- M. Schall, S. Eslami, M. Krimmel, A. Chaffin, L. Milliken, B. Wang, D. Bykov. *Q2D-Web: A Large-Scale Benchmark for Retrieval in Agentic RAG Systems.* arXiv:2609.08887v2, Sept 2026. Leaderboard: https://huggingface.co/spaces/perplexity-ai/q2d-web-leaderboard
  - Borrowed ideas: primary/support query structure, pooling + LLM judge, multiple label sets, holdout principle, RRF subcorpus sampling, unique-positives analysis, hard-positive/negative taxonomies.

## Datasets
- MS MARCO Passage Ranking (Bajaj et al., 2016, arXiv:1611.09268) via `ir_datasets` 0.6.3 (MacAvaney et al., SIGIR 2021), dataset id `msmarco-passage/dev/small`: 6,980 dev queries, official qrels, 8.8M-passage collection. First used 2026-10-07.
  - Source archive: `collectionandqueries.tar.gz` (1,057,717,952 bytes, md5 `31644046b18952c1386cd4564ba2ae69`) from `https://msmarco.z22.web.core.windows.net/msmarcoranking/`, cached at `~/.ir_datasets/msmarco-passage/`.
  - Passage text uses ir_datasets' `FixEncoding` (repairs MS MARCO's double-encoded UTF-8).
  - Terms: MS MARCO data usage agreement, http://www.msmarco.org/dataset.aspx (non-commercial research use).
  - Full 8,841,823-passage `collection.tsv` streamed from the same cached archive (no extra download) to build the full-collection BM25 index and the 200k subcorpus (2026-10-08/09). Passage ids are 0..8,841,822 in file order (checked while streaming).

## Methods
- BM25 (Robertson & Zaragoza, 2009) — via `bm25s` 0.3.12 (X. H. Lù, *BM25S: Orders of magnitude faster lexical search via eager sparse scoring*, arXiv:2407.03618, 2024), `method="lucene"`. Variant naming follows Kamphuis, de Vries, Boytsov & Lin, *Which BM25 Do You Mean? A Large-Scale Reproducibility Study of Scoring Variants*, ECIR 2020. Index built with our chunked builder (`arl.retrievers.bm25.build_index`), verified bit-identical to stock bm25s indexing on a 500k slice. First used 2026-10-08.
  - k1 = 0.9, b = 0.4: the Anserini MS MARCO passage defaults (Yang, Fang & Lin, *Anserini: Enabling the Use of Lucene for Information Retrieval Research*, SIGIR 2017).
  - Stemming: Snowball English stemmer (M. Porter, *Snowball: A language for stemming algorithms*, 2001) via `PyStemmer` 3.1.0. Stopwords: bm25s's built-in English list.
- Leak rule v3 stopwords: scikit-learn's `ENGLISH_STOP_WORDS` (318 words; scikit-learn, Pedregosa et al., JMLR 2011). First used 2026-10-08.
- Reciprocal Rank Fusion (Cormack, Clarke & Buettcher, SIGIR 2009) — via `ranx`
- Evaluation metrics (2026-11-23, `arl.eval.metrics`, own implementation): Recall@100, MRR@10, and binary nDCG@10 (Järvelin & Kekäläinen, *Cumulated gain-based evaluation of IR techniques*, ACM TOIS 2002). Cross-checked against `ranx` 0.3.21 (E. Bassani, *ranx: A Blazing-Fast Python Library for Ranking Evaluation and Comparison*, ECIR 2022) in a unit test and on the human-query run.
- Paired bootstrap, percentile interval (Efron & Tibshirani, *An Introduction to the Bootstrap*, 1993): 10,000 resamples of queries, seed 42. First used 2026-11-23.

## Models (add license notes as used)
- BAAI/bge-small-en-v1.5 — MIT license; first used in the M0 smoke test (revision `5c38ec7c`). Dense retrieval on the subcorpus 2026-11-23 (S. Xiao et al., *C-Pack: Packaged Resources To Advance General Chinese Embedding*, arXiv:2309.07597, 2023); query prefix from the model card.
- intfloat/e5-small-v2 — MIT license; downloaded and first used 2026-11-23 (L. Wang et al., *Text Embeddings by Weakly-Supervised Contrastive Pre-training*, arXiv:2212.03533, 2022); "query: " / "passage: " prefixes from the model card.
- Libraries for dense search (2026-11-23): `sentence-transformers` 6.1.0 (Reimers & Gurevych, *Sentence-BERT*, EMNLP 2019), `faiss-cpu` 1.15.1 exact `IndexFlatIP` (Douze et al., *The Faiss library*, arXiv:2401.08281, 2024), torch 2.14.1 on MPS.
- Qwen/Qwen3-Embedding-0.6B
- google/embeddinggemma-300m (gated)
- LLM: Claude Haiku 4.5 (Anthropic) or a local Ollama model — `claude-haiku-4-5-20251001` first called in the M0 smoke test (one call); M1 query rewriting and leak judging (2026-10-07/08); answer extraction for leak rule v3 (2026-10-08)

## ARL Scout (final project, December 2026)
_Drafted by Claude (Claude Code, 2026-12-17) from Rithika's notes and committed evidence; reviewed by Rithika: PENDING._

### What Rithika wrote and decided
- The project change from a retrieval study to an agent with a loop, and Scout's purpose, non-purposes and owner.
- The contract's decisions: tiers, tools and budgets; the success rule and its thresholds (section 14), set before any held-out run; and the deliberate failure cases F1–F6 (section 15). The contract was drafted with Claude (claude.ai) and reviewed and approved by Rithika (header of `docs/scout/CONTRACT.md`).
- Every prediction before its run:
  - the controlled failure: `evidence/scout/PREDICTION-controlled-failure.md` (4266d68)
  - held-out: `PREDICTION-heldout.md` (4d719ec)
  - the audit: `evidence/scout/audit/PREDICTIONS.md` (74ac96c)
  - path containment: `PREDICTION-path-containment.md` (70bc0bc)
- Every human gate decision (fx-q1, fx-q6, the fx-q6 recovery), and her reason for approving fx-q6 (`evidence/scout/human-gate/README.md`).
- The verdict on each of the 12 audit findings, and which to fix and which to freeze (`evidence/scout/audit/FINDINGS.md`, 8a5ee91).
- The Narrow decision, the transfer and driver's-seat notes, the sign-off status, the FRICTIONAL notes and the stranger-run plan.

### What Claude contributed
- **Claude (claude.ai chat):**
  - helped draft the contract
  - helped plan the milestones and wrote the prompts Rithika gave to Claude Code (section 0 of the project brief, `docs/PROJECT_BRIEF.md`, which is kept in the agentic-retrieval-lab repository and left out of the course export)
- **Claude Code** (CLI and desktop, the model as displayed in each session):
  - wrote the synthetic fixtures and the failing tests from the contract, before implementation (f74856e)
  - implemented Scout v1, v2, the mini-tier builder, the evaluator, the controlled-failure script and the post-audit fixes
  - ran the evaluations, reproductions and regression checks
  - drafted this packet, the README sign-off and the FRICTIONAL entries from Rithika's notes
- **The independent reviewer:**
  - a separate `claude -p` process (Claude Code 2.1.332, read-only tools), 2026-12-17
  - its output is saved as received: `evidence/scout/audit/reviewer_output_2026-12-17.txt`
- **The demo recording (arl-scout-demo.mp4, 2026-12-20):** Edited from one continuous screen recording: pauses trimmed, played at 1.1x, captions, zoom and title cards added; no run was re-staged. Editing done with Claude (claude.ai chat).
- **Scout itself made zero Claude calls in every committed run.**

### Prior work reused (Rithika's own)
- From her INFO 7375 Job-Search Agent 5 project (`fall-2026/rithika-s/js5-gate-register-run/` in the course repo):
  - **The approval-gate design.** An approval is bound to a sha256 fingerprint of the exact proposal and can be refused or deferred.
  - **The link-checker design.** Every packet link is listed in a manifest with a phrase the target must contain; an unlisted link fails; the checker exits non-zero on any failure.
- `tools/check_links.py` in this repo was rewritten for this repo's layout. No code was copied.

### Third-party software, data and models used by Scout

| Item | Version | License (from the installed package metadata, the model card, or the project's own license file for Python and uv) |
|---|---|---|
| Python | 3.11.18 | PSF License |
| uv | 0.13.13 | MIT or Apache-2.0 |
| bm25s | 0.3.12 | MIT |
| PyStemmer | 3.1.0 | MIT, BSD |
| sentence-transformers | 6.1.0 | Apache-2.0 |
| transformers | 5.18.0 | Apache 2.0 |
| huggingface-hub | 1.33.0 | Apache-2.0 |
| torch | 2.14.1 | as declared in its metadata: "Apache-2.0 AND Apache-2.0 WITH LLVM-exception ..." |
| faiss-cpu | 1.15.1 | MIT |
| numpy | 2.4.6 | BSD-3-Clause (and bundled licenses) |
| ir_datasets | 0.6.3 | MIT |
| pydantic | 2.13.5 | MIT |
| pyyaml | 6.0.3 | MIT |
| pytest | 9.1.1 | MIT |
| ruff | 0.16.10 | MIT |
| BAAI/bge-small-en-v1.5 (revision `5c38ec7c`), mini tier only | — | MIT (model card) |
| MS MARCO passage ranking, `msmarco-passage/dev/small`, mini tier only | — | MS MARCO data usage terms, non-commercial research use (see "Datasets" above) |

The fixture data (`fixtures/scout/`) is synthetic and was written for this project.

- 2026-12-20: Claude Code access was paused (Northeastern access had to be re-requested). The final edits (the stranger-run record, the test skip, and these document updates) were made by Rithika in Terminal, using commands drafted with Claude (claude.ai chat).
